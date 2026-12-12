#!/usr/bin/env python3
"""Time each conversion pass of one GOAL trace in the ways txt2bin reads its input (--read).

    auto             the default: scan-cpu, or parse-once if the scan cannot read the input
    parse-once       parse once and keep the ranks in a temporary file
    parse-each-pass  parse in every pass
    scan-cpu         scan once on CPU threads and read every pass from the scanned columns, or scan
                     window by window into columns in temporary files if they would not fit the
                     memory limit
    scan-gpu         the same on the GPU, scanning to disk on CPU threads
    scan-disk        not a txt2bin mode: scan-cpu with the scan to disk forced
                     (TXT2BIN_FORCE_DISK_SCAN), even if the columns would fit

Pass times come from timestamped --progress lines, so they include little more than the pass.
On Linux, peak is the highest sampled anonymous RSS (every 20 ms), excluding file-backed pages.
On macOS, peak is the maximum total RSS, including file-backed pages. Every run must write the
same bytes, and an explicitly requested scan must succeed. The last part of each row says how the
input was read. The memory limit also bounds the dictionary pass, which can change the output,
so runs to compare share one.

usage: conversion_passes.py GOAL [--config FIELDS.toml] [--threads 1,4] [--read MODE,...]
                            [--memory-limit BYTES] [--temporary-directory DIR] [--build-dir build]
"""

import argparse
import hashlib
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

MODES = ["parse-once", "parse-each-pass", "scan-cpu", "scan-gpu", "scan-disk"]


def sample_anonymous_memory(pid, peak):
    """Keeps peak[0] at the most anonymous bytes /proc shows for the process, until it exits."""
    status = Path(f"/proc/{pid}/status")
    while True:
        try:
            for line in status.read_text().splitlines():
                if line.startswith("RssAnon:"):
                    peak[0] = max(peak[0], int(line.split()[1]) * 1024)
        except (FileNotFoundError, ProcessLookupError):
            return
        time.sleep(0.02)


def run(txt2bin, goal, config, output, read, threads, options):
    """Seconds in all and per pass by phase name, how the input was read, and the peak resident bytes."""
    start = time.monotonic()
    env = None
    if read == "scan-disk":
        read, env = "scan-cpu", {**os.environ, "TXT2BIN_FORCE_DISK_SCAN": "1"}
    process = subprocess.Popen([txt2bin, "-i", goal, "-o", output, "--config", config, "--read", read,
                                "--progress", "--report-schema", "-t", str(threads), *options],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    anonymous = [0]
    sampler = None
    if Path("/proc/self/status").exists():
        sampler = threading.Thread(target=sample_anonymous_memory, args=(process.pid, anonymous), daemon=True)
        sampler.start()
    passes, phase_start, reading = {}, start, ""
    for line in process.stdout:
        now = time.monotonic()
        if line.startswith("Progress 100% - "):
            passes[line.split(" - ")[1].rsplit(" rank", 1)[0]] = now - phase_start
            phase_start = now
        elif line.startswith("Input "):
            reading = line.strip()
    errors = process.stderr.read()
    # wait4 rather than wait, for the resources of this process alone.
    _, status, usage = os.wait4(process.pid, 0)
    elapsed = time.monotonic() - start
    process.returncode = os.waitstatus_to_exitcode(status)
    if process.returncode != 0:
        sys.exit(f"txt2bin failed: {errors}")
    if sampler:
        sampler.join()
        peak = anonymous[0]
    else:
        peak = usage.ru_maxrss
    return elapsed, passes, reading, peak


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("goal", type=Path)
    parser.add_argument("--config", type=Path, help="TOML with the trace's custom fields (default: none)")
    parser.add_argument("--threads", default="1,4", help="comma-separated thread counts")
    parser.add_argument("--read", default=",".join(MODES), help="comma-separated ways to read the input")
    parser.add_argument("--memory-limit", help="txt2bin --memory-limit (default: its own)")
    parser.add_argument("--temporary-directory", type=Path, help="for the output and txt2bin's temporary files")
    parser.add_argument("--build-dir", type=Path, default=Path("build"))
    args = parser.parse_args()
    options = ["--memory-limit", args.memory_limit] if args.memory_limit else []
    digests = set()
    with tempfile.TemporaryDirectory(dir=args.temporary_directory) as directory:
        config = Path(directory) / "fields.toml"
        config.write_text(args.config.read_text() if args.config else "")
        for read in args.read.split(","):
            for threads in [int(count) for count in args.threads.split(",")]:
                output = Path(directory) / "output.bin"
                total, passes, reading, peak = run(args.build_dir / "txt2bin", args.goal, config, output, read, threads,
                                                   options + ["--temporary-directory", directory])
                # Large outputs must not have to fit in the benchmark process's memory.
                digest = hashlib.sha256()
                with output.open("rb") as binary:
                    for chunk in iter(lambda: binary.read(1 << 20), b""):
                        digest.update(chunk)
                digests.add(digest.hexdigest())
                print(f"{read:15} threads={threads:<3} total={total:7.2f}s  peak={peak / 1e9:5.2f}GB  " +
                      "  ".join(f"{phase}={seconds:.2f}s" for phase, seconds in passes.items()) + f"  | {reading}",
                      flush=True)
                if read.startswith("scan") and not reading.startswith("Input scanned once"):
                    sys.exit(f"--read={read} fell back to parsing; see the warning above")
    if len(digests) != 1:
        sys.exit("the outputs differ")
    print("All outputs are identical.")


if __name__ == "__main__":
    main()
