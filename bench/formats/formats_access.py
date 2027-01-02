#!/usr/bin/env python3
"""Size and single-operation access of one trace in general-purpose formats against legacy and version 4.

usage: formats_access.py [TRACE_ID ...] [--config CONFIG] [--files NAME=LEGACY,V4[,GOAL]] [--rounds 6]
           [--orders seq,random,topo] [--records 20000] [--long-records 200000]
           [--variants ...] [--decoders plan,jit] [--convert-v4] [--otf2 GOAL_TO_OTF2] [--env ~/e8-env]
           [--build final] [--scratch /dev/shm] [--out DIR]

format_writers.py writes each trace as Arrow IPC, HDF5 and Parquet (contents and encodings there),
goal_to_chakra.py as Chakra ET (needs the GOAL text) and, with --otf2, goal_to_otf2 as OTF2 (size only:
it cannot hold dependencies, cpu or nic). Every file but OTF2 is read back and compared with the legacy
file. formats_access.cpp then reads single operations in place, in three orders:

  N = --records operations in random order; --long-records in seq and topo order (HDF5: at most
  --hdf5-records; without a chunk cache --records in topo order), all if the trace has fewer. Legacy and version 4 run with every N.
  A compressed format keeps one decoded block per rank ("cache rank") or as many as fit into
  --max-cache-mb ("cache all"; anon MB shows what that costs).

Each round runs every cell once in a process of its own, in random order. The checksum of every process
must equal the one of the legacy file over the same operations. Writes into a new campaign directory
summary.md; sizes.csv (trace, variant, operations, dependencies, smallest_unit, bytes, zstd3_bytes);
cells.csv (trace, order [topo = dependency order], variant, records, runs, ns_per_record, ns_low,
ns_high, ci95 [0: the range], x_legacy, anon_mb, mapped_mb, setup_ms); and runs.jsonl (one process per
line). Needs numpy, pyarrow and h5py (PYTHONPATH), and HDF5's
headers and library under --env/root (Debian packages libhdf5-dev, libhdf5-103-1t64 and their libaec,
unpacked with dpkg -x). Times are only results on a quiet machine (--rounds 6 for a 95% CI).
"""
import argparse
import json
import os
import random
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import benchlib as bl  # noqa: E402
import format_writers as fw  # noqa: E402
import size_breakdown as sb  # noqa: E402
from seekable_bench import measure, version4_of  # noqa: E402

HERE = Path(__file__).resolve().parent
ORDERS = ("seq", "random", "topo")
VARIANTS = (*fw.ARROW, *fw.PARQUET, *fw.HDF5, "chakra")
UNCOMPRESSED = ("arrow", "hdf5-1k", "hdf5-64k")
NO_DEPENDENCIES = "otf2 (no dependencies, cpu, nic)"


def compile_program(a, tmp):
    """With the flags of the build's bench_decode_micro, against pyarrow and HDF5."""
    import pyarrow
    build = bl.load_build_manifest(a.build)
    directory = Path(build["build_dir"])
    entry = next((e for e in json.loads((directory / "compile_commands.json").read_text())
                  if e["file"].endswith("micro/decode_bench.cpp")), None)
    ninja = (directory / "build.ninja").read_text()
    link = re.search(r"^build bench_decode_micro:.*\n(?:  .*\n)*?  LINK_LIBRARIES = (.*)$", ninja, re.M)
    if not entry or not link or link.group(1).split() != ["libtrace_schema.a", "-ldl"]:
        raise SystemExit(f"{directory}: bench_decode_micro is not built the way this script expects")
    compile_cmd = shlex.split(entry["command"])
    flags = compile_cmd[1:compile_cmd.index("-o")]
    arrow = Path(pyarrow.get_library_dirs()[0])
    libraries = [arrow / f"lib{n}.so.{pyarrow.cpp_build_info.so_version}" for n in ("arrow", "parquet")]
    usr = a.env / "root" / "usr"
    hdf5 = usr / "lib" / "x86_64-linux-gnu"
    libraries.append(hdf5 / "libhdf5_serial.so.103")
    missing = [str(p) for p in (*libraries, usr / "include" / "hdf5" / "serial" / "hdf5.h") if not p.exists()]
    if missing:
        raise SystemExit(f"missing: {', '.join(missing)} (see the top of this script)")
    program = tmp / "formats_access"
    subprocess.run([compile_cmd[0], *flags, f"-I{pyarrow.get_include()}",
                    f"-I{usr / 'include' / 'hdf5' / 'serial'}", str(HERE / "formats_access.cpp"),
                    str(directory / "libtrace_schema.a"), *map(str, libraries),
                    "-Wl,--disable-new-dtags", f"-Wl,-rpath,{arrow}:{hdf5}", f"-Wl,-rpath-link,{hdf5}", "-ldl", "-o", str(program)],
                   check=True, cwd=directory)
    import h5py
    versions = {"pyarrow": pyarrow.__version__, "h5py": h5py.__version__, "hdf5_writer": h5py.version.hdf5_version,
                "hdf5_reader": (usr / "lib" / "x86_64-linux-gnu" / "libhdf5_serial.so.103").resolve().name}
    return program, build, versions


def zstd_bytes(paths):
    return sum(len(subprocess.run(["zstd", "-3", "-q", "-c", str(p)], stdout=subprocess.PIPE, check=True).stdout)
               for p in paths)


def smallest_unit(variant):
    """What has to be decoded to get one operation out."""
    if variant in ("legacy", "v4"):
        return "operation"
    if variant in UNCOMPRESSED:
        return "value"
    if variant == "chakra":
        return "operation, after skipping the ones before it"
    if variant == NO_DEPENDENCIES:
        return "not measured"
    kind, rows = variant.split("-")[0], fw.BLOCKS[variant.rsplit("-", 1)[1]]
    return f"{dict(arrow='record batch', parquet='row group', hdf5='chunk per field')[kind]} of {rows} operations"


def make_files(a, item, v4, t, directory, excluded):
    """{variant: path (Chakra: prefix)} of the verified files, and the rows of the size table."""
    name, operations = item["name"], int(t["rank_first"][-1])
    files, sizes = {}, []

    def size(variant, paths, external):
        sizes.append({"trace": name, "variant": variant, "operations": operations,
                      "dependencies": "no" if variant == NO_DEPENDENCIES else "yes",
                      "smallest_unit": smallest_unit(variant),
                      "bytes": sum(p.stat().st_size for p in paths),
                      "zstd3_bytes": zstd_bytes(paths) if external else ""})

    size("legacy", [item["legacy"]], True)
    if v4:
        size("v4", [v4], True)
    for variant in a.variants:
        if variant == "chakra":
            continue
        files[variant] = fw.write(directory, t, variant)
        size(variant, [files[variant]], variant in UNCOMPRESSED)
    if "chakra" in a.variants:
        if not item["goal"]:
            excluded.append((f"{name} chakra", "the manifest kept no GOAL text"))
            print(f"{name}: NO chakra: no GOAL text", flush=True)
        else:
            prefix = directory / "chakra"
            subprocess.run([sys.executable, str(HERE / "goal_to_chakra.py"), str(item["goal"]), str(prefix)],
                           check=True)
            fw.check_chakra(prefix, t)
            files["chakra"] = prefix
            size("chakra", [directory / f"chakra.{r}.et" for r in range(len(t["rank_first"]) - 1)], True)
    if a.otf2:
        columns = directory / "otf2.columns"
        kinds = {1: 5, 2: 6, 3: 4}  # legacy type -> the writer's (Chakra's) node type
        with open(columns, "xb") as out:
            first = t["rank_first"]
            for r in range(len(first) - 1):
                part = slice(int(first[r]), int(first[r + 1]))
                out.write((part.stop - part.start).to_bytes(8, "little"))
                out.write(fw.np.array([kinds[int(k)] for k in t["type"][part]], dtype=fw.np.uint8).tobytes())
                for field, dtype in (("size", "<u8"), ("peer", "<i4"), ("tag", "<i8")):
                    out.write(t[field][part].astype(dtype).tobytes())
        subprocess.run([str(a.otf2.resolve()), str(columns), str(directory / "otf2")], check=True,
                       stdout=subprocess.DEVNULL)
        size(NO_DEPENDENCIES, sorted(p for p in (directory / "otf2").rglob("*") if p.is_file()),
             True)
    return files, sizes


def run_trace(a, item, v4, program, micro, tmp, work, log, rng, sizes, excluded):
    name, legacy = item["name"], item["legacy"]
    t = fw.read_trace(legacy)
    ranks, operations = len(t["rank_first"]) - 1, int(t["rank_first"][-1])
    files, its_sizes = make_files(a, item, v4, t, tmp, excluded)
    sizes += its_sizes
    del t
    bl.warm_page_cache([legacy, *([v4] if v4 else []), *(p for k, p in files.items() if k != "chakra")])
    print(f"{name}: {len(files)} formats written and read back", flush=True)
    cpus = bl.pick_cpus(1)

    def program_arguments(variant, jit_cache):
        kind = variant[0]
        if kind == "legacy":
            return ["--format", "legacy", "--file", legacy]
        if kind == "v4":
            return ["--format", "v4", "--file", v4, "--decoder", variant[1], "--jit-cache", jit_cache]
        return ["--format", kind.split("-")[0], "--file", files[kind], "--cache", variant[1]] \
            + (["--hash", "scalar"] if kind == "chakra" else [])

    rows = []
    for order in a.orders:
        with tempfile.TemporaryDirectory(dir=tmp) as order_dir:
            sequence = Path(order_dir) / "order.bin"
            subprocess.run([str(program), "--file", str(legacy), "--write-order", str(sequence), "--order", order],
                           check=True)
            base = [program, "--order", order, "--order-file", sequence, "--max-cache-mb", a.max_cache_mb]
            short, whole_order = a.records, a.records if order == "random" else a.long_records
            variants = {}  # (kind, cache or decoder) -> its N
            for kind in files:
                uncompressed = kind in (*UNCOMPRESSED, "chakra")
                long = min(whole_order, a.hdf5_records) if kind.startswith("hdf5") else whole_order
                fits = uncompressed or ranks * fw.BLOCKS[kind.rsplit("-", 1)[1]] * 16 <= a.max_cache_mb * 1e6
                if uncompressed or "rank" in a.caches:
                    variants[kind, "rank"] = long if fits else short
                if not uncompressed and "all" in a.caches:
                    variants[kind, "all"] = long
                elif kind.startswith("hdf5") and "one" in a.caches:
                    variants[kind, "one"] = long if order == "seq" else short
            lengths = sorted({min(n, operations) for n in (short, *variants.values())})
            plain = [("legacy", "-")] + ([("v4", d) for d in a.decoders] if v4 else [])
            cells = [(v, n) for v in plain for n in lengths] + [(v, min(n, operations)) for v, n in variants.items()]

            # What every process must give: the legacy reader of bench_decode_micro over the whole order,
            # then the legacy file over the first N (with the scalar hash for Chakra).
            expected = {}
            for n in lengths:
                expected[n, "full"] = measure(base + program_arguments(("legacy",), None)
                                              + ["--records", n, "--warmup", 0], cpus, tmp)[0]["checksum"]
                if "chakra" in files:
                    expected[n, "scalar"] = measure(base + program_arguments(("legacy",), None)
                                                    + ["--records", n, "--warmup", 0, "--hash", "scalar"],
                                                    cpus, tmp)[0]["checksum"]
            reference = measure([micro, "--trace", legacy, "--variant", "legacy", "--order", order, "--reps", 1,
                                 "--warmup", 0], cpus, tmp)[0]["checksum"]
            whole = [("legacy", "-"), *([("v4", "plan")] if v4 else []),
                     *[(k, "rank") for k in files if k == "arrow" or (order == "seq" and k.startswith("parquet"))]]
            for variant in whole:
                with tempfile.TemporaryDirectory(dir=work) as jit_cache:
                    got = measure(base + program_arguments(variant, jit_cache) + ["--records", 0, "--warmup", 0],
                                  cpus, tmp)[0]["checksum"]
                if got != reference:
                    raise SystemExit(f"{name} {order} {variant}: whole order gives {got}, not {reference}")
            print(f"  {order}: whole order ({operations:,}), checksum {reference} from: bench_decode_micro, "
                  + ", ".join(k for k, _ in whole), flush=True)

            for round_ in range(a.rounds):
                for variant, n in rng.sample(cells, len(cells)):
                    kind = variant[0]
                    compressed = kind not in ("legacy", "v4", "chakra", *UNCOMPRESSED)
                    with tempfile.TemporaryDirectory(dir=work) as jit_cache:
                        data, res = measure(base + program_arguments(variant, jit_cache)
                                            + ["--records", n, "--warmup", 0 if compressed else 1], cpus, tmp)
                    want = expected[n, "scalar" if kind == "chakra" else "full"]
                    if data["records"] != n or data["checksum"] != want:
                        raise SystemExit(f"{name} {order} {variant} N={n}: {data['records']} records, checksum "
                                         f"{data['checksum']}, the legacy file gives {want}")
                    label = f"v4-{variant[1]}" if kind == "v4" else kind
                    if kind.startswith("hdf5") or compressed:
                        label += f" (cache {data['cache_used']})"
                    row = {"trace": name, "order": order, "variant": label, "records": n, "round": round_,
                           "decode_ns": next(r for r in data["reps"] if not r["warmup"])["decode_ns"],
                           "setup_ns": data["setup_ns"], "anon_kb": data["anon_kb"], "mapped_kb": data["mapped_kb"],
                           "cache_bytes": data["cache_bytes"]}
                    rows.append(row)
                    log.write(json.dumps({**row, "process_wall_ns": res["wall_ns"], "output": data}) + "\n")
                    log.flush()
                print(f"  {order}: round {round_ + 1} of {a.rounds}", flush=True)
    return rows


def group(rows):
    cells = {}
    for r in rows:
        cells.setdefault((r["order"], r["trace"], r["records"], r["variant"]), []).append(r)
    return cells


def cell_rows(rows):
    """One row per cell, the medians of its processes."""
    cells = group(rows)
    out = []
    for (order, trace, n, variant), runs in cells.items():
        m, low, high, exact = bl.median_ci([r["decode_ns"] / n for r in runs])
        legacy = cells.get((order, trace, n, "legacy"))
        out.append({"trace": trace, "order": order, "variant": variant, "records": n, "runs": len(runs),
                    "ns_per_record": m, "ns_low": low, "ns_high": high, "ci95": int(exact),
                    "x_legacy": m * n / bl.median([r["decode_ns"] for r in legacy]) if legacy else "",
                    "anon_mb": bl.median([r["anon_kb"] for r in runs]) * 1.024e-3,
                    "mapped_mb": bl.median([r["mapped_kb"] for r in runs]) * 1.024e-3,
                    "setup_ms": bl.median([r["setup_ns"] for r in runs]) * 1e-6})
    return out


def summary(a, rows, sizes, excluded, versions):
    cells = group(rows)
    traces = list(dict.fromkeys(r["trace"] for r in rows))
    median = {k: bl.median([r["decode_ns"] for r in v]) for k, v in cells.items()}
    lines = ["# Single operations out of general-purpose formats, the legacy file and version 4\n",
             "Generated by bench/formats/formats_access.py (definitions there and in format_writers.py). ns per "
             f"record: median [95% CI] of {a.rounds} processes; x legacy: against the legacy file read by the "
             "simulator, same trace, order and N; anon / mapped MB: growth of the reader's anonymous and "
             "file-backed resident memory; MB = 10^6 bytes. " + ", ".join(f"{k} {v}" for k, v in versions.items())
             + ".\n"]
    if excluded:
        lines += ["Left out: " + "; ".join(f"{n} ({why})" for n, why in excluded) + ".\n"]
    lines += ["## Size, bytes per operation\n", "| trace | operations | representation | bytes/op | bytes/op after "
              "zstd -3 (files without compression of their own) |", "|---|---:|---|---:|---:|"]
    for s in sizes:
        lines.append(f"| {s['trace']} | {s['operations']:,} | {s['variant']} | {s['bytes'] / s['operations']:.2f} | "
                     + (f"{s['zstd3_bytes'] / s['operations']:.2f} |" if s["zstd3_bytes"] != "" else "- |"))
    lines.append("")
    for order in a.orders:
        lines += [f"## Order: {order}\n", "| trace | variant | N | ns per record | x legacy | anon MB | mapped MB | "
                  "setup ms |", "|---|---|---:|---|---:|---:|---:|---:|"]
        for key in sorted((k for k in cells if k[0] == order), key=lambda k: (traces.index(k[1]), k[2], k[3])):
            _, trace, n, variant = key
            runs = cells[key]
            m, low, high, exact = bl.median_ci([r["decode_ns"] / n for r in runs])
            legacy = median.get((order, trace, n, "legacy"))
            lines.append(f"| {trace} | {variant} | {n:,} | {m:.1f} [{low:.1f}, {high:.1f}]"
                         + ("" if exact else f" (range, n={len(runs)})")
                         + (f" | {median[key] / legacy:.2f}" if legacy else " | -")
                         + "".join(f" | {bl.median([r[k] for r in runs]) * scale:.2f}"
                                   for k, scale in (("anon_kb", 1.024e-3), ("mapped_kb", 1.024e-3),
                                                    ("setup_ns", 1e-6))) + " |")
        totals = {}
        for (o, trace, n, variant), _ in cells.items():
            if o != order or sb.MOE in trace or (order, trace, n, "legacy") not in median:
                continue
            total = totals.setdefault((variant, n <= a.records), [0.0, 0.0, 0, 0])
            total[0] += median[o, trace, n, variant]
            total[1] += median[order, trace, n, "legacy"]
            total[2], total[3] = total[2] + n, total[3] + 1
        lines += ["", "Totals (MoE 8x8B not included), short (--records) and long N apart:\n",
                  "| variant | N | traces | records | ns per record | x legacy, same records |",
                  "|---|---|---:|---:|---:|---:|"]
        lines += [f"| {v} | {'short' if small else 'long'} | {count} | {n:,} | {ns / n:.1f} | {ns / ref:.2f} |"
                  for (v, small), (ns, ref, n, count) in sorted(totals.items(), key=lambda x: (not x[0][1], x[0][0]))]
        lines.append("")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sb.add_input_arguments(ap)
    names = lambda s: s.split(",")
    ap.add_argument("--rounds", type=int, default=6)
    ap.add_argument("--orders", type=names, default=list(ORDERS))
    ap.add_argument("--records", type=int, default=20000)
    ap.add_argument("--long-records", type=int, default=200000, help="more than the traces have: the whole trace")
    ap.add_argument("--hdf5-records", type=int, default=200000, help="at most so many for HDF5 (a library call per value)")
    ap.add_argument("--variants", type=names, default=list(VARIANTS))
    ap.add_argument("--caches", type=names, default=["rank", "all", "one"], help="unpacked blocks kept in memory: "
                    "one per rank, all of them, a single one")
    ap.add_argument("--decoders", type=names, default=["plan", "jit"])
    ap.add_argument("--convert-v4", action="store_true")
    ap.add_argument("--max-cache-mb", type=float, default=1024)
    ap.add_argument("--otf2", type=Path)
    ap.add_argument("--env", type=Path, default=Path.home() / "e8-env")
    ap.set_defaults(scratch=Path("/dev/shm"))
    a = ap.parse_args()
    if set(a.orders) - set(ORDERS) or set(a.variants) - set(VARIANTS) or set(a.decoders) - {"plan", "jit"} \
            or set(a.caches) - {"rank", "all", "one"} or min(a.rounds, a.records, a.long_records) < 1:
        ap.error("bad --orders/--variants/--caches/--decoders/--rounds/--records")
    inputs, excluded = sb.select_inputs(a)
    out = bl.new_campaign_dir(a.out or bl.results_dir(), "formats-access")
    (bl.work_dir() / "scratch").mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261112)
    sizes, rows = [], []
    with tempfile.TemporaryDirectory(dir=bl.work_dir() / "scratch", prefix="fmt-") as work, \
            open(out / "runs.jsonl", "x") as log:
        work = Path(work)
        program, build, versions = compile_program(a, work)
        os.environ.update(LOGGOPSIM_JIT_CC=build["jit_cc"])
        bl.write_json(out / "metadata.json", {"argv": sys.argv, "machine": bl.machine_info(), "build": build,
                                              "versions": versions, "excluded_inputs": excluded,
                                              "records": a.records, "long_records": a.long_records,
                                              "rounds": a.rounds})
        for item in inputs:
            with tempfile.TemporaryDirectory(dir=a.scratch, prefix="fmt-") as tmp:
                converting = argparse.Namespace(**{**vars(a), "scratch": Path(tmp)})
                with version4_of(item, converting, excluded) as (v4, _):
                    rows += run_trace(a, item, v4, program, build["binaries"]["bench_decode_micro"], Path(tmp), work,
                                      log, rng, sizes, excluded)
    sb.write_csv(out / "sizes.csv", sizes)
    sb.write_csv(out / "cells.csv", cell_rows(rows))
    (out / "summary.md").write_text(summary(a, rows, sizes, excluded, versions))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
