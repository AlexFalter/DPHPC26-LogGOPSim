#!/usr/bin/env python3
"""Two ranks of 240,000 operations each (80,000 send-recv-calc triples) and an empty third rank.
Ranks of more than 32,768 nodes make the writing pass split them into node ranges; the trace also
has far-reaching dependencies, mixed sizes, wildcards and three CPUs. About 22 MB of text."""
import random
import sys

rng = random.Random(7)
N = 80000
lines = ["num_ranks 3"]
for r in (0, 1):
    peer = 1 - r
    lines.append(f"rank {r} {{")
    for i in range(N):
        size = rng.choice([1, 8, 64, 1024, 65535, 65536, 2 ** rng.randint(0, 20), rng.randint(1, 10 ** 6)])
        tag = i % 1000
        cpu = rng.randint(0, 2)
        lines.append(f"s{i}: send {size}b to {peer} tag {tag} cpu {cpu}")
        lines.append(f"r{i}: recv {size}b from {peer} tag {tag}" if rng.random() < 0.9 else f"r{i}: recv {size}b from -1 tag -1")
        lines.append(f"c{i}: calc {rng.randint(0, 5000)} cpu {cpu}")
        if i:
            lines.append(f"s{i} requires r{i-1}")
            lines.append(f"c{i} requires s{i}")
        if i > 40000 and rng.random() < 0.01:
            lines.append(f"c{i} requires c{rng.randint(0, i - 1)}")
        if rng.random() < 0.01:
            lines.append(f"c{i} irequires r{i}")
    lines.append("}")
lines.append("rank 2 {\n}")
with open(sys.argv[1], "w") as f:
    f.write("\n".join(lines) + "\n")
