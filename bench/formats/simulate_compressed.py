#!/usr/bin/env python3
"""Time to a simulation result, starting from the stored trace file: compressed legacy files against
format version 4.

usage: simulate_compressed.py [TRACE_ID ...] [--config CONFIG] [--reps N] [--warmup W]
                              [--variants ...] [--dests shm,disk] [--states warm,cold] [--modes one,sweep,parallel]
                              [--build final] [--scratch DIR] [--shm DIR] [--out DIR]
       simulate_compressed.py --summarize CAMPAIGN_DIR          (rewrite summary.md from runs.jsonl)

Variants (stored file -> what LogGOPSim reads):
  base          legacy file                        -> upstream LogGOPSim (configs.json: BASE), the reference
  legacy        legacy file                        -> FINAL-legacy
  legacy-zst3, legacy-zst19, legacy-lz4            zstd -3/-19 or lz4 file, decompressed to a file -> FINAL-legacy
  v4            version-4 file                     -> FINAL-new (decoder auto, empty jit cache, as in the harness)
  v4-zst3, v4-zst19                                decompressed to a file -> FINAL-new
The decompressed file is a temporary file of the run, in /dev/shm (dest shm) or next to the stored files
on disk (dest disk; written through the page cache, no fsync, so the run does not wait for the disk).
Modes: one = one simulation; sweep = eight simulations with different L one after the other,
decompressing once; parallel = the eight at the same time. State: warm = the stored file is in the
page cache when the run starts, cold = it was evicted (posix_fadvise or drop_caches). Both are checked
with mincore. Only the stored trace is evicted, not the programs; under WSL the Windows host may still
hold the file of the virtual disk, so cold is not a read from the physical drive.

Commands and environment of the simulator are those of bench/lib/runner.py for the configs of
bench/configs/configs.json (--runtime-configs), with environment padding; only L differs between the eight.
Each process is pinned as in the harness to 2 CPUs (auto compiles on a second thread), the eight
parallel ones to 8 disjoint pairs; decompression uses the first pair. Cells are interleaved: every
repetition runs all of them once, in a new random order. Every simulation's result lines and event
count must equal upstream's for the same trace and L, and upstream's must leave no message unmatched
('queue on host'), else the script stops.

Recorded per run (runs.jsonl), times with CLOCK_MONOTONIC_RAW:
  decompress_ns  start to exit of the decompressor (0 for the raw variants)
  simulate_ns    one: the simulator process; sweep: the sum of the eight processes; parallel: from the
                 start of the first thread that launches a process to the end of the last
  total_ns       decompress_ns + simulate_ns. Not in it: making the command, the check of the result,
                 removing the decompressed file, and the earlier compression.
  stored_bytes, decompressed_bytes; disk_bytes = stored + decompressed if that is on disk
  anon_kb        peak anonymous memory (RssAnon, sampled every 20 ms): the largest over the processes
                 that run one after the other, and the sum of the eight peaks for parallel (an upper
                 bound: the peaks need not coincide). None if a process ended before its first sample;
                 the per-process maxrss_kb (which includes file pages) is recorded too.
  cached_stored_bytes, cached_decompressed_bytes
                 bytes of those two files that are resident (mincore) after the last simulation, before
                 the decompressed file is removed: page cache for files on disk, memory for tmpfs.
Not counted as memory: binaries and libraries, the jit cache, page tables and other kernel memory, pipe
buffers, this script. A file page that a simulator copied by writing to it is in anon_kb, and the
original is still in the cached bytes.

Version-4 and compressed files are made before the timed runs in a temporary directory under --scratch
(default $BENCH_WORK/scratch; it must be on a disk) and removed afterwards; each compressed file is
decompressed once and compared with its source. Times include process start-up. With fewer than 6
repetitions the table gives the range and the count instead of the 95% CI (benchlib.median_ci).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import size_breakdown as sb  # noqa: E402
from size_breakdown import bl  # noqa: E402
import runner as rn  # noqa: E402

# name: (stored form, compressor or None, simulator config)
VARIANTS = {
    "base": ("legacy", None, "BASE"), "legacy": ("legacy", None, "FINAL-legacy"),
    "legacy-zst3": ("legacy", "zst3", "FINAL-legacy"), "legacy-zst19": ("legacy", "zst19", "FINAL-legacy"),
    "legacy-lz4": ("legacy", "lz4", "FINAL-legacy"), "v4": ("v4", None, "FINAL-new"),
    "v4-zst3": ("v4", "zst3", "FINAL-new"), "v4-zst19": ("v4", "zst19", "FINAL-new")}
COMPRESS = {"zst3": ["zstd", "-3", "-q", "-c"], "zst19": ["zstd", "-19", "-q", "-c"], "lz4": ["lz4", "-q", "-c"]}
DECOMPRESS = {"zst3": ["zstd", "-d", "-q", "-c"], "zst19": ["zstd", "-d", "-q", "-c"], "lz4": ["lz4", "-d", "-q", "-c"]}
FILE_KIND = {"legacy": "legacy", "v4": "final"}  # the harness's names of the two files
MODES = ("one", "sweep", "parallel")
STATES = ("warm", "cold")
DESTS = ("shm", "disk")
LATENCIES = (500, 1000, 2500, 5000, 10000, 25000, 50000, 100000)  # the eight of sweep and parallel
SIM_CPUS = 2
SHM_LIMIT = 3 * 10**9


class Context(rn.Context):
    """runner.Context on files of this script's choosing instead of the manifest's."""
    files: dict = {}

    def trace_file(self, tid, kind):
        return self.files[kind]

    def trace_entry(self, tid):
        return {"status": "ok",
                "files": {k: {"name": p.name, "bytes": p.stat().st_size} for k, p in self.files.items()}}


def cached_bytes(path):
    fraction = bl.resident_fraction(path)
    if fraction is None:
        raise SystemExit(f"mincore failed on {path}")
    return round(fraction * path.stat().st_size)


def prepare(path, state):
    """Puts the stored file into the page cache or out of it, and checks that it worked."""
    if state == "warm":
        bl.warm_page_cache([path])
        method, ok = "read", (bl.resident_fraction(path) or 0) >= 0.999
    else:
        method = bl.drop_page_cache([path])
        fraction = bl.resident_fraction(path)
        ok = fraction is not None and fraction <= 0.01
    if not ok:
        raise SystemExit(f"{path}: {bl.resident_fraction(path)} resident after making it {state}")
    return method


def simulate(ctx, variant, L, params, cpus, scratch):
    """One simulator process: (measurements, parsed output, the run)."""
    ctx.params = {**params, "L": L}
    run = ctx.sim_run(VARIANTS[variant][2], "trace")
    return run_prepared(ctx, run, cpus, scratch)


def run_prepared(ctx, run, cpus, scratch):
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        out, err = Path(tmp) / "out", Path(tmp) / "err"
        try:
            res = bl.run_measured(run["cmd"], env=run["env"], cpus=cpus, membind=bl.numa_node_of(cpus[0]),
                                  stdout_path=out, stderr_path=err, timeout=7200)
            parsed = bl.parse_loggopsim(out.read_text(errors="replace"), err.read_text(errors="replace"))
        finally:
            ctx.cleanup(run)
    return res, parsed, run


def check(res, parsed, run, reference, what):
    if res["exit_code"] != 0 or parsed.get("incomplete") or any("queue on host" in l for l in parsed["result_lines"]):
        raise SystemExit(f"{what}: exit {res['exit_code']}, unmatched messages or deadlock: "
                         f"{parsed.get('error')} {' '.join(run['cmd'])}")
    expected = rn.expected_decoder(run)
    if expected and parsed.get("decoder_actual") != expected:
        raise SystemExit(f"{what}: decoder {parsed.get('decoder_actual')} instead of {expected}")
    if reference and (parsed["result_sha256"], parsed.get("events")) != reference:
        raise SystemExit(f"{what}: result differs from upstream's on the same trace and L: {' '.join(run['cmd'])}")


def one_run(ctx, cell, stored, sizes, references, params, slots, dirs, what):
    """One repetition of one cell (variant, dest, state, mode)."""
    variant, dest, state, mode = cell
    form, compressor, config = VARIANTS[variant]
    source = stored[variant]
    os.sync()  # earlier runs' dirty pages are written before the clock starts
    with tempfile.TemporaryDirectory(dir=dirs[dest or "disk"], prefix="simc-") as tmp:
        method = prepare(source, state)
        processes, decompressed, decompress = [], None, None
        if compressor:
            decompressed = Path(tmp) / f"{form}.bin"
            decompress = bl.run_measured(DECOMPRESS[compressor] + [str(source)], cpus=slots[0],
                                         membind=bl.numa_node_of(slots[0][0]), stdout_path=decompressed)
            if decompress["exit_code"] != 0 or decompressed.stat().st_size != sizes[form]:
                raise SystemExit(f"{what}: decompression failed")
            processes.append(decompress)
        ctx.files = {FILE_KIND[form]: decompressed or source}
        latencies = [params["L"]] if mode == "one" else list(LATENCIES)
        if mode != "parallel":
            sims = [simulate(ctx, variant, L, params, slots[0], dirs["disk"]) for L in latencies]
            simulate_ns = sum(res["wall_ns"] for res, _, _ in sims)
        else:
            runs = []
            for L in latencies:
                ctx.params = {**params, "L": L}
                runs.append(ctx.sim_run(config, "trace"))
            barrier = threading.Barrier(len(runs))

            def worker(i):
                barrier.wait()
                return run_prepared(ctx, runs[i], slots[i], dirs["disk"])
            with ThreadPoolExecutor(len(runs)) as pool:
                start = bl.clock_ns()
                sims = list(pool.map(worker, range(len(runs))))
                simulate_ns = bl.clock_ns() - start
        for L, (res, parsed, run) in zip(latencies, sims):
            check(res, parsed, run, references[L], f"{what} L={L}")
        cached_stored = cached_bytes(source)
        cached_decompressed = cached_bytes(decompressed) if decompressed else 0
    sim_anon = [res["peak_rss_anon_kb"] for res, _, _ in sims]
    anon = [decompress["peak_rss_anon_kb"]] if decompress else []
    if None in anon + sim_anon:
        peak = None
    else:
        peak = max(anon + ([sum(sim_anon)] if mode == "parallel" else sim_anon))
    keep = ("wall_ns", "utime_s", "stime_s", "maxrss_kb", "peak_rss_anon_kb", "rss_samples", "majflt", "inblock")
    processes = [{"what": "decompress", **{k: decompress[k] for k in keep}}] if decompress else []
    processes += [{"what": "simulate", "L": L, **{k: res[k] for k in keep},
                   "decoder_switch": rn.decoder_switch(run, parsed),
                   "result_sha256": parsed["result_sha256"], "events": parsed.get("events")}
                  for L, (res, parsed, run) in zip(latencies, sims)]
    decompress_ns = decompress["wall_ns"] if decompress else 0
    on_disk = sizes[form] if dest == "disk" else 0
    return {"variant": variant, "dest": dest, "state": state, "mode": mode, "config": config,
            "decompress_ns": decompress_ns, "simulate_ns": simulate_ns, "total_ns": decompress_ns + simulate_ns,
            "stored_bytes": source.stat().st_size, "decompressed_bytes": sizes[form] if compressor else 0,
            "disk_bytes": source.stat().st_size + on_disk, "anon_kb": peak,
            "cached_stored_bytes": cached_stored, "cached_decompressed_bytes": cached_decompressed,
            "cache_method": method, "loadavg": os.getloadavg(), "processes": processes}


def make_stored(legacy, v4, variants, directory, shm):
    """The stored file of every variant, compressed ones checked by decompressing them once."""
    raw = {"legacy": legacy, "v4": v4}
    hashes = {form: bl.sha256_file(path) for form, path in raw.items()}
    wanted = sorted({VARIANTS[v][:2] for v in variants if VARIANTS[v][1]})

    def pack(item):
        form, compressor = item
        path = Path(directory) / f"{form}.{compressor}"
        with open(path, "xb") as f:
            subprocess.run(COMPRESS[compressor] + [str(raw[form])], stdout=f, check=True)
        return item, path

    with ThreadPoolExecutor(4) as pool:
        packed = dict(pool.map(pack, wanted))
    for (form, compressor), path in packed.items():
        with tempfile.TemporaryDirectory(dir=shm, prefix="simc-check-") as tmp:
            back = Path(tmp) / "back"
            with open(back, "xb") as f:
                subprocess.run(DECOMPRESS[compressor] + [str(path)], stdout=f, check=True)
            if bl.sha256_file(back) != hashes[form]:
                raise SystemExit(f"{path}: does not decompress to its source")
    return {v: packed[VARIANTS[v][:2]] if VARIANTS[v][1] else raw[VARIANTS[v][0]] for v in variants}, hashes


def campaign(a):
    cfg = bl.load_config(a.runtime_configs)
    params = cfg["params"]
    inputs, excluded = sb.select_inputs(a)
    allowed = sorted(os.sched_getaffinity(0))
    need = SIM_CPUS * (len(LATENCIES) if "parallel" in a.modes else 1)
    cpus = bl.pick_cpus(need)
    if len(cpus) < need:
        raise SystemExit(f"{need} CPUs are needed, {len(allowed)} are available")
    slots = [cpus[i:i + SIM_CPUS] for i in range(0, need, SIM_CPUS)]
    a.scratch = a.scratch or bl.work_dir() / "scratch"
    a.scratch.mkdir(parents=True, exist_ok=True)
    if bl.fs_type(a.scratch) == "tmpfs":
        raise SystemExit(f"--scratch {a.scratch} is tmpfs: stored files could not be evicted")
    if bl.fs_type(a.shm) != "tmpfs":
        raise SystemExit(f"--shm {a.shm} is not tmpfs")
    cells = [(v, d, s, m) for m in a.modes for s in a.states for v in a.variants
             for d in (a.dests if VARIANTS[v][1] else [None])]
    out = bl.new_campaign_dir(a.out or bl.results_dir(), "simulate-compressed")
    ctx_cfg = {**cfg, "environment": {"env_padding": True}}
    builds = {n: bl.load_build_manifest(n) for n in sorted({cfg["configs"][VARIANTS[v][2]]["build"]
                                                           for v in a.variants} | {"base"})}
    versions = {p: subprocess.run([p, "--version"], capture_output=True, text=True).stdout.strip()
                for p in ("zstd", "lz4")}
    bl.write_json(out / "metadata.json", {
        "argv": sys.argv, "machine": bl.machine_info(), "builds": builds, "params": params, "latencies": LATENCIES,
        "slots": slots, "excluded": excluded, "versions": versions, "scratch": str(a.scratch),
        "scratch_fs": bl.fs_type(a.scratch), "cells": len(cells), "reps": a.reps, "warmup": a.warmup})
    rng = random.Random(20261112)
    with open(out / "runs.jsonl", "x") as log:
        for item in inputs:
            name = item["name"]
            with sb.version4(item, a) as (v4, origin), \
                    tempfile.TemporaryDirectory(dir=a.scratch, prefix="simc-stored-") as tmp:
                if item["legacy"].stat().st_size > SHM_LIMIT and "shm" in a.dests:
                    raise SystemExit(f"{name}: the legacy file is larger than {SHM_LIMIT} bytes: use --dests disk")
                stored, hashes = make_stored(item["legacy"], v4, a.variants, tmp, a.shm)
                sizes = {"legacy": item["legacy"].stat().st_size, "v4": v4.stat().st_size}
                for path in stored.values():
                    with open(path, "rb") as f:
                        os.fsync(f.fileno())  # or it could not be evicted
                ctx = Context(ctx_cfg, Path(tmp) / "ctx")
                # Upstream's results, the reference.
                references = {}
                ctx.files = {"legacy": item["legacy"]}
                for L in sorted({params["L"], *(LATENCIES if set(a.modes) - {"one"} else ())}):
                    res, parsed, run = simulate(ctx, "base", L, params, slots[0], a.scratch)
                    check(res, parsed, run, None, f"{name} upstream L={L}")
                    references[L] = (parsed["result_sha256"], parsed.get("events"))
                header = {"trace": name, "v4_origin": origin, "legacy_sha256": hashes["legacy"],
                          "v4_sha256": hashes["v4"], "references": {str(k): v for k, v in references.items()},
                          "stored_bytes": {v: p.stat().st_size for v, p in stored.items()}}
                log.write(json.dumps({"header": header}) + "\n")
                print(f"{name}: files ready, {len(cells)} cells", flush=True)
                for rep in range(-a.warmup, a.reps):
                    for cell in rng.sample(cells, len(cells)):
                        what = f"{name} {'/'.join(str(c) for c in cell)}"
                        row = one_run(ctx, cell, stored, sizes, references, params, slots,
                                      {"shm": a.shm, "disk": a.scratch}, what)
                        log.write(json.dumps({"trace": name, "rep": rep, "warmup": rep < 0, **row}) + "\n")
                        log.flush()
                        print(f"  rep {rep} {what}: {row['total_ns'] / 1e9:.3f} s", flush=True)
    summarize(out)
    print(f"wrote {out}")


def interval(xs):
    """'median [low, high]' in seconds: the 95% CI, or the range and the count with too few values."""
    median, low, high, exact = bl.median_ci([x / 1e9 for x in xs])
    return f"{median:.3f} [{low:.3f}, {high:.3f}]" + ("" if exact else f" (range, n={len(xs)})")


def summarize(out):
    meta = json.loads((out / "metadata.json").read_text())
    cells = {}
    for line in (out / "runs.jsonl").read_text().splitlines():
        row = json.loads(line)
        if "header" not in row and not row["warmup"]:
            cells.setdefault((row["mode"], row["state"], row["trace"], row["variant"], row["dest"]), []).append(row)
    lines = ["# From the stored file to the simulation result: compressed legacy against version 4\n",
             "Generated by bench/formats/simulate_compressed.py (definitions in its docstring). Seconds: median "
             f"[95% CI]; {meta['reps']} repetitions asked for. MB = 10^6 bytes. parallel: anonymous memory is the "
             "sum of eight peaks.\n"]
    if meta["excluded"]:
        lines += ["Left out: " + "; ".join(f"{n} ({why})" for n, why in meta["excluded"]) + ".\n"]
    traces = list(dict.fromkeys(k[2] for k in cells))
    cells = dict(sorted(cells.items(), key=lambda c: (MODES.index(c[0][0]), STATES.index(c[0][1]), traces.index(c[0][2]),
                                                     list(VARIANTS).index(c[0][3]), c[0][4] or "")))

    def column(rows, key, scale=1e6):
        values = [r[key] for r in rows]
        return "n/a" if None in values else f"{bl.median(values) / scale:.1f}"

    for mode, state in dict.fromkeys((k[0], k[1]) for k in cells):
        lines += [f"## {mode}, stored file {state}\n",
                  "| trace | variant | dest | runs | decompress | simulate | total | disk MB | anon MB | "
                  "cached stored MB | cached decompressed MB |", "|---|---|---|---:|---|---|---|---:|---:|---:|---:|"]
        for key, rows in cells.items():
            if key[:2] != (mode, state):
                continue
            anon = [r["anon_kb"] for r in rows]
            anon = "n/a" if None in anon else f"{bl.median(anon) * 1024 / 1e6:.1f}"
            lines.append(f"| {key[2]} | {key[3]} | {key[4] or '-'} | {len(rows)} | "
                         f"{interval([r['decompress_ns'] for r in rows])} | {interval([r['simulate_ns'] for r in rows])}"
                         f" | {interval([r['total_ns'] for r in rows])} | {column(rows, 'disk_bytes')} | {anon} | "
                         f"{column(rows, 'cached_stored_bytes')} | {column(rows, 'cached_decompressed_bytes')} |")
        # Totals: sums of the traces' medians, over the same traces for every variant, MoE apart.
        variants = dict.fromkeys((k[3], k[4]) for k in cells if k[:2] == (mode, state))
        complete = [t for t in traces if sb.MOE not in t and all((mode, state, t, v, d) in cells for v, d in variants)]
        if complete:
            lines += ["", f"Totals over {len(complete)} traces (MoE 8x8B not included): sums of the medians.\n",
                      "| variant | dest | decompress | simulate | total | disk MB |", "|---|---|---:|---:|---:|---:|"]
            for v, d in variants:
                sums = [sum(bl.median([r[k] for r in cells[mode, state, t, v, d]]) for t in complete)
                        for k in ("decompress_ns", "simulate_ns", "total_ns", "disk_bytes")]
                lines.append(f"| {v} | {d or '-'} | " + " | ".join(f"{x / 1e9:.3f}" for x in sums[:3])
                             + f" | {sums[3] / 1e6:.1f} |")
        lines.append("")
    (bl.new_path(out / "summary.md")).write_text("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sb.add_input_arguments(ap)
    ap.add_argument("--summarize", type=Path, help="rewrite the summary of a campaign directory")
    # (--config of the shared input arguments names the traces.)
    ap.add_argument("--runtime-configs", type=Path, default=bl.BENCH / "configs" / "configs.json")
    ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--variants", type=lambda s: s.split(","), default=list(VARIANTS))
    ap.add_argument("--dests", type=lambda s: s.split(","), default=list(DESTS))
    ap.add_argument("--states", type=lambda s: s.split(","), default=list(STATES))
    ap.add_argument("--modes", type=lambda s: s.split(","), default=list(MODES))
    ap.add_argument("--shm", type=Path, default=Path("/dev/shm"))
    a = ap.parse_args()
    if a.summarize:
        summarize(a.summarize)
        return
    for chosen, known in ((a.variants, VARIANTS), (a.dests, DESTS), (a.states, STATES), (a.modes, MODES)):
        if set(chosen) - set(known):
            ap.error(f"unknown {sorted(set(chosen) - set(known))}; known: {', '.join(known)}")
    if a.reps < 1 or a.warmup < 0:
        ap.error("bad --reps/--warmup")
    campaign(a)


if __name__ == "__main__":
    main()
