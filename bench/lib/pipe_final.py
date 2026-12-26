#!/usr/bin/env python3
"""Adds the version-4 file of a generated trace whose GOAL text is not kept, without writing that text:
the generator writes into a FIFO that the final build's txt2bin reads (for stencil3d with 1e8
operations the text is 8 GB). Every other trace gets its version-4 file from gen_traces.py.

usage: pipe_final.py --trace ID [--traces-dir DIR] [--min-free-gb G]

The trace must be in DIR/manifest.json, made by goalgen (gen_traces.py made its legacy file from the
same text). The bytes sent must have the size (and, if the text is still there, the SHA-256) recorded
for that text, otherwise the generator has changed and the script fails. A pipe can be read only once,
so txt2bin keeps the parsed ranks in a temporary file in DIR (--read=parse-once); the file written is
the same as from a regular file. The manifest entry is extended as gen_traces.py does it, and the
manifest found at the start is copied to DIR/logs first. An existing version-4 file is never replaced.
"""
from __future__ import annotations

import argparse
import errno
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "workloads"))
import benchlib as bl  # noqa: E402
import gen_traces  # noqa: E402
import goalgen  # noqa: E402


class Counted:
    """The pipe, with the size and hash of what went through it."""

    def __init__(self, out):
        self.out, self.bytes, self.sha = out, 0, hashlib.sha256()

    def write(self, text):
        data = text.encode("ascii")
        self.bytes += len(data)
        self.sha.update(data)
        self.out.write(data)


def open_fifo(path, reader):
    """Opens the write end once txt2bin has opened the read end; fails if it ends before that."""
    while True:
        try:
            fd = os.open(path, os.O_WRONLY | os.O_NONBLOCK)
            break
        except OSError as e:
            if e.errno != errno.ENXIO or reader.poll() is not None:
                raise RuntimeError("txt2bin did not open its input") from e
            time.sleep(0.01)
    fcntl.fcntl(fd, fcntl.F_SETFL, fcntl.fcntl(fd, fcntl.F_GETFL) & ~os.O_NONBLOCK)
    return os.fdopen(fd, "wb", buffering=1 << 22)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trace", required=True)
    ap.add_argument("--traces-dir", type=Path)
    ap.add_argument("--min-free-gb", type=float, default=30.0, help="refuse if less would remain on the real drive")
    a = ap.parse_args()
    directory = (a.traces_dir or bl.traces_dir()).resolve()
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    entry = manifest["traces"].get(a.trace)
    if not entry or entry.get("status") != "ok" or entry.get("generation", {}).get("generator") != "goalgen":
        sys.exit(f"{a.trace}: not a generated trace with status ok in {manifest_path}")
    if entry.get("generator_version") != goalgen.VERSION:
        sys.exit(f"{a.trace}: made by generator version {entry.get('generator_version')}, this is {goalgen.VERSION}")
    goal_bytes = entry.get("goal_bytes") or entry["files"].get("goal", {}).get("bytes")
    if not goal_bytes:
        sys.exit(f"{a.trace}: the manifest does not record the size of its GOAL text")
    gen, schema = entry["generation"], entry["spec"]["schema"]
    path, report = directory / f"{a.trace}.final.bin", directory / f"{a.trace}.final.schema.txt"
    if path.exists() or report.exists():
        sys.exit(f"{path.name} or {report.name} exists: not replacing it")
    # The version-4 file and the temporary file of parsed ranks are each well below the legacy file.
    drive = gen_traces.real_drive(directory)
    free, need = shutil.disk_usage(drive).free, 2 * entry["files"]["legacy"]["bytes"]
    if free - need < a.min_free_gb * 1e9:
        sys.exit(f"refusing: up to {need / 1e9:.1f} GB needed, {free / 1e9:.1f} GB free on {drive}, "
                 f"{a.min_free_gb:g} GB must remain (--min-free-gb)")
    build = bl.load_build_manifest("final")
    logs = directory / "logs" / f"{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"
    logs.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(manifest_path, logs / "manifest.before.json")

    tmp = Path(tempfile.mkdtemp(prefix="pipe-", dir=directory))
    fifo = tmp / "goal.fifo"
    os.mkfifo(fifo)
    cmd = [build["binaries"]["txt2bin"], "-i", str(fifo), "-o", str(path), "--format", "self-describing",
           "--config", str(bl.fields_toml(schema, "config")), "--report-schema", "--read", "parse-once",
           "--temporary-directory", str(tmp)]
    done = False
    try:
        start = bl.clock_ns()
        with open(logs / f"{a.trace}.final.out", "w") as out, open(logs / f"{a.trace}.final.err", "w") as err:
            reader = subprocess.Popen(cmd, stdout=out, stderr=err)
            try:
                with open_fifo(fifo, reader) as pipe:
                    sent = Counted(pipe)
                    sent.write(f"num_ranks {gen['ranks']}\n\n")
                    generate = goalgen.WORKLOADS[gen["workload"]][0]
                    for rank in range(gen["ranks"]):
                        emitter = goalgen.Emitter(rank, schema, gen["seed"], sent)
                        generate(emitter, gen["ranks"], gen["iterations"], gen["params"])
                        emitter.close()
                        print(f"rank {rank + 1}/{gen['ranks']}, {sent.bytes / 1e9:.2f} GB sent", flush=True)
                code = reader.wait()
            finally:
                if reader.poll() is None:
                    reader.kill()
                    reader.wait()
        if code:
            raise RuntimeError(f"txt2bin failed ({code}): {(logs / f'{a.trace}.final.err').read_text()[-2000:]}")
        if sent.bytes != goal_bytes:
            raise RuntimeError(f"sent {sent.bytes} bytes of GOAL text, the manifest records {goal_bytes}")
        goal = entry["files"].get("goal")
        if goal and (directory / goal["name"]).exists() and bl.sha256_file(directory / goal["name"]) != sent.sha.hexdigest():
            raise RuntimeError(f"the text sent differs from {goal['name']}")
        shutil.copyfile(logs / f"{a.trace}.final.out", report)
        entry["final_layout"] = gen_traces.check_final_layout(path, report)
        info = bl.parse_self_describing(path)
        counts = (sum(r[0] for r in info["ranks"]), sum(r[1] for r in info["ranks"]))
        if counts != (gen["records"], gen["edges"]):
            raise RuntimeError(f"file has {counts} operations and edges, the trace {(gen['records'], gen['edges'])}")
        entry.setdefault("times", {})["txt2bin_final_pipe_s"] = (bl.clock_ns() - start) / 1e9
        entry["files"]["final"] = {"name": path.name, "bytes": path.stat().st_size, "sha256": bl.sha256_file(path)}
        entry["final_header_sha256"] = hashlib.sha256(info["header"]).hexdigest()
        entry["final_commit"] = build["commit"]
        entry["final_from_pipe"] = {"goal_bytes": sent.bytes, "goal_sha256": sent.sha.hexdigest(), "cmd": cmd}
        bl.write_json(manifest_path, manifest)
        done = True
        print(f"{a.trace}: {path.name}, {path.stat().st_size} bytes, from {sent.bytes} bytes of GOAL text")
    finally:
        if not done:  # only what this run has written
            for p in (path, report):
                if p.exists():
                    p.unlink()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
