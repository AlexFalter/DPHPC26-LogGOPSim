#!/usr/bin/env python3
"""E7: how many operations LogGOPSim takes from its event queue, how many of them it has to put back
(their CPU or NIC was busy) and how long the queue gets. The counts are deterministic: nothing is timed.

usage: count_events.py [--sets retry,default] [--builds base,final,final-nogroup] [--only NAME,...]
                       [--cross-check NAME,...] [--out DIR] [--traces-dir DIR]

Sets: "retry" = the traces and LogGOPS parameters of the paper's table "Operations taken from the
event queue"; "default" = the 17 traces of paper.json and MoE 8x8B with the default parameters.

For every build of bench/build.sh, a counting copy of its LogGOPSim.cpp is compiled and linked like
the original (BENCH_WORK is not changed); every anchor of the counters must match exactly once.
Each trace is run with the unmodified binary and with the counting copy, on the legacy file, and both
must print the same finishing times and queue leftovers. put_back counts failed attempts: the original
pushes each one back into the queue, a build that groups waiting operations may park it instead.

--cross-check counts a second time, without using the counters:
  * builds that do not group (base, final-nogroup): the unmodified binary with -v, one "found" line per
    operation taken and one "reinserting" line per failed attempt;
  * the grouped build (-v switches grouping off): a second copy whose queue class counts pushes (every
    operation pushed is taken once) and the longest queue, and whose successful attempts
    (taken - put_back) must equal those of the upstream run with -v.

Writes DIR/counts.jsonl (rows already there are not run again), DIR/meta.json, DIR/counts.md.
While ~/lgs-bench/TIMING.lock exists it waits.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import benchlib as bl  # noqa: E402
import grid  # noqa: E402

LOCK = Path.home() / "lgs-bench" / "TIMING.lock"
SIM = "LogGOPSim.cpp"

# The traces of the paper's table are not in the repository; these definitions were reconstructed from the
# names in the table. ring-p8-16k and alltoall-p256 give the table's counts exactly (to its rounding);
# the two rows with 4 CPUs do NOT: the definitions below only come close for one of their two columns,
# and their numbers must not be read as a reproduction of the paper's.
# cpus > 1: operation number i of a rank gets "cpu (i//2)%cpus" (one segment's receive and send share a
# CPU); nics > 1: it also gets "nic i%nics".
RETRY_TRACES = {
    "ring-p8-16k": {"args": ["-p", "pipelinedring", "-s", "8", "-d", "16384", "--segmentsize", "1"],
                    "params": [[], ["-o", "0", "-g", "5"]]},
    "pipelinedringdep-4cpu": {"args": ["-p", "pipelinedringdep", "-s", "8", "-d", "16384", "--segmentsize", "1"],
                              "cpus": 4, "params": [["-g", "0", "-o", "3"]]},
    "pipelinedringdep-4cpu-4nic": {"args": ["-p", "pipelinedringdep", "-s", "8", "-d", "16384", "--segmentsize", "1"],
                                   "cpus": 4, "nics": 4, "params": [["-g", "0", "-o", "3"]]},
    "alltoall-p256": {"args": ["-p", "linear_alltoall", "-s", "256"], "params": [["-o", "0", "-g", "5"], []]},
}

COUNTERS = """static struct EventCounts {
  unsigned long long taken = 0, calc = 0, send = 0, msg = 0, longest = 0;
  ~EventCounts() { fprintf(stderr, "EVENTS taken %llu put_back_calc %llu put_back_send %llu put_back_msg %llu longest_queue %llu\\n",
                           taken, calc, send, msg, longest); }
} event_counts;
"""
ANCHORS = [  # (text that occurs exactly once, text inserted before it, text inserted after it)
    ("static bool print=true;\n", COUNTERS, ""),
    ("    graph_node_properties elem = aq.top();\n    aq.pop();\n",
     "    if (aq.size() > event_counts.longest) event_counts.longest = aq.size();\n    ++event_counts.taken;\n", ""),
    ('if(print) printf("-- locop local o not available -- reinserting\\n");\n', "", "          ++event_counts.calc;\n"),
    ('if(print) printf("-- send local o,g not available -- reinserting\\n");\n', "", "          ++event_counts.send;\n"),
    ('if(print) printf("-- msg o,g not available -- reinserting\\n");\n', "", "          ++event_counts.msg;\n"),
]
QUEUE_ALIAS = "using ActiveQueue = RadixActiveQueue<graph_node_properties>;\n"
COUNTING_QUEUE = """#include <cstdio>
#include <utility>
struct ActiveQueue : RadixActiveQueue<graph_node_properties> {
    using Base = RadixActiveQueue<graph_node_properties>;
    using Base::Base;
    unsigned long long pushes = 0, longest = 0;
    template <class T> void push(T&& x) {
        ++pushes;
        Base::push(std::forward<T>(x));
        if (size() > longest) longest = size();
    }
    ~ActiveQueue() { fprintf(stderr, "PUSHES %llu longest_queue %llu\\n", pushes, longest); }
};
"""
EVENTS_RE = re.compile(r"^EVENTS taken (\d+) put_back_calc (\d+) put_back_send (\d+) put_back_msg (\d+) longest_queue (\d+)$", re.M)
PUSHES_RE = re.compile(r"^PUSHES (\d+) longest_queue (\d+)$", re.M)
FOUND_RE = re.compile(rb"^\[\d+\] found (loclop|send|recv|msg) ")


def wait_for_timing():
    while LOCK.exists():
        print(f"waiting: {LOCK} exists", flush=True)
        time.sleep(30)


def patched(path: Path, edits) -> str:
    text = path.read_text()
    for anchor, before, after in edits:
        if text.count(anchor) != 1:
            sys.exit(f"{path}: expected {anchor!r} exactly once, found {text.count(anchor)}; the code has changed")
        text = text.replace(anchor, before + anchor + after)
    return text


def source_of(build) -> tuple[Path, str]:
    """The LogGOPSim.cpp the build was compiled from, and its compile command."""
    commands = json.loads((bl.build_dir(build["name"]) / "compile_commands.json").read_text())
    found = [c for c in commands if Path(c["file"]).name == SIM]
    if len(found) != 1:
        sys.exit(f"{build['name']}: {len(found)} compile commands for {SIM}")
    return Path(found[0]["file"]), found[0]["command"]


def compile_copy(name, build, tmp: Path, files: dict) -> Path:
    """Compiles the changed copy of SIM (files: file name -> text) and links it with the build's objects."""
    source, command = source_of(build)
    bdir = bl.build_dir(build["name"])
    d = tmp / name
    d.mkdir()
    for fname, text in files.items():
        (d / fname).write_text(text)
    cmd = shlex.split(command)
    obj_in_build = cmd[cmd.index("-o") + 1]
    cmd[cmd.index("-o") + 1] = str(d / "sim.o")
    cmd[cmd.index("-c") + 1] = str(d / SIM)
    cmd[1:1] = ["-iquote", str(source.parent)]
    wait_for_timing()
    subprocess.run(cmd, cwd=bdir, check=True)
    link = subprocess.run(["ninja", "-C", str(bdir), "-t", "commands", "LogGOPSim"], capture_output=True, text=True,
                          check=True).stdout.splitlines()[-1]
    if link.count(obj_in_build) != 1 or link.count(" -o LogGOPSim ") != 1:
        sys.exit(f"{build['name']}: unexpected link command: {link}")
    link = link.replace(obj_in_build, shlex.quote(str(d / "sim.o")))
    link = link.replace(" -o LogGOPSim ", f" -o {shlex.quote(str(d / 'LogGOPSim'))} ")
    subprocess.run(link, shell=True, cwd=bdir, check=True)
    return d / "LogGOPSim"


def simulate(binary, trace: Path, params) -> tuple[dict, str]:
    wait_for_timing()
    p = subprocess.run([str(binary), "-f", str(trace), *params], capture_output=True, text=True)
    res = bl.parse_loggopsim(p.stdout, p.stderr)
    # The final build exits with 1 if messages stay unmatched (upstream with 0): still a result, marked incomplete.
    failed = p.returncode != 0 and not (p.returncode == 1 and "simulation is incomplete" in p.stderr)
    if failed or not any(l.startswith(("Host ", "Maximum finishing", "unexpected queue", "receive queue"))
                         for l in res["result_lines"]):
        sys.exit(f"{binary} -f {trace} {params}: exit {p.returncode}, no result: {p.stderr[-500:]}")
    return res, p.stderr


def count_verbose(binary, trace: Path, params) -> dict:
    """Operations taken and failed attempts from the unmodified binary's own messages (-v)."""
    wait_for_timing()
    taken = {b"loclop": 0, b"send": 0, b"recv": 0, b"msg": 0}
    put_back = 0
    with subprocess.Popen([str(binary), "-f", str(trace), "-v", *params], stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, bufsize=1 << 22) as p:
        for line in p.stdout:
            if line.startswith(b"["):
                m = FOUND_RE.match(line)
                if m:
                    taken[m.group(1)] += 1
            elif line.endswith(b"-- reinserting\n"):
                put_back += 1
    if p.returncode not in (0, 1) or not sum(taken.values()):  # 1: messages stayed unmatched, see simulate
        sys.exit(f"{binary} -v: exit {p.returncode}, {sum(taken.values())} 'found' lines")
    return {"taken": sum(taken.values()), "put_back": put_back}


def make_schedgen(spec, name, builds, tmp: Path) -> Path:
    """GOAL text from the base build's schedgen, converted by the base build's txt2bin."""
    base = builds["base"]["binaries"]
    goal = tmp / f"{name}.goal"
    wait_for_timing()
    subprocess.run([base["schedgen"], *spec["args"], "-o", str(goal)], check=True, stdout=subprocess.DEVNULL)
    cpus, nics = spec.get("cpus", 1), spec.get("nics", 1)
    if cpus > 1 or nics > 1:
        out, i = tmp / f"{name}.cpus.goal", 0
        op = re.compile(r"^(l\d+: (calc|send|recv) .*?)( cpu \d+)?( nic \d+)?$")
        with open(goal) as src, open(out, "x") as dst:
            for line in src:
                line = line.rstrip("\n")
                if line.startswith("rank "):
                    i = 0
                m = op.match(line.strip())
                if m:
                    line = m.group(1) + f" cpu {i // 2 % cpus}" + (f" nic {i % nics}" if nics > 1 else "")
                    i += 1
                dst.write(line + "\n")
        goal = out
    binary = tmp / f"{name}.legacy.bin"
    wait_for_timing()
    subprocess.run([base["txt2bin"], "-i", str(goal), "-o", str(binary)], check=True, stdout=subprocess.DEVNULL)
    spec["goal_sha256"] = bl.sha256_file(goal)
    return binary


def default_traces(directory: Path) -> dict:
    cfg = bl.load_config(bl.BENCH / "configs" / "paper.json")
    manifest = json.loads((directory / "manifest.json").read_text())["traces"]
    out = {}
    for exp in grid.experiments(cfg, ["simulation", "simulation_moe"]):
        for t in grid.experiment_traces(cfg, exp):
            f = manifest.get(t["id"], {}).get("files", {}).get("legacy")
            if not f or not (directory / f["name"]).exists() or (directory / f["name"]).stat().st_size != f["bytes"]:
                sys.exit(f"{t['id']}: no legacy file matching {directory / 'manifest.json'}")
            out[t["id"]] = {"path": directory / f["name"], "sha256": f["sha256"], "params": [[]]}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sets", default="retry,default")
    ap.add_argument("--builds", default="base,final,final-nogroup")
    ap.add_argument("--only", help="comma-separated trace names")
    ap.add_argument("--cross-check", default="", help="comma-separated trace names to count a second way")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--traces-dir", type=Path)
    ap.add_argument("--params", action="append", help="LogGOPSim options used instead of each trace's own, e.g. \"-L 500 -G 1\"; may be repeated")
    a = ap.parse_args()
    out = (a.out or bl.results_dir() / "event-counts" / f"{time.strftime('%Y%m%d-%H%M%S')}-{bl.machine_info()['hostname']}").resolve()
    out.mkdir(parents=True, exist_ok=True)
    names = a.builds.split(",")
    builds = {n: bl.load_build_manifest(n) for n in set(names) | {"base"}}
    meta = {"argv": sys.argv, "builds": {n: b["commit"] for n, b in builds.items()}, "retry_traces": RETRY_TRACES}
    if (out / "meta.json").exists():
        old = json.loads((out / "meta.json").read_text())
        if any(old["builds"].get(n) not in (None, c) for n, c in meta["builds"].items()):
            sys.exit(f"{out}: its rows are of other builds: use another --out")
        meta["builds"] = {**old["builds"], **meta["builds"]}
    bl.write_json(out / "meta.json", meta)
    rows_path = out / "counts.jsonl"
    rows = [json.loads(l) for l in rows_path.read_text().splitlines()] if rows_path.exists() else []
    done = {(r["method"], r["trace"], " ".join(r["params"]), r["build"]) for r in rows}
    sets = a.sets.split(",")
    unknown = set(sets) - {"retry", "default"}
    if unknown:
        sys.exit(f"unknown sets: {sorted(unknown)}")
    traces = {}
    if "retry" in sets:
        traces.update({n: {**s, "set": "retry"} for n, s in RETRY_TRACES.items()})
    if "default" in sets:
        directory = (a.traces_dir or bl.traces_dir()).resolve()
        traces.update({n: {**s, "set": "default"} for n, s in default_traces(directory).items()})
    cross = [n for n in a.cross_check.split(",") if n]
    if a.params:
        traces = {n: {**s, "params": [p.split() for p in a.params]} for n, s in traces.items()}
    only = a.only.split(",") if a.only else list(traces)
    unknown = (set(only) | set(cross)) - set(traces)
    if unknown:
        sys.exit(f"unknown traces: {sorted(unknown)}; known: {', '.join(traces)}")

    def add(row):
        rows.append(row)
        with open(rows_path, "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps({k: v for k, v in row.items() if k not in ("trace_sha256", "result_sha256")}), flush=True)

    with tempfile.TemporaryDirectory(prefix="count-events-") as tmp:  # only what this run writes
        tmp = Path(tmp)
        counting, queue_counting = {}, {}
        for n in names:
            source, _ = source_of(builds[n])
            counting[n] = compile_copy(n, builds[n], tmp, {SIM: patched(source, ANCHORS)})
        for name in only:
            spec = traces[name]
            path = spec.get("path") or make_schedgen(spec, name, builds, tmp)
            trace_sha = spec.get("sha256") or spec.get("goal_sha256")
            for params in spec["params"]:
                reference = None
                for n in names:
                    key = ("counter", name, " ".join(params), n)
                    if key not in done:
                        plain, _ = simulate(builds[n]["binaries"]["LogGOPSim"], path, params)
                        res, err = simulate(counting[n], path, params)
                        if res["result_sha256"] != plain["result_sha256"]:
                            sys.exit(f"{name} {params} {n}: the counting copy prints other results")
                        m = EVENTS_RE.search(err)
                        if not m:
                            sys.exit(f"{name} {params} {n}: no EVENTS line")
                        taken, calc, send, msg, longest = map(int, m.groups())
                        add({"method": "counter", "set": spec["set"], "trace": name, "params": params, "build": n,
                             "taken": taken, "put_back": calc + send + msg, "put_back_calc": calc,
                             "put_back_send": send, "put_back_msg": msg, "longest_queue": longest,
                             "incomplete": res["incomplete"], "result_sha256": res["result_sha256"],
                             "trace_sha256": trace_sha})
                    row = next(r for r in rows if (r["method"], r["trace"], " ".join(r["params"]), r["build"]) == key)
                    if reference and row["result_sha256"] != reference:
                        print(f"! {name} {params}: {n} prints other results than {names[0]}", flush=True)
                        row["differs_from"] = names[0]
                    reference = reference or row["result_sha256"]
                if name not in cross:
                    continue
                counter = {r["build"]: r for r in rows
                           if r["method"] == "counter" and r["trace"] == name and r["params"] == params}
                upstream = count_verbose(builds["base"]["binaries"]["LogGOPSim"], path, params)
                for n in names:
                    if n == "base" or n.endswith("nogroup"):
                        v = upstream if n == "base" else count_verbose(builds[n]["binaries"]["LogGOPSim"], path, params)
                        agree = all(v[k] == counter[n][k] for k in ("taken", "put_back"))
                        check = {"method": "verbose", **v}
                    else:
                        if n not in queue_counting:
                            source, _ = source_of(builds[n])
                            files = {SIM: source.read_text(),
                                     "ActiveQueue.hpp": patched(source.parent / "ActiveQueue.hpp", []).replace(
                                         QUEUE_ALIAS, COUNTING_QUEUE),
                                     "WaitingOperations.hpp": (source.parent / "WaitingOperations.hpp").read_text()}
                            if (source.parent / "ActiveQueue.hpp").read_text().count(QUEUE_ALIAS) != 1:
                                sys.exit("ActiveQueue.hpp has changed")
                            queue_counting[n] = compile_copy(f"{n}-queue", builds[n], tmp, files)
                        res, err = simulate(queue_counting[n], path, params)
                        m = PUSHES_RE.findall(err)
                        if len(m) != 1 or res["result_sha256"] != counter[n]["result_sha256"]:
                            sys.exit(f"{name} {params} {n}: queue-counting copy: {len(m)} PUSHES lines or other results")
                        v = {"taken": int(m[0][0]), "longest_queue": int(m[0][1])}
                        successes = counter[n]["taken"] - counter[n]["put_back"]
                        check = {"method": "pushes", **v, "successes": successes,
                                 "successes_upstream_verbose": upstream["taken"] - upstream["put_back"]}
                        agree = (v["taken"] == counter[n]["taken"] and v["longest_queue"] == counter[n]["longest_queue"]
                                 and successes == check["successes_upstream_verbose"])
                    add({**check, "set": spec["set"], "trace": name, "params": params, "build": n, "agrees": agree})
                    if not agree:
                        sys.exit(f"{name} {params} {n}: the second count differs from the counter's")

    md = ["# Operations taken from the event queue", "", "Builds: " + ", ".join(f"{n} {c[:7]}" for n, c in meta["builds"].items()),
          "", "| set | trace | parameters | build | taken | put back | longest queue | finishing times |",
          "|---|---|---|---|---|---|---|---|"]
    last = {(r["trace"], " ".join(r["params"]), r["build"]): r for r in rows if r["method"] == "counter"}
    first_result = {}
    for (trace, params, build), r in last.items():
        ref = first_result.setdefault((trace, params), r["result_sha256"])
        state = ("same" if r["result_sha256"] == ref else "DIFFER") + (", messages unmatched" if r["incomplete"] else "")
        md.append(f"| {r['set']} | {trace} | {params or 'default'} | {build} | {r['taken']:,} | {r['put_back']:,} | "
                  f"{r['longest_queue']:,} | {state} |")
    checks = [r for r in rows if r["method"] != "counter"]
    md += ["", f"Counted a second way: {len(checks)} rows, {sum(r['agrees'] for r in checks)} agree."]
    (out / "counts.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    print(out)


if __name__ == "__main__":
    main()
