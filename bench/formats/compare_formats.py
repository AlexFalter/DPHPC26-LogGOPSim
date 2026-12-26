#!/usr/bin/env python3
"""Size of the same workload in other trace representations (supervisor note e).

usage: compare_formats.py TRACE_ID [TRACE_ID ...] [--out bench/results/formats] [--scratch DIR]
                          [--otf2 GOAL_TO_OTF2]

For each trace of the benchmark manifest ($BENCH_WORK/traces/manifest.json, GOAL text kept by a
convert experiment): GOAL text, legacy binary (39-byte records), the self-describing format as main
writes it (offset encoding) and as feature/disk-scan-conversion writes it (auto: dictionary where
smaller), MLCommons Chakra ET (goal_to_chakra.py), with pyarrow installed Apache Parquet
(goal_to_parquet.py) and with --otf2 an OTF2 archive (the compiled goal_to_otf2.c), each raw and
compressed with gzip -6 and xz -6 (generic compression as the baseline every format competes with).
Parquet cannot be read one operation at a time, so decoding the whole file is timed as well (one
thread, page cache warm) with the size of the decoded columns. Writes OUT/sizes.md and
OUT/sizes.json. Bytes per operation throughout.
"""
import argparse
import importlib.util
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import benchlib as bl  # noqa: E402

HERE = Path(__file__).resolve().parent
PARQUET = {"small-pages": "Parquet, 8 KB pages", "plain": "Parquet", "zstd": "Parquet, zstd"}
OTF2 = "OTF2, without dependencies"


def compressed(paths, tool):
    cmd = {"gzip": ["gzip", "-6", "-c"], "xz": ["xz", "-6", "-T0", "-c"]}[tool]
    total = 0
    for p in paths:
        with open(p, "rb") as f:
            proc = subprocess.run(cmd, stdin=f, stdout=subprocess.PIPE, check=True)
        total += len(proc.stdout)
    return total


def read_cost(path, repetitions=7):
    """Decoding a whole Parquet file on one thread: median seconds and the size of the columns in memory."""
    import pyarrow.parquet as pq
    seconds = []
    for _ in range(repetitions):
        begin = time.clock_gettime(time.CLOCK_MONOTONIC_RAW)
        table = pq.read_table(path, use_threads=False)
        seconds.append(time.clock_gettime(time.CLOCK_MONOTONIC_RAW) - begin)
    return {"seconds": statistics.median(seconds), "decoded_bytes": table.nbytes}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("traces", nargs="+")
    ap.add_argument("--out", type=Path, default=bl.BENCH / "results" / "formats")
    ap.add_argument("--scratch", type=Path)
    ap.add_argument("--otf2", type=Path, help="the compiled goal_to_otf2.c")
    a = ap.parse_args()
    has_parquet = importlib.util.find_spec("pyarrow") is not None
    if a.otf2 and not has_parquet:
        ap.error("--otf2 needs pyarrow: goal_to_parquet.py writes its input")
    tdir = bl.traces_dir()
    manifest = json.loads((tdir / "manifest.json").read_text())
    a.out.mkdir(parents=True, exist_ok=True)
    results = {}
    for tid in a.traces:
        e = manifest["traces"][tid]
        files = e["files"]
        if "goal" not in files:
            print(f"skip {tid}: GOAL text not kept", file=sys.stderr)
            continue
        n = e.get("generation", {}).get("records") or e["spec"]["records"]
        with tempfile.TemporaryDirectory(dir=a.scratch) as tmp:
            prefix = Path(tmp) / "chakra"
            subprocess.run([sys.executable, str(HERE / "goal_to_chakra.py"), str(tdir / files["goal"]["name"]),
                            str(prefix)], check=True)
            chakra = sorted(Path(tmp).glob("chakra.*.et"))
            reps = {"GOAL text": [tdir / files["goal"]["name"]], "legacy binary": [tdir / files["legacy"]["name"]],
                    "self-describing (main)": [tdir / files["sd"]["name"]] if "sd" in files else None,
                    "self-describing (dsc, auto)": [tdir / files["dsc"]["name"]] if "dsc" in files else None,
                    "self-describing (final, v4)": [tdir / files["final"]["name"]] if "final" in files else None,
                    "Chakra ET (protobuf)": chakra}
            reads = {}
            if has_parquet:
                columns = Path(tmp) / "table"
                subprocess.run([sys.executable, str(HERE / "goal_to_parquet.py"), str(tdir / files["goal"]["name"]),
                                str(columns)], check=True)
                for variant, name in PARQUET.items():
                    path = Path(f"{columns}.{variant}.parquet")
                    reps[name], reads[name] = [path], read_cost(path)
            if a.otf2:
                subprocess.run([str(a.otf2.resolve()), f"{columns}.columns", str(Path(tmp) / "otf2")], check=True,
                               stdout=subprocess.DEVNULL)
                reps[OTF2] = sorted(p for p in (Path(tmp) / "otf2").rglob("*") if p.is_file())
            row = {}
            for name, paths in reps.items():
                if not paths:
                    continue
                raw = sum(p.stat().st_size for p in paths)
                row[name] = {"raw": raw, "gzip": compressed(paths, "gzip"), "xz": compressed(paths, "xz"),
                             "files": len(paths), **({"read": reads[name]} if name in reads else {})}
                print(f"  {tid} {name}: {raw / n:.1f} B/op raw, {row[name]['xz'] / n:.2f} B/op xz", file=sys.stderr)
        results[tid] = {"records": n, "edges": e.get("generation", {}).get("edges"), "sizes": row}
    bl.new_path(a.out / "sizes.json").write_text(json.dumps(results, indent=2) + "\n")
    lines = ["# Trace size by representation (bytes per operation: raw / gzip -6 / xz -6)\n",
             "Same workload in every representation; generated by bench/formats/compare_formats.py.\n"]
    names = ["GOAL text", "legacy binary", "self-describing (main)", "self-describing (dsc, auto)",
             "self-describing (final, v4)", "Chakra ET (protobuf)", OTF2, *PARQUET.values()]
    names = [x for x in names if any(x in r["sizes"] for r in results.values())]
    lines.append("| trace | ops | " + " | ".join(names) + " |")
    lines.append("|---|---|" + "---|" * len(names))
    for tid, r in results.items():
        n = r["records"]
        cells = []
        for name in names:
            s = r["sizes"].get(name)
            cells.append(f"{s['raw'] / n:.1f} / {s['gzip'] / n:.2f} / {s['xz'] / n:.2f}" if s else "–")
        lines.append(f"| {tid} | {n:,} | " + " | ".join(cells) + " |")
    if has_parquet:
        lines += ["", "## Decoding a whole Parquet file (one thread, page cache warm)\n",
                  "ns per operation / bytes per operation of the decoded columns in memory (Arrow).\n",
                  "| trace | " + " | ".join(PARQUET.values()) + " |", "|---|" + "---|" * len(PARQUET)]
        for tid, r in results.items():
            cells = [r["sizes"][name]["read"] for name in PARQUET.values()]
            lines.append(f"| {tid} | " + " | ".join(f"{c['seconds'] * 1e9 / r['records']:.0f} / "
                                                    f"{c['decoded_bytes'] / r['records']:.0f}" for c in cells) + " |")
    out = bl.new_path(a.out / "sizes.md")
    out.write_text("\n".join(lines) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
