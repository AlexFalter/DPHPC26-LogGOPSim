#!/usr/bin/env python3
"""The recorded trace of recorded_fields.py on networks with fewer links between the switches.

usage: recorded_congestion.py --first RESULT_DIR --work DIR --build DIR [--seeds 10] [--jobs 1] [--out DIR]

--first  result directory of recorded_fields.py; its checksums say which files and which htsim were used
--work   its --work directory, with legacy.bin and ours-fields.bin; the logs go into new folders there
--build  build of this repository with -DBUILD_ATLAHS=ON, as for recorded_fields.py

Same files, simulator, seeds and queues as the first test; only the topology changes, to the two others that ATLAHS
ships for 16 GPUs: 2 and 1 uplinks instead of 4 for the 4 GPUs of each leaf switch (leaf_spine_16_2os, _4os). Their
links also have 1,000 ns latency instead of 1, so compare the two encodings on one topology, not the topologies.
Both topologies were chosen before the first run, and all runs are reported.

Each run is added to runs.jsonl, so the script can be started again with the same --out to do the rest. Runs that were
killed from outside (negative exit code: Linux ran out of memory) stay in the file and are repeated; the last entry counts.
On leaf_spine_16_4os a simulation needs up to 14 GB, so 16 GB are enough for one at a time only (--jobs 1).
Finishing times are simulated, so other programs on the machine do not change them.

traffic.json: bytes sent between each pair of nodes and received by each GPU with either encoding, counted in the text with
the fields. The simulator puts GPU g of node n at place 4n+g, and a switch has four places, so a node's GPUs share one.
"""
import argparse
import collections
import concurrent.futures
import json
import re
import subprocess
import sys
import threading
from pathlib import Path

from recorded_fields import GOAL, digest, simulate

TOPOLOGIES = ["leaf_spine_16_2os", "leaf_spine_16_4os"]
INPUTS = {"tags": ("legacy", "legacy.bin"), "fields": ("ours, fields", "ours-fields.bin")}


def traffic(goal):
    """Upstream delivers a message to the GPU with the sender's index (tags), the fields name the receiving GPU."""
    send = re.compile(r" send (\d+)b to (\d+) .*?\bgpu_id (\d+) peer_gpu_id (\d+)")
    nodes, gpus = collections.Counter(), {"tags": collections.Counter(), "fields": collections.Counter()}
    rank = None
    with open(goal) as lines:
        for line in lines:
            if line.startswith("rank "):
                rank = int(line.split()[1])
            elif " send " in line:
                size, to, gpu, peer = map(int, send.search(line).groups())
                nodes[rank, to] += size
                gpus["tags"][to, gpu] += size
                gpus["fields"][to, peer] += size
    return {"bytes_between_nodes": [{"from": a, "to": b, "bytes": n} for (a, b), n in sorted(nodes.items()) if n],
            "bytes_received": [{"encoding": e, "node": a, "gpu": b, "bytes": n} for e, c in gpus.items() for (a, b), n in sorted(c.items())]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("first", "work", "build", "out"):
        ap.add_argument(f"--{name}", type=lambda p: Path(p).resolve(), required=True)
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--jobs", type=int, default=1, help="simulations at once; each needs up to 14 GB of memory")
    a = ap.parse_args()
    first = json.loads((a.first / "result.json").read_text())
    htsim = a.build / "atlahs-htsim/datacenter/htsim_ndp"
    if digest(htsim) != first["sha256"]["htsim_ndp"]:
        sys.exit("another htsim than in the first test")
    known = {f["file"]: f["sha256"] for f in first["files"]}
    for file, path in INPUTS.values():
        if digest(a.work / path) != known[file]:
            sys.exit(f"{path} is not the file of the first test")

    a.out.mkdir(parents=True, exist_ok=True)
    topologies = {t: a.build / f"atlahs-htsim/datacenter/topologies/{t}.topo" for t in TOPOLOGIES}
    (a.out / "setup.json").write_text(json.dumps({
        "first": a.first.name, "recording": first["recording"], "commit": first["commit"], "fork": first["fork"],
        "sha256": {"htsim_ndp": digest(htsim)} | {t: digest(p) for t, p in topologies.items()}}, indent=1) + "\n")
    if not (a.out / "traffic.json").exists():
        (a.out / "traffic.json").write_text(json.dumps(traffic(a.work / "fields" / GOAL), indent=1) + "\n")
    log = a.out / "runs.jsonl"
    runs = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    done = {(r["topology"], r["input"], r["seed"]) for r in runs if r["exit_code"] >= 0}
    lock = threading.Lock()

    def job(j):
        topology, name, seed = j
        attempt = 1 + sum((r["topology"], r["input"], r["seed"]) == j for r in runs)
        folder = a.work / (topology if attempt == 1 else f"{topology}-attempt{attempt}")  # keeps the earlier logs
        folder.mkdir(exist_ok=True)
        r = {"topology": topology} | simulate(htsim, topologies[topology], name, a.work / INPUTS[name][1], seed, folder)
        with lock, open(log, "a") as f:
            f.write(json.dumps(r) + "\n")

    jobs = [(t, n, s) for s in range(1, a.seeds + 1) for t in TOPOLOGIES for n in INPUTS]
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(job, [j for j in jobs if j not in done]))
    print("finished")


if __name__ == "__main__":
    main()
