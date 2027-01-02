#!/usr/bin/env python3
"""How well general compressors shrink the legacy binary, format version 4 and GOAL text of a trace.

usage: compressibility.py [TRACE_ID ...] [--config bench/configs/dsc.json] [--files NAME=LEGACY,V4[,GOAL]]
                          [--max-legacy-bytes N] [--build final] [--scratch DIR] [--out DIR]
                          [--tools lz4,zstd-3,zstd-19,xz-6] [--forms legacy,v4,goal]
                          [--jobs J | --throughput [--reps R] [--warmup W] [--cpus A,B]]

Inputs as size_breakdown.py; a trace without GOAL text has no "goal" rows. MB = 10^6 bytes.

Size mode (default): every file is compressed and the output is counted from a pipe; no compressed file
is kept and the input is streamed, whatever its size. Sizes do not depend on time, so --jobs may run
several compressors at once (up to about 200 MB of memory each). Writes sizes.jsonl
(line by line, as measured), sizes.csv and sizes.md into a new campaign directory under --out. Totals
are sums of bytes, never means of ratios; MoE 8x8B is also reported apart.

--throughput measures compression and decompression speed, one combination at a time: the compressor's
threads are confined to one CPU, the process that drains its output to another; the input is read into
the page cache before every run (checked with mincore) and the output goes into a pipe that is read
and discarded. Time is CLOCK_MONOTONIC_RAW around start and end of the process, so it includes process
start-up, which matters for small inputs. --reps runs (at least 6, after --warmup unrecorded ones),
round-robin over all combinations of a trace. The compressed input of the decompression runs is a
temporary file of this run. Speeds are uncompressed MB per second; 95% CI of the median from order
statistics (benchlib.median_ci). Writes throughput.jsonl (one line per run), throughput.md and
machine.json.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import size_breakdown as sb  # noqa: E402
from size_breakdown import bl  # noqa: E402

# name: (program, level flags)
TOOLS = {"lz4": ("lz4", []), "zstd-3": ("zstd", ["-3"]), "zstd-19": ("zstd", ["-19"]), "xz-6": ("xz", ["-6"])}
FORMS = ("legacy", "v4", "goal")
# Variables that would silently change what the commands above do.
TOOL_VARIABLES = ("LZ4_CLEVEL", "LZ4_NBWORKERS", "ZSTD_CLEVEL", "ZSTD_NBTHREADS", "XZ_OPT", "XZ_DEFAULTS")
ENV = {k: v for k, v in os.environ.items() if k not in TOOL_VARIABLES}


def compress_command(tool, path):
    program, level = TOOLS[tool]
    return [program, *level, "-q", "-c", str(path)]


def decompress_command(tool, path):
    return [TOOLS[tool][0], "-d", "-q", "-c", str(path)]


def versions(tools):
    out = {}
    for program in sorted({TOOLS[t][0] for t in tools}):
        r = subprocess.run([program, "--version"], capture_output=True, text=True, check=True, env=ENV)
        out[program] = " ".join((r.stdout or r.stderr).split())
    return out


def run_piped(cmd, cpus=None):
    """Runs cmd, reads its stdout and discards it: (output bytes, wall ns, user s, system s)."""
    block = bytearray(1 << 20)
    with tempfile.TemporaryFile() as errors:
        start = bl.clock_ns()
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errors, env=ENV, bufsize=0,
                                   preexec_fn=(lambda: os.sched_setaffinity(0, cpus)) if cpus else None)
        fcntl.fcntl(process.stdout, 1031, 1 << 20)  # F_SETPIPE_SZ: fewer switches to the draining process
        total = 0
        while n := process.stdout.readinto(block):
            total += n
        _, status, usage = os.wait4(process.pid, 0)
        wall = bl.clock_ns() - start
        process.returncode = os.waitstatus_to_exitcode(status)
        process.stdout.close()
        if process.returncode:
            errors.seek(0)
            raise SystemExit(f"{' '.join(cmd)}: exit {process.returncode}: {errors.read().decode()[-2000:]}")
    return total, wall, usage.ru_utime, usage.ru_stime


def operations(path):
    return sum(r[0] for r in sb.read_version4(path)["ranks"])


# ------------------------------------------------------------------ sizes

def sizes(a, inputs, out):
    rows = []
    with open(out / "sizes.jsonl", "x") as log:
        for item in inputs:
            with sb.version4(item, a) as (v4, origin), ThreadPoolExecutor(a.jobs) as pool:
                files = {"legacy": item["legacy"], "v4": v4, "goal": item["goal"]}
                n = operations(v4)
                tasks = {pool.submit(run_piped, compress_command(tool, files[form])): (form, tool)
                         for form in a.forms if files[form] for tool in a.tools}
                for task in as_completed(tasks):
                    form, tool = tasks[task]
                    compressed, wall, _, _ = task.result()
                    row = {"trace": item["name"], "form": form, "tool": tool, "operations": n,
                           "bytes": files[form].stat().st_size, "compressed_bytes": compressed}
                    rows.append(row)
                    log.write(json.dumps({**row, "v4_origin": origin}) + "\n")
                    log.flush()
                    print(f"{item['name']} {form} {tool}: {row['bytes']:,} -> {compressed:,} "
                          f"(took {wall / 1e9:.1f} s; for planning only)", flush=True)
    order = {t["name"]: i for i, t in enumerate(inputs)}
    rows.sort(key=lambda r: (order[r["trace"]], FORMS.index(r["form"]), list(TOOLS).index(r["tool"])))
    sb.write_csv(out / "sizes.csv", rows)
    return rows


def size_tables(a, rows, excluded, tool_versions):
    cells = {(r["trace"], r["form"], r["tool"]): r for r in rows}
    traces = list(dict.fromkeys(r["trace"] for r in rows))
    lines = ["# Compressed sizes: MB (bytes per operation)\n",
             "Generated by bench/formats/compressibility.py. " + "; ".join(tool_versions.values()) + ".\n"]
    if excluded:
        lines += ["Left out: " + "; ".join(f"{n} ({why})" for n, why in excluded) + ".\n"]
    lines += ["| trace | form | raw | " + " | ".join(a.tools) + " |", "|---|---|---:|" + "---:|" * len(a.tools)]

    def line(label, form, chosen):
        if not all((t, form, tool) in cells for t in chosen for tool in a.tools):
            return
        n = sum(cells[t, form, a.tools[0]]["operations"] for t in chosen)
        raw = sum(cells[t, form, a.tools[0]]["bytes"] for t in chosen)
        values = [raw] + [sum(cells[t, form, tool]["compressed_bytes"] for t in chosen) for tool in a.tools]
        lines.append(f"| {label} | {form} | " + " | ".join(f"{v / 1e6:.6f} ({v / n:.3f})" for v in values) + " |")

    for trace in traces:
        for form in a.forms:
            line(trace, form, [trace])
    # A total is over the same traces for every form: those that have all of them.
    complete = [t for t in traces if all((t, f, a.tools[0]) in cells for f in a.forms)]
    rest = [t for t in complete if sb.MOE not in t]
    for form in a.forms:
        if rest and len(rest) < len(complete):
            line(f"total without MoE 8x8B ({len(rest)} traces)", form, rest)
        if complete:
            line(f"total ({len(complete)} traces)", form, complete)
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ throughput

def throughput(a, inputs, out):
    allowed = sorted(os.sched_getaffinity(0))
    cpus = a.cpus or bl.pick_cpus(2)
    if len(cpus) != 2 or cpus[0] == cpus[1] or not set(cpus) <= set(allowed):
        raise SystemExit(f"--cpus: two different CPUs of {allowed} are needed, not {cpus}")
    os.sched_setaffinity(0, [cpus[1]])
    rows = []
    with open(out / "throughput.jsonl", "x") as log:
        for item in inputs:
            with sb.version4(item, a) as (v4, origin), tempfile.TemporaryDirectory(dir=a.scratch) as tmp:
                files = {"legacy": item["legacy"], "v4": v4, "goal": item["goal"]}
                runs = []  # (form, tool, direction, command, input file, expected output bytes)
                for form in a.forms:
                    if not files[form]:
                        continue
                    raw = files[form].stat().st_size
                    for tool in a.tools:
                        packed = Path(tmp) / f"{form}.{tool}"
                        with open(packed, "xb") as f:
                            subprocess.run(compress_command(tool, files[form]), stdout=f, check=True, env=ENV)
                        runs.append((form, tool, "compress", compress_command(tool, files[form]), files[form],
                                     packed.stat().st_size))
                        runs.append((form, tool, "decompress", decompress_command(tool, packed), packed, raw))
                for rep in range(-a.warmup, a.reps):
                    for form, tool, direction, cmd, source, expected in runs:
                        bl.warm_page_cache([source])
                        resident = bl.resident_fraction(source)
                        if resident != 1.0:
                            raise SystemExit(f"{source}: {resident} of it is in the page cache")
                        produced, wall, user, system = run_piped(cmd, cpus=[cpus[0]])
                        if produced != expected:
                            raise SystemExit(f"{' '.join(cmd)}: {produced} bytes of output, expected {expected}")
                        if rep < 0:
                            continue
                        row = {"trace": item["name"], "form": form, "tool": tool, "direction": direction,
                               "rep": rep, "uncompressed_bytes": files[form].stat().st_size,
                               "input_bytes": source.stat().st_size, "output_bytes": produced, "wall_ns": wall,
                               "utime_s": user, "stime_s": system, "cpu": cpus[0], "drain_cpu": cpus[1],
                               "clock": "monotonic_raw", "v4_origin": origin}
                        rows.append(row)
                        log.write(json.dumps(row) + "\n")
                        log.flush()
                    print(f"{item['name']}: round {rep + 1} of {a.reps} done", flush=True)
    os.sched_setaffinity(0, allowed)
    return rows


def throughput_tables(a, rows, excluded, tool_versions):
    cells = {}
    for r in rows:
        cells.setdefault((r["trace"], r["form"], r["tool"], r["direction"]), []).append(r)
    lines = ["# Compression and decompression speed: uncompressed MB/s on one CPU, median [95% CI]\n",
             f"Generated by bench/formats/compressibility.py --throughput; {a.reps} runs each. "
             + "; ".join(tool_versions.values()) + ".\n"]
    if excluded:
        lines += ["Left out: " + "; ".join(f"{n} ({why})" for n, why in excluded) + ".\n"]
    lines += ["| trace | form | tool | direction | MB | MB/s |", "|---|---|---|---|---:|---|"]
    totals = {}
    for (trace, form, tool, direction), runs in cells.items():
        size = runs[0]["uncompressed_bytes"]
        median, low, high, exact = bl.median_ci([r["wall_ns"] / 1e9 for r in runs])
        if not exact:
            raise SystemExit(f"{len(runs)} runs give no 95% interval")
        lines.append(f"| {trace} | {form} | {tool} | {direction} | {size / 1e6:.6f} | {size / 1e6 / median:.1f} "
                     f"[{size / 1e6 / high:.1f}, {size / 1e6 / low:.1f}] |")
        if sb.MOE not in trace:
            total = totals.setdefault((form, tool, direction), [0, 0.0, 0])
            total[0], total[1], total[2] = total[0] + size, total[1] + median, total[2] + 1
    lines += ["", "## Totals without MoE 8x8B: bytes of all traces over the sum of their median times\n",
              "| form | tool | direction | traces | MB | MB/s |", "|---|---|---|---:|---:|---:|"]
    for (form, tool, direction), (size, seconds, count) in totals.items():
        lines.append(f"| {form} | {tool} | {direction} | {count} | {size / 1e6:.6f} | {size / 1e6 / seconds:.1f} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sb.add_input_arguments(ap)
    ap.add_argument("--tools", type=lambda s: s.split(","), default=list(TOOLS))
    ap.add_argument("--forms", type=lambda s: s.split(","), default=list(FORMS))
    ap.add_argument("--jobs", type=int, default=1, help="compressors at once (size mode)")
    ap.add_argument("--throughput", action="store_true")
    ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--cpus", type=lambda s: [int(c) for c in s.split(",")], help="compressor,drain")
    a = ap.parse_args()
    if set(a.tools) - set(TOOLS) or set(a.forms) - set(FORMS):
        ap.error(f"tools are {', '.join(TOOLS)}; forms are {', '.join(FORMS)}")
    if a.reps < 6 or a.jobs < 1:
        ap.error("--reps must be at least 6 (95% interval of the median), --jobs at least 1")
    inputs, excluded = sb.select_inputs(a)
    tool_versions = versions(a.tools)
    name = "throughput" if a.throughput else "compressibility"
    out = bl.new_campaign_dir(a.out or bl.results_dir(), name)
    (out / "inputs.json").write_text(json.dumps(
        {"argv": sys.argv, "excluded": excluded, "versions": tool_versions,
         "date_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, indent=2) + "\n")
    if a.throughput:
        bl.write_json(out / "machine.json", bl.machine_info())
        rows = throughput(a, inputs, out)
        (out / "throughput.md").write_text(throughput_tables(a, rows, excluded, tool_versions))
    else:
        rows = sizes(a, inputs, out)
        (out / "sizes.md").write_text(size_tables(a, rows, excluded, tool_versions))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
