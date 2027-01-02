#!/usr/bin/env python3
"""Where do the simulator's instructions go? Counts them with valgrind's callgrind: deterministic, not timed.

usage: count_instructions.py --builds base,final,final-noall --traces ID[,ID...] --out DIR [--valgrind PATH]

Runs LogGOPSim of each build (BENCH_WORK/build) on the legacy file of each trace (BENCH_TRACES) and adds up
the instructions by group: memory allocation (malloc, free, operator new/delete and what they call inside
libc), the rest of libc and libstdc++, and the simulator's own code. Writes DIR/counts.jsonl and, per run,
callgrind's output. DIR must not exist. valgrind needs no root: apt-get download valgrind; dpkg -x ... DIR;
VALGRIND_LIB=DIR/usr/libexec/valgrind.
"""
import argparse, collections, json, os, re, subprocess, sys
from pathlib import Path

ALLOC = re.compile(r"^(malloc|free|calloc|realloc|cfree|_int_malloc|_int_free|malloc_consolidate|unlink_chunk|"
                   r"operator (new|delete)|__libc_(malloc|free))")


def names(text, table):
    """callgrind's compressed names: '(id) name' defines, '(id)' refers."""
    m = re.match(r"\((\d+)\)(?: (.*))?$", text)
    if not m:
        return text
    if m.group(2):
        table[m.group(1)] = m.group(2)
    return table.get(m.group(1), text)


def parse(path):
    """Self cost by (object, function), and the callers of every function."""
    objects, functions = {}, {}
    cost, callers = collections.Counter(), collections.defaultdict(collections.Counter)
    ob = fn = cob = cfn = None
    skip = False
    for line in open(path, errors="replace"):
        line = line.rstrip("\n")
        if line.startswith("ob="):
            ob = names(line[3:], objects)
        elif line.startswith("fn="):
            fn = names(line[3:], functions); cob = None
        elif line.startswith("cob="):
            cob = names(line[4:], objects)
        elif line.startswith("cfn="):
            cfn = names(line[4:], functions)
        elif line.startswith("calls="):
            callers[(cob or ob, cfn)][(ob, fn)] += int(line[6:].split()[0]); cob = None; skip = True
        elif line[:1] in "0123456789+-*":
            if skip:  # the inclusive cost of the call above
                skip = False
            elif len(p := line.split()) >= 2 and fn is not None:
                cost[(ob, fn)] += int(p[1])
    return cost, callers


def group(cost, callers):
    alloc = {k for k in cost if ALLOC.match(k[1])}
    # libc's internal functions have no names here: an unnamed one called only by the allocator belongs to it
    while True:
        more = {k for k in cost if k not in alloc and k[1].startswith("0x") and callers.get(k)
                and all(c in alloc or c == k for c in callers[k])}
        if not more:
            break
        alloc |= more
    out = collections.Counter()
    for k, n in cost.items():
        lib = re.search(r"/(libc|libstdc\+\+|ld-linux|libm|libgcc)[^/]*$", k[0] or "")
        out["allocation" if k in alloc else "libraries" if lib else "simulator"] += n
    calls = sum(n for k, cs in callers.items() if k[1] == "malloc" for n in cs.values())
    return out, calls


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--builds", required=True); ap.add_argument("--traces", required=True)
    ap.add_argument("--out", type=Path, required=True); ap.add_argument("--valgrind", default="valgrind")
    a = ap.parse_args()
    work = Path(os.environ.get("BENCH_WORK", Path.home() / "lgs-bench"))
    traces = Path(os.environ.get("BENCH_TRACES", work / "traces"))
    a.out.mkdir(parents=True)
    version = subprocess.run([a.valgrind, "--version"], capture_output=True, text=True, check=True).stdout.strip()
    with open(a.out / "counts.jsonl", "x") as log:
        for t in a.traces.split(","):
            for b in a.builds.split(","):
                exe = next(p for p in (work / "build" / b).rglob("LogGOPSim") if p.is_file())
                raw = a.out / f"{t}.{b}.callgrind"
                cmd = [a.valgrind, "--tool=callgrind", f"--callgrind-out-file={raw}", str(exe), "-f", str(traces / f"{t}.legacy.bin")]
                r = subprocess.run(cmd, capture_output=True, text=True)
                if r.returncode or "queue on host" in r.stdout + r.stderr:
                    sys.exit(f"{b} on {t}: exit {r.returncode}\n{r.stderr[-1000:]}")
                total = int(re.search(r"Collected : (\d+)", r.stderr).group(1))
                cost, callers = parse(raw)
                groups, mallocs = group(cost, callers)
                assert sum(groups.values()) == total, (sum(groups.values()), total)
                commit = json.loads((work / "build" / b / "bench-build.json").read_text())["commit"]
                rec = {"trace": t, "build": b, "commit": commit, "instructions": total, **groups, "malloc_calls": mallocs,
                       "valgrind": version}
                log.write(json.dumps(rec) + "\n"); log.flush()
                print(f"{t:45s} {b:12s} {total / 1e6:10.1f} M  " + "  ".join(f"{g} {n / total:6.1%}" for g, n in sorted(groups.items()))
                      + f"  malloc calls {mallocs}", flush=True)


if __name__ == "__main__":
    main()
