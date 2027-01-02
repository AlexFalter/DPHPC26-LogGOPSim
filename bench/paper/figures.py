#!/usr/bin/env python3
"""The paper's figures (pgfplots) and tables (booktabs), from raw data only.

usage: figures.py --campaign DIR [--events DIR] [--sizes DIR]... [--traces-dir DIR] [--atlahs DIR]
                  [--formats DIR] [--extra DIR] [--second DIR] [--threads DIR] [--gpu-compare DIR]... [--only ITEM,...] [--preview] --out DIR

--campaign  a campaign directory of run.py with configs/paper.json (its tables are rebuilt by analyze.py
            into a temporary directory)
--events    a directory of lgs_bugs/count_events.py
--sizes     directories searched for breakdown.csv (formats/size_breakdown.py) and sizes.jsonl
            (formats/compressibility.py); may be given several times
--traces-dir  where the legacy files are (tab-traces); default: the campaign's
--atlahs    a results directory of atlahs/htsim_compare.py with runs.jsonl and csv/ (tab-atlahs)
--formats   searched for the one results directory of formats/formats_access.py (tab-formats)
--extra     the repetition campaign (upstream as C++23, 865cfc6, MoE 8x8B without grouping): tab-app-ratios, tab-app-ablation
--second    the campaign of the second machine: tab-app-ratios
--threads   the campaign with the converter on 1 to 8 threads: tab-app-threads
--gpu-compare  one results directory of cluster/gpu_compare.sbatch per GPU, in the order of the rows (tab-app-gpu)

Writes ITEM.tex (to be used with \\input; first line: campaign, commit, command) and ITEM.caption.txt
(the facts a caption needs) into the new directory --out. An item whose input is missing fails with a
message and the others are still written; the exit status is then 1. --preview also builds
preview.pdf in a temporary directory with latexmk, in the paper's class, and copies it to --out.
MB = 10^6 bytes.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict
from math import ceil, floor
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BENCH / "lib"))
import benchlib as bl  # noqa: E402
import grid  # noqa: E402

REPORT = BENCH.parent / "report" / "final-report"
MOE = "moe8x8b"

# One name, colour and marker per configuration, in every figure. They differ in lightness and shape.
STYLE = {
    "BASE": ("Upstream", "black", "square*", "black"),
    "FINAL-legacy": ("ours, legacy file", "blue!70!black", "*", "blue!70!black"),
    "FINAL-new": ("ours, new format", "orange!90!black", "triangle*", "orange!90!black"),
    "FINAL-legacy-lazy": ("ours, legacy file, lazy", "blue!70!black", "o", "white"),
    "FINAL-new-lazy": ("ours, new format, lazy", "orange!90!black", "triangle", "white"),
}
ATLAHS_NAMES = {"cloverleaf_8": "CloverLeaf", "dlrm_4_rt": "DLRM", "grok_32": "Grok", "hpcg_32": "HPCG",
                "icon_64": "ICON", "lammps_64": "LAMMPS", "llama7b_16_rt": "Llama 7B", "lulesh_27": "LULESH",
                "milc_32": "MILC", "mmada_8_rt": "MMaDA", "moe8x8b_64_rt": "MoE 8x8B", "openmx_32": "OpenMX",
                "vllm_8_rt": "vLLM"}
SYNTHETIC = {"stencil3d": "Stencil", "alltoall": "Alltoall", "dp_nccl": "DP NCCL", "moe_alltoall": "MoE alltoall",
             "pipeline_1f1b": "Pipeline 1F1B", "allreduce_rd": "Allreduce RD", "allreduce_ring": "Allreduce ring"}
DEFAULT_RANKS = {"stencil3d": 64, "alltoall": 64, "dp_nccl": 16, "moe_alltoall": 32, "pipeline_1f1b": 16,
                 "allreduce_rd": 64, "allreduce_ring": 64}


class Missing(Exception):
    """An input of one item is not there."""


def short_name(tid):
    """The one short name of a trace, used by every item."""
    m = re.fullmatch(r"atlahs_(.+)-p\d+-n[0-9.]+e\d+-inferred", tid)
    if m:
        if m.group(1) not in ATLAHS_NAMES:
            raise Missing(f"no short name for {tid}")
        return ATLAHS_NAMES[m.group(1)]
    m = re.fullmatch(r"(.+)-p(\d+)-n([0-9.]+)e(\d+)-(inferred|custom|wide)", tid)
    if not m or m.group(1) not in SYNTHETIC:
        raise Missing(f"no short name for {tid}")
    kind, ranks, mant, exp, schema = m.groups()
    name = SYNTHETIC[kind] + (f" {mant}e{exp}" if kind == "stencil3d" else "")
    if int(ranks) != DEFAULT_RANKS[kind] and not (kind == "dp_nccl" and ranks == "64"):
        name += f", {int(ranks):,} r."
    return name + ("" if schema == "inferred" else f", {schema}")


def tex(text):
    return str(text).replace("\\", r"\textbackslash{}").replace("_", r"\_").replace("%", r"\%").replace("&", r"\&")


def num(x, digits=3):
    """digits significant digits, no exponent, thousands separated."""
    if x == 0:
        return "0"
    from math import log10
    decimals = max(0, digits - 1 - floor(log10(abs(x))))
    return f"{round(x, decimals):,.{decimals}f}"


def coord(x, digits=3):
    """Like num, but as pgfplots reads it: without thousands separators."""
    return num(x, digits).replace(",", "")


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def jsonl(path):
    """Complete lines only: a file may still be being written."""
    text = Path(path).read_text()
    return [json.loads(l) for l in text[:text.rfind("\n") + 1].splitlines() if l.strip()]


class Data:
    def __init__(self, a, tmp):
        self.a, self.tmp = a, tmp
        self._analysed = {}

    @property
    def campaign(self):
        if not self.a.campaign or not (self.a.campaign / "runs.jsonl").exists():
            raise Missing("no campaign directory with runs.jsonl (--campaign)")
        return self.a.campaign

    def metadata(self):
        return json.loads((self.campaign / "metadata.json").read_text())

    def table(self, name, of="campaign"):
        """A table of analyze.py for the main campaign, or for the one given as --extra, --second or --threads."""
        directory = self.campaign if of == "campaign" else getattr(self.a, of)
        if not directory or not (directory / "runs.jsonl").exists():
            raise Missing(f"no campaign directory with runs.jsonl (--{of})")
        if of not in self._analysed:
            run = subprocess.run([sys.executable, str(BENCH / "analyze.py"), str(directory), "--out-name", "t",
                                  "--no-plots"], env={**os.environ, "BENCH_RESULTS": str(self.tmp / of)},
                                 capture_output=True, text=True)
            if run.returncode:
                raise Missing(f"analyze.py failed: {run.stderr[-1500:]}")
            self._analysed[of] = self.tmp / of / "tables" / "t"
        path = self._analysed[of] / f"{name}.csv"
        if not path.exists():
            raise Missing(f"the campaign has no table {name}")
        return read_csv(path)

    def runs(self, experiment):
        rs = [r for r in jsonl(self.campaign / "runs.jsonl")
              if r.get("experiment") == experiment and not r.get("warmup") and r.get("status") == "ok"]
        if not rs:
            raise Missing(f"the campaign has no successful runs of experiment {experiment}")
        return rs

    def events(self):
        if not self.a.events or not (self.a.events / "counts.jsonl").exists():
            raise Missing("no directory with counts.jsonl (--events)")
        return [r for r in jsonl(self.a.events / "counts.jsonl") if r["method"] == "counter"]

    def size_files(self, name):
        found = sorted(p for d in self.a.sizes or [] for p in Path(d).rglob(name))
        if not found:
            raise Missing(f"no {name} under --sizes")
        return found

    def compressed(self):
        """(trace, form, tool) -> row of compressibility.py; rows of several runs must agree."""
        rows = {}
        for path in self.size_files("sizes.jsonl"):
            for r in jsonl(path):
                key = (r["trace"], r["form"], r["tool"])
                if key in rows and any(rows[key][k] != r[k] for k in ("bytes", "compressed_bytes")):
                    raise Missing(f"two different sizes of {key}")
                rows[key] = r
        commits = {r["v4_origin"].split()[-1] for r in rows.values()}
        if len(commits) != 1:
            raise Missing(f"compressed sizes of version-4 files of different builds: {sorted(commits)}")
        return rows

    def breakdown(self):
        rows = {}
        for path in self.size_files("breakdown.csv"):
            for r in read_csv(path):
                if r["ranks"]:  # not a total
                    if r["trace"] in rows and rows[r["trace"]] != r:
                        raise Missing(f"two different breakdowns of {r['trace']}")
                    rows[r["trace"]] = r
        return rows

    def atlahs(self, question):
        if not self.a.atlahs or not (self.a.atlahs / "runs.jsonl").exists():
            raise Missing("no htsim results directory with runs.jsonl (--atlahs)")
        path = self.a.atlahs / "csv" / f"compare_{question}.csv"
        if not path.exists():
            raise Missing(f"no {path} (htsim_compare.py summary writes it)")
        return read_csv(path)

    def formats(self):
        """The directory of formats_access.py, its sizes and its cells."""
        found = sorted(p.parent for p in self.a.formats.rglob("cells.csv")) if self.a.formats else []
        if len(found) != 1:
            raise Missing(f"--formats: {len(found)} directories with cells.csv, not one")
        return found[0], read_csv(found[0] / "sizes.csv"), read_csv(found[0] / "cells.csv")

    def header(self, source):
        if source == "breakdown":
            commits = {r["v4_origin"].split()[-1] for r in self.breakdown().values()}
            if len(commits) != 1:
                raise Missing(f"breakdowns of version-4 files of different builds: {sorted(commits)}")
            name = "+".join(sorted({p.parent.name for p in self.size_files("breakdown.csv")}))
            commit = commits.pop()
        elif source == "atlahs":
            runs = jsonl(self.a.atlahs / "runs.jsonl")
            name = self.a.atlahs.name
            found = {v: {r["commit"][:7] for r in runs if r["version"] == v} for v in ATLAHS_VERSIONS}
            if any(len(c) != 1 for c in found.values()):
                raise Missing(f"runs.jsonl: not one commit per version: {found}")
            commit = ", ".join(f"{v} = {c.pop()}" for v, c in found.items())
        elif source == "campaign":
            name, commit = self.campaign.name, self.metadata()["builds"]["final"]["commit"]
        elif source == "threads":
            name, commit = self.a.threads.name, json.loads((self.a.threads / "metadata.json").read_text())["builds"]["final"]["commit"]
        elif source == "formats":
            name = self.formats()[0].name
            commit = json.loads((self.formats()[0] / "metadata.json").read_text())["build"]["commit"]
        elif source == "events":
            name, commit = self.a.events.name, json.loads((self.a.events / "meta.json").read_text())["builds"]["final"]
        else:
            rows = self.compressed()
            name = "+".join(sorted({p.parent.name for p in self.size_files("sizes.jsonl")}))
            commit = next(iter(rows.values()))["v4_origin"].split()[-1]
        argv = " ".join(["figures.py", *sys.argv[1:]])
        return f"% campaign: {name}; commit: {commit}; command: {argv}\n"


# ------------------------------------------------------------------ figures

AXIS = r"""tick label style={font=\scriptsize}, label style={font=\footnotesize},
  legend style={font=\scriptsize, draw=none, fill=none}, legend cell align=left"""


def coords(points):
    return " ".join(f"({x},{y})" for x, y in points)


def fig_size(d):
    wanted = [r"atlahs_moe8x8b_64_rt-", r"atlahs_llama7b_16_rt-", r"atlahs_icon_64-",
              r"stencil3d-p64-n1e7-inferred$", r"stencil3d-p32768-n1e7-inferred$", r"alltoall-p64-n1e6-inferred$"]
    rows, compressed = d.breakdown(), d.compressed()
    traces = []
    for pattern in wanted:
        found = [t for t in rows if re.match(pattern, t)]
        if len(found) != 1:
            raise Missing(f"size_breakdown has {len(found)} traces for {pattern}")
        traces.append(found[0])
    # Colours: not those of STYLE, which stand for the configurations; they differ in lightness, also when printed grey.
    parts = [("records", ("records",), "4a3aa7"), ("dependencies", ("dependencies",), "1baf7a"),
             (None, ("roots", "header", "rank_table"), "777777")]  # under 0.1 bytes, too small to see: no legend entry
    y = {}  # trace index, form -> position: two bars per trace, ours below
    for i, t in enumerate(traces):
        base = (len(traces) - 1 - i) * 3
        y[i, "legacy"], y[i, "v4"] = base + 1, base
    plots = []
    for label, keys, fill in parts:
        pts = []
        for i, t in enumerate(traces):
            r = rows[t]
            for form in ("legacy", "v4"):
                pts.append((num(sum(int(r[f"{form}_{k}"]) for k in keys) / int(r["operations"]), 5), y[i, form]))
        plots.append(f"\\definecolor{{part{len(plots)}}}{{HTML}}{{{fill.upper()}}}\n\\addplot[fill=part{len(plots)}, draw=none"
                     + ("" if label else ", forget plot") + f"] coordinates {{{coords(pts)}}};"
                     + (f"\n\\addlegendentry{{{label}}}" if label else ""))
    marks = []
    for i, t in enumerate(traces):
        for form in ("legacy", "v4"):
            key = (t, form, "zstd-3")
            if key not in compressed:
                raise Missing(f"no zstd-3 size of the {form} file of {t}")
            if int(compressed[key]["operations"]) != int(rows[t]["operations"]):
                raise Missing(f"{t}: size_breakdown and compressibility count different operations")
            marks.append((num(compressed[key]["compressed_bytes"] / compressed[key]["operations"], 5), y[i, form]))
    plots.append("\\addplot[only marks, mark=diamond*, mark size=2.2pt, mark options={fill=white, draw=black, "
                 f"line width=0.7pt}}, bar shift=0pt, stack plots=false] coordinates {{{coords(marks)}}};\n"
                 "\\addlegendentry{after zstd -3}")
    ticks = ",".join(str(y[i, "v4"] + 0.5) for i in range(len(traces)))
    labels = ",".join("{" + tex(short_name(t)) + "}" for t in traces)
    totals = "\n".join(f"\\node[anchor=west, inner sep=1.5pt, font=\\scriptsize] at (axis cs:{v:.4g},{y[i, form]}) {{{v:.1f}}};"
                       for i, t in enumerate(traces) for form in ("legacy", "v4")
                       for v in [int(rows[t][f"{form}_total"]) / int(rows[t]["operations"])])
    body = rf"""\begin{{tikzpicture}}
\begin{{axis}}[xbar stacked, width=0.9\columnwidth, height=51mm, xmin=0, xmax=53, bar width=1.9mm, {AXIS},
  xlabel={{bytes per operation (upper bar: legacy, lower: ours)}}, ytick={{{ticks}}}, yticklabels={{{labels}}},
  y tick style={{draw=none}}, ymin=-1, ymax={3 * len(traces) - 1}, xmajorgrids,
  legend style={{at={{(0.46,1.02)}}, anchor=south, column sep=1pt}}, legend columns=3]
{chr(10).join(plots)}
{totals}
\end{{axis}}
\end{{tikzpicture}}
"""
    caption = ("Bytes per operation of the legacy file (upper bar of each pair) and of ours (lower), by part; "
               "roots, header and rank table take under 0.1 bytes; diamonds: size after zstd -3. Exact sizes, no error bars.")
    return d.header("sizes"), body, caption


def fig_sim(d):
    """One row per trace, recorded ones first; speedup on a linear axis with a gap, so that the intervals show.
    The totals are in tab-sim."""
    steps = d.table("e3_warm_steps")
    times = d.table("e3_warm_times")
    by = {(r["experiment"], r["trace"], r["step"]): r for r in steps}
    main = [r for r in times if r["experiment"] == "simulation" and r["config"] == "BASE"]
    traces = sorted((r for r in main if not r["trace"].startswith("total")), key=lambda r: float(r["time_ms"]))
    moe = [r for r in times if r["experiment"] == "simulation_moe" and r["config"] == "BASE"]
    if not traces or not moe:
        raise Missing("e3_warm_times needs BASE of the single traces and of MoE 8x8B")

    def label(name, ms):
        return "{" + f"{tex(name)}, {num(float(ms) / 1000, 2)} s" + "}"

    rows, gaps = [], []  # gaps: the rows that a line separates from the row above
    for recorded in (True, False):
        rows += [("simulation", r["trace"], label(short_name(r["trace"]), r["time_ms"])) for r in traces
                 if r["trace"].startswith("atlahs_") == recorded]
        if recorded:
            rows.append(("simulation_moe", moe[0]["trace"], label(short_name(moe[0]["trace"]), moe[0]["time_ms"])))
            gaps.append(len(rows))
    y, at = [], 0.0
    for i in range(len(rows)):  # from top to bottom
        at -= 1.5 if i in gaps else 1.0
        y.append(at)
    # Two linear panels with a gap: on one axis up to 20, the intervals would be thinner than the markers.
    split, panels, ends = 3.0, ([], []), ([1.0], [])
    for config, step, shift in (("FINAL-legacy", "simulator", 0.17), ("FINAL-new", "both", -0.17)):
        name, color, mark, fill = STYLE[config]
        pts = ([], [])
        for (exp, trace, _), pos in zip(rows, y):
            r = by.get((exp, trace, step))
            if r is None:
                raise Missing(f"no step {step} of {trace} in e3_warm_steps")
            v, lo, hi = (float(r[k]) for k in ("ratio", "ratio_ci_lo", "ratio_ci_hi"))
            if (lo < split) != (hi < split):
                raise Missing(f"the interval of {trace} crosses the gap of the axis at {split}")
            side = int(v > split)
            ends[side].extend((lo, hi))
            pts[side].append(f"({num(v, 4)},{pos + shift:g}) += ({num(max(hi - v, 0), 3)},0) -= ({num(max(v - lo, 0), 3)},0)")
        for side in (0, 1):
            panels[side].append(
                f"\\addplot[only marks, mark={mark}, mark size=1.2pt, color={color}, mark options={{fill={fill}}}, "
                f"error bars/.cd, x dir=both, x explicit, error mark options={{mark size=1.3pt, line width=0.5pt, rotate=90}}, "
                f"error bar style={{line width=0.5pt}}]\n  coordinates {{{' '.join(pts[side])}}};"
                + (f"\n\\addlegendentry{{{name}}}" if side == 0 else ""))
    left = (floor(min(ends[0]) * 10) / 10, ceil(max(ends[0]) * 10) / 10)
    right = (floor(min(ends[1])), ceil(max(ends[1])))
    rules = ["\n".join(f"\\draw[black!50] (axis cs:{x[0]:g},{p:g}) -- (axis cs:{x[1]:g},{p:g});" for p in (y[i] + 0.75 for i in gaps))
             for x in (left, right)]
    common = rf"""height={2.6 * -at + 4:.0f}mm, scale only axis, ymin={at - 0.7:g}, ymax=-0.3, ytick={{{",".join(f"{p:g}" for p in y)}}},
  xmajorgrids, ymajorgrids, y grid style={{black!8}}, y tick style={{draw=none}}, {AXIS}"""
    body = rf"""\begin{{tikzpicture}}
\begin{{axis}}[name=left, width=0.41\columnwidth, xmin={left[0]:g}, xmax={left[1]:g}, xtick distance=0.2, {common},
  yticklabels={{{",".join(r[2] for r in rows)}}},
  xlabel={{speedup over upstream (axis broken)}}, xlabel style={{xshift=0.07\columnwidth}},
  legend style={{at={{(0.6,1.01)}}, anchor=south}}, legend columns=2]
\draw[dashed] (axis cs:1,{at - 0.7:g}) -- (axis cs:1,-0.3);
{rules[0]}
{chr(10).join(panels[0])}
\end{{axis}}
\begin{{axis}}[at={{(left.south east)}}, anchor=south west, xshift=1.5mm, width=0.14\columnwidth, xmin={right[0]:g}, xmax={right[1]:g},
  xtick={{{",".join(str(t) for t in (5, 10, 20, 50, 100) if right[0] <= t <= right[1])}}}, {common}, yticklabels={{}}]
{rules[1]}
{chr(10).join(panels[1])}
\end{{axis}}
\end{{tikzpicture}}
"""
    n = min(int(r["n"]) for r in times if r["experiment"] in ("simulation", "simulation_moe"))
    caption = (f"Speedup over upstream (upstream's time / ours) with a warm page cache; right of 1 is faster. After each "
               f"name: upstream's time. Medians of at "
               f"least {n} runs, 95% CIs (bootstrap). The axis has a gap and two scales.")
    return d.header("campaign"), body, caption


def tab_sim(d):
    """Total times per kind of trace, every configuration."""
    by = {(r["experiment"], r["trace"], r["config"]): r for r in d.table("e3_warm_times")}
    configs = ["BASE", "FINAL-legacy", "FINAL-new", "FINAL-legacy-lazy", "FINAL-new-lazy"]
    moe = next((t for e, t, _ in by if e == "simulation_moe"), None)
    out = []
    for name, exp, trace in (("Recorded", "simulation", "total recorded"), ("\\quad HPC", "simulation", "total recorded HPC"),
                             ("\\quad AI", "simulation", "total recorded AI"), ("Generated", "simulation", "total generated"),
                             ("MoE 8x8B", "simulation_moe", moe)):
        rows = [by.get((exp, trace, c)) for c in configs]
        if None in rows:
            raise Missing(f"{trace} lacks a configuration in e3_warm_times")
        count = f" ({rows[0]['traces']})" if exp == "simulation" else ""
        out.append([name + count] + [f"{float(r['time_ms']) / 1000:.{1 if float(r['time_ms']) >= 1e5 else 2}f}" for r in rows])
    body = booktabs("lrrrrr", [["", "Up-", "Ours,", "Ours,", r"\multicolumn{2}{c}{Ours, lazy}"],
                               ["Traces", "stream", "legacy", "new", "legacy", "new"]], out)
    return d.header("campaign"), body, "Total simulation time [s] by kind of trace, files in the page cache; medians."


def memory_point(rs):
    """Median peak anonymous memory in MB with its interval (min..max below 6 runs)."""
    values = [r["peak_rss_anon_kb"] * 1024 / 1e6 for r in rs if r.get("peak_rss_anon_kb")]
    if not values:
        raise Missing(f"{rs[0]['trace']} {rs[0]['config']}: no run was long enough to sample its memory")
    m, lo, hi, exact = bl.median_ci(values)
    return m, lo, hi, exact, len(values)


def fig_mem(d):
    size = defaultdict(list)
    for r in d.runs("memory"):
        size[r["config"], r["records"]].append(r)
    lines, ns, exact = [], [], True
    short = []
    for config, (name, color, mark, fill) in STYLE.items():
        pts = []
        for records in sorted({k[1] for k in size}):
            if (config, records) not in size:
                raise Missing(f"memory: no run of {config} with {records} operations")
            rs = size[config, records]
            m, lo, hi, ex, n = memory_point(rs)
            ns.append(n)
            exact &= ex
            if any(r["wall_ns"] < 60e6 for r in rs):
                short.append(records)
            pts.append(f"({records},{coord(m, 4)}) += (0,{coord(max(hi - m, 0), 3)}) -= (0,{coord(max(m - lo, 0), 3)})")
        lines.append(f"\\addplot[mark={mark}, mark size=1.4pt, color={color}, mark options={{fill={fill}}}, error bars/.cd, "
                     f"y dir=both, y explicit, error mark options={{mark size=1.8pt, line width=0.5pt, rotate=90}}]\n  coordinates {{{' '.join(pts)}}};\n\\addlegendentry{{{name}}}")
    body = rf"""\begin{{tikzpicture}}
\begin{{axis}}[xmode=log, ymode=log, width=0.97\columnwidth, height=38mm, xlabel={{operations}},
  ylabel={{memory [MB]}}, grid=major, {AXIS},
  legend style={{at={{(0.46,1.02)}}, anchor=south, column sep=1pt}}, legend columns=3, legend image post style={{scale=0.7}}]
{chr(10).join(lines)}
\end{{axis}}
\end{{tikzpicture}}
"""
    caption = ("Peak anonymous memory of one simulation of the stencil with 64 ranks. Medians of "
               f"{min(ns)} or more runs, " + ("95% CIs" if exact else "range over the runs")
               + "; mapped file pages not included."
               + (" Some runs took under 60 ms (their peaks are lower bounds): at "
                  + ", ".join(f"{n:,}" for n in sorted(set(short))) + " operations." if short else ""))
    return d.header("campaign"), body, caption


WAYS = [("base-legacy", "Upstream"), ("base-legacy-nosync", "Upstream, no sync"), ("final-legacy", "ours, legacy file"),
        ("final-auto", "ours, new format"), ("final-parse-once", "new: parse once"),
        ("final-parse-each-pass", "new: parse per pass"), ("final-scan-disk", "new: scan to disk"),
        ("final-scan-gpu", "new: GPU scan")]


def conversion(d):
    """(way, threads) -> (total row without MoE, MoE row or None, largest peak MB over all traces)."""
    totals, per_trace = d.table("convert_totals"), d.table("convert")
    out = {}
    for way, _ in WAYS:
        for threads in (1, 8):
            tool = way if way.startswith("base") else f"{way}-t{threads}"
            if way.startswith("base") and threads != 1:
                continue
            row = {r["traces_in"]: r for r in totals if r["tool"] == tool}
            if "total without MoE" not in row:
                continue
            peaks = [float(r["peak_anon_mb"]) * 1024 * 1024 / 1e6 for r in per_trace
                     if r["tool"] == tool and r["experiment"] == "convert" and r["peak_anon_mb"]]
            out[way, threads] = (row["total without MoE"], row.get("MoE 8x8B"), max(peaks))
    if ("base-legacy", 1) not in out:
        raise Missing("convert_totals has no base-legacy")
    return out


def fig_conv(d):
    data = conversion(d)
    ways = [(w, n) for w, n in WAYS if (w, 1) in data or (w, 8) in data]
    ypos = {w: len(ways) - 1 - i for i, (w, _) in enumerate(ways)}
    series = []
    for threads, fill, shift, label in ((1, "black!70", "1.6mm", "1 thread"), (8, "black!20", "-1.6mm", "8 threads")):
        pts, notes = [], []
        for way, _ in ways:
            if (way, threads) not in data:
                continue
            row, _, peak = data[way, threads]
            v, lo, hi = (float(row[k]) / 1000 for k in ("time_ms", "ci_lo_ms", "ci_hi_ms"))
            pts.append(f"({num(v, 4)},{ypos[way]}) += ({num(max(hi - v, 0), 3)},0) -= ({num(max(v - lo, 0), 3)},0)")
            notes.append(f"\\node[anchor=west, font=\\scriptsize, yshift={shift}] at (axis cs:{num(hi, 4)},{ypos[way]}) "
                         f"{{{num(peak, 2)} MB}};")
        series.append(f"\\addplot[xbar, bar shift={shift}, fill={fill}, draw=black, error bars/.cd, x dir=both, "
                      f"x explicit]\n  coordinates {{{' '.join(pts)}}};\n\\addlegendentry{{{label}}}\n" + "\n".join(notes))
    ticks = ",".join(str(ypos[w]) for w, _ in ways)
    labels = ",".join("{" + n + "}" for _, n in ways)
    longest = max(float(v[0]["ci_hi_ms"]) / 1000 for v in data.values())
    body = rf"""\begin{{tikzpicture}}
\begin{{axis}}[width=0.91\columnwidth, height={8 * len(ways) + 18}mm, xmin=0, xmax={num(longest * 1.35, 3).replace(",", "")},
  bar width=3mm, ytick={{{ticks}}}, yticklabels={{{labels}}}, ymin=-0.6, ymax={len(ways) - 0.4}, {AXIS},
  xlabel={{total conversion time [s]}}, xmajorgrids, legend style={{at={{(0.5,1.02)}}, anchor=south}},
  legend columns=2, legend image code/.code={{\draw[#1] (0mm,-1mm) rectangle (3mm,1mm);}}]
{chr(10).join(series)}
\end{{axis}}
\end{{tikzpicture}}
"""
    row = data["base-legacy", 1][0]
    caption = (f"Time to convert {row['traces']} traces (all but MoE 8x8B), summed; upstream is single-threaded. At each "
               "bar: the largest peak anonymous memory over all traces, MoE included (sampled every 20 ms; a lower bound for "
               "runs under 60 ms). Medians of at least "
               f"{min(int(v[0]['n']) for v in data.values())} runs; 95% CIs (bootstrap), hidden where narrower than the bar's edge.")
    return d.header("campaign"), body, caption


# ------------------------------------------------------------------ tables

def booktabs(columns, header, rows, star=False, notes=()):
    out = [r"{\footnotesize\setlength{\tabcolsep}{4pt}", f"\\begin{{tabular}}{{{columns}}}", r"\toprule"]
    out += [" & ".join(h) + r" \\" for h in header]
    out.append(r"\midrule")
    for r in rows:
        out.append(r"\midrule" if r is None else " & ".join(r) + r" \\")
    out.append(r"\bottomrule")
    out += [rf"\multicolumn{{{len(header[-1])}}}{{@{{}}l}}{{{n}}} \\" for n in notes]
    out += [r"\end{tabular}}", ""]
    return "\n".join(out)


def tab_conv(d):
    data = conversion(d)
    rows = []
    for way, name in WAYS:
        cells = [name]
        for threads in (1, 8):
            if (way, threads) in data:
                total, moe, _ = data[way, threads]
                cells += [num(float(total["time_ms"]) / 1000), num(float(moe["time_ms"]) / 1000) if moe else "--"]
            else:
                cells += ["--", "--"]
        if any((way, t) in data for t in (1, 8)):
            rows.append(cells)
    n = data["base-legacy", 1][0]["traces"]
    body = booktabs("lrrrr", [["", r"\multicolumn{2}{c}{1 thread [s]}", r"\multicolumn{2}{c}{8 threads [s]}"],
                              ["", f"{n} traces", "MoE", f"{n} traces", "MoE"]], rows)
    return d.header("campaign"), body, f"Conversion time, summed over {n} traces; MoE 8x8B apart. Medians."


def largest_share(path, ranks):
    """Operations of the largest rank over all operations, from the legacy file's rank table."""
    with open(path, "rb") as f:
        magic, count = struct.unpack("<QI", f.read(12))
        if magic != 4223 or count != ranks:
            raise Missing(f"{path}: not a legacy file of {ranks} ranks")
        nodes = []
        for r in range(count):
            f.seek(14 + 16 * r)
            begin = struct.unpack("<Q", f.read(8))[0]
            f.seek(begin + 8)
            nodes.append(struct.unpack("<I", f.read(4))[0])
    return nodes


def tab_traces(d):
    meta = d.metadata()
    order = []
    for r in d.table("convert"):
        if r["experiment"] == "convert" and r["trace"] not in order:
            order.append(r["trace"])
    if not order:
        raise Missing("no traces in the convert experiment")
    directory = d.a.traces_dir or Path(meta["traces_dir"])
    rows = []
    for tid in sorted(order, key=lambda t: (not t.startswith("atlahs"), short_name(t))):
        e = meta["traces"].get(tid)
        if not e or "final_layout" not in e:
            raise Missing(f"{tid}: the campaign's manifest entry has no final_layout")
        g = e["generation"]
        path = directory / e["files"]["legacy"]["name"]
        if not path.exists() or path.stat().st_size != e["files"]["legacy"]["bytes"]:
            raise Missing(f"{path}: not the file of the campaign")
        nodes = largest_share(path, e["spec"]["ranks"])
        if sum(nodes) != g["records"]:
            raise Missing(f"{tid}: the legacy file has {sum(nodes)} operations, the manifest {g['records']}")
        source = {"goalgen": "synthetic", "import": "ATLAHS", "schedgen": "schedgen"}[g["generator"]]
        rows.append([tex(short_name(tid)), source, f"{e['spec']['ranks']:,}", f"{g['records']:,}",
                     num(g["edges"] / g["records"], 2), str(e["final_layout"]["record_bits"]),
                     f"{100 * max(nodes) / sum(nodes):.1f}\\,\\%",
                     r"\texttt{why:" + tex(tid.split("-p")[0].replace("atlahs_", "")) + "}"])
    body = booktabs("llrrrrrl", [["Trace", "Source", "Ranks", "Operations", "Dep./op.", "Bits", "Largest rank", "Why"]],
                    rows)
    return d.header("campaign"), body, ("The traces. Dep./op.: dependencies per operation; Bits: bits per record of "
                                        "the new format; Largest rank: its share of the operations. Deterministic.")


# The groups of traces in the paper: name, which traces (first match counts), what the group is for.
AI = "dlrm_4_rt|grok_32|llama7b_16_rt|mmada_8_rt|moe8x8b_64_rt|vllm_8_rt"
GROUPS = [
    ("AI, recorded", rf"atlahs_({AI})-",
     "Training and inference; up to 1.3 million operations per rank and 480 thousand tags"),
    ("HPC, recorded", r"atlahs_",
     "Applications with 2,800 to 8,000 distinct message sizes and computing times"),
    ("Stencil, extra fields", r"stencil3d-.*-(custom|wide)$",
     "Wider records: user-defined fields, or values close to the legacy widths"),
    ("Stencil, length", r"stencil3d-p(16|64)-",
     "Memory, conversion time and the cost of compiling by number of operations"),
    ("Stencil, ranks", r"stencil3d-",
     "Cost per rank, in the file and in the queues"),
    ("Collectives", r"(alltoall|allreduce_rd|allreduce_ring|moe_alltoall|pipeline_1f1b|dp_nccl)-",
     "Load on the event and message queues, from chains to all pairs; DP NCCL is data-parallel training"),
]


TRACES = 29  # the paper's trace set, that of configs/dsc.json
CYCLIC = ("mmada_8_rt", "vllm_8_rt")  # dependency cycles inside their ranks (atlahs/README.md)


def tab_groups(d):
    traces = d.breakdown()
    if len(traces) != TRACES:
        raise Missing(f"breakdown.csv under --sizes has {len(traces)} traces, not the {TRACES} of the paper")
    timed = set(grid.all_traces(bl.load_config(BENCH / "configs" / "paper.json"), ["simulation", "simulation_moe"]))
    if timed - set(traces):
        raise Missing(f"configs/paper.json times traces that have no breakdown: {sorted(timed - set(traces))}")
    cyclic = {t for t in traces if t.startswith(tuple(f"atlahs_{c}-" for c in CYCLIC))}
    if len(cyclic) != len(CYCLIC) or cyclic & timed:
        raise Missing(f"expected {len(CYCLIC)} traces with dependency cycles, none timed: {sorted(cyclic)}")
    members = {name: [] for name, _, _ in GROUPS}
    for tid in traces:
        group = next((name for name, pattern, _ in GROUPS if re.match(pattern, tid)), None)
        if group is None:
            raise Missing(f"{tid} belongs to no group")
        members[group].append(tid)

    def span(values, fmt):
        lo, hi = fmt(min(values)), fmt(max(values))
        return lo if lo == hi else f"{lo}--{hi}"

    def count(n):
        return f"{num(n / 1e6, 2 if n < 1e7 else 3)}\\,M" if n >= 1e6 else f"{num(n / 1e3, 2 if n < 1e5 else 3)}\\,k"

    rows = []
    for name, _, why in GROUPS:
        ids = members[name]
        if not ids:
            raise Missing(f"no trace in the group {name}")
        es = [traces[t] for t in ids]
        if name.endswith("recorded"):
            why += ". " + ", ".join(tex(short_name(t)).replace(" ", "~") + ("$^a$" if t in cyclic else "") for t in ids)
        rows.append([tex(name), str(len(es)), f"{len(timed & set(ids))}",
                     span([int(e["ranks"]) for e in es], lambda n: f"{n:,}"),
                     span([int(e["operations"]) for e in es], count),
                     span([int(e["record_bits"]) for e in es], str), r"\rightskip=0pt plus 2em\relax " + why])
    body = booktabs(r"lrrrrrp{87mm}",
                    [["Traces", r"\#", "Timed", "Ranks", "Operations", "Bits/op.", "What they test"]], rows,
                    notes=[r"$^a$ Dependency cycles inside its ranks: converted and sized only, no simulator can complete it."])
    return d.header("breakdown"), body, (
        f"The {len(traces)} traces. Timed: traces of the group whose simulation time is measured. "
        "Bits/op.: size of a record in the new format (always 312 in the legacy format). "
        "The recorded traces are those of ATLAHS [cite]; the others are generated.")


def tab_decode(d):
    rows = d.table("decode")
    cells = defaultdict(dict)
    for r in rows:
        if r["jit_cold"] == "False" and r["fields"] == "sim":
            cells[r["variant"], r["order"], r["cache"]][r["trace"]] = (float(r["ns_per_record"]), int(r["records"]))
    traces = sorted({t for v in cells.values() for t in v if MOE not in t})
    moe = sorted({t for v in cells.values() for t in v if MOE in t})
    if not traces:
        raise Missing("no decoding rows")

    def total(key, over):
        v = cells.get(key, {})
        if not over or any(t not in v for t in over):
            return "--"
        return num(sum(v[t][0] * v[t][1] for t in over) / sum(v[t][1] for t in over))

    columns = [("seq", "warm"), ("topo", "warm"), ("random", "warm"), ("seq", "cold")]
    out = []
    for label, over in ((f"{len(traces)} trace{'s' * (len(traces) != 1)}", traces), ("MoE 8x8B", moe)):
        if not over:
            continue
        out.append([r"\multicolumn{5}{l}{\textit{" + label + "}}"])
        for variant in ("upstream", "legacy", "plan", "jit", "orc", "auto"):
            out.append([variant] + [total((variant, o, c), over) for o, c in columns])
    body = booktabs("lrrrr", [["", r"\multicolumn{3}{c}{warm [ns/op.]}", r"from disk"],
                              ["Decoder", "file order", "dependency", "random", "file order"]], out)
    return d.header("campaign"), body, (f"Decoding time per operation: total time over {len(traces)} traces divided "
                                        "by their operations (MoE 8x8B apart); medians.")


ABLATIONS = [("final", "all changes"), ("final-noheap", "no radix heap"), ("final-nogroup", "no grouped retries"),
             ("final-noprefetch", "no prefetching"), ("final-noall", "none of the three"), ("base", "Upstream")]


def interval(v, lo, hi):
    """v [lo, hi], all with the decimals that show the interval's width with two digits."""
    from math import log10
    width = max(hi - lo, abs(v) * 1e-3)
    decimals = max(0, 1 - floor(log10(width))) if width > 0 else 0
    v, lo, hi = (f"${round(x, decimals) + 0.0:+,.{decimals}f}$".replace(",", "{,}") for x in (v, lo, hi))
    return f"{v} [{lo}, {hi}]".replace("[$+", "[$").replace(", $+", ", $")  # a sign only at the value itself


def tab_ablation(d, files=("legacy",)):
    rows = d.table("ablation")
    by = {(r["experiment"], r["trace"], r["file"], r["variant"]): r for r in rows}
    n = next((r["traces"] for r in rows if r["experiment"] == "simulation" and r["trace"] == "total"), None)
    if n is None:
        raise Missing("no total in the ablation table")
    moe = next((r["trace"] for r in rows if r["experiment"] == "simulation_moe"), None)
    out = []
    for variant, name in ABLATIONS:
        cells = [name]
        for exp, trace in (("simulation", "total"), ("simulation_moe", moe)):
            for file in files:
                r = by.get((exp, trace, file, variant))
                if r is None:
                    cells.append("--")
                elif variant == "final":
                    cells.append(num(float(r["time_ms"]) / 1000))
                elif r["added_ms"]:
                    v, lo, hi = (float(r[k]) / 1000 for k in ("added_ms", "added_ci_lo_ms", "added_ci_hi_ms"))
                    cells.append(interval(v, lo, hi))
                else:
                    cells.append("--")
        out.append(cells)
    heads = [f"{n} traces [s]", "MoE 8x8B [s]"]
    if len(files) == 1:
        header = [["Change"] + heads]
    else:
        header = [[""] + [r"\multicolumn{2}{c}{" + h + "}" for h in heads],
                  ["Change"] + ["legacy file", "new format"] * 2]
    body = booktabs("l" + "r" * 2 * len(files), header, out).replace("4pt}", "3pt}")
    return d.header("campaign"), body, ("Simulation time " + ("of the legacy files" if len(files) == 1 else "per file format")
                                        + ". First row: with all changes. Below: time added (95\\% CI, bootstrap) by switching "
                                        f"one change off. Totals over {n} traces, MoE 8x8B apart; --: not run, takes minutes.")


def tab_ablation_both(d):
    return tab_ablation(d, ("legacy", "new"))


def tab_events(d):
    rows = d.events()
    by = {(r["set"], r["trace"], " ".join(r["params"]), r["build"]): r["taken"] for r in rows}
    builds = [("base", "Upstream"), ("final-nogroup", "no group."), ("final", "ours")]

    def line(label, params, values):
        if any(v is None for v in values):
            raise Missing(f"counts of {label} ({params}) are not complete")
        return [tex(label), params] + [f"{v / 1e6:,.2f}" for v in values]

    names = {"ring-p8-16k": "Pipel. ring, 8 r.", "alltoall-p256": "Alltoall, 256 r.",
             "pipelinedringdep-4cpu": "Dep. ring, 4 CPUs", "pipelinedringdep-4cpu-4nic": "Dep. ring, 4 CPUs+NICs"}
    out = []
    for kind, trace, params in dict.fromkeys((r["set"], r["trace"], " ".join(r["params"])) for r in rows if r["set"] == "retry"):
        label = {"": "default", "-o 0 -g 5": "$o{=}0$, $g{=}5$", "-g 0 -o 3": "$g{=}0$, $o{=}3$"}[params]
        out.append(line(names[trace], label, [by.get(("retry", trace, params, b)) for b, _ in builds]))
    default = sorted({r["trace"] for r in rows if r["set"] == "default"})
    if not default:
        raise Missing("no counts with default parameters on the traces")
    out.append(None)
    for label, over in (("all other traces", [t for t in default if MOE not in t]), ("MoE 8x8B", [t for t in default if MOE in t])):
        if over:
            values = [None if any(("default", t, "", b) not in by for t in over)
                      else sum(by["default", t, "", b] for t in over) for b, _ in builds]
            out.append(line(f"{len(over)} traces" if label.startswith("all") else label, "default", values))
    body = booktabs("llrrr", [["Trace", "Param."] + [n for _, n in builds]], out).replace("4pt}", "2.5pt}")
    return d.header("events"), body, ("Operations taken from the event queue, in millions. no group.: ours without grouped retries. Deterministic (one run each); the last "
                                      "rows are sums over traces.")


def tab_compress(d):
    rows = d.compressed()
    tools = ["lz4", "zstd-3", "zstd-19", "xz-6"]
    forms = [("legacy", "Legacy"), ("v4", "Ours"), ("goal", "GOAL text")]
    traces = sorted({k[0] for k in rows})
    full = [t for t in traces if all((t, f, c) in rows for f, _ in forms for c in tools)]
    if not full:
        raise Missing("no trace has all sizes yet")
    out = []
    for form, name in forms:
        raw = sum(rows[t, form, tools[0]]["bytes"] for t in full)
        out.append([name, num(raw / 1e6)] + [num(sum(rows[t, form, c]["compressed_bytes"] for t in full) / 1e6)
                                             for c in tools])
    out.append(None)
    out.append(["Legacy smaller", "0"] + [str(sum(rows[t, "legacy", c]["compressed_bytes"] < rows[t, "v4", c]["compressed_bytes"]
                                                  for t in full)) for c in tools])
    if any(rows[t, "legacy", tools[0]]["bytes"] < rows[t, "v4", tools[0]]["bytes"] for t in full):
        raise Missing("an uncompressed legacy file is smaller than ours: the 0 in the last row is wrong")
    body = booktabs("lrrrrr", [["MB", "raw"] + tools], out)
    left = [t for t in traces if t not in full]
    return d.header("sizes"), body, (f"Sizes in MB (10^6 bytes), sums over {len(full)} traces, raw and compressed. Last row: "
                                     f"number of traces on which the legacy file is smaller than ours. Deterministic."
                                     + (f" Not all sizes yet, left out: {'; '.join(short_name(t) for t in left)}." if left else ""))


# (name, file in sizes.csv, variant in cells.csv). Of the compressed files only the fastest reader: it keeps
# the blocks it has decoded; hdf5-64k keeps one chunk of every field and rank.
# Uncompressed HDF5 (23.1 bytes per operation) is left out: larger and slower than with gzip.
FORMATS = [("Legacy", "legacy", "legacy"), (r"Ours, \texttt{jit}", "v4", "v4-jit"), (r"Ours, \texttt{plan}", "v4", "v4-plan"),
           ("Arrow IPC", "arrow", "arrow"), ("Arrow IPC, zstd", "arrow-zstd-64k", "arrow-zstd-64k (cache all)"),
           ("Parquet", "parquet-64k", "parquet-64k (cache all)"), ("Parquet, zstd", "parquet-zstd-64k", "parquet-zstd-64k (cache all)"),
           ("HDF5, gzip", "hdf5-gzip-64k", "hdf5-gzip-64k (cache all)"), ("Chakra$^b$", "chakra", "chakra"),
           ("OTF2$^a$", "otf2 (no dependencies, cpu, nic)", None)]


def tab_formats(d):
    _, sizes, cells = d.formats()
    traces = sorted({r["trace"] for r in cells} - {t for t in {r["trace"] for r in cells} if MOE in t})
    if not traces:
        raise Missing("cells.csv has no trace besides MoE 8x8B")
    size = {(r["trace"], r["variant"]): r for r in sizes}
    # the longest order a variant was read in
    longest = {}
    for r in cells:
        key = (r["trace"], r["order"], r["variant"])
        if key not in longest or int(r["records"]) > int(longest[key]["records"]):
            longest[key] = r

    def cell(trace, order, variant):
        """With very many ranks one block per rank exceeds the cache; the reader then keeps one."""
        return longest.get((trace, order, variant)) or longest.get((trace, order, variant.replace("(cache rank)", "(cache one)")))

    def mean(order, variant, column):
        found = [cell(t, order, variant) for t in traces]
        if any(r is None for r in found):
            raise Missing(f"no {order} order of {variant} on every trace")
        if column == "ns_per_record":  # total time over all operations read, not an average of ratios
            return sum(float(r[column]) * int(r["records"]) for r in found) / sum(int(r["records"]) for r in found)
        return sum(float(r[column]) for r in found) / len(found)

    def ns(value):
        return num(value if value < 1000 else float(f"{value:.2g}"), 2)

    out = []
    for name, file, variant in FORMATS:
        if any((t, file) not in size for t in traces):
            raise Missing(f"no size of {file} on every trace")
        per_op = sum(int(size[t, file]["bytes"]) for t in traces) / sum(int(size[t, file]["operations"]) for t in traces)
        out.append([name, f"{per_op:.1f}"] + ([ns(mean("topo", variant, "ns_per_record")), ns(mean("random", variant, "ns_per_record")),
                                               num(mean("topo", variant, "anon_mb"), 2)] if variant else ["--"] * 3))
    runs = {int(r["runs"]) for r in cells}
    wide = [f"{r['variant']} {r['order']} {short_name(r['trace'])}" for r in longest.values() if r["trace"] in traces
            and r["variant"].replace("(cache one)", "(cache rank)") in {f[2] for f in FORMATS}
            and max(float(r["ns_high"]) - float(r["ns_per_record"]), float(r["ns_per_record"]) - float(r["ns_low"])) > 0.05 * float(r["ns_per_record"])]
    body = booktabs("lrrrr", [["", "Bytes", r"\multicolumn{2}{c}{ns per operation}", "Mem."],
                              ["Format", "per op.", "dep.", "random", "MB"]], out, notes=[r"\rlap{$^a$ Without dependencies, CPU and NIC. $^b$ Only their number.}"])
    return d.header("formats"), body, (
        f"Sizes and time to read single records in place, over {len(traces)} trace(s) ({', '.join(short_name(t) for t in traces)}); times: total of the "
        f"traces' medians of {min(runs)}" + (f" to {max(runs)}" if len(runs) > 1 else "") + " processes, in dependency order "
        f"and in random order, file in the page cache. Mem.: anonymous memory of the reader in dependency order, with its decoded blocks. "
        f"Cells whose interval is wider than 5% of the median: {len(wide)}" + (f" ({'; '.join(wide)})" if wide else "") + ".")


# The htsim versions tab-atlahs compares: upstream as its Makefiles build it, and the fork before and after the
# change of the order of simultaneous events (atlahs/README.md, 'Versions').
ATLAHS_VERSIONS = ("upstream-make", "ecb83d8", "672b8eb")
ATLAHS_ROWS = {"binomialtreebcast": "Broadcast", "linear_alltoall": "Linear alltoall", "dlrm_4": "DLRM (rec.)",
               "dissemination": "Dissemination", "allreduce_ring": "Ring allreduce",
               "allreduce_recdoub": "Rec.-doubling allred.", "cloverleaf_8": "CloverLeaf (rec.)"}
ATLAHS_LEFT_OUT = "openmx_32"  # sends to its own rank, on which every version of the fork before f085639 aborts


def tab_atlahs(d):
    def cases(question, before, after):
        out = {}
        for r in d.atlahs(question):
            if (r["before"], r["after"]) != (before, after):
                continue
            if r["group"] not in ("schedgen", "recorded-ai", "recorded-hpc", "trial"):
                raise Missing(f"compare_{question}.csv: unknown group {r['group']}")
            if r["group"] == "trial":
                continue
            key = (r["trace"], r["queue_bytes"])
            if key in out:
                raise Missing(f"compare_{question}.csv: two rows of {key}")
            out[key] = r
        if not out:
            raise Missing(f"compare_{question}.csv: no rows of {before} -> {after}")
        return out

    order = cases("tie_order", "ecb83d8", "672b8eb")
    lost = cases("lost_messages", "upstream-make", "upstream-make-list")
    if set(order) != set(lost):
        raise Missing("tie_order and lost_messages do not have the same cases")
    seeds = {int(r["common_seeds"]) for r in [*order.values(), *lost.values()]}
    if len(seeds) != 1:
        raise Missing(f"not the same number of seeds in every case: {sorted(seeds)}")
    seeds = seeds.pop()
    found = defaultdict(list)
    for key, r in order.items():
        workload = re.sub(r"-r\d+-d\d+$", "", key[0])
        if workload == ATLAHS_LEFT_OUT:
            if int(r["before_incomplete"]) != seeds or int(r["after_incomplete"]) != seeds:
                raise Missing(f"{key}: the fork now completes runs of {workload}: it must not be left out")
            continue
        if workload not in ATLAHS_ROWS:
            raise Missing(f"no row for the workload {workload}")
        if int(r["before_incomplete"]) or int(r["after_incomplete"]):
            raise Missing(f"{key}: a run of the fork did not complete")
        found[workload].append((r, lost[key]))
    if set(found) != set(ATLAHS_ROWS):
        raise Missing(f"no cases of {sorted(set(ATLAHS_ROWS) - set(found))}")

    def percent(x):
        if x != 0 and abs(x) < 0.05:  # would be printed as 0.0
            return f"${x:+.1g}$"
        return f"${x:+.1f}$"

    rows = []
    for workload, pairs in found.items():
        changes = [float(o["change_median_pct"]) for o, _ in pairs]
        completed = sum(int(l["before_incomplete"]) == 0 for _, l in pairs)
        outside = sum(int(o["median_outside_before_range"]) for o, _ in pairs)
        lo, hi = percent(min(changes)), percent(max(changes))
        affected = (completed / len(pairs), -outside / len(pairs), -max(map(abs, changes)))
        rows.append((affected, [ATLAHS_ROWS[workload], str(len(pairs)), f"{completed}/{len(pairs)}",
                                lo if lo == hi else f"{lo} to {hi}", f"{outside}/{len(pairs)}"]))
    body = booktabs("lrrrr", [["", "", "Upstream", r"\multicolumn{2}{c}{Event order}"],
                              ["Workload", "Cases", "completes", r"median [\%]", "outside"]],
                    [r for _, r in sorted(rows)],
                    notes=["OpenMX (sends to itself) runs in the fork only from f085639 on."]
                    ).replace("4pt}", "3pt}")
    generated = {re.fullmatch(r"(.+)-r(\d+)-d(\d+)", t).groups() for t, _ in order if re.search(r"-r\d+-d\d+$", t)}
    ranks = sorted({int(r) for _, r, _ in generated})
    sizes = sorted({int(s) for _, _, s in generated})
    queues = sorted({int(q) for _, q in order})
    recorded = sorted({(ATLAHS_ROWS[t].split()[0], int(r["ranks"])) for (t, _), r in order.items()
                       if t in ATLAHS_ROWS and not re.search(r"-r\d+-d\d+$", t)})
    caption = (
        "htsim (NDP) of ATLAHS: simulated finishing times, not run times. A case is a trace with a number of ranks and "
        f"a queue size ({' and '.join(f'{q:,}' for q in queues)} bytes); generated traces (Schedgen) have "
        f"{' and '.join(f'{s // 1024:,}' for s in sizes)} KiB per message and {', '.join(map(str, ranks))} ranks "
        "(linear alltoall: "
        + ", ".join(sorted({r for w, r, _ in generated if w == 'linear_alltoall'}, key=int))
        + "); recorded: " + ", ".join(f"{n} with {r} ranks" for n, r in recorded)
        + f". {seeds} seeds per case. Upstream completes: cases in which every run of upstream (its Makefiles, without "
        "list matching) completed. Event order: the fork before (ecb83d8) and after (672b8eb) simultaneous events "
        "are taken in insertion order; median: change of the median finishing time, smallest to largest over the cases; outside: "
        "cases whose new median lies outside the range over the seeds of the old order. rec.: a trace recorded from an application.")
    return d.header("atlahs"), body, caption


# ------------------------------------------------------------------ tables of the appendix

# What each trace adds to its group; the groups are those of tab-groups.
NOTES = {
    "atlahs_dlrm_4_rt": "Recommendation; the smallest trace", "atlahs_grok_32": "Mixture of experts on 32 ranks",
    "atlahs_llama7b_16_rt": "Language model; few, large ranks", "atlahs_mmada_8_rt": "Diffusion model; two ranks",
    "atlahs_moe8x8b_64_rt": "Largest recording; most retries", "atlahs_vllm_8_rt": "Inference; two ranks",
    "atlahs_cloverleaf_8": "Fewest ranks of the HPC traces", "atlahs_hpcg_32": "Uneven ranks",
    "atlahs_icon_64": "Climate model; 64 ranks", "atlahs_lammps_64": "Most distinct computing times",
    "atlahs_lulesh_27": "The most uneven ranks", "atlahs_milc_32": "Largest HPC trace",
    "atlahs_openmx_32": "Ranks that send to themselves",
    "stencil3d-p64-n1e6-custom": "Four user-defined fields, one a hash", "stencil3d-p64-n1e6-wide": "Tags and sizes over wide ranges",
    "stencil3d-p64-n1e5": "Fixed costs", "stencil3d-p64-n1e6": "Baseline of the stencils", "stencil3d-p64-n1e7": "Ten times longer",
    "stencil3d-p64-n5e7": "Conversion with little memory", "stencil3d-p512": "More, smaller ranks",
    "stencil3d-p4096": "More, smaller ranks", "stencil3d-p32768": "Cost per rank in the queues",
    "alltoall": "All pairs; many waiting operations", "allreduce_rd": "Recursive doubling", "allreduce_ring": "Long chains",
    "moe_alltoall": "All-to-all between experts", "pipeline_1f1b": "One dependency per operation",
    "dp_nccl-p16": "Ring allreduces of parallel training", "dp_nccl-p64": "The same, longer and on 64 ranks",
}
SHORT_MS = 60  # memory is sampled every 20 ms: the peak of a shorter run is only a lower bound


def compact(body):
    return body.replace(r"{\footnotesize", r"{\scriptsize").replace("4pt}", "3pt}")


def tab_app_traces(d):
    sizes = d.breakdown()
    if len(sizes) != TRACES:
        raise Missing(f"breakdown.csv under --sizes has {len(sizes)} traces, not the {TRACES} of the paper")
    times = {(r["trace"], r["config"]): float(r["time_ms"]) for r in d.table("e3_warm_times")
             if r["experiment"] in ("simulation", "simulation_moe") and not r["trace"].startswith("total")}
    memory = defaultdict(list)
    for exp in ("simulation", "simulation_moe"):
        for r in d.runs(exp):
            if r.get("cache") == "warm" and r.get("peak_rss_anon_kb"):
                memory[r["trace"], r["config"]].append(r["peak_rss_anon_kb"] * 1024 / 1e6)
    configs = ("BASE", "FINAL-legacy", "FINAL-new")
    timed = set(grid.all_traces(bl.load_config(BENCH / "configs" / "paper.json"), ["simulation", "simulation_moe"]))
    rows, used = [], set()
    for name, pattern, _ in GROUPS:
        ids = [t for t in sizes if next(n for n, p, _ in GROUPS if re.match(p, t)) == name]
        rows.append([r"\multicolumn{12}{@{}l}{\emph{" + tex(name) + "}}"])
        for t in sorted(ids, key=lambda t: (int(sizes[t]["ranks"]) if name == "Stencil, ranks" else 0, int(sizes[t]["operations"]))):
            note = max((k for k in NOTES if t.startswith(k)), key=len, default=None)
            if note is None:
                raise Missing(f"no note on {t}")
            used.add(note)
            e = sizes[t]
            ranked = f", {int(e['ranks'])} r." if t.startswith("dp_nccl") else ""  # two of them, which differ in the ranks
            row = [r"\quad " + tex(short_name(t).split(",")[0] + ranked if ranked else short_name(t)) + ("$^a$" if t.startswith(tuple(f"atlahs_{c}-" for c in CYCLIC)) else ""),
                   NOTES[note], f"{int(e['ranks']):,}", f"{int(e['operations']):,}", e["record_bits"],
                   num(int(e["legacy_total"]) / 1e6), num(int(e["v4_total"]) / 1e6)]
            if t in timed:
                ms = [times[t, c] for c in configs]
                row += [num(x / 1000) for x in ms]
                row += ["$^b$"] * 2 if min(ms) < SHORT_MS else [num(bl.median(memory[t, c])) for c in ("BASE", "FINAL-new")]
            else:
                row += [""] * 5
            rows.append(row)
    if used != set(NOTES):
        raise Missing(f"notes on traces that are not there: {sorted(set(NOTES) - used)}")
    body = compact(booktabs("llrrrrrrrrrr", [
        ["", "", "", "", "", r"\multicolumn{2}{c}{File [MB]}", r"\multicolumn{3}{c}{Simulation [s]}", r"\multicolumn{2}{c}{Memory [MB]}"],
        ["Trace", "What it adds", "Ranks", "Operations", "Bits/op.", "legacy", "ours", "upstream", "ours, legacy", "ours, new", "upstream", "ours, new"]],
        rows, notes=["$^a$ Dependency cycles: no simulator can complete it. \\quad $^b$ Too short to sample its memory."]))
    return d.header("campaign"), body, "Every trace."


def tab_app_ablation(d):
    by = {(r["trace"], r["variant"]): r for r in d.table("ablation") if r["file"] == "legacy"}
    extra = {(r["trace"], r["config"]): r for r in d.table("e3_extra_times", "extra")}
    variants = ("final-noheap", "final-nogroup", "final-noprefetch", "final-noall")
    traces = {t for t, _ in by if not t.startswith("total")}
    moe = next(t for t in traces if MOE in t)

    def cell(t, variant):
        r = by.get((t, variant))
        if r is not None and r["added_ms"]:
            on = float(by[t, "final"]["time_ms"])
            v, lo, hi = (1 + float(r[k]) / on for k in ("added_ms", "added_ci_lo_ms", "added_ci_hi_ms"))
            text = num(v, 3) if v >= 10 else f"{v:.2f}"
            return r"\textcolor{black!50}{" + text + "}" if lo <= 1 <= hi else text
        if t != moe:
            raise Missing(f"no {variant} of {t}")
        e = {c: float(extra[t, c]["time_ms"]) for c in ("FINAL-legacy", "ABL" + variant.removeprefix("final") + "-legacy")}
        return num(e["ABL" + variant.removeprefix("final") + "-legacy"] / e["FINAL-legacy"], 3) + "$^a$"

    def row(t, name):
        return [name, num(float(by[t, "final"]["time_ms"]) / 1000)] + [cell(t, v) for v in variants]

    out = []
    for name, pattern, total in (("AI, recorded", rf"atlahs_({AI})-", "total recorded AI"), ("HPC, recorded", "atlahs_", "total recorded HPC"),
                                 ("Generated", "", "total generated")):
        ids = sorted((t for t in traces if re.match(pattern, t) and t != moe), key=lambda t: float(by[t, "final"]["time_ms"]))
        traces -= set(ids)
        if len(ids) != int(by[total, "final"]["traces"]):
            raise Missing(f"{total} is not over the {len(ids)} traces of the rows")
        out += [row(t, tex(short_name(t))) for t in ids] + [row(total, r"\emph{" + name + "}"), None]
        if total == "total recorded HPC":
            out[-1:] = [row("total recorded", r"\emph{Recorded, all ten}"), None]
    out.append(row(moe, "MoE 8x8B"))
    body = compact(booktabs("lrrrrr", [["", "All on", r"\multicolumn{4}{c}{Time without / with}"],
                                       ["Trace", "[s]", "heap", "grouping", "prefetching", "all three"]], out,
                            notes=["$^a$ From a repetition, 3 runs."]))
    return d.header("campaign"), body, "Ablation per trace."


def tab_app_ratios(d):
    columns = ("total recorded", "total recorded HPC", "total recorded AI", "total generated", MOE)
    found = {}
    for of, names in (("campaign", ("e3_warm_steps", "e3_cold_steps")), ("extra", ("e3_extra_steps",)), ("second", ("e3_warm_steps",))):
        for name in names:
            for r in d.table(name, of):
                column = MOE if MOE in r["trace"] else r["trace"]
                found[of, name, r["step"], column] = r
    halves = {"cost": [], "speedup": []}

    def row(label, of, name, step, kind):
        cells = [label]
        for c in columns:
            r = found.get((of, name, step, c))
            if r is None:
                cells.append("--")
                continue
            v, lo, hi = (float(r[k]) for k in ("ratio", "ratio_ci_lo", "ratio_ci_hi"))
            if kind == "cost":  # the new format's time over the legacy file's, in per cent more
                v, lo, hi = (100 * (1 / x - 1) for x in (v, hi, lo))
                cells.append(f"${v:.1f}$")
            else:
                cells.append(f"{v:.2f}" if v < 10 else f"{v:.1f}")
            halves[kind].append(max(hi - v, v - lo) / (1 if kind == "cost" else v))
        if cells.count("--") == len(columns):
            raise Missing(f"no step {step} in {name} of --{of}")
        return cells

    warm, cold, extra = "e3_warm_steps", "e3_cold_steps", "e3_extra_steps"
    head = lambda text: [r"\multicolumn{6}{@{}l}{\emph{" + text + "}}"]
    out = [head(r"Cost of the new format against the legacy file [\%]"),
           row("i9", "campaign", warm, "format", "cost"), row("i9, lazy", "campaign", warm, "format_lazy", "cost"),
           row("i9, from disk", "campaign", cold, "format", "cost"), row("i9, from disk, lazy", "campaign", cold, "format_lazy", "cost"),
           row("Xeon", "second", warm, "format", "cost"), row("Xeon, lazy", "second", warm, "format_lazy", "cost"),
           row("i9, repetition", "extra", extra, "format", "cost"), row(r"\quad with \tw{865cfc6}", "extra", extra, "format_reader", "cost"),
           row("i9, repetition, lazy", "extra", extra, "format_lazy", "cost"),
           row(r"\quad with \tw{865cfc6}", "extra", extra, "format_lazy_reader", "cost"), None,
           head("Speedup over upstream, new format"),
           row("i9", "campaign", warm, "both", "speedup"), row("i9, from disk", "campaign", cold, "both", "speedup"),
           row("Xeon", "second", warm, "both", "speedup"), row("i9, upstream as C++23", "extra", extra, "both_cxx23", "speedup"), None,
           head("Speedup over upstream, legacy file"),
           row("i9", "campaign", warm, "simulator", "speedup"), row("i9, from disk", "campaign", cold, "simulator", "speedup"),
           row("Xeon", "second", warm, "simulator", "speedup"), row("i9, upstream as C++23", "extra", extra, "simulator_cxx23", "speedup")]
    body = compact(booktabs("lrrrrr", [["", "Recorded", "HPC", "AI", "Generated", "MoE"], ["", "(10)", "(7)", "(3)", "(7)", "8x8B"]], out))
    return d.header("campaign"), body, (f"95% CIs: costs within {max(halves['cost']):.1f} points, speedups within "
                                        f"{100 * max(halves['speedup']):.1f}%.")


def tab_app_memory(d):
    """Peaks [MB]: private memory, and all resident pages of the process (with those of the mapped trace and libraries)."""
    runs = defaultdict(list)
    for exp in ("memory", "simulation", "simulation_moe"):
        for r in d.runs(exp):
            if exp != "memory" or r["records"] == 99_999_744 or r["records"] == 100_000_000:
                runs[exp, r["config"], r["trace"]].append(r)

    def peaks(exp, config, key):
        per_trace = [bl.median([r[key] * 1024 / 1e6 for r in rs if r.get(key) is not None]) for (e, c, t), rs in runs.items()
                     if (e, c) == (exp, config) and (exp != "simulation" or t.startswith("atlahs_"))]
        if len(per_trace) != (10 if exp == "simulation" else 1):
            raise Missing(f"{exp}, {config}: {len(per_trace)} traces")
        return num(sum(per_trace), 4 if sum(per_trace) >= 1000 else 3)

    out = []
    for config, name in (("BASE", "Upstream"), ("FINAL-legacy", "Ours, legacy"), ("FINAL-new", "Ours, new"), ("FINAL-new-plan", r"\quad with \tw{plan}"),
                         ("FINAL-legacy-lazy", "Ours, legacy, lazy"), ("FINAL-new-lazy", "Ours, new, lazy"),
                         ("FINAL-new-plan-lazy", r"\quad with \tw{plan}")):
        cells = [name]
        for exp in ("memory", "simulation", "simulation_moe"):
            for key in ("peak_rss_anon_kb", "peak_vmrss_kb"):
                try:
                    cells.append(peaks(exp, config, key))
                except Missing:
                    if "plan" not in config:
                        raise
                    cells.append("--")
        out.append(cells)
    body = compact(booktabs("lrrrrrr", [["", r"\multicolumn{2}{c}{Stencil, $10^8$ op.}", r"\multicolumn{2}{c}{Recorded (10)}", r"\multicolumn{2}{c}{MoE 8x8B}"],
                                        [""] + ["private", "all"] * 3], out))
    return d.header("campaign"), body, "Peak memory [MB]."


def tab_app_conv(d):
    data, moe = conversion(d), {}
    for r in d.table("convert"):
        if r["experiment"] == "convert" and MOE in r["trace"]:
            moe[r["tool"]] = float(r["peak_anon_mb"]) * 1024 * 1024 / 1e6
    rows = []
    for way, name in WAYS:
        cells = [name.replace("new: ", r"\quad ").replace("ours", "Ours")]
        for threads in (1, 8):
            total, one, _ = data.get((way, threads), (None, None, None))
            cells += [num(float(total["time_ms"]) / 1000), num(float(one["time_ms"]) / 1000)] if total else ["--", "--"]
        tool = way if way.startswith("base") else f"{way}-t8"
        rows.append(cells + [num(moe[tool], 4 if moe[tool] >= 1000 else 3)])
    n = data["base-legacy", 1][0]["traces"]
    body = compact(booktabs("lrrrrr", [["", r"\multicolumn{2}{c}{1 thread [s]}", r"\multicolumn{2}{c}{8 threads [s]}", "Memory [MB]"],
                                       ["", f"{n} traces", "MoE", f"{n} traces", "MoE", "MoE"]], rows))
    return d.header("campaign"), body, "Conversion."


RANK_GROUPS = [("2 to 4", 2, 4), ("8 to 32", 8, 32), ("64", 64, 64), ("32,768", 32768, 32768)]


def tab_app_threads(d):
    """The converter on 1, 2, 4 and 8 threads: speedup by the traces' number of ranks, busy threads and CPU time."""
    wall, cpu, ranks = {}, {}, {}
    for r in d.table("convert", "threads"):
        key = r["trace"], int(r["threads"])
        if key in wall or r["tool"] != f"final-auto-t{key[1]}" or r["output_identical"] != "yes":
            raise Missing(f"unexpected cell {r['tool']} of {r['trace']}")
        wall[key], cpu[key] = float(r["median_ms"]) / 1000, float(r["cpu_ms"]) / 1000
        ranks[r["trace"]] = int(re.search(r"-p(\d+)-", r["trace"])[1])

    def row(name, traces):
        w, c = ({n: sum(x[t, n] for t in traces) for n in (1, 2, 4, 8)} for x in (wall, cpu))
        return [name, str(len(traces)), num(w[1])] + [f"{w[1] / w[n]:.1f}" for n in (2, 4, 8)] + [f"{c[8] / w[8]:.1f}", f"{c[8] / c[1]:.1f}"]

    rest = [t for t in ranks if MOE not in t]
    groups = [[t for t in rest if lo <= ranks[t] <= hi] for _, lo, hi in RANK_GROUPS]
    if sorted(t for g in groups for t in g) != sorted(rest):
        raise Missing("a trace is in no group or in two")
    rows = [row(name, g) for (name, _, _), g in zip(RANK_GROUPS, groups)]
    rows += [None, row("All", rest), row("MoE 8x8B (16)", [t for t in ranks if MOE in t])]
    body = compact(booktabs("lrrrrrrr", [["", "", "1 thread", r"\multicolumn{3}{c}{Speedup on}", r"\multicolumn{2}{c}{On 8 threads}"],
                                         ["Ranks", "Traces", "[s]", "2", "4", "8", "busy", "CPU time"]], rows))
    return d.header("threads"), body, "Conversion on 1 to 8 threads."


def tab_app_gpu(d):
    """Conversion of three traces on five GPUs, by a prototype on an earlier version of the converter (8173cac)."""
    if not d.a.gpu_compare:
        raise Missing("no results directories of gpu_compare.sbatch (--gpu-compare)")
    traces = ("llama7b_16_rt.goal", "moe8x8b_64_rt.goal", "stencil3d-p64-n1e7.goal")
    rows, spread = [], 0.0
    processors = {"1080ti-16046": "Xeon E5-2630 v4", "5060ti-15966": "Xeon E5-2680 v4", "2080ti-15965": "Xeon Gold 6240",
                  "2080-local": "Core i9-9900K", "gb10-16045": "Cortex-X925/A725"}  # checked against gpu.json
    for path in d.a.gpu_compare:
        info = json.loads((path / "gpu.json").read_text())
        runs = [r for r in jsonl(path / "convert.jsonl") if r["rep"] >= 0]
        if any(r["status"] != "ok" or not r["identical"] for r in runs):
            raise Missing(f"{path.name}: a run failed or wrote another file")
        threads = {r["threads"] for r in runs}
        totals = []
        for tool in ("dsc-auto", "dsc-scan-gpu", "dsc-gpu-resident"):
            each = [[r["wall_ns"] / 1e9 for r in runs if r["tool"] == tool and r["trace"] == t] for t in traces]
            if {len(v) for v in each} != {5} or len(threads) != 1:
                raise Missing(f"{path.name}: not 5 runs of {tool} on every trace with one number of threads")
            totals.append(sum(bl.median(v) for v in each))
            spread = max([spread] + [max(max(v) / bl.median(v) - 1, 1 - min(v) / bl.median(v)) for v in each])
        name = info["name"].replace("NVIDIA ", "").replace("GeForce ", "")
        processor = processors[path.name]
        if not all(w in info["cpu"] for w in processor.replace("Xeon Gold", "Gold").replace("Xeon E5", "E5").replace("Core i9", "i9").replace("/", " ").split()):
            raise Missing(f"{path.name}: ran on {info['cpu']}, not on {processor}")
        rows.append([name, processor, str(threads.pop())] + [num(x) for x in totals] + [f"{totals[0] / totals[2]:.1f}"])
        profile = jsonl(path / "profile.jsonl")
        touched = [[r["wall_ms"] / 1e3 for r in profile if r["read"] == read and r["threads"] == max(x["threads"] for x in profile)
                    and Path(r["trace"]).name.split(".")[0] == t.split(".")[0]] for read in ("scan-cpu", "scan-gpu+gr+t") for t in traces]
        if name == "GB10":  # its copy of the text waits for page faults unless the CPU maps the pages first
            if not all(touched):
                raise Missing(f"{path.name}: no profile runs with the pages mapped first")
            cpu, gpu = (sum(bl.median(v) for v in touched[i:i + 3]) for i in (0, 3))
            rows.append([r"\multicolumn{2}{@{}l}{\quad pages mapped first}", "20", num(cpu), "--", num(gpu), f"{cpu / gpu:.1f}"])
    body = compact(booktabs("llrrrrr", [["", "", "CPU", "CPU", "GPU", "All on", "Speed-"],
                                        ["GPU", "CPU", "threads", "scan", "scan", "GPU", "up"]], rows))
    names = ", ".join(p.name for p in d.a.gpu_compare)
    head = f"% campaign: {names}; commit: 8173cac with bench/gpu/gpu_write; command: {' '.join(['figures.py', *sys.argv[1:]])}\n"
    return head, body, f"Medians of 5 runs; single runs within {100 * spread:.0f}% of their median."


def tab_app_atlahs(d):
    head, body, caption = tab_atlahs(d)
    body = re.sub(r"(?m)^\\multicolumn.*OpenMX.*\n", "", body)  # the text says it
    return head, compact(body), caption


# name -> (function, width: 1 or 2 columns)
ITEMS = {"fig-size": (fig_size, 1), "fig-sim": (fig_sim, 1), "tab-sim": (tab_sim, 1), "fig-mem": (fig_mem, 1), "fig-conv": (fig_conv, 1),
         "tab-conv": (tab_conv, 1), "tab-groups": (tab_groups, 2), "tab-traces": (tab_traces, 2), "tab-decode": (tab_decode, 1),
         "tab-ablation": (tab_ablation, 1), "tab-ablation-both": (tab_ablation_both, 2), "tab-events": (tab_events, 1), "tab-compress": (tab_compress, 1),
         "tab-formats": (tab_formats, 1), "tab-atlahs": (tab_atlahs, 1),
         "tab-app-traces": (tab_app_traces, 2), "tab-app-ablation": (tab_app_ablation, 1), "tab-app-ratios": (tab_app_ratios, 1),
         "tab-app-memory": (tab_app_memory, 1), "tab-app-conv": (tab_app_conv, 1), "tab-app-threads": (tab_app_threads, 1),
         "tab-app-gpu": (tab_app_gpu, 1),
         "tab-app-atlahs": (tab_app_atlahs, 1)}


def preview(out: Path, made: dict, tmp: Path):
    build = tmp / "preview"
    build.mkdir()
    shutil.copyfile(REPORT / "spconf.sty", build / "spconf.sty")
    body = []
    for name, caption in made.items():
        env = ("figure" if name.startswith("fig") else "table") + ("*" if ITEMS[name][1] == 2 else "")
        shutil.copyfile(out / f"{name}.tex", build / f"{name}.tex")
        text = re.sub(r"(?<!\\)%", r"\\%", caption).replace("10^6", "$10^6$").replace("_", r"\_")
        body.append(f"\\begin{{{env}}}[t]\\centering\n\\input{{{name}.tex}}\n\\caption{{{name}: {text}}}\n\\end{{{env}}}")
    filler = "\\newcommand\\filler{Text of the paper, for the width of a column. }\n"
    (build / "preview.tex").write_text(
        "\\documentclass[letterpaper]{article}\n\\usepackage{spconf,amsmath,amssymb,graphicx}\n\\IfFileExists{pcrr7t.tfm}{}{\\renewcommand{\\ttdefault}{cmtt}}\n\\usepackage{booktabs}\n"
        "\\usepackage{tikz}\n\\usepackage{pgfplots}\n\\pgfplotsset{compat=1.17}\n" + filler
        + "\\begin{document}\n\\title{Preview}\n\\name{figures.py}\n\\address{}\n\\maketitle\n"
        + "\n\\filler\\filler\\filler\n".join(body) + "\n\\end{document}\n")
    run = subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "preview.tex"], cwd=build,
                         capture_output=True, text=True, errors="replace")
    if run.returncode:
        raise SystemExit(f"latexmk failed:\n{run.stdout[-3000:]}")
    shutil.copyfile(build / "preview.pdf", out / "preview.pdf")
    shutil.copyfile(build / "preview.log", out / "preview.log")
    overfull = [l for l in (build / "preview.log").read_text(errors="replace").splitlines() if l.startswith("Overfull")]
    print(f"preview.pdf written; {len(overfull)} overfull boxes" + "".join("\n  " + l for l in overfull))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--campaign", type=Path)
    ap.add_argument("--events", type=Path)
    ap.add_argument("--sizes", type=Path, action="append")
    ap.add_argument("--traces-dir", type=Path)
    ap.add_argument("--atlahs", type=Path)
    ap.add_argument("--formats", type=Path)
    ap.add_argument("--extra", type=Path)
    ap.add_argument("--second", type=Path)
    ap.add_argument("--threads", type=Path)
    ap.add_argument("--gpu-compare", type=Path, action="append")
    ap.add_argument("--only", help="comma-separated items: " + ", ".join(ITEMS))
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    names = a.only.split(",") if a.only else list(ITEMS)
    if set(names) - set(ITEMS):
        ap.error(f"unknown items: {sorted(set(names) - set(ITEMS))}")
    if a.out.exists() and any(a.out.iterdir()):
        sys.exit(f"{a.out} is not empty: nothing is overwritten, use a new directory")
    a.out.mkdir(parents=True, exist_ok=True)
    failed, made = [], {}
    with tempfile.TemporaryDirectory(prefix="figures-") as tmp:
        data = Data(a, Path(tmp))
        for name in names:
            try:
                header, body, caption = ITEMS[name][0](data)
            except (Missing, KeyError, ValueError) as e:
                failed.append(name)
                print(f"{name}: FAILED: {type(e).__name__}: {e}", file=sys.stderr)
                continue
            (a.out / f"{name}.tex").write_text(header + body)
            (a.out / f"{name}.caption.txt").write_text(caption + "\n")
            made[name] = caption
            print(f"{name}: written")
        if a.preview and made:
            preview(a.out, made, Path(tmp))
    if failed:
        sys.exit(f"{len(failed)} of {len(names)} items failed: {', '.join(failed)}")


if __name__ == "__main__":
    main()
