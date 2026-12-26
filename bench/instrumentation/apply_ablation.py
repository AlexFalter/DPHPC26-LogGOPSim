#!/usr/bin/env python3
"""Switches single simulator changes off in a worktree of the final code (never in the baseline), so
that their effect on the simulation time can be measured (builds final-no*, bench/configs/ablation.json).

usage: apply_ablation.py WORKTREE --off heap|grouping|prefetch [...] [--check]

Like apply_phase_timing.py, it replaces fixed anchors: every anchor must match exactly once, otherwise
nothing is written and the script fails, so a branch whose code moved is noticed instead of being
measured with the change still on. --check verifies the anchors without writing. A stamp file
WORKTREE/.bench-ablation.json records what was applied; a stamped worktree is refused. It can be
applied before or after apply_phase_timing.py.

heap      ActiveQueue.hpp: std::priority_queue (binary heap, std::vector storage) instead of the radix
          heap, in the same order (time, then insertion stamp ts) and with the same interface.
grouping  LogGOPSim.cpp: group_waiting = false, so every operation that finds its CPU or NIC busy goes
          back into the active queue by itself.
prefetch  LogGOPSim.cpp: no schedule.prefetch_node call after the pop. The whole "if" is removed,
          including aq.top(): top() of the radix heap does work of its own (it refills the current
          bucket), so with the radix heap the look at the next event is part of this change.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

MAIN = "src/simulators/loggopsim/LogGOPSim.cpp"
QUEUE = "src/simulators/loggopsim/ActiveQueue.hpp"
RADIX = "src/simulators/utils/RadixActiveQueue.hpp"
STAMP = ".bench-ablation.json"

# change -> (file, old, new) exact replacements. old == new: the text is only required to be there.
EDITS = {
    "heap": [
        (QUEUE,
         '#include "simulators/utils/RadixActiveQueue.hpp"\n'
         "\n"
         "// LogGOPSim's active queue, ordered by (time, ts); see RadixActiveQueue. The insertion stamp ts\n"
         "// exists only under STRICT_ORDER, which LogGOPSim.cpp always defines.\n"
         "using ActiveQueue = RadixActiveQueue<graph_node_properties>;\n",
         "#include <queue>\n"
         "#include <tuple>\n"
         "#include <vector>\n"
         "\n"
         "// Ablation (bench/instrumentation/apply_ablation.py): a binary heap in the radix heap's order.\n"
         "struct LaterOperation {\n"
         "    bool operator()(const graph_node_properties& a, const graph_node_properties& b) const {\n"
         "        return std::tie(a.time, a.ts) > std::tie(b.time, b.ts);\n"
         "    }\n"
         "};\n"
         "using ActiveQueue = std::priority_queue<graph_node_properties, std::vector<graph_node_properties>, LaterOperation>;\n"),
        # The order that the binary heap has to reproduce.
        (RADIX, "return (Key{operation.time} << 64) | operation.ts;", "return (Key{operation.time} << 64) | operation.ts;"),
    ],
    "grouping": [
        (MAIN,
         "  const bool group_waiting = !print && !args_info.progress_given &&\n"
         '                             strcmp(args_info.network_type_arg, "simple") != 0;\n',
         "  const bool group_waiting = false; // ablation (bench/instrumentation/apply_ablation.py)\n"),
    ],
    "prefetch": [
        (MAIN,
         "    // Start loading the next event's trace record while this event is processed. A message is\n"
         "    // queued at its receiver but carries the sender's node, so its record is in the sender's rank.\n"
         "    if(!aq.empty()) {\n"
         "      const graph_node_properties& next = aq.top();\n"
         "      schedule.prefetch_node(next.type == OP_MSG ? next.target : next.host, next.node_index);\n"
         "    }\n",
         "    // ablation (bench/instrumentation/apply_ablation.py): no prefetch of the next event's record\n"),
    ],
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("worktree", type=Path)
    ap.add_argument("--off", nargs="+", required=True, choices=sorted(EDITS))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    tree = a.worktree.resolve()
    off = sorted(set(a.off))
    if (tree / STAMP).exists():
        sys.exit(f"ablation NOT applied: {tree} already has {STAMP} (reset the worktree first)")
    texts, errors, crlf, changed = {}, [], set(), set()  # line endings are preserved per file
    for file, old, new in (edit for change in off for edit in EDITS[change]):
        path = tree / file
        if file not in texts:
            if not path.exists():
                errors.append(f"{file}: missing")
                continue
            raw = path.read_bytes().decode("utf-8")
            if "\r\n" in raw:
                crlf.add(file)
            texts[file] = raw.replace("\r\n", "\n")
        matches = texts[file].count(old)
        if matches != 1:
            errors.append(f"{file}: anchor {old[:60]!r} matched {matches} times")
        elif old != new:
            texts[file] = texts[file].replace(old, new, 1)
            changed.add(file)
    # A second prefetch call would leave the change half on.
    if not errors and "prefetch" in off and "prefetch_node(" in texts[MAIN]:
        errors.append(f"{MAIN}: another prefetch_node call is left")
    if errors:
        sys.exit("ablation NOT applied:\n  " + "\n  ".join(errors))
    if a.check:
        print(f"ablation anchors OK in {tree} (off: {', '.join(off)})")
        return
    for file in sorted(changed):
        text = texts[file].replace("\n", "\r\n") if file in crlf else texts[file]
        (tree / file).write_bytes(text.encode("utf-8"))
    stamp = {"applied": True, "off": off, "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             "files": sorted(changed)}
    (tree / STAMP).write_text(json.dumps(stamp, indent=2) + "\n")
    print(f"ablation applied to {tree}: {', '.join(off)} off ({', '.join(sorted(changed))})")


if __name__ == "__main__":
    main()
