#!/usr/bin/env python3
"""Convert very large GOAL traces with main's and the branch's txt2bin: time, memory, file size.

For traces too large for the harness's trace catalogue (the ATLAHS Grok 256/512 and Llama 7B 128
recordings, 7-16 GiB of text; bench/atlahs/fetch.sh --huge). Uses the harness's measurement
(benchlib.run_measured: wall time, sampled peak RssAnon, rusage), so the numbers compare with
bench/results/dsc. Every branch output must be byte-identical to the branch's first output of the
same trace; main's self-describing file is compared with main's first. Each tool runs once warm
(unmeasured) and --reps times; --cold also evicts the trace from the page cache before each run
(posix_fadvise, no root needed) and measures that separately.

    convert_large.py --main MAIN/txt2bin --dsc DSC/txt2bin [--dsc-gpu GPU/txt2bin] --trace A.goal ...
        [--threads 20] [--reps 3] [--tools main-sd,dsc-auto,...] [--cold] [--tmp DIR] [--out runs.jsonl]

Tools: main-sd (main, --format self-describing), dsc-auto (default: scan on CPU threads, or to disk
beyond the memory limit), dsc-scan-gpu, dsc-parse-once, dsc-scan-disk (forced), dsc-auto-m4G
(--memory-limit 4G); with --dsc-gpu (a txt2bin from bench/gpu/gpu_write/apply.py) also
dsc-gpu-write (scan-gpu, write pass on the GPU), dsc-gpu-all (scan-gpu, all passes on the GPU),
dsc-gpu-resident (as dsc-gpu-all, with the scan's columns kept on the GPU) and dsc-gpu-batched (the
same in batches of whole ranks, for traces larger than the GPU's memory), whose files must equal
the branch's.
"""
import argparse
import filecmp
import json
import os
import pathlib
import shutil
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "lib"))
import benchlib as bl  # noqa: E402

TOOLS = {
    "main-sd": ("main", ["--format", "self-describing"], {}),
    "dsc-auto": ("dsc", ["--report-schema"], {}),
    "dsc-scan-gpu": ("dsc", ["--read", "scan-gpu", "--report-schema"], {}),
    "dsc-parse-once": ("dsc", ["--read", "parse-once", "--report-schema"], {}),
    "dsc-scan-disk": ("dsc", ["--read", "scan-cpu", "--report-schema"], {"TXT2BIN_FORCE_DISK_SCAN": "1"}),
    "dsc-auto-m4G": ("dsc", ["--memory-limit", "4G", "--report-schema"], {}),
    "dsc-gpu-write": ("dsc-gpu", ["--read", "scan-gpu", "--report-schema"], {"TXT2BIN_GPU_WRITE": "1"}),
    "dsc-gpu-all": ("dsc-gpu", ["--read", "scan-gpu", "--report-schema"], {"TXT2BIN_GPU_WRITE": "all"}),
    "dsc-gpu-resident": ("dsc-gpu", ["--read", "scan-gpu", "--report-schema"], {"TXT2BIN_GPU_WRITE": "resident"}),
    "dsc-gpu-batched": ("dsc-gpu", ["--read", "scan-gpu", "--report-schema"], {"TXT2BIN_GPU_WRITE": "batched"}),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--main", required=True)
    ap.add_argument("--dsc", required=True)
    ap.add_argument("--dsc-gpu", help="txt2bin built by bench/gpu/gpu_write/apply.py (tools dsc-gpu-*)")
    ap.add_argument("--trace", action="append", required=True, type=pathlib.Path)
    ap.add_argument("--threads", type=int, default=20)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--tools", help="default: every tool whose build is given")
    ap.add_argument("--cold", action="store_true", help="also measure with the trace evicted from the page cache")
    ap.add_argument("--tmp", type=pathlib.Path, default=pathlib.Path("."))
    ap.add_argument("--out", type=pathlib.Path)
    ap.add_argument("--keep-main-sd", action="store_true",
                    help="keep main's self-describing file as <trace>.sd.bin (for gpu_decode_bench)")
    a = ap.parse_args()
    a.tmp.mkdir(parents=True, exist_ok=True)
    a.tmp = pathlib.Path(tempfile.mkdtemp(prefix="convert-large-", dir=a.tmp))  # only files of this run are removed
    sink = a.out.open("a", encoding="utf-8") if a.out else None
    binaries = {"main": a.main, "dsc": a.dsc, "dsc-gpu": a.dsc_gpu}
    tools = a.tools.split(",") if a.tools else [t for t, (build, _, _) in TOOLS.items() if binaries[build]]
    for tool in tools:
        if not binaries[TOOLS[tool][0]]:
            ap.error(f"{tool} needs --{TOOLS[tool][0]}")
    rows = []
    for trace in a.trace:
        references = {}  # main or dsc -> first output (the GPU passes must write the branch's file)
        for tool in tools:
            build, extra, env_extra = TOOLS[tool]
            family = "main" if build == "main" else "dsc"
            caches = ["warm", "cold"] if a.cold else ["warm"]
            for cache in caches:
                for rep in range(-1 if cache == "warm" else 0, a.reps):  # rep -1: warm-up
                    out = a.tmp / f"{trace.stem}.{tool}.bin"
                    # The branch's temporary files go next to the output, i.e. into --tmp.
                    cmd = [binaries[build], "-i", str(trace), "-o", str(out), "--threads", str(a.threads), *extra]
                    env = dict(os.environ, OMP_NUM_THREADS=str(a.threads), **env_extra)
                    method = bl.drop_page_cache([str(trace)]) if cache == "cold" else None
                    res = bl.run_measured(cmd, env=env, stdout_path=a.tmp / "convert.out",
                                          stderr_path=a.tmp / "convert.err")
                    text = (a.tmp / "convert.out").read_text(errors="replace")
                    read_how = next((line.strip() for line in text.splitlines() if line.startswith("Input ")), None)
                    ok = res["exit_code"] == 0
                    identical = None
                    if ok:
                        if family not in references:
                            references[family] = a.tmp / f"{trace.stem}.{family}.reference.bin"
                            shutil.copyfile(out, references[family])
                        identical = filecmp.cmp(out, references[family], shallow=False)
                    row = {"trace": trace.name, "input_bytes": trace.stat().st_size, "tool": tool,
                           "threads": a.threads, "cache": cache, "cache_method": method, "rep": rep,
                           "status": "ok" if ok else "error", "identical": identical, "read_how": read_how,
                           "output_bytes": out.stat().st_size if out.exists() else None, **res, "cmd": cmd}
                    if not ok:
                        row["stderr"] = (a.tmp / "convert.err").read_text(errors="replace")[-2000:]
                    if sink:
                        sink.write(json.dumps(row) + "\n")
                        sink.flush()
                    if rep >= 0:
                        rows.append(row)
                    print(f"{trace.name} {tool:15s} {cache} rep {rep:2d}: {res['wall_ns'] / 1e9:8.2f} s, "
                          f"{(res.get('peak_rss_anon_kb') or 0) / 1e6:6.2f} GB anon, identical={identical} "
                          f"{read_how or ''}", flush=True)
                    out.unlink(missing_ok=True)
                    if identical is False:
                        raise SystemExit(f"{tool} wrote a different file for {trace}")
        if a.keep_main_sd and "main" in references and not trace.with_suffix(".sd.bin").exists():
            references["main"].rename(trace.with_suffix(".sd.bin"))
        for ref in references.values():
            ref.unlink(missing_ok=True)
    print("\n| trace | tool | cache | median s | peak anon GB | output MB | read |\n|---|---|---|---|---|---|---|")
    keys = sorted({(r["trace"], r["tool"], r["cache"]) for r in rows}, key=lambda k: (k[0], list(TOOLS).index(k[1]), k[2]))
    for key in keys:
        sel = [r for r in rows if (r["trace"], r["tool"], r["cache"]) == key and r["status"] == "ok"]
        if not sel:
            print(f"| {key[0]} | {key[1]} | {key[2]} | failed | | | |")
            continue
        wall = statistics.median(r["wall_ns"] for r in sel) / 1e9
        anon = statistics.median((r.get("peak_rss_anon_kb") or 0) for r in sel) * 1024 / 1e9
        print(f"| {key[0]} | {key[1]} | {key[2]} | {wall:.2f} | {anon:.2f} | {sel[0]['output_bytes'] / 1e6:.0f} | "
              f"{sel[0]['read_how'] or ''} |")


if __name__ == "__main__":
    main()
