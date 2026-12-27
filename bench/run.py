#!/usr/bin/env python3
"""Benchmark driver: runs a campaign's grid in randomized order and writes raw results.

usage: run.py --config bench/configs/full.json [--experiments a,b] [--budget-hours H]
              [--resume CAMPAIGN_DIR] [--skip-correctness | --correctness REPORT.json]
              [--cpus 2,3] [--traces-dir DIR] [--dry-run]

Each campaign gets a new directory bench/results/raw/<date>-<host>-<config>/ (raw data is never
overwritten) with
  metadata.json      machine (hostname, lscpu, RAM, kernel, governor/turbo, NUMA, cgroup, Slurm),
                     config, build manifests (commits, compiler versions, flags), trace manifest
  correctness/       the correctness gate's report (check_correctness.py), run first
  runs.jsonl         one JSON object per run (per repetition for micro), incl. all metadata
  status.json        per measurement cell: repetitions, median, CI, convergence
Rules (bench/README.md, "Methodology"): correctness gate before timing; >= 1 warm-up run per cell;
repetitions until the nonparametric 95% CI of the median is within +-ci_rel of the median (min..max
repetitions, lower caps for the largest traces); cells interleaved in a new random order every
round; runs pinned to one core (memory bound to its NUMA node); warm cache = trace resident before
the run, cold cache = evicted (drop_caches if root, else posix_fadvise) and verified with mincore;
--resume continues a campaign with the same builds and traces only (new warm-up runs first);
load average logged and noisy runs flagged; --save-mem only on per-run copies.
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
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
import benchlib as bl  # noqa: E402
import gen_traces  # noqa: E402
import grid  # noqa: E402
import memlimit  # noqa: E402
import runner as rn  # noqa: E402

RESULTS = bl.results_dir() / "raw"


class Budget:
    def __init__(self, hours):
        self.deadline = time.monotonic() + hours * 3600 if hours else None

    def exceeded(self):
        return self.deadline is not None and time.monotonic() > self.deadline


class Campaign:
    def __init__(self, a, cfg):
        self.a, self.cfg = a, cfg
        self.only = a.experiments.split(",") if a.experiments else None
        # a dry run leaves nothing where the analysis looks for campaigns
        self.dir = Path(a.resume) if a.resume else bl.new_campaign_dir(
            bl.work_dir() / "dry-runs" if a.dry_run else RESULTS, cfg["name"])
        scratch_root = Path(os.environ.get("BENCH_SCRATCH", bl.work_dir() / "scratch"))
        scratch_root.mkdir(parents=True, exist_ok=True)
        # A new directory every time (also with --resume): it is removed at the end.
        self.scratch = Path(tempfile.mkdtemp(prefix=f"{self.dir.name}-", dir=scratch_root))
        self.ctx = rn.Context(cfg, self.scratch, a.traces_dir)
        self.env_cfg = cfg.get("environment", {})
        self.reps = cfg.get("repetitions", {})
        self.rng = random.Random(int(time.time()))
        self.budget = Budget(a.budget_hours)
        self.machine = bl.machine_info()
        self.numa = len(self.machine["numa_nodes"]) > 1
        self.pin = self.env_cfg.get("pin", True)
        # Physical cores per simulation: auto compiles on a second thread, which on one core would take
        # turns with the simulator. Every config of a campaign gets the same number. Older configs: 1.
        self.sim_cpus = self.env_cfg.get("sim_cpus", 1)
        self.fixed_cpus = [int(c) for c in a.cpus.split(",")] if a.cpus else None
        self.runs_path = self.dir / "runs.jsonl"
        self.samples, self.started_cells, self.status = {}, set(), {}
        self.micro_done = {}  # micro cells: process indices already run (for --resume)
        self.lock = threading.Lock()
        self.reference = {}
        self.correct = {}
        self.limit_method = None  # unknown until the first experiment with a memory limit
        self._load_resume()

    # ------------------------------------------------------------ bookkeeping
    def _load_resume(self):
        if not self.runs_path.exists():
            return
        text = self.runs_path.read_text()
        if text and not text.endswith("\n"):  # cut off by the interruption: keep the next record apart
            with open(self.runs_path, "a") as f:
                f.write("\n")
        for line in text.splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            self.started_cells.add(r["key"])
            if r.get("kind") == "micro":
                self.micro_done.setdefault(r["key"], set()).add(r.get("process"))
            elif not r.get("warmup") and r.get("status") == "ok" and r.get("metric") is not None:
                self.samples.setdefault(r["key"], []).append(r["metric"])
            elif not r.get("warmup") and r.get("status") == "oom" and r.get("limit_gb"):
                self.samples.setdefault(r["key"], []).append(0)  # killed by its memory limit: a result too
        print(f"resuming {self.dir}: {sum(map(len, self.samples.values()))} measured runs found")

    def record(self, rec):
        rec.setdefault("campaign", self.dir.name)
        rec.setdefault("timestamp", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        rec.setdefault("host", self.machine["hostname"])
        with self.lock, open(self.runs_path, "a") as f:
            f.write(json.dumps(rec, default=str) + "\n")

    def check_resume(self, meta):
        """A resumed campaign must measure what it measured before: the same builds and trace files."""
        changed = []
        for name in grid.builds_needed(self.cfg, self.only):
            old, new = meta["builds"].get(name), bl.load_build_manifest(name)
            if old and "missing" not in old and any(old.get(k) != new.get(k) for k in ("commit", "harness_key")):
                changed.append(f"build {name}")
        for tid in grid.all_traces(self.cfg, self.only):
            old, new = meta["traces"].get(tid), self.ctx.trace_manifest.get(tid)
            if old and {k: v.get("sha256") for k, v in old["files"].items() if k != "goal"} != \
                    {k: v.get("sha256") for k, v in (new or {}).get("files", {}).items() if k in old["files"] and k != "goal"}:
                changed.append(f"trace {tid}")
        if changed:
            sys.exit(f"not resuming {self.dir}: changed since the campaign began: {', '.join(changed)}")

    def write_metadata(self):
        if (self.dir / "metadata.json").exists():
            self.check_resume(json.loads((self.dir / "metadata.json").read_text()))
            return
        builds = {}
        for name in grid.builds_needed(self.cfg, self.only):
            try:
                builds[name] = bl.load_build_manifest(name)
            except SystemExit as e:
                builds[name] = {"missing": str(e)}
        for key in (lambda m: m["compiler"]["cxx_version"], lambda m: tuple(m["flags_normalized"])):
            if len({key(m) for m in builds.values() if "missing" not in m}) > 1:
                sys.exit("the builds of this campaign differ in compiler or flags: rebuild them with one "
                         f"bench/build.sh --builds {','.join(sorted(builds))}")
        checks = sorted((bl.work_dir() / "build").glob("flags-check*.json"), key=lambda p: p.stat().st_mtime)
        flags = checks[-1] if checks else bl.work_dir() / "build" / "flags-check.json"
        used = grid.all_traces(self.cfg, self.only)
        meta = {
            "argv": sys.argv, "config": self.cfg, "machine": self.machine, "builds": builds,
            "flags_check": json.loads(flags.read_text()) if flags.exists() else None,
            "traces": {tid: self.ctx.trace_manifest.get(tid) for tid in used},
            "traces_dir": str(self.ctx.traces_dir), "traces_fs": bl.fs_type(self.ctx.traces_dir),
            "scratch": str(self.scratch), "scratch_fs": bl.fs_type(self.scratch),
            "repo": {"head": subprocess.run(["git", "-C", str(bl.REPO), "rev-parse", "HEAD"], capture_output=True,
                                            text=True).stdout.strip(),
                     "status": subprocess.run(["git", "-C", str(bl.REPO), "status", "--porcelain"], capture_output=True,
                                              text=True).stdout.splitlines()},
            "pinning": {"enabled": self.pin, "fixed_cpus": self.fixed_cpus, "membind": self.numa},
            "params": self.cfg.get("params"),
        }
        bl.write_json(self.dir / "metadata.json", meta)

    # ------------------------------------------------------------ inputs
    def missing_inputs(self):
        """Every trace file the selected experiments read that is not there as the trace manifest says."""
        missing = set()
        final = bl.load_build_manifest("final")["commit"] if "final" in grid.builds_needed(self.cfg, self.only) else None
        for exp in grid.experiments(self.cfg, self.only):
            for t in grid.experiment_traces(self.cfg, exp):
                kinds = {self.ctx.catalog[c]["file"] for c in grid.simulator_configs(exp)}
                if kinds:
                    kinds.add("legacy")  # BASE, the reference of the correctness gate
                if exp["kind"] == "micro":
                    kinds |= {"legacy" if v in ("upstream", "legacy") else exp.get("file", "sd") for v in exp["variants"]}
                if exp["kind"] == "convert":
                    kinds |= {"goal", "legacy", "final"} if exp.get("verify_output") else {"goal"}
                    if t["schema"] == "custom":
                        kinds.add("plain_goal")
                entry = self.ctx.trace_entry(t["id"])
                for kind in sorted(kinds):
                    f = (entry or {}).get("files", {}).get(kind)
                    path = self.ctx.traces_dir / f["name"] if f else None
                    if not path or not path.exists() or path.stat().st_size != f["bytes"]:
                        missing.add(f"{t['id']}: {kind} file")
                    elif kind == "final" and entry.get("final_commit") != final:
                        missing.add(f"{t['id']}: final file of another commit than build final")
        return sorted(missing)

    # ------------------------------------------------------------ correctness gate
    def gate(self):
        if self.a.skip_correctness:
            print("WARNING: correctness gate skipped (--skip-correctness); results are not gated", file=sys.stderr)
            return
        import check_correctness
        own = self.dir / "correctness" / "correctness.json"
        if self.a.correctness and not own.exists():
            # copied, so that the campaign directory is complete on its own and --resume finds the report
            given = Path(self.a.correctness)
            own.parent.mkdir(exist_ok=True)
            for src in (given.with_suffix(".md"), given):
                if src.exists() or src == given:
                    shutil.copyfile(src, own.parent / f"correctness{src.suffix}")
        reports = sorted(self.dir.glob("correctness*/correctness.json"))
        for path in reports:
            for name, build in json.loads(path.read_text()).get("builds", {}).items():
                if name in grid.builds_needed(self.cfg, self.only) and build != check_correctness.build_id(self.ctx, name):
                    sys.exit(f"{path} checked another build of {name}: run the gate again")
        needed = check_correctness.needed_pairs(self.cfg, self.only)
        have = {(tid, c) for p in reports for tid, r in json.loads(p.read_text())["traces"].items()
                for c in [*r.get("configs", {}), *r.get("micro", {})]}
        if not reports or needed - have:  # nothing given, or --resume with more experiments: gate those
            out, number = self.dir / "correctness", 2
            while (out / "correctness.json").exists():
                out, number = self.dir / f"correctness-{number}", number + 1
            check_correctness.check(self.cfg, self.only, out, self.a.traces_dir,
                                    self.cfg.get("check", {}).get("jobs") or max(1, bl.usable_cpus() // 2))
            reports.append(out / "correctness.json")
        for path in reports:
            report = json.loads(path.read_text())
            for tid, r in report["traces"].items():
                for config, v in [*r.get("configs", {}).items(), *r.get("micro", {}).items()]:
                    self.correct[(tid, config)] = v["status"]
                    if config == "BASE":
                        self.reference[tid] = v.get("result_sha256")
        bad = [k for k, v in self.correct.items() if v not in ("pass",)]
        if bad:
            print(f"correctness: {len(bad)} (trace, config) pairs are excluded from timing "
                  f"(see {', '.join(map(str, reports))}): {bad}")

    def allowed(self, tid, config):
        if self.a.skip_correctness or self.a.dry_run:
            return True, "not_checked"
        st = self.correct.get((tid, config))
        return st == "pass", st or "not_checked"

    # ------------------------------------------------------------ environment per run
    def cpus(self, count=1, core_class="fast"):
        if not self.pin:
            return None
        if self.fixed_cpus:
            return self.fixed_cpus[:count] if len(self.fixed_cpus) >= count else None
        if core_class == "slow":
            allowed = sorted(os.sched_getaffinity(0))
            def speed(c):
                cap = bl._read(f"/sys/devices/system/cpu/cpu{c}/cpu_capacity")
                return int(cap) if cap and cap.isdigit() else 0
            slowest = min(speed(c) for c in allowed)
            chosen = [c for c in allowed if speed(c) == slowest and c != 0]
            return chosen[:count] if len(chosen) >= count else None
        chosen = bl.pick_cpus(count)
        return chosen if len(chosen) >= count else None

    def smt_pairs(self, k):
        """The two hardware threads of k physical cores (the core of CPU 0 last), or None."""
        cores = {}
        for c in sorted(os.sched_getaffinity(0)):
            siblings = bl._read(f"/sys/devices/system/cpu/cpu{c}/topology/thread_siblings_list") or str(c)
            cores.setdefault(siblings, []).append(c)
        pairs = sorted((cs[:2] for cs in cores.values() if len(cs) >= 2), key=lambda cs: (0 in cs, cs))
        return pairs[:k] if len(pairs) >= k else None

    def env_snapshot(self, cpus):
        load = os.getloadavg()
        threshold = self.env_cfg.get("noisy_loadavg_per_cpu", 0.25)
        snap = {"loadavg": load, "noisy": load[0] / (os.cpu_count() or 1) > threshold, "cpus": cpus}
        if cpus:
            info = bl.cpu_freq_info(cpus[0])
            snap["governor"] = info.get("scaling_governor")
            snap["cur_freq_khz"] = info.get("scaling_cur_freq")
            snap["membind"] = bl.numa_node_of(cpus[0]) if (self.numa and self.env_cfg.get("membind", True)) else None
        return snap

    def cache_state(self, paths, cache):
        method = "none"
        if cache == "cold":
            method = bl.drop_page_cache(paths, self.env_cfg.get("cache_method", "auto"))
        else:
            if any((bl.resident_fraction(p) or 0) < 0.99 for p in paths):
                bl.warm_page_cache(paths)
                method = "read"
        return {"cache": cache, "cache_method": method,
                "resident_before": [bl.resident_fraction(p) for p in paths]}

    # ------------------------------------------------------------ adaptive repetition loop
    def adaptive(self, exp, cells, run_once, metric_name="wall_ns", fixed_reps=None):
        """cells: dicts with 'key' and 'records'. run_once(cell, rep, warmup, round) -> metric or None."""
        warmup = exp.get("warmup", self.reps.get("warmup", 1))  # per-experiment override
        rel, conf = self.reps.get("ci_rel", 0.05), self.reps.get("confidence", 0.95)
        failures = {}
        def still_sampling(c):
            """False once the cell converged, hit its cap or failed twice (and records why)."""
            xs = self.samples.get(c["key"], [])
            lo, hi = (fixed_reps, fixed_reps) if fixed_reps else grid.caps_for(self.cfg, c["records"])
            if exp.get("max_reps"):  # per-experiment cap, e.g. for traces whose simulation takes minutes
                lo, hi = min(lo, exp["max_reps"]), min(hi, exp["max_reps"])
            if failures.get(c["key"], 0) >= 2:
                self.status[c["key"]] = {"state": "failed", "n": len(xs)}
                return False
            if len(xs) >= hi or (len(xs) >= lo and bl.ci_converged(xs, rel, conf)):
                m, l, h, exact = bl.median_ci(xs, conf)
                self.status[c["key"]] = {"state": "converged" if bl.ci_converged(xs, rel, conf) else "max_reps",
                                         "n": len(xs), "median": m, "ci": [l, h], "metric": metric_name}
                return False
            return True

        active = [c for c in cells if still_sampling(c)]  # resumed cells may already be done
        by_config = exp.get("warmup_by_config", {})
        warmups = {c["key"]: by_config.get(c.get("config"), warmup) for c in active}
        for w in range(max(warmups.values(), default=0)):
            for c in self.rng.sample(active, len(active)):
                if w >= warmups[c["key"]] or self.budget.exceeded():
                    continue
                run_once(c, -1 - w, True, -1)
        rnd = 0
        while active and not self.budget.exceeded():
            for c in self.rng.sample(active, len(active)):
                if self.budget.exceeded():
                    break
                v = run_once(c, len(self.samples.get(c["key"], [])), False, rnd)
                if v is None:
                    failures[c["key"]] = failures.get(c["key"], 0) + 1
                else:
                    self.samples.setdefault(c["key"], []).append(v)
            rnd += 1
            active = [c for c in active if still_sampling(c)]
            if active:
                print(f"  [{exp['name']}] round {rnd}: {len(active)} cells still sampling", flush=True)
        for c in active:
            xs = self.samples.get(c["key"], [])
            self.status[c["key"]] = {"state": "budget_exhausted", "n": len(xs)}
        bl.write_json(self.dir / "status.json", self.status)

    # ------------------------------------------------------------ e2e
    def limits_enforced(self, exp):
        """Whether runs under a memory limit are possible here; tested once (lib/memlimit.py)."""
        if self.limit_method is None:
            self.limit_method, tests = memlimit.detect(self.scratch)
            self.limit_method = self.limit_method or "none"
            bl.write_json(bl.new_path(self.dir / "memory-limits.json"), {"method": self.limit_method, "tests": tests})
            print(f"memory limits: {self.limit_method} ({'; '.join(f'{k}: {v}' for k, v in tests.items())})")
        if self.limit_method == "none":
            print(f"[{exp['name']}] skipped: no memory limit can be enforced here")
            self.status[exp["name"]] = {"state": "skipped", "reason": "no enforceable memory limit (memory-limits.json)"}
        return self.limit_method != "none"

    def measure(self, cmd, limit_gb=None, **how):
        if limit_gb is None:
            return bl.run_measured(cmd, **how)
        return memlimit.run(self.limit_method, int(limit_gb * 1024), cmd, scratch=self.scratch, **how)

    def simulate_once(self, exp, cell, rep, warmup, rnd, cpus=None, record=True):
        ctx = self.ctx
        run = ctx.sim_run(cell["config"], cell["trace"])
        cpus = cpus if cpus is not None else self.cpus(self.sim_cpus)
        snap = self.env_snapshot(cpus)
        cache = self.cache_state([run["run_trace"]], cell.get("cache", "warm"))
        out = self.scratch / f"run-{os.getpid()}-{threading.get_ident()}.out"
        err = out.with_suffix(".err")
        cmd = run["cmd"]
        try:
            res = self.measure(cmd, cell.get("limit_gb"), env=run["env"], cpus=cpus, membind=snap.get("membind"),
                               timeout=self.env_cfg.get("timeout_s"), stdout_path=out, stderr_path=err)
            parsed = bl.parse_loggopsim(out.read_text(errors="replace"), err.read_text(errors="replace"))
        finally:
            ctx.cleanup(run)
        expected = rn.expected_decoder(run)
        ok = res["exit_code"] == 0 and (expected is None or parsed.get("decoder_actual") == expected) \
            and not parsed.get("incomplete")
        oom = bool(res.get("oom_killed"))
        ref = self.reference.get(cell["trace"])
        stayed = exp.get("require_evicted") and cell.get("cache") == "cold" \
            and any(f is None or f > 0.05 for f in cache["resident_before"])
        ok = ok and not stayed
        rec = {
            "key": cell["key"], "experiment": exp["name"], "kind": exp["kind"], "config": cell["config"],
            "trace": cell["trace"], "records": cell["records"], "ranks": cell["ranks"], "workload": cell["workload"],
            "schema": cell["schema"], "rep": rep, "warmup": warmup, "round": rnd,
            "status": "ok" if ok else "not_evicted" if stayed else "oom" if oom else "error" if res["exit_code"] else
            "unmatched_messages" if parsed.get("incomplete") else "decoder_mismatch",
            "metric": res["wall_ns"] if ok and not warmup else None, "limit_gb": cell.get("limit_gb"),
            **res, **snap, **cache, "cmd": cmd, "env": {k: v for k, v in run["env"].items() if k != "BENCH_ENV_PAD"},
            "env_pad": run["env_pad"], "build": run["build"], "commit": run["commit"], "decoder": run["decoder"],
            "jit_cache": run["jit_cache"], "phase_timing": run["phase_timing"], "trace_file": run["trace_file"],
            "header_sha256": run["header_sha256"], "params": self.cfg.get("params"),
            "events": parsed.get("events"), "speed_evps_printed": parsed.get("speed_evps_printed"),
            "max_time": parsed.get("max_time"), "result_sha256": parsed.get("result_sha256"),
            "matches_reference": (parsed.get("result_sha256") == ref) if ref else None,
            "decoder_actual": parsed.get("decoder_actual"), "phases": parsed.get("phases"),
            "decoder_switch": rn.decoder_switch(run, parsed), "lazy": run["lazy"],
            "error": parsed.get("error") if res["exit_code"] else None,
            "correctness": self.allowed(cell["trace"], cell["config"])[1],
        }
        if record:
            self.record(rec)
        if not warmup:
            phases = (parsed.get("phases") or {}).get("phases", {})
            print(f"    {cell['config']:20s} {cell['trace']:38s} {cell.get('cache', 'warm'):4s} "
                  f"{str(cell['limit_gb']) + 'G ' if cell.get('limit_gb') else ''}"
                  f"{(res['wall_ns'] or 0) / 1e6:10.1f} ms  rss {(res['maxrss_kb'] or 0) / 1024:8.1f} MB"
                  f"{'  sim ' + format(phases['simulate'] / 1e6, '.1f') + ' ms' if 'simulate' in phases else ''}"
                  f"{'' if ok else '  [' + rec['status'] + ']'}{'  NOISY' if snap['noisy'] else ''}", flush=True)
        return rec

    def cells_e2e(self, exp):
        cells = []
        for t in grid.experiment_traces(self.cfg, exp):
            if not self.ctx.trace_entry(t["id"]):
                print(f"  skip {t['id']}: trace missing (run gen_traces.py)")
                continue
            for config in exp["configs"]:
                ok, why = self.allowed(t["id"], config)
                if not ok:
                    self.status[f"{exp['name']}|{config}|{t['id']}"] = {"state": f"excluded:{why}"}
                    continue
                for cache in exp.get("cache", ["warm"]):
                    cells.append({"key": f"{exp['name']}|e2e|{config}|{t['id']}|{cache}", "config": config,
                                  "trace": t["id"], "cache": cache, "records": t["records"], "ranks": t["ranks"],
                                  "workload": t["workload"], "schema": t["schema"]})
        return cells

    def run_e2e(self, exp):
        cells = self.cells_e2e(exp)
        print(f"[{exp['name']}] {len(cells)} cells")
        if self.a.dry_run:
            return
        self.adaptive(exp, cells, lambda c, rep, w, r: self.simulate_once(exp, c, rep, w, r)["metric"])

    # ------------------------------------------------------------ memcap
    def run_memcap(self, exp):
        """Simulations under a memory limit. The trace should be evicted first ("cache": ["cold"]): pages that
        are already cached belong to whoever read them, so the limited process would get them for free."""
        if not self.a.dry_run and not self.limits_enforced(exp):
            return
        cells = [{**c, "key": c["key"] + f"|{g}G", "limit_gb": g} for c in self.cells_e2e(exp) for g in exp["limits_gb"]]
        print(f"[{exp['name']}] {len(cells)} cells")
        if self.a.dry_run:
            return

        def once(c, rep, w, r):  # being killed is a result here, not a failure of the benchmark
            rec = self.simulate_once(exp, c, rep, w, r)
            return None if w else 0 if rec["status"] == "oom" else rec["metric"]
        self.adaptive(exp, cells, once, fixed_reps=exp.get("reps", 3))

    # ------------------------------------------------------------ concurrent
    def run_concurrent(self, exp):
        cells = []
        for c in self.cells_e2e({**exp, "cache": ["warm"]}):
            for k in exp["k"]:
                if self.pin and (self.smt_pairs(k) if exp.get("smt_pairs") else self.cpus(k * self.sim_cpus)) is None:
                    self.status[c["key"] + f"|k{k}"] = {"state": "skipped", "reason": f"fewer than {k} cpus"}
                    continue
                cells.append({**c, "key": c["key"] + f"|k{k}", "k": k})
        print(f"[{exp['name']}] {len(cells)} cells")
        if self.a.dry_run:
            return

        def once(c, rep, w, r):
            if exp.get("smt_pairs") and self.pin:
                cpus = self.smt_pairs(c["k"])
            else:
                n = self.sim_cpus
                chosen = self.cpus(c["k"] * n)
                cpus = [chosen[i * n:(i + 1) * n] if chosen else None for i in range(c["k"])]
            results = [None] * c["k"]
            barrier = threading.Barrier(c["k"])

            def worker(i):
                barrier.wait()
                results[i] = self.simulate_once(exp, c, rep, True, r, cpus=cpus[i], record=False)
            threads = [threading.Thread(target=worker, args=(i,)) for i in range(c["k"])]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            ok = all(x and x["status"] == "ok" for x in results)
            # From the first process's start to the last one's end (CLOCK_MONOTONIC_RAW), without the
            # driver's own work around them.
            makespan = max(x["end_ns"] for x in results) - min(x["start_ns"] for x in results) if all(results) else None
            rec = {"key": c["key"], "experiment": exp["name"], "kind": "concurrent", "config": c["config"],
                   "trace": c["trace"], "records": c["records"], "ranks": c["ranks"], "workload": c["workload"],
                   "schema": c["schema"], "k": c["k"], "rep": rep, "warmup": w, "round": r,
                   "status": "ok" if ok else "error", "metric": makespan if ok and not w else None,
                   "makespan_ns": makespan, "cpus": cpus,
                   "sum_peak_rss_anon_kb": sum((x or {}).get("peak_rss_anon_kb") or 0 for x in results),
                   "sum_maxrss_kb": sum((x or {}).get("maxrss_kb") or 0 for x in results),
                   "sum_peak_rss_file_kb": sum((x or {}).get("peak_rss_file_kb") or 0 for x in results),
                   "processes": [{k: (x or {}).get(k) for k in ("wall_ns", "maxrss_kb", "peak_rss_anon_kb",
                                                                "peak_rss_file_kb", "rss_samples", "majflt", "minflt", "start_ns", "end_ns",
                                                                "status", "result_sha256", "phases", "decoder_switch")}
                                 for x in results],
                   "loadavg": os.getloadavg(), "build": results[0]["build"] if results[0] else None}
            self.record(rec)
            if not w:
                print(f"    {c['config']:20s} {c['trace']:38s} k={c['k']:<3d} makespan {(makespan or 0) / 1e6:10.1f} ms"
                      f"{'' if ok else '  [error]'}", flush=True)
            return rec["metric"]
        self.adaptive(exp, cells, once, metric_name="makespan_ns")

    # ------------------------------------------------------------ micro
    def run_micro(self, exp):
        # build/file: which build's bench_decode_micro and which self-describing file kind (sd, dsc, ...).
        mbuild, sd_kind = exp.get("build", "master"), exp.get("file", "sd")
        micro = self.ctx.build(mbuild)["binaries"].get("bench_decode_micro")
        if not micro:
            print(f"[{exp['name']}] skipped: {mbuild} has no bench_decode_micro")
            return
        cells = []
        for t in grid.experiment_traces(self.cfg, exp):
            if not self.ctx.trace_entry(t["id"]):
                continue
            for v in exp["variants"]:
                if v in ("orc",) and not self.ctx.build(mbuild).get("llvm_enabled"):
                    self.status[f"{exp['name']}|{v}|{t['id']}"] = {"state": "unavailable", "reason": "no LLVM"}
                    continue
                if exp.get("gate"):
                    ok, why = self.allowed(t["id"], v)
                    if not ok:
                        self.status[f"{exp['name']}|{v}|{t['id']}"] = {"state": f"excluded:{why}"}
                        continue
                for o in exp.get("orders", ["seq"]):
                    for f in exp.get("fields", ["sim"]):
                        for cache in exp.get("cache", ["warm"]):
                            cells.append({"key": f"{exp['name']}|micro|{v}|{t['id']}|{o}|{f}|{cache}|"
                                                 f"{int(exp.get('jit_cold', False))}",
                                          "variant": v, "trace": t["id"], "order": o, "fields": f, "cache": cache,
                                          "records": t["records"], "ranks": t["ranks"], "workload": t["workload"],
                                          "schema": t["schema"]})
        print(f"[{exp['name']}] {len(cells)} cells x {exp.get('processes', 3)} processes x {exp.get('reps', 10)} reps")
        if self.a.dry_run:
            return
        warm_jit = self.ctx.warm_jit_dir("micro" if mbuild == "master" else f"micro-{mbuild}")
        adaptive_env = {"LOGGOPSIM_TRACE_DECODER": "1"}  # auto reports on stderr when it switched
        for proc_index in range(exp.get("processes", 3)):
            for c in self.rng.sample(cells, len(cells)):
                if self.budget.exceeded():
                    break
                if proc_index in self.micro_done.get(c["key"], set()):
                    continue
                kind = "legacy" if c["variant"] in ("upstream", "legacy") else sd_kind
                trace = self.ctx.trace_file(c["trace"], kind)
                adaptive = c["variant"] == "auto"  # compiles on a second thread
                cpus = self.cpus(self.sim_cpus if adaptive else 1, exp.get("core_class", "fast"))
                snap = self.env_snapshot(cpus)
                cmd = [micro, "--trace", str(trace), "--variant", c["variant"], "--order", c["order"], "--fields",
                       c["fields"], "--cache", c["cache"], "--reps", str(exp.get("reps", 10)), "--warmup", "1",
                       "--jit-cache", str(warm_jit), "--seed", str(20261112 + proc_index)]
                if exp.get("jit_cold"):
                    cmd.append("--jit-cold")
                env = self.ctx.base_env()
                env["LOGGOPSIM_JIT_CC"] = self.ctx.build(mbuild)["jit_cc"]
                if adaptive:
                    env.update(adaptive_env)
                out = self.scratch / "micro.out"
                res = bl.run_measured(cmd, env=env, cpus=cpus, membind=snap.get("membind"),
                                      timeout=self.env_cfg.get("timeout_s"), stdout_path=out,
                                      stderr_path=out.with_suffix(".err"))
                base = {"key": c["key"], "experiment": exp["name"], "kind": "micro", **{k: c[k] for k in (
                    "variant", "trace", "order", "fields", "cache", "records", "ranks", "workload", "schema")},
                    "jit_cold": bool(exp.get("jit_cold")), "process": proc_index, "core_class": exp.get("core_class", "fast"),
                    **snap, "cmd": cmd, "process_wall_ns": res["wall_ns"], "process_maxrss_kb": res["maxrss_kb"],
                    "trace_file": trace.name, "trace_bytes": trace.stat().st_size, "build": mbuild, "file_kind": kind}
                if adaptive:  # one entry per reader that switched, in order; empty: none did
                    switches = [bl.parse_loggopsim("", line).get("decoder_switch") for line in
                                out.with_suffix(".err").read_text(errors="replace").splitlines()
                                if line.startswith("Trace decoder: auto uses ")]
                    base["decoder_switch"] = switches
                try:
                    data = json.loads(out.read_text())
                except (json.JSONDecodeError, OSError):
                    self.record({**base, "status": "error", "metric": None, "exit_code": res["exit_code"],
                                 "error": out.with_suffix(".err").read_text(errors="replace")[-1000:]})
                    continue
                summary = {k: data[k] for k in ("runner_actual", "ranks", "records", "edges", "record_bytes",
                                                "node_bytes", "file_bytes", "checksum", "custom_checksum", "eviction")}
                ok = c["variant"] in ("upstream", "legacy") or data["runner_actual"] == c["variant"]
                summary.update({k: data[k] for k in ("checksum_raw",) if k in data})
                for rep in data["reps"]:
                    self.record({**base, **summary, "rep": rep["rep"], "warmup": rep["warmup"],
                                 "status": "ok" if ok else "decoder_mismatch",
                                 "metric": rep["decode_ns"] if ok and not rep["warmup"] else None,
                                 "decode_ns": rep["decode_ns"], "setup_ns": rep["setup_ns"],
                                 "resident_before": rep["resident_before"],
                                 "ns_per_record": rep["decode_ns"] / max(1, data["records"])})
                self.micro_done.setdefault(c["key"], set()).add(proc_index)
                meds = sorted(r["decode_ns"] for r in data["reps"] if not r["warmup"])
                print(f"    {c['variant']:16s} {c['trace']:38s} {c['order']:6s} {c['fields']:6s} {c['cache']:4s} "
                      f"{meds[len(meds) // 2] / data['records']:7.2f} ns/rec  setup {data['reps'][-1]['setup_ns'] / 1e6:7.2f} ms"
                      f"{'' if ok else '  [ran ' + data['runner_actual'] + ']'}", flush=True)

    # ------------------------------------------------------------ convert
    def nosync_library(self):
        library = self.scratch / "nosync.so"
        if not library.exists():
            subprocess.run(["cc", "-shared", "-fPIC", "-o", library, bl.BENCH / "instrumentation" / "nosync.c"], check=True)
        return library

    def run_convert(self, exp):
        """exp may add "cache": ["cold"] (input evicted before each run) and "limits_gb" (memory limits)."""
        tools = self.cfg["convert_tools"]
        if exp.get("limits_gb") and not self.a.dry_run and not self.limits_enforced(exp):
            return
        cells = []
        for t in grid.experiment_traces(self.cfg, exp):
            e = self.ctx.trace_entry(t["id"])
            if not e or "goal" not in e["files"]:
                print(f"  skip {t['id']}: GOAL file not kept (run gen_traces.py for this config)")
                continue
            for tool in exp["tools"]:
                threads = tools[tool].get("threads", 1)
                if self.pin and self.cpus(threads) is None:
                    self.status[f"{exp['name']}|{tool}|{t['id']}"] = {"state": "skipped", "reason": f"needs {threads} cpus"}
                    continue
                for cache in exp.get("cache", ["warm"]):
                    for limit in exp.get("limits_gb", [None]):
                        key = f"{exp['name']}|convert|{tool}|{t['id']}"  # warm and unlimited: as in older campaigns
                        key += (f"|{cache}" if cache != "warm" else "") + (f"|{limit}G" if limit else "")
                        cells.append({"key": key, "tool": tool, "trace": t["id"], "cache": cache, "limit_gb": limit,
                                      "records": t["records"], "ranks": t["ranks"], "workload": t["workload"],
                                      "schema": t["schema"], "threads": threads})
        print(f"[{exp['name']}] {len(cells)} cells")
        if self.a.dry_run:
            return

        wrong = set()  # cells whose output differed: deterministic, so none of their runs counts

        def once(c, rep, w, r):
            spec = tools[c["tool"]]
            build = self.ctx.build(spec["build"])
            e = self.ctx.trace_entry(c["trace"])
            plain = e["files"].get("plain_goal")
            legacy_fmt = spec["format"] == "legacy"
            src = self.ctx.traces_dir / (plain["name"] if (plain and legacy_fmt) else e["files"]["goal"]["name"])
            out = self.scratch / f"convert-{c['tool']}.bin"
            cmd = [build["binaries"]["txt2bin"], "-i", str(src), "-o", str(out)]
            env = self.ctx.base_env()
            if build["kind"] == "new":
                # feature/disk-scan-conversion reads --config ([[custom]]) instead of --custom-fields ([[fields]]).
                toml = bl.fields_toml(c["schema"] if not legacy_fmt else "inferred", spec.get("config_style", "fields"))
                cmd += ["--format", spec["format"],
                        "--config" if spec.get("config_style") == "config" else "--custom-fields", str(toml)]
                if "threads" in spec:
                    cmd += ["--threads", str(spec["threads"])]
                    env["OMP_NUM_THREADS"] = str(spec["threads"])
                for key, flag in (("read", "--read"), ("encoding", "--encoding"), ("memory_limit", "--memory-limit")):
                    if key in spec:
                        cmd += [flag, str(spec[key])]
                if spec.get("config_style") == "config" and spec.get("format") != "legacy" \
                        and spec.get("read") != "parse-each-pass":
                    # parse-once / disk-scan temporaries next to the output, in the campaign's scratch
                    cmd += ["--temporary-directory", str(self.scratch)]
                if spec.get("report_schema"):
                    cmd += ["--report-schema"]
                env.update(spec.get("env", {}))
            if spec.get("no_sync"):
                env["LD_PRELOAD"] = str(self.nosync_library())
            cpus = self.cpus(c["threads"])
            snap = self.env_snapshot(cpus)
            cache = self.cache_state([str(src)], c["cache"])
            res = self.measure(cmd, c["limit_gb"], env=env, cpus=cpus, membind=snap.get("membind"),
                               timeout=self.env_cfg.get("timeout_s"), stdout_path=self.scratch / "convert.out",
                               stderr_path=self.scratch / "convert.err")
            size = out.stat().st_size if out.exists() else None
            ok, oom = res["exit_code"] == 0, bool(res.get("oom_killed"))
            identical = None
            if exp.get("verify_output") and ok and rep <= 0:  # warm-up and first measured run
                reference = e["files"]["legacy" if legacy_fmt else "final"]
                identical = size == reference["bytes"] and bl.sha256_file(out) == reference["sha256"]
                # Under --memory-limit the converter may choose other encodings: recorded, not rejected.
                if not identical and "memory_limit" not in spec:
                    wrong.add(c["key"])
            if out.exists():
                out.unlink()
            read_how = None  # dsc --report-schema: how the input was read (scan in memory / to disk / parse)
            if spec.get("report_schema"):
                text = (self.scratch / "convert.out").read_text(errors="replace")
                read_how = next((line.strip() for line in text.splitlines() if line.startswith("Input ")), None)
            status = "ok" if ok else "oom" if oom else "error"
            # The final build must have read the input the way the tool says (it only warns when it falls back).
            mode = "scan-disk" if "TXT2BIN_FORCE_DISK_SCAN" in spec.get("env", {}) else spec.get("read")
            if ok and spec["build"] == "final" and mode and gen_traces.FINAL_READ_MODES[mode] not in (read_how or ""):
                status = "read_mode_mismatch"
            if ok and c["key"] in wrong:
                status = "output_mismatch"
            ok = status == "ok"
            self.record({"key": c["key"], "experiment": exp["name"], "kind": "convert", "tool": c["tool"],
                         "build": spec["build"], "commit": build["commit"], "format": spec["format"],
                         "threads": c["threads"], "trace": c["trace"], "records": c["records"], "ranks": c["ranks"],
                         "workload": c["workload"], "schema": c["schema"], "rep": rep, "warmup": w, "round": r,
                         "status": status, "output_identical": identical, "limit_gb": c["limit_gb"],
                         "metric": res["wall_ns"] if ok and not w else None,
                         "error": None if ok or oom else (self.scratch / "convert.err").read_text(errors="replace")[-500:],
                         "input_bytes": src.stat().st_size, "output_bytes": size, "read_how": read_how,
                         **res, **snap, **cache, "cmd": cmd})
            if not w:
                print(f"    {c['tool']:16s} {c['trace']:38s} {c['cache']:4s} {str(c['limit_gb']) + 'G ' if c['limit_gb'] else ''}"
                      f"{(res['wall_ns'] or 0) / 1e6:10.1f} ms{'' if ok else '  [' + status + ']'}", flush=True)
            if oom and c["limit_gb"] and not w:
                return 0  # a result, not a failure of the benchmark
            return res["wall_ns"] if ok and not w else None
        self.adaptive(exp, cells, once, fixed_reps=exp.get("reps", 3) if exp.get("limits_gb") else None)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--experiments")
    ap.add_argument("--budget-hours", type=float)
    ap.add_argument("--resume")
    ap.add_argument("--skip-correctness", action="store_true")
    ap.add_argument("--correctness", help="use this correctness.json (copied into the campaign) and gate only what it lacks")
    ap.add_argument("--cpus", help="pin to these CPUs instead of choosing the fastest free ones")
    ap.add_argument("--traces-dir", type=Path)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cfg = bl.load_config(a.config)
    if a.traces_dir:
        os.environ["BENCH_TRACES"] = str(a.traces_dir.resolve())
    camp = Campaign(a, cfg)
    status = bl.new_path(camp.dir / "status.json")  # --resume keeps the earlier run's
    print(f"campaign {camp.dir}")
    if cfg.get("require_all_traces"):
        missing = camp.missing_inputs()
        if missing:
            text = f"{len(missing)} trace files missing or not current:\n  " + "\n  ".join(missing)
            if not a.dry_run:
                sys.exit(text)
            print(text)
    camp.write_metadata()
    if not a.dry_run:
        camp.gate()
    kinds = {"e2e": camp.run_e2e, "micro": camp.run_micro, "convert": camp.run_convert,
             "concurrent": camp.run_concurrent, "memcap": camp.run_memcap}
    for exp in grid.experiments(cfg, camp.only):
        if camp.budget.exceeded():
            camp.status[exp["name"]] = {"state": "budget_exhausted"}
            print(f"[{exp['name']}] skipped: time budget exhausted")
            continue
        kinds[exp["kind"]](exp)
        bl.write_json(status, camp.status)
    bl.write_json(status, camp.status)
    shutil.rmtree(camp.scratch, ignore_errors=True)
    if a.dry_run:
        print("dry run: nothing was measured")
    else:
        print(f"done: {camp.dir}\nanalyze with: python3 bench/analyze.py {camp.dir}")


if __name__ == "__main__":
    main()
