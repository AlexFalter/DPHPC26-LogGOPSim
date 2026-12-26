#!/usr/bin/env python3
"""Tables for the main vs feature/disk-scan-conversion campaign (bench/configs/dsc.json).

usage: analyze_dsc.py CAMPAIGN_DIR [CAMPAIGN_DIR ...] [--out bench/results/dsc] [--manifest PATH]

Reads runs.jsonl of the campaigns (later campaigns override earlier ones per cell key) and the
trace manifest (file sizes, byte identity), and writes markdown tables to OUT/tables.md plus
OUT/summary.json. Medians with distribution-free 95% CIs; ratios with percentile-bootstrap 95% CIs
(benchlib). Only runs that passed the correctness gate and were not flagged noisy count.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
import benchlib as bl  # noqa: E402

CONVERT_TOOLS = ["main-sd-t1", "dsc-auto-t1", "dsc-scan-gpu-t1", "main-sd-t8", "dsc-auto-t8", "dsc-parse-once-t8",
                 "dsc-parse-each-t8", "dsc-scan-gpu-t8", "dsc-scan-disk-t8", "dsc-offset-t8", "main-legacy-t8",
                 "dsc-legacy-t8"]
E2E_CONFIGS = ["BASE", "MAIN-legacyfile", "DSC-legacyfile", "MAIN-interp", "DSC-interp", "DSC-offset-interp",
               "DSC-mainfile-interp", "MAIN-spec-warm", "DSC-spec-warm"]
MEMLIMIT_TOOLS = ["main-sd-t8", "dsc-auto-t8", "dsc-auto-t8-m1G", "dsc-auto-t8-m256M", "dsc-parse-once-t8-m256M"]
SWEEP_TOOLS = ["main-sd-t1", "main-sd-t8", "dsc-auto-t1", "dsc-auto-t8", "dsc-parse-once-t8"]
KB_TO_MB = 1024 / 1e6  # every memory figure in MB = 10^6 bytes, like the file sizes


def short(tid: str) -> str:
    return tid.replace("-inferred", "").replace("atlahs_", "A:").replace("_rt-", "-")


def load(dirs):
    rows = {}
    for d in sorted(dirs):
        for line in open(Path(d) / "runs.jsonl"):
            r = json.loads(line)
            if r.get("warmup") or r.get("status") != "ok" or r.get("noisy"):
                continue
            if r["kind"] == "e2e" and r.get("correctness") not in (None, "pass"):
                continue
            ident = (r["key"], r.get("rep"), r.get("process"), r.get("round"), r.get("campaign"))
            rows[ident] = r
    return list(rows.values())


def fmt(x, digits=1):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    if abs(x) >= 1000:
        return f"{x:,.0f}"
    return f"{x:.{digits}f}"


def ci_text(xs, scale=1.0):
    m, lo, hi, _ = bl.median_ci([x * scale for x in xs])
    return f"{fmt(m)} [{fmt(lo)}, {fmt(hi)}]"


def ratio_text(a, b):
    r, lo, hi = bl.bootstrap_ratio_ci(a, b)
    return f"{r:.2f}× [{lo:.2f}, {hi:.2f}]" if not math.isnan(r) else "–"


def geomean(xs):
    xs = [x for x in xs if x and x > 0 and not math.isnan(x)]
    return math.exp(sum(map(math.log, xs)) / len(xs)) if xs else float("nan")


def group(rows, kind, experiments, key):
    g = defaultdict(list)
    for r in rows:
        if r["kind"] == kind and r["experiment"] in experiments:
            g[key(r)].append(r)
    return g


def traces_of(groups, idx=1):
    return sorted({k[idx] for k in groups}, key=lambda t: (t.startswith("atlahs"), t))


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(out)


def convert_tables(rows, manifest, summary):
    out = []
    g = group(rows, "convert", {"dsc_convert"}, lambda r: (r["tool"], r["trace"]))
    traces = traces_of(g)
    tools = [t for t in CONVERT_TOOLS if any(k[0] == t for k in g)]
    out.append("## Conversion time (txt2bin, wall ms, median [95% CI])\n")
    out.append("Warm input cache; t1/t8 = threads (pinned to as many CPUs). dsc-auto = the branch's default "
               "(--read auto = scan on CPU threads, --encoding auto). main-sd = origin/master writing the "
               "self-describing format (parse per rank, OpenMP).\n")
    hdr = ["trace", "GOAL MB"] + tools
    body = []
    for t in traces:
        e = manifest["traces"].get(t, {})
        gb = e.get("files", {}).get("goal", {}).get("bytes") or e.get("goal_bytes")
        row = [short(t), fmt(gb / 1e6 if gb else None)]
        for tool in tools:
            xs = [r["wall_ns"] / 1e6 for r in g.get((tool, t), [])]
            row.append(fmt(bl.median(xs)) if xs else "–")
        body.append(row)
    out.append(table(hdr, body))

    pairs = [("dsc-auto-t8", "main-sd-t8"), ("dsc-auto-t1", "main-sd-t1"), ("dsc-scan-gpu-t8", "dsc-auto-t8"),
             ("dsc-scan-gpu-t1", "dsc-auto-t1"), ("dsc-parse-once-t8", "main-sd-t8"), ("dsc-scan-disk-t8", "dsc-auto-t8"),
             ("dsc-legacy-t8", "main-legacy-t8")]
    out.append("\n### Speedups (time of the second / time of the first; >1 = first is faster), bootstrap 95% CI\n")
    hdr = ["trace"] + [f"{a} vs {b}" for a, b in pairs]
    body, geo = [], defaultdict(list)
    for t in traces:
        row = [short(t)]
        for a, b in pairs:
            xa = [r["wall_ns"] for r in g.get((a, t), [])]
            xb = [r["wall_ns"] for r in g.get((b, t), [])]
            row.append(ratio_text(xb, xa) if xa and xb else "–")
            if xa and xb:
                geo[(a, b)].append(bl.median(xb) / bl.median(xa))
        body.append(row)
    body.append(["**geometric mean**"] + [f"**{geomean(geo[p]):.2f}×**" if geo[p] else "–" for p in pairs])
    out.append(table(hdr, body))
    summary["convert_speedup_geomean"] = {f"{a} vs {b}": geomean(geo[(a, b)]) for a, b in pairs}

    out.append("\n## Converter peak memory (sampled anonymous RSS, MB, median)\n")
    out.append("RssAnon sampled every 20 ms (/proc); excludes the mapped input and file-backed pages. "
               "ru_maxrss is not used: it includes the forked Python image (~20 MB floor).\n")
    hdr = ["trace"] + tools
    body = []
    for t in traces:
        row = [short(t)]
        for tool in tools:
            row.append(anon_mb(g.get((tool, t), [])))
        body.append(row)
    out.append(table(hdr, body))
    out.append(SHORT_RUN_NOTE)
    return "\n".join(out)


def anon_mb(rs):
    """Median sampled RssAnon (MB) of a cell, with a dagger when the runs are too short for the
    20 ms sampler (median wall < 60 ms, i.e. fewer than 3 samples): then it is a lower bound."""
    xs = [r["peak_rss_anon_kb"] * KB_TO_MB for r in rs if r.get("peak_rss_anon_kb")]
    if not xs:
        return "–"
    short_run = bl.median([r["wall_ns"] / 1e6 for r in rs if r.get("wall_ns")] or [1e9]) < SHORT_RUN_MS
    return fmt(bl.median(xs)) + ("†" if short_run else "")


SHORT_RUN_MS = 60
SHORT_RUN_NOTE = ("† median run shorter than 60 ms (fewer than three 20 ms samples): the sampler may miss the peak, "
                  "so the value is a lower bound (dlrm's 0.1 MB is a sample taken right after exec).\n")


def size_table(manifest, traces, summary):
    out = ["## File sizes (bytes per operation; ratio to main's self-describing file)\n",
           "legacy = 39-byte records (BASE/main/dsc identical); sd = main (offset encoding); dsc = branch default "
           "(auto: dictionary where smaller); dsc-offset = branch with --encoding offset.\n"]
    hdr = ["trace", "records", "GOAL B/op", "legacy B/op", "sd B/op", "dsc-offset B/op", "dsc B/op", "dsc / sd",
           "record bits sd → dsc"]
    body, ratios = [], []
    for t in traces:
        e = manifest["traces"].get(t)
        if not e or "files" not in e:
            continue
        f = e["files"]
        n = e.get("generation", {}).get("records") or e["spec"]["records"]
        goal = f.get("goal", {}).get("bytes") or e.get("goal_bytes")
        per = lambda k: f[k]["bytes"] / n if k in f else None  # noqa: E731
        ratio = f["dsc"]["bytes"] / f["sd"]["bytes"] if "dsc" in f and "sd" in f else None
        if ratio:
            ratios.append(ratio)
        body.append([short(t), f"{n:,}", fmt(goal / n if goal else None), fmt(per("legacy")), fmt(per("sd")),
                     fmt(per("dsc-offset")), fmt(per("dsc")), f"{ratio:.2f}" if ratio else "–",
                     f"{e.get('record_bits')} → {e.get('dsc_record_bits')}"])
    body.append(["**geometric mean**", "", "", "", "", "", "", f"**{geomean(ratios):.2f}**", ""])
    summary["dsc_over_sd_size_geomean"] = geomean(ratios)
    out.append(table(hdr, body))
    ident = defaultdict(lambda: [0, 0])
    for t in traces:
        for k, v in (manifest["traces"].get(t, {}).get("byte_identity") or {}).items():
            ident[k][0] += 1
            ident[k][1] += bool(v.get("identical"))
    if ident:
        out.append("\n### Byte identity checks (traces ≤ 1.1e6 records)\n")
        out.append(table(["writer", "identical / checked"], [[k, f"{v[1]} / {v[0]}"] for k, v in sorted(ident.items())]))
    return "\n".join(out)


def e2e_tables(rows, summary):
    out = []
    g = group(rows, "e2e", {"dsc_e2e", "dsc_e2e_large"}, lambda r: (r["config"], r["trace"]))
    traces = traces_of(g)
    configs = [c for c in E2E_CONFIGS if any(k[0] == c for k in g)]
    out.append("## End-to-end simulation (LogGOPSim wall ms, median)\n")
    out.append("Each build reads its own files: MAIN-* main's .sd.bin, DSC-* the branch's .dsc.bin (auto encoding), "
               "DSC-offset-* the branch's offset-only file, DSC-mainfile-* main's file read by the branch. Every "
               "config's simulation output is identical to BASE (correctness gate).\n")
    body = []
    for t in traces:
        body.append([short(t)] + [fmt(bl.median([r["wall_ns"] / 1e6 for r in g[(c, t)]])) if g.get((c, t)) else "–"
                                  for c in configs])
    out.append(table(["trace"] + configs, body))
    pairs = [("DSC-interp", "MAIN-interp"), ("DSC-spec-warm", "MAIN-spec-warm"), ("DSC-offset-interp", "MAIN-interp"),
             ("DSC-legacyfile", "MAIN-legacyfile"), ("DSC-interp", "BASE"), ("MAIN-interp", "BASE")]
    out.append("\n### Ratios (time of the second / time of the first; >1 = first is faster), bootstrap 95% CI\n")
    body, geo = [], defaultdict(list)
    for t in traces:
        row = [short(t)]
        for a, b in pairs:
            xa = [r["wall_ns"] for r in g.get((a, t), [])]
            xb = [r["wall_ns"] for r in g.get((b, t), [])]
            row.append(ratio_text(xb, xa) if xa and xb else "–")
            if xa and xb:
                geo[(a, b)].append(bl.median(xb) / bl.median(xa))
        body.append(row)
    body.append(["**geometric mean**"] + [f"**{geomean(geo[p]):.3f}×**" if geo[p] else "–" for p in pairs])
    out.append(table(["trace"] + [f"{a} vs {b}" for a, b in pairs], body))
    summary["e2e_speedup_geomean"] = {f"{a} vs {b}": geomean(geo[(a, b)]) for a, b in pairs}

    out.append("\n### Load phase (header, plan, JIT, dependency validation, roots; ms, median) — where formats differ\n")
    body = []
    for t in traces:
        row = [short(t)]
        for c in configs:
            xs = [r["phases"]["phases"].get("load", 0) / 1e6 for r in g.get((c, t), [])
                  if isinstance(r.get("phases"), dict) and r["phases"].get("phases")]
            row.append(fmt(bl.median(xs), 2) if xs else "–")
        body.append(row)
    out.append(table(["trace"] + configs, body))

    out.append("\n### Simulator peak memory (MB: ru_maxrss; sampled RssAnon in parentheses)\n")
    body = []
    for t in traces:
        row = [short(t)]
        for c in configs:
            rs = g.get((c, t), [])
            if not rs:
                row.append("–")
                continue
            rss = bl.median([r["maxrss_kb"] * KB_TO_MB for r in rs])
            row.append(f"{fmt(rss)} ({anon_mb(rs)})")
        body.append(row)
    out.append(table(["trace"] + configs, body))
    out.append(SHORT_RUN_NOTE)
    return "\n".join(out)


def memlimit_table(rows):
    g = group(rows, "convert", {"dsc_memory_limit"}, lambda r: (r["tool"], r["trace"]))
    if not g:
        return ""
    traces = traces_of(g)
    tools = [t for t in MEMLIMIT_TOOLS if any(k[0] == t for k in g)]
    out = ["## Memory limit (txt2bin, 8 threads): wall s / peak anonymous RSS MB / output MB\n",
           "Default limit = a quarter of physical memory (this WSL VM: 4182 MB of 15.5 GiB). Above the limit the "
           "branch scans to disk in ≤16 MiB windows; the limit also bounds dictionary collection, which may change "
           "the output (then dsc-auto at different limits writes different files).\n"]
    body = []
    for t in traces:
        row = [short(t)]
        for tool in tools:
            rs = g.get((tool, t), [])
            if not rs:
                row.append("–")
                continue
            w = bl.median([r["wall_ns"] / 1e9 for r in rs])
            a = bl.median([r["peak_rss_anon_kb"] * KB_TO_MB for r in rs if r.get("peak_rss_anon_kb")] or [float("nan")])
            o = rs[0].get("output_bytes")
            how = (rs[0].get("read_how") or "").lower()
            how = "disk scan" if "disk" in how or "temporary" in how else "scan" if "scan" in how else \
                "parse" if "pars" in how else ""
            row.append(f"{w:.2f} s / {fmt(a, 0)} MB / {fmt(o / 1e6 if o else None)}" + (f" ({how})" if how else ""))
        body.append(row)
    out.append(table(["trace"] + tools, body))
    return "\n".join(out)


STANDARD_FIELDS = 11  # fields every GOAL operation has; the rest of a schema report's fields are custom
PARSED_BYTES_PER_OP = 350  # the branch's report: a parsed rank costs about 350 B per operation


def memory_model(t, chars, threads):
    """Analytical peak memory (bytes) of the two ways of reading, from the branch's own formulas:
    scan in memory = lines * (52 + 8 C) (report, 'Scan memory bound'), lines ~ operations + dependency
    lines + 3 per rank; parsing = min(threads, ranks) * largest rank * ~350 B (one parsed rank per thread)."""
    c = chars.get(t)
    if not c or not c.get("ops"):
        return None, None
    custom = max(0, len(c.get("fields_dsc") or {}) - STANDARD_FIELDS)
    lines = c["ops"] * (1 + (c.get("edges_per_op") or 0)) + 3 * c["ranks"]
    scan = lines * (52 + 8 * custom)
    parse = min(threads, c["ranks"]) * (c.get("largest_rank") or c["ops"] / c["ranks"]) * PARSED_BYTES_PER_OP
    return scan, parse


def sweep_tables(rows, manifest, chars=None):
    chars = chars or {}
    gc = group(rows, "convert", {"mem_sweep_convert", "dsc_convert", "dsc_memory_limit"},
               lambda r: (r["tool"], r["trace"]))
    ge = group(rows, "e2e", {"mem_sweep_e2e", "dsc_e2e", "dsc_e2e_large"}, lambda r: (r["config"], r["trace"]))
    dims = {
        "ranks (stencil3d, 1e7 operations)": [f"stencil3d-p{p}-n1e7-inferred" for p in (64, 512, 4096, 32768)],
        "operations (stencil3d, 64 ranks)": [f"stencil3d-p64-n{n}-inferred" for n in ("1e5", "1e6", "1e7", "5e7")],
        "field entropy (stencil3d, 64 ranks, 1e6)": [f"stencil3d-p64-n1e6-{s}" for s in ("inferred", "custom", "wide")],
        "structure (1e6 operations)": ["stencil3d-p64-n1e6-inferred", "allreduce_rd-p64-n1e6-inferred",
                                       "allreduce_ring-p64-n1e6-inferred", "alltoall-p64-n1e6-inferred",
                                       "moe_alltoall-p32-n1e6-inferred", "pipeline_1f1b-p16-n1e6-inferred",
                                       "dp_nccl-p16-n1e6-inferred"],
        "rank skew (ATLAHS: 2-4 large ranks vs many small)": [
            "atlahs_vllm_8_rt-p2-n2.31767e6-inferred", "atlahs_mmada_8_rt-p2-n1.91708e6-inferred",
            "atlahs_llama7b_16_rt-p4-n5.32423e6-inferred", "atlahs_icon_64-p64-n3.09815e6-inferred",
            "atlahs_hpcg_32-p32-n4.09482e6-inferred"],
    }
    out = ["## Worst-case memory: one dimension at a time (supervisor note b)\n",
           "Peak anonymous RSS (sampled every 20 ms) in bytes per operation, MB in parentheses, for the converter and "
           "the simulator (ru_maxrss would add a ~20-28 MB floor from the forked Python image). Edges = dependency entries per operation. model scan = the branch's scan bound, lines x "
           "(52 + 8 x custom fields); model parse t8 = min(8, ranks) x largest rank x 350 B (one parsed rank per "
           "thread). Both are the branch report's formulas, evaluated on this trace (bench/results/dsc/traces.json).\n"]
    for title, traces in dims.items():
        body = []
        for t in traces:
            e = manifest["traces"].get(t, {})
            n = e.get("generation", {}).get("records") or e.get("spec", {}).get("records")
            edges = e.get("generation", {}).get("edges")
            if not n:
                continue
            row = [short(t), f"{n:,}", fmt(edges / n if edges else None, 2), fmt(e.get("record_bits"), 0),
                   fmt(e.get("dsc_record_bits"), 0)]
            for tool in SWEEP_TOOLS:
                xs = [r["peak_rss_anon_kb"] * 1024 for r in gc.get((tool, t), []) if r.get("peak_rss_anon_kb")]
                row.append(f"{bl.median(xs) / n:.0f} ({bl.median(xs) / 1e6:.0f})" if xs else "–")
            scan, parse = memory_model(t, chars, 8)
            row += [f"{scan / n:.0f} ({scan / 1e6:.0f})" if scan else "–",
                    f"{parse / n:.0f} ({parse / 1e6:.0f})" if parse else "–"]
            for c in ("BASE", "MAIN-interp", "DSC-interp"):
                xs = [r["peak_rss_anon_kb"] * 1024 for r in ge.get((c, t), []) if r.get("peak_rss_anon_kb")]
                row.append(f"{bl.median(xs) / n:.0f} ({bl.median(xs) / 1e6:.0f})" if xs else "–")
            body.append(row)
        if body:
            out.append(f"\n### {title}\n")
            out.append(table(["trace", "ops", "edges/op", "sd bits", "dsc bits"] + [f"conv {t}" for t in SWEEP_TOOLS]
                             + ["model scan", "model parse t8", "sim BASE", "sim MAIN", "sim DSC"], body))
    return "\n".join(out)


def micro_table(rows):
    g = defaultdict(list)
    for r in rows:
        if r["kind"] == "micro" and r["experiment"].startswith("dsc_micro"):
            g[(r["experiment"].replace("dsc_micro_", ""), r["variant"], r["trace"])].append(r)
    if not g:
        return ""
    traces = sorted({k[2] for k in g})
    cols = [("main", "legacy"), ("main", "plan"), ("main", "jit"), ("dsc", "legacy"), ("dsc", "plan"), ("dsc", "jit"),
            ("dsc_offset", "plan"), ("dsc_offset", "jit")]
    cols = [c for c in cols if any(k[:2] == c for k in g)]
    out = ["## Decoding micro-benchmark (ns per record, sequential order, LogGOPSim fields; median)\n",
           "main = main's build on its .sd.bin; dsc = the branch on its .dsc.bin (dictionary lookups); dsc_offset = "
           "the branch on its offset-only file. 'checksums' says whether main and dsc decode identical values.\n"]
    body = []
    for t in traces:
        row = [short(t)]
        for c in cols:
            xs = [r["ns_per_record"] for r in g.get((*c, t), [])]
            row.append(fmt(bl.median(xs), 1) if xs else "–")
        sums = {k[0]: rs[0].get("checksum") for k, rs in g.items() if k[2] == t and k[1] == "plan"}
        row.append("equal" if len(set(sums.values())) == 1 and len(sums) > 1 else f"differ {sums}")
        body.append(row)
    out.append(table(["trace"] + [f"{a}/{b}" for a, b in cols] + ["checksums"], body))
    return "\n".join(out)


def plots(out: Path, rows, manifest):
    """Static figures for the report; tables.md is their table view. Hues: the dataviz skill's validated
    default order (as analyze.py), in fixed order; markers differ per series (secondary encoding)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not available: no plots (tables only)")
        return
    ink, muted = "#0b0b0b", "#52514e"
    slot = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
    markers = ["o", "^", "D", "s"]
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": muted, "axes.labelcolor": ink, "xtick.color": muted, "ytick.color": muted,
                         "axes.grid": True, "grid.color": "#e4e3df", "grid.linewidth": 0.6, "legend.frameon": False,
                         "lines.linewidth": 2, "lines.markersize": 6, "savefig.dpi": 200})
    out.mkdir(parents=True, exist_ok=True)

    # 1. Conversion time per trace, traces ordered by GOAL size; series dodged so that none hides another.
    g = group(rows, "convert", {"dsc_convert"}, lambda r: (r["tool"], r["trace"]))
    tools = [("main-sd-t8", "main (parse per rank)"), ("dsc-auto-t8", "branch default (scan on CPU)"),
             ("dsc-scan-gpu-t8", "branch, scan on GPU"), ("dsc-parse-once-t8", "branch, parse once")]

    def goal_bytes(t):
        e = manifest["traces"].get(t, {})
        return e.get("files", {}).get("goal", {}).get("bytes") or e.get("goal_bytes") or 0

    def med(tool, t):
        v = [r["wall_ns"] / 1e9 for r in g.get((tool, t), [])]
        return bl.median(v) if v else None
    traces = sorted({k[1] for k in g}, key=goal_bytes)
    if traces:
        ratios = [med("main-sd-t8", t) / med("dsc-auto-t8", t) for t in traces
                  if med("main-sd-t8", t) and med("dsc-auto-t8", t)]
        fig, ax = plt.subplots(figsize=(9, 4))
        for i, (tool, label) in enumerate(tools):
            pts = [(j + (i - 1.5) * 0.17, med(tool, t)) for j, t in enumerate(traces) if med(tool, t)]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], linestyle="none", marker=markers[i], color=slot[i],
                    label=label, markersize=6, markeredgecolor="white", markeredgewidth=0.8)
        ax.set_yscale("log")
        ax.set_xticks(range(len(traces)), [short(t) for t in traces], rotation=60, ha="right", fontsize=7)
        ax.set_ylabel("txt2bin wall time, 8 threads (s, log)")
        ax.set_title(f"The branch's default converts {min(ratios):.1f}–{max(ratios):.0f}× faster than main "
                     f"(geometric mean {geomean(ratios):.1f}×)", loc="left", fontsize=10, color=ink)
        ax.legend(loc="upper left", fontsize=8, ncol=2)
        ax.grid(axis="x", visible=False)
        fig.text(0.01, 0.01, "Traces ordered by GOAL text size; A: = ATLAHS. Medians; CIs in tables.md.",
                 fontsize=7, color=muted)
        fig.tight_layout(rect=(0, 0.03, 1, 1))
        fig.savefig(bl.new_path(out / "convert_time.png"))
        plt.close(fig)

    # 2. Bytes per operation by format.
    sized = [t for t in traces if all(k in manifest["traces"].get(t, {}).get("files", {}) for k in ("legacy", "sd", "dsc"))]
    if sized:
        kinds = [("legacy", "legacy (39-byte records)"), ("sd", "self-describing, main"), ("dsc", "self-describing, branch")]
        fig, ax = plt.subplots(figsize=(9, 3.8))
        width = 0.27
        per = {}
        for i, (k, label) in enumerate(kinds):
            vals = []
            for t in sized:
                e = manifest["traces"][t]
                n = e.get("generation", {}).get("records") or e["spec"]["records"]
                vals.append(e["files"][k]["bytes"] / n)
            per[k] = vals
            ax.bar([j + (i - 1) * width for j in range(len(sized))], vals, width=width * 0.9, color=slot[i], label=label)
        ax.set_xticks(range(len(sized)), [short(t) for t in sized], rotation=60, ha="right", fontsize=7)
        ax.set_ylabel("bytes per operation")
        ax.set_ylim(0, 62)
        shrink = geomean([b / a for a, b in zip(per["sd"], per["dsc"])])
        ax.set_title(f"The branch's files are {100 * (1 - shrink):.0f}% smaller than main's (geometric mean)",
                     loc="left", fontsize=10, color=ink)
        ax.legend(loc="upper left", fontsize=8, ncol=3)
        ax.grid(axis="x", visible=False)
        fig.tight_layout()
        fig.savefig(bl.new_path(out / "file_size.png"))
        plt.close(fig)

    # 3. Peak memory vs operations (stencil3d, 64 ranks): converter and simulator side by side. Sampled anonymous
    #    RSS in both panels (ru_maxrss has a ~20-28 MB floor from the forked Python image).
    sweep = [f"stencil3d-p64-n{n}-inferred" for n in ("1e5", "1e6", "1e7", "5e7")]
    gc = group(rows, "convert", {"mem_sweep_convert", "dsc_convert", "dsc_memory_limit"}, lambda r: (r["tool"], r["trace"]))
    ge = group(rows, "e2e", {"mem_sweep_e2e", "dsc_e2e", "dsc_e2e_large"}, lambda r: (r["config"], r["trace"]))
    ops = {t: manifest["traces"].get(t, {}).get("generation", {}).get("records") for t in sweep}
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
    panels = (
        (axes[0], gc, [("main-sd-t8", "main, 8 threads", "-"), ("dsc-parse-once-t8", "branch, parse once, 8 thr.", "--"),
                       ("dsc-auto-t8", "branch default, 8 threads", "-"), ("main-sd-t1", "main, 1 thread", "-")],
         "txt2bin"),
        (axes[1], ge, [("BASE", "upstream, legacy file", "-"), ("MAIN-interp", "main, its file", "-"),
                       ("DSC-interp", "branch, its file", "--")],
         "LogGOPSim"))
    for ax, src, series, title in panels:
        for i, (name, label, style) in enumerate(series):
            xs, ys = [], []
            for t in sweep:
                v = [r["peak_rss_anon_kb"] * KB_TO_MB for r in src.get((name, t), []) if r.get("peak_rss_anon_kb")]
                if v and ops[t]:
                    xs.append(ops[t])
                    ys.append(bl.median(v))
            if xs:
                k = [s[0] for s in series].index(name)
                color = slot[[0, 2, 1, 3][k]] if ax is axes[0] else slot[k]
                mk = markers[[0, 2, 1, 3][k]] if ax is axes[0] else markers[k]
                ax.plot(xs, ys, marker=mk, color=color, label=label, linestyle=style,
                        markeredgecolor="white", markeredgewidth=0.8)
                if name == "dsc-auto-t8" and len(xs) == 4:
                    ax.annotate("columns > 1/4 RAM:\nscan to disk", (xs[-1], ys[-1]), xytext=(-70, -38),
                                textcoords="offset points", fontsize=7, color=muted,
                                arrowprops={"arrowstyle": "-", "color": muted, "linewidth": 0.6})
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("operations (stencil3d, 64 ranks)")
        ax.set_ylabel("peak anonymous memory (MB, log)")
        ax.set_title(title, loc="left", fontsize=10, color=ink)
        ax.legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(bl.new_path(out / "memory_vs_ops.png"))
    plt.close(fig)
    print(f"plots in {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("campaigns", nargs="+")
    ap.add_argument("--out", type=Path, default=bl.BENCH / "results" / "dsc")
    ap.add_argument("--manifest", type=Path)
    a = ap.parse_args()
    rows = load(a.campaigns)
    manifest = json.loads((a.manifest or bl.traces_dir() / "manifest.json").read_text())
    summary = {"campaigns": [Path(c).name for c in a.campaigns], "runs": len(rows)}
    chars_file = a.out / "traces.json"  # bench/trace_characteristics.py
    chars = json.loads(chars_file.read_text()) if chars_file.exists() else {}
    a.out.mkdir(parents=True, exist_ok=True)
    conv_traces = sorted({r["trace"] for r in rows if r["kind"] in ("convert", "e2e")},
                         key=lambda t: (t.startswith("atlahs"), t))
    parts = ["# main vs feature/disk-scan-conversion: tables\n",
             f"Generated by bench/analyze_dsc.py from {', '.join(summary['campaigns'])} ({len(rows)} measurements).\n",
             convert_tables(rows, manifest, summary), size_table(manifest, conv_traces, summary),
             memlimit_table(rows), e2e_tables(rows, summary), micro_table(rows), sweep_tables(rows, manifest, chars)]
    tables_file = bl.new_path(a.out / "tables.md")
    tables_file.write_text("\n\n".join(p for p in parts if p) + "\n")
    bl.new_path(a.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    plots(a.out / "plots", rows, manifest)
    print(f"wrote {tables_file}")


if __name__ == "__main__":
    main()
