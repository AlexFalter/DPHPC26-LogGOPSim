#!/usr/bin/env python3
"""Add the event recorder (EventRecorder.hpp) to a copy of LogGOPSim's sources.

Usage: apply_recorder.py SOURCE_ROOT   (the checkout's root, which holds src/LogGOPSim)

Only for a copy: never apply this to a build that a campaign times. The hooks do not change the
simulation; with LOGGOPSIM_RECORD_EVENTS unset, each is one branch. The patch is idempotent and
fails if an anchor does not occur exactly once (the simulator changed).
"""
import pathlib
import shutil
import sys

SIMULATOR = "src/LogGOPSim/simulators/loggopsim/"
INCLUDE = '#include "simulators/loggopsim/EventRecorder.hpp"\n'

# (file, anchor, text inserted after the anchor)
PATCHES = {
    "LogGOPSim.cpp": [
        ('#include "simulators/loggopsim/SimulationSchedule.hpp"\n', INCLUDE),
        # A receive's time is fixed when it becomes ready.
        ("      freeop->time = 0;\n",
         "      if (freeop->type == OP_RECV) event_recorder::post(host, freeop->node_index, freeop->proc, 0);\n"),
        ("          case OP_RECV:\n            freeop->time = nexto[host][freeop->proc];\n",
         "            event_recorder::post(host, freeop->node_index, freeop->proc, freeop->time);\n"),
        ("          btime_t noise = osnoise.get_noise(elem.host, elem.time, elem.time+elem.size);\n",
         "          event_recorder::calculation(elem.host, elem.node_index, elem.proc, elem.size, elem.time);\n"),
        ('          if(print) printf("-- satisfy local irequires\\n");\n',
         "          event_recorder::send(elem.host, elem.node_index, elem.proc, elem.nic, elem.size, elem.time);\n"),
        ("        match_attempts = match(elem, &uq[elem.host], &matched_elem);\n",
         "        event_recorder::receive(elem.host, elem.node_index, elem.proc, elem.nic, match_attempts >= 0,\n"
         "                                match_attempts >= 0 ? matched_elem.src : 0,\n"
         "                                match_attempts >= 0 ? matched_elem.node_index : 0,\n"
         "                                match_attempts >= 0 && matched_elem.size > S, elem.time);\n"),
        ("          match_attempts = match(elem, &rq[elem.host], &matched_elem);\n",
         "          event_recorder::message(elem.host, match_attempts >= 0 ? matched_elem.node_index : 0, elem.proc,\n"
         "                                  elem.nic, elem.size, elem.target, elem.node_index, match_attempts >= 0,\n"
         "                                  match_attempts >= 0 && elem.size > S, elem.time);\n"),
        ("  gettimeofday(&tend, NULL);\n", "  event_recorder::finish();\n"),
    ],
    "SimulationSchedule.hpp": [
        ('#include "SimulationEvents.hpp"\n', INCLUDE),
        ("DependencyEvent::Start)", ", node_index, true"),
        ("DependencyEvent::Finish)", ", node_index, false"),
        ("    void release_dependents(const traceschema::DependencyListView& dependents",
         ", std::uint32_t node_index, bool start"),
        ("        for (const auto index : dependents)", " {\n            event_recorder::dependency(rank_, node_index, index, start);"),
        ("                ready_nodes_.push_back(reader_->read_node(rank_, index));\n", "        }\n"),
    ],
}


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    root = pathlib.Path(sys.argv[1]) / SIMULATOR
    shutil.copy(pathlib.Path(__file__).with_name("EventRecorder.hpp"), root / "EventRecorder.hpp")
    for name, edits in PATCHES.items():
        path = root / name
        text = path.read_text(encoding="utf-8")
        if "EventRecorder.hpp" in text:
            print(f"{name}: already patched")
            continue
        for anchor, insertion in edits:
            if text.count(anchor) != 1:
                raise SystemExit(f"{path}: anchor occurs {text.count(anchor)} times, expected 1:\n{anchor}")
            text = text.replace(anchor, anchor + insertion)
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"{name}: {len(edits)} hooks")


if __name__ == "__main__":
    main()
