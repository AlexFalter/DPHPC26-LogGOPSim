#!/usr/bin/env python3
"""Adds phase-timing hooks to a NEW worktree (never to the baseline).

usage: apply_phase_timing.py WORKTREE [--check]

Copies PhaseTiming.hpp into the worktree and inserts hooks at fixed anchors. Two source layouts
are known, chosen by which files exist (exactly one must match): "old" (src/LogGOPSim/..., up to the
lazy, main and dsc builds) and "new" (src/{reading,format,simulators}/..., the final build). Every anchor must match exactly once, otherwise nothing is written and the script fails,
so a branch whose code moved is noticed instead of silently losing a phase. The hooks only time;
no decoding, validation or simulation statement is changed. --check verifies the anchors without
writing. A stamp file WORKTREE/.bench-phase-timing.json records what was applied.

Phases (all CLOCK_MONOTONIC_RAW, accumulated per process, ns):
  total          main() from start to return                         LogGOPSim.cpp
  load           SimulationSchedule construction (all of the below)  LogGOPSim.cpp
  header_parse   read_binary_header (self-describing)                TraceFileView.cpp
  rank_table     rank table + extent validation (self-describing)    TraceFileView.cpp
  legacy_open    legacy header, rank, root and appendix validation   LegacyTraceReader.hpp
  validate       required ⊆ provided, widths, op codes, peer range,  Decoder.cpp,
                 wildcard bindings                                   SelfDescribingTraceReader.hpp
  plan_build     DecodePlan::create                                  Decoder.cpp
  decoder_select runner creation incl. everything JIT-related below  Decoder.cpp
  decoder_lookup JIT cache lookup (hash + stat)                      CCompiler.cpp
  jit_generate   C source generation                                 CCompiler.cpp
  jit_compile    cc -O2 -shared (jit) / ORC compile incl. IR (orc)   CCompiler.cpp, OrcLoader.cpp
  jit_load       dlopen + dlsym of the library / the ORC plugin      CCompiler.cpp, OrcLoader.cpp
  validate_deps  O(edges) scan of the dependency appendix            TraceFileView.cpp
  load_roots     per-rank schedule setup: decoding the root nodes    SimulationSchedule.hpp
  simulate       main event loop incl. on-demand decoding            LogGOPSim.cpp
Notes: runner (actual plan runner), jit_cache (hit|miss).

The new layout has the same phases in reading/ and simulators/ (load_roots covers the whole
schedule setup, so with --lazy-decoding the roots are decoded inside "simulate"), plus, for the
default decoder auto (since b432b73 it starts compiling when the file is opened, not in the event loop):
  auto_start     starting the background compilation, inside "decoder_select"    AdaptiveRunner.cpp
  auto_poll      every check whether it is done, including switching, inside "simulate"
  auto_*         any other phase reached from the start or a check (e.g. auto_jit_generate)
  bg_jit_compile compile time of the background compilation: ORC on its thread, or the C compiler
  bg_jit_load    process from its start until it exits, and loading the result, both on a thread
                 beside the simulator, never part of the foreground phases. bg_jit_killed: a C
                 compiler still running at exit (or one that could not be started).
Notes: runner is "auto"; auto_active (the decoder switched to), auto_switch_records (records
decoded before the switch), auto_switch_ns (ns after main started). No auto_switch_* notes: the run
never switched.
"""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEADER = HERE / "PhaseTiming.hpp"
# layout: directory of PhaseTiming.hpp, its include line, and the files that identify the layout.
LAYOUTS = {
    "old": {"header": "src/LogGOPSim/trace_format/PhaseTiming.hpp", "include": '#include "trace_format/PhaseTiming.hpp"',
            "files": ["src/LogGOPSim/binary_reading/TraceFileView.cpp",
                      "src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp"]},
    "new": {"header": "src/format/PhaseTiming.hpp", "include": '#include "format/PhaseTiming.hpp"',
            "files": ["src/reading/TraceFileView.cpp", "src/simulators/loggopsim/LogGOPSim.cpp"]},
}
INCLUDE_OLD = LAYOUTS["old"]["include"]

# (file, old, new) exact replacements; "re:" prefixed old strings are regular expressions.
EDITS_OLD = [
    ("src/LogGOPSim/binary_reading/TraceFileView.cpp",
     ": header_(read_binary_header(file)), record_size_bytes_",
     ': header_(phase_timing::timed("header_parse", [&] { return read_binary_header(file); })), record_size_bytes_'),
    ("src/LogGOPSim/binary_reading/TraceFileView.cpp",
     "      file_end_(file.data() + file.size()) {\n    read_rank_table(file);\n}",
     '      file_end_(file.data() + file.size()) {\n    phase_timing::timed("rank_table", [&] { read_rank_table(file); });\n}'),
    ("src/LogGOPSim/binary_reading/TraceFileView.cpp",
     "    if (dependency_indices_validated_) return;\n",
     '    if (dependency_indices_validated_) return;\n    const phase_timing::Scope phase_scope("validate_deps");\n'),
    ("src/LogGOPSim/binary_reading/decoding/Decoder.cpp",
     "    : fields_(resolve_required_fields(layout, requirements)),",
     '    : fields_(phase_timing::timed("validate", [&] { return resolve_required_fields(layout, requirements); })),'),
    ("src/LogGOPSim/binary_reading/decoding/Decoder.cpp",
     "    auto plan = DecodePlan::create(fields_, destinations);\n    runner_ = create_runner(plan);\n",
     '    auto plan = phase_timing::timed("plan_build", [&] { return DecodePlan::create(fields_, destinations); });\n'
     '    runner_ = phase_timing::timed("decoder_select", [&] { return create_runner(plan); });\n'
     '    phase_timing::note("runner", std::string(runner_->get_name()));\n'),
    ("src/LogGOPSim/binary_reading/decoding/runners/compiled/c/CCompiler.cpp",
     "    const auto source = generate_decoder_source(plan);\n",
     '    const auto source = phase_timing::timed("jit_generate", [&] { return generate_decoder_source(plan); });\n'),
    ("src/LogGOPSim/binary_reading/decoding/runners/compiled/c/CCompiler.cpp",
     "    const auto load = [&]() -> CompiledCode {\n",
     '    const auto load = [&]() -> CompiledCode {\n        const phase_timing::Scope phase_scope("jit_load");\n'),
    ("src/LogGOPSim/binary_reading/decoding/runners/compiled/c/CCompiler.cpp",
     "    if (std::filesystem::exists(library, error))\n        if (const auto cached = load()) return cached;\n",
     '    if (phase_timing::timed("decoder_lookup", [&] { return std::filesystem::exists(library, error); }))\n'
     '        if (const auto cached = load()) { phase_timing::note("jit_cache", "hit"); return cached; }\n'
     '    phase_timing::note("jit_cache", "miss");\n'),
    ("src/LogGOPSim/binary_reading/decoding/runners/compiled/c/CCompiler.cpp",
     "    const bool compiled = run_compiler(compiler, source_path.string(), temporary.string());\n",
     '    const bool compiled = phase_timing::timed("jit_compile", [&] {\n'
     '        return run_compiler(compiler, source_path.string(), temporary.string()); });\n'),
    ("src/LogGOPSim/binary_reading/decoding/runners/compiled/orc/OrcLoader.cpp",
     "            void* handle = dlopen(path.c_str(), RTLD_NOW | RTLD_LOCAL);\n",
     '            void* handle = phase_timing::timed("jit_load", [&] { return dlopen(path.c_str(), RTLD_NOW | RTLD_LOCAL); });\n'),
    ("src/LogGOPSim/binary_reading/decoding/runners/compiled/orc/OrcLoader.cpp",
     "    if (!compile(&plan, &code)) return {};\n",
     '    if (!phase_timing::timed("jit_compile", [&] { return compile(&plan, &code); })) return {};\n'),
    ("src/LogGOPSim/binary_reading/SelfDescribingTraceReader.hpp",
     "        check_peer_range();\n        validate_bindings<Output>(bindings);\n",
     '        {\n            const phase_timing::Scope phase_scope("validate");\n'
     "            check_peer_range();\n            validate_bindings<Output>(bindings);\n        }\n"),
    ("src/LogGOPSim/binary_reading/LegacyTraceReader.hpp",
     "        read_header();\n",
     '        phase_timing::timed("legacy_open", [&] { read_header(); });\n'),
    ("src/LogGOPSim/simulators/loggopsim/SimulationSchedule.hpp",
     "        schedules.reserve(trace_adapter_->get_rank_count());\n",
     '        const phase_timing::Scope phase_scope("load_roots");\n'
     "        schedules.reserve(trace_adapter_->get_rank_count());\n"),
    ("src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp",
     '#include "simulators/loggopsim/SimulationSchedule.hpp"\n',
     '#include "simulators/loggopsim/SimulationSchedule.hpp"\n' + INCLUDE_OLD + "\n"),
    ("src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp",
     "int main(int argc, char **argv) try {\n",
     'int main(int argc, char **argv) try {\n  const phase_timing::Scope phase_total("total");\n'),
    ("src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp",
     r"re:(\n  SimulationSchedule schedule\([^;]*\);)",
     '\n  const auto phase_load_start = phase_timing::start();\\1\n  phase_timing::add("load", phase_load_start);'),
    ("src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp",
     "gettimeofday(&tstart, NULL);\n",
     "gettimeofday(&tstart, NULL);\n  const auto phase_simulate_start = phase_timing::start();\n"),
    ("src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp",
     "gettimeofday(&tend, NULL);\n",
     'phase_timing::add("simulate", phase_simulate_start);\n  gettimeofday(&tend, NULL);\n'),
]


def main_cpp_edits(path, include):
    """main() hooks of LogGOPSim.cpp; the anchors are the same in both layouts."""
    return [
        (path, '#include "simulators/loggopsim/SimulationSchedule.hpp"\n',
         '#include "simulators/loggopsim/SimulationSchedule.hpp"\n' + include + "\n"),
        (path, "int main(int argc, char **argv) try {\n",
         'int main(int argc, char **argv) try {\n  const phase_timing::Scope phase_total("total");\n'),
        (path, r"re:(\n  SimulationSchedule schedule\([^;]*\);)",
         '\n  const auto phase_load_start = phase_timing::start();\\1\n  phase_timing::add("load", phase_load_start);'),
        (path, "gettimeofday(&tstart, NULL);\n",
         "gettimeofday(&tstart, NULL);\n  const auto phase_simulate_start = phase_timing::start();\n"),
        (path, "gettimeofday(&tend, NULL);\n",
         'phase_timing::add("simulate", phase_simulate_start);\n  gettimeofday(&tend, NULL);\n'),
    ]


VIEW = "src/reading/TraceFileView.cpp"
DECODER = "src/reading/decoding/Decoder.cpp"
RUNNERS = "src/reading/decoding/runners/"
CC = RUNNERS + "compiled/c/CCompiler.cpp"
ORC = RUNNERS + "compiled/orc/OrcLoader.cpp"
BACKGROUND = RUNNERS + "compiled/BackgroundCompilation.hpp"
ADAPTIVE = RUNNERS + "adaptive/AdaptiveRunner.cpp"

EDITS_NEW = [
    (VIEW, ": header_(read_binary_header(file)), record_size_bytes_",
     ': header_(phase_timing::timed("header_parse", [&] { return read_binary_header(file); })), record_size_bytes_'),
    (VIEW,
     "    const auto entries = traceschema::read_rank_table(file, header_);\n"
     "    ranks_.reserve(entries.size());\n"
     "    for (const auto& entry : entries) ranks_.push_back(get_rank_sections(file, entry));\n}",
     '    phase_timing::timed("rank_table", [&] {\n'
     "    const auto entries = traceschema::read_rank_table(file, header_);\n"
     "    ranks_.reserve(entries.size());\n"
     "    for (const auto& entry : entries) ranks_.push_back(get_rank_sections(file, entry));\n"
     "    });\n}"),
    (VIEW, "    if (dependency_indices_validated_) return;\n",
     '    if (dependency_indices_validated_) return;\n    const phase_timing::Scope phase_scope("validate_deps");\n'),
    (DECODER, "    : fields_(resolve_required_fields(layout, requirements)),",
     '    : fields_(phase_timing::timed("validate", [&] { return resolve_required_fields(layout, requirements); })),'),
    (DECODER, "    auto plan = DecodePlan::create(fields_, destinations);\n    runner_ = create_runner(plan, record_count);\n",
     '    auto plan = phase_timing::timed("plan_build", [&] { return DecodePlan::create(fields_, destinations); });\n'
     '    runner_ = phase_timing::timed("decoder_select", [&] { return create_runner(plan, record_count); });\n'
     '    phase_timing::note("runner", std::string(runner_->get_name()));\n'),
    # C compiler: generation and cache lookup (jit, and auto's look for a cached library), loading,
    # and the compiler process (foreground for jit, background for auto).
    (CC, "    CacheEntry entry{get_compiler(), generate_decoder_source(plan), {}, get_cache_directory(), {}};\n",
     '    CacheEntry entry{get_compiler(), phase_timing::timed("jit_generate", [&] { return generate_decoder_source(plan); }),\n'
     "                     {}, get_cache_directory(), {}};\n"),
    (CC, "    const std::lock_guard lock(mutex);\n    auto& cached = loaded[library.string()];\n",
     '    const phase_timing::Scope phase_scope("jit_load");\n'
     "    const std::lock_guard lock(mutex);\n    auto& cached = loaded[library.string()];\n"),
    (CC, "    return std::filesystem::exists(entry.library, error) ? load(entry.library) : CompiledCode{};\n",
     '    const bool found = phase_timing::timed("decoder_lookup", [&] { return std::filesystem::exists(entry.library, error); });\n'
     "    auto code = found ? load(entry.library) : CompiledCode{};\n"
     '    phase_timing::note("jit_cache", code ? "hit" : "miss");\n'
     "    return code;\n"),
    # The compiler is waited for and its library loaded on a thread. jit waits for that thread, so its
    # phases count as foreground (no prefix); auto does not wait (bg_).
    (CC, "    explicit CCompilation(CacheEntry entry) : entry_(std::move(entry)) {\n",
     '    explicit CCompilation(CacheEntry entry, const char* phase_prefix = "bg_")\n'
     "        : entry_(std::move(entry)), phase_prefix_(phase_prefix), phase_started_(phase_timing::start()) {\n"),
    (CC, "        std::error_code error;\n        std::filesystem::remove(source_path_, error);\n",
     "        const phase_timing::Prefix phase_prefix(phase_prefix_);\n"
     '        phase_timing::add(compiled || load_library ? "jit_compile" : "jit_killed", phase_started_);\n'
     "        std::error_code error;\n        std::filesystem::remove(source_path_, error);\n"),
    (CC, "    CacheEntry entry_;\n    std::filesystem::path source_path_, temporary_;\n",
     "    CacheEntry entry_;\n    const char* phase_prefix_;\n    std::uint64_t phase_started_;\n"
     "    std::filesystem::path source_path_, temporary_;\n"),
    (CC, "    return CCompilation(std::move(*entry)).wait();\n", '    return CCompilation(std::move(*entry), "").wait();\n'),
    (ORC, "            void* handle = dlopen(path.c_str(), RTLD_NOW | RTLD_LOCAL);\n",
     '            void* handle = phase_timing::timed("jit_load", [&] { return dlopen(path.c_str(), RTLD_NOW | RTLD_LOCAL); });\n'),
    (ORC, "    if (!compile(&plan, &code)) return {};\n",
     '    if (!phase_timing::timed("jit_compile", [&] { return compile(&plan, &code); })) return {};\n'),
    (BACKGROUND, "              result_ = compile();\n",
     '              const phase_timing::Prefix background("bg_");\n              result_ = compile();\n'),
    (ADAPTIVE, "compilation_(start ? start(plan_) : nullptr),\n",
     'compilation_(start ? phase_timing::timed("auto_start", [&] {\n'
     '          const phase_timing::Prefix foreground("auto_");\n'
     "          return start(plan_);\n      }) : nullptr),\n"),
    (ADAPTIVE, "    decoded_ += countdown_period_;\n    const auto result = compilation_->poll();\n",
     "    decoded_ += countdown_period_;\n"
     '    const phase_timing::Scope phase_scope("auto_poll");\n'
     '    const phase_timing::Prefix foreground("auto_");\n'
     "    const auto result = compilation_->poll();\n"),
    (ADAPTIVE, "    if (compiled_) active_ = compiled_.get();\n",
     "    if (compiled_) {\n        active_ = compiled_.get();\n"
     '        phase_timing::note("auto_active", std::string(active_->get_name()));\n'
     '        phase_timing::note("auto_switch_records", std::to_string(decoded_));\n'
     '        phase_timing::mark("auto_switch_ns");\n    }\n'),
    ("src/reading/SelfDescribingTraceReader.hpp",
     "        check_peer_range();\n        validate_bindings<Output>(bindings);\n",
     '        {\n            const phase_timing::Scope phase_scope("validate");\n'
     "            check_peer_range();\n            validate_bindings<Output>(bindings);\n        }\n"),
    ("src/reading/LegacyTraceReader.hpp", "        read_header();\n",
     '        phase_timing::timed("legacy_open", [&] { read_header(); });\n'),
    ("src/simulators/loggopsim/SimulationSchedule.hpp",
     "        if (mode == ScheduleMode::Lazy) {\n            lazy_.emplace(",
     '        const phase_timing::Scope phase_scope("load_roots");\n'
     "        if (mode == ScheduleMode::Lazy) {\n            lazy_.emplace("),
] + main_cpp_edits("src/simulators/loggopsim/LogGOPSim.cpp", LAYOUTS["new"]["include"])

EDITS = {"old": EDITS_OLD, "new": EDITS_NEW}


def add_include(text, include):
    """Adds the include after the file's first #include line (LogGOPSim.cpp gets it via EDITS)."""
    if include in text:
        return text
    match = re.search(r"^#include [^\n]*\n", text, flags=re.M)
    if not match:
        raise ValueError("no #include line")
    return text[:match.end()] + include + "\n" + text[match.end():]


def layout_of(tree: Path) -> str:
    found = [name for name, layout in LAYOUTS.items() if all((tree / f).exists() for f in layout["files"])]
    if len(found) != 1:
        sys.exit(f"phase timing NOT applied: {tree} matches {len(found)} source layouts ({found}), expected exactly one")
    return found[0]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = "--check" in sys.argv
    if len(args) != 1:
        sys.exit(__doc__)
    tree = Path(args[0]).resolve()
    name = layout_of(tree)
    layout, edits = LAYOUTS[name], EDITS[name]
    target_header = tree / layout["header"]
    if target_header.exists():
        sys.exit(f"{tree} is already instrumented (reset the worktree first)")
    texts, errors, crlf = {}, [], set()  # line endings are preserved per file
    for file, old, new in edits:
        path = tree / file
        if file not in texts:
            if not path.exists():
                errors.append(f"{file}: missing")
                continue
            raw = path.read_bytes().decode("utf-8")
            if "\r\n" in raw:
                crlf.add(file)
            texts[file] = raw.replace("\r\n", "\n")
        text = texts[file]
        if old.startswith("re:"):
            matches = len(re.findall(old[3:], text))
            if matches == 1:
                texts[file] = re.sub(old[3:], new, text, count=1)
        else:
            matches = text.count(old)
            if matches == 1:
                texts[file] = text.replace(old, new, 1)
        if matches != 1:
            errors.append(f"{file}: anchor {old[:60]!r} matched {matches} times")
    if errors:
        sys.exit("phase timing NOT applied:\n  " + "\n  ".join(errors))
    for file in texts:
        if not file.endswith("LogGOPSim.cpp"):
            texts[file] = add_include(texts[file], layout["include"])
    if check:
        print(f"phase timing anchors OK in {tree} ({name} layout, {len(edits)} edits, {len(texts)} files)")
        return
    for file, text in texts.items():
        if file in crlf:
            text = text.replace("\n", "\r\n")
        (tree / file).write_bytes(text.encode("utf-8"))
    shutil.copyfile(HEADER, target_header)
    stamp = {"applied": True, "header_sha256": digest(HEADER), "script_sha256": digest(__file__),
             "files": sorted(texts), "edits": len(edits), "layout": name}
    (tree / ".bench-phase-timing.json").write_text(json.dumps(stamp, indent=2) + "\n")
    print(f"phase timing applied to {tree} ({name} layout, {len(edits)} edits in {len(texts)} files)")


if __name__ == "__main__":
    main()
