#!/usr/bin/env python3
"""Split the branch converter's time into the scan's steps and the passes.

Runs a txt2bin built from a checkout patched by bench/gpu/scan_marks.py, with TXT2BIN_SCAN_MARKS=1,
and turns its marks into intervals: process start, CUDA context, copies to and from the GPU,
kernels, the host's scan steps, and the statistics, dictionary and write passes.

    profile_scan.py --txt2bin BUILD/txt2bin --trace A.goal [--trace B.goal ...] \
        [--read scan-gpu,scan-cpu] [--threads 1,8] [--reps 5] [--work DIR] [--out runs.jsonl]

Each configuration gets one warm-up run (warm page cache), then --reps timed runs. If
<trace>.dsc.bin exists next to a trace (bench/gen_traces.py writes it), every output is compared
with it byte for byte. Prints a markdown table of medians per interval; --out keeps every run.

A read mode ending in "+gw" (e.g. scan-gpu+gw) sets TXT2BIN_GPU_WRITE=1, "+ga" sets it to "all",
"+gr" to "resident": needs a txt2bin from bench/gpu/gpu_write/apply.py, which then packs the file
on the GPU (+gw), also runs the statistics and dictionary passes there (+ga), and with scan-gpu
also keeps the scan's columns on the GPU (+gr; "dependency lists" are then built on the GPU, and
"columns to the GPU" is only the hand-over); the GPU's own times come from the GPUWRITE line.
A further "+wN" (e.g. scan-gpu+gr+w64) sets TXT2BIN_GPU_WINDOW=N: the CUDA scan copies the text in
N MiB windows and counts line ends while copying, so "copy text to GPU" then includes the count
kernel and "count line ends (kernel)" is only the copy of the counts back.
"""
import argparse
import filecmp
import json
import os
import pathlib
import statistics
import subprocess
import sys
import time

# Interval label by (previous mark, mark). Marks are in bench/gpu/scan_marks.py.
LABELS = {
    ("exec", "convert.start"): ("startup", "process start, configuration"),
    ("convert.start", "convert.source"): ("host", "rank source setup"),
    ("convert.source", "scan.start"): ("host", "first pass starts the scan"),
    ("scan.start", "scan.device"): ("setup", "create scan device, map input"),
    ("scan.device", "scan.estimate"): ("host", "estimate line count (first 64 MiB)"),
    ("scan.estimate", "gpu.context"): ("setup", "CUDA context"),
    ("gpu.context", "gpu.text_copied"): ("copy", "copy text to GPU"),
    ("gpu.context", "gpu.text_touched"): ("copy", "map the text's pages on the CPU"),
    ("gpu.text_touched", "gpu.text_copied"): ("copy", "copy text to GPU"),
    ("gpu.text_copied", "scan.load"): ("copy", "copy custom field names to GPU"),
    ("scan.estimate", "scan.load"): ("host", "load (CPU: nothing to copy)"),
    ("scan.load", "gpu.count_done"): ("kernel", "steps 1-2: count line ends (kernel)"),
    ("gpu.count_done", "scan.count_lines"): ("host", "steps 1-2: copy counts back, prefix sum"),
    ("scan.load", "scan.count_lines"): ("compute", "steps 1-2: count line ends, prefix sum"),
    ("scan.count_lines", "gpu.classify_kernels"): ("kernel", "steps 3-4: copy line starts in, kernels"),
    ("gpu.classify_kernels", "scan.classify"): ("copy", "steps 3-4: copy line ends and kinds back"),
    ("scan.count_lines", "scan.classify"): ("compute", "steps 3-4: record line ends, classify"),
    ("scan.classify", "scan.index"): ("host", "step 5: find ranks (serial)"),
    ("scan.index", "scan.allocate"): ("host", "allocate columns"),
    ("scan.allocate", "gpu.operations_inputs"): ("copy", "steps 6-8: copy line index in, clear table"),
    ("gpu.operations_inputs", "gpu.operations_kernels"): ("kernel", "steps 6-8: kernels"),
    ("gpu.operations_kernels", "scan.operations"): ("copy", "steps 6-8: copy columns back"),
    ("scan.allocate", "scan.operations"): ("compute", "steps 6-8: read operations, labels, dependencies"),
    ("scan.operations", "scan.lists"): ("host", "dependency lists (counting sort)"),
    ("scan.lists", "convert.source"): ("host", "free the scan device and buffers"),
    ("convert.source", "pass.statistics"): ("pass", "statistics pass"),
    # The scan runs lazily inside the first pass, so this interval also frees the scan device.
    ("scan.lists", "pass.statistics"): ("pass", "statistics pass (+ freeing the scan device)"),
    ("pass.statistics", "pass.dictionary"): ("pass", "dictionary pass"),
    ("pass.dictionary", "pass.write"): ("pass", "write pass"),
    # GPU passes (bench/gpu/gpu_write; read modes with "+gw": write pass, "+ga": all passes):
    ("scan.lists", "gpu.uploaded"): ("copy", "free the scan device, columns to the GPU (+ CUDA context after scan-cpu)"),
    ("gpu.uploaded", "gpu.distinct"): ("kernel", "distinct values of every field (kernels, sorts, values back)"),
    ("gpu.distinct", "pass.statistics"): ("pass", "statistics pass: observe the distinct values"),
    ("pass.dictionary", "gpu.write_packed"): ("pass", "write pass: pack on the GPU (copies, kernels)"),
    ("gpu.write_packed", "pass.write"): ("pass", "write pass: write the packed ranks to the file"),
    ("pass.write", "exit"): ("exit", "report, free, unmap, exit"),
    # Batches of whole ranks ("+gb"): round 1 scans a batch at a time, round 2 packs and writes.
    ("convert.source", "batch.start"): ("setup", "create scan device, map input, plan the batches"),
    ("batch.start", "gpu.context"): ("setup", "CUDA context"),
    ("batch.columns_kept", "gpu.context"): ("setup", "next batch"),
    ("gpu.text_copied", "gpu.count_done"): ("kernel", "steps 1-2: count line ends (kernel)"),
    ("gpu.count_done", "gpu.classify_kernels"): ("kernel", "steps 3-4: copy line starts in, kernels"),
    ("gpu.classify_kernels", "gpu.operations_inputs"): ("host", "kinds back, step 5 (find ranks), copy line index in"),
    ("gpu.operations_kernels", "batch.scanned"): ("kernel", "dependency lists (kernels, sort)"),
    ("batch.scanned", "batch.distinct"): ("kernel", "distinct values of every field (kernels, sorts, values back)"),
    ("batch.distinct", "batch.columns_kept"): ("copy", "copy columns back, to temporary files"),
    ("batch.distinct", "gpu.uploaded"): ("host", "round 1 done (one batch: the columns stay on the GPU)"),
    ("batch.columns_kept", "gpu.uploaded"): ("host", "round 1 done, free the scan's buffers"),
    ("gpu.uploaded", "pass.statistics"): ("pass", "statistics pass: observe the distinct values"),
    ("gpu.write_packed", "batch.written"): ("pass", "write pass: write the packed batch to the file"),
    ("batch.written", "gpu.write_packed"): ("pass", "write pass: next batch: columns to the GPU, pack"),
    ("batch.written", "pass.write"): ("pass", "write pass: finish the file"),
}
GROUPS = ["startup", "setup", "copy", "kernel", "compute", "host", "pass", "exit"]


def run_once(txt2bin, trace, read, threads, work):
    """read: a --read mode, with "+gw" appended to write on the GPU (TXT2BIN_GPU_WRITE=1), "+ga"
    for all passes on the GPU (TXT2BIN_GPU_WRITE=all), "+gr" for all passes on columns that stay on
    the GPU (TXT2BIN_GPU_WRITE=resident), "+gb" for that in batches of whole ranks
    (TXT2BIN_GPU_WRITE=batched; "+gb512" with 512 MiB of text per batch). A last "+t" maps the text's
    pages on the CPU before the copy (TXT2BIN_GPU_TOUCH=1)."""
    out = work / f"profile-{os.getpid()}-{uuid.uuid4().hex[:12]}.bin"  # new: removed below
    touch = read.endswith("+t")
    mode, gpu_write, window, batch = read.removesuffix("+t"), None, None, None
    if "+w" in mode:
        mode, window = mode.rsplit("+w", 1)
    for suffix, value in (("+gw", "1"), ("+ga", "all"), ("+gr", "resident")):
        if mode.endswith(suffix):
            mode, gpu_write = mode[: -len(suffix)], value
    if "+gb" in mode:
        mode, batch = mode.rsplit("+gb", 1)
        gpu_write = "batched"
    cmd = [txt2bin, "-i", str(trace), "-o", str(out), "--read", mode, "--threads", str(threads)]
    env = dict(os.environ, TXT2BIN_SCAN_MARKS="1")
    env.pop("TXT2BIN_GPU_WRITE", None)
    env.pop("TXT2BIN_GPU_WINDOW", None)
    env.pop("TXT2BIN_GPU_BATCH", None)
    env.pop("TXT2BIN_GPU_TOUCH", None)
    if touch:
        env["TXT2BIN_GPU_TOUCH"] = "1"
    if batch:
        env["TXT2BIN_GPU_BATCH"] = batch
    if gpu_write:
        env["TXT2BIN_GPU_WRITE"] = gpu_write
    if window:
        env["TXT2BIN_GPU_WINDOW"] = window
    t0 = time.monotonic_ns()
    p = subprocess.run(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    t1 = time.monotonic_ns()
    if p.returncode != 0:
        raise SystemExit(f"{' '.join(cmd)} failed ({p.returncode}):\n{p.stderr}")
    marks = [("exec", t0)]
    other = []
    gpu_write_times = None
    for line in p.stderr.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[0] == "MARK":
            marks.append((parts[1], int(parts[2])))
        elif parts and parts[0] == "GPUWRITE":
            gpu_write_times = {k: float(v) for k, v in zip(parts[1::2], parts[2::2])}
        elif line.strip():
            other.append(line)
    marks.append(("exit", t1))
    if other:
        print(f"note: {trace.name} {read} t{threads}: " + " | ".join(other[:3]), file=sys.stderr)
    if gpu_write and gpu_write_times is None:
        raise SystemExit(f"{' '.join(cmd)}: no GPUWRITE line (not a gpu_write build, or input not scanned)")
    reference = trace.with_name(trace.name[: -len(".goal")] + ".dsc.bin")
    identical = filecmp.cmp(out, reference, shallow=False) if reference.exists() else None
    out.unlink(missing_ok=True)
    intervals = []
    for (a, ta), (b, tb) in zip(marks, marks[1:]):
        group, label = LABELS.get((a, b), ("other", f"{a} -> {b}"))
        intervals.append({"from": a, "to": b, "group": group, "label": label, "ms": (tb - ta) / 1e6})
    run = {"trace": trace.name, "read": read, "threads": threads, "wall_ms": (t1 - t0) / 1e6,
           "identical": identical, "intervals": intervals}
    if gpu_write_times:
        run["gpu_write"] = gpu_write_times
    return run


def overview(runs):
    """One row per (trace, read, threads): median ms of the scan's parts and of the passes."""
    cells = {}
    for r in runs:
        cells.setdefault((r["trace"], r["read"], r["threads"]), []).append(r)
    head = ("| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | "
            "host scan steps | statistics | dictionary | write | other |")
    lines = [head, "|" + "---|" * 13]
    for (trace, read, threads), rs in sorted(cells.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2])):
        def part(pred):
            return statistics.median(sum(i["ms"] for i in r["intervals"] if pred(i)) for r in rs)
        wall = statistics.median(r["wall_ms"] for r in rs)
        setup = part(lambda i: i["group"] == "setup")
        copies = part(lambda i: i["group"] == "copy")
        kernels = part(lambda i: i["group"] == "kernel")
        compute = part(lambda i: i["group"] == "compute")
        host = part(lambda i: i["group"] == "host")
        stats = part(lambda i: i["to"] == "pass.statistics")
        dictionary = part(lambda i: i["to"] == "pass.dictionary")
        write = part(lambda i: i["to"] in ("pass.write", "gpu.write_packed", "batch.written"))
        other = wall - setup - copies - kernels - compute - host - stats - dictionary - write
        name = trace.replace("-inferred.goal", "").replace(".goal", "")
        lines.append(f"| {name} | {read} | {threads} | {wall:.0f} | {setup:.0f} | {copies:.0f} | {kernels:.0f} | "
                     f"{compute:.0f} | {host:.0f} | {stats:.0f} | {dictionary:.0f} | {write:.0f} | {other:.0f} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--summarise", type=pathlib.Path, help="print the overview table of an existing --out file and exit")
    ap.add_argument("--details", action="store_true", help="with --summarise: every interval too")
    ap.add_argument("--txt2bin")
    ap.add_argument("--trace", action="append", type=pathlib.Path)
    ap.add_argument("--read", default="scan-gpu,scan-cpu")
    ap.add_argument("--threads", default="1,8")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--work", type=pathlib.Path, default=pathlib.Path("."))
    ap.add_argument("--out", type=pathlib.Path)
    args = ap.parse_args()
    if args.summarise:
        runs = [json.loads(line) for line in args.summarise.read_text().splitlines() if line.strip()]
        cells = {}
        for r in runs:
            for i in r["intervals"]:  # files written before a label existed
                i["group"], i["label"] = LABELS.get((i["from"], i["to"]), (i["group"], i["label"]))
            cells.setdefault((r["trace"], r["read"], r["threads"]), []).append(r)
        print(overview(runs))
        for cell in cells.values() if args.details else ():
            print(summarise(cell))
        return
    if not args.txt2bin or not args.trace:
        ap.error("--txt2bin and --trace are required")
    args.work.mkdir(parents=True, exist_ok=True)
    sink = args.out.open("a", encoding="utf-8") if args.out else None
    tables, every = [], []
    for trace in args.trace:
        for read in args.read.split(","):
            for threads in [int(t) for t in args.threads.split(",")]:
                run_once(args.txt2bin, trace, read, threads, args.work)  # warm-up
                runs = [run_once(args.txt2bin, trace, read, threads, args.work) for _ in range(args.reps)]
                for r in runs:
                    if sink:
                        sink.write(json.dumps(r) + "\n")
                    if r["identical"] is False:
                        raise SystemExit(f"output differs from the reference: {trace} {read} t{threads}")
                tables.append(summarise(runs))
                every.extend(runs)
    print(overview(every))
    for t in tables:
        print(t)


def summarise(runs):
    first = runs[0]
    keys = [(i["from"], i["to"]) for i in first["intervals"]]
    head = f"### {first['trace']} --read {first['read']} --threads {first['threads']}"
    wall = statistics.median(r["wall_ms"] for r in runs)
    lines = [head, "", f"wall {wall:.0f} ms (median of {len(runs)}), output identical: {first['identical']}", "",
             "| interval | group | median ms | share |", "|---|---|---|---|"]
    by_group = {}
    for n, key in enumerate(keys):
        ms = statistics.median(r["intervals"][n]["ms"] for r in runs)
        info = first["intervals"][n]
        by_group[info["group"]] = by_group.get(info["group"], 0.0) + ms
        lines.append(f"| {info['label']} | {info['group']} | {ms:.1f} | {100 * ms / wall:.0f}% |")
    lines += ["", "| group | median ms (sum of interval medians) |", "|---|---|"]
    lines += [f"| {g} | {by_group[g]:.1f} |" for g in GROUPS if g in by_group]
    if "gpu_write" in first:
        parts = ", ".join(f"{k} {statistics.median(r['gpu_write'][k] for r in runs):.1f}"
                          for k in first["gpu_write"] if k != "bytes")
        lines += ["", f"GPU write pass (median): {parts}; packed {first['gpu_write']['bytes'] / 1e6:.1f} MB"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
