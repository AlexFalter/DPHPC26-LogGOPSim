#!/usr/bin/env python3
"""Correctness gate (TASK.md 6.1): every (trace, config) must reproduce BASE's results exactly.

usage: check_correctness.py --config CFG [--experiments a,b] [--out DIR] [--jobs N]

For each trace a campaign uses and each runtime config used with it:
  * LogGOPSim's deterministic output (the size/parameter line, per-host finish times or, for more
    than 16 ranks, the maximum finishing time, and any leftover queue entries) must be identical
    to BASE on the equivalent legacy trace;
  * for traces up to check.viz_max_records records, the -V timeline (start/end time of every
    operation on every host; unchanged upstream code) must be byte-identical too, which covers the
    per-host times LogGOPSim does not print for > 16 ranks. It is hashed through a pipe, never stored;
    LogGOPSim holds it in memory, so traces over check.viz_parallel_records (1.1e6) go two at a time;
  * the decoder that actually ran (LOGGOPSIM_TRACE_DECODER) must be the requested one, otherwise
    the config is "unavailable" for that trace (e.g. templated_schema without a compiled-in schema,
    orc without LLVM) and gets no numbers;
  * phase timing must print exactly when requested.
Upstream exits with 0 even when messages stay unmatched and then prints "queue on host" lines (the final
build prints them, too, and exits with 1). A config that prints them fails. A trace on which BASE itself prints them is invalid for simulation:
every config, BASE included, gets the status invalid_workload (no timings), and the report lists it
with the reason.
Also: a jit cache that was meant to be empty or filled must have been (jit_cache note of the phase
timing), and the --read/--threads byte identity of the manifest must hold.
Plus the validation-failure tests (missing required field, values too wide for their field,
corrupt and invalidated traces, --save-mem destroying its input) and the byte identity of the
legacy files written by BASE, master and omp (from the trace manifest).
Micro experiments with "gate": true: every decoder variant must give the checksum of upstream's reader.
The outputs of conversions are checked by run.py itself (verify_output).
Writes DIR/correctness.json and DIR/correctness.md; exit status 1 if anything failed.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
import benchlib as bl  # noqa: E402
import grid  # noqa: E402
import runner as rn  # noqa: E402


class Timeline:
    """A named pipe for -V whose content is hashed as it arrives."""

    def __init__(self):
        self.directory = tempfile.mkdtemp(prefix="timeline-")
        self.path = Path(self.directory) / "timeline"
        os.mkfifo(self.path)
        self.sha256, self.bytes = hashlib.sha256(), 0
        self.reader = threading.Thread(target=self.read, daemon=True)
        self.reader.start()

    def read(self):
        with open(self.path, "rb") as f:
            while chunk := f.read(1 << 20):
                self.sha256.update(chunk)
                self.bytes += len(chunk)

    def finish(self):
        """The hash, or None if the simulator wrote nothing; call it after the simulator has ended."""
        while self.reader.is_alive():
            try:  # wakes a reader that still waits for a writer: the simulator failed before it wrote
                os.close(os.open(self.path, os.O_WRONLY | os.O_NONBLOCK))
            except OSError:
                pass
            self.reader.join(0.05)
        shutil.rmtree(self.directory)
        return self.sha256.hexdigest() if self.bytes else None


def simulate(ctx, config, tid, viz):
    timeline = Timeline() if viz else None
    run = ctx.sim_run(config, tid, viz=timeline.path if viz else None)
    viz_sha256 = None
    try:
        t0 = time.monotonic()
        try:
            p = subprocess.run(run["cmd"], env=run["env"], capture_output=True, text=True, timeout=7200)
        finally:
            if timeline:
                viz_sha256 = timeline.finish()
        wall = time.monotonic() - t0  # not a measurement (traces run in parallel): for planning only
        parsed = bl.parse_loggopsim(p.stdout, p.stderr)
        res = {"exit_code": p.returncode, "wall_s": round(wall, 2),
               "result_sha256": parsed["result_sha256"], "events": parsed.get("events"),
               "max_time": parsed.get("max_time"), "decoder_actual": parsed.get("decoder_actual"),
               "fallback": parsed.get("decoder_fallback"), "has_phases": "phases" in parsed,
               "incomplete": parsed.get("incomplete"), "queue_lines": sum("queue on host" in l for l in parsed["result_lines"]),
               "jit_cache_note": (parsed.get("phases") or {}).get("notes", {}).get("jit_cache"),
               "jit_cache_wanted": {"prefilled": "hit", "cold": "miss"}.get(ctx.catalog[config].get("jit_cache"))
                                   if run["decoder"] == "auto" and run["file_kind"] != "legacy" else None,
               "decoder_switch": rn.decoder_switch(run, parsed),
               "error": parsed.get("error") or (p.stderr.strip()[-500:] if p.returncode else None),
               "viz_sha256": viz_sha256, "viz_bytes": timeline.bytes if timeline else None,
               "expected_decoder": rn.expected_decoder(run), "phase_timing": run["phase_timing"],
               "result_lines": parsed["result_lines"][:20]}
    finally:
        ctx.cleanup(run)
    return res


def judge(res, ref):
    # First: on such a trace the final build exits with 1, upstream with 0.
    if ref is not None and ref.get("incomplete"):
        return "invalid_workload", "BASE ends with unmatched messages (deadlock): the trace is not a valid benchmark"
    if res["exit_code"] != 0:
        return "error", f"exit {res['exit_code']}: {res['error']}"
    if res["expected_decoder"] and res["decoder_actual"] != res["expected_decoder"]:
        return "unavailable", f"requested {res['expected_decoder']}, ran {res['decoder_actual']}"
    if res["phase_timing"] != res["has_phases"]:
        return "fail", f"phase timing requested={res['phase_timing']} printed={res['has_phases']}"
    if res.get("incomplete"):
        return "fail", "ends with unmatched messages ('queue on host') while BASE does not"
    if res.get("jit_cache_wanted") and res["phase_timing"] and res.get("jit_cache_note") != res["jit_cache_wanted"]:
        return "fail", f"jit cache: wanted a {res['jit_cache_wanted']}, got {res.get('jit_cache_note')}"
    if ref is None or ref["exit_code"] != 0:
        return "no_reference", "BASE did not produce a reference"
    if res["result_sha256"] != ref["result_sha256"] or res["events"] != ref["events"]:
        return "fail", f"result differs from BASE (max_time {res['max_time']} vs {ref['max_time']})"
    if ref.get("viz_sha256") != res.get("viz_sha256"):
        return "fail", "per-operation timeline (-V) differs from BASE"
    return "pass", "identical to BASE" + (" incl. -V timeline" if res.get("viz_sha256") else "")


# ------------------------------------------------------------------ decode microbenchmark

def micro_variants(cfg, only=None) -> dict:
    """trace id -> {variant: (build, file kind)} of the micro experiments that ask for the gate."""
    out = {}
    for exp in grid.experiments(cfg, only):
        if exp["kind"] == "micro" and exp.get("gate"):
            for t in grid.experiment_traces(cfg, exp):
                for v in exp["variants"]:
                    kind = "legacy" if v in ("upstream", "legacy") else exp.get("file", "sd")
                    out.setdefault(t["id"], {})[v] = (exp.get("build", "master"), kind)
    return out


def needed_pairs(cfg, only=None) -> set:
    """The (trace, config or decoder variant) pairs that a gate of these experiments reports."""
    pairs = {(t["id"], c) for t in grid.all_traces(cfg, only).values() if t["configs"] for c in [*t["configs"], "BASE"]}
    return pairs | {(tid, v) for tid, variants in micro_variants(cfg, only).items() for v in variants}


def check_micro(ctx, tid, variants, workdir):
    """One untimed pass of each variant in file order: all must decode the same values as upstream."""
    results, checksums = {}, {}
    for v, (build, kind) in sorted(variants.items(), key=lambda kv: (kv[0] != "upstream", kv[0])):
        env = ctx.base_env()
        env["LOGGOPSIM_JIT_CC"] = ctx.build(build)["jit_cc"]
        cache = tempfile.mkdtemp(prefix="jit-micro-", dir=workdir)
        cmd = [ctx.build(build)["binaries"]["bench_decode_micro"], "--trace", str(ctx.trace_file(tid, kind)),
               "--variant", v, "--reps", "1", "--warmup", "0", "--jit-cache", cache]
        p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=7200)
        shutil.rmtree(cache, ignore_errors=True)
        data = json.loads(p.stdout) if p.returncode == 0 else None
        if not data:
            results[v] = {"status": "error", "detail": p.stderr.strip()[-500:]}
            continue
        checksums[v] = data["checksum"]
        if v not in ("upstream", "legacy") and data["runner_actual"] != v:
            results[v] = {"status": "unavailable", "detail": f"ran {data['runner_actual']}"}
        elif "upstream" not in checksums:
            results[v] = {"status": "no_reference", "detail": "upstream's reader gave no checksum"}
        elif data["checksum"] != checksums["upstream"]:
            results[v] = {"status": "fail", "detail": f"checksum {data['checksum']} != {checksums['upstream']}"}
        else:
            results[v] = {"status": "pass", "detail": "checksum as upstream's reader"}
    return results


# ------------------------------------------------------------------ validation-failure tests

def run_cmd(cmd, **kw):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, timeout=600, **kw)
    return p.returncode, (p.stdout + p.stderr).strip()


def write(path, text):
    Path(path).write_text(text)
    return path


def validation_tests(ctx, tmp: Path, sd_plain: Path | None, sd_custom: Path | None, legacy: Path | None):
    build = "final" if "final" in grid.builds_needed(ctx.cfg) else "master"
    master, base = ctx.build(build), ctx.build("base")  # "master": the NEW build the tests use
    # The final build declares custom fields with --config, master with --custom-fields.
    style, fields_flag = ("config", "--config") if build == "final" else ("fields", "--custom-fields")
    tests = []

    def expect(name, cmd, should_fail, must_contain=None, informational=False, env=None):
        code, out = run_cmd(cmd, env=env)
        ok = (code != 0) == should_fail and (must_contain is None or must_contain.lower() in out.lower())
        tests.append({"name": name, "cmd": " ".join(map(str, cmd)), "exit_code": code, "output": out[-600:],
                      "expected": "failure" if should_fail else "success", "passed": ok or informational,
                      "informational": informational})

    micro = master["binaries"].get("bench_decode_micro")
    if micro and sd_plain:
        expect("missing required custom field gpu_id is rejected at load time",
               [micro, "--trace", sd_plain, "--require", "gpu_id"], True, "gpu_id")
    if micro and legacy:
        expect("legacy trace has no custom fields: gpu_id rejected", [micro, "--trace", legacy, "--require", "gpu_id"],
               True, "gpu_id")
    if micro and sd_custom:
        expect("present custom field gpu_id is accepted", [micro, "--trace", sd_custom, "--require", "gpu_id"], False)

    toml = bl.fields_toml("custom", style)
    none = bl.fields_toml("inferred", style)
    t2b = master["binaries"]["txt2bin"]
    two = "num_ranks 2\n\nrank 0 {\n%s\n}\n\nrank 1 {\n%s\n}\n"
    custom = " comm_id 1 gpu_id %s stream_id 0 channel 0"
    cases = [
        ("cpu 256 exceeds the 8-bit cpu field", two % ("l1: calc 100 cpu 256", "l1: calc 1"), none, "cpu"),
        ("tag 2^32 exceeds the 32-bit tag field",
         two % ("l1: send 8b to 1 tag 4294967296", "l1: recv 8b from 0 tag 4294967296"), none, "tag"),
        ("peer outside num_ranks", two % ("l1: send 8b to 5 tag 0", "l1: calc 1"), none, "num_ranks"),
        ("custom unsigned value 2^64 exceeds uint64",
         two % ("l1: calc 1" + custom % "18446744073709551616", "l1: calc 1" + custom % "0"), toml, "gpu_id"),
        ("negative value for an unsigned custom field",
         two % ("l1: calc 1" + custom % "-1", "l1: calc 1" + custom % "0"), toml, "gpu_id"),
        ("declared custom field missing on an operation",
         two % ("l1: calc 1 comm_id 1 stream_id 0 channel 0", "l1: calc 1" + custom % "0"), toml, "gpu_id"),
    ]
    for i, (name, text, fields, word) in enumerate(cases):
        goal = write(tmp / f"invalid{i}.goal", text)
        for fmt in ("legacy", "self-describing"):
            if fields == toml and fmt == "legacy":
                continue
            expect(f"txt2bin --format {fmt} rejects: {name}",
                   [t2b, "-i", goal, "-o", tmp / f"invalid{i}.{fmt}.bin", "--format", fmt, fields_flag, fields],
                   True, word)
        if fields == none:  # what upstream does with the same input (informational: it has no checks)
            expect(f"(upstream txt2bin, informational) {name}", [base["binaries"]["txt2bin"], "-i", goal, "-o",
                   tmp / f"invalid{i}.base.bin"], False, informational=True)

    sim_new, sim_base = master["binaries"]["LogGOPSim"], base["binaries"]["LogGOPSim"]
    # The check for unmatched messages must see one: rank 1 posts a receive that nothing matches.
    goal = write(tmp / "unmatched.goal", two % ("l1: calc 10", "l1: recv 8b from 0 tag 0"))
    for label, sim, writer, fmt in (("BASE", sim_base, base["binaries"]["txt2bin"], None),
                                    ("NEW", sim_new, t2b, "legacy"), ("NEW", sim_new, t2b, "self-describing")):
        out = tmp / f"unmatched.{label}.{fmt}.bin"
        extra = [] if fmt is None else ["--format", fmt, fields_flag, none]
        run_cmd([writer, "-i", goal, "-o", out] + extra)
        fails = label == "NEW" and build == "final"
        expect(f"{label} {fmt or 'legacy'}: an unmatched receive prints 'queue on host' (exit status {int(fails)})",
               [sim, "-f", out], fails, "queue on host")
    if sd_plain:
        cut = tmp / "truncated.sd.bin"
        data = sd_plain.read_bytes()
        cut.write_bytes(data[: max(64, len(data) // 2)])
        expect("NEW rejects a truncated self-describing trace", [sim_new, "-f", cut], True)
        garbage = write(tmp / "garbage.bin", "this is not a trace" * 10)
        expect("NEW rejects an unknown format", [sim_new, "-f", garbage], True, "format")
    if legacy:
        for label, sim in (("BASE", sim_base), ("NEW", sim_new)):
            copy = tmp / f"savemem-{label}.bin"
            shutil.copyfile(legacy, copy)
            expect(f"{label} --save-mem run on a copy succeeds", [sim, "-f", copy, "--save-mem"], False)
            expect(f"{label}: a trace consumed by --save-mem is rejected afterwards", [sim, "-f", copy], True,
                   "invalid")
            copy.unlink()
    if build == "final" and legacy:
        expect("final rejects --lazy-decoding together with --save-mem", [sim_new, "-f", legacy, "--lazy-decoding",
               "--save-mem"], True, "cannot be combined")
    return tests


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--experiments")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--traces-dir", type=Path)
    ap.add_argument("--jobs", type=int)
    a = ap.parse_args()
    cfg = bl.load_config(a.config)
    report = check(cfg, a.experiments.split(",") if a.experiments else None,
                   a.out or bl.new_campaign_dir(bl.results_dir() / "correctness", Path(a.config).stem),
                   a.traces_dir, a.jobs or cfg.get("check", {}).get("jobs") or max(1, bl.usable_cpus() // 2))
    sys.exit(0 if report["ok"] else 1)


def build_id(ctx, name) -> str:
    """Commit and harness key of a build: a result of the gate counts for this build only."""
    m = ctx.build(name)
    return hashlib.sha256(f"{m['commit']} {m.get('harness_key')}".encode()).hexdigest()[:12]


def check(cfg, only, out: Path, traces_dir=None, jobs=1) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    if (out / "correctness.json").exists():
        raise SystemExit(f"{out} holds a finished report: not overwriting it (give another --out)")
    tmp = Path(tempfile.mkdtemp(prefix="correctness-", dir=out))
    cache = out / "per-trace"
    cache.mkdir(exist_ok=True)
    ctx = rn.Context(cfg, tmp / "scratch", traces_dir)
    viz_max = float(cfg.get("check", {}).get("viz_max_records", 1e6))
    viz_parallel = float(cfg.get("check", {}).get("viz_parallel_records", 1.1e6))
    two_at_a_time = threading.Semaphore(2)  # a timeline takes about 100 bytes per operation
    traces = grid.all_traces(cfg, only)
    results, started = {}, time.time()
    decoders = micro_variants(cfg, only)

    def check_trace(t):
        tid = t["id"]
        entry = ctx.trace_entry(tid)
        if entry is None:
            return tid, {"status": "missing_trace"}
        configs = [c for c in t["configs"] if c != "BASE"]
        micro = {}
        if tid in decoders:
            micro = check_micro(ctx, tid, decoders[tid], tmp)
        if not configs:
            return tid, {"status": "no_simulator_configs", "micro": micro}
        viz = t["records"] <= viz_max
        # Per-trace cache, so that a gate that was interrupted continues where it stopped: one directory
        # per trace files (manifest hashes) and viz setting, one file per checked config and build, written once.
        files_key = {k: v.get("sha256") for k, v in (entry.get("files") or {}).items()}
        key = hashlib.sha256(json.dumps([files_key, viz], sort_keys=True).encode()).hexdigest()[:12]
        cdir = cache / f"{tid}-{key}"
        cdir.mkdir(exist_ok=True)

        def run(config):
            with two_at_a_time if viz and t["records"] > viz_parallel else contextlib.nullcontext():
                return simulate(ctx, config, tid, viz)

        def cached(name, config):
            return cdir / f"{name}-{build_id(ctx, ctx.catalog[config]['build'])}.json"

        files = {"reference": cached("reference", "BASE"), **{c: cached(c, c) for c in ["BASE", *configs]}}
        stored = {c: json.loads(p.read_text()) for c, p in files.items() if p.exists()}
        reference = stored.pop("reference", None)
        per = stored if reference else {}
        todo = [c for c in configs if c not in per]
        if todo or "BASE" not in per:
            ref = reference or run("BASE")
            status = "error" if ref["exit_code"] != 0 else "invalid_workload" if ref.get("incomplete") else "pass"
            per["BASE"] = {"status": status, "queue_lines": ref.get("queue_lines"),
                           "detail": f"reference; {ref['queue_lines']} 'queue on host' lines: messages stay unmatched"
                           if ref.get("incomplete") else "reference",
                           **{k: ref.get(k) for k in ("events", "max_time", "result_sha256", "viz_sha256",
                                                      "exit_code", "wall_s")}}
            if not reference:
                bl.write_json(files["BASE"], per["BASE"])
                bl.write_json(files["reference"], {k: v for k, v in ref.items() if k != "result_lines"})
            for config in todo:
                res = run(config)
                status, detail = judge(res, ref)
                per[config] = {"status": status, "detail": detail,
                               **{k: res.get(k) for k in ("events", "max_time", "result_sha256", "viz_sha256",
                                                          "decoder_actual", "decoder_switch", "exit_code", "wall_s")}}
                bl.write_json(files[config], per[config])
        per = {c: v for c, v in per.items() if c == "BASE" or c in configs}
        return tid, {"status": "checked", "records": t["records"], "viz_compared": viz, "configs": per, "micro": micro,
                     "byte_identity": entry.get("byte_identity")}

    with ThreadPoolExecutor(max(1, jobs)) as pool:
        for tid, res in pool.map(check_trace, sorted(traces.values(), key=lambda t: t["records"])):
            results[tid] = res
            if res.get("configs") or res.get("micro"):
                summary = {c: r["status"] for c, r in [*res.get("configs", {}).items(), *res.get("micro", {}).items()]}
                print(f"{tid}: {summary}", flush=True)

    def pick(schema, kind):  # the smallest available trace of this schema
        cands = [tid for tid, t in traces.items() if t["schema"] == schema and ctx.trace_entry(tid)]
        if not cands:
            return None
        cands = [tid for tid in cands if kind in ctx.trace_entry(tid)["files"]]
        if not cands:
            return None
        return ctx.trace_file(min(cands, key=lambda tid: ctx.trace_entry(tid)["files"][kind]["bytes"]), kind)

    new_kind = "final" if "final" in grid.builds_needed(cfg) else "sd"
    tests = validation_tests(ctx, tmp, pick("inferred", new_kind), pick("custom", new_kind), pick("inferred", "legacy"))
    failed_pairs = [(tid, c) for tid, r in results.items()
                    for c, v in [*r.get("configs", {}).items(), *r.get("micro", {}).items()]
                    if v["status"] in ("fail", "error")]
    identity = [(tid, k) for tid, r in results.items() for k, v in (r.get("byte_identity") or {}).items()
                if not v["identical"]]
    invalid = [{"trace": tid, "reason": r["configs"]["BASE"]["detail"]} for tid, r in results.items()
               if r.get("configs", {}).get("BASE", {}).get("status") == "invalid_workload"]
    report = {"ok": not failed_pairs and not identity and all(t["passed"] for t in tests), "excluded_traces": invalid,
              "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "duration_s": time.time() - started, "traces": results, "validation_tests": tests,
              "failed_pairs": failed_pairs, "byte_identity_differences": identity,
              "builds": {name: build_id(ctx, name) for name in sorted(grid.builds_needed(cfg, only))},
              "machine": bl.machine_info()["hostname"]}
    bl.write_json(out / "correctness.json", report)
    write_markdown(out / "correctness.md", report)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"correctness: {'OK' if report['ok'] else 'FAILURES'} -> {out / 'correctness.md'}")
    return report


def write_markdown(path, report):
    lines = ["# Correctness report", "", f"Created {report['created']} on {report['machine']}; "
             f"overall: **{'pass' if report['ok'] else 'FAIL'}**.", "", "## Traces excluded from simulation", "",
             *([f"* {t['trace']}: {t['reason']}" for t in report.get("excluded_traces", [])] or ["none"]), "",
             "## Simulator results vs BASE", "",
             "| trace | config | status | detail |", "|---|---|---|---|"]
    for tid, r in sorted(report["traces"].items()):
        for c, v in sorted(r.get("configs", {}).items()):
            lines.append(f"| {tid} | {c} | {v['status']} | {v['detail']} |")
        for c, v in sorted(r.get("micro", {}).items()):
            lines.append(f"| {tid} | decoder {c} | {v['status']} | {v['detail']} |")
        if not r.get("configs") and not r.get("micro"):
            lines.append(f"| {tid} | – | {r['status']} | |")
    lines += ["", "## Byte identity of legacy/self-describing files written by NEW/omp vs BASE/master", "",
              "| trace | writer | identical to |", "|---|---|---|"]
    for tid, r in sorted(report["traces"].items()):
        for k, v in sorted((r.get("byte_identity") or {}).items()):
            lines.append(f"| {tid} | {k} | {v['reference']}: {'yes' if v['identical'] else '**NO**'} |")
    lines += ["", "## Validation-failure tests", "", "| test | expected | exit | result | output |", "|---|---|---|---|---|"]
    for t in report["validation_tests"]:
        res = "info" if t["informational"] else ("pass" if t["passed"] else "**FAIL**")
        out = t["output"].replace("\n", " ").replace("|", "\\|")[:160]
        lines.append(f"| {t['name']} | {t['expected']} | {t['exit_code']} | {res} | `{out}` |")
    Path(path).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
