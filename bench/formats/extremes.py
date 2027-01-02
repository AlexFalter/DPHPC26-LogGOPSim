#!/usr/bin/env python3
"""Largest rank, largest numbers of prerequisites and sends to the own rank of every trace.

usage: extremes.py [TRACE_ID ...] [--config bench/configs/dsc.json] [--files NAME=LEGACY,V4] [--out DIR]

Reads only the legacy files (which size_breakdown.read_legacy checks). Writes extremes.csv into a new campaign
directory under --out: per trace the operations, the operations of its largest rank, how many operations have
at most 7 and how many have over 1,023 prerequisites, the largest number of prerequisites, and the sends whose
destination is their own rank. Needs numpy.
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

SEND = 1  # OperationType::Send in src/format/FieldIdentity.hpp


def extremes(name, path):
    counts, nodes_at = sb.read_legacy(path)
    data = np.memmap(path, dtype=np.uint8, mode="r")
    row = {"trace": name, "operations": 0, "operations_in_largest_rank": max(n for n, _, _ in counts),
           "prerequisites_at_most_7": 0, "prerequisites_over_1023": 0, "prerequisites_largest": 0, "sends_to_self": 0}
    for rank, ((n, _, _), first) in enumerate(zip(counts, nodes_at)):
        records = data[first:first + 39 * n].view(sb.LEGACY_RECORD)
        prerequisites = records["depcnt"].copy()
        row["operations"] += n
        row["prerequisites_at_most_7"] += int((prerequisites <= 7).sum())
        row["prerequisites_over_1023"] += int((prerequisites > 1023).sum())
        row["prerequisites_largest"] = max(row["prerequisites_largest"], int(prerequisites.max(initial=0)))
        row["sends_to_self"] += int(((records["type"] == SEND) & (records["peer"] == rank)).sum())
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sb.add_input_arguments(ap)
    a = ap.parse_args()
    inputs, excluded = sb.select_inputs(a)
    rows = []
    for item in inputs:
        rows.append(extremes(item["name"], item["legacy"]))
        print(rows[-1], flush=True)
    out = bl.new_campaign_dir(a.out or bl.results_dir(), "extremes")
    sb.write_csv(out / "extremes.csv", rows)
    (out / "inputs.json").write_text(json.dumps({"argv": sys.argv, "excluded": excluded}, indent=2) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
