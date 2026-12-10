#ifndef LOGGOPSIM_SCANNEDTRACE_HPP
#define LOGGOPSIM_SCANNEDTRACE_HPP

#include "conversion/PageArray.hpp"
#include "conversion/goal_scan/ScanKernels.h"
#include "trace_format/FieldIdentity.hpp"
#include "trace_format/FieldTypes.hpp"
#include "trace_format/RecordLayout.hpp"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <expected>
#include <optional>
#include <span>
#include <string_view>
#include <utility>
#include <vector>

namespace traceschema {

// What a line of GOAL text holds, as the scan classifies it. A line the scan does not read
// (Unsupported) may still be valid GOAL; the CPU parser then reads the input instead.
enum class ScannedLineKind : std::uint8_t {
    Blank = SCAN_KIND_BLANK, // Also a comment.
    NumRanks = SCAN_KIND_NUM_RANKS,
    Rank = SCAN_KIND_RANK, // "rank N {"
    Close = SCAN_KIND_CLOSE,
    Operation = SCAN_KIND_OPERATION,
    Dependency = SCAN_KIND_DEPENDENCY,
    Unsupported = SCAN_KIND_UNSUPPORTED,
};

// The operations and dependencies of a stretch of lines, in input order: each one's line, counted
// within the stretch, and its rank.
struct ScannedLineIndex {
    PageArray<std::uint32_t> operation_lines, operation_ranks, dependency_lines, dependency_ranks;
};

// Where each rank's operations and dependencies are.
struct ScannedRanks {
    std::uint32_t num_ranks = 0;
    // By rank, plus one past the last: the index of its first operation and dependency.
    PageArray<std::uint64_t> rank_first_operations, rank_first_dependencies;
};

// Checks that the lines are "num_ranks N" and then the blocks of ranks 0..N-1, with blank and
// comment lines anywhere, and indexes them, one stretch of lines after another: the whole text,
// or the windows of a scan to disk.
class ScannedLineIndexer {
public:
    // num_ranks may declare at most max_ranks ranks, as each needs lines of its own.
    explicit ScannedLineIndexer(std::uint64_t max_ranks) : max_ranks_(max_ranks) {}

    // The next stretch: kinds[line] and line_ends[line], the offset of the line's end in text. On
    // failure, the stretch's first line that does not fit.
    [[nodiscard]] std::expected<ScannedLineIndex, std::uint32_t> index(std::span<const ScannedLineKind> kinds,
                                                                       std::span<const std::uint64_t> line_ends,
                                                                       std::string_view text);
    // After the last stretch: the ranks, or nothing if a declared rank is missing.
    [[nodiscard]] std::optional<ScannedRanks> finish();
    // The ranks that num_ranks declares; 0 before its line.
    [[nodiscard]] std::uint32_t get_num_ranks() const { return ranks_.num_ranks; }
    // The ranks whose blocks have closed so far.
    [[nodiscard]] std::uint32_t get_closed_rank_count() const { return rank_; }
    // The index of a rank's first operation and dependency, for a rank that has started or is
    // the next to; that of the next is where the closed ranks end.
    [[nodiscard]] std::uint64_t get_first_operation(std::uint32_t rank) const {
        return rank == rank_ && position_ != Position::InRank ? operation_count_ : ranks_.rank_first_operations[rank];
    }
    [[nodiscard]] std::uint64_t get_first_dependency(std::uint32_t rank) const {
        return rank == rank_ && position_ != Position::InRank ? dependency_count_
                                                              : ranks_.rank_first_dependencies[rank];
    }

private:
    enum class Position { BeforeNumRanks, BetweenRanks, InRank, AfterRanks };
    std::uint64_t max_ranks_;
    Position position_ = Position::BeforeNumRanks;
    ScannedRanks ranks_;
    std::uint32_t rank_ = 0;
    std::uint64_t operation_count_ = 0, dependency_count_ = 0;
};

// The lines of a whole text, indexed as one stretch, and its ranks.
struct IndexedLines {
    ScannedLineIndex lines;
    ScannedRanks ranks;
};

// Indexes a whole text with ScannedLineIndexer. On failure, the first line that does not fit, or
// the line count if a rank is missing.
[[nodiscard]] std::expected<IndexedLines, std::uint32_t> index_scanned_lines(
    std::span<const ScannedLineKind> kinds, std::span<const std::uint64_t> line_ends, std::string_view text);

class ScannedRankView;

// A GOAL trace as columns: what the scan (GoalScan.hpp) reads from the text, without
// building graphs. The arrays are in memory, or in files that the scan to disk mapped.
struct ScannedTrace {
    std::uint32_t num_ranks = 0;
    std::vector<FieldType> custom_types;
    // By rank, plus one past the last: the index of its first operation, and of its first entry
    // in dependents. A rank's nodes are its operations in input order.
    PageArray<std::uint64_t> rank_first_operations, rank_first_entries;
    // By rank: its nodes without dependencies.
    PageArray<std::uint32_t> rank_root_counts;
    // By operation, in input order. Wildcard peers and tags are Node::any_source and any_tag;
    // calculations have peer and tag 0. The custom values are operation-major, as 64-bit patterns.
    PageArray<std::uint8_t> types, cpus, nics;
    PageArray<std::uint32_t> peers, tags;
    PageArray<std::uint64_t> sizes, custom_values;
    // By operation: how many dependencies it waits for, how many finish and start dependents it
    // has, and where its lists start among its rank's entries in dependents.
    PageArray<std::uint32_t> dependency_counts, finish_dependent_counts, start_dependent_counts, first_dependents;
    // Rank by rank, node by node: the node's finish dependents, then its start dependents, each in
    // input order, as rank-local node indices.
    PageArray<std::uint32_t> dependents;

    // The rank as a RankView, valid as long as this trace.
    [[nodiscard]] ScannedRankView load(std::uint32_t rank) const;
    [[nodiscard]] std::uint32_t get_node_count(std::uint32_t rank) const {
        return static_cast<std::uint32_t>(rank_first_operations[rank + 1] - rank_first_operations[rank]);
    }
};

// The dependencies of a scanned trace in input order, by dependency: rank-local node indices of
// the dependent and the prerequisite, and 1 for irequires.
struct ScannedDependencies {
    PageArray<std::uint32_t> dependents, prerequisites;
    PageArray<std::uint8_t> start_dependencies;
};

// Where collect_rank_lists puts one rank's dependency counts and lists: by node, and by
// dependency, as ScannedTrace holds them.
struct RankLists {
    std::span<std::uint32_t> dependency_counts, finish_dependent_counts, start_dependent_counts, first_dependents;
    std::span<std::uint32_t> dependents;
};

// Fills a rank's dependency counts and lists from its dependencies in input order (rank-local
// node indices; start_dependencies 1 for irequires); returns its root count.
std::uint32_t collect_rank_lists(std::span<const std::uint32_t> dependents, std::span<const std::uint32_t> prerequisites,
                                 std::span<const std::uint8_t> start_dependencies, const RankLists& lists);

// Fills the dependency counts and lists of trace, whose ranks and rank_first_operations are set,
// from its dependencies; rank_first_dependencies: by rank, plus one past the last, the index of
// its first dependency.
void collect_dependency_lists(ScannedTrace& trace, const ScannedDependencies& dependencies,
                              std::span<const std::uint64_t> rank_first_dependencies);

// A scanned rank as a RankView, over the trace's arrays.
class ScannedRankView {
public:
    ScannedRankView(const ScannedTrace& trace, std::uint32_t rank);

    [[nodiscard]] std::uint32_t get_node_count() const { return node_count_; }
    [[nodiscard]] std::uint32_t get_dependency_count() const { return dependency_count_; }
    [[nodiscard]] std::uint32_t get_root_count() const { return trace_->rank_root_counts[rank_]; }
    [[nodiscard]] FieldValue get_operation_value(std::uint32_t node, FieldId id) const;
    [[nodiscard]] FieldValue get_custom_value(std::uint32_t node, std::size_t custom) const;
    [[nodiscard]] std::uint32_t get_finish_dependent_count(std::uint32_t node) const {
        return trace_->finish_dependent_counts[get_operation(node)];
    }
    [[nodiscard]] std::uint32_t get_start_dependent_count(std::uint32_t node) const {
        return trace_->start_dependent_counts[get_operation(node)];
    }
    [[nodiscard]] std::uint32_t get_dependent(std::uint32_t node, std::uint32_t position) const;
    [[nodiscard]] std::uint64_t get_first_dependent_entry(std::uint32_t node) const {
        return trace_->first_dependents[get_operation(node)];
    }

private:
    const ScannedTrace* trace_;
    std::uint32_t rank_;
    std::uint64_t first_operation_, first_entry_;
    std::uint32_t node_count_, dependency_count_;

    [[nodiscard]] std::uint64_t get_operation(std::uint32_t node) const;
};

} // namespace traceschema
#endif
