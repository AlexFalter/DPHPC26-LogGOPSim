#!/usr/bin/env python3
"""Builds and runs seekable_bench.cpp: single operations read from a legacy trace compressed with seekable
zstd, against the raw legacy file and the version-4 file.

usage: seekable_bench.py [TRACE_ID ...] [--config CONFIG] [--orders seq,random,topo] [--records N]
                         [--long-records N,...] [--rounds R] [--frames 4096,...] [--levels 3,19]
                         [--time-levels 3] [--caches two,tworank,one,rank] [--decoders plan,jit,auto]
                         [--convert-v4] [--zstd-src DIR] [--build final] [--scratch DIR] [--out DIR]

--zstd-src is a checkout of zstd v1.5.5 (git clone --depth 1 --branch v1.5.5); its lib/libzstd.a is made
there if missing. The program is compiled with the compile command of the build's bench_decode_micro and
linked with that build's libtrace_schema.a. Inputs as size_breakdown.py. The version-4 file is the
manifest's <id>.final.bin of the build's commit; a trace without one is measured without the v4 variants
(and listed), unless --convert-v4 makes it with the build's txt2bin from the GOAL text. Compressed files,
order files and converted files are temporary, under --scratch (default /dev/shm; the largest trace needs
about 1.5 GB); the program and the jit caches are under $BENCH_WORK/scratch.

Variants: raw-own (this program's parser on the mapped legacy file), raw-simulator (LogGOPSimAdapter on
it), v4-plan, v4-jit, v4-auto (LogGOPSimAdapter on the version-4 file, see seekable_bench.cpp), and the
legacy file in seekable zstd for every --frames x --time-levels x --caches. Compressed sizes (sizes.csv)
are of the legacy and the version-4 file at every --frames x --levels.

Each order is computed once per trace from the legacy file and read by every variant. A variant decodes
its first N entries (all, if there are fewer):
  cache tworank in seq and topo           each N of --long-records (default 1,000,000)
  cache two, one, rank; order random      --records (default 20,000)
  raw and v4                              every N that a seekable variant of the order has
Ratios are only formed between rows of equal N. --rounds processes per variant, order and N (at least 6
for the 95% CI), round-robin in random order, each with one timed repetition and, for raw and v4, one
warm-up before it (the seekable cache is empty at the start of every repetition anyway, and mappings are
populated). One CPU, two for v4-auto (it compiles on a second thread). A frame cache over --max-cache-mb
is left out and listed.

Checks, per trace and order: the whole order is decoded once by bench_decode_micro (legacy, and plan on
the version-4 file), raw-own and one seekable file, and all checksums must be equal (the checksum is a sum,
so it checks what was read, not the sequence); in the timed part all variants of equal N must have the
same checksum. Writes runs.jsonl, sizes.csv and summary.md into a new campaign directory.

ns per record = time of the repetition / N; it includes the checksum, the same for all variants. Totals
are sums of the traces' median times over the sum of their records; MoE 8x8B is not in them.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import random
import re
import shlex
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import size_breakdown as sb  # noqa: E402
from size_breakdown import bl  # noqa: E402

HERE = Path(__file__).resolve().parent
DECODERS = ("plan", "jit", "auto")
CACHES = ("one", "two", "rank", "tworank")
ORDERS = ("seq", "random", "topo")
VERIFY = (4096, 3, "tworank")  # small frames: in random order every record decompresses some  # the seekable variant of the full-order check


def compile_program(a, tmp):
    """Compiles with the flags of the build's bench_decode_micro; returns (program, bench_decode_micro)."""
    build = bl.load_build_manifest(a.build)
    directory = Path(build["build_dir"])
    entry = next((e for e in json.loads((directory / "compile_commands.json").read_text())
                  if e["file"].endswith("micro/decode_bench.cpp")), None)
    ninja = (directory / "build.ninja").read_text()
    link = re.search(r"^build bench_decode_micro:.*\n(?:  .*\n)*?  LINK_LIBRARIES = (.*)$", ninja, re.M)
    if not entry or not link or link.group(1).split() != ["libtrace_schema.a", "-ldl"]:
        raise SystemExit(f"{directory}: bench_decode_micro is not built the way this script expects")
    compile_cmd = shlex.split(entry["command"])
    flags = compile_cmd[1:compile_cmd.index("-o")]
    source = a.zstd_src
    version = subprocess.run(["git", "-C", str(source), "describe", "--tags"], capture_output=True,
                             text=True).stdout.strip()
    if version != "v1.5.5":
        raise SystemExit(f"{source}: not a checkout of zstd v1.5.5 ('{version}')")
    if not (source / "lib" / "libzstd.a").exists():
        subprocess.run(["make", "-C", str(source / "lib"), "-j4", "libzstd.a"], check=True, stdout=subprocess.DEVNULL)
    includes = [f"-I{source / 'lib'}", f"-I{source / 'lib' / 'common'}", f"-I{source / 'contrib' / 'seekable_format'}"]
    objects = []
    for name in ("zstdseek_compress", "zstdseek_decompress"):
        objects.append(str(tmp / f"{name}.o"))
        subprocess.run(["gcc", "-O3", "-DXXH_NAMESPACE=ZSTD_", *includes, "-c",
                        str(source / "contrib" / "seekable_format" / f"{name}.c"), "-o", objects[-1]], check=True)
    program = tmp / "seekable_bench"
    subprocess.run([compile_cmd[0], *flags, *includes, str(HERE / "seekable_bench.cpp"), *objects,
                    str(directory / "libtrace_schema.a"), str(source / "lib" / "libzstd.a"), "-ldl", "-o",
                    str(program)], check=True, cwd=directory)
    return program, build


def measure(cmd, cpus, tmp):
    out, err = tmp / "out", tmp / "err"
    res = bl.run_measured([str(c) for c in cmd], cpus=cpus, membind=bl.numa_node_of(cpus[0]), stdout_path=out,
                          stderr_path=err, timeout=7200)
    text = err.read_text(errors="replace")
    if res["exit_code"] != 0:
        raise SystemExit(f"{' '.join(map(str, cmd))}: exit {res['exit_code']}: {text[-2000:]}")
    res["switches"] = [line for line in text.splitlines() if line.startswith("Trace decoder: auto uses ")]
    if any(line.split()[4] != "orc" for line in res["switches"]):
        raise SystemExit(f"{' '.join(map(str, cmd))}: auto did not switch to orc: {res['switches'][0]}")
    return json.loads(out.read_text()), res


def variant_arguments(variant, files, v4, jit_cache):
    if variant[0] == "raw":
        return ["--reader", variant[1]]
    if variant[0] == "v4":
        return ["--v4", v4, "--decoder", variant[1], "--jit-cache", jit_cache]
    _, frame, level, cache = variant
    return ["--compressed", files["legacy", frame, level], "--cache", cache]


def label(variant):
    if variant[0] != "seek":
        return f"{variant[0]}-{variant[1]}"
    return f"{variant[1] // 1024}K zstd -{variant[2]} {variant[3]}"


def lengths(variant, order, a):
    """The N a seekable variant runs with."""
    return a.long_records if variant[3] == "tworank" and order != "random" else [a.records]


def version4_of(item, a, excluded):
    """Context that gives the version-4 file, or None if there is none and none may be made."""
    if item["v4_commit"] == "given" or a.convert_v4 \
            or (item["v4"] and item["v4_commit"] == bl.load_build_manifest(a.build)["commit"]):
        return sb.version4(item, a)
    why = "no .final.bin of the build's commit in the manifest; --convert-v4 makes one"
    print(f"{item['name']}: NO v4 VARIANTS: {why}", flush=True)
    excluded.append((f"{item['name']} v4 variants", why))
    return contextlib.nullcontext((None, None))


def run_trace(a, item, v4, program, micro, tmp, work, log, rng, sizes, excluded):
    name, legacy = item["name"], item["legacy"]
    cpus = {n: bl.pick_cpus(n) for n in (1, 2)}
    inputs = {"legacy": legacy, **({"v4": v4} if v4 else {})}
    files = {(kind, f, l): tmp / f"{kind}-{f}-{l}.zst" for kind in inputs
             for f, l in dict.fromkeys([(f, l) for f in a.frames for l in dict.fromkeys(a.levels + a.time_levels)]
                                       + ([VERIFY[:2]] if kind == "legacy" else []))}
    with ThreadPoolExecutor(4) as pool:  # nothing is timed yet
        list(pool.map(lambda key: subprocess.run(
            [str(program), "--compress", str(inputs[key[0]]), str(files[key]), "--frame", str(key[1]), "--level",
             str(key[2])], check=True), files))
    for kind, frame, level in files:
        sizes.append({"trace": name, "file": kind, "frame_bytes": frame, "level": level,
                      "raw_bytes": inputs[kind].stat().st_size,
                      "seekable_bytes": files[kind, frame, level].stat().st_size})
    bl.warm_page_cache([*inputs.values(), *files.values()])
    print(f"{name}: {len(files)} seekable files", flush=True)
    rows = []
    for order in a.orders:
        with tempfile.TemporaryDirectory(dir=tmp) as order_dir:
            sequence = Path(order_dir) / "order.bin"
            subprocess.run([str(program), "--legacy", str(legacy), "--write-order", str(sequence), "--order", order],
                           check=True, stdout=subprocess.DEVNULL)
            base = [program, "--legacy", legacy, "--order", order, "--order-file", sequence]
            whole = base + ["--records", 0, "--warmup", 0]
            found = {}
            reference, _ = measure([micro, "--trace", legacy, "--variant", "legacy", "--order", order, "--reps", 1,
                                    "--warmup", 0], cpus[1], tmp)
            found["bench_decode_micro legacy"] = reference["checksum"]
            full = measure(whole + ["--reader", "own"], cpus[1], tmp)[0]
            found["raw-own"] = full["checksum"]
            found["seekable"] = measure(whole + variant_arguments(("seek", *VERIFY), files, v4, None), cpus[1],
                                        tmp)[0]["checksum"]
            if v4:
                found["bench_decode_micro plan on v4"] = measure(
                    [micro, "--trace", v4, "--variant", "plan", "--order", order, "--reps", 1, "--warmup", 0],
                    cpus[1], tmp)[0]["checksum"]
            if len(set(found.values())) != 1:
                raise SystemExit(f"{name} {order}: checksums differ: {found}")
            total, ranks = full["records"], full["ranks"]
            print(f"  {order}: whole order ({total:,}), checksum {full['checksum']} from: {', '.join(found)}",
                  flush=True)

            seekable = []
            for frame in a.frames:
                for level in a.time_levels:
                    for cache in a.caches:
                        slots = {"one": 1, "two": 2, "rank": ranks, "tworank": 2 * ranks}[cache]
                        variant = ("seek", frame, level, cache)
                        if slots * frame > a.max_cache_mb * 1e6:
                            excluded.append((f"{name} {order} {label(variant)}",
                                             f"cache of {slots * frame / 1e6:.0f} MB"))
                        else:
                            seekable.append(variant)
            used = sorted({n for v in seekable for n in lengths(v, order, a)}) or [a.records]
            plain = [("raw", "own"), ("raw", "simulator")] + ([("v4", d) for d in a.decoders] if v4 else [])
            # (variant, N) -> the N asked for; an N beyond the order is the whole order, run once.
            requests = {}
            for variant, asked in [(v, n) for v in plain for n in used] \
                    + [(v, n) for v in seekable for n in lengths(v, order, a)]:
                requests.setdefault((variant, min(asked, total)), set()).add(asked)
            cells = [(variant, n, sorted(asked)) for (variant, n), asked in requests.items()]
            expected = {}
            for round_ in range(a.rounds):
                for variant, wanted, asked in rng.sample(cells, len(cells)):
                    with tempfile.TemporaryDirectory(dir=work) as jit_cache:
                        data, res = measure(base + ["--records", wanted, "--warmup", 0 if variant[0] == "seek" else 1]
                                            + variant_arguments(variant, files, v4, jit_cache),
                                            cpus[2 if variant == ("v4", "auto") else 1], tmp)
                    n = data["records"]
                    if n != wanted:
                        raise SystemExit(f"{name} {order} {label(variant)}: decoded {n} records, not {wanted}")
                    if expected.setdefault(n, data["checksum"]) != data["checksum"]:
                        raise SystemExit(f"{name} {order} {label(variant)} N={n}: checksum differs from the other "
                                         "variants")
                    timed = next(r for r in data["reps"] if not r["warmup"])
                    row = {"trace": name, "order": order, "variant": label(variant), "n_asked": asked,
                           "records": n, "round": round_, "decode_ns": timed["decode_ns"],
                           "frames_decompressed": timed["frames_decompressed"],
                           "memory_bytes": data.get("memory_bytes"),
                           "file_bytes": data.get("compressed_bytes", data.get("v4_bytes", data["raw_bytes"])),
                           "setup_ns": data["setup_ns"], "compile_ns": data.get("compile_ns"),
                           "switches": res["switches"]}
                    rows.append(row)
                    log.write(json.dumps({**row, "process_wall_ns": res["wall_ns"], "output": data}) + "\n")
                    log.flush()
                print(f"  {order}: round {round_ + 1} of {a.rounds}", flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sb.add_input_arguments(ap)
    ints = lambda s: [int(x) for x in s.split(",")]
    ap.add_argument("--records", type=int, default=20000)
    ap.add_argument("--long-records", type=ints, default=[1000000])
    ap.add_argument("--rounds", type=int, default=6)
    ap.add_argument("--orders", type=lambda s: s.split(","), default=list(ORDERS))
    ap.add_argument("--frames", type=ints, default=[4096, 16384, 65536, 262144])
    ap.add_argument("--levels", type=ints, default=[3, 19], help="compressed sizes")
    ap.add_argument("--time-levels", type=ints, default=[3], help="levels that are timed")
    ap.add_argument("--caches", type=lambda s: s.split(","), default=["two", "tworank"])
    ap.add_argument("--decoders", type=lambda s: s.split(","), default=list(DECODERS))
    ap.add_argument("--convert-v4", action="store_true")
    ap.add_argument("--max-cache-mb", type=float, default=1024)
    ap.add_argument("--zstd-src", type=Path, default=Path.home() / "lgs-bench" / "zstd-src")
    ap.set_defaults(scratch=Path("/dev/shm"))
    a = ap.parse_args()
    if set(a.orders) - set(ORDERS) or set(a.caches) - set(CACHES) or set(a.decoders) - set(DECODERS) \
            or a.rounds < 1 or a.records < 1 or min(a.long_records) < 1:
        ap.error("bad --orders/--caches/--decoders/--rounds/--records/--long-records")
    inputs, excluded = sb.select_inputs(a)
    out = bl.new_campaign_dir(a.out or bl.results_dir(), "seekable")
    (bl.work_dir() / "scratch").mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261112)
    sizes, rows = [], []
    with tempfile.TemporaryDirectory(dir=bl.work_dir() / "scratch", prefix="seek-") as work, \
            open(out / "runs.jsonl", "x") as log:
        work = Path(work)
        program, build = compile_program(a, work)
        os.environ.update(LOGGOPSIM_JIT_CC=build["jit_cc"], LOGGOPSIM_ORC_LIBRARY=build["orc_plugin"],
                          LOGGOPSIM_TRACE_DECODER="1")
        bl.write_json(out / "metadata.json", {"argv": sys.argv, "machine": bl.machine_info(), "build": build,
                                              "excluded_inputs": excluded, "records": a.records,
                                              "long_records": a.long_records, "rounds": a.rounds})
        for item in inputs:
            with tempfile.TemporaryDirectory(dir=a.scratch, prefix="seek-") as tmp:
                converting = argparse.Namespace(**{**vars(a), "scratch": Path(tmp)})
                with version4_of(item, converting, excluded) as (v4, _):
                    rows += run_trace(a, item, v4, program, build["binaries"]["bench_decode_micro"], Path(tmp), work,
                                      log, rng, sizes, excluded)
    sb.write_csv(out / "sizes.csv", sizes)
    (out / "summary.md").write_text(summary(a, rows, sizes, excluded))
    print(f"wrote {out}")


def position(name):
    """Sorts the labels: raw, v4, then by frame size, level and cache."""
    m = re.fullmatch(r"(\d+)K zstd -(\d+) (\w+)", name)
    return (1, int(m[1]), int(m[2]), CACHES.index(m[3])) if m else (0, name)


def summary(a, rows, sizes, excluded):
    cells = {}
    for r in rows:
        cells.setdefault((r["order"], r["trace"], r["records"], r["variant"]), []).append(r)
    traces = list(dict.fromkeys(r["trace"] for r in rows))
    median = {k: bl.median([r["decode_ns"] for r in v]) for k, v in cells.items()}
    lines = ["# Reading single operations: seekable zstd over the legacy file, the raw file and version 4\n",
             f"Generated by bench/formats/seekable_bench.py. ns per record: median [95% CI] of {a.rounds} processes; "
             "N = entries of the order that were decoded; file = the file that is in the page cache or tmpfs; "
             "cache = memory for decompressed frames; MB = 10^6 bytes. The ratio is to raw-simulator at the same "
             "trace, order and N.\n"]
    if excluded:
        lines += ["Left out: " + "; ".join(f"{n} ({why})" for n, why in excluded) + ".\n"]
    for order in a.orders:
        lines += [f"## Order: {order}\n", "| trace | variant | N | file MB | cache MB | frames per record | "
                  "ns per record | x raw-simulator |", "|---|---|---:|---:|---:|---:|---|---:|"]
        keys = sorted((k for k in cells if k[0] == order),
                      key=lambda k: (traces.index(k[1]), k[2], position(k[3])))
        for key in keys:
            _, trace, n, variant = key
            runs = cells[key]
            first = runs[0]
            m, low, high, exact = bl.median_ci([r["decode_ns"] / n for r in runs])
            memory = "-" if first["memory_bytes"] is None else f"{first['memory_bytes'] / 1e6:.3f}"
            raw = median.get((order, trace, n, "raw-simulator"))
            lines.append(f"| {trace} | {variant} | {n:,} | {first['file_bytes'] / 1e6:.3f} | {memory} | "
                         f"{first['frames_decompressed'] / n:.4f} | {m:.1f} [{low:.1f}, {high:.1f}]"
                         + ("" if exact else f" (range, n={len(runs)})")
                         + (f" | {median[key] / raw:.2f} |" if raw else " | - |"))
        # Totals over the traces that have the variant and raw-simulator, per requested N; MoE apart.
        totals = {}
        for (o, trace, n, variant), runs in cells.items():
            if o != order or sb.MOE in trace:
                continue
            raw = median[order, trace, n, "raw-simulator"]
            for asked in runs[0]["n_asked"]:
                t = totals.setdefault((asked, variant), [0.0, 0.0, 0, 0])
                t[0], t[1], t[2], t[3] = t[0] + median[o, trace, n, variant], t[1] + raw, t[2] + n, t[3] + 1
        lines += ["", "Totals (MoE 8x8B not included), by the N asked for (a shorter order counts whole):\n",
                  "| N | variant | traces | records | ns per record | x raw-simulator, same records |",
                  "|---:|---|---:|---:|---:|---:|"]
        lines += [f"| {asked:,} | {v} | {count} | {n:,} | {ns / n:.1f} | {ns / raw:.2f} |"
                  for (asked, v), (ns, raw, n, count) in sorted(totals.items(),
                                                               key=lambda t: (t[0][0], position(t[0][1])))]
        lines.append("")
    v4 = [k for k in cells if k[3].startswith("v4-")]
    if v4:
        lines += ["## Version 4: opening the file and compiling\n",
                  "Medians. setup: opening (jit: with the filled cache); compile: jit's C compiler.\n",
                  "| trace | order | variant | N | setup ms | compile ms |", "|---|---|---|---:|---:|---:|"]
        for key in sorted(v4, key=lambda k: (traces.index(k[1]), a.orders.index(k[0]), k[2], k[3])):
            runs = cells[key]
            compile_ms = bl.median([r["compile_ns"] for r in runs]) / 1e6
            lines.append(f"| {key[1]} | {key[0]} | {key[3]} | {key[2]:,} | "
                         f"{bl.median([r['setup_ns'] for r in runs]) / 1e6:.2f} | "
                         + (f"{compile_ms:.1f} |" if key[3] == "v4-jit" else "- |"))
        lines.append("")
    lines += ["## Sizes in seekable zstd, MB\n", "| trace | file | raw | " + " | ".join(
        f"{f // 1024}K -{l}" for f in a.frames for l in a.levels) + " |",
        "|---|---|---:|" + "---:|" * (len(a.frames) * len(a.levels))]
    by = {(s["trace"], s["file"], s["frame_bytes"], s["level"]): s for s in sizes}
    for trace, kind in dict.fromkeys((s["trace"], s["file"]) for s in sizes):
        row = [by[trace, kind, f, l] for f in a.frames for l in a.levels]
        lines.append(f"| {trace} | {kind} | {row[0]['raw_bytes'] / 1e6:.3f} | "
                     + " | ".join(f"{s['seekable_bytes'] / 1e6:.3f}" for s in row) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
