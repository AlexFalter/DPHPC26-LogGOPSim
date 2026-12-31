#!/usr/bin/env python3
"""Generates every trace a campaign config needs: GOAL text -> legacy .bin (BASE's txt2bin) and
self-describing .bin (NEW's txt2bin), plus a manifest with sizes, hashes and schemas.

usage: gen_traces.py --config bench/configs/full.json [--experiments a,b] [--traces-dir DIR]
                     [--jobs J] [--keep-goal] [--dry-run] [--min-free-gb G]

Per trace <id> = <workload>-p<ranks>-n<records>-<schema> in --traces-dir (default
$BENCH_WORK/traces, i.e. bench/.work/traces):
  <id>.goal           GOAL text (deleted after conversion unless a convert experiment needs it)
  <id>.plain.goal     custom schema only: the same schedule without custom fields (BASE input)
  <id>.legacy.bin     legacy format, written by BASE's (unmodified upstream) txt2bin
  <id>.sd.bin         self-describing format, written by master's txt2bin
  <id>.schema.txt     master's --report-schema output (field widths, record size)
  <id>.dsc*.bin       the dsc build's files (campaigns that use dsc)
  <id>.final.bin      format version 4, written by the final build's txt2bin with its default encoding
                      (campaigns that use final; then master's files are not written)
  <id>.final.schema.txt  its --report-schema output
  manifest.json       per trace: spec, record/edge counts, file sizes, SHA-256, header SHA-256
                      (the format has no schema hash; this stands in for it), conversion times,
                      byte-identity of NEW's/omp's legacy output with BASE's (small traces only)
For final, every version-4 file must have exactly the size its header and rank table give
(benchlib.parse_self_describing) and agree with the schema report; on small traces every --read mode
at 1 and 8 threads must write the same bytes, and final's legacy file must equal upstream's.
Workloads: see bench/workloads/goalgen.py --list; also "schedgen:<pattern>" (master's schedgen,
--commsize = ranks; records are whatever the pattern produces) and "goal:<path>" (an existing GOAL
file, e.g. an ATLAHS AI trace converted without --explicit-fields).
Traces whose files and spec are unchanged are skipped, so the script can be re-run after a failure.
No existing file is deleted or replaced: a trace whose files are present but do not match the manifest
(interrupted run, other spec, generator or final commit) is reported and left alone; use another
--traces-dir. Temporary files get unique names and only files of the same run are removed. manifest.json
is the one file that is updated; the version found at the start is copied to the run's log directory.
Nothing is generated if less than --min-free-gb (default 20, or $BENCH_MIN_FREE_GB) would remain on the real drive (under
WSL the Windows drive C:, not the virtual disk that df shows for /).
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import shutil
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "workloads"))
import benchlib as bl  # noqa: E402
import grid  # noqa: E402
import goalgen  # noqa: E402

CUSTOM_TOML = bl.BENCH / "workloads" / "custom_fields.toml"
NO_CUSTOM_TOML = bl.BENCH / "workloads" / "no_custom_fields.toml"
# Files written by feature/disk-scan-conversion's txt2bin when the "dsc" build exists: its default
# output (--encoding auto: offset or dictionary per field, whichever is smaller) and offset-only.
DSC_KINDS = {"dsc": [], "dsc-offset": ["--encoding", "offset"]}


def estimate_bytes(t, goal=True):
    """Rough disk need (both binaries, and the GOAL text), for the free-space check."""
    n = t["records"]
    return int(n * ((80 if goal else 0) + 50 + 15) * (1.4 if t["schema"] == "custom" else 1.0))


def estimate_total(traces, keep_goal):
    """All files that stay, plus the largest GOAL text that does not: traces are made one after the other."""
    kept = [t["needs_goal"] or keep_goal for t in traces]
    return sum(estimate_bytes(t, k) for t, k in zip(traces, kept)) \
        + max((estimate_bytes(t) - estimate_bytes(t, False) for t, k in zip(traces, kept) if not k), default=0)


def check_file(directory: Path, tid: str) -> Path:
    """A new name for a temporary output, so that removing it cannot hit an existing file."""
    return directory / f"{tid}.{uuid.uuid4().hex[:12]}.check.bin"


def refuse_existing(paths):
    """Raises instead of replacing files."""
    existing = sorted(str(p.name) for p in paths if p and p.exists())
    if existing:
        raise RuntimeError(f"not replacing existing files: {', '.join(existing)} (they do not match the manifest; "
                           "use another --traces-dir)")


def real_drive(directory: Path) -> Path:
    """Where the free space is really decided: WSL's own disk is a file on the Windows drive C: and
    df shows its virtual size."""
    if bl.machine_info().get("is_wsl") and not str(directory).startswith("/mnt/") and Path("/mnt/c").is_dir():
        return Path("/mnt/c")
    return directory


def run_tool(cmd, log_dir, name, env=None):
    out, err = log_dir / f"{name}.out", log_dir / f"{name}.err"
    res = bl.run_measured(cmd, env=env, stdout_path=out, stderr_path=err)
    res["cmd"] = [str(c) for c in cmd]
    if res["exit_code"] != 0:
        raise RuntimeError(f"{name} failed ({res['exit_code']}): {' '.join(res['cmd'])}\n"
                           f"{err.read_text(errors='replace')[-2000:]}")
    return res


def files_ok_kind(entry, directory: Path, kind: str):
    f = entry.get("files", {}).get(kind)
    return bool(f) and (directory / f["name"]).exists() and (directory / f["name"]).stat().st_size == f["bytes"]


def write_dsc_files(entry, t, goal: Path, directory: Path, logs: Path, builds, check_identity: bool):
    """<id>.dsc.bin / <id>.dsc-offset.bin with the dsc build's txt2bin (default --read auto), its
    --report-schema as <id>.dsc.schema.txt and, for small traces, byte identity of the other read
    modes (every mode must write the same bytes; scan-gpu only if the build has CUDA)."""
    tid = t["id"]
    txt2bin = builds["dsc"]["binaries"]["txt2bin"]
    toml = bl.fields_toml(t["schema"], "config")
    base_cmd = ["--format", "self-describing", "--config", toml]
    tmpdir = ["--temporary-directory", directory]  # not accepted with --read parse-each-pass
    entry.setdefault("times", {})
    for kind, extra in DSC_KINDS.items():
        path = directory / f"{tid}.{kind}.bin"
        r = run_tool([txt2bin, "-i", goal, "-o", path, "--report-schema"] + base_cmd + tmpdir + extra, logs, f"{tid}.{kind}")
        entry["times"][f"txt2bin_{kind}_s"] = r["wall_ns"] / 1e9
        entry["files"][kind] = {"name": path.name, "bytes": path.stat().st_size, "sha256": bl.sha256_file(path)}
        if kind == "dsc":
            shutil.copyfile(logs / f"{tid}.{kind}.out", directory / f"{tid}.dsc.schema.txt")
            header = bl.self_describing_header(path)
            if header:
                entry["dsc_header_sha256"] = hashlib.sha256(header[0]).hexdigest()
                entry["dsc_header_bytes"] = len(header[0])
                entry["dsc_record_bits"] = header[1]
    if check_identity:
        reference = directory / entry["files"]["dsc"]["name"]
        modes = ["parse-once", "parse-each-pass", "scan-cpu"]
        if "LOGGOPSIM_GPU_SCAN=CUDA" in builds["dsc"].get("cmake_args", ""):
            modes.append("scan-gpu")
        tmp = check_file(directory, tid)
        ident = entry.setdefault("byte_identity", {})
        for mode in modes + ["scan-disk"]:
            env = None
            if mode == "scan-disk":  # the scan to disk, forced (the branch's test/measurement switch)
                env = {**os.environ, "TXT2BIN_FORCE_DISK_SCAN": "1"}
            r = run_tool([txt2bin, "-i", goal, "-o", tmp, "--read", "scan-cpu" if mode == "scan-disk" else mode,
                          "--threads", "4"] + base_cmd + ([] if mode == "parse-each-pass" else tmpdir),
                         logs, f"{tid}.dsc-{mode}", env=env)
            ident[f"dsc-{mode}-t4"] = {"reference": reference.name, "identical": tmp.read_bytes() == reference.read_bytes()}
            tmp.unlink()


# --read modes of the final build and what --report-schema must then say: a mode that fell back to
# another one (with only a warning) would otherwise pass as identical.
FINAL_READ_MODES = {"auto": "scanned once on CPU threads (--read=auto)", "parse-once": "Input parsed once",
                    "parse-each-pass": "parsed in each of", "scan-cpu": "scanned once on CPU threads (--read=scan-cpu)",
                    "scan-gpu": "scanned once on the GPU", "scan-disk": "into temporary files"}


def report_line(path: Path, start: str):
    for line in path.read_text().splitlines():
        if line.startswith(start):
            return line
    raise RuntimeError(f"{path}: no '{start}' line in the schema report")


def check_final_layout(path: Path, report: Path) -> dict:
    """The version-4 file against the size formula and against txt2bin's own report."""
    info = bl.parse_self_describing(path)
    if not info or info["version"] != 4:
        raise RuntimeError(f"{path}: not a version-4 file")
    if info["expected_bytes"] != info["file_bytes"]:
        raise RuntimeError(f"{path}: {info['file_bytes']} bytes, the header gives {info['expected_bytes']}")
    nodes, edges = sum(r[0] for r in info["ranks"]), sum(r[1] for r in info["ranks"])
    expected = f"Ranks: {info['rank_count']}; nodes: {nodes}; dependency edges: {edges}"
    if report_line(report, "Ranks: ") != expected:
        raise RuntimeError(f"{path}: header gives '{expected}', report '{report_line(report, 'Ranks: ')}'")
    if not report_line(report, "Node record: ").startswith(f"Node record: {info['record_bits']} bits"):
        raise RuntimeError(f"{path}: record of {info['record_bits']} bits, report differs")
    lines = report.read_text().splitlines()
    for field in info["fields"]:
        row = next((l.split() for l in lines if l.split()[:1] == [field["name"]]), None)
        if not row or row[-2] != str(field["bits"]):
            raise RuntimeError(f"{path}: field {field['name']} has {field['bits']} bits, report row {row}")
    return {k: info[k] for k in ("version", "header_bytes", "record_bits", "node_bytes", "dependency_bytes",
                                 "root_bytes", "rank_table_bytes", "rank_count", "rank_entry_bits")}


def write_final_files(entry, t, goal: Path, base_input: Path, directory: Path, logs: Path, builds, check_identity: bool):
    """<id>.final.bin with the final build's txt2bin (default --read and --encoding) and, for small
    traces, byte identity of every --read mode at 1 and 8 threads and of final's legacy writer with
    upstream's <id>.legacy.bin."""
    tid = t["id"]
    txt2bin = builds["final"]["binaries"]["txt2bin"]
    toml = bl.fields_toml(t["schema"], "config")
    base_cmd = ["--format", "self-describing", "--config", toml, "--report-schema"]
    tmpdir = ["--temporary-directory", directory]  # not accepted with --read parse-each-pass
    path, report = directory / f"{tid}.final.bin", directory / f"{tid}.final.schema.txt"
    entry.setdefault("times", {})
    entry.pop("final_commit", None)  # set only once everything below succeeded
    entry["files"].pop("final", None)
    r = run_tool([txt2bin, "-i", goal, "-o", path] + base_cmd + tmpdir, logs, f"{tid}.final")
    entry["times"]["txt2bin_final_s"] = r["wall_ns"] / 1e9
    shutil.copyfile(logs / f"{tid}.final.out", report)
    entry["final_layout"] = check_final_layout(path, report)
    if check_identity:
        tmp = check_file(directory, tid)
        ident = entry.setdefault("byte_identity", {})
        for key in [k for k in ident if k.startswith("final-")]:
            del ident[key]
        modes = [m for m in FINAL_READ_MODES if m != "scan-gpu"
                 or "LOGGOPSIM_GPU_SCAN=CUDA" in builds["final"].get("cmake_args", "")]
        for mode in modes:
            for threads in (1, 8):
                env = {**os.environ, "TXT2BIN_FORCE_DISK_SCAN": "1"} if mode == "scan-disk" else None
                label = f"{tid}.final-{mode}-t{threads}"
                run_tool([txt2bin, "-i", goal, "-o", tmp, "--read", "scan-cpu" if mode == "scan-disk" else mode,
                          "--threads", str(threads)] + base_cmd + ([] if mode == "parse-each-pass" else tmpdir),
                         logs, label, env=env)
                how = report_line(logs / f"{label}.out", "Input ")
                if FINAL_READ_MODES[mode] not in how:
                    raise RuntimeError(f"{label}: asked for {mode}, txt2bin says '{how}'")
                ident[f"final-{mode}-t{threads}"] = {"reference": path.name,
                                                     "identical": tmp.read_bytes() == path.read_bytes()}
                tmp.unlink()
        legacy = directory / entry["files"]["legacy"]["name"]
        for threads in (1, 8):
            run_tool([txt2bin, "-i", base_input, "-o", tmp, "--format", "legacy", "--threads", str(threads),
                      "--config", bl.fields_toml("inferred", "config")], logs, f"{tid}.final-legacy-t{threads}")
            ident[f"final-legacy-t{threads}"] = {"reference": legacy.name,
                                                 "identical": tmp.read_bytes() == legacy.read_bytes()}
            tmp.unlink()
        different = [k for k, v in ident.items() if k.startswith("final-") and not v["identical"]]
        if different:
            raise RuntimeError(f"{tid}: output differs: {', '.join(different)}")
    entry["files"]["final"] = {"name": path.name, "bytes": path.stat().st_size, "sha256": bl.sha256_file(path)}
    entry["final_header_sha256"] = hashlib.sha256(bl.parse_self_describing(path)["header"]).hexdigest()
    entry["final_commit"] = builds["final"]["commit"]


def files_ok(entry, directory: Path, needs_goal: bool, kinds):
    if not entry or entry.get("status") != "ok":
        return False
    for kind in kinds:
        f = entry["files"].get(kind)
        if not f or not (directory / f["name"]).exists() or (directory / f["name"]).stat().st_size != f["bytes"]:
            return False
    if needs_goal and not (directory / entry["files"].get("goal", {}).get("name", "-")).exists():
        return False
    return True


def count_goal(goal: Path):
    """Operations (records), dependency lines (edges) and ranks of a GOAL text."""
    records = edges = ranks = 0
    with open(goal, "rb") as f:
        for line in f:
            s = line.strip()
            if s.startswith(b"l") and b":" in s:
                records += 1
            elif b" requires " in s or b" irequires " in s:
                edges += 1
            elif s.startswith(b"rank "):
                ranks += 1
    return {"records": records, "edges": edges, "ranks_found": ranks}


def generate_goal(t, goal: Path, plain: Path | None, jobs: int, builds):
    workload = t["workload"]
    if workload.startswith("schedgen:"):
        build = "master" if "master" in builds else "final"
        schedgen = builds[build]["binaries"]["schedgen"]
        if not schedgen:
            raise RuntimeError(f"{build}'s schedgen was not built")
        bl.run_measured([schedgen, "-p", workload.split(":", 1)[1], "-s", str(t["ranks"]), "-o", str(goal)])
        return {"generator": "schedgen", **count_goal(goal)}
    if workload.startswith(("goal:", "atlahs:")):  # an existing GOAL text: hard link if possible
        name = workload.split(":", 1)[1]
        source = bl.atlahs_dir() / f"{name}.goal" if workload.startswith("atlahs:") else Path(name).expanduser()
        if not source.exists():
            raise RuntimeError(f"{source} missing (ATLAHS traces: bash bench/atlahs/fetch.sh)")
        if goal.exists():
            if not os.path.samefile(source, goal):
                raise RuntimeError(f"{goal} exists and is not {source}: not replacing it")
        else:
            try:
                os.link(source, goal)
            except OSError:
                shutil.copyfile(source, goal)
        return {"generator": "import", "source": str(source), "source_bytes": source.stat().st_size,
                **count_goal(goal)}
    info = goalgen.generate(workload, t["ranks"], t["records"], str(goal), t["schema"], jobs,
                            str(plain) if plain else None)
    info["generator"] = "goalgen"
    return info


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--experiments", help="comma-separated subset")
    ap.add_argument("--traces-dir", type=Path)
    ap.add_argument("--jobs", type=int, default=min(8, bl.usable_cpus()))
    ap.add_argument("--keep-goal", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--min-free-gb", type=float, default=float(os.environ.get("BENCH_MIN_FREE_GB", 20)), help="refuse if less would remain on the real drive")
    a = ap.parse_args()

    cfg = bl.load_config(a.config)
    only = a.experiments.split(",") if a.experiments else None
    traces = grid.all_traces(cfg, only)
    directory = (a.traces_dir or bl.traces_dir()).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    os.environ["BENCH_TRACES"] = str(directory)
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {"traces": {}}
    check = cfg.get("check", {})
    identity_max = float(check.get("byte_identity_max_records", 1e6))

    order = sorted(traces.values(), key=lambda t: (t["records"], t["id"]))
    total = estimate_total(order, a.keep_goal)
    print(f"{len(order)} traces in {directory} (fs {bl.fs_type(directory)}), "
          f"rough upper bound {total / 1e9:.1f} GB while converting")
    if str(directory).startswith("/mnt/") and bl.machine_info().get("is_wsl"):
        print("WARNING: traces on a Windows drive under WSL are slow and distort cache effects; "
              "set BENCH_TRACES/BENCH_WORK to a Linux path.", file=sys.stderr)
    # What is not there yet, against the free space of the real drive.
    needed = set(grid.builds_needed(cfg, only))
    kinds_needed = ["legacy"] + (["sd"] if "master" in needed else []) + (["dsc"] if "dsc" in needed else []) \
        + (["final"] if "final" in needed else [])

    def missing(t):
        entry = manifest["traces"].get(t["id"])
        return not entry or entry.get("spec") != {k: t[k] for k in grid.TRACE_KEYS} \
            or entry.get("generator_version") != goalgen.VERSION \
            or not files_ok(entry, directory, t["needs_goal"] or a.keep_goal, kinds_needed)

    drive = real_drive(directory)
    pending = estimate_total([t for t in order if missing(t)], a.keep_goal)
    free = shutil.disk_usage(drive).free
    print(f"to generate: ~{pending / 1e9:.1f} GB (rough upper bound); free on {drive}: {free / 1e9:.1f} GB; "
          f"{a.min_free_gb:g} GB must remain")
    if a.dry_run:
        for t in order:
            print(f"  {t['id']:45s} ~{estimate_bytes(t) / 1e9:7.2f} GB  {','.join(t['experiments'])}")
        return
    if pending and free - pending < a.min_free_gb * 1e9:
        sys.exit(f"refusing: ~{pending / 1e9:.1f} GB to generate, {free / 1e9:.1f} GB free on {drive}, "
                 f"{a.min_free_gb:g} GB must remain (--min-free-gb)")

    builds = {n: bl.load_build_manifest(n) for n in ("base", "master", "dsc", "final") if n in needed}
    need_sd = "master" in needed
    if need_sd:  # only for the identity checks of master's files
        for optional in ("omp", "main"):
            try:
                builds[optional] = bl.load_build_manifest(optional)
            except SystemExit:
                pass
    kinds = ["legacy"] + (["sd"] if need_sd else [])
    logs = directory / "logs" / f"{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"  # one per run: none replaced
    logs.mkdir(parents=True, exist_ok=True)
    if manifest_path.exists():
        shutil.copyfile(manifest_path, logs / "manifest.before.json")
    failures = 0
    for t in order:
        tid = t["id"]
        entry = manifest["traces"].get(tid)
        spec = {k: t[k] for k in grid.TRACE_KEYS}
        if entry and entry.get("spec") == spec \
                and entry.get("generator_version") == goalgen.VERSION \
                and files_ok(entry, directory, False, kinds):
            entry["experiments"] = t["experiments"]
            add_dsc = "dsc" in builds and not all(files_ok_kind(entry, directory, k) for k in DSC_KINDS)
            add_final = "final" in builds and (not files_ok_kind(entry, directory, "final")
                                               or entry.get("final_commit") != builds["final"]["commit"])
            goal = directory / f"{tid}.goal"
            plain = directory / f"{tid}.plain.goal" if t["schema"] == "custom" else None
            add_goal = (t["needs_goal"] or a.keep_goal) and not files_ok(entry, directory, True, kinds)
            if not add_dsc and not add_final and not add_goal:
                print(f"= {tid} (up to date)")
                continue
            # Only another build's files are missing: regenerate the GOAL text if needed.
            wanted = (("GOAL", add_goal), ("dsc", add_dsc), ("final", add_final))
            print(f"+ {tid} ({' and '.join(n for n, m in wanted if m)} files)", flush=True)
            had = {p for p in (goal, plain) if p and p.exists()}
            had_goal = goal.exists() and (not plain or plain.exists())
            try:
                targets = [directory / f"{tid}.{k}.bin" for k in DSC_KINDS] + [directory / f"{tid}.dsc.schema.txt"] \
                    if add_dsc else []
                if add_final:
                    targets += [directory / f"{tid}.final.bin", directory / f"{tid}.final.schema.txt"]
                refuse_existing(targets + ([] if had_goal else [goal, plain]))
                if not had_goal:
                    generate_goal(t, goal, plain, a.jobs, builds)
                if add_dsc:
                    write_dsc_files(entry, t, goal, directory, logs, builds, t["records"] <= identity_max)
                    entry.pop("dsc_error", None)
                if add_final:
                    write_final_files(entry, t, goal, plain or goal, directory, logs, builds, t["records"] <= identity_max)
                    entry.pop("final_error", None)
            except Exception as e:
                entry["final_error" if add_final else "dsc_error"] = str(e)
                failures += 1
                print(f"! {tid} failed: {e}", file=sys.stderr)
            for kind, path in (("goal", goal), ("plain_goal", plain)):
                if not path or not path.exists():
                    continue
                if t["needs_goal"] or a.keep_goal:
                    entry["files"][kind] = {"name": path.name, "bytes": path.stat().st_size}
                elif path not in had and kind not in entry["files"]:  # only what this run has written
                    path.unlink()
            manifest["traces"][tid] = entry
            bl.write_json(manifest_path, manifest)
            continue
        free = shutil.disk_usage(drive).free
        if free - estimate_bytes(t) < a.min_free_gb * 1e9:
            print(f"! {tid}: needs ~{estimate_bytes(t) / 1e9:.1f} GB, {free / 1e9:.1f} GB free on {drive}, "
                  f"{a.min_free_gb:g} GB must remain: skipped")
            manifest["traces"][tid] = {"spec": spec, "status": "skipped_disk", "experiments": t["experiments"]}
            failures += 1
            continue
        print(f"+ {tid}", flush=True)
        goal = directory / f"{tid}.goal"
        plain = directory / f"{tid}.plain.goal" if t["schema"] == "custom" else None
        legacy, sd = directory / f"{tid}.legacy.bin", directory / f"{tid}.sd.bin"
        new = {"spec": spec, "experiments": t["experiments"], "status": "running", "files": {}, "times": {},
               "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "generator_version": goalgen.VERSION}
        had = {p for p in (goal, plain) if p and p.exists()}
        try:
            refuse_existing([p for p in directory.glob(glob.escape(tid) + ".*") if not p.name.endswith(".check.bin")])
            t0 = time.perf_counter()
            new["generation"] = generate_goal(t, goal, plain, a.jobs, builds)
            new["times"]["generate_s"] = time.perf_counter() - t0
            base_input = plain or goal
            toml = CUSTOM_TOML if t["schema"] == "custom" else NO_CUSTOM_TOML
            r = run_tool([builds["base"]["binaries"]["txt2bin"], "-i", base_input, "-o", legacy], logs, f"{tid}.base")
            new["times"]["txt2bin_base_legacy_s"] = r["wall_ns"] / 1e9
            if need_sd:
                r = run_tool([builds["master"]["binaries"]["txt2bin"], "-i", goal, "-o", sd, "--format", "self-describing",
                              "--custom-fields", toml, "--report-schema"], logs, f"{tid}.master-sd")
                new["times"]["txt2bin_master_sd_s"] = r["wall_ns"] / 1e9
                shutil.copyfile(logs / f"{tid}.master-sd.out", directory / f"{tid}.schema.txt")
            if need_sd and t["records"] <= identity_max:
                ident = {}
                tmp = check_file(directory, tid)
                # Legacy output is written from BASE's input (no custom fields), self-describing from the full GOAL.
                plain_fields = ["--custom-fields", NO_CUSTOM_TOML]
                checks = [("master-legacy", "master", ["--format", "legacy"] + plain_fields, legacy)]
                if "main" in builds and builds["main"]["binaries"].get("txt2bin"):
                    checks += [("main-sd-t4", "main", ["--format", "self-describing", "--custom-fields", toml,
                                                       "--threads", "4"], sd)]
                if "omp" in builds and builds["omp"]["binaries"].get("txt2bin"):
                    checks += [("omp-legacy-t4", "omp", ["--format", "legacy", "--threads", "4"] + plain_fields, legacy),
                               ("omp-sd-t4", "omp", ["--format", "self-describing", "--custom-fields", toml, "--threads", "4"], sd)]
                for label, build, extra, reference in checks:
                    src = goal if "self-describing" in extra else base_input
                    run_tool([builds[build]["binaries"]["txt2bin"], "-i", src, "-o", tmp] + extra, logs, f"{tid}.{label}")
                    ident[label] = {"reference": reference.name, "identical": tmp.read_bytes() == reference.read_bytes()}
                    tmp.unlink()
                new["byte_identity"] = ident
            for kind, path in (("legacy", legacy), ("sd", sd))[:len(kinds)]:
                new["files"][kind] = {"name": path.name, "bytes": path.stat().st_size, "sha256": bl.sha256_file(path)}
            if "dsc" in builds:
                write_dsc_files(new, t, goal, directory, logs, builds, t["records"] <= identity_max)
            if "final" in builds:
                write_final_files(new, t, goal, base_input, directory, logs, builds, t["records"] <= identity_max)
            header = bl.self_describing_header(sd) if need_sd else None
            if header:
                new["header_sha256"] = hashlib.sha256(header[0]).hexdigest()
                new["header_bytes"] = len(header[0])
                new["record_bits"] = header[1]
            keep = t["needs_goal"] or a.keep_goal
            for kind, path in (("goal", goal), ("plain_goal", plain)):
                if path and path.exists():
                    if keep:
                        new["files"][kind] = {"name": path.name, "bytes": path.stat().st_size}
                    else:
                        new["goal_bytes" if kind == "goal" else "plain_goal_bytes"] = path.stat().st_size
                        if path not in had:  # only what this run has written
                            path.unlink()
            new["status"] = "ok"
            os.sync()
            g = new.get("generation", {})
            print(f"  records={g.get('records')} edges={g.get('edges')} legacy={new['files']['legacy']['bytes'] / 1e6:.1f} MB "
                  + "".join(f"{k}={v['bytes'] / 1e6:.1f} MB " for k, v in new['files'].items() if k in ("sd", "final"))
                  + f"record_bits={new.get('record_bits') or new.get('final_layout', {}).get('record_bits')} "
                  f"identity={ {k: v['identical'] for k, v in new.get('byte_identity', {}).items()} }", flush=True)
        except Exception as e:  # keep going; the failure is recorded and reported
            new["status"] = "failed"
            new["error"] = str(e)
            failures += 1
            print(f"! {tid} failed: {e}", file=sys.stderr)
        if new["status"] == "failed" and entry and new["error"].startswith("not replacing"):
            continue
        manifest["traces"][tid] = new
        manifest["updated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        manifest["builds"] = {n: {"commit": b["commit"], "txt2bin": b["binaries"]["txt2bin"]} for n, b in builds.items()}
        bl.write_json(manifest_path, manifest)
    bl.write_json(manifest_path, manifest)
    print(f"manifest: {manifest_path} ({failures} failed/skipped)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
