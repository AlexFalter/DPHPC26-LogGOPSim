#!/usr/bin/env python3
"""How exact and how fast is latency_sweep, compared with running LogGOPSim once per setting?

    evaluate.py --bin DIR --simulator LOGGOPSIM --out DIR TRACE.sd.bin [...]

DIR holds latency_sweep and LogGOPSim-record (build.sh --recorder). For each trace:
  record    one run at the default setting (L=2500 o=1500 g=1000 G=6 O=0 S=65535), recorded, and one
            at L=100 us; each is timed against the unrecorded simulator
  accuracy  LogGOPSim itself at every setting of three sweeps (L, G and o, one at a time), against
            both recordings' replays; also whether the replay is exact at the recorded setting
  speed     1,024 and 16,384 latencies from 0 to 100 us on the GPU and on CPU threads (--reps
            times), and LogGOPSim's own time for one
Writes runs.jsonl (one line per measurement) and tables.md to --out. A replay that fails, takes longer
than --timeout or gives the GPU and the CPU different results is written down as "failed"; the rest of
the trace still runs, and the exit status is 1. Standard library only.
"""
import argparse
import concurrent.futures as futures
import csv
import json
import os
import pathlib
import re
import statistics
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "lib"))
import benchlib as bl  # noqa: E402

DEFAULT = {"L": 2500, "o": 1500, "g": 1000, "G": 6, "O": 0}
FAR = {**DEFAULT, "L": 100_000}
SWEEPS = {"L": [0, 500, 1000, 2500, 5000, 10_000, 25_000, 50_000, 100_000, 250_000, 1_000_000],
          "G": [0, 1, 3, 6, 12, 25, 50],
          "o": [0, 500, 1500, 3000, 10_000]}
FINISH = re.compile(r"Maximum finishing time at host \d+: (\d+)")


def simulate(binary, trace, setting, record=None):
    """LogGOPSim's last finishing time (ns) and the run's wall time (s)."""
    env = dict(os.environ)
    env.pop("LOGGOPSIM_RECORD_EVENTS", None)
    if record:
        env["LOGGOPSIM_RECORD_EVENTS"] = str(record)
    command = [binary, "-f", trace, "-b"]
    for name, value in setting.items():
        command += [f"-{name}", str(value)]
    start = time.perf_counter()
    run = subprocess.run(command, env=env, capture_output=True, text=True)
    wall = time.perf_counter() - start
    found = FINISH.search(run.stdout)
    if run.returncode or not found:
        raise RuntimeError(f"{' '.join(command)}: status {run.returncode}\n{run.stdout[-500:]}{run.stderr[-500:]}")
    return int(found.group(1)), wall


def sweep(binary, recording, options, csv_path=None, timeout=None):
    command = [binary, "--recording", str(recording), *options]
    if csv_path:
        command += ["--csv", str(csv_path)]
    start = time.perf_counter()
    try:
        run = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"{' '.join(command)}: not done after {timeout} s")
    wall = time.perf_counter() - start
    if run.returncode:
        raise RuntimeError(f"{' '.join(command)}: {run.stderr.strip()}")
    return {**json.loads(run.stdout), "process_wall_seconds": wall}


def read_finish(path):
    return {tuple(int(row[name]) for name in ("L", "o", "g", "G", "O")): int(row["finish"])
            for row in csv.DictReader(open(path))}


def settings_of(name, value):
    return {**DEFAULT, name: value}


def key(setting):
    return tuple(setting[name] for name in ("L", "o", "g", "G", "O"))


def evaluate(trace, args, out):
    """Writes a trace's measurements to out and returns how many replays failed."""
    name = pathlib.Path(trace).name.split("-inferred")[0].removeprefix("atlahs_").removesuffix(".sd.bin")
    replay, recorder = str(args.bin / "latency_sweep"), str(args.bin / "LogGOPSim-record")

    def emit(kind, **values):
        out.write(json.dumps({"trace": name, "kind": kind, **values}) + "\n")
        out.flush()

    failures = []

    def attempt(step, device, options, csv_path=None, recording="default"):
        try:
            return sweep(replay, recordings[recording], [*options, "--device", device], csv_path, args.timeout)
        except RuntimeError as problem:
            failures.append(step)
            emit("failed", step=step, device=device, error=str(problem))
            print(f"{name}: {step} on {device} failed: {problem}", file=sys.stderr, flush=True)
            return None

    with tempfile.TemporaryDirectory(dir=args.work) as work:
        work = pathlib.Path(work)
        recordings = {}
        for label, setting in (("default", DEFAULT), ("far", FAR)):
            recordings[label] = work / f"{label}.rec"
            finish, wall = simulate(recorder, trace, setting, recordings[label])
            emit("record", reference=label, setting=setting, finish=finish, wall_seconds=wall,
                 bytes=recordings[label].stat().st_size)
        plain = [simulate(args.simulator, trace, DEFAULT)[1] for _ in range(args.sim_reps)]
        emit("simulate", wall_seconds=plain)

        # Accuracy: the settings of all sweeps once each, by LogGOPSim and by both replays.
        settings = {key(settings_of(p, v)): settings_of(p, v) for p, values in SWEEPS.items() for v in values}
        if args.few:
            settings = {k: s for k, s in settings.items()
                        if s in (DEFAULT, FAR) or s["L"] == 1_000_000 or s["G"] == 25 or s["o"] == 10_000}
        with futures.ThreadPoolExecutor(args.jobs) as pool:
            truth = dict(zip(settings, pool.map(lambda s: simulate(args.simulator, trace, s)[0], settings.values())))
        for label in recordings:
            predicted = {}
            for parameter, values in SWEEPS.items():
                if attempt("accuracy", args.device, [f"--{parameter}", ",".join(map(str, values))], work / "out.csv", label):
                    predicted.update(read_finish(work / "out.csv"))
            for k, setting in settings.items():
                if k in predicted:
                    emit("accuracy", reference=label, setting=setting, simulated=truth[k], replayed=predicted[k])

        ranges = ["--L", f"0:100000:{args.settings}"]
        many = ["--L", f"0:100000:{args.many}"]
        finishes = {}
        for device in (("gpu", "cpu") if args.device == "both" else (args.device,)):
            result = attempt("speed", device, [*ranges, "--reps", str(args.reps)], work / f"{device}.csv")
            if result:
                finishes[device] = read_finish(work / f"{device}.csv")
                once = [attempt("speed", device, ranges) for _ in range(args.reps)]
                if all(once):
                    emit("speed", device=device, result=result, process_wall_seconds=[r["process_wall_seconds"] for r in once])
            if args.many:
                result = attempt("speed-many", device, [*many, "--reps", str(min(args.reps, 3))])
                if result:
                    emit("speed-many", device=device, result=result)
        if len(finishes) == 2 and finishes["gpu"] != finishes["cpu"]:
            failures.append("comparison")
            emit("failed", step="comparison", device="both", error="GPU and CPU differ")
            print(f"{name}: GPU and CPU differ", file=sys.stderr, flush=True)
        # What the sweep is for: the latency that costs 1% and 5% of run time.
        if not finishes:
            return len(failures)
        finish = finishes.get("cpu") or finishes["gpu"]
        by_latency = sorted((k[0], value) for k, value in finish.items())
        at_default = next(v for L, v in by_latency if L >= DEFAULT["L"])
        emit("tolerance", at_default=at_default,
             **{f"L_for_{p}_percent": next((L for L, v in by_latency if v > at_default * (1 + p / 100)), None) for p in (1, 5)})
        print(f"{name}: done" + (f", {len(failures)} replays failed" if failures else ""), file=sys.stderr, flush=True)
    return len(failures)


def percent(value):
    return f"{100 * value:+.2f}%" if value else "0"


def write_tables(runs, path, args):
    traces = list(dict.fromkeys(run["trace"] for run in runs))
    of = lambda trace, kind, **match: [r for r in runs if r["trace"] == trace and r["kind"] == kind
                                       and all(r.get(k) == v for k, v in match.items())]
    error = lambda r: (r["replayed"] - r["simulated"]) / r["simulated"]
    lines = ["# One recorded run, replayed for many network settings", "",
             "Written by bench/gpu/latency_sweep/evaluate.py. Default setting: L=2500 ns, o=1500 ns, g=1000 ns, "
             "G=6 ns/byte, O=0, S=65535.", "", "## Speed", "",
             f"{args.settings} latencies from 0 to 100 us. Replay: median of {args.reps}, without reading the recording; "
             "whole process: with it, and with starting CUDA. LogGOPSim: median time of one run (one core), and that "
             "times the number of settings.", "",
             f"| trace | hosts | events | LogGOPSim, one run | all settings, one core | CPU replay | GPU replay | CPU / GPU | CPU, whole process | GPU, whole process | CPU / GPU for {args.many:,} settings |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for trace in traces:
        one = statistics.median(of(trace, "simulate")[0]["wall_seconds"])
        cells = {}
        for r in of(trace, "speed"):
            cells[r["device"]] = (statistics.median(r["result"][f"{r['device']}_seconds"]),
                                  statistics.median(r["process_wall_seconds"]), r["result"])
        if not cells:
            continue
        info = next(iter(cells.values()))[2]
        cpu, gpu = cells.get("cpu"), cells.get("gpu")
        of_many = {r["device"]: statistics.median(r["result"][f"{r['device']}_seconds"]) for r in of(trace, "speed-many")}
        many = (f"{of_many['cpu']:.2f} s / {of_many['gpu']:.2f} s = {of_many['cpu'] / of_many['gpu']:.1f}×"
                if len(of_many) == 2 else "—")
        ms = lambda c, i: f"{1000 * c[i]:,.0f} ms" if c else "—"
        ratio = f"{cpu[0] / gpu[0]:.1f}×" if cpu and gpu else "—"
        lines.append(f"| {trace} | {info['hosts']:,} | {info['events']:,} | {one:.2f} s | {one * args.settings / 60:,.0f} min | "
                     f"{ms(cpu, 0)} | {ms(gpu, 0)} | {ratio} | {ms(cpu, 1)} | {ms(gpu, 1)} | {many} |")
    for parameter, unit in (("L", "ns"), ("G", "ns/byte"), ("o", "ns")):
        lines += ["", f"## Error of the replay against LogGOPSim, sweeping {parameter}", "",
                  f"(replayed - simulated) / simulated; the other parameters at their defaults. {parameter} in {unit}. "
                  "First line of a trace: recorded at L = 2.5 us" + (", second: at L = 100 us." if parameter == "L" else "."), "",
                  "| trace | " + " | ".join(f"{v:,}" for v in SWEEPS[parameter]) + " |", "|---" * (len(SWEEPS[parameter]) + 1) + "|"]
        for trace in traces:
            for label in ("default", "far") if parameter == "L" else ("default",):
                found = {key(r["setting"]): error(r) for r in of(trace, "accuracy", reference=label)}
                lines.append(f"| {trace if label == 'default' else ''} | " + " | ".join(
                    percent(found[key(settings_of(parameter, v))]) if key(settings_of(parameter, v)) in found else "—"
                    for v in SWEEPS[parameter]) + " |")
    lines += ["", "## Recording", "", "| trace | LogGOPSim | recording run | file | latency for +1% run time | for +5% |",
              "|---|---|---|---|---|---|"]
    for trace in traces:
        record, tolerance = of(trace, "record", reference="default")[0], of(trace, "tolerance")
        show = lambda p: "—" if not tolerance else (f"{tolerance[0][f'L_for_{p}_percent'] / 1000:.1f} us"
                                                   if tolerance[0][f"L_for_{p}_percent"] is not None else "> 100 us")
        lines.append(f"| {trace} | {statistics.median(of(trace, 'simulate')[0]['wall_seconds']):.2f} s | "
                     f"{record['wall_seconds']:.2f} s | {record['bytes'] / 1e6:,.0f} MB | {show(1)} | {show(5)} |")
    exact = [r for r in runs if r["kind"] == "accuracy" and r["setting"] == (DEFAULT if r["reference"] == "default" else FAR)]
    same = sum(r["simulated"] == r["replayed"] for r in exact)
    lines += ["", f"At the recorded setting, the replay equals LogGOPSim to the nanosecond in {same} of {len(exact)} cases."]
    failed = [r for r in runs if r["kind"] == "failed"]
    if failed:
        lines += ["", "## Failed", ""] + [f"- {r['trace']}, {r['step']} on {r['device']}: {r['error']}" for r in failed]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bin", type=pathlib.Path, required=True)
    parser.add_argument("--simulator", help="the LogGOPSim to time and compare with (default: LogGOPSim-record, not recording)")
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--work", default=None, help="directory for the recordings (up to ~3 GB each)")
    parser.add_argument("--device", choices=("both", "gpu", "cpu"), default="both")
    parser.add_argument("--settings", type=int, default=1024)
    parser.add_argument("--many", type=int, default=16384, help="a second number of settings to time; 0: none")
    parser.add_argument("--reps", type=int, default=5)
    parser.add_argument("--sim-reps", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=max(1, len(os.sched_getaffinity(0)) // 2), help="parallel LogGOPSim runs")
    parser.add_argument("--timeout", type=float, default=1800, help="seconds for one run of latency_sweep")
    parser.add_argument("--few", action="store_true", help="only 6 settings for the accuracy (slow traces)")
    parser.add_argument("--append", action="store_true", help="add to runs.jsonl")
    parser.add_argument("traces", nargs="*")
    args = parser.parse_args()
    args.simulator = args.simulator or str(args.bin / "LogGOPSim-record")
    args.out.mkdir(parents=True, exist_ok=True)
    failed = 0
    runs_file = args.out / "runs.jsonl" if args.append else bl.new_path(args.out / "runs.jsonl")
    with open(runs_file, "a", encoding="utf-8", newline="\n") as out:
        for trace in args.traces:
            try:
                failed += evaluate(trace, args, out)
            except RuntimeError as problem:
                failed += 1
                print(f"{trace}: {problem}", file=sys.stderr, flush=True)
    runs = [json.loads(line) for line in open(runs_file, encoding="utf-8")]
    complete = {r["trace"] for r in runs if r["kind"] == "tolerance"}
    write_tables([r for r in runs if r["trace"] in complete], bl.new_path(args.out / "tables.md"), args)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
