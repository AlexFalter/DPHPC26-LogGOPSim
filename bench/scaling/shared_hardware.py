#!/usr/bin/env python3
"""How far can the converter scale on this processor at all? A control for bench/configs/paper-threads.json.

Threads share the clock budget, the last-level cache and the memory of the processor, so even perfectly
independent work slows down when all cores are busy. For each trace this script times, in turn,
  t1    one conversion on one thread,
  tN    one conversion on N threads, one per core of --cpus,
  Nxt1  N independent conversions at once, each on one thread and its own core.
With no shared hardware, Nxt1 would take as long as t1; N * t1 / Nxt1 is the largest speedup that N threads
could reach here. Every output of the warm-up round must equal the first one. Nothing else may run.

usage: python3 bench/scaling/shared_hardware.py --txt2bin BIN --traces DIR --out DIR TRACE...
Writes DIR/runs.jsonl and DIR/meta.json; the scratch files of a run stay in --scratch (default /dev/shm).
"""
import argparse, hashlib, json, os, platform, statistics, subprocess, sys, time
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--txt2bin", required=True); p.add_argument("--commit", required=True)
p.add_argument("--traces", type=Path, required=True); p.add_argument("--out", type=Path, required=True)
p.add_argument("--scratch", type=Path, default=Path("/dev/shm")); p.add_argument("--reps", type=int, default=6)
p.add_argument("--cpus", default="2,4,6,8,10,12,14,0"); p.add_argument("trace", nargs="+")
a = p.parse_args()
cpus = [int(c) for c in a.cpus.split(",")]
config = Path(__file__).resolve().parent.parent / "workloads/dsc/no_custom_fields.toml"
a.out.mkdir(parents=True); scratch = a.scratch / f"shared-hardware-{os.getpid()}"; scratch.mkdir()


def clock():
    return time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)


def convert(trace, threads, on, slot):
    where = scratch / str(slot); where.mkdir(exist_ok=True)
    return subprocess.Popen(
        ["taskset", "-c", ",".join(map(str, on)), a.txt2bin, "-i", str(a.traces / f"{trace}.goal"), "-o", str(where / "out.bin"),
         "--format", "self-describing", "--config", str(config), "--threads", str(threads), "--temporary-directory", str(where)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def digest(slot):
    return hashlib.sha256((scratch / str(slot) / "out.bin").read_bytes()).hexdigest()


kinds = {"t1": lambda t: [convert(t, 1, cpus[:1], 0)],
         f"t{len(cpus)}": lambda t: [convert(t, len(cpus), cpus, 0)],
         f"{len(cpus)}xt1": lambda t: [convert(t, 1, [c], i) for i, c in enumerate(cpus)]}
(a.out / "meta.json").write_text(json.dumps(
    {"txt2bin": a.txt2bin, "commit": a.commit, "cpus": cpus, "reps": a.reps, "kernel": platform.release(),
     "cpu": next(l.split(":")[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")),
     "loadavg": os.getloadavg(), "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, indent=1) + "\n")
with open(a.out / "runs.jsonl", "x") as f:
    for trace in a.trace:
        times, first = {}, None
        for rep in range(-1, a.reps):  # -1: warm-up
            for kind, launch in kinds.items():
                begin, ends = clock(), []
                left = {q.pid for q in launch(trace)}
                while left:
                    pid, status, usage = os.wait4(-1, 0)
                    if status: sys.exit(f"{trace} {kind}: txt2bin failed ({status})")
                    left.remove(pid); ends.append((clock() - begin, usage.ru_utime + usage.ru_stime))
                if rep < 0:
                    for slot in range(len(ends)):
                        first = first or digest(slot)
                        if digest(slot) != first: sys.exit(f"{trace} {kind}: outputs differ")
                wall = statistics.mean(e[0] for e in ends)  # mean over the conversions that ran together
                f.write(json.dumps({"trace": trace, "kind": kind, "rep": rep, "warmup": rep < 0, "wall_ns": round(wall),
                                    "last_ns": ends[-1][0], "cpu_s": statistics.mean(e[1] for e in ends), "sha256": first}) + "\n")
                if rep >= 0: times.setdefault(kind, []).append(wall / 1e9)
        print(trace, {k: round(statistics.median(v), 3) for k, v in times.items()}, flush=True)
