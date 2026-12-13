#!/usr/bin/env python3
"""Rewrites a GOAL trace's message tags to their rank among the trace's distinct tags (0, 1, 2, ...).

usage: renumber_tags.py INPUT.goal OUTPUT.goal [--report REPORT.json]

Why: most of ATLAHS's AI traces (llama, moe, mmada, vllm, dlrm) carry tags up to ~2.5e12, built
by the NCCL goal generator from communicator, channel and sequence ids. LogGOPSim's tags are 32-bit:
upstream txt2bin truncates them silently (uint32_t assignment), master's and
feature/disk-scan-conversion's txt2bin reject them ("Legacy tag exceeds uint32_t"). LogGOPSim only
compares tags for equality when matching a receive to a send, so an order-preserving renumbering
gives the same matching and the same simulation; it is what the branch's "renumber" encoding stores.
Wildcard tags (any non-numeric token) are left as they are.

The report records the distinct tag count, the largest tag, and whether upstream's truncation
(tag mod 2^32) would merge distinct tags, i.e. whether BASE simulates a different trace.
"""
import argparse
import json
import re
import sys

TAG = re.compile(rb"(\btag\s+)(\d+)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--report")
    a = ap.parse_args()

    tags = set()
    with open(a.input, "rb") as f:
        for line in f:
            if b"tag" in line:
                for m in TAG.finditer(line):
                    tags.add(int(m.group(2)))
    order = sorted(tags)
    index = {t: i for i, t in enumerate(order)}
    truncated = {t & 0xFFFFFFFF for t in order}
    report = {"input": a.input, "output": a.output, "distinct_tags": len(order),
              "max_tag": order[-1] if order else None, "tags_over_32_bits": sum(t > 0xFFFFFFFF for t in order),
              "distinct_after_uint32_truncation": len(truncated),
              "truncation_merges_tags": len(truncated) != len(order)}

    def sub(m):
        return m.group(1) + str(index[int(m.group(2))]).encode()

    with open(a.input, "rb") as f, open(a.output, "wb") as out:
        for line in f:
            out.write(TAG.sub(sub, line) if b"tag" in line else line)
    text = json.dumps(report, indent=2)
    if a.report:
        with open(a.report, "w") as r:
            r.write(text + "\n")
    print(text, file=sys.stderr)


if __name__ == "__main__":
    main()
