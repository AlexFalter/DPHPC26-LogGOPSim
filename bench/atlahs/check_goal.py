#!/usr/bin/env python3
"""Can a GOAL schedule run to completion at all? Checks a GOAL text file for:

1. dependency cycles inside a rank ("requires"/"irequires" only, no communication), and prints
   the shortest cycle through one stuck operation;
2. messages that cannot match: per (source, destination, tag), the number of sends and receives
   (LogGOPSim matches in posting order by source and tag; wildcards are not handled here);
3. if both are clean, cycles through communication: a receive ends after its matching send
   starts (eager), so a wait cycle across ranks shows up as a cycle in that graph.

Usage: check_goal.py TRACE.goal [--max-examples N]
Exit status 0 if the schedule can complete, 1 if not. Needs ~1.3 KB of memory per operation in
CPython (vllm_8, 2.3M operations: ~3 GB, ~20 s).

Events: start and end of each operation; end >= start; "a requires b": start(a) >= end(b);
"a irequires b": start(a) >= start(b).
"""
import argparse
import collections
import re
import sys

OP = re.compile(r'^\s*(\S+):\s*(send|recv|calc)\b(.*)$')
DEP = re.compile(r'^\s*(\S+)\s+(i?requires)\s+(\S+)\s*$')
RANK = re.compile(r'^\s*rank\s+(\d+)')
PEER = re.compile(r'\b(?:to|from)\s+(\d+)')
TAG = re.compile(r'\btag\s+(\d+)')


def read(path):
    ranks = {}
    rank = None
    for line in open(path, encoding="utf-8", errors="replace"):
        m = OP.match(line)
        if m:
            R = ranks[rank]
            label, kind, rest = m.groups()
            if label in R["label"]:
                raise SystemExit(f"rank {rank}: label {label} defined twice")
            peer = tag = None
            if kind != "calc":
                p = PEER.search(rest)
                t = TAG.search(rest)
                peer = int(p.group(1)) if p else None
                tag = int(t.group(1)) if t else 0
            R["label"][label] = len(R["ops"])
            R["ops"].append((kind, peer, tag, line.strip()))
            continue
        m = DEP.match(line)
        if m:
            ranks[rank]["deps"].append((m.group(1), m.group(3), m.group(2) == "irequires"))
            continue
        m = RANK.match(line)
        if m:
            rank = int(m.group(1))
            ranks[rank] = {"label": {}, "ops": [], "deps": []}
    return ranks


def order(n_events, succ, indeg):
    """Kahn's algorithm; returns the number of events that can be ordered (indeg is consumed)."""
    ready = [v for v in range(n_events) if indeg[v] == 0]
    done = 0
    while ready:
        u = ready.pop()
        done += 1
        for v in succ[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                ready.append(v)
    return done


def shortest_cycle(succ, pred, indeg):
    """A shortest cycle through some event left unordered by order() (all have indeg > 0)."""
    v = next(x for x in range(len(indeg)) if indeg[x] > 0)
    seen = set()
    while v not in seen:  # walk back inside the stuck set until an event repeats: v is on a cycle
        seen.add(v)
        v = next(u for u in pred[v] if indeg[u] > 0)
    parent = {v: None}
    queue = collections.deque([v])
    last = None
    while queue and last is None:
        u = queue.popleft()
        for w in succ[u]:
            if indeg[w] == 0:
                continue
            if w == v:
                last = u
                break
            if w not in parent:
                parent[w] = u
                queue.append(w)
    cycle = []
    while last is not None:
        cycle.append(last)
        last = parent[last]
    return cycle[::-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("trace")
    ap.add_argument("--max-examples", type=int, default=5)
    args = ap.parse_args()
    ranks = read(args.trace)
    ok = True

    print(f"{args.trace}: {len(ranks)} ranks, {sum(len(R['ops']) for R in ranks.values()):,} operations")
    # 1. cycles inside each rank
    for r, R in sorted(ranks.items()):
        n = len(R["ops"])
        succ = [[] for _ in range(2 * n)]
        pred = [[] for _ in range(2 * n)]
        indeg = [0] * (2 * n)

        def edge(u, v):
            succ[u].append(v)
            pred[v].append(u)
            indeg[v] += 1

        for i in range(n):
            edge(2 * i, 2 * i + 1)
        for a, b, start_only in R["deps"]:
            if a not in R["label"] or b not in R["label"]:
                print(f"rank {r}: dependency on an undefined label: {a} -> {b}")
                ok = False
                continue
            ia, ib = R["label"][a], R["label"][b]
            edge(2 * ib if start_only else 2 * ib + 1, 2 * ia)
        done = order(2 * n, succ, indeg)
        if done < 2 * n:
            ok = False
            cycle = shortest_cycle(succ, pred, indeg)
            ops = [x // 2 for x in cycle if x % 2 == 0]
            print(f"rank {r}: DEPENDENCY CYCLE inside the rank; {2 * n - done:,} of {2 * n:,} events "
                  f"cannot run. Shortest cycle through one of them, {len(ops)} operations:")
            for i in ops:
                print("    " + R["ops"][i][3])
        R["succ"] = None

    # 2. matching
    sends = collections.Counter()
    recvs = collections.Counter()
    for r, R in ranks.items():
        for kind, peer, tag, _ in R["ops"]:
            if kind == "send":
                sends[(r, peer, tag)] += 1
            elif kind == "recv":
                recvs[(peer, r, tag)] += 1
    unmatched_recv = {k: recvs[k] - sends[k] for k in recvs if recvs[k] > sends[k]}
    unmatched_send = {k: sends[k] - recvs[k] for k in sends if sends[k] > recvs[k]}
    if unmatched_recv or unmatched_send:
        ok = False
        print(f"UNMATCHED: {sum(unmatched_recv.values()):,} receives without a send, "
              f"{sum(unmatched_send.values()):,} sends without a receive (by source, destination, tag)")
        for k, c in sorted(unmatched_recv.items())[: args.max_examples]:
            print(f"    recv on {k[1]} from {k[0]} tag {k[2]}: {c} more receives than sends")
        for k, c in sorted(unmatched_send.items())[: args.max_examples]:
            print(f"    send from {k[0]} to {k[1]} tag {k[2]}: {c} more sends than receives")

    # 3. cycles through communication, only if the parts above are clean
    if ok:
        base = {}
        total = 0
        for r in sorted(ranks):
            base[r] = total
            total += len(ranks[r]["ops"])
        succ = [[] for _ in range(2 * total)]
        indeg = [0] * (2 * total)

        def edge(u, v):
            succ[u].append(v)
            indeg[v] += 1

        queues = collections.defaultdict(collections.deque)
        for r, R in sorted(ranks.items()):
            for i, (kind, peer, tag, _) in enumerate(R["ops"]):
                g = base[r] + i
                edge(2 * g, 2 * g + 1)
                if kind == "send":
                    queues[(r, peer, tag)].append(g)
            for a, b, start_only in R["deps"]:
                ia, ib = base[r] + R["label"][a], base[r] + R["label"][b]
                edge(2 * ib if start_only else 2 * ib + 1, 2 * ia)
        for r, R in sorted(ranks.items()):
            for i, (kind, peer, tag, _) in enumerate(R["ops"]):
                if kind == "recv":
                    edge(2 * queues[(peer, r, tag)].popleft(), 2 * (base[r] + i) + 1)
        done = order(2 * total, succ, indeg)
        if done < 2 * total:
            ok = False
            print(f"WAIT CYCLE through communication: {2 * total - done:,} of {2 * total:,} events cannot run")

    print("schedule can complete" if ok else "schedule CANNOT complete")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
