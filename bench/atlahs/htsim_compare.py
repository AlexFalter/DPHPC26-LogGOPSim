#!/usr/bin/env python3
"""Runs the htsim builds of htsim_compare.sh on the same traces and seeds and summarises them.

  htsim_compare.py run     --results DIR [--group NAME,...] [--versions V,...] [--skip TRACE,...]
                         [--jobs 4] [--dry-run]
  htsim_compare.py summary --results DIR [--group NAME,...]

The experiment is htsim_experiment.json next to this script. Everything measured is simulated time
(integer ns), so runs may go in parallel and beside other work. Each run is one line of
DIR/runs.jsonl; runs that are there already are not repeated, and nothing in DIR is replaced.
"""

import argparse
import concurrent.futures
import csv
import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = Path(os.environ.get("BENCH_WORK", Path.home() / "lgs-bench"))
FORK = Path(os.environ.get("ATLAHS_FORK", WORK / "atlahs-fork"))
VERSIONS = FORK / "versions"
ATLAHS_TRACES = Path(os.environ.get("BENCH_ATLAHS", WORK / "atlahs"))
# Upstream LogGOPSim's generator and converter (bench/build.sh, build "base"): the legacy format,
# which every htsim version reads.
TOOLS = Path(os.environ.get("HTSIM_TOOLS", WORK / "build" / "base"))
LOCK = Path.home() / "lgs-bench" / "TIMING.lock"

FINISH = re.compile(r"Maximum finishing time at host (\d+): (\d+) \(")
HOST = re.compile(r"Host (\d+): (\d+)$")
NACKS = re.compile(r"Total Number of NACKS (\d+)$")
UNMATCHED = re.compile(r"(?:unexpected|receive) queue on host \d+ contains (\d+) elements!")
OPERATIONS = re.compile(r"OPERATIONS completed (\d+) of (\d+)$")  # printed by the upstream builds


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def wait_for_lock():
    while LOCK.exists():
        time.sleep(10)


def pull_queue(path):
    """Which pull queue the program's NDP receiver uses: the one NdpPullPacer's code calls. (All three
    queue classes are in every program, so their symbols alone say nothing.)"""
    code = subprocess.run(["objdump", "-d", "-C", "--no-show-raw-insn", path], capture_output=True,
                          text=True, check=True).stdout
    found, inside = set(), False
    for line in code.splitlines():
        if line.endswith(">:"):
            inside = " <NdpPullPacer::" in line
        elif inside and (m := re.search(r"\b(\w+PullQueue)<NdpPull>", line)):
            found.add(m[1])
    if len(found) != 1:
        sys.exit(f"ERROR: {path}: NdpPullPacer uses these pull queues: {sorted(found)}")
    return found.pop()


def load_versions(names, experiment):
    versions = {}
    for name in names:
        info = VERSIONS / name / "build.txt"
        if not info.is_file():
            sys.exit(f"ERROR: no build of {name} ({info}): run bench/atlahs/htsim_compare.sh")
        meta = dict(line.split(" ", 1) for line in info.read_text().splitlines())
        meta["path"] = VERSIONS / name / meta["binary"]
        if sha256(meta["path"]) != meta["sha256"]:
            sys.exit(f"ERROR: {meta['path']} is not the program build.txt describes")
        meta["topologies"] = meta["path"].parent / "topologies"
        meta["pull_queue"] = pull_queue(meta["path"])
        if meta["pull_queue"] != experiment["pull_queue"][name]:
            sys.exit(f"ERROR: {name} has {meta['pull_queue']}, htsim_experiment.json expects "
                     f"{experiment['pull_queue'][name]}")
        versions[name] = meta
    return versions


def traces_of(group):
    """(name, ranks, size, source) of a group; source says how to make the binary."""
    if "schedgen" in group:
        s = group["schedgen"]
        for pattern in s["patterns"]:
            for ranks, net in s["ranks"].items():
                for size in s["sizes"]:
                    name = f"{pattern}-r{ranks}-d{size}"
                    if name not in group.get("excluded", {}):
                        yield {"name": name, "ranks": int(ranks), "size": size,
                               "schedgen": ["-p", pattern, "-s", ranks, "-d", str(size)], **net}
    else:
        for t in group["recorded"]:
            if t["name"] not in group.get("excluded", {}):
                yield {"size": None, **t}


def network_sends(goal, expected_ranks):
    """Sends to another rank and to the own rank in a GOAL text. htsim makes one flow of each of the
    former; each of the latter is marked done three times (see execute)."""
    sends, own, rank, ranks = 0, 0, None, None
    with open(goal) as f:
        for line in f:
            words = line.split()
            if not words:
                continue
            if words[0] == "rank":
                rank = words[1]
            elif words[0] == "num_ranks":
                ranks = int(words[1])
            elif len(words) > 1 and words[1] == "send":
                if words[3] != "to" or rank is None:
                    raise ValueError(f"{goal}: unknown send line '{line.strip()}'")
                sends += words[4] != rank
                own += words[4] == rank
    if ranks != expected_ranks or not sends:
        raise ValueError(f"{goal}: num_ranks {ranks} where {expected_ranks} are listed, or no send")
    return sends, own


def binary_of(trace):
    """The trace's legacy binary and its numbers of sends to other ranks and to the own rank, made on
    first use and never replaced."""
    out = VERSIONS / "traces" / f"{trace['name']}.bin"
    count = out.with_suffix(".counts")
    if out.exists() and count.exists():
        return (out, *map(int, count.read_text().split()))
    wait_for_lock()
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        if "schedgen" in trace:
            goal = Path(tmp) / "schedule.goal"
            subprocess.run([TOOLS / "schedgen", *trace["schedgen"], "-o", goal], check=True,
                           stdout=subprocess.DEVNULL)
        else:
            goal = ATLAHS_TRACES / trace["goal"]
        made = Path(tmp) / "trace.bin"
        r = subprocess.run([TOOLS / "txt2bin", "-i", goal, "-o", made], capture_output=True, text=True)
        if r.returncode or not made.stat().st_size:
            sys.exit(f"ERROR: txt2bin of {trace['name']} failed ({r.returncode}): {r.stderr[-500:]}")
        if out.exists():  # a binary made before the count was stored: it must be what we make now
            if sha256(out) != sha256(made):
                sys.exit(f"ERROR: {out} is not what {goal} converts to")
        else:
            os.link(made, out)  # fails instead of replacing
        with open(count, "x") as f:
            f.write("{} {}\n".format(*network_sends(goal, trace["ranks"])))
    return (out, *map(int, count.read_text().split()))


def parse(lines, ranks):
    """What a run printed. Lines are consumed as they come: -lgs_flow_stats prints one per flow."""
    out = {"finish_ns": None, "host_finish_ns": None, "nacks": None, "unmatched": 0,
           "operations_done": None, "operations": None}
    hosts, in_times, seen, tail, flows = [], False, set(), [], 0
    for line in lines:
        line = line.rstrip("\n")
        if line.startswith("F "):
            flows += 1
        else:
            tail = (tail + [line])[-6:]
        if line == "Times: ":
            in_times = True
        elif in_times and (m := HOST.match(line)):
            if int(m[1]) != len(hosts):
                raise ValueError(f"host lines out of order at '{line}'")
            hosts.append(int(m[2]))
        elif m := FINISH.match(line):
            out["finish_ns"], in_times = int(m[2]), False
        elif m := NACKS.match(line):
            out["nacks"] = int(m[1])
        elif m := OPERATIONS.match(line):
            out["operations_done"], out["operations"] = int(m[1]), int(m[2])
        elif m := UNMATCHED.search(line):
            out["unmatched"] += int(m[1])
        elif line in ("LGS terminates!", "Finished all"):
            seen.add(line)
    out["flows"] = flows
    out["complete"] = len(seen) == 2 and out["finish_ns"] is not None
    if out["complete"]:
        if out["nacks"] is None:
            raise ValueError("a complete run printed no NACK count")
        if ranks <= 128:
            if len(hosts) != ranks or max(hosts) != out["finish_ns"]:
                raise ValueError(f"{len(hosts)} host times for {ranks} ranks, or their maximum "
                                 "is not the finishing time")
            out["host_finish_ns"] = hosts
        elif hosts:
            raise ValueError("host times printed for more than 128 ranks")
    return out, tail


def execute(run):
    wait_for_lock()
    command = [str(run["binary"]), "-goal", str(run["trace_bin"]), "-topo",
               str(run["topologies"] / run["topology"]), "-nodes", str(run["nodes"]), *run["args"],
               "-q", str(run["record"]["queue"]), "-seed", str(run["record"]["seed"]), "-lgs_flow_stats"]
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as cwd:  # htsim writes logout.dat where it runs
        process = subprocess.Popen(["timeout", "-s", "KILL", str(run["timeout"]), *command], cwd=cwd,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                   errors="replace")
        out, tail = parse(process.stdout, run["record"]["ranks"])
        code = process.wait()
    wall = time.monotonic() - start
    complete = out.pop("complete")
    upstream = run["record"]["version"].startswith("upstream")
    # The count is of calls of MarkNodeAsDone. A send to the own rank is also queued as a calculation
    # copy, so each makes two calls more than there are operations.
    expected = None if out["operations"] is None else out["operations"] + 2 * run["self_sends"]
    if upstream and complete and (expected is None or out["operations_done"] > expected):
        raise ValueError(f"no or impossible operation count {out['operations_done']} of "
                         f"{expected}: {command}")
    if wall >= run["timeout"] and code != 0:
        status = "timeout"
    elif code != 0:
        status = "crash"
    elif not complete:
        status = "incomplete"
    elif out["flows"] > run["sends"]:
        raise ValueError(f"{out['flows']} flows for {run['sends']} sends: {command}")
    elif out["flows"] < run["sends"] or (upstream and out["operations_done"] < expected):
        # htsim stopped with operations left and reported a finishing time as if it had not.
        status = "lost_messages"
    else:
        status = "ok"
    if status != "ok":
        out.update(finish_ns=None, host_finish_ns=None, nacks=None)
    # Upstream's htsim is compiled without LIST_MATCH, which also compiles out its check of the
    # queues at the end: it cannot report unmatched messages.
    if run["without_check"]:
        out["unmatched"] = None
    return {**run["record"], **out, "sends": run["sends"], "self_sends": run["self_sends"], "exit_code": code, "status": status,
            "wall_s": round(wall, 1),  # for planning only; runs share the machine
            "output_tail": None if status == "ok" else tail}


def key(r):
    return (r["group"], r["version"], r["trace"], r["queue"], r["seed"], r["repetition"])


def read_runs(results):
    path = results / "runs.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


def plan(experiment, groups, versions, skip=()):
    runs = []
    for name in groups:
        group = experiment["groups"][name]
        for trace in traces_of(group):
            if trace["name"] in skip:
                continue
            for queue in group["queues"]:
                for seed in group["seeds"]:
                    for repetition in ([1, 2] if seed in group["repeat_seeds"] else [1]):
                        for version, meta in versions.items():
                            runs.append({
                                "trace": trace, "binary": meta["path"], "topologies": meta["topologies"],
                                "topology": trace["topology"], "nodes": trace["nodes"],
                                "args": group["args"] + trace.get("args", []),
                                "timeout": group["timeout_s"],
                                "without_check": version in experiment["without_unmatched_check"],
                                "record": {"group": name, "version": version, "commit": meta["commit"],
                                           "binary_sha256": meta["sha256"], "trace": trace["name"],
                                           "ranks": trace["ranks"], "size": trace["size"], "queue": queue,
                                           "seed": seed, "repetition": repetition,
                                           "topology": trace["topology"],
                                           "args": group["args"] + trace.get("args", [])}})
    return runs


def run_command(args, experiment):
    versions = load_versions(args.versions, experiment)
    names = {t["name"] for g in args.group for t in traces_of(experiment["groups"][g])}
    if unknown := set(args.skip) - names:
        sys.exit(f"ERROR: --skip names no trace of these groups: {', '.join(sorted(unknown))}")
    runs = plan(experiment, args.group, versions, args.skip)
    args.results.mkdir(parents=True, exist_ok=True)
    done = {}
    for r in read_runs(args.results):
        done[key(r)] = r
    todo = []
    for run in runs:
        old = done.get(key(run["record"]))
        if old is None:
            todo.append(run)
        elif any(old[k] != run["record"][k] for k in ("binary_sha256", "args", "topology")):
            sys.exit(f"ERROR: {args.results} holds {key(old)} from another build or other parameters; "
                     "use a new results directory")
    print(f"{len(runs)} runs, {len(runs) - len(todo)} there already, {len(todo)} to do")
    if args.dry_run:
        return
    binaries = {}
    for run in todo:
        name = run["trace"]["name"]
        if name not in binaries:
            path, sends, own = binary_of(run["trace"])
            binaries[name] = (path, sha256(path), sends, own)
        run["trace_bin"], run["record"]["trace_sha256"], run["sends"], run["self_sends"] = binaries[name]
    for r in done.values():
        if r["trace"] in binaries and r["trace_sha256"] != binaries[r["trace"]][1]:
            sys.exit(f"ERROR: the binary of {r['trace']} changed since it was first used")
    start = time.monotonic()
    with open(args.results / "runs.jsonl", "a") as out, \
            concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        futures = [pool.submit(execute, run) for run in todo]
        try:
            for i, future in enumerate(concurrent.futures.as_completed(futures), 1):
                record = future.result()
                out.write(json.dumps(record) + "\n")
                out.flush()
                if record["status"] != "ok" or i % 200 == 0 or i == len(todo):
                    print(f"[{i}/{len(todo)} {time.monotonic() - start:.0f} s] {record['version']} "
                          f"{record['trace']} q={record['queue']} seed={record['seed']}: "
                          f"{record['status']}", flush=True)
        except BaseException:
            pool.shutdown(cancel_futures=True)
            raise
    for name, (path, digest, *_) in binaries.items():
        if sha256(path) != digest:
            sys.exit(f"ERROR: a run changed the trace {path}: its results are worthless")
    print("trace binaries unchanged")


def compare(before, after):
    """Two sorted lists of finishing times over the seeds: change of the median in percent, whether
    the ranges overlap, and whether the change exceeds the range before."""
    change = statistics.median(after) - statistics.median(before)
    return (100 * change / statistics.median(before),
            after[0] <= before[-1] and before[0] <= after[-1], abs(change) > before[-1] - before[0])


def print_counts(label, compared, excluded):
    if not compared:
        print(f"{label}: no case to count (excluded: {excluded})")
        return
    print(f"{label:50} {len(compared)} cases: median changed in {sum(c[0] != 0 for c in compared)}, larger "
          f"than the range before in {sum(c[2] for c in compared)}, ranges do not overlap in "
          f"{sum(not c[1] for c in compared)}; change of the median from {min(c[0] for c in compared):+.2f} "
          f"to {max(c[0] for c in compared):+.2f} %; excluded (not every run ok): {excluded}")


def stats(times):
    return [min(times), statistics.median(times), max(times)] if times else ["", "", ""]


def write_csvs(directory, experiment, cases):
    """runs.csv and one compare_<question>.csv. Times are over the first repetition of each seed."""
    directory.mkdir(parents=True)  # fails if it exists: nothing is overwritten

    def outcome(r):
        return (r["status"], r["finish_ns"], r["host_finish_ns"])

    def differing(by_seed):
        return sum(len(reps) == 2 and outcome(reps[1]) != outcome(reps[2]) for reps in by_seed.values())

    def head(case):
        r = next(iter(next(iter(cases[case].values())).values()))[1]
        return [case[0], case[1], r["ranks"], "" if r["size"] is None else r["size"], case[2]]

    case_columns = ["group", "trace", "ranks", "size_bytes", "queue_bytes"]
    with open(directory / "runs.csv", "x", newline="") as f:
        w = csv.writer(f)
        w.writerow(case_columns + ["version", "seeds", "min_ns", "median_ns", "max_ns", "incomplete_runs",
                                   "seeds_repeated", "seeds_differing_on_repeat"])
        for case in sorted(cases):
            for v in experiment["versions"]:
                if v not in cases[case]:
                    continue
                by_seed = cases[case][v]
                ok = [reps[1]["finish_ns"] for reps in by_seed.values() if reps[1]["status"] == "ok"]
                w.writerow(head(case) + [v, len(by_seed)] + stats(ok) + [
                    len(by_seed) - len(ok), sum(len(reps) == 2 for reps in by_seed.values()),
                    differing(by_seed)])
    for question, pairs in experiment["questions"].items():
        with open(directory / f"compare_{question}.csv", "x", newline="") as f:
            w = csv.writer(f)
            w.writerow(case_columns + [
                "before", "after", "common_seeds", "before_incomplete", "after_incomplete",
                "before_differing_on_repeat", "after_differing_on_repeat",
                "before_min_ns", "before_median_ns", "before_max_ns",
                "after_min_ns", "after_median_ns", "after_max_ns", "identical_seeds",
                "change_median_pct", "before_range_pct", "median_outside_before_range", "ranges_disjoint"])
            for before, after in pairs:
                if not {before, after} <= set(experiment["versions"]):
                    sys.exit(f"ERROR: question {question} names a version that is not in the experiment")
                for case in sorted(cases):
                    if before not in cases[case] or after not in cases[case]:
                        continue
                    a, b = cases[case][before], cases[case][after]
                    seeds = sorted(set(a) & set(b))
                    bad = [sum(x[s][1]["status"] != "ok" for s in seeds) for x in (a, b)]
                    row = head(case) + [before, after, len(seeds)] + bad + [differing(a), differing(b)]
                    if any(bad) or not seeds:  # a time of an incomplete run is never compared
                        w.writerow(row + [""] * 11)
                        continue
                    x = [a[s][1]["finish_ns"] for s in seeds]
                    y = [b[s][1]["finish_ns"] for s in seeds]
                    median = statistics.median(x)
                    w.writerow(row + stats(x) + stats(y) + [
                        sum(i == j for i, j in zip(x, y)),
                        100 * (statistics.median(y) - median) / median, 100 * (max(x) - min(x)) / median,
                        int(not min(x) <= statistics.median(y) <= max(x)),
                        int(max(y) < min(x) or min(y) > max(x))])
    print(f"CSV files in {directory}")


def summary_command(args, experiment):
    runs = [r for r in read_runs(args.results) if r["group"] in args.group]
    if ignored := sorted({r["version"] for r in runs} - set(experiment["versions"])):
        print(f"ignored: runs of versions that are not in the experiment: {', '.join(ignored)}")
        runs = [r for r in runs if r["version"] in experiment["versions"]]
    if not runs:
        sys.exit(f"ERROR: no runs of {args.group} in {args.results}")
    versions = [v for v in experiment["versions"] if any(r["version"] == v for r in runs)]
    baseline = versions[0]
    if baseline != experiment["versions"][0]:
        print(f"no runs of {experiment['versions'][0]}: changes are against {baseline}")
    cases = {}
    for r in runs:
        case = cases.setdefault((r["group"], r["trace"], r["queue"]), {})
        case.setdefault(r["version"], {}).setdefault(r["seed"], {})[r["repetition"]] = r

    def outcome(r):
        return (r["status"], r["finish_ns"], None if r["host_finish_ns"] is None else tuple(r["host_finish_ns"]))

    write_csvs(args.csv or args.results / "csv", experiment, cases)
    print(f"runs: {len(runs)}, cases (trace, queue): {len(cases)}")
    print("\n== builds (pull queue: the one NdpPullPacer calls, from each program's disassembly)")
    for v, meta in load_versions(versions, experiment).items():
        if any(r["version"] == v and r["binary_sha256"] != meta["sha256"] for r in runs):
            sys.exit(f"ERROR: the runs of {v} are not from the build that is there now")
        print(f"{v:28} {meta['commit'][:7]} {meta['pull_queue']:14} patch: {meta['patch']}\n{'':28} {meta['flags']}")
    print("\n== status (runs per version; unmatched: runs that reported unmatched messages)")
    for v in versions:
        mine = [r for r in runs if r["version"] == v]
        counts = {s: sum(r["status"] == s for r in mine) for s in sorted({r["status"] for r in mine})}
        print(f"{v:22} {counts}  unmatched: {sum(bool(r['unmatched']) for r in mine)}")

    print("\n== same seed twice (cases and seeds that differ in status, finishing or host times)")
    for v in versions:
        pairs = [(case, seed, reps) for case, by in cases.items()
                 for seed, reps in by.get(v, {}).items() if len(reps) == 2]
        bad = [(case, seed) for case, seed, reps in pairs if outcome(reps[1]) != outcome(reps[2])]
        print(f"{v:22} {len(bad)} of {len(pairs)} differ" + "".join(
            f"\n    {c[1]} q={c[2]} seed {s}" for c, s in bad))

    causes = [c for c in experiment["causes"] if c[0] in versions and c[1] in versions]
    print("\n== one cause at a time, seed by seed (first repetition), all runs whatever their status")
    for a, b, label in causes:
        both = [(case, seed, by[a][seed][1], by[b][seed][1]) for case, by in cases.items()
                if a in by and b in by for seed in by[a] if seed in by[b]]
        finish = [(c, s) for c, s, x, y in both if outcome(x)[:2] != outcome(y)[:2]]
        hosts = [(c, s) for c, s, x, y in both if outcome(x) != outcome(y)]
        print(f"{label}: {a} -> {b}: {len(both)} pairs, status or finishing time differs in {len(finish)}, "
              f"anything incl. host times in {len(hosts)} ({len({c for c, _ in hosts})} cases)")

    print("\n== runs that did not complete (a finishing time of such a run is never compared)")
    for v in versions:
        bad = {}
        for r in runs:
            if r["version"] == v and r["status"] != "ok" and r["repetition"] == 1:
                bad.setdefault((r["group"], r["trace"], r["queue"]), []).append(r)
        for case, rs in sorted(bad.items()):
            r = rs[0]
            detail = f"{r['flows']} of {r['sends']} messages sent"
            if r.get("operations") is not None:
                detail += (f", {r['operations_done']} of "
                           f"{r['operations'] + 2 * r.get('self_sends', 0)} completions of operations")
            if r["unmatched"]:
                detail += f", {r['unmatched']} left in the queues"
            status = ", ".join(sorted({x["status"] for x in rs}))
            print(f"{v:28} {case[0]} {case[1]} q={case[2]}: {len(rs)} of {len(cases[case][v])} seeds "
                  f"{status}; seed {r['seed']}: {detail}")

    print("\n== per case: finishing time in ns over the seeds, min median max (ok runs)")
    print("change: of the median against upstream-make, where that completes. overlap: of the [min, max] ranges. LARGER: the "
          "change of the median\nexceeds upstream-make's max - min. A case with a run that is not ok is "
          "listed but not counted.")
    finishing = {}  # (case, version): sorted finishing times, only if every run of it is ok
    for case in sorted(cases):
        by = cases[case]
        print(f"\n{case[0]} {case[1]} q={case[2]}")
        for v in versions:
            if v not in by:
                continue
            rs = [reps[1] for reps in by[v].values()]
            ok = sorted(r["finish_ns"] for r in rs if r["status"] == "ok")
            failed = [r["status"] for r in rs if r["status"] != "ok"]
            line = f"  {v:22} n={len(ok):2}"
            if ok:
                line += (f"  {ok[0]:>13} {statistics.median(ok):>15.1f} {ok[-1]:>13}"
                         f"  nacks {sum(r['nacks'] for r in rs if r['status'] == 'ok'):>8}")
            if failed:
                line += f"  NOT OK: {len(failed)} ({', '.join(sorted(set(failed)))})"
            elif ok:
                finishing[case, v] = ok
                if v != baseline and (case, baseline) in finishing:
                    percent, overlap, larger = compare(finishing[case, baseline], ok)
                    line += (f"  change {percent:+7.2f} %  overlap {'yes' if overlap else 'NO '}"
                             f"  {'LARGER' if larger else ''}")
            print(line)

    def report(title, pairs):
        print(f"\n== {title}")
        for before, after in pairs:
            for group in args.group:
                mine = [c for c in cases if c[0] == group and before in cases[c] and after in cases[c]]
                if not mine:
                    continue
                compared = [compare(finishing[c, before], finishing[c, after]) for c in mine
                            if (c, before) in finishing and (c, after) in finishing]
                print_counts(f"{before} -> {after} [{group}]", compared, len(mine) - len(compared))

    report("counts per version against upstream-make (only cases that it completes)",
           [(baseline, v) for v in versions[1:]])
    for a, b, label in causes:
        report(f"cause alone: {label} ({a} -> {b}); 'range before' is that of {a}", [(a, b)])


def main():
    experiment = json.loads((HERE / "htsim_experiment.json").read_text())
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("run", "summary"))
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--csv", type=Path, help="new directory for summary's CSV files (RESULTS/csv)")
    parser.add_argument("--group", type=lambda s: s.split(","), default=list(experiment["groups"]))
    parser.add_argument("--versions", type=lambda s: s.split(","), default=experiment["versions"])
    parser.add_argument("--skip", type=lambda s: s.split(","), default=[], help="traces left out of run")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    for g in args.group:
        if g not in experiment["groups"]:
            sys.exit(f"ERROR: unknown group {g}; there are {', '.join(experiment['groups'])}")
    (run_command if args.command == "run" else summary_command)(args, experiment)


if __name__ == "__main__":
    main()
