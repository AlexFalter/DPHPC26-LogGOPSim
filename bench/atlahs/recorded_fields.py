#!/usr/bin/env python3
"""A recorded trace with ATLAHS's eight custom fields against the same trace with the decimal tag.

usage: recorded_fields.py --sqlite DIR --atlahs FORK --build DIR --work DIR [--seeds 10] [--jobs 2] [--out DIR]

--sqlite  Nsight SQLite exports of the recording: Llama 7B on 4 nodes with 16 GPUs, the four reports listed
          with their checksums in tests/data/atlahs_recorded_traces.json of commit 52351b2. The section
          "Recorded-trace comparison" of src/simulators/atlahs/README.md there says how to download and
          export them (nsys export --type=sqlite; about 0.8 GB)
--atlahs  checkout of the fork (branch loggopsim-trace-reader)
--build   build of this repository with -DBUILD_ATLAHS=ON (txt2bin, atlahs-htsim)
--work    new directory for the GOAL text and the binaries (about 2 GB); kept
--out     default: bench/results/atlahs-recorded

What it does: the fork's generator writes the recording twice, with --explicit-fields and with --unique-nic,
which is upstream's encoding, byte for byte. Tags above 32 bits are renumbered in order, as everywhere in
bench/. txt2bin converts: legacy (tags), ours (tags) and ours (fields). Then the fork's htsim runs the legacy
file and the one with fields with the same seeds, topology and queues, so only the encoding differs: with
fields, each message goes to the GPU that was recorded, with the legacy file to the one with the sender's index.
Finishing times are simulated, so other programs on the machine do not change them; wall_s is only for planning.

Writes result.json into a new directory *-recorded-fields: files (bytes, operations), field widths, the messages
whose receiving GPU has another index than the sending one, and the runs.
Needs numpy, scipy, pyyaml and tqdm for the generator.
"""
import argparse
import concurrent.futures
import datetime
import hashlib
import json
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
GOAL = "InterNode_MicroEvents_Dependency.goal"
FIELDS = ["gpu_id", "communicator_id", "channel_id", "sequence_id", "message_kind", "chunk_id", "stream_id", "peer_gpu_id"]


def digest(path):
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def run(cmd, log, cwd=None):
    start = time.monotonic()
    with open(log, "w") as out:
        code = subprocess.run([str(c) for c in cmd], cwd=cwd, stdout=out, stderr=subprocess.STDOUT).returncode
    if code:
        sys.exit(f"exit {code}: {' '.join(map(str, cmd))}; see {log}")
    print(f"{Path(log).stem}: {time.monotonic() - start:.0f} s", flush=True)


def messages(goal):
    """Sends of the text with fields, and those whose receiving GPU has another index than the sending one."""
    pattern = re.compile(rb"send \d+b to \d+ .*?gpu_id (\d+) peer_gpu_id (\d+)")
    sends = other = 0
    with open(goal, "rb") as f:
        for line in f:
            m = pattern.search(line)
            if m:
                sends, other = sends + 1, other + (m[1] != m[2])
    return {"sends": sends, "other_gpu_index": other}


def simulate(htsim, topology, name, binary, seed, work):
    log = work / f"htsim-{name}-seed{seed}.log"
    cmd = [htsim, "-goal", binary, "-topo", topology, "-nodes", 16, "-strat", "ecmp_host", "-paths", 128,
           "-q", 1000000, "-seed", seed]
    start = time.monotonic()
    with open(log, "w") as out:
        code = subprocess.run([str(c) for c in cmd], stdout=out, stderr=subprocess.STDOUT).returncode
    text = log.read_text(errors="replace")
    hosts = [int(t) for _, t in re.findall(r"^Host\s+(\d+):\s*(\d+)\s*$", text, re.MULTILINE)]
    ok = code == 0 and len(hosts) == 4 and "LGS terminates!" in text and "queue on host" not in text
    print(f"{name} seed {seed}: {'ok' if ok else 'INCOMPLETE'} {max(hosts, default=0)} ns", flush=True)
    return {"input": name, "seed": seed, "status": "ok" if ok else "incomplete", "exit_code": code,
            "finish_ns": max(hosts, default=None), "host_finish_ns": hosts, "wall_s": round(time.monotonic() - start, 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("sqlite", "atlahs", "build", "work"):
        ap.add_argument(f"--{name}", type=lambda p: Path(p).resolve(), required=True)
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--jobs", type=int, default=2, help="simulations at once; each needs up to 6 GB of memory")
    ap.add_argument("--commit", required=True, help="commit of this repository that --build was made from")
    ap.add_argument("--out", type=Path, default=BENCH / "results" / "atlahs-recorded")
    a = ap.parse_args()
    work = a.work
    work.mkdir(parents=True)  # never into an old one
    generator = a.atlahs / "goal_gen/ai/nccl_goal_generator"
    htsim, txt2bin = a.build / "atlahs-htsim/datacenter/htsim_ndp", a.build / "txt2bin"
    topology = a.build / "atlahs-htsim/datacenter/topologies/leaf_spine_16_1os.topo"

    toml = work / "fields.toml"
    toml.write_text("".join(f'[[custom]]\nname = "{f}"\ntype = "unsigned"\n\n' for f in FIELDS))
    none = work / "no-fields.toml"
    none.write_text("# standard fields only\n")
    for name, option in (("tags", "--unique-nic"), ("fields", "--explicit-fields")):
        run([sys.executable, "get_traced_events.py", "-i", a.sqlite, "-o", work / name, option, "--zero-red-copy", "-q"],
            work / f"generate-{name}.log", cwd=generator)
    run([sys.executable, BENCH / "atlahs/renumber_tags.py", work / "tags" / GOAL, work / "tags.goal",
         "--report", work / "tags.json"], work / "renumber.log")
    files = {}
    for name, goal, options in (("legacy", work / "tags.goal", ["--format", "legacy", "--config", none]),
                                ("ours, tags", work / "tags.goal", ["--config", none, "--report-schema"]),
                                ("ours, fields", work / "fields" / GOAL, ["--config", toml, "--report-schema"])):
        stem = name.replace(", ", "-")
        run([txt2bin, "-i", goal, "-o", work / f"{stem}.bin", *options], work / f"convert-{stem}.log")
        files[name] = work / f"{stem}.bin"
    report = (work / "convert-ours-fields.log").read_text()
    operations = int(re.search(r"nodes: (\d+)", report).group(1))
    # field, range, wildcard, encoding, bits, offset; a constant field has 0 bits
    bits = {m[1]: int(m[2]) for m in re.finditer(r"^(\w+)\s+-?\d+\.\.-?\d+\s.*\s(\d+)\s+\d+\s*$", report, re.MULTILINE)}

    jobs = [(name, files[file], seed) for seed in range(1, a.seeds + 1)
            for name, file in (("tags", "legacy"), ("fields", "ours, fields"))]
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        runs = list(pool.map(lambda j: simulate(htsim, topology, *j, work), jobs))

    out = a.out / f"{datetime.datetime.now():%Y%m%d-%H%M%S}-{socket.gethostname()}-recorded-fields"
    out.mkdir(parents=True)
    fork = subprocess.run(["git", "-C", a.atlahs, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    (out / "result.json").write_text(json.dumps({
        "recording": "Llama7B_N4_GPU16_TP1_PP1_DP16_BS32", "commit": a.commit, "fork": fork,
        "inputs": {p.name: digest(p) for p in sorted(a.sqlite.glob("*.sqlite"))},
        "sha256": {"txt2bin": digest(txt2bin), "htsim_ndp": digest(htsim), "topology": digest(topology)},
        "topology": topology.name, "tags": json.loads((work / "tags.json").read_text()) | {"input": "", "output": ""},
        "files": [{"file": name, "bytes": p.stat().st_size, "operations": operations, "sha256": digest(p)}
                  for name, p in files.items()]
        + [{"file": f"text, {n}", "bytes": g.stat().st_size, "operations": operations, "sha256": digest(g)}
           for n, g in (("tags", work / "tags" / GOAL), ("fields", work / "fields" / GOAL))],
        "fields": [{"field": f, "bits": b, "custom": int(f in FIELDS)} for f, b in bits.items()],
        "messages": messages(work / "fields" / GOAL), "runs": runs}, indent=1) + "\n")
    print(out)
    for name in ("tags", "fields"):
        t = sorted(r["finish_ns"] for r in runs if r["input"] == name and r["status"] == "ok")
        print(name, len(t), "runs", t[:1], t[-1:])


if __name__ == "__main__":
    main()
