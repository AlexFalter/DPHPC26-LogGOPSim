#!/usr/bin/env python3
"""Checks every number the paper states against the raw data.

usage: check_claims.py [--claims claims.csv] --raw DIR... --tex FILE... [--include-test]

--raw   directories searched for raw results: campaigns of run.py (metadata.json), event counts
        (counts.jsonl), size_breakdown.py (breakdown.csv, fields.csv), entropy.py (entropy.csv),
        compressibility.py (sizes.jsonl), extremes.py (extremes.csv), distances.py (distances.csv), aligned_records.py (aligned.csv) and atlahs/htsim_compare.py (runs.jsonl, csv/)
--tex   the .tex files the sentences must appear in

claims.csv: id, sentence, value, unit, campaign, commit, script, status, source
  campaign  name of the directory the numbers come from (several names, separated by ';', only for sizes)
  commit    the commit of build final in that data (a prefix of at least 7 characters). entropy.csv records
            none: it is that of the breakdown.csv under --raw, whose record bits and operations must agree for
            every trace. extremes.csv and distances.csv come from the legacy files alone: any commit. For htsim results it is the fork's (of f085639 where it was run, else 672b8eb): runs.jsonl does not
            record the commit of the trace reader the fork was linked with.
  script    the script of this repository that made the data
  status    ok (checked), todo (no final number yet: fails), test (checked only with --include-test), manual (not
            recomputed: source says in words where the number comes from; counted in the output)
  source    an expression over the tables: numbers, + - * / and parentheses, sum() min() max() count(),
            and table[column=value,...].column. Outside sum/min/max/count a reference must match
            exactly one row. Tables: every table of analyze.py for the campaign (rebuilt here from
            runs.jsonl into a temporary directory, never read from stored files), events (counts.jsonl,
            method counter; params as one string), breakdown, fields, entropy, extremes, distances, aligned, compressed, atlahs (the stored
            csv/compare_QUESTION.csv files, with the columns question and workload, the trace without ranks
            and size), and medians over the runs of the scripts that make them (see MEASURED): stored
            (simulate_compressed.py), seekable and seekable_best (seekable_bench.py), formats, formats_ci (formats_access.py) and gpu
            (gpu/legacy_vs_new.py), format_sizes (sizes.csv of formats_access.py), encodings (encoding_sizes.py),
            instructions (instructions/count_instructions.py) and gate (the campaign's
            correctness.json: one row per simulation of our builds) and other_parameters (lgs_bugs/other_parameters.py),
            and of result.json of atlahs/recorded_fields.py: recorded_files, recorded_messages (one row) and
            recorded_runs (one row per encoding: seeds, min_ns, median_ns, max_ns), and the same columns per topology
            in congestion (atlahs/recorded_congestion.py). Columns and tables derived here: see derive().

The sentence must appear in the .tex files, and the value in the sentence; it is compared at the number of
decimals written in it. Fails (exit 1) with every mismatch, unknown source, and row with status todo.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
COLUMNS = ["id", "sentence", "value", "unit", "campaign", "commit", "script", "status", "source"]


class Bad(Exception):
    pass


def jsonl(path):
    text = path.read_text()
    return [json.loads(l) for l in text[:text.rfind("\n") + 1].splitlines() if l.strip()]


SIZE_TABLES = {"compressed": "sizes.jsonl", "breakdown": "breakdown.csv", "fields": "fields.csv", "entropy": "entropy.csv",
               "extremes": "extremes.csv", "distances": "distances.csv",
               "aligned": "aligned.csv"}
PAIRS = "compressed_pairs"  # one row per trace and tool, made from table compressed
ATLAHS = "csv/compare_tie_order.csv"  # marks a results directory of atlahs/htsim_compare.py


def median_rows(rows, keys, values):
    """One row per combination of the keys, with the medians of the values and n, the number of runs."""
    groups = {}
    for r in rows:
        groups.setdefault(tuple(str(r[k]) for k in keys), []).append(r)
    return [{**dict(zip(keys, key)), "n": len(rs), **{c: statistics.median(f(r) for r in rs) for c, f in values.items()}}
            for key, rs in groups.items()]


def stored(rows):
    """From the stored file to the simulation result. MB = 10^6 bytes; cached_mb: page cache or tmpfs taken by
    the stored and the unpacked file; with_file_mb: anonymous memory and the file the simulator reads."""
    rows = [{**r, "dest": r["dest"] or "-"} for r in rows if r.get("warmup") is False]
    return median_rows(rows, ("trace", "variant", "dest", "state", "mode"), {
        "total_s": lambda r: r["total_ns"] / 1e9, "decompress_s": lambda r: r["decompress_ns"] / 1e9,
        "anon_mb": lambda r: r["anon_kb"] * 1024 / 1e6, "stored_mb": lambda r: r["stored_bytes"] / 1e6,
        "unpacked_mb": lambda r: r["cached_decompressed_bytes"] / 1e6,
        "with_file_mb": lambda r: (r["anon_kb"] * 1024 + (r["cached_decompressed_bytes"] or r["stored_bytes"])) / 1e6})


def seekable(rows):
    return median_rows([r for r in rows if "decode_ns" in r], ("trace", "order", "variant", "records"),
                       {"ns": lambda r: r["decode_ns"] / r["records"]})


def seekable_best(rows):
    """Per trace, the longest dependency order all readers were run in: the legacy file in zstd -3 blocks with two
    blocks kept per rank (block size with the lowest time), and ours with auto."""
    rows = [r for r in seekable(rows) if r["order"] == "topo"]
    out = []
    for trace in sorted({r["trace"] for r in rows}):
        times = {}
        for r in rows:
            if r["trace"] == trace:
                times.setdefault(int(r["records"]), {})[r["variant"]] = r["ns"]
        blocks = {n: [ns for v, ns in t.items() if v.endswith("K zstd -3 tworank")] for n, t in times.items()}
        n = max(n for n, t in times.items() if blocks[n] and "v4-auto" in t)
        out.append({"trace": trace, "records": n, "legacy_ns": min(blocks[n]), "ours_ns": times[n]["v4-auto"]})
    return out


def gpu(rows):
    return median_rows([{**r, "file": "legacy" if r["file"] == "legacy" else "ours"} for r in rows], ("trace", "file"),
                       {"total_ms": lambda r: r["output"]["median_ms"]["total"]})


def formats(rows):
    """As in figures.py, tab-formats: the longest order each variant was read in; with too many ranks for one cached
    block each, the reader that keeps one block stands in."""
    longest = {}
    for r in median_rows([r for r in rows if "decode_ns" in r], ("trace", "order", "variant", "records"),
                         {"ns": lambda r: r["decode_ns"] / r["records"], "total_ns": lambda r: r["decode_ns"], "anon_mb": lambda r: r["anon_kb"] * 1024 / 1e6}):
        key = (r["trace"], r["order"], r["variant"])
        if key not in longest or int(r["records"]) > int(longest[key]["records"]):
            longest[key] = r
    for (trace, order, variant), r in list(longest.items()):
        longest.setdefault((trace, order, variant.replace("(cache one)", "(cache rank)")),
                           {**r, "variant": variant.replace("(cache one)", "(cache rank)")})
    return list(longest.values())


def formats_ci(rows):
    """95% CIs of the times in tab-formats, as fractions of the value: of the total over the traces without MoE 8x8B
    per operation (bootstrap over the runs of each trace, fixed seed), and the widest of a single trace (6 runs: their range)."""
    rng = random.Random(1)
    runs = {}
    for r in rows:
        if "decode_ns" in r and "moe8x8b" not in r["trace"]:
            runs.setdefault((r["order"], r["variant"], r["trace"], r["records"]), []).append(r["decode_ns"])
    cells, read = {}, {}
    for (order, variant, trace, records), ns in sorted(runs.items(), key=lambda kv: int(kv[0][3])):
        cells.setdefault((order, variant), {})[trace] = ns  # the longest order last
        read[order, variant, trace] = int(records)
    for (order, variant), of in list(cells.items()):
        if "(cache one)" in variant and (order, variant.replace("(cache one)", "(cache rank)")) in cells:
            for trace, ns in of.items():
                cells[order, variant.replace("(cache one)", "(cache rank)")].setdefault(trace, ns)
                read.setdefault((order, variant.replace("(cache one)", "(cache rank)"), trace), read[order, variant, trace])
    out = []
    for (order, variant), of in cells.items():
        operations = sum(read[order, variant, trace] for trace in of)
        mean = sum(statistics.median(ns) for ns in of.values()) / operations
        means = sorted(sum(statistics.median(rng.choices(ns, k=len(ns))) for ns in of.values()) / operations for _ in range(4000))
        single = [(abs(x / statistics.median(ns) - 1), len(ns)) for ns in of.values() for x in (min(ns), max(ns))]
        out.append({"order": order, "variant": variant, "traces": len(of), "ns": mean, "lo": means[100] / mean - 1,
                    "hi": means[3899] / mean - 1, "single": max(single)[0], "runs": min(n for _, n in single)})
    return out


def shared_hardware(rows):
    """bench/scaling/shared_hardware.py: medians per trace. longer: one of 8 conversions at once against one alone;
    limit: the speedup that 8 threads could reach on this processor."""
    runs = {}
    for r in rows:
        if not r["warmup"]:
            runs.setdefault(r["trace"], {}).setdefault(r["kind"], []).append(r["wall_ns"] / 1e9)
    out = []
    for trace, of in runs.items():
        if min(len(v) for v in of.values()) < 6:
            raise Bad(f"{trace}: fewer than 6 runs")
        t = {k: statistics.median(v) for k, v in of.items()}
        out.append({"trace": trace, "one": t["t1"], "eight": t["t8"], "together": t["8xt1"], "longer": 100 * (t["8xt1"] / t["t1"] - 1)})
    return out


# table: (function from the lines of runs.jsonl to rows, end of the name of the directories that have it)
MEASURED = {"stored": (stored, "-simulate-compressed"), "seekable": (seekable, "-seekable"),
            "seekable_best": (seekable_best, "-seekable"),
            "formats": (formats, "-formats-access"), "formats_ci": (formats_ci, "-formats-access"), "gpu": (gpu, "-legacy-vs-new"),
            "shared_hardware": (shared_hardware, "-shared-hardware")}


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def derive(name, rows):
    """Adds columns: recorded (yes for the ATLAHS recordings) to every size table; factor (legacy_total / v4_total)
    to breakdown; total_bits and total_H0 (over all values) to entropy; legacy_smaller (0 or 1: the legacy file
    compresses to less than ours with byte-aligned fields) to aligned. PAIRS has the compressed and uncompressed
    bytes of the legacy file and ours, and as 0 or 1 whether the compressed legacy file is smaller than ours
    compressed with the same tool (legacy_smaller) and than ours uncompressed (below_raw)."""
    if name == PAIRS:
        size = {(r["trace"], r["form"], r["tool"]): r for r in rows}
        if len(size) != len(rows):
            raise Bad("a trace was compressed twice with the same tool")
        rows = []
        for (trace, form, tool), legacy in size.items():
            if form == "legacy":
                ours = size[trace, "v4", tool]
                rows.append({"trace": trace, "tool": tool,
                             "legacy_smaller": int(legacy["compressed_bytes"] < ours["compressed_bytes"]),
                             "below_raw": int(legacy["compressed_bytes"] < ours["bytes"])})
    for r in rows:
        r["recorded"] = "yes" if r["trace"].startswith("atlahs_") else "no"
        if name == "aligned":
            r["legacy_smaller"] = str(int(int(r["legacy"]) < int(r["aligned"])))
        if name == "breakdown":
            r["factor"] = float(r["legacy_total"]) / float(r["v4_total"])
        if name == "entropy" and r["per"] in ("record", "index"):
            r["total_bits"] = float(r["values"]) * float(r["bits"])
            r["total_H0"] = float(r["values"]) * float(r["H0_bits"] or "nan")
    return rows


def derive_campaign(name, rows):
    """Columns added to the tables of analyze.py. convert: slower, and over_nosync (the tool's time over that of
    upstream's converter without sync()) with slower_nosync. summary and phases: recorded (yes for the ATLAHS recordings)."""
    if name == "convert":
        nosync = {(r["experiment"], r["trace"]): float(r["median_ms"]) for r in rows if r["tool"] == "base-legacy-nosync"}
        for r in rows:
            before = nosync.get((r["experiment"], r["trace"]))
            r["over_nosync"] = float(r["median_ms"]) / before if before else ""
            r["slower_nosync"] = str(int(float(r["median_ms"]) > before)) if before else ""
    for r in rows:
        if name == "summary":
            r["recorded"] = "yes" if r["workload"].startswith("atlahs:") else "no"
        if name == "phases":
            r["recorded"] = "yes" if r["trace"].startswith("atlahs_") else "no"
        if name == "decode":
            r["total_ns"] = float(r["ns_per_record"]) * int(r["records"])
        if name == "convert":
            r["ranks"] = re.search(r"-p(\d+)-", r["trace"])[1]
            r["moe"] = "yes" if "moe8x8b" in r["trace"] else "no"
        if name == "convert" and r["speedup_vs_base_txt2bin"]:
            r["slower"] = str(int(float(r["speedup_vs_base_txt2bin"]) < 1))
        if name in ("e3_warm_steps", "e3_cold_steps", "e3_extra_steps"):
            r["not_faster"] = str(int(float(r["ratio"]) < 1.005))  # 1.00 or less when written with two decimals
    return rows


def gate(path):
    """correctness.json: one row per simulation of a build other than upstream's."""
    return [{"trace": trace, "config": config, "same": str(int(run["detail"].startswith("identical to BASE"))),
             "timeline": str(int("timeline" in run["detail"]))}
            for trace, t in json.loads(path.read_text())["traces"].items()
            for config, run in (t.get("configs") or {}).items() if config != "BASE"]


def other_parameters(path):
    """lgs_bugs/other_parameters.py: one row per simulation of our build; same: 1 if results and timeline equal upstream's."""
    return [{"trace": c["trace"], "parameters": c["parameters"], "version": version.replace(",", ""), "same": str(int(same))}
            for c in json.loads(path.read_text())["cells"] for version, same in c["same"].items()]


def recorded(path, name):
    """atlahs/recorded_fields.py: the files, the messages or the finishing times per encoding of the recorded trace."""
    d = json.loads(path.read_text())
    if name == "recorded_files":
        return [{**f, "file": f["file"].replace(", ", "-")} for f in d["files"]]  # no comma in a condition
    if name == "recorded_messages":
        return [d["messages"]]
    out = []
    for encoding in ("tags", "fields"):
        runs = [r for r in d["runs"] if r["input"] == encoding]
        if any(r["status"] != "ok" for r in runs):
            raise Bad(f"{encoding}: a run did not complete")
        times = [r["finish_ns"] for r in runs]
        out.append({"encoding": encoding, "seeds": len(times), "min_ns": min(times), "median_ns": statistics.median(times),
                    "max_ns": max(times)})
    return out


def congestion(d):
    """atlahs/recorded_congestion.py: the finishing times per topology and encoding; later: seeds whose run with fields ends later."""
    runs, time = jsonl(d / "runs.jsonl"), {}
    for r in runs:
        case = (r["topology"], r["input"], r["seed"])
        if time.get(case) is not None:
            raise Bad(f"{d.name}: a case was run twice")
        if r["status"] != "ok" and r["exit_code"] >= 0:
            raise Bad(f"{d.name}: a run did not complete")
        time[case] = r["finish_ns"]  # None: killed from outside (out of memory), must have been repeated
    if None in time.values():
        raise Bad(f"{d.name}: a killed run was not repeated")
    out = []
    for topology, encoding in sorted({k[:2] for k in time}):
        of = {seed: t for (a, b, seed), t in time.items() if (a, b) == (topology, encoding)}
        out.append({"topology": topology, "encoding": encoding, "seeds": len(of), "min_ns": min(of.values()),
                    "median_ns": statistics.median(of.values()), "max_ns": max(of.values()),
                    "later": sum(t > time[topology, "tags", seed] for seed, t in of.items())})
    return out


def traffic(d):
    """atlahs/recorded_congestion.py: bytes between each pair of nodes (encoding: both) and received by each GPU."""
    t = json.loads((d / "traffic.json").read_text())
    return [{"encoding": "both", "node": r["to"], "bytes": r["bytes"]} for r in t["bytes_between_nodes"]] + t["bytes_received"]


def gpu_convert(d):
    """gpu_compare.sbatch: seconds per converter, summed over the traces (medians of the timed runs)."""
    runs = {}
    for r in jsonl(d / "convert.jsonl"):
        if r["rep"] >= 0:
            if r["status"] != "ok" or not r["identical"]:
                raise Bad(f"{d.name}: a run failed or wrote another file")
            runs.setdefault(r["tool"], {}).setdefault(r["trace"], []).append(r["wall_ns"] / 1e9)
    return [{"gpu": d.name, "tool": tool, "traces": len(t), "total_s": sum(statistics.median(v) for v in t.values())}
            for tool, t in runs.items()]


class Raw:
    def __init__(self, roots, tmp):
        self.tmp, self.built, self.dirs = tmp, {}, {}
        for root in roots:
            if not root.is_dir():
                sys.exit(f"--raw {root}: not a directory")
            for d in [root, *sorted(p for p in root.rglob("*") if p.is_dir())]:
                if d.name.endswith(("-shared-hardware", "-other-parameters", "-recorded-fields", "-congestion")) or any((d / f).exists() for f in ("metadata.json", "counts.jsonl", "sizes.csv", "gpu.json", ATLAHS, *SIZE_TABLES.values())):
                    if d.name in self.dirs and self.dirs[d.name] != d:
                        sys.exit(f"two raw directories named {d.name}")
                    self.dirs[d.name] = d

    def directory(self, name):
        if name not in self.dirs:
            raise Bad(f"no raw directory {name} under --raw")
        return self.dirs[name]

    def commits(self, name):
        d = self.directory(name)
        if (d / "metadata.json").exists():
            meta = json.loads((d / "metadata.json").read_text())
            if "builds" in meta:
                return {meta["builds"]["final"]["commit"]}
            if "build" in meta:  # one program, built from this repository's working tree and the reader of a commit
                return {meta["build"]["final_commit"]} if "final_commit" in meta["build"] else set()
            return set()  # legacy_vs_new.py: a program for an earlier version of the format, only its hash is known
        if (d / "gpu.json").exists():
            return set()  # a prototype on an earlier version of the converter, see bench/gpu/README.md
        if d.name.endswith("-other-parameters"):
            return {json.loads((d / "other_parameters.json").read_text())["commits"]["final"]}
        if d.name.endswith("-recorded-fields"):
            return {json.loads((d / "result.json").read_text())["commit"]}
        if d.name.endswith("-congestion"):
            return {json.loads((d / "setup.json").read_text())["commit"]}
        if (d / "counts.jsonl").exists():
            return {json.loads((d / "meta.json").read_text())["builds"]["final"]}
        if d.name.endswith(("-encodings", "-shared-hardware")):
            return {json.loads((d / "meta.json").read_text())["commit"]}
        if (d / "sizes.jsonl").exists():
            return {r["v4_origin"].split()[-1] for r in jsonl(d / "sizes.jsonl")}
        if (d / ATLAHS).exists():
            runs = jsonl(d / "runs.jsonl")
            for version in ("f085639", "672b8eb"):  # the newest version of the fork that was run
                found = {r["commit"] for r in runs if r["version"].startswith(version)}
                if found:
                    return found
            raise Bad(f"{d.name}/runs.jsonl has no runs of version f085639 or 672b8eb")
        if (d / "breakdown.csv").exists():
            return {r["v4_origin"].split()[-1] for r in read_csv(d / "breakdown.csv") if r["ranks"]}
        if (d / "aligned.csv").exists():
            return {r["v4_origin"].split()[-1] for r in read_csv(d / "aligned.csv")}
        if (d / "extremes.csv").exists() or (d / "distances.csv").exists():
            return set()
        return self.entropy_commits(d)

    def entropy_commits(self, d):
        """entropy.csv records no commit: that of the breakdowns of the same files under --raw."""
        breakdowns = [r for other in self.dirs.values() if (other / "breakdown.csv").exists()
                      for r in read_csv(other / "breakdown.csv") if r["ranks"]]
        commits, records = set(), [r for r in read_csv(d / "entropy.csv") if r["field"] == "(record)"]
        if not records:
            raise Bad(f"{d.name}/entropy.csv has no (record) rows")
        for r in records:
            same = [b for b in breakdowns if b["trace"] == r["trace"]]
            if not same:
                raise Bad(f"{d.name}: no breakdown.csv under --raw has {r['trace']}, so the commit is not known")
            if any(b["record_bits"] != r["bits"] or b["operations"] != r["values"] for b in same):
                raise Bad(f"{d.name}: record bits or operations of {r['trace']} differ from breakdown.csv")
            commits |= {b["v4_origin"].split()[-1] for b in same}
        return commits

    def table(self, campaigns, name):
        if name in SIZE_TABLES or name == PAIRS:
            file = SIZE_TABLES["compressed" if name == PAIRS else name]
            rows = []
            for c in campaigns:
                path = self.directory(c) / file
                if path.exists():
                    if name in ("compressed", PAIRS):
                        rows += jsonl(path)
                    else:  # breakdown.csv ends with rows of totals, without ranks
                        rows += [r for r in read_csv(path) if name != "breakdown" or r["ranks"]]
            if not rows:
                raise Bad(f"no {file} in {'; '.join(campaigns)}")
            return derive(name, rows)
        if len(campaigns) != 1:
            raise Bad(f"table {name}: a claim names one campaign, not {len(campaigns)}")
        d = self.directory(campaigns[0])
        if name in MEASURED:
            function, ending = MEASURED[name]
            if not d.name.endswith(ending):
                raise Bad(f"{d.name}: table {name} needs a directory *{ending}")
            return function(jsonl(d / "runs.jsonl"))
        if name in ("format_sizes", "encodings"):
            return derive(name, read_csv(d / "sizes.csv")) if name == "encodings" else read_csv(d / "sizes.csv")
        if name == "instructions":
            return [{k: v for k, v in r.items()} for r in jsonl(d / "counts.jsonl")]
        if name == "other_parameters":
            return other_parameters(d / "other_parameters.json")
        if name.startswith("recorded_"):
            return recorded(d / "result.json", name)
        if name == "congestion":
            return congestion(d)
        if name == "traffic":
            return traffic(d)
        if name == "gpu_convert":
            return [r for c in campaigns for r in gpu_convert(self.directory(c))]
        if name == "gate":
            return gate(d / "correctness" / "correctness.json")
        if name == "atlahs":
            if not (d / ATLAHS).exists():
                raise Bad(f"{d.name} has no {ATLAHS}")
            return [{**r, "question": p.stem.removeprefix("compare_"), "workload": re.sub(r"-r\d+-d\d+$", "", r["trace"])}
                    for p in sorted((d / "csv").glob("compare_*.csv")) for r in read_csv(p)]
        if name == "events":
            if not (d / "counts.jsonl").exists():
                raise Bad(f"{d.name} has no counts.jsonl")
            return [{**r, "params": " ".join(r["params"])} for r in jsonl(d / "counts.jsonl") if r["method"] == "counter"]
        if not (d / "runs.jsonl").exists():
            raise Bad(f"{d.name} is not a campaign: unknown table {name}")
        if d.name not in self.built:
            out = self.tmp / d.name
            run = subprocess.run([sys.executable, str(BENCH / "analyze.py"), str(d), "--out-name", "t", "--no-plots"],
                                 env={**os.environ, "BENCH_RESULTS": str(out)}, capture_output=True, text=True)
            if run.returncode:
                raise Bad(f"analyze.py failed on {d.name}: {run.stderr[-1000:]}")
            self.built[d.name] = out / "tables" / "t"
        path = self.built[d.name] / f"{name}.csv"
        if not path.exists():
            raise Bad(f"unknown table {name}")
        return derive_campaign(name, read_csv(path))


TOKEN = re.compile(r"\s*(?:(?P<ref>[A-Za-z_]\w*\[[^\]]*\]\.\w+)|(?P<func>sum|min|max|count)\s*\(|"
                   r"(?P<num>\d+(?:\.\d+)?(?:e[+-]?\d+)?)|(?P<op>[-+*/()]))")


def evaluate(source, lookup):
    """Recursive descent; lookup(table, conditions, column) returns the matching values."""
    tokens, pos = [], 0
    source = source.strip()
    while pos < len(source):
        m = TOKEN.match(source, pos)
        if not m:
            raise Bad(f"cannot read the source at: {source[pos:]!r}")
        tokens.append((m.lastgroup, m.group(m.lastgroup)))
        pos = m.end()
    i = 0

    def peek():
        return tokens[i] if i < len(tokens) else (None, None)

    def take(expected=None):
        nonlocal i
        kind, value = peek()
        if kind is None or (expected and value != expected):
            raise Bad(f"source ends or has {value!r} where {expected or 'a term'} belongs")
        i += 1
        return kind, value

    def values(ref):
        m = re.fullmatch(r"(\w+)\[([^\]]*)\]\.(\w+)", ref)
        table, inside, column = m.groups()
        conditions = []
        for part in filter(None, (p.strip() for p in inside.split(","))):
            key, eq, value = part.partition("=")
            if not eq:
                raise Bad(f"condition without '=': {part!r}")
            conditions.append((key.strip(), value.strip()))
        return lookup(table, conditions, column)

    def term():
        kind, value = take()
        if kind == "num":
            return float(value)
        if kind == "ref":
            found = values(value)
            if len(found) != 1:
                raise Bad(f"{value} matches {len(found)} rows, not one")
            return found[0]
        if kind == "func":
            kind, ref = take()
            if kind != "ref":
                raise Bad(f"{value}() takes a table reference")
            take(")")
            found = values(ref)
            if value == "count":
                return float(len(found))
            if not found:
                raise Bad(f"{ref} matches no row")
            return {"sum": sum, "min": min, "max": max}[value](found)
        if value == "(":
            inner = expression()
            take(")")
            return inner
        if value == "-":
            return -term()
        raise Bad(f"unexpected {value!r}")

    def product():
        out = term()
        while peek()[1] in ("*", "/"):
            op = take()[1]
            other = term()
            if op == "/" and other == 0:
                raise Bad("division by zero")
            out = out * other if op == "*" else out / other
        return out

    def expression():
        out = product()
        while peek()[1] in ("+", "-"):
            op = take()[1]
            out = out + product() if op == "+" else out - product()
        return out

    result = expression()
    if i != len(tokens):
        raise Bad(f"source has extra text after the expression: {tokens[i][1]!r}")
    return result


def plain(text):
    """Text without LaTeX markup, for comparing numbers and sentences."""
    text = re.sub(r"(?<!\\)%.*", "", text)
    text = re.sub(r"(?<=\d)\\,(?=\d{3})", ",", text)  # 523\,239 is written 523,239
    text = text.replace("\\times", "x").replace("×", "x").replace("\\%", "%").replace("{,}", ",")
    text = re.sub(r"\\[,;:! ]|[${}]|\\(?:textbf|emph|textit|mathrm|text|tw|texttt)\b", "", text).replace("~", " ")
    return " ".join(text.split())


def has_number(number, text):
    return re.search(rf"(?<![\d.,]){re.escape(number)}(?![\d]|[.,]\d)", text) is not None


def check_text(row, tex):
    """The value; fails unless it is in the sentence and the sentence in the paper."""
    value = row["value"].strip()
    if not re.fullmatch(r"-?\d{1,3}(,\d{3})*(\.\d+)?|-?\d+(\.\d+)?", value):
        raise Bad(f"value {value!r} is not a number")
    if not has_number(value, plain(row["sentence"])):
        raise Bad(f"the value {value} is not in the sentence")
    if row["status"] != "test" and plain(row["sentence"]) not in tex:
        raise Bad("the sentence is not in the .tex files")
    return value


def check(row, raw, tex):
    value = check_text(row, tex)
    campaigns = [c.strip() for c in row["campaign"].split(";") if c.strip()]
    if not campaigns:
        raise Bad("no campaign")
    if len(row["commit"]) < 7:
        raise Bad("commit needs at least 7 characters")
    for c in campaigns:
        wrong = [k for k in raw.commits(c) if not (k.startswith(row["commit"]) or row["commit"].startswith(k))]
        if wrong:
            raise Bad(f"{c} is of commit {', '.join(wrong)}, the row says {row['commit']}")
    if not (BENCH.parent / row["script"]).is_file():
        raise Bad(f"no script {row['script']} in the repository")

    def lookup(table, conditions, column):
        rows = raw.table(campaigns, table)
        for key, _ in [*conditions, (column, None)]:
            if key not in rows[0]:
                raise Bad(f"table {table} has no column {key}")
        found = [r for r in rows if all(str(r[k]) == v for k, v in conditions)]
        try:
            return [float(r[column]) for r in found]
        except (TypeError, ValueError):
            raise Bad(f"{table}.{column} is not a number in every matching row")

    got = evaluate(row["source"], lookup)
    decimals = len(value.partition(".")[2])
    written = f"{got:,.{decimals}f}" if "," in value else f"{got:.{decimals}f}"
    if written != value:
        raise Bad(f"the data give {written} ({got!r}), the claim says {value}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--claims", type=Path, default=Path(__file__).with_name("claims.csv"))
    ap.add_argument("--raw", type=Path, nargs="+", required=True)
    ap.add_argument("--tex", type=Path, nargs="+", required=True)
    ap.add_argument("--include-test", action="store_true")
    a = ap.parse_args()
    with open(a.claims, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            sys.exit(f"{a.claims}: the columns must be {', '.join(COLUMNS)}")
        rows = list(reader)
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        sys.exit(f"{a.claims}: ids are not unique")
    tex = " ".join(plain(line) for path in a.tex for line in path.read_text(encoding="utf-8").splitlines())
    failures, checked, skipped, manual = [], 0, 0, 0
    with tempfile.TemporaryDirectory(prefix="claims-") as tmp:
        raw = Raw(a.raw, Path(tmp))
        for row in rows:
            status = row["status"]
            if status == "test" and not a.include_test:
                skipped += 1
                continue
            try:
                if status == "todo":
                    raise Bad("status todo: no final number yet")
                if status == "manual":
                    check_text(row, tex)
                    manual += 1
                    continue
                if status not in ("ok", "test"):
                    raise Bad(f"unknown status {status!r}")
                check(row, raw, tex)
                checked += 1
            except (Bad, KeyError, OSError) as e:
                failures.append(f"{row['id']}: {type(e).__name__ + ': ' if not isinstance(e, Bad) else ''}{e}")
    for line in failures:
        print("MISMATCH", line)
    print(f"{checked} claims agree, {len(failures)} fail, {manual} not recomputed (manual), {skipped} test rows skipped")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
