#!/usr/bin/env python3
"""Runs a command under an enforced memory limit, without root.

Two ways to get a limit: a job step with its own --mem inside a Slurm job ('srun'), or a transient
systemd scope in the user's session ('systemd'). Either can be present and still enforce nothing:
WSL's systemd-run accepts MemoryMax and ignores it, because its memory controller belongs to
cgroup v1. detect() therefore runs two test programs under a small limit and accepts a method only
if the program that fits finishes and the one that does not fit is killed.

The command is not started by srun or systemd-run directly but by this file, running inside the
limit: srun's own process says nothing about the command's memory, and starting a step takes time
that does not belong to the command. The helper measures the command exactly like an unlimited run
(benchlib.run_measured) and also reports the limit its cgroup really has.

usage as a program: memlimit.py                  which method works on this machine
                    memlimit.py --run SPEC.json  internal: the helper inside the limit
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchlib as bl  # noqa: E402

START_TIMEOUT_S = 90  # a job step that has not started by then never will (srun waits forever)
PROBE_LIMIT_MB, PROBE_FITS_MB, PROBE_TOO_BIG_MB = 256, 64, 512


def _srun(limit_mb):
    # --overlap: share the CPUs and the memory that the batch script's own step already holds.
    return ["srun", "--overlap", "--ntasks=1", f"--cpus-per-task={len(os.sched_getaffinity(0))}", "--cpu-bind=none",
            "--quiet", "--export=ALL", f"--mem={limit_mb}M"]


def _systemd(limit_mb):
    return ["systemd-run", "--user", "--scope", "--quiet", "-p", f"MemoryMax={limit_mb}M", "-p", "MemorySwapMax=0", "--"]


def candidates():
    """(method, why it cannot work here or None), best first."""
    in_job = bool(os.environ.get("SLURM_JOB_ID"))
    yield "srun", None if in_job and shutil.which("srun") else "not inside a Slurm job"
    yield "systemd", None if shutil.which("systemd-run") else "no systemd-run"


def run(method, limit_mb, cmd, env=None, cpus=None, membind=None, timeout=None, stdout_path=None, stderr_path=None,
        scratch=None):
    """benchlib.run_measured under a limit. Adds oom_killed, limit_method, limit_mb and cgroup."""
    prefix = {"srun": _srun, "systemd": _systemd}[method](limit_mb)
    with tempfile.TemporaryDirectory(prefix="memlimit-", dir=scratch) as tmp:
        spec, result, log = Path(tmp) / "spec.json", Path(tmp) / "result.json", Path(tmp) / "log"
        spec.write_text(json.dumps({
            "cmd": [str(c) for c in cmd], "env": env, "cpus": cpus, "membind": membind, "timeout": timeout,
            "stdout_path": str(stdout_path) if stdout_path else None,
            "stderr_path": str(stderr_path) if stderr_path else None, "result": str(result)}))
        with open(log, "wb") as out:
            try:
                code = subprocess.run(prefix + [sys.executable, str(Path(__file__).resolve()), "--run", str(spec)],
                                      stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                                      timeout=(timeout or 24 * 3600) + START_TIMEOUT_S).returncode
            except subprocess.TimeoutExpired:
                code = None
        said = log.read_text(errors="replace")[-2000:]
        if result.exists():
            res = json.loads(result.read_text())
        else:  # the helper died as well (the whole cgroup was killed), or never started
            res = {k: None for k in ("wall_ns", "utime_s", "stime_s", "maxrss_kb", "minflt", "majflt", "inblock", "nvcsw",
                                     "nivcsw", "peak_rss_anon_kb", "peak_rss_file_kb", "peak_vmrss_kb", "peak_swap_kb")}
            text = said.lower().replace("-", " ")
            res.update(exit_code=code if code is not None else -1, timed_out=code is None, cgroup=None,
                       oom_killed=code in (-9, 137) or "oom" in text or "out of memory" in text)
    res.update(limit_method=method, limit_mb=limit_mb, launcher_exit_code=code, launcher_output=said or None)
    return res


def detect(scratch=None):
    """(method or None, {method: what the test showed})."""
    tests = {}
    fill = "import sys; b = bytearray(int(sys.argv[1]) << 20); b[::4096] = b'x' * len(b[::4096]); print('filled')"
    for method, problem in candidates():
        if problem:
            tests[method] = problem
            continue
        fits, big = (run(method, PROBE_LIMIT_MB, [sys.executable, "-c", fill, str(mb)], timeout=START_TIMEOUT_S, scratch=scratch)
                     for mb in (PROBE_FITS_MB, PROBE_TOO_BIG_MB))
        if fits["exit_code"] != 0:
            tests[method] = f"cannot start a command: {(fits['launcher_output'] or 'exit ' + str(fits['exit_code'])).strip()[-300:]}"
        elif not big["oom_killed"]:
            tests[method] = f"not enforced: {PROBE_TOO_BIG_MB} MiB fitted into a limit of {PROBE_LIMIT_MB} MiB"
        else:
            tests[method] = "enforced"
            return method, tests
    return None, tests


# ---------------------------------------------------------------- inside the limit

def own_cgroup():
    """The tightest memory limit that applies to this process, with its peak and its OOM kills."""
    found = {"limit_bytes": None, "path": None, "peak_bytes": None, "oom_kills": None}
    for line in (bl._read("/proc/self/cgroup", "") or "").splitlines():
        hierarchy, controllers, path = line.split(":", 2)
        if hierarchy == "0":
            root, names = Path("/sys/fs/cgroup"), ("memory.max", "memory.peak", "memory.events")
        elif "memory" in controllers.split(","):
            root, names = Path("/sys/fs/cgroup/memory"), ("memory.limit_in_bytes", "memory.max_usage_in_bytes", "memory.oom_control")
        else:
            continue
        group = root / path.lstrip("/")
        while True:
            text = bl._read(group / names[0], "") or ""
            if text.isdigit() and int(text) < 1 << 60 and (found["limit_bytes"] is None or int(text) < found["limit_bytes"]):
                events = dict(l.split() for l in (bl._read(group / names[2], "") or "").splitlines() if len(l.split()) == 2)
                peak = bl._read(group / names[1])
                found = {"limit_bytes": int(text), "path": str(group), "peak_bytes": int(peak) if peak else None,
                         "oom_kills": int(events.get("oom_kill", 0))}
            if group == root or root not in group.parents:
                break
            group = group.parent
    return found


def run_inside(spec):
    before = own_cgroup()
    res = bl.run_measured(spec["cmd"], env=spec["env"], cpus=spec["cpus"], membind=spec["membind"], timeout=spec["timeout"],
                          stdout_path=spec["stdout_path"], stderr_path=spec["stderr_path"])
    res["cgroup"] = own_cgroup()
    kills = (res["cgroup"]["oom_kills"] or 0) - (before["oom_kills"] or 0)
    res["oom_killed"] = kills > 0 or (res["exit_code"] in (-9, 137) and not res["timed_out"])
    bl.write_json(spec["result"], res)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--run":
        run_inside(json.loads(Path(sys.argv[2]).read_text()))
    elif len(sys.argv) == 1:
        method, tests = detect()
        for name, text in tests.items():
            print(f"{name}: {text}")
        print(f"memory limits: {method or 'none can be enforced here'}")
        sys.exit(0 if method else 1)
    else:
        sys.exit(__doc__)
