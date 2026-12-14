#!/usr/bin/env python3
"""Add timing marks to a copy of the feature/disk-scan-conversion converter (txt2bin).

Usage: scan_marks.py SOURCE_ROOT   (the checkout's root, which holds src/LogGOPSim)

Each mark writes one line "MARK <name> <CLOCK_MONOTONIC ns>" to stderr when the environment
variable TXT2BIN_SCAN_MARKS is set; unset, a mark is one branch on a cached flag. The marks split
a conversion into the scan's steps (and, for --read=scan-gpu, its CUDA context, copies and kernels)
and the three passes. bench/gpu/profile_scan.py runs the marked binary and turns the marks into
phase times. Only for measurements: never apply this to the build that the campaign times.

One change besides the marks: the CUDA device creates its context (cudaFree(nullptr)) just before
it copies the text, where the first cudaMalloc would otherwise create it, so the two show apart.
The patch is idempotent and fails if an anchor is missing (the branch changed).
"""
import pathlib
import sys

HEADER = """// Timing marks for bench/gpu/profile_scan.py, added by bench/gpu/scan_marks.py; not upstream.
#pragma once

#include <cstdio>
#include <cstdlib>
#include <ctime>

namespace scan_marks {

inline void mark(const char* name) {
    static const bool enabled = std::getenv("TXT2BIN_SCAN_MARKS") != nullptr;
    if (!enabled) return;
    timespec now{};
    clock_gettime(CLOCK_MONOTONIC, &now);
    std::fprintf(stderr, "MARK %s %lld\\n", name, static_cast<long long>(now.tv_sec) * 1000000000LL + now.tv_nsec);
}

} // namespace scan_marks
"""

INCLUDE = '#include "conversion/goal_scan/ScanMarks.hpp"\n'

# (file, anchor, text inserted after the anchor). Anchors must occur exactly once.
PATCHES = {
    "conversion/goal_scan/GoalScan.cpp": [
        ('#include "conversion/goal_scan/ScanInput.hpp"\n', INCLUDE),
        ("                  int threads, std::optional<std::uint64_t> memory_limit) {\n",
         '    scan_marks::mark("scan.start");\n'),
        ("    const MappedText mapped(path);\n", '    scan_marks::mark("scan.device");\n'),
        ("    trace.custom_types = get_custom_types(custom_fields);\n", '    scan_marks::mark("scan.estimate");\n'),
        ("    device->load(mapped.get_array(), custom_names.names, custom_names.ranges);\n",
         '    scan_marks::mark("scan.load");\n'),
        ('    if (line_count >= SCAN_NO_FAILURE) throw TooLarge("the input has too many lines");\n',
         '    scan_marks::mark("scan.count_lines");\n'),
        ("        first_lines = {};\n", '        scan_marks::mark("scan.classify");\n'),
        ("        if (!indexed) throw std::runtime_error(describe_line(indexed.error()));\n",
         '        scan_marks::mark("scan.index");\n'),
        ("        dependencies.start_dependencies = PageArray<std::uint8_t>(dependency_count);\n",
         '        scan_marks::mark("scan.allocate");\n'),
        ("        if (failed_line != SCAN_NO_FAILURE) throw std::runtime_error(describe_line(failed_line));\n",
         '        scan_marks::mark("scan.operations");\n'),
        ("    collect_dependency_lists(trace, dependencies, {rank_first_dependencies.data(), trace.num_ranks + std::size_t{1}});\n",
         '    scan_marks::mark("scan.lists");\n'),
    ],
    "conversion/goal_scan/cuda/CudaScanDevice.cu": [
        ('#include "conversion/goal_scan/ScanDevice.hpp"\n', INCLUDE),
        ("    void load(HostArray text, const std::string& custom_names, const std::vector<std::uint32_t>& ranges) override {\n",
         '        check(cudaFree(nullptr), "create the context");\n        scan_marks::mark("gpu.context");\n'),
        ("        text_ = DeviceArray(text);\n", '        scan_marks::mark("gpu.text_copied");\n'),
        ("               parameters);\n        wait();\n        device_counts.copy_to(counts);\n",
         '        scan_marks::mark("gpu.count_done");\n'),
        ("               device_kinds.as<scan_u8>(), parameters);\n        wait();\n",
         '        scan_marks::mark("gpu.classify_kernels");\n'),
        ('        check(cudaMemset(table.as<void>(), 0, table_bytes), "clear memory");\n',
         '        scan_marks::mark("gpu.operations_inputs");\n'),
        ("        launch(goal_scan::resolve_dependencies, parameters.dependency_count, arrays, dependencies, parameters);\n        wait();\n",
         '        scan_marks::mark("gpu.operations_kernels");\n'),
    ],
    "txt2bin.cpp": [
        ('#include "conversion/TraceAnalysis.hpp"\n', INCLUDE),
        ("    RankSource source(args.input_arg, custom_fields, args.threads_arg, args.progress_given, spool_directory, scan,\n",
         None),  # checked only; the mark goes before it (below)
        ("                      memory_limit);\n", '    scan_marks::mark("convert.source");\n'),
        ('                                             self_describing ? "analysed" : "converted");\n',
         '    scan_marks::mark("pass.statistics");\n'),
        ('            run_analysis_pass(source, statistics, nullptr, "collected dictionaries of");\n        }\n    }\n',
         '    scan_marks::mark("pass.dictionary");\n'),
        ("    if (self_describing) write_self_describing(source, statistics, schema, num_ranks, custom_fields, args.output_arg);\n",
         '    scan_marks::mark("pass.write");\n'),
    ],
}

BEFORE = {
    "txt2bin.cpp": [
        ("    RankSource source(args.input_arg, custom_fields, args.threads_arg, args.progress_given, spool_directory, scan,\n",
         '    scan_marks::mark("convert.start");\n'),
    ],
}


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    base = pathlib.Path(sys.argv[1]) / "src" / "LogGOPSim"
    header = base / "conversion" / "goal_scan" / "ScanMarks.hpp"
    for name in PATCHES:
        path = base / name
        text = path.read_text(encoding="utf-8")
        if "scan_marks::" in text:
            continue  # already patched
        for anchor, insert in PATCHES[name]:
            if text.count(anchor) != 1:
                raise SystemExit(f"{name}: anchor found {text.count(anchor)} times: {anchor!r}")
            if insert:
                text = text.replace(anchor, anchor + insert)
        for anchor, insert in BEFORE.get(name, []):
            if text.count(anchor) != 1:
                raise SystemExit(f"{name}: anchor found {text.count(anchor)} times: {anchor!r}")
            text = text.replace(anchor, insert + anchor)
        path.write_text(text, encoding="utf-8")
    header.write_text(HEADER, encoding="utf-8")
    print(f"marked {base}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
