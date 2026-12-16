// See BatchScan.hpp. The steps of one batch are those of scan() in GoalScan.cpp.
#include "conversion/goal_scan/BatchScan.hpp"

#include "conversion/TemporaryFile.hpp"
#include "conversion/goal_scan/ScanInput.hpp"
#include "conversion/goal_scan/ScanMarks.hpp"
#include "goal_parsing/Goal.hpp"

#include <algorithm>
#include <bit>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <stdexcept>
#include <string_view>

namespace traceschema::gpu_write {
namespace {

using namespace goal_scan;

// Where the batch that starts at start ends: after the last "}" line that keeps it within
// batch_bytes, or after the first one if that rank alone is larger. Ranks end with the only "}" of
// their block; a "}" in a comment would cut inside a rank, which scan_batch notices.
std::uint64_t find_batch_end(std::string_view text, std::uint64_t start, std::uint64_t batch_bytes) {
    const auto rest = text.substr(start);
    if (rest.size() <= batch_bytes) return text.size();
    const char* close = static_cast<const char*>(memrchr(rest.data(), '}', batch_bytes));
    if (!close) close = static_cast<const char*>(std::memchr(rest.data() + batch_bytes, '}', rest.size() - batch_bytes));
    if (!close) return text.size();
    const auto line_end = text.find('\n', static_cast<std::size_t>(close - text.data()));
    if (line_end == std::string_view::npos) return text.size();
    // Blank lines and comments after the last rank belong to the last batch.
    return text.find('}', line_end) == std::string_view::npos ? text.size() : line_end + 1;
}

// The text that fits in the GPU's free memory along with what the kernels need for its lines: at
// most 55 bytes per line, and 8 per custom value, as if every line were an operation (GoalScan.cpp
// and CudaScanDevice.cu: line end, line index, label and its table, columns). The steps after the
// scan need less, as the text is gone by then.
std::uint64_t get_batch_bytes(std::string_view text, std::size_t custom_count, std::optional<std::uint64_t> memory_limit) {
    std::uint64_t bytes = 0;
    if (const char* value = std::getenv("TXT2BIN_GPU_BATCH"); value && *value) {
        bytes = std::strtoull(value, nullptr, 10) << 20;
        if (bytes == 0) throw std::runtime_error("TXT2BIN_GPU_BATCH is not a number of MiB");
        return bytes;
    }
    const auto sample = text.substr(0, std::size_t{16} << 20);
    const double lines = static_cast<double>(std::ranges::count(sample, '\n') + 1);
    const double bytes_per_line = static_cast<double>(sample.size()) / lines;
    const double per_byte = 1 + (55 + 8 * static_cast<double>(custom_count)) / bytes_per_line;
    bytes = static_cast<std::uint64_t>(0.85 * static_cast<double>(get_free_memory()) / per_byte);
    if (memory_limit) bytes = std::min(bytes, *memory_limit);
    return std::max<std::uint64_t>(bytes, std::uint64_t{1} << 20);
}

// A column that grows batch by batch in a temporary file, through one buffer in memory.
class GrowingColumn {
public:
    GrowingColumn(const std::filesystem::path& directory, std::size_t element_bytes)
        : file_(directory), element_bytes_(element_bytes) {}
    void append(const Session& session, Column column, std::uint64_t count, std::vector<std::byte>& buffer) {
        const auto bytes = count * element_bytes_;
        if (buffer.size() < bytes) buffer.resize(bytes);
        session.download(column, buffer.data(), bytes);
        file_.append(std::span(buffer.data(), bytes));
    }
    template<class T>
    [[nodiscard]] PageArray<T> finish() const { return PageArray<T>::map(file_); }

private:
    TemporaryFile file_;
    std::size_t element_bytes_;
};

struct GrowingColumns {
    GrowingColumns(const std::filesystem::path& directory, std::size_t custom_count)
        : types(directory, 1), cpus(directory, 1), nics(directory, 1), peers(directory, 4), tags(directory, 4),
          sizes(directory, 8), custom_values(directory, 8 * custom_count), dependency_counts(directory, 4),
          finish_dependent_counts(directory, 4), start_dependent_counts(directory, 4), first_dependents(directory, 4),
          dependents(directory, 4) {}
    GrowingColumn types, cpus, nics, peers, tags, sizes, custom_values, dependency_counts, finish_dependent_counts,
        start_dependent_counts, first_dependents, dependents;
};

// Scans one batch: whole ranks, and around them blank lines, comments and the num_ranks line. The
// columns and lists stay on the GPU, in the returned session.
std::unique_ptr<Session> scan_batch(ScanDevice& device, std::string_view text, ScanParameters parameters,
                                    const CustomFieldNames& custom_names, ScannedLineIndexer& indexer,
                                    std::uint64_t& lines_before, std::uint64_t& operations_before,
                                    std::uint64_t& dependencies_before, std::vector<std::uint32_t>& root_counts) {
    device.load({const_cast<char*>(text.data()), text.size(), text.size()}, custom_names.names, custom_names.ranges);
    PageArray<std::uint32_t> first_lines;
    const auto line_count = count_lines(device, text, parameters, first_lines);
    if (line_count >= SCAN_NO_FAILURE) throw std::runtime_error("a batch has too many lines");
    parameters.line_count = static_cast<std::uint32_t>(line_count);
    const auto first_rank = indexer.get_closed_rank_count();
    ScannedLineIndex index;
    {
        PageArray<std::uint64_t> line_ends(line_count);
        line_ends[line_count - 1] = text.size();
        PageArray<ScannedLineKind> kinds(line_count);
        device.classify_lines(parameters, host_array(first_lines), host_array(line_ends), host_array(kinds));
        auto indexed = indexer.index({kinds.data(), kinds.size()}, {line_ends.data(), line_ends.size()}, text);
        if (!indexed) throw std::runtime_error(describe_line(lines_before + indexed.error()));
        index = std::move(*indexed);
    }
    const auto last_rank = indexer.get_closed_rank_count();
    const auto operation_count = index.operation_lines.size(), dependency_count = index.dependency_lines.size();
    if (indexer.get_first_operation(last_rank) != operations_before + operation_count)
        throw std::runtime_error("a batch ends inside a rank");
    parameters.operation_count = static_cast<std::uint32_t>(operation_count);
    parameters.dependency_count = static_cast<std::uint32_t>(dependency_count);
    parameters.num_ranks = indexer.get_num_ranks();
    const auto table_size = std::bit_ceil(std::max<std::size_t>(2 * operation_count, 2));
    if (table_size > std::size_t{1} << 32) throw std::runtime_error("a batch has too many operations");
    parameters.table_mask = static_cast<std::uint32_t>(table_size - 1);
    // Operations and dependencies are counted from the batch's first on the GPU.
    PageArray<std::uint32_t> rank_first_operations(parameters.num_ranks + std::size_t{1}); // By rank of the trace.
    const std::size_t rank_count = last_rank - first_rank;
    std::vector<std::uint64_t> first_operations(rank_count + 1), first_dependencies(rank_count + 1); // Of the batch.
    for (std::size_t rank = 0; rank <= rank_count; ++rank) {
        const auto of_trace = static_cast<std::uint32_t>(first_rank + rank);
        first_operations[rank] = indexer.get_first_operation(of_trace) - operations_before;
        first_dependencies[rank] = indexer.get_first_dependency(of_trace) - dependencies_before;
        rank_first_operations[of_trace] = static_cast<std::uint32_t>(first_operations[rank]);
    }
    // The device keeps the columns (resident_requested), so only their sizes matter.
    const auto kept = [](std::size_t bytes) { return HostArray{nullptr, bytes, bytes}; };
    const auto failed_line = device.read_operations(parameters, {
        .operation_lines = host_array(index.operation_lines),
        .operation_ranks = host_array(index.operation_ranks),
        .dependency_lines = host_array(index.dependency_lines),
        .dependency_ranks = host_array(index.dependency_ranks),
        .rank_first_operations = host_array(rank_first_operations),
        .types = kept(operation_count), .cpus = kept(operation_count), .nics = kept(operation_count),
        .peers = kept(operation_count * 4), .tags = kept(operation_count * 4), .sizes = kept(operation_count * 8),
        .custom_values = kept(operation_count * 8 * parameters.custom_count),
        .dependents = kept(dependency_count * 4), .prerequisites = kept(dependency_count * 4),
        .start_dependencies = kept(dependency_count),
    });
    if (failed_line != SCAN_NO_FAILURE) throw std::runtime_error(describe_line(lines_before + failed_line));
    root_counts.resize(last_rank);
    if (!device.keep_columns(first_operations.data(), first_dependencies.data(), static_cast<std::uint32_t>(rank_count),
                             root_counts.data() + first_rank))
        throw std::logic_error("the GPU did not keep the batch's columns");
    lines_before += line_count;
    operations_before += operation_count;
    dependencies_before += dependency_count;

    Columns columns;
    columns.num_ranks = static_cast<std::uint32_t>(rank_count);
    columns.operation_count = operation_count;
    columns.entry_count = dependency_count;
    columns.rank_first_operations = first_operations.data();
    columns.rank_first_entries = first_dependencies.data();
    columns.rank_root_counts = root_counts.data() + first_rank;
    columns.custom_count = parameters.custom_count;
    columns.any_value = SCAN_ANY;
    return std::make_unique<Session>(resident_scan(), columns);
}

ScannedTrace scan(const std::string& path, std::span<const FieldValueInfo> custom_fields,
                  const std::optional<std::filesystem::path>& directory, std::optional<std::uint64_t> memory_limit) {
    auto& batches = scanned_batches();
    batches = {};
    const auto device = create_gpu_scan_device();
    const MappedText mapped(path);
    const auto text = mapped.get_text();
    ScanParameters parameters{};
    const auto custom_names = set_custom_fields(custom_fields, parameters);
    const auto batch_bytes = get_batch_bytes(text, custom_fields.size(), memory_limit);
    scan_marks::mark("batch.start");
    ScannedLineIndexer indexer(std::min<std::uint64_t>(text.size(), std::numeric_limits<std::uint32_t>::max()));
    std::optional<GrowingColumns> columns;
    std::vector<std::byte> buffer;
    std::vector<std::uint32_t> root_counts;
    std::uint64_t lines = 0, operations = 0, dependencies = 0;
    for (std::uint64_t start = 0; start < text.size();) {
        const auto end = find_batch_end(text, start, batch_bytes);
        const bool whole = start == 0 && end == text.size();
        if (!whole && !columns) {
            if (!directory) throw std::runtime_error("more than one batch needs a temporary directory");
            columns.emplace(*directory, custom_fields.size());
        }
        batches.first_ranks.push_back(indexer.get_closed_rank_count());
        const auto operations_before = operations, dependencies_before = dependencies;
        auto session = scan_batch(*device, text.substr(start, end - start), parameters, custom_names, indexer, lines,
                                  operations, dependencies, root_counts);
        scan_marks::mark("batch.scanned");
        auto& distinct = batches.distinct.emplace_back(standard_field_count + custom_fields.size());
        for (std::uint32_t field = 0; field < distinct.size(); ++field)
            session->distinct_values(field < standard_field_count ? field + 1 : custom_source + (field - standard_field_count),
                                     distinct[field].values, distinct[field].wildcard);
        scan_marks::mark("batch.distinct");
        if (whole) {
            batches.session = std::move(session);
        } else {
            const auto operation_count = operations - operations_before, entry_count = dependencies - dependencies_before;
            const auto append = [&](GrowingColumn& to, Column column, std::uint64_t count) {
                to.append(*session, column, count, buffer);
            };
            append(columns->types, Column::Types, operation_count);
            append(columns->cpus, Column::Cpus, operation_count);
            append(columns->nics, Column::Nics, operation_count);
            append(columns->peers, Column::Peers, operation_count);
            append(columns->tags, Column::Tags, operation_count);
            append(columns->sizes, Column::Sizes, operation_count);
            append(columns->custom_values, Column::CustomValues, operation_count);
            append(columns->dependency_counts, Column::DependencyCounts, operation_count);
            append(columns->finish_dependent_counts, Column::FinishDependentCounts, operation_count);
            append(columns->start_dependent_counts, Column::StartDependentCounts, operation_count);
            append(columns->first_dependents, Column::FirstDependents, operation_count);
            append(columns->dependents, Column::Dependents, entry_count);
            scan_marks::mark("batch.columns_kept");
        }
        start = end;
    }
    auto ranks = indexer.finish();
    if (!ranks) throw std::runtime_error(describe_line(lines)); // A declared rank is missing.
    batches.first_ranks.push_back(ranks->num_ranks);

    ScannedTrace trace;
    trace.custom_types = get_custom_types(custom_fields);
    trace.num_ranks = ranks->num_ranks;
    trace.rank_first_operations = std::move(ranks->rank_first_operations);
    trace.rank_first_entries = std::move(ranks->rank_first_dependencies);
    trace.rank_root_counts = PageArray<std::uint32_t>(trace.num_ranks);
    std::ranges::copy(root_counts, trace.rank_root_counts.data());
    if (columns) {
        trace.types = columns->types.finish<std::uint8_t>();
        trace.cpus = columns->cpus.finish<std::uint8_t>();
        trace.nics = columns->nics.finish<std::uint8_t>();
        trace.peers = columns->peers.finish<std::uint32_t>();
        trace.tags = columns->tags.finish<std::uint32_t>();
        trace.sizes = columns->sizes.finish<std::uint64_t>();
        trace.custom_values = columns->custom_values.finish<std::uint64_t>();
        trace.dependency_counts = columns->dependency_counts.finish<std::uint32_t>();
        trace.finish_dependent_counts = columns->finish_dependent_counts.finish<std::uint32_t>();
        trace.start_dependent_counts = columns->start_dependent_counts.finish<std::uint32_t>();
        trace.first_dependents = columns->first_dependents.finish<std::uint32_t>();
        trace.dependents = columns->dependents.finish<std::uint32_t>();
    }
    return trace;
}

} // namespace

ScannedBatches& scanned_batches() {
    static ScannedBatches batches;
    return batches;
}

bool batches_requested() {
    const char* mode = std::getenv("TXT2BIN_GPU_WRITE");
    return mode && std::string_view(mode) == "batched";
}

std::expected<ScannedTrace, ScanFailure> scan_goal_in_batches(const std::string& path,
                                                              std::span<const FieldValueInfo> custom_fields,
                                                              const std::optional<std::filesystem::path>& directory,
                                                              std::optional<std::uint64_t> memory_limit) {
    try {
        return scan(path, custom_fields, directory, memory_limit);
    } catch (const std::exception& error) {
        scanned_batches() = {};
        release_resident_scan();
        return std::unexpected(ScanFailure{ScanFailure::Reason::Unreadable, error.what()});
    }
}

RankRange get_rank_range(const ScannedTrace& trace, std::uint32_t first_rank, std::uint32_t last_rank, bool with_data) {
    RankRange range;
    const auto first_operation = trace.rank_first_operations[first_rank], first_entry = trace.rank_first_entries[first_rank];
    for (auto rank = first_rank; rank <= last_rank; ++rank) {
        range.first_operations.push_back(trace.rank_first_operations[rank] - first_operation);
        range.first_entries.push_back(trace.rank_first_entries[rank] - first_entry);
    }
    auto& columns = range.columns;
    columns.num_ranks = last_rank - first_rank;
    columns.operation_count = range.first_operations.back();
    columns.entry_count = range.first_entries.back();
    columns.rank_first_operations = range.first_operations.data();
    columns.rank_first_entries = range.first_entries.data();
    columns.rank_root_counts = trace.rank_root_counts.data() + first_rank;
    columns.custom_count = static_cast<std::uint32_t>(trace.custom_types.size());
    columns.any_value = SCAN_ANY;
    columns.calculation_type = static_cast<std::uint8_t>(OperationType::Calculation);
    if (with_data) {
        columns.types = trace.types.data() + first_operation;
        columns.cpus = trace.cpus.data() + first_operation;
        columns.nics = trace.nics.data() + first_operation;
        columns.peers = trace.peers.data() + first_operation;
        columns.tags = trace.tags.data() + first_operation;
        columns.sizes = trace.sizes.data() + first_operation;
        columns.custom_values = trace.custom_values.data() + first_operation * columns.custom_count;
        columns.dependency_counts = trace.dependency_counts.data() + first_operation;
        columns.finish_dependent_counts = trace.finish_dependent_counts.data() + first_operation;
        columns.start_dependent_counts = trace.start_dependent_counts.data() + first_operation;
        columns.first_dependents = trace.first_dependents.data() + first_operation;
        columns.dependents = trace.dependents.data() + first_entry;
    }
    return range;
}

} // namespace traceschema::gpu_write
