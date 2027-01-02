#!/usr/bin/env python3
"""What the encodings save: the size of every trace converted with each --encoding of txt2bin (not timed).

usage: encoding_sizes.py --breakdown breakdown.csv --out DIR [--encodings offset,auto,auto-renumber] [--tmp /dev/shm]

The traces are those of breakdown.csv (size_breakdown.py); their GOAL texts must be in BENCH_TRACES. The files
are written to a new temporary directory, measured and removed. DIR must not exist; writes DIR/sizes.csv and
meta.json. With auto, the size must equal breakdown.csv's.
"""
import argparse, csv, json, os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import benchlib as bl

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--breakdown", type=Path, required=True); ap.add_argument("--out", type=Path, required=True)
ap.add_argument("--encodings", default="offset,auto,auto-renumber"); ap.add_argument("--tmp", default="/dev/shm")
a = ap.parse_args()
work = Path(os.environ.get("BENCH_WORK", Path.home() / "lgs-bench"))
traces = Path(os.environ.get("BENCH_TRACES", work / "traces"))
exe = next(p for p in (work / "build/final").rglob("txt2bin") if p.is_file())
commit = json.loads((work / "build/final/bench-build.json").read_text())["commit"]
manifest = json.loads((traces / "manifest.json").read_text())["traces"]
known = {r["trace"]: int(r["v4_total"]) for r in csv.DictReader(open(a.breakdown)) if r["ranks"]}  # not its rows of totals
a.out.mkdir(parents=True)
encodings = a.encodings.split(",")
rows = []
with tempfile.TemporaryDirectory(dir=a.tmp) as tmp:
    for t in known:
        row = {"trace": t}
        for e in encodings:
            out = Path(tmp) / "x.bin"
            cmd = [str(exe), "-i", str(traces / f"{t}.goal"), "-o", str(out), "--format", "self-describing",
                   "--encoding", e, "--temporary-directory", tmp,
                   "--config", str(bl.fields_toml(manifest[t]["spec"]["schema"], "config"))]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(f"{' '.join(cmd)}\n{r.stderr[-800:]}")
            row[e] = out.stat().st_size
            out.unlink()
        if "auto" in row and row["auto"] != known[t]:
            print(f"NOTE {t}: auto {row['auto']} is not the size in the breakdown, {known[t]}")
        rows.append(row); print(row, flush=True)
with open(a.out / "sizes.csv", "x", newline="") as f:
    w = csv.DictWriter(f, ["trace", *encodings]); w.writeheader(); w.writerows(rows)
(a.out / "meta.json").write_text(json.dumps({"commit": commit, "encodings": encodings, "breakdown": str(a.breakdown)}, indent=1) + "\n")
for name, sel in (("all", rows), ("recorded", [r for r in rows if r["trace"].startswith("atlahs")]), ("generated", [r for r in rows if not r["trace"].startswith("atlahs")])):
    print(name, len(sel), {e: round(sum(r[e] for r in sel) / 1e6, 1) for e in encodings})
