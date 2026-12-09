#!/usr/bin/env python3
"""Rewrites a GOAL schedule's field values for benchmark scenarios; the graph stays the same.

usage: vary_fields.py MODE INPUT OUTPUT

  wide    random sizes up to 2^40, tags up to 2^31 and CPUs and NICs up to 255, so that no
          field is constant and several are wide enough to cross 64-bit word boundaries
  sparse  few distinct but widely spread values, as in recorded MPI traces: sizes from 16
          powers of two up to 2^40, tags from 8 random values up to 2^31 and CPUs and NICs
          from {0, 255}, which dictionaries store in 4, 3, 1 and 1 bits
  atlahs  ATLAHS message identities (the eight fields of tests/data/atlahs_fields.toml)
          with tag 0, read by the ATLAHS adapter

The values are random but fixed (seeded), so every build generates the same trace.
"""

import random
import re
import sys


def wide(line, rng):
    line = re.sub(r"\b\d+b\b", lambda _: f"{rng.randint(1, 1 << 40)}b", line)
    line = re.sub(r"\btag \d+", lambda _: f"tag {rng.randint(0, 1 << 31)}", line)
    return line + f" cpu {rng.randint(0, 255)} nic {rng.randint(0, 255)}"


SPARSE_SIZES = [1 << (40 * index // 15) for index in range(16)]
SPARSE_TAGS = random.Random(20261207).sample(range(1 << 31), 8)


def sparse(line, rng):
    line = re.sub(r"\b\d+b\b", lambda _: f"{rng.choice(SPARSE_SIZES)}b", line)
    line = re.sub(r"\btag \d+", lambda _: f"tag {rng.choice(SPARSE_TAGS)}", line)
    return line + f" cpu {rng.choice([0, 255])} nic {rng.choice([0, 255])}"


def atlahs(line, rng):
    line = re.sub(r"\btag \d+", "tag 0", line)
    return (line + f" gpu_id {rng.randint(0, 3)} peer_gpu_id {rng.randint(0, 3)} stream_id {rng.randint(0, 7)}"
            f" communicator_id {rng.randint(0, 1 << 48)} channel_id {rng.randint(0, 31)}"
            f" sequence_id {rng.randint(0, 1 << 40)} message_kind {rng.randint(0, 5)}"
            f" chunk_id {rng.randint(0, (1 << 64) - 1)}")


def main():
    modes = {"wide": wide, "sparse": sparse, "atlahs": atlahs}
    if len(sys.argv) != 4 or sys.argv[1] not in modes:
        sys.exit(__doc__)
    mode, source, target = sys.argv[1:]
    vary = modes[mode]
    rng = random.Random(20261106)
    with open(source) as input, open(target, "w") as output:
        for line in input:
            line = line.rstrip("\n")
            if re.match(r"\s*l\d+:", line):
                line = vary(line, rng)
            output.write(line + "\n")


if __name__ == "__main__":
    main()
