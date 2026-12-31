#!/usr/bin/env python3
"""Do our simulations equal upstream's with other LogGOPS parameters than the defaults? Nothing is timed.

usage: other_parameters.py --builds DIR --traces DIR --out FILE.json [--jobs 4]

Runs upstream (legacy file) and the final build (legacy file; new file) on every trace below with every set of
parameters, and compares the finishing times and the timeline (-V: start and end of every operation) by hash,
as check_correctness.py does for the defaults. Exit status 1 if any of ours differs.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import benchlib as bl  # noqa: E402
from check_correctness import Timeline  # noqa: E402

PARAMETERS = {  # G <= g and O <= o: otherwise upstream's cost of a 0-byte message wraps around (README.md, bug 4)
    "rendezvous": dict(L=500, o=200, g=50, G=1, O=1, S=1000),      # most messages wait for the receiver
    "eager": dict(L=10000, o=0, g=3000, G=2, O=0, S=2000000000),   # none does, and the CPU costs nothing
    "slow CPU": dict(L=1000, o=5000, g=0, G=0, O=2, S=8192),       # operations wait for the CPU, never for the NIC
    "slow NIC": dict(L=1, o=1, g=20000, G=10, O=0, S=65535),       # operations wait for the NIC
}
TRACES = ["atlahs_dlrm_4_rt-p4-n1.6676e4", "atlahs_cloverleaf_8-p8-n1.32846e5", "atlahs_lammps_64-p64-n1.01853e6",
          "atlahs_openmx_32-p32-n1.38822e6", "atlahs_icon_64-p64-n3.09815e6", "atlahs_grok_32-p32-n4.0616e6",
          "stencil3d-p64-n1e6", "stencil3d-p64-n1e6-custom", "stencil3d-p64-n1e6-wide", "alltoall-p64-n1e6",
          "allreduce_rd-p64-n1e6", "allreduce_ring-p64-n1e6", "moe_alltoall-p32-n1e6", "pipeline_1f1b-p16-n1e6",
          "dp_nccl-p16-n1e6"]
VERSIONS = [("upstream", "base", "legacy"), ("ours, legacy file", "final", "legacy"), ("ours, new file", "final", "final")]


def simulate(args, build, path, parameters):
    timeline = Timeline()
    with tempfile.TemporaryDirectory(prefix="jit-") as cache:
        command = [str(args.builds / build / "LogGOPSim"), "-f", str(path), "-V", timeline.path,
                   *(x for k, v in parameters.items() for x in (f"-{k}", str(v)))]
        try:
            p = subprocess.run(command, env={**os.environ, "LOGGOPSIM_JIT_CACHE": cache}, capture_output=True, text=True, timeout=1800)
            status = p.returncode
            parsed = bl.parse_loggopsim(p.stdout, p.stderr)
        except subprocess.TimeoutExpired:
            status, parsed = "timeout", {}
        finally:
            digest = timeline.finish()
    return {"exit": status, "result": parsed.get("result_sha256"), "events": parsed.get("events"), "max_time": parsed.get("max_time"),
            "timeline": digest, "timeline_bytes": timeline.bytes, "incomplete": bool(parsed.get("incomplete"))}


def cell(args, trace, name):
    schema = "" if trace.endswith(("-custom", "-wide")) else "-inferred"
    runs = {label: simulate(args, build, args.traces / f"{trace}{schema}.{kind}.bin", PARAMETERS[name]) for label, build, kind in VERSIONS}
    ref = runs["upstream"]
    usable = ref["exit"] == 0 and not ref["incomplete"] and ref["timeline"]
    same = {label: bool(usable) and all(r[k] == ref[k] for k in ("exit", "result", "events", "timeline"))
            for label, r in runs.items() if label != "upstream"}
    print(f"{trace} | {name} | max_time {ref['max_time']} | "
          + (" | ".join(f"{k}: {'same' if v else 'DIFFERENT'}" for k, v in same.items()) if usable else "NO REFERENCE"), flush=True)
    return {"trace": trace, "parameters": name, **PARAMETERS[name], "usable": bool(usable), "same": same, "runs": runs}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--builds", type=Path, required=True)
    parser.add_argument("--traces", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.out.exists():
        sys.exit(f"{args.out} exists")
    with ThreadPoolExecutor(args.jobs) as pool:
        cells = list(pool.map(lambda c: cell(args, *c), [(t, n) for t in TRACES for n in PARAMETERS]))
    commits = {b: json.loads((args.builds / b / "bench-build.json").read_text()).get("commit") for b in ("base", "final")}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"commits": commits, "cells": cells}, indent=1) + "\n")
    compared = [s for c in cells if c["usable"] for s in c["same"].values()]
    print(f"{sum(compared)} of {len(compared)} simulations equal upstream's; without a reference: {sum(not c['usable'] for c in cells)} cells")
    sys.exit(0 if all(compared) else 1)


if __name__ == "__main__":
    main()
