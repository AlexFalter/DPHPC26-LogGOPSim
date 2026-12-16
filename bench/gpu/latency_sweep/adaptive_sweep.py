#!/usr/bin/env python3
"""Run time against network latency from a few LogGOPSim runs: the simple way, without a replay.

    adaptive_sweep.py --simulator LOGGOPSIM TRACE.bin [--L 0:100000:1024] [--tolerance 1] [--csv OUT.csv]

The run time of a schedule is close to piecewise linear in the latency: between two changes of the
longest path, it grows by the number of messages on that path. So this script simulates both ends
of the range and the middle (of the logarithm of the latency); where the straight line between two
simulations misses the one in the middle by more than --tolerance percent, it repeats on both
halves. In between it interpolates. --check N compares with LogGOPSim at N random latencies. Prints
one JSON object. See README.md for how this compares with latency_sweep.
"""
import argparse
import concurrent.futures as futures
import csv
import json
import os
import pathlib
import random
import statistics
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from evaluate import DEFAULT, simulate  # noqa: E402


def middle(a, b):
    """The geometric mean; a tenth of b for a = 0."""
    return round((a * b) ** 0.5) if a > 0 else b // 10


def interpolate(L, known):
    if L in known:
        return known[L]
    low, high = max(x for x in known if x < L), min(x for x in known if x > L)
    return known[low] + (known[high] - known[low]) * (L - low) / (high - low)


def curve(run, pool, first, last, tolerance, resolution):
    """{latency: finish}, and the intervals where the run time jumps. run(L) simulates."""
    known = dict(zip((first, last), pool.map(run, (first, last))))
    intervals, jumps = [(first, last)], []
    while intervals:
        split = [(low, middle(low, high), high) for low, high in intervals]
        finishes = list(pool.map(run, [mid for _, mid, _ in split]))
        intervals = []
        for (low, mid, high), finish in zip(split, finishes):
            off = 100 * abs(interpolate(mid, {low: known[low], high: known[high]}) - finish) / finish
            known[mid] = finish
            if off > tolerance:
                for a, b in ((low, mid), (mid, high)):
                    if b - a > resolution / 100 * b and a < middle(a, b) < b:
                        intervals.append((a, b))
                    elif abs(known[b] - known[a]) > tolerance / 100 * known[a]:
                        jumps.append({"from": a, "to": b, "percent": 100 * (known[b] - known[a]) / known[a]})
    return known, jumps


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("trace")
    parser.add_argument("--simulator", required=True)
    parser.add_argument("--L", default="0:100000:1024", help="FIRST:LAST:COUNT in ns")
    for name in ("o", "g", "G", "O"):
        parser.add_argument(f"--{name}", type=int, default=DEFAULT[name])
    parser.add_argument("--tolerance", type=float, default=1.0, help="percent")
    parser.add_argument("--resolution", type=float, default=1.0, help="percent of the latency: narrower intervals are not split")
    parser.add_argument("--jobs", type=int, default=max(1, len(os.sched_getaffinity(0)) // 2), help="parallel LogGOPSim runs")
    parser.add_argument("--csv", type=pathlib.Path)
    parser.add_argument("--check", type=int, default=0, help="also run LogGOPSim at this many random latencies")
    args = parser.parse_args()
    first, last, count = (int(float(x)) for x in args.L.split(":"))
    if not 0 <= first < last or count < 2:
        parser.error("--L: FIRST < LAST and at least two latencies")
    others = {name: getattr(args, name) for name in ("o", "g", "G", "O")}
    with futures.ThreadPoolExecutor(args.jobs) as pool:
        def run(L):
            return simulate(args.simulator, args.trace, {"L": L, **others})[0]
        start = time.perf_counter()
        known, jumps = curve(run, pool, first, last, args.tolerance, args.resolution)
        report = {"trace": pathlib.Path(args.trace).name, "tolerance_percent": args.tolerance, "simulations": len(known),
                  "wall_seconds": time.perf_counter() - start, "jobs": args.jobs, "simulated": sorted(known.items()), "jumps": jumps}
        if args.check:
            points = sorted(random.Random(1).sample(range(first + 1, last), min(args.check, last - first - 1)))
            truth = list(pool.map(run, points))
            errors = [100 * (interpolate(L, known) - finish) / finish for L, finish in zip(points, truth)]
            report.update(check_median_percent=statistics.median(map(abs, errors)), check_worst_percent=max(map(abs, errors)),
                          checks=list(zip(points, truth, errors)))
    if args.csv:
        with open(args.csv, "w", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(("L", "finish"))
            for i in range(count):
                L = first + (last - first) * i // (count - 1)
                writer.writerow((L, round(interpolate(L, known))))
    print(json.dumps(report))


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as problem:
        sys.exit(str(problem))
