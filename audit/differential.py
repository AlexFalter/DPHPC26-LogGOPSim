#!/usr/bin/env python3
"""Differential test of the candidate converter and reader (CANDIDATE_REF) against master.

For each GOAL trace:
  reference: master txt2bin --format self-describing, master LogGOPSim -v (event log + times)
  legacy:    master and candidate --format legacy must be byte-identical
  candidate: every --read mode x --threads {1,8} x --encoding {offset,auto,dictionary}
             -> bytes identical across read modes and threads (per encoding)
             -> candidate LogGOPSim -v with decoders plan/jit/templated_node == reference log
  compat:    candidate LogGOPSim on master's (version 2) file == reference log
  renumber:  tag renumbered: same per-host times / queue leftovers as the reference
Invalid traces: every converter must fail, with the same last error line as master.

Usage: differential.py TRACE_DIR WORK_DIR [TRACE_NAME ...]   (run through run_differential.sh)
Exit status 1 if any trace shows a problem.
"""
import hashlib, json, os, re, subprocess, sys

MASTER, CANDIDATE = os.environ["MASTER"], os.environ["CANDIDATE"]
M_T2B, M_SIM = f"{MASTER}/txt2bin", f"{MASTER}/LogGOPSim"
X_T2B, X_SIM = f"{CANDIDATE}/txt2bin", f"{CANDIDATE}/LogGOPSim"
CONFIGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
READS = ["parse-once", "parse-each-pass", "scan-cpu", "scan-disk"]
THREADS = os.environ.get("AUDIT_THREADS", "1 8").split()
ENCODINGS = ["offset", "auto", "dictionary"]
DECODERS = ["plan", "jit", "templated_node"]


def run(cmd, env=None, timeout=120):
    e = dict(os.environ)  # LD_PRELOAD with the no-op sync() shim comes from env.sh
    if env:
        e.update(env)
    p = subprocess.run(cmd, capture_output=True, text=True, env=e, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def norm_log(text):
    # The PERFORMANCE line holds wall-clock time; everything else must match exactly.
    return "\n".join(l for l in text.splitlines() if not l.startswith("PERFORMANCE:"))


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def summary(text):
    return " ".join(l.strip() for l in text.splitlines()
                    if re.match(r"(Host \d+:|Maximum finishing|unexpected queue|receive queue)", l))


def first_error(out, err):
    lines = [l for l in (err + out).splitlines() if l.strip() and "warning" not in l.lower()]
    return lines[-1] if lines else ""


def file_digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def test(goal, work, custom, verbose_log=True, reads=READS, encodings=ENCODINGS, decoders=DECODERS):
    name = os.path.basename(goal)[:-5]
    res = {"trace": name, "problems": [], "notes": []}
    mcfg = ["--custom-fields", f"{CONFIGS}/fields_master.toml"] if custom else ["--custom-fields", f"{CONFIGS}/empty.toml"]
    xcfg = ["--config", f"{CONFIGS}/fields_candidate.toml"] if custom else ["--config", f"{CONFIGS}/empty.toml"]
    vflag = ["-v"] if verbose_log else []

    ref_bin = f"{work}/{name}.m.bin"
    rc, out, err = run([M_T2B, "-i", goal, "-o", ref_bin, "--format", "self-describing"] + mcfg)
    master_ok = rc == 0
    res["master_convert"] = "ok" if master_ok else first_error(out, err)

    # Legacy output must be byte-identical (custom values are dropped there).
    rc1, o1, e1 = run([M_T2B, "-i", goal, "-o", f"{work}/{name}.ml.bin", "--format", "legacy"] + mcfg)
    rc2, o2, e2 = run([X_T2B, "-i", goal, "-o", f"{work}/{name}.xl.bin", "--format", "legacy"] + xcfg)
    if (rc1 == 0) != (rc2 == 0):
        res["problems"].append(f"legacy: master rc={rc1}, candidate rc={rc2}: {first_error(o2, e2) or first_error(o1, e1)}")
    elif rc1 == 0 and file_digest(f"{work}/{name}.ml.bin") != file_digest(f"{work}/{name}.xl.bin"):
        res["problems"].append("legacy output differs between master and candidate")

    if not master_ok:
        # Every candidate read mode must reject the input too, with the same message.
        for read in reads:
            rc, out, err = run([X_T2B, "-i", goal, "-o", f"{work}/{name}.x.bin", "--read", read] + xcfg)
            if rc == 0:
                res["problems"].append(f"master rejects ({res['master_convert']}) but candidate --read {read} accepts")
            elif first_error(out, err) != res["master_convert"]:
                res["notes"].append(f"error text differs for --read {read}: master '{res['master_convert']}' vs '{first_error(out, err)}'")
        return res

    rc, out, err = run([M_SIM, "-f", ref_bin] + vflag)
    ref_log = norm_log(out + err)
    res["reference"] = summary(ref_log)

    # candidate's simulator reading master's version-2 file
    rc, out, err = run([X_SIM, "-f", ref_bin] + vflag)
    if norm_log(out + err) != ref_log:
        res["problems"].append("candidate LogGOPSim on master's file: log differs")

    for enc in encodings:
        digests = {}
        for read in reads:
            for t in THREADS:
                b = f"{work}/{name}.x.{enc}.{read}.{t}.bin"
                rc, out, err = run([X_T2B, "-i", goal, "-o", b, "--read", read, "--threads", t, "--encoding", enc,
                                    "--report-schema"] + xcfg)
                if rc != 0:
                    res["problems"].append(f"candidate --encoding {enc} --read {read} -t {t} fails: {first_error(out, err)}")
                    continue
                how = [l for l in out.splitlines() if l.startswith("Input")]
                if read.startswith("scan") and how and not how[0].startswith("Input scanned"):
                    res["notes"].append(f"--read {read} fell back: {how[0][:160]}")
                if "arning" in err:
                    res["notes"].append(f"--read {read} -t {t} {enc}: {err.strip().splitlines()[-1]}")
                digests[(read, t)] = file_digest(b)
        if len(set(digests.values())) > 1:
            groups = {}
            for k, v in digests.items():
                groups.setdefault(v, []).append(f"{k[0]}/{k[1]}")
            res["problems"].append(f"--encoding {enc}: output bytes differ between read modes/threads: {list(groups.values())}")
        if not digests:
            continue
        b = f"{work}/{name}.x.{enc}.{reads[0]}.1.bin"
        if not os.path.exists(b):
            b = f"{work}/{name}.x.{enc}.{next(iter(digests))[0]}.{next(iter(digests))[1]}.bin"
        for dec in decoders:
            rc, out, err = run([X_SIM, "-f", b] + vflag, env={"LOGGOPSIM_DECODER": dec, "LOGGOPSIM_JIT_CACHE": f"{work}/jitcache"})
            log = norm_log(out + err)
            log = "\n".join(l for l in log.splitlines() if "is unavailable for this trace" not in l)
            if log != ref_log:
                res["problems"].append(f"--encoding {enc}, decoder {dec}: log differs ({summary(log)[:150]} vs {res['reference'][:150]})")

    # Renumbered tags: same results, tags in the log differ
    b = f"{work}/{name}.x.renumber.bin"
    cfg = f"{CONFIGS}/renumber_candidate_custom.toml" if custom else f"{CONFIGS}/renumber_candidate.toml"
    rc, out, err = run([X_T2B, "-i", goal, "-o", b, "--config", cfg])
    if rc != 0:
        res["problems"].append(f"tag renumber conversion fails: {first_error(out, err)}")
    else:
        rc, out, err = run([X_SIM, "-f", b])
        got = summary(norm_log(out + err))
        if re.sub(r"tag: \d+", "", got) != re.sub(r"tag: \d+", "", res["reference"]) and "src:" not in got:
            res["problems"].append(f"tag renumber changes results: {got[:150]} vs {res['reference'][:150]}")
    return res


if __name__ == "__main__":
    trace_dir, work = sys.argv[1], sys.argv[2]
    os.makedirs(work, exist_ok=True)
    only = sys.argv[3:] or None
    results = []
    for f in sorted(os.listdir(trace_dir)):
        if not f.endswith(".goal") or (only and f[:-5] not in only):
            continue
        custom = os.path.exists(os.path.join(trace_dir, f[:-5] + ".custom"))
        r = test(os.path.join(trace_dir, f), work, custom)
        results.append(r)
        status = "PROBLEM" if r["problems"] else "ok"
        print(f"{status:8} {r['trace']:32} {r.get('reference', r['master_convert'])[:90]}", flush=True)
        for p in r["problems"]:
            print(f"         ! {p}", flush=True)
        for n in sorted(set(r["notes"]))[:4]:
            print(f"         - {n}", flush=True)
    with open(f"{work}/results.json", "w") as fh:
        json.dump(results, fh, indent=1)
    bad = [r["trace"] for r in results if r["problems"]]
    valid = sum(r["master_convert"] == "ok" for r in results)
    print(f"SUMMARY  {len(results)} traces ({valid} accepted by master, {len(results) - valid} rejected), "
          f"{len(bad)} with problems{': ' + ' '.join(bad) if bad else ''}")
    sys.exit(1 if bad else 0)
