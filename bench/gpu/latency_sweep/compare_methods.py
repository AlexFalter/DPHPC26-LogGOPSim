#!/usr/bin/env python3
"""When is a replay worth it? The three ways to get run times for many network settings, compared
with LogGOPSim itself at random settings:

    compare_methods.py --bin DIR --simulator LOGGOPSIM --out DIR TRACE.sd.bin [...]

  latency curve (L from 0 to 100 us, the rest at the defaults)
      replay          one run recorded at the default setting, replayed
      interpolation   adaptive_sweep.py at 1%: a few simulations and straight lines in between
  box (L 0-10 us, o 0-3 us, g 0.1-2 us and G 1-12 ns/byte at once; with g < G, 0-byte messages make
      LogGOPSim's times wrap around)
      replay          one run recorded at the default setting (about the middle), replayed
      corners, grid   simulations at the 2^4 corners, or at a 3^4 grid with the defaults in the
                      middle, and multilinear interpolation
Writes methods.jsonl and methods.md to --out. DIR: see evaluate.py.
"""
import argparse
import concurrent.futures as futures
import itertools
import json
import os
import pathlib
import random
import statistics
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from adaptive_sweep import curve, interpolate  # noqa: E402
from evaluate import DEFAULT, read_finish, simulate, sweep  # noqa: E402
import benchlib as bl  # noqa: E402  (on the path through evaluate)

AXES = ("L", "o", "g", "G")
BOX = {"L": (0, 2500, 10_000), "o": (0, 1500, 3000), "g": (100, 1000, 2000), "G": (1, 6, 12)}


def multilinear(setting, axes, known):
    """known: a tuple of the axes' values -> finish, at every combination of axes' values."""
    sides = []
    for name in AXES:
        values = axes[name]
        high = next(i for i in range(1, len(values)) if setting[name] <= values[i])
        low, up = values[high - 1], values[high]
        weight = (setting[name] - low) / (up - low)
        sides.append(((low, 1 - weight), (up, weight)))
    total = 0
    for corner in itertools.product(*sides):
        weight = 1
        for _, w in corner:
            weight *= w
        if weight:
            total += weight * known[tuple(v for v, _ in corner)]
    return total


def replay(args, recording, settings, work):
    """Every setting on its own: random settings are not a grid."""
    def one(i):
        out = pathlib.Path(work) / f"{i}.csv"
        sweep(str(args.bin / "latency_sweep"), recording,
              [x for name in AXES for x in (f"--{name}", str(settings[i][name]))] + ["--device", "cpu", "--threads", "1"], out)
        return next(iter(read_finish(out).values()))
    with futures.ThreadPoolExecutor(args.jobs) as pool:
        return list(pool.map(one, range(len(settings))))


def compare(trace, args):
    name = pathlib.Path(trace).name.split("-inferred")[0].removeprefix("atlahs_").removesuffix(".sd.bin")
    rng = random.Random(1)
    rows = []
    with tempfile.TemporaryDirectory(dir=args.work) as work, futures.ThreadPoolExecutor(args.jobs) as pool:
        run = lambda s: simulate(args.simulator, trace, {**DEFAULT, **s})[0]
        recording = pathlib.Path(work) / "default.rec"
        simulate(str(args.bin / "LogGOPSim-record"), trace, DEFAULT, recording)

        def add(question, method, simulations, guesses, truth):
            errors = [100 * (g - t) / t for g, t in zip(guesses, truth)]
            rows.append({"trace": name, "question": question, "method": method, "simulations": simulations,
                         "median_percent": statistics.median(map(abs, errors)), "worst_percent": max(map(abs, errors)),
                         "errors_percent": errors})

        points = [{**DEFAULT, "L": L} for L in sorted(rng.sample(range(1, 100_000), args.check))]
        truth = list(pool.map(run, points))
        add("latency curve", "replay", 1, replay(args, recording, points, work), truth)
        known, _ = curve(lambda L: run({"L": L}), pool, 0, 100_000, 1.0, 1.0)
        add("latency curve", "interpolation", len(known), [interpolate(p["L"], known) for p in points], truth)

        points = [{**DEFAULT, **{a: rng.randint(BOX[a][0], BOX[a][-1]) for a in AXES}} for _ in range(args.check)]
        truth = list(pool.map(run, points))
        add("box", "replay", 1, replay(args, recording, points, work), truth)
        grid = list(itertools.product(*(BOX[a] for a in AXES)))
        finishes = dict(zip(grid, pool.map(lambda v: run(dict(zip(AXES, v))), grid)))
        corners = {a: (BOX[a][0], BOX[a][-1]) for a in AXES}
        for method, axes in (("corners", corners), ("grid", BOX)):
            add("box", method, len(list(itertools.product(*axes.values()))), [multilinear(p, axes, finishes) for p in points], truth)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bin", type=pathlib.Path, required=True)
    parser.add_argument("--simulator", required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--work", default=None)
    parser.add_argument("--check", type=int, default=40, help="random settings per question")
    parser.add_argument("--jobs", type=int, default=max(1, len(os.sched_getaffinity(0)) // 2))
    parser.add_argument("traces", nargs="+")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(bl.new_path(args.out / "methods.jsonl"), "w", encoding="utf-8", newline="\n") as out:
        for trace in args.traces:
            start = time.perf_counter()
            for row in compare(trace, args):
                rows.append(row)
                out.write(json.dumps(row) + "\n")
                out.flush()
                print(f"{row['trace']:28s} {row['question']:14s} {row['method']:14s} {row['simulations']:3d} runs: "
                      f"median {row['median_percent']:7.3f}%, worst {row['worst_percent']:7.2f}%", flush=True)
            print(f"  ({time.perf_counter() - start:.0f} s)", flush=True)
    cell = lambda t, q, m: next((f"{r['median_percent']:.2f} / {r['worst_percent']:.1f}" + (f" ({r['simulations']})" if m == "interpolation" else "")
                                 for r in rows if (r["trace"], r["question"], r["method"]) == (t, q, m)), "—")
    lines = ["# Replay or interpolation?", "", "Written by bench/gpu/latency_sweep/compare_methods.py. Error against LogGOPSim itself at "
             f"{args.check} random settings, in percent: median / worst. In the header, LogGOPSim runs needed; for the adaptive "
             "interpolation, in brackets.", "",
             "| trace | latency 0-100 us: replay (1) | interpolation | box: replay (1) | corners (16) | grid (81) |", "|---|---|---|---|---|---|"]
    for t in dict.fromkeys(r["trace"] for r in rows):
        lines.append(f"| {t} | " + " | ".join(cell(t, *qm) for qm in (("latency curve", "replay"), ("latency curve", "interpolation"),
                                                                     ("box", "replay"), ("box", "corners"), ("box", "grid"))) + " |")
    bl.new_path(args.out / "methods.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as problem:
        sys.exit(str(problem))
