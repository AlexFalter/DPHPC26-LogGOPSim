#!/usr/bin/env python3
"""How parallel is a GOAL schedule's dependency graph?

    graph_width.py TRACE.goal [...]

For deciding whether a level-by-level GPU pass over the graph (critical path, latency sweeps) can
pay: the longest chain of operations (depth), counting dependencies inside ranks and send ->
receive edges, the mean width (operations / depth), and how many operations sit in wide levels.
The graph has no resource limits: LogGOPSim also serialises operations on each CPU and NIC, so its
schedules are longer than this bound. Python, about 1 GB of memory per 1e6 operations.
"""
import collections
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "atlahs"))
from check_goal import read  # noqa: E402


def levels(path):
    """Number of operations per level; an operation's level is its longest chain of predecessors."""
    ranks = read(path)
    base, total = {}, 0
    for r in sorted(ranks):
        base[r] = total
        total += len(ranks[r]["ops"])
    succ = [[] for _ in range(2 * total)]  # events: 2i = start, 2i+1 = end of operation i
    indeg = [0] * (2 * total)

    def edge(u, v):
        succ[u].append(v)
        indeg[v] += 1

    sends = collections.defaultdict(collections.deque)
    for r, R in sorted(ranks.items()):
        for i, (kind, peer, tag, _) in enumerate(R["ops"]):
            edge(2 * (base[r] + i), 2 * (base[r] + i) + 1)
            if kind == "send":
                sends[(r, peer, tag)].append(base[r] + i)
        for a, b, start_only in R["deps"]:
            ia, ib = base[r] + R["label"][a], base[r] + R["label"][b]
            edge(2 * ib if start_only else 2 * ib + 1, 2 * ia)
    for r, R in sorted(ranks.items()):
        for i, (kind, peer, tag, _) in enumerate(R["ops"]):
            if kind == "recv":
                edge(2 * sends[(peer, r, tag)].popleft(), 2 * (base[r] + i) + 1)
    del ranks
    level = [0] * (2 * total)  # chain length in operations; start -> end adds one
    ready = [v for v in range(2 * total) if indeg[v] == 0]
    done = 0
    while ready:
        u = ready.pop()
        done += 1
        for v in succ[u]:
            here = level[u] + (1 if v == u + 1 and u % 2 == 0 else 0)
            level[v] = max(level[v], here)
            indeg[v] -= 1
            if indeg[v] == 0:
                ready.append(v)
    if done < 2 * total:
        raise SystemExit(f"{path}: the schedule has a cycle")
    return collections.Counter(level[2 * i] for i in range(total)), total


def main():
    print("| trace | operations | depth | mean width | median level | widest level | operations in levels >= 1,000 wide |")
    print("|---|---|---|---|---|---|---|")
    for path in sys.argv[1:]:
        width, total = levels(path)
        sizes = sorted(width.values())
        wide = sum(s for s in sizes if s >= 1000)
        print(f"| {pathlib.Path(path).name.split('-inferred')[0]} | {total:,} | {len(sizes):,} | {total / len(sizes):,.0f} | "
              f"{sizes[len(sizes) // 2]:,} | {sizes[-1]:,} | {100 * wide / total:.0f}% |", flush=True)


if __name__ == "__main__":
    main()
