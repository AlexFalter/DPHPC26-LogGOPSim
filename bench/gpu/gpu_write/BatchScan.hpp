// The GPU scan for traces larger than the GPU's memory (experiment, not upstream). Copied into
// src/LogGOPSim/conversion/goal_scan/ by bench/gpu/gpu_write/apply.py; TXT2BIN_GPU_WRITE=batched.
//
// Labels name operations of their own rank only, so ranks can be converted independently: the text
// is cut between ranks into batches that fit in the GPU's memory, and each batch goes through the
// same kernels as a whole trace does with TXT2BIN_GPU_WRITE=resident. What the batches share is the
// statistics, and the record layout that follows from them, so a trace takes two rounds:
//   1. per batch: copy the text in, scan it, build the dependency lists, find every field's
//      distinct values, and append the columns to temporary files (about half as large as the text)
//   2. once the layout is known, per batch: copy the columns in, pack them, write the ranks
// A trace that fits in one batch keeps its columns on the GPU instead of in files: then this is
// exactly TXT2BIN_GPU_WRITE=resident. The largest rank must fit in the GPU's memory.
#pragma once

#include "conversion/goal_scan/GoalScan.hpp"
#include "conversion/goal_scan/cuda/GpuWritePass.hpp"

#include <cstdint>
#include <filesystem>
#include <memory>
#include <optional>
#include <span>
#include <string>
#include <vector>

namespace traceschema::gpu_write {

struct DistinctValues {
    std::vector<std::uint64_t> values;
    bool wildcard = false;
};

struct ScannedBatches {
    // By batch, plus one past the last: its first rank.
    std::vector<std::uint32_t> first_ranks;
    // By batch: every field's distinct values, the standard fields by FieldId - 1, then the custom ones.
    std::vector<std::vector<DistinctValues>> distinct;
    std::unique_ptr<Session> session; // A single batch's columns, still on the GPU.
};

// What the last scan_goal_in_batches found, for the passes.
ScannedBatches& scanned_batches();

// TXT2BIN_GPU_WRITE=batched.
bool batches_requested();

// Scans path on the GPU, in batches of at most TXT2BIN_GPU_BATCH MiB of text (unset: as the GPU's
// free memory allows), and at most memory_limit bytes, as a batch's line index on the host is about
// as large as its text. A larger rank is a batch of its own. The returned trace has the ranks, and
// with several batches, its columns in temporary files in directory.
[[nodiscard]] std::expected<ScannedTrace, ScanFailure> scan_goal_in_batches(
    const std::string& path, std::span<const FieldValueInfo> custom_fields,
    const std::optional<std::filesystem::path>& directory, std::optional<std::uint64_t> memory_limit);

// The columns of the ranks [first_rank, last_rank) as a trace of their own, over local copies of
// the rank arrays.
struct RankRange {
    std::vector<std::uint64_t> first_operations, first_entries;
    Columns columns;
};
// With with_data = false, only the rank arrays and the scalars, for a session of resident columns.
[[nodiscard]] RankRange get_rank_range(const ScannedTrace& trace, std::uint32_t first_rank, std::uint32_t last_rank,
                                       bool with_data);

} // namespace traceschema::gpu_write
