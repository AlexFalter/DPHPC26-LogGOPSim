#ifndef LOGGOPSIM_GOALSCAN_HPP
#define LOGGOPSIM_GOALSCAN_HPP

#include "conversion/goal_scan/ScannedTrace.hpp"
#include "trace_format/RecordLayout.hpp"

#include <cstdint>
#include <expected>
#include <optional>
#include <span>
#include <string>

namespace traceschema {

enum class ScanProcessor {
    Cpu, // threads CPU threads.
    Gpu, // The GPU of the API this txt2bin was built with (Metal or CUDA).
};

// Why a scan gave up: the input is too large for it, or it does not read the input (a line it
// does not read, the file, or the GPU).
struct ScanFailure {
    enum class Reason { TooLarge, Unreadable };
    Reason reason = Reason::Unreadable;
    std::string message;
};

// Scans a GOAL file: finds its lines, classifies them, reads the operations into columns and
// resolves the dependencies' labels, without building graphs. If the scan cannot read the input,
// says why; the parser should read it then, and reports the error if the input is invalid.
// memory_limit: give up if the columns could need more bytes than this, as an estimate from the
// start of the text shows for a far too large input before the scan reads all of it, and
// otherwise once the lines are counted, before the columns are allocated.
[[nodiscard]] std::expected<ScannedTrace, ScanFailure> scan_goal(const std::string& path,
                                                                 std::span<const FieldValueInfo> custom_fields,
                                                                 ScanProcessor processor, int threads,
                                                                 std::optional<std::uint64_t> memory_limit = std::nullopt);

} // namespace traceschema
#endif
