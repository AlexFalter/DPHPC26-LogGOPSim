// The scan to disk: the scan of GoalScan.cpp for inputs whose columns do not fit in memory. It
// reads the text in windows on CPU threads and appends each window's columns to temporary files.
// The labels cannot be resolved in a table of the whole trace, so they are resolved by sorting
// instead (ExternalSort.hpp), which keeps the memory bounded and spills to disk when it must:
//
//  1. Each window yields a record per definition (a labelled operation: rank, label, line,
//     operation) and per use (the dependent's or the prerequisite's label of a dependency line).
//  2. Both sorted by rank and label, a single pass over them finds each use's operation, and
//     checks that every label is defined once, on an earlier line.
//  3. The resolved uses, sorted by dependency, pair each dependent with its prerequisite.
//  4. These pairs, sorted by prerequisite, are the dependency lists in output order; sorted by
//     dependent, they count each operation's dependencies.
#include "conversion/ExternalSort.hpp"
#include "conversion/goal_scan/GoalScan.hpp"
#include "conversion/goal_scan/ScanInput.hpp"
#include "conversion/goal_scan/cpu/CpuScanDevice.hpp"

#include <algorithm>
#include <exception>
#include <limits>
#include <tuple>
#include <vector>

namespace traceschema {
namespace {

using namespace goal_scan;

// A label as a number, 6 bits per character, none of which is 0, so that different labels give
// different numbers.
struct LabelKey {
    std::uint64_t high = 0, low = 0;
    auto operator<=>(const LabelKey&) const = default;
};

// 21 characters fill 126 of the 128 bits.
constexpr std::uint32_t max_label_length = 21;

std::uint64_t get_character_code(char c) {
    if (c >= '0' && c <= '9') return 1 + static_cast<std::uint64_t>(c - '0');
    if (c >= 'A' && c <= 'Z') return 11 + static_cast<std::uint64_t>(c - 'A');
    if (c >= 'a' && c <= 'z') return 37 + static_cast<std::uint64_t>(c - 'a');
    return 63; // '_', the only other character of a label.
}

LabelKey get_label_key(std::string_view text, ScannedLabel label) {
    LabelKey key;
    for (std::uint32_t i = 0; i < label.length; ++i) {
        key.high = key.high << 6 | key.low >> 58;
        key.low = key.low << 6 | get_character_code(text[label.start + i]);
    }
    return key;
}

// An operation with a label: "label: ..." on a line of a rank, the trace's operation-th.
struct Definition {
    std::uint32_t rank = 0;
    LabelKey label;
    std::uint64_t line = 0, operation = 0;
    // A label defined twice: the later line comes second.
    bool operator<(const Definition& other) const {
        return std::tie(rank, label, line) < std::tie(other.rank, other.label, other.line);
    }
};

// What a use of a label resolves: a dependency's dependent or prerequisite, and whether it is
// irequires, so that the uses of a dependency sort next to each other, the dependent first.
constexpr std::uint64_t make_use(std::uint64_t dependency, bool start, bool prerequisite) {
    return dependency << 2 | std::uint64_t{start} << 1 | std::uint64_t{prerequisite};
}

// A label on a dependency line of a rank.
struct Use {
    std::uint32_t rank = 0;
    LabelKey label;
    std::uint64_t line = 0, use = 0;
    bool operator<(const Use& other) const { return std::tie(rank, label) < std::tie(other.rank, other.label); }
};

struct ResolvedUse {
    std::uint64_t use = 0, operation = 0;
    bool operator<(const ResolvedUse& other) const { return use < other.use; }
};

// An entry of the prerequisite's dependency lists: the finish dependents, then the start
// dependents, each in input order.
struct ListEntry {
    std::uint64_t prerequisite = 0;
    std::uint64_t start_and_dependency = 0; // Bit 63: irequires; below: the dependency.
    std::uint64_t dependent = 0;
    bool operator<(const ListEntry& other) const {
        return std::tie(prerequisite, start_and_dependency) < std::tie(other.prerequisite, other.start_and_dependency);
    }
};

// A column that grows in a temporary file and is mapped once complete.
template<class T>
class ColumnFile {
public:
    explicit ColumnFile(const std::filesystem::path& directory) : file_(directory) {}

    void append(std::span<const T> values) {
        flush();
        file_.append(std::as_bytes(values));
    }
    void push(T value) {
        buffer_.push_back(value);
        if (buffer_.size() == buffer_capacity) flush();
    }
    [[nodiscard]] PageArray<T> finish() {
        flush();
        return PageArray<T>::map(file_);
    }

private:
    static constexpr std::size_t buffer_capacity = (std::size_t{1} << 20) / sizeof(T);
    TemporaryFile file_;
    std::vector<T> buffer_;

    void flush() {
        if (buffer_.empty()) return;
        file_.append(std::as_bytes(std::span(buffer_)));
        buffer_.clear();
    }
};

struct OperationColumns {
    explicit OperationColumns(const std::filesystem::path& directory)
        : types(directory), cpus(directory), nics(directory), peers(directory), tags(directory), sizes(directory),
          custom_values(directory) {}
    ColumnFile<std::uint8_t> types, cpus, nics;
    ColumnFile<std::uint32_t> peers, tags;
    ColumnFile<std::uint64_t> sizes, custom_values;
};

[[noreturn]] void fail_at(std::uint64_t line) {
    throw std::runtime_error(describe_line(line));
}

// The window from start: about window_bytes, ending after a line end unless the text ends first.
std::string_view get_window(std::string_view text, std::uint64_t start, std::uint64_t window_bytes) {
    if (text.size() - start <= window_bytes) return text.substr(start);
    auto end = text.rfind('\n', start + window_bytes - 1);
    // A line longer than a window becomes a window of its own.
    if (end == std::string_view::npos || end < start) end = text.find('\n', start + window_bytes);
    return text.substr(start, end == std::string_view::npos ? std::string_view::npos : end + 1 - start);
}

// What the windows yield: the operations' columns, in files, and the labels, in sorters.
struct WindowResults {
    WindowResults(const std::filesystem::path& directory, std::uint64_t sort_bytes, int threads)
        : columns(directory), definitions(directory, sort_bytes, threads), uses(directory, sort_bytes, threads) {}
    OperationColumns columns;
    ExternalSorter<Definition> definitions;
    ExternalSorter<Use> uses;
};

// Reads a text window by window, in order.
class WindowReader {
public:
    WindowReader(std::string_view text, const ScanParameters& parameters, const CustomFieldNames& custom_names,
                 CpuScanDevice& device, WindowResults& results)
        : parameters_(parameters), custom_names_(custom_names), device_(device), results_(results),
          // num_ranks may declare as many ranks as the text has room for their lines.
          indexer_(std::min<std::uint64_t>(text.size(), std::numeric_limits<std::uint32_t>::max())) {}

    void read(std::string_view window);
    // After the last window: the ranks.
    [[nodiscard]] ScannedRanks finish() {
        auto ranks = indexer_.finish();
        if (!ranks) fail_at(lines_before_); // A declared rank is missing.
        return std::move(*ranks);
    }

private:
    const ScanParameters& parameters_;
    const CustomFieldNames& custom_names_;
    CpuScanDevice& device_;
    WindowResults& results_;
    ScannedLineIndexer indexer_;
    std::uint64_t lines_before_ = 0, operations_before_ = 0, dependencies_before_ = 0;

    void read_operations(const ScanParameters& parameters, std::string_view window, const ScannedLineIndex& index);
    void read_dependencies(const ScanParameters& parameters, std::string_view window, const ScannedLineIndex& index);
    [[nodiscard]] LabelKey get_key(std::string_view window, ScannedLabel label, std::uint32_t line) const {
        if (label.length > max_label_length) fail_at(lines_before_ + line);
        return get_label_key(window, label);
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
    read_operations(parameters, window, *index);
    read_dependencies(parameters, window, *index);
    lines_before_ += line_count;
    operations_before_ += parameters.operation_count;
    dependencies_before_ += parameters.dependency_count;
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
    auto& columns = results_.columns;
    columns.types.append(types);
    columns.cpus.append(cpus);
    columns.nics.append(nics);
    columns.peers.append(peers);
    columns.tags.append(tags);
    columns.sizes.append(sizes);
    columns.custom_values.append(custom_values);

    std::vector<Definition> definitions;
    definitions.reserve(count);
    for (std::uint32_t operation = 0; operation < count; ++operation) {
        if (labels[operation].length == 0) continue;
        const auto line = index.operation_lines[operation];
        definitions.push_back({index.operation_ranks[operation], get_key(window, labels[operation], line),
                               lines_before_ + line, operations_before_ + operation});
    }
    results_.definitions.push(definitions);
}

void WindowReader::read_dependencies(const ScanParameters& parameters, std::string_view window,
                                     const ScannedLineIndex& index) {
    const std::size_t count = parameters.dependency_count;
    std::vector<ScannedDependencyLine> lines(count);
    device_.read_dependency_lines(parameters, host_array(index.dependency_lines), lines);
    std::vector<Use> uses(2 * count);
    for (std::uint32_t dependency = 0; dependency < count; ++dependency) {
        const auto line = index.dependency_lines[dependency], rank = index.dependency_ranks[dependency];
        const auto global_line = lines_before_ + line, global_dependency = dependencies_before_ + dependency;
        const auto& labels = lines[dependency];
        uses[2 * dependency] = {rank, get_key(window, labels.dependent, line), global_line,
                                make_use(global_dependency, labels.start, false)};
        uses[2 * dependency + 1] = {rank, get_key(window, labels.prerequisite, line), global_line,
                                    make_use(global_dependency, labels.start, true)};
    }
    results_.uses.push(uses);
}

// Finds the operation of each use; throws if a label is defined twice in a rank, or a use has
// no definition on an earlier line.
void resolve_uses(SortedRecords<Definition> definitions, SortedRecords<Use> uses, ExternalSorter<ResolvedUse>& resolved) {
    const Definition* definition = definitions.next();
    const auto next_definition = [&] {
        const Definition* next = definitions.next();
        if (next && next->rank == definition->rank && next->label == definition->label) fail_at(next->line);
        definition = next;
    };
    for (const Use* use = uses.next(); use; use = uses.next()) {
        while (definition && std::tie(definition->rank, definition->label) < std::tie(use->rank, use->label))
            next_definition();
        if (!definition || definition->rank != use->rank || definition->label != use->label ||
            definition->line > use->line)
            fail_at(use->line);
        resolved.push({use->use, definition->operation});
    }
    while (definition) next_definition();
}

// The dependency lists in output order, and the dependents, by dependency.
void pair_uses(SortedRecords<ResolvedUse> resolved, ExternalSorter<ListEntry>& entries,
               ExternalSorter<std::uint64_t>& dependents) {
    // Both uses of every dependency are resolved, the dependent's first.
    for (const ResolvedUse* dependent = resolved.next(); dependent; dependent = resolved.next()) {
        const ResolvedUse* prerequisite = resolved.next();
        const bool start = (dependent->use & 2) != 0;
        entries.push({prerequisite->operation, std::uint64_t{start} << 63 | dependent->use >> 2, dependent->operation});
        dependents.push(dependent->operation);
    }
}

// Fills the dependency counts and lists of trace, whose ranks and rank_first_operations are set,
// from the list entries and the dependents, both sorted.
void collect_lists(ScannedTrace& trace, SortedRecords<ListEntry> entries, SortedRecords<std::uint64_t> dependents,
                   const std::filesystem::path& directory) {
    ColumnFile<std::uint32_t> dependency_counts(directory), finish_counts(directory), start_counts(directory),
        first_dependents(directory), lists(directory);
    trace.rank_root_counts = PageArray<std::uint32_t>(trace.num_ranks);
    const ListEntry* entry = entries.next();
    const std::uint64_t* dependent = dependents.next();
    for (std::uint32_t rank = 0; rank < trace.num_ranks; ++rank) {
        const auto first_operation = trace.rank_first_operations[rank];
        std::uint32_t next_entry = 0;
        for (auto operation = first_operation; operation < trace.rank_first_operations[rank + 1]; ++operation) {
            std::uint32_t dependency_count = 0;
            for (; dependent && *dependent == operation; dependent = dependents.next()) ++dependency_count;
            dependency_counts.push(dependency_count);
            trace.rank_root_counts[rank] += dependency_count == 0;
            std::uint32_t list_counts[2] = {0, 0}; // Finish and start dependents.
            for (; entry && entry->prerequisite == operation; entry = entries.next()) {
                lists.push(static_cast<std::uint32_t>(entry->dependent - first_operation));
                ++list_counts[entry->start_and_dependency >> 63];
            }
            first_dependents.push(next_entry);
            finish_counts.push(list_counts[0]);
            start_counts.push(list_counts[1]);
            next_entry += list_counts[0] + list_counts[1];
        }
    }
    trace.dependency_counts = dependency_counts.finish();
    trace.finish_dependent_counts = finish_counts.finish();
    trace.start_dependent_counts = start_counts.finish();
    trace.first_dependents = first_dependents.finish();
    trace.dependents = lists.finish();
}

ScannedTrace scan_to_disk(const std::string& path, std::span<const FieldValueInfo> custom_fields, int threads,
                          const std::filesystem::path& directory, std::uint64_t memory_limit) {
    ScanParameters parameters{};
    const auto custom_names = set_custom_fields(custom_fields, parameters);
    CpuScanDevice device(threads);
    const MappedText mapped(path);
    const auto text = mapped.get_text();
    // A window's lines, columns and labels take about four times its text, so windows of a
    // sixteenth of the limit take a quarter of it, and the two sorters filled meanwhile half.
    // Windows beyond 256 MiB would not be faster.
    const auto window_bytes = std::clamp<std::uint64_t>(memory_limit / 16, 4096, std::uint64_t{256} << 20);
    const auto sort_bytes = memory_limit / 4;

    ScannedTrace trace;
    trace.custom_types = get_custom_types(custom_fields);
    WindowResults results(directory, sort_bytes, threads);
    WindowReader reader(text, parameters, custom_names, device, results);
    for (std::uint64_t start = 0; start < text.size();) {
        const auto window = get_window(text, start, window_bytes);
        reader.read(window);
        start += window.size();
    }
    auto ranks = reader.finish();
    trace.num_ranks = ranks.num_ranks;
    trace.rank_first_operations = std::move(ranks.rank_first_operations);
    // Every rank's list entries are its dependencies, so its entries start where they do.
    trace.rank_first_entries = std::move(ranks.rank_first_dependencies);
    auto& columns = results.columns;
    trace.types = columns.types.finish();
    trace.cpus = columns.cpus.finish();
    trace.nics = columns.nics.finish();
    trace.peers = columns.peers.finish();
    trace.tags = columns.tags.finish();
    trace.sizes = columns.sizes.finish();
    trace.custom_values = columns.custom_values.finish();

    ExternalSorter<ResolvedUse> resolved(directory, sort_bytes, threads);
    resolve_uses(results.definitions.sort(), results.uses.sort(), resolved);
    ExternalSorter<ListEntry> entries(directory, sort_bytes, threads);
    ExternalSorter<std::uint64_t> dependents(directory, sort_bytes, threads);
    pair_uses(resolved.sort(), entries, dependents);
    collect_lists(trace, entries.sort(), dependents.sort(), directory);
    return trace;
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
