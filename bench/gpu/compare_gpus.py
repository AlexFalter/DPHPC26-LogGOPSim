#!/usr/bin/env python3
"""Compare the GPUs that ran bench/cluster/gpu_compare.sbatch.

    compare_gpus.py [RESULT_DIR ...] [--out FILE.md]

RESULT_DIR: bench/results/gpu-compare/<gpu>-<job> (default: of each GPU, the run with the
highest job number that measured anything). Prints markdown tables: the machines,
whole conversions, where an all-GPU conversion's time goes, the GPU decoder by transfer mode, and
one simulation replayed for many latencies.
Missing phases are left out; nothing is interpolated.
"""
import argparse
import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import benchlib as bl  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent / "results" / "gpu-compare"
ORDER = ["1080ti", "2080", "2080ti", "5060ti", "gb10"]
TOOLS = [("main-sd", "main"), ("dsc-auto", "branch, CPU scan"), ("dsc-scan-gpu", "branch, GPU scan"),
         ("dsc-gpu-resident", "all on the GPU")]


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


def med(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def fmt(value, digits=2):
    return "–" if value is None else f"{value:,.{digits}f}"


def table(head, body):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in body]) + "\n"


def short(trace):
    return pathlib.Path(trace).name.split(".")[0]


def load(directories):
    runs = {}
    for d in directories:
        if not (d / "gpu.json").exists():
            print(f"note: {d} has no gpu.json, skipped", file=sys.stderr)
            continue
        info = json.loads((d / "gpu.json").read_text())
        runs[d] = {"info": info, "convert": rows(d / "convert.jsonl"), "profile": rows(d / "profile.jsonl"),
                   "decode": rows(d / "decode.jsonl"), "encode": rows(d / "encode.jsonl"), "check": rows(d / "cpu-check.jsonl"),
                   "sweep": rows(d / "latency-sweep" / "runs.jsonl"),
                   "identity": (d / "identity.txt").read_text().splitlines() if (d / "identity.txt").exists() else []}
    return runs


def machines(runs):
    body = []
    for d, r in runs.items():
        i = r["info"]
        ok = sum(line.startswith("ok") for line in r["identity"])
        copies = [x["h2d_gb_per_s"] for x in r["decode"] if x["transfer"] == "copy"]
        body.append([i["name"], i["sm"], i["cpu"], str(i["cpus"]),
                     f"gen {i.get('pcie.link.gen.max')} x{i.get('pcie.link.width.max')}", fmt(med(copies), 1),
                     i.get("driver_version") or "–", f"{ok}/{len(r['identity'])}", d.name])
    return table(["GPU", "sm", "CPU", "CPUs available", "link (nvidia-smi)", "copy to GPU GB/s", "driver", "identical files", "results"], body)


def conversions(runs):
    traces = sorted({short(x["trace"]) for r in runs.values() for x in r["convert"]})
    out = []
    for t in traces:
        body = []
        for r in runs.values():
            def wall(tool):
                return med([x["wall_ns"] / 1e9 for x in r["convert"]
                            if short(x["trace"]) == t and x["tool"] == tool and x["rep"] >= 0 and x["status"] == "ok"])
            w = [wall(k) for k, _ in TOOLS]
            if not any(w):
                continue
            threads = {x["threads"] for x in r["convert"]}
            body.append([r["info"]["name"], "/".join(map(str, sorted(threads)))] + [fmt(x) for x in w] +
                        [fmt(w[1] / w[3]) + "×" if w[1] and w[3] else "–"])
        out += [f"**{t}**, wall seconds:", "", table(["GPU", "threads"] + [n for _, n in TOOLS] + ["CPU scan / all on GPU"], body)]
    return "\n".join(out)


def breakdown(runs):
    body = []
    for r in runs.values():
        for t, read in sorted({(x["trace"], x["read"]) for x in r["profile"] if x["read"] in ("scan-gpu+gr", "scan-gpu+gr+t")}):
            here = [x for x in r["profile"] if x["trace"] == t and x["read"] == read]
            threads = max(x["threads"] for x in here)
            here = [x for x in here if x["threads"] == threads]

            def part(*ends, group=None):
                return med([sum(i["ms"] for i in x["intervals"] if i["to"] in ends or i["group"] == group) for x in here])
            wall = med([x["wall_ms"] for x in here])
            start = part(group="setup")
            text = part("gpu.text_touched", "gpu.text_copied")
            passes = part("gpu.uploaded", "gpu.distinct", "pass.statistics", "pass.dictionary", "gpu.write_packed")
            write = part("pass.write")
            end = part("exit")
            parts = [start, text, passes, write, end]
            body.append([r["info"]["name"], short(t) + (", pages mapped first" if read.endswith("+t") else ""), fmt(wall, 0)] + [fmt(p, 0) for p in parts[:2]] +
                        [fmt(wall - sum(parts), 0)] + [fmt(p, 0) for p in parts[2:]] + [f"{100 * start / wall:.0f}%"])
    return table(["GPU", "trace", "wall ms", "start CUDA", "copy text in", "scan (kernels, other copies, host steps)",
                  "passes 1–3 on the GPU", "write the file", "exit", "CUDA share"], body)


def decoder(runs):
    body = []
    for r in runs.values():
        for t in sorted({short(x["trace"]) for x in r["decode"]}):
            def cell(transfer, kernel, key):
                return med([x["median_ms"][key] if key in x["median_ms"] else x[key] for x in r["decode"]
                            if short(x["trace"]) == t and x["transfer"] == transfer and x["kernel"] == kernel])
            encode = med([x["gpu_kernel_ns_per_record"] for x in r["encode"] if short(x["trace"]) == t])
            body.append([r["info"]["name"], t] + [fmt(cell(m, "specialized", "total"), 1) for m in ("copy", "pinned", "mapped", "direct")] +
                        [fmt(cell("copy", k, "kernel_ns_per_record"), 3) for k in ("specialized", "generic")] + [fmt(encode, 2)])
    return table(["GPU", "trace", "copy ms", "pinned ms", "mapped ms", "direct ms", "kernel ns/record, specialised", "generic",
                  "pack on GPU ns/record"], body)


def sweep(runs):
    body = []
    for r in runs.values():
        for t in sorted({x["trace"] for x in r["sweep"]}):
            def result(device, kind="speed"):
                return next((x["result"] for x in r["sweep"] if x["trace"] == t and x["kind"] == kind and x.get("device") == device), {})
            gpu, cpu = med(result("gpu").get("gpu_seconds", [])), med(result("cpu").get("cpu_seconds", []))
            many = med(result("gpu", "speed-many").get("gpu_seconds", []))
            one = med([s for x in r["sweep"] if x["trace"] == t and x["kind"] == "simulate" for s in x["wall_seconds"]])
            body.append([r["info"]["name"], t, fmt(one), fmt(gpu and gpu * 1e3, 0), fmt(cpu and cpu * 1e3, 0),
                         str(result("cpu").get("cpu_threads", "–")), fmt(cpu / gpu, 1) + "×" if cpu and gpu else "–", fmt(many)])
    return table(["GPU", "trace", "LogGOPSim, one run s", "1,024 latencies, GPU ms", "CPU ms", "CPU threads", "CPU / GPU",
                  "16,384 latencies, GPU s"], body)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("directories", nargs="*", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path)
    a = ap.parse_args()
    directories = a.directories
    if not directories:
        newest = {}
        # By job number, not by file date: copying the results from the cluster gives all files the same date.
        job = lambda d: int(d.name.rsplit("-", 1)[-1]) if d.name.rsplit("-", 1)[-1].isdigit() else -1
        measured = [d for d in ROOT.glob("*") if (d / "gpu.json").exists() and any(
            (d / f).exists() for f in ("convert.jsonl", "profile.jsonl", "decode.jsonl", "latency-sweep"))]
        for d in sorted(measured, key=lambda d: (job(d), d.name)):
            newest[json.loads((d / "gpu.json").read_text())["gpu"]] = d
        directories = list(newest.values())
    runs = load(directories)
    if not runs:
        raise SystemExit(f"no results in {ROOT}")
    rank = {g: n for n, g in enumerate(ORDER)}
    runs = dict(sorted(runs.items(), key=lambda kv: rank.get(kv[1]["info"]["gpu"], len(ORDER))))
    text = "\n".join(["# GPU comparison", "", "Medians, warm page cache. Written by bench/gpu/compare_gpus.py.", "",
                      "## Machines", "", machines(runs), "## Whole conversions (GOAL text to the branch's format)", "", conversions(runs),
                      "## Where an all-GPU conversion's time goes", "", breakdown(runs),
                      "## Reading and packing the binary file on the GPU", "",
                      "Total of one pass over the file: transfer, specialised decode kernel, dependency check. direct needs a GPU that "
                      "can read pageable host memory: the GB10, and PCIe GPUs with a recent driver. pinned and mapped leave out locking the pages once.", "", decoder(runs),
                      "## One simulation replayed for many latencies (bench/gpu/latency_sweep)", "", sweep(runs)])
    if a.out:
        a.out = bl.new_path(a.out)
        a.out.write_text(text, encoding="utf-8", newline="\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
