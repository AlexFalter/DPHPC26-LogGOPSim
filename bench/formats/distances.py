#!/usr/bin/env python3
"""How small would the dependency lists be if they held distances instead of indices?

usage: distances.py [TRACE_ID ...] [--config bench/configs/dsc.json] [--files NAME=LEGACY,V4] [--out DIR]

Version 4 stores each dependency as the index of the dependent operation in w = max(1, bitlen(N - 1)) bits, N being
the operations of the rank. Here each is a distance (index of the dependent minus index of the operation whose list
it is in) minus the smallest distance of the rank, in as many bits as the largest of these needs. Every entry still
has a fixed width within its rank, so a list can be read in place as now, with one addition. A rank whose indices
take less stays as it is. The base and the width of each rank are counted with 5 bytes. This is a computation, no
such file is written.

Reads only the legacy files (which size_breakdown.read_legacy checks). Writes distances.csv into a new campaign
directory under --out: per trace the ranks, operations and dependencies, index_bytes (equal to v4_dependencies of
breakdown.csv), distance_bytes with the 5 bytes per rank, and ranks_with_distances. Needs numpy.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import size_breakdown as sb  # noqa: E402
from size_breakdown import bl  # noqa: E402

RANK_BYTES = 5


def list_owners(records, edges):
    """For every entry of a rank's dependency lists, the operation whose list it is in."""
    owner = np.full(edges, -1, dtype=np.int64)
    for count_field, start_field in (("nDep", "depIx"), ("nSDep", "sDepIx")):
        count = records[count_field].astype(np.int64)
        total = int(count.sum())
        position = np.repeat(records[start_field].astype(np.int64) - (np.cumsum(count) - count), count) + np.arange(total)
        owner[position] = np.repeat(np.arange(len(records)), count)
    if edges and owner.min() < 0:
        raise SystemExit("a dependency entry belongs to no operation")
    return owner


def distances(name, path):
    counts, nodes_at = sb.read_legacy(path)
    data = np.memmap(path, dtype=np.uint8, mode="r")
    row = {"trace": name, "ranks": len(counts), "operations": 0, "dependencies": 0, "index_bytes": 0,
           "distance_bytes": RANK_BYTES * len(counts), "ranks_with_distances": 0}
    for (n, edges, _), first in zip(counts, nodes_at):
        row["operations"] += n
        row["dependencies"] += edges
        if not edges:
            continue
        end = first + 39 * n
        distance = data[end:end + 4 * edges].view("<u4").astype(np.int64) \
            - list_owners(data[first:end].view(sb.LEGACY_RECORD), edges)
        index_bytes = (edges * max(1, (n - 1).bit_length()) + 7) // 8
        width = int(distance.max() - distance.min()).bit_length()  # 0 if all are the same
        own_bytes = (edges * width + 7) // 8
        row["index_bytes"] += index_bytes
        row["distance_bytes"] += min(index_bytes, own_bytes)
        row["ranks_with_distances"] += own_bytes < index_bytes
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sb.add_input_arguments(ap)
    a = ap.parse_args()
    inputs, excluded = sb.select_inputs(a)
    rows = []
    for item in inputs:
        rows.append(distances(item["name"], item["legacy"]))
        print(rows[-1], flush=True)
    out = bl.new_campaign_dir(a.out or bl.results_dir(), "distances")
    sb.write_csv(out / "distances.csv", rows)
    (out / "inputs.json").write_text(json.dumps({"argv": sys.argv, "excluded": excluded}, indent=2) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
