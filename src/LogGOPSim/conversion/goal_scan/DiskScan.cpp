// The scan to disk: the scan of GoalScan.cpp for inputs whose columns do not fit in memory. It
// reads the text in windows on CPU threads and appends each window's columns to temporary files.
// Labels name operations of their own rank only, defined on earlier lines, so the labels are
// resolved in a table of the ranks still open rather than of the whole trace, and each rank's
// dependency lists are collected once its block closes.
#include "conversion/goal_scan/GoalScan.hpp"
#include "conversion/goal_scan/ScanInput.hpp"
#include "conversion/goal_scan/cpu/CpuScanDevice.hpp"

#include <algorithm>
#include <atomic>
#include <bit>
#include <cstring>
#include <exception>
#include <limits>
#include <optional>
#include <vector>

namespace traceschema {
namespace {

using namespace goal_scan;

[[noreturn]] void fail_at(std::uint64_t line) {
    throw std::runtime_error(describe_line(line));
}

// Remembers the smallest of the values threads report, such as the first line that fails.
class Smallest {
public:
    void report(std::uint64_t value) {
        auto current = value_.load(std::memory_order_relaxed);
        while (value < current && !value_.compare_exchange_weak(current, value, std::memory_order_relaxed)) {}
    }
    [[nodiscard]] std::optional<std::uint64_t> get() const {
        const auto value = value_.load(std::memory_order_relaxed);
        return value == none ? std::nullopt : std::optional(value);
    }

private:
    static constexpr auto none = std::numeric_limits<std::uint64_t>::max();
    std::atomic<std::uint64_t> value_{none};
};

// An operation's label: where it is in the text, its length (0 for none), and its rank.
struct Label {
    std::uint64_t start = 0;
    std::uint32_t length = 0, rank = 0;
};

// The labels of the operations from the first of a rank still open on, keyed by rank and label:
// open addressing, at most half full, as the scan in memory keys its table. The table refers to
// the labels in the text, which the scan maps whole.
class LabelTable {
public:
    LabelTable(std::string_view text, int threads) : text_(text), threads_(threads) {}

    // Enters the labels of the next operations; the operations before first_open belong to closed
    // ranks, whose labels are no longer used. Returns the first operation that defines a label
    // already defined in its rank, if any.
    std::optional<std::uint64_t> insert(std::span<const Label> labels, std::uint64_t first_open) {
        if (2 * (labels_.size() + labels.size()) > table_.size()) rebuild(first_open, labels.size());
        const auto first = labels_.size();
        labels_.insert(labels_.end(), labels.begin(), labels.end());
        Smallest duplicate;
#pragma omp parallel for schedule(static, 4096) num_threads(threads_)
        for (std::size_t entry = first; entry < labels_.size(); ++entry)
            if (const auto other = enter(entry)) duplicate.report(first_ + std::max<std::size_t>(entry, *other));
        return duplicate.get();
    }

    // The operation with this label in its rank.
    [[nodiscard]] std::optional<std::uint64_t> find(Label label) const {
        if (table_.empty()) return std::nullopt;
        for (auto slot = hash(label);; slot = (slot + 1) & mask()) {
            const auto entry = table_[slot];
            if (entry == 0) return std::nullopt;
            if (same(labels_[entry - 1], label)) return first_ + entry - 1;
        }
    }

private:
    std::string_view text_;
    int threads_;
    std::uint64_t first_ = 0; // The operation of labels_[0].
    std::vector<Label> labels_;
    std::vector<std::uint32_t> table_; // Each slot 0, or 1 + an index into labels_.

    [[nodiscard]] std::uint32_t mask() const { return static_cast<std::uint32_t>(table_.size() - 1); }

    [[nodiscard]] std::uint32_t hash(Label label) const {
        std::uint32_t hash = 2166136261u ^ label.rank * 16777619u; // FNV-1a, seeded with the rank.
        for (std::uint32_t i = 0; i < label.length; ++i)
            hash = (hash ^ static_cast<std::uint8_t>(text_[label.start + i])) * 16777619u;
        return (hash ^ hash >> 15) & mask();
    }
    [[nodiscard]] bool same(Label a, Label b) const {
        return a.rank == b.rank && a.length == b.length &&
               std::memcmp(text_.data() + a.start, text_.data() + b.start, a.length) == 0;
    }

    // Enters labels_[entry], unless it has no label; returns the entry already holding it.
    std::optional<std::size_t> enter(std::size_t entry) {
        const auto label = labels_[entry];
        if (label.length == 0) return std::nullopt;
        for (auto slot = hash(label);; slot = (slot + 1) & mask()) {
            std::uint32_t found = 0;
            if (std::atomic_ref(table_[slot]).compare_exchange_strong(found, static_cast<std::uint32_t>(entry + 1),
                                                                      std::memory_order_relaxed))
                return std::nullopt;
            if (same(labels_[found - 1], label)) return found - 1;
        }
    }

    // Drops the closed ranks' labels and makes room for twice as many labels as stay and come,
    // so that rebuilding costs at most as much as entering them.
    void rebuild(std::uint64_t first_open, std::size_t incoming) {
        std::vector<Label> open;
        open.reserve(labels_.size() - (first_open - first_) + incoming);
        open.assign(labels_.begin() + static_cast<std::ptrdiff_t>(first_open - first_), labels_.end());
        labels_ = std::move(open);
        first_ = first_open;
        const auto size = std::bit_ceil(std::max<std::size_t>(4 * (labels_.size() + incoming), 16));
        if (size > std::size_t{1} << 32) throw std::runtime_error("a rank has too many operations");
        table_ = std::vector<std::uint32_t>(size);
#pragma omp parallel for schedule(static, 4096) num_threads(threads_)
        for (std::size_t entry = 0; entry < labels_.size(); ++entry) enter(entry);
    }
};

// A column that grows in a temporary file and is mapped once complete.
template<class T>
class ColumnFile {
public:
    explicit ColumnFile(const std::filesystem::path& directory) : file_(directory) {}

    template<class Values>
    void append(const Values& values) { file_.append(std::as_bytes(std::span<const T>(values))); }
    [[nodiscard]] PageArray<T> finish() const { return PageArray<T>::map(file_); }

private:
    TemporaryFile file_;
};

struct OperationColumns {
    explicit OperationColumns(const std::filesystem::path& directory)
        : types(directory), cpus(directory), nics(directory), peers(directory), tags(directory), sizes(directory),
          custom_values(directory) {}
    ColumnFile<std::uint8_t> types, cpus, nics;
    ColumnFile<std::uint32_t> peers, tags;
    ColumnFile<std::uint64_t> sizes, custom_values;
};

// The dependency columns, by operation and, for dependents, by dependency.
struct DependencyColumns {
    explicit DependencyColumns(const std::filesystem::path& directory)
        : dependency_counts(directory), finish_dependent_counts(directory), start_dependent_counts(directory),
          first_dependents(directory), dependents(directory) {}
    ColumnFile<std::uint32_t> dependency_counts, finish_dependent_counts, start_dependent_counts, first_dependents;
    ColumnFile<std::uint32_t> dependents;
};

// The window from start: about window_bytes, ending after a line end unless the text ends first.
std::string_view get_window(std::string_view text, std::uint64_t start, std::uint64_t window_bytes) {
    if (text.size() - start <= window_bytes) return text.substr(start);
    auto end = text.rfind('\n', start + window_bytes - 1);
    // A line longer than a window becomes a window of its own.
    if (end == std::string_view::npos || end < start) end = text.find('\n', start + window_bytes);
    return text.substr(start, end == std::string_view::npos ? std::string_view::npos : end + 1 - start);
}

// Reads a text window by window, in order, into the columns of a trace.
class WindowReader {
public:
    WindowReader(std::string_view text, const ScanParameters& parameters, const CustomFieldNames& custom_names,
                 int threads, const std::filesystem::path& directory)
        : text_(text), parameters_(parameters), custom_names_(custom_names), threads_(threads), device_(threads),
          // num_ranks may declare as many ranks as the text has room for their lines.
          indexer_(std::min<std::uint64_t>(text.size(), std::numeric_limits<std::uint32_t>::max())),
          operations_(directory), dependencies_(directory), labels_(text, threads) {}

    void read(std::string_view window);
    // After the last window: the trace.
    [[nodiscard]] ScannedTrace finish(std::span<const FieldValueInfo> custom_fields);

private:
    std::string_view text_;
    const ScanParameters& parameters_;
    const CustomFieldNames& custom_names_;
    int threads_;
    CpuScanDevice device_;
    ScannedLineIndexer indexer_;
    OperationColumns operations_;
    DependencyColumns dependencies_;
    LabelTable labels_;
    std::uint64_t lines_before_ = 0, operations_before_ = 0, dependencies_before_ = 0;
    // The dependencies of the ranks not yet collected, from the first of them on: rank-local node
    // indices, and 1 for irequires.
    std::vector<std::uint32_t> pending_dependents_, pending_prerequisites_;
    std::vector<std::uint8_t> pending_starts_;
    std::uint32_t collected_ranks_ = 0;
    std::vector<std::uint32_t> root_counts_;

    void read_operations(const ScanParameters& parameters, std::string_view window, const ScannedLineIndex& index);
    void read_dependencies(const ScanParameters& parameters, std::string_view window, const ScannedLineIndex& index);
    void collect_closed_ranks();
    [[nodiscard]] std::uint64_t get_window_start(std::string_view window) const {
        return static_cast<std::uint64_t>(window.data() - text_.data());
    }
};

void WindowReader::read(std::string_view window) {
    auto parameters = parameters_;
    device_.load({const_cast<char*>(window.data()), window.size(), window.size()}, custom_names_.names,
                 custom_names_.ranges);
    PageArray<std::uint32_t> first_lines;
    const auto line_count = count_lines(device_, window, parameters, first_lines);
    parameters.line_count = static_cast<std::uint32_t>(line_count);
    // The device reads the line ends until the window is read.
    PageArray<std::uint64_t> line_ends(line_count);
    line_ends[line_count - 1] = window.size();
    PageArray<ScannedLineKind> kinds(line_count);
    device_.classify_lines(parameters, host_array(first_lines), host_array(line_ends), host_array(kinds));
    first_lines = {};
    const auto index = indexer_.index({kinds.data(), kinds.size()}, {line_ends.data(), line_ends.size()}, window);
    if (!index) fail_at(lines_before_ + index.error());
    kinds = {};
    parameters.operation_count = static_cast<std::uint32_t>(index->operation_lines.size());
    parameters.dependency_count = static_cast<std::uint32_t>(index->dependency_lines.size());
    parameters.num_ranks = indexer_.get_num_ranks();
    if (root_counts_.empty()) root_counts_.resize(parameters.num_ranks);
    read_operations(parameters, window, *index);
    read_dependencies(parameters, window, *index);
    lines_before_ += line_count;
    operations_before_ += parameters.operation_count;
    dependencies_before_ += parameters.dependency_count;
    collect_closed_ranks();
}

void WindowReader::read_operations(const ScanParameters& parameters, std::string_view window,
                                   const ScannedLineIndex& index) {
    const std::size_t count = parameters.operation_count;
    PageArray<std::uint8_t> types(count), cpus(count), nics(count);
    PageArray<std::uint32_t> peers(count), tags(count);
    PageArray<std::uint64_t> sizes(count), custom_values(count * parameters.custom_count);
    std::vector<ScannedLabel> labels(count);
    const auto failed_line = device_.read_operation_columns(parameters, {
        .operation_lines = host_array(index.operation_lines),
        .operation_ranks = host_array(index.operation_ranks),
        .types = host_array(types),
        .cpus = host_array(cpus),
        .nics = host_array(nics),
        .peers = host_array(peers),
        .tags = host_array(tags),
        .sizes = host_array(sizes),
        .custom_values = host_array(custom_values),
    }, labels);
    if (failed_line != SCAN_NO_FAILURE) fail_at(lines_before_ + failed_line);
    operations_.types.append(types);
    operations_.cpus.append(cpus);
    operations_.nics.append(nics);
    operations_.peers.append(peers);
    operations_.tags.append(tags);
    operations_.sizes.append(sizes);
    operations_.custom_values.append(custom_values);

    std::vector<Label> window_labels(count);
    const auto start = get_window_start(window);
#pragma omp parallel for schedule(static, 4096) num_threads(threads_)
    for (std::size_t operation = 0; operation < count; ++operation)
        window_labels[operation] = {start + labels[operation].start, labels[operation].length,
                                    index.operation_ranks[operation]};
    // The first rank not collected may have started in this window, or not yet.
    const auto first_open = std::min(indexer_.get_first_operation(collected_ranks_), operations_before_);
    const auto duplicate = labels_.insert(window_labels, first_open);
    if (duplicate) fail_at(lines_before_ + index.operation_lines[*duplicate - operations_before_]);
}

void WindowReader::read_dependencies(const ScanParameters& parameters, std::string_view window,
                                     const ScannedLineIndex& index) {
    const std::size_t count = parameters.dependency_count;
    std::vector<ScannedDependencyLine> lines(count);
    device_.read_dependency_lines(parameters, host_array(index.dependency_lines), lines);
    const auto pending = pending_dependents_.size();
    pending_dependents_.resize(pending + count);
    pending_prerequisites_.resize(pending + count);
    pending_starts_.resize(pending + count);
    const auto start = get_window_start(window);
    const std::span operation_lines(index.operation_lines.data(), index.operation_lines.size());
    Smallest failed_line;
#pragma omp parallel for schedule(static, 4096) num_threads(threads_)
    for (std::size_t dependency = 0; dependency < count; ++dependency) {
        const auto line = index.dependency_lines[dependency], rank = index.dependency_ranks[dependency];
        const auto& labels = lines[dependency];
        const auto dependent = labels_.find({start + labels.dependent.start, labels.dependent.length, rank});
        const auto prerequisite = labels_.find({start + labels.prerequisite.start, labels.prerequisite.length, rank});
        // Both labels must be defined on earlier lines.
        const auto operations_before = operations_before_ + static_cast<std::uint64_t>(
            std::ranges::lower_bound(operation_lines, line) - operation_lines.begin());
        if (!dependent || !prerequisite || *dependent >= operations_before || *prerequisite >= operations_before) {
            failed_line.report(lines_before_ + line);
            continue;
        }
        const auto first = indexer_.get_first_operation(rank);
        pending_dependents_[pending + dependency] = static_cast<std::uint32_t>(*dependent - first);
        pending_prerequisites_[pending + dependency] = static_cast<std::uint32_t>(*prerequisite - first);
        pending_starts_[pending + dependency] = labels.start ? 1 : 0;
    }
    if (const auto line = failed_line.get()) fail_at(*line);
}

// Collects the dependency lists of the ranks that closed since the last window.
void WindowReader::collect_closed_ranks() {
    const auto first_rank = collected_ranks_, last_rank = indexer_.get_closed_rank_count();
    if (first_rank == last_rank) return;
    const auto first_operation = indexer_.get_first_operation(first_rank);
    const auto first_dependency = indexer_.get_first_dependency(first_rank);
    const auto operation_count = indexer_.get_first_operation(last_rank) - first_operation;
    const auto dependency_count = indexer_.get_first_dependency(last_rank) - first_dependency;
    std::vector<std::uint32_t> dependency_counts(operation_count), finish_counts(operation_count),
        start_counts(operation_count), first_dependents(operation_count), dependents(dependency_count);
#pragma omp parallel for schedule(dynamic) num_threads(threads_)
    for (auto rank = first_rank; rank < last_rank; ++rank) {
        const auto operation = indexer_.get_first_operation(rank) - first_operation;
        const auto node_count = indexer_.get_first_operation(rank + 1) - first_operation - operation;
        const auto dependency = indexer_.get_first_dependency(rank) - first_dependency;
        const auto rank_dependencies = indexer_.get_first_dependency(rank + 1) - first_dependency - dependency;
        const auto nodes = [&](std::vector<std::uint32_t>& column) {
            return std::span(column).subspan(operation, node_count);
        };
        const auto by_dependency = [&]<class T>(const std::vector<T>& column) {
            return std::span(column).subspan(dependency, rank_dependencies);
        };
        root_counts_[rank] = collect_rank_lists(
            by_dependency(pending_dependents_), by_dependency(pending_prerequisites_), by_dependency(pending_starts_),
            {nodes(dependency_counts), nodes(finish_counts), nodes(start_counts), nodes(first_dependents),
             std::span(dependents).subspan(dependency, rank_dependencies)});
    }
    dependencies_.dependency_counts.append(dependency_counts);
    dependencies_.finish_dependent_counts.append(finish_counts);
    dependencies_.start_dependent_counts.append(start_counts);
    dependencies_.first_dependents.append(first_dependents);
    dependencies_.dependents.append(dependents);
    const auto collected = static_cast<std::ptrdiff_t>(dependency_count);
    pending_dependents_.erase(pending_dependents_.begin(), pending_dependents_.begin() + collected);
    pending_prerequisites_.erase(pending_prerequisites_.begin(), pending_prerequisites_.begin() + collected);
    pending_starts_.erase(pending_starts_.begin(), pending_starts_.begin() + collected);
    collected_ranks_ = last_rank;
}

ScannedTrace WindowReader::finish(std::span<const FieldValueInfo> custom_fields) {
    auto ranks = indexer_.finish();
    if (!ranks) fail_at(lines_before_); // A declared rank is missing.
    ScannedTrace trace;
    trace.custom_types = get_custom_types(custom_fields);
    trace.num_ranks = ranks->num_ranks;
    trace.rank_first_operations = std::move(ranks->rank_first_operations);
    // Every rank's list entries are its dependencies, so its entries start where they do.
    trace.rank_first_entries = std::move(ranks->rank_first_dependencies);
    trace.rank_root_counts = PageArray<std::uint32_t>(trace.num_ranks);
    std::ranges::copy(root_counts_, trace.rank_root_counts.data());
    trace.types = operations_.types.finish();
    trace.cpus = operations_.cpus.finish();
    trace.nics = operations_.nics.finish();
    trace.peers = operations_.peers.finish();
    trace.tags = operations_.tags.finish();
    trace.sizes = operations_.sizes.finish();
    trace.custom_values = operations_.custom_values.finish();
    trace.dependency_counts = dependencies_.dependency_counts.finish();
    trace.finish_dependent_counts = dependencies_.finish_dependent_counts.finish();
    trace.start_dependent_counts = dependencies_.start_dependent_counts.finish();
    trace.first_dependents = dependencies_.first_dependents.finish();
    trace.dependents = dependencies_.dependents.finish();
    return trace;
}

ScannedTrace scan_to_disk(const std::string& path, std::span<const FieldValueInfo> custom_fields, int threads,
                          const std::filesystem::path& directory, std::uint64_t memory_limit) {
    ScanParameters parameters{};
    const auto custom_names = set_custom_fields(custom_fields, parameters);
    const MappedText mapped(path);
    const auto text = mapped.get_text();
    // A window's lines and columns take about four times its text, so windows of a sixteenth of
    // the limit take a quarter of it, which leaves the rest to the open ranks' labels and
    // dependencies. Windows beyond 16 MiB were no faster on Llama or Grok, only larger.
    const auto window_bytes = std::clamp<std::uint64_t>(memory_limit / 16, 4096, std::uint64_t{16} << 20);
    WindowReader reader(text, parameters, custom_names, threads, directory);
    for (std::uint64_t start = 0; start < text.size();) {
        const auto window = get_window(text, start, window_bytes);
        reader.read(window);
        start += window.size();
    }
    return reader.finish(custom_fields);
}

} // namespace

std::expected<ScannedTrace, ScanFailure> scan_goal_to_disk(const std::string& path,
                                                           std::span<const FieldValueInfo> custom_fields, int threads,
                                                           const std::filesystem::path& directory,
                                                           std::uint64_t memory_limit) {
    try {
        return scan_to_disk(path, custom_fields, threads, directory, memory_limit);
    } catch (const std::exception& error) {
        return std::unexpected(ScanFailure{ScanFailure::Reason::Unreadable, error.what()});
    }
}

} // namespace traceschema
