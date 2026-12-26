#!/usr/bin/env python3
"""Where the bytes of a trace go: legacy binary against format version 4, to the byte.

usage: size_breakdown.py [TRACE_ID ...] [--config bench/configs/dsc.json] [--files NAME=LEGACY,V4[,GOAL]]
                         [--max-legacy-bytes N] [--build final] [--scratch DIR] [--out DIR]

Traces are those of $BENCH_TRACES/manifest.json (ids, or every trace of --config); --files adds files
made elsewhere. The legacy file is read where it is. The version-4 file is the generator's <id>.final.bin
if the manifest has one of the build's commit; otherwise the build's txt2bin converts the kept GOAL text
into a temporary directory, which is removed again (default encoding, as gen_traces.py does). Writes
breakdown.csv, fields.csv and breakdown.md into a new campaign directory under --out (default
$BENCH_RESULTS or bench/results). MB = 10^6 bytes. Needs numpy.

Both sizes are computed from the files' contents and must equal the file size to the byte:
  legacy = 14 + 24 P + 4 R + 39 N + 4 E
  v4     = header + sum over ranks (N b/8 + ceil(E w/8) + ceil(R w/8)) + ceil(P t/8)
P ranks, N operations (node records), R roots, E dependency edges (legacy: the sum of the records' two
list lengths; v4: the rank table), b record bits, w = max(1, bitlen(N-1)) of the rank, t bits per
rank-table entry. Parts: "header" is the legacy file's 14-byte prefix or the v4 header (field
descriptors and dictionaries included); "rank table" is the legacy table (16 B per rank) plus the two
counts in front of each rank (8 B per rank), or the v4 table behind the rank data.

Causes: legacy bytes - v4 bytes, split so that the parts add up exactly (negative = v4 is larger).
With L the legacy width of a field and w its v4 width, in bytes over all operations:
  constant_fields   N L/8 for every legacy field that v4 stores in 0 bits (one value in the whole trace)
  narrower_fields   N (L - w)/8 for every other legacy field stored in v4
  sdepix_not_stored N 32/8: sDepIx is not stored; readers compute it as depIx + nDep
  custom_fields     -N w/8 for every v4 field the legacy record cannot hold (negative)
  record_padding    -N (b - sum of the v4 widths)/8: v4 records end on a whole byte (negative)
  narrower_indices  4 (E + R) - sum over ranks (E w + R w)/8: indices of w bits instead of 32
  index_padding     -(dependency and root bytes - the exact bits/8): each rank's two arrays end on a
                    whole byte (negative)
  header_and_tables (14 + 24 P) - (v4 header + v4 rank table); negative where the v4 header with its
                    dictionaries is larger than what legacy spends per rank
The first five make up 39 N - N b/8 (the records), the next two the index arrays.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import benchlib as bl  # noqa: E402
import grid  # noqa: E402

LEGACY_MAGIC = 4223  # legacy_format_magic in src/format/BinaryFormat.hpp
# The 39-byte record of src/format/LegacyFormat.hpp.
LEGACY_RECORD = np.dtype([("depcnt", "<u4"), ("type", "u1"), ("peer", "<u4"), ("size", "<u8"), ("tag", "<u4"),
                          ("cpu", "u1"), ("nic", "u1"), ("nDep", "<u4"), ("depIx", "<u4"), ("nSDep", "<u4"),
                          ("sDepIx", "<u4")])
assert LEGACY_RECORD.itemsize == 39
MOE = "moe8x8b"  # reported apart from the totals
CAUSES = ("constant_fields", "narrower_fields", "sdepix_not_stored", "custom_fields", "record_padding",
          "narrower_indices", "index_padding", "header_and_tables")
PARTS = ("header", "rank_table", "records", "dependencies", "roots")


# ------------------------------------------------------------------ inputs (shared with entropy.py and compressibility.py)

def add_input_arguments(ap):
    ap.add_argument("traces", nargs="*", help="trace ids of the manifest")
    ap.add_argument("--config", help="every trace of this campaign config")
    ap.add_argument("--files", action="append", default=[], metavar="NAME=LEGACY,V4[,GOAL]")
    ap.add_argument("--max-legacy-bytes", type=float, help="leave out traces with a larger legacy file")
    ap.add_argument("--build", default="final", help="build whose txt2bin writes missing version-4 files")
    ap.add_argument("--scratch", type=Path, help="parent of the temporary conversion directories")
    ap.add_argument("--out", type=Path, help="default: $BENCH_RESULTS or bench/results")


def select_inputs(a):
    """(inputs, excluded): one dict per trace, and (name, reason) of those left out."""
    inputs, excluded, ids = [], [], list(a.traces)
    if a.config:
        ids += [t for t in grid.all_traces(bl.load_config(a.config)) if t not in ids]
    if ids:
        directory = bl.traces_dir()
        manifest = bl.load_trace_manifest(directory)["traces"]
        for tid in ids:
            if tid not in manifest:
                raise SystemExit(f"{tid}: not in {directory}/manifest.json")
            files, paths = manifest[tid]["files"], {}
            for kind in ("legacy", "goal", "final"):
                if kind not in files:
                    continue
                path = directory / files[kind]["name"]
                if not path.exists() or path.stat().st_size != files[kind]["bytes"]:
                    raise SystemExit(f"{path}: missing or not the {files[kind]['bytes']} bytes of the manifest")
                paths[kind] = path
            if "legacy" not in paths:
                raise SystemExit(f"{tid}: the manifest has no legacy file")
            if a.max_legacy_bytes and paths["legacy"].stat().st_size > a.max_legacy_bytes:
                excluded.append((tid, f"legacy file of {paths['legacy'].stat().st_size} bytes, over "
                                      f"--max-legacy-bytes {a.max_legacy_bytes:.0f}"))
                continue
            inputs.append({"name": tid, "schema": manifest[tid]["spec"]["schema"], "legacy": paths["legacy"],
                           "goal": paths.get("goal"), "v4": paths.get("final"),
                           "v4_commit": manifest[tid].get("final_commit")})
    for spec in a.files:
        name, _, rest = spec.partition("=")
        parts = [Path(p) for p in rest.split(",")]
        if not name or len(parts) not in (2, 3) or not all(p.is_file() for p in parts):
            raise SystemExit(f"--files {spec}: expected NAME=LEGACY,V4[,GOAL] with existing files")
        inputs.append({"name": name, "schema": None, "legacy": parts[0], "v4": parts[1],
                       "goal": parts[2] if len(parts) == 3 else None, "v4_commit": "given"})
    if not inputs:
        raise SystemExit("no traces: give ids, --config or --files")
    return inputs, excluded


@contextlib.contextmanager
def version4(item, a):
    """(path, origin) of the trace's version-4 file; a conversion lives as long as the context."""
    if item["v4_commit"] == "given":
        yield item["v4"], "given"
        return
    build = bl.load_build_manifest(a.build)
    if item["v4"] and item["v4_commit"] == build["commit"]:
        yield item["v4"], f"generator, {build['commit'][:8]}"
        return
    if not item["goal"]:
        raise SystemExit(f"{item['name']}: no version-4 file of {build['commit'][:8]} and no GOAL text to convert")
    with tempfile.TemporaryDirectory(dir=a.scratch) as tmp:
        path = Path(tmp) / f"{item['name']}.v4.bin"
        cmd = [build["binaries"]["txt2bin"], "-i", str(item["goal"]), "-o", str(path), "--format",
               "self-describing", "--config", str(bl.fields_toml(item["schema"], "config")),
               "--temporary-directory", tmp, "--threads", "4"]
        run = subprocess.run(cmd, capture_output=True, text=True)
        if run.returncode:
            raise SystemExit(f"{item['name']}: txt2bin failed ({run.returncode}): {run.stderr[-2000:]}")
        yield path, f"converted, {build['commit'][:8]}"


# ------------------------------------------------------------------ the two files

def read_legacy(path):
    """Per rank (nodes, dependencies, roots) and the offset of its first record; the whole file is checked."""
    size = os.path.getsize(path)
    data = np.memmap(path, dtype=np.uint8, mode="r")

    def u(offset, width):
        return int.from_bytes(data[offset:offset + width].tobytes(), "little")

    if size < 14 or u(0, 8) != LEGACY_MAGIC:
        raise SystemExit(f"{path}: not a legacy trace")
    ranks, counts, nodes_at = u(8, 4), [], []
    end_of_last = 14 + 16 * ranks
    for r in range(ranks):
        begin, end = u(14 + 16 * r, 8) + 8, u(22 + 16 * r, 8) + 8  # offsets count from behind the magic
        if begin != end_of_last or not begin + 8 <= end <= size:
            raise SystemExit(f"{path}: rank {r} is not where the previous one ends")
        nodes, roots = u(begin, 4), u(begin + 4, 4)
        first = begin + 8 + 4 * roots
        if first + 39 * nodes > end:
            raise SystemExit(f"{path}: rank {r}: records do not fit")
        records = data[first:first + 39 * nodes].view(LEGACY_RECORD)
        edges = int(records["nDep"].sum(dtype=np.uint64) + records["nSDep"].sum(dtype=np.uint64))
        if first + 39 * nodes + 4 * edges != end:
            raise SystemExit(f"{path}: rank {r}: {edges} dependency entries do not end the rank")
        counts.append((nodes, edges, roots))
        nodes_at.append(first)
        end_of_last = end
    if end_of_last != size:
        raise SystemExit(f"{path}: {size - end_of_last} bytes behind the last rank")
    return counts, nodes_at


def read_version4(path):
    """benchlib's header and rank table, plus each field's wildcard flag, bit offset and base."""
    info = bl.parse_self_describing(path)
    if not info or info["version"] != 4:
        raise SystemExit(f"{path}: not a version-4 file")
    header, pos = info["header"], 57
    for field in info["fields"]:
        kind = header[pos]
        field["type"], field["wildcard"] = header[pos + 1], header[pos + 3]
        field["bit_offset"] = int.from_bytes(header[pos + 4:pos + 12], "little")
        field["base"] = int.from_bytes(header[pos + 12:pos + 20], "little")
        name_bytes = int.from_bytes(header[pos + 28:pos + 32], "little") if kind == 1 else 0
        pos += 33 + name_bytes + field["dictionary_bytes"]
    if pos != len(header):
        raise SystemExit(f"{path}: field descriptors end at {pos}, not {len(header)}")
    used = 0
    for field in info["fields"]:
        mask = ((1 << field["bits"]) - 1) << field["bit_offset"]
        if used & mask or field["bit_offset"] + field["bits"] > info["record_bits"]:
            raise SystemExit(f"{path}: field {field['name']} overlaps or leaves the record")
        used |= mask
    return info


def breakdown(name, legacy_path, v4_path):
    legacy_ranks, _ = read_legacy(legacy_path)
    info = read_version4(v4_path)
    if legacy_ranks != info["ranks"]:
        raise SystemExit(f"{name}: the two files do not hold the same operations, dependencies and roots per rank")
    P, b = info["rank_count"], info["record_bits"]
    N, E, R = (sum(r[k] for r in legacy_ranks) for k in range(3))
    widths = [max(1, (n - 1).bit_length()) for n, _, _ in info["ranks"]]
    legacy = {"header": 14, "rank_table": 24 * P, "records": 39 * N, "dependencies": 4 * E, "roots": 4 * R}
    ours = {"header": info["header_bytes"], "rank_table": (P * info["rank_entry_bits"] + 7) // 8,
            "records": sum(n * b // 8 for n, _, _ in info["ranks"]),
            "dependencies": sum((e * w + 7) // 8 for (_, e, _), w in zip(info["ranks"], widths)),
            "roots": sum((r * w + 7) // 8 for (_, _, r), w in zip(info["ranks"], widths))}
    for label, parts, path in (("legacy", legacy, legacy_path), ("v4", ours, v4_path)):
        if sum(parts.values()) != os.path.getsize(path):
            raise SystemExit(f"{name}: {label} parts add up to {sum(parts.values())} bytes, the file has "
                             f"{os.path.getsize(path)}")

    legacy_bits = {f: 8 * LEGACY_RECORD[f].itemsize for f in LEGACY_RECORD.names}
    stored = {f["name"]: f for f in info["fields"]}
    if len(stored) != len(info["fields"]) or set(legacy_bits) - set(stored) != {"sDepIx"}:
        raise SystemExit(f"{name}: v4 fields {sorted(stored)} are not the legacy fields without sDepIx (plus "
                         "custom ones): the causes need a new definition")
    bits = dict.fromkeys(CAUSES, 0)  # per operation
    for field, width in legacy_bits.items():
        if field == "sDepIx":
            bits["sdepix_not_stored"] += width
        elif stored[field]["bits"] == 0:
            bits["constant_fields"] += width
        else:
            bits["narrower_fields"] += width - stored[field]["bits"]
    bits["custom_fields"] = -sum(f["bits"] for n, f in stored.items() if n not in legacy_bits)
    bits["record_padding"] = -(b - sum(f["bits"] for f in stored.values()))
    causes = {k: N * v / 8 for k, v in bits.items()}  # multiples of 1/8: exact in a double
    index_bits = sum((e + r) * w for (_, e, r), w in zip(info["ranks"], widths))
    causes["narrower_indices"] = 4 * (E + R) - index_bits / 8
    causes["index_padding"] = index_bits / 8 - ours["dependencies"] - ours["roots"]
    causes["header_and_tables"] = legacy["header"] + legacy["rank_table"] - ours["header"] - ours["rank_table"]
    difference = sum(legacy.values()) - sum(ours.values())
    if sum(causes.values()) != difference:
        raise SystemExit(f"{name}: causes add up to {sum(causes.values())}, the difference is {difference}")

    fields = [{"trace": name, "field": f["name"], "encoding": f["encoding"], "bits": f["bits"],
               "wildcard": f["wildcard"], "legacy_bits": legacy_bits.get(f["name"], "")} for f in info["fields"]]
    fields.append({"trace": name, "field": "(padding)", "encoding": "", "bits": -bits["record_padding"],
                   "wildcard": "", "legacy_bits": 0})
    row = {"trace": name, "ranks": P, "operations": N, "dependency_edges": E, "roots": R, "record_bits": b,
           **{f"legacy_{k}": v for k, v in legacy.items()}, "legacy_total": sum(legacy.values()),
           **{f"v4_{k}": v for k, v in ours.items()}, "v4_total": sum(ours.values()),
           **{f"saved_{k}": v for k, v in causes.items()}}
    return row, fields


# ------------------------------------------------------------------ output

def total_rows(rows):
    """Totals (sums, never means of ratios): without MoE 8x8B, and with every trace."""
    def total(label, chosen):
        out = {"trace": f"{label} ({len(chosen)} traces)"}
        for key in chosen[0]:
            if key not in ("trace", "ranks", "record_bits", "v4_origin"):
                out[key] = sum(r[key] for r in chosen)
        return out

    moe = [r for r in rows if MOE in r["trace"]]
    rest = [r for r in rows if MOE not in r["trace"]]
    totals = [total("total without MoE 8x8B", rest)] if rest and moe else []
    return totals + [total("total", rows)]


def number(x):
    return f"{x:,.0f}" if float(x).is_integer() else f"{x:,.3f}"


def markdown(rows, totals, fields, excluded, origins):
    lines = ["# Where the bytes go: legacy binary and format version 4\n",
             "Generated by bench/formats/size_breakdown.py (definitions in its docstring). MB = 10^6 bytes; "
             "per op = bytes per operation (node record). Every total equals the file size.\n"]
    if excluded:
        lines += ["Left out: " + "; ".join(f"{n} ({why})" for n, why in excluded) + ". Totals cover only the "
                  "traces listed.\n"]
    every = rows + totals
    for label, prefix in (("Legacy", "legacy"), ("Version 4", "v4")):
        lines += [f"## {label}: MB (bytes per operation)\n",
                  "| trace | operations | " + " | ".join(p.replace("_", " ") for p in PARTS) + " | total |",
                  "|---|---:|" + "---:|" * (len(PARTS) + 1)]
        for r in every:
            cells = [f"{r[f'{prefix}_{p}'] / 1e6:.6f} ({r[f'{prefix}_{p}'] / r['operations']:.3f})"
                     for p in (*PARTS, "total")]
            lines.append(f"| {r['trace']} | {r['operations']:,} | " + " | ".join(cells) + " |")
        lines.append("")
    lines += ["## Bytes saved against legacy, by cause (they add up to the difference)\n",
              "| trace | " + " | ".join(c.replace("_", " ") for c in CAUSES) + " | sum = legacy - v4 |",
              "|---|" + "---:|" * (len(CAUSES) + 1)]
    for r in every:
        cells = [number(r[f"saved_{c}"]) for c in CAUSES] + [number(r["legacy_total"] - r["v4_total"])]
        lines.append(f"| {r['trace']} | " + " | ".join(cells) + " |")
    lines += ["", "## Record fields: bits (encoding; W = has a wildcard code)\n",
              "| trace | record bits | fields |", "|---|---:|---|"]
    for r in rows:
        cells = [f"{f['field']} {f['bits']}" + (f" ({f['encoding'][:4]}{' W' if f['wildcard'] else ''})"
                                                if f["encoding"] else "")
                 for f in fields if f["trace"] == r["trace"]]
        lines.append(f"| {r['trace']} | {r['record_bits']} | " + ", ".join(cells) + " |")
    lines += ["", "Version-4 files: " + "; ".join(f"{o}: {n} traces" for o, n in origins.items()) + "."]
    return "\n".join(lines) + "\n"


def write_csv(path, rows):
    with open(path, "x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_input_arguments(ap)
    a = ap.parse_args()
    inputs, excluded = select_inputs(a)
    rows, fields, origins = [], [], {}
    for item in inputs:
        with version4(item, a) as (path, origin):
            row, its_fields = breakdown(item["name"], item["legacy"], path)
        row["v4_origin"] = origin
        origins[origin] = origins.get(origin, 0) + 1
        rows.append(row)
        fields += its_fields
        print(f"{item['name']}: legacy {row['legacy_total']:,} = file, v4 {row['v4_total']:,} = file "
              f"({origin})", flush=True)
    totals = total_rows(rows)
    out = bl.new_campaign_dir(a.out or bl.results_dir(), "size-breakdown")
    write_csv(out / "breakdown.csv", rows + [{**{k: "" for k in rows[0]}, **t} for t in totals])
    write_csv(out / "fields.csv", fields)
    (out / "breakdown.md").write_text(markdown(rows, totals, fields, excluded, origins))
    (out / "inputs.json").write_text(json.dumps({"argv": sys.argv, "excluded": excluded}, indent=2) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
