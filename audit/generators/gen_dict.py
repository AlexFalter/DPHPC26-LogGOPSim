#!/usr/bin/env python3
# Many distinct sizes spread over a huge range: a dictionary saves bits, but collecting its values
# needs a few hundred KB, near the per-thread share of a small --memory-limit.
import random, sys
rng = random.Random(3)
N = 150000
values = [rng.randrange(1, 2**50) * 4096 for _ in range(40000)]
out = ["num_ranks 2"]
for r in (0, 1):
    out.append(f"rank {r} {{")
    for i in range(N):
        out.append(f"c{i}: calc {values[(i * 7 + r) % len(values)]}")
        if i:
            out.append(f"c{i} requires c{i-1}")
    out.append("}")
open(sys.argv[1], "w").write("\n".join(out) + "\n")
