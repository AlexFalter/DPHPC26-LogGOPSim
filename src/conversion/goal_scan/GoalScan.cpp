#include "conversion/goal_scan/GoalScan.hpp"
#include "conversion/goal_scan/ScanInput.hpp"
#include "conversion/goal_parsing/Goal.hpp"

#include <algorithm>
#include <bit>
#include <exception>
#include <stdexcept>
#include <utility>

namespace traceschema {
namespace {

using namespace goal_scan;

static_assert(SCAN_TYPE_SEND == std::to_underlying(OperationType::Send));
static_assert(SCAN_TYPE_RECEIVE == std::to_underlying(OperationType::Receive));
static_assert(SCAN_TYPE_CALCULATION == std::to_underlying(OperationType::Calculation));
static_assert(SCAN_ANY == Node::any_source && SCAN_ANY == Node::any_tag);

// An upper bound on the memory the scan needs per line, besides the text: the line's end and kind
// and its entry in the index, plus either an operation's columns and its share of the label table
// (bit_ceil(2 * operations) slots of 4 bytes, so at most four per operation) or a dependency's.
std::uint64_t get_max_bytes_per_line(std::size_t custom_count) {
    constexpr std::uint64_t line = sizeof(std::uint64_t) + sizeof(ScannedLineKind) + 2 * sizeof(std::uint32_t);
    const std::uint64_t operation = 3 * sizeof(std::uint8_t) + 2 * sizeof(std::uint32_t) +
                                    (1 + custom_count) * sizeof(std::uint64_t) + 4 * sizeof(std::uint32_t);
    constexpr std::uint64_t dependency = 2 * sizeof(std::uint32_t) + sizeof(std::uint8_t);
    return line + std::max(operation, dependency);
}

// The text's lines, extrapolated from its first sample_bytes.
std::uint64_t estimate_line_count(std::string_view text, std::size_t sample_bytes) {
    const auto sample = text.substr(0, sample_bytes);
    const auto sample_lines = static_cast<double>(std::ranges::count(sample, '\n') + 1);
    return static_cast<std::uint64_t>(sample_lines * static_cast<double>(text.size()) / static_cast<double>(sample.size()));
}

ScannedTrace scan(const std::string& path, std::span<const FieldValueInfo> custom_fields, ScanProcessor processor,
                  int threads, std::optional<std::uint64_t> memory_limit) {
    const auto device = processor == ScanProcessor::Cpu ? create_cpu_scan_device(threads) : create_gpu_scan_device();
    const MappedText mapped(path);
    const auto text = mapped.get_text();
    const auto bytes_per_line = get_max_bytes_per_line(custom_fields.size());
    // Counting the lines reads the whole text, so an input whose start shows that it is far too
    // large is given up before; twice the limit leaves room for lines that grow longer later.
    constexpr std::size_t sample_bytes = std::size_t{64} << 20;
    if (const auto lines = estimate_line_count(text, sample_bytes); text.size() > sample_bytes) {
        if (lines / 2 >= SCAN_NO_FAILURE) throw TooLarge("the input has too many lines, judging by its first 64 MiB");
        if (memory_limit && lines * bytes_per_line / 2 > *memory_limit)
            throw TooLarge("its columns would need about " + describe_megabytes(lines * bytes_per_line) +
                           " of memory, judging by its first 64 MiB, more than the " + describe_megabytes(*memory_limit) +
                           " it may use");
    }

    ScanParameters parameters{};
    const auto custom_names = set_custom_fields(custom_fields, parameters);
    ScannedTrace trace;
    trace.custom_types = get_custom_types(custom_fields);
    device->load(mapped.get_array(), custom_names.names, custom_names.ranges);

    // Lines: count the line ends in each chunk, then let each chunk write its own.
    PageArray<std::uint32_t> first_lines;
    const auto line_count = count_lines(*device, text, parameters, first_lines);
    if (line_count >= SCAN_NO_FAILURE) throw TooLarge("the input has too many lines");
    if (const auto needed = line_count * bytes_per_line; memory_limit && needed > *memory_limit)
        throw TooLarge("its columns could need up to " + describe_megabytes(needed) + " of memory, more than the " +
                                 describe_megabytes(*memory_limit) + " it may use");
    parameters.line_count = static_cast<std::uint32_t>(line_count);
    ScannedDependencies dependencies;
    PageArray<std::uint64_t> rank_first_dependencies;
    // The lines, their index and the label table are freed before the dependency lists are
    // collected, which need less.
    {
        PageArray<std::uint64_t> line_ends(line_count);
        line_ends[line_count - 1] = text.size();
        PageArray<ScannedLineKind> kinds(line_count);
        device->classify_lines(parameters, host_array(first_lines), host_array(line_ends), host_array(kinds));
        first_lines = {};

        // Ranks: which lines are whose operations and dependencies.
        auto indexed = index_scanned_lines({kinds.data(), kinds.size()}, {line_ends.data(), line_ends.size()}, text);
        if (!indexed) throw std::runtime_error(describe_line(indexed.error()));
        const auto& index = indexed->lines;
        auto& ranks = indexed->ranks;
        const auto operation_count = index.operation_lines.size(), dependency_count = index.dependency_lines.size();
        parameters.operation_count = static_cast<std::uint32_t>(operation_count);
        parameters.dependency_count = static_cast<std::uint32_t>(dependency_count);
        parameters.num_ranks = ranks.num_ranks;
        // The label table: open addressing, at most half full.
        const auto table_size = std::bit_ceil(std::max<std::size_t>(2 * operation_count, 2));
        if (table_size > std::size_t{1} << 32) throw TooLarge("the input has too many operations");
        parameters.table_mask = static_cast<std::uint32_t>(table_size - 1);
        // The kernels count operations in 32 bits.
        PageArray<std::uint32_t> rank_first_operations(ranks.num_ranks + std::size_t{1});
        for (std::uint32_t rank = 0; rank <= ranks.num_ranks; ++rank)
            rank_first_operations[rank] = static_cast<std::uint32_t>(ranks.rank_first_operations[rank]);

        // Operations and dependencies.
        trace.num_ranks = ranks.num_ranks;
        trace.rank_first_operations = std::move(ranks.rank_first_operations);
        trace.types = PageArray<std::uint8_t>(operation_count);
        trace.cpus = PageArray<std::uint8_t>(operation_count);
        trace.nics = PageArray<std::uint8_t>(operation_count);
        trace.peers = PageArray<std::uint32_t>(operation_count);
        trace.tags = PageArray<std::uint32_t>(operation_count);
        trace.sizes = PageArray<std::uint64_t>(operation_count);
        trace.custom_values = PageArray<std::uint64_t>(operation_count * custom_fields.size());
        dependencies.dependents = PageArray<std::uint32_t>(dependency_count);
        dependencies.prerequisites = PageArray<std::uint32_t>(dependency_count);
        dependencies.start_dependencies = PageArray<std::uint8_t>(dependency_count);
        const auto failed_line = device->read_operations(parameters, {
            .operation_lines = host_array(index.operation_lines),
            .operation_ranks = host_array(index.operation_ranks),
            .dependency_lines = host_array(index.dependency_lines),
            .dependency_ranks = host_array(index.dependency_ranks),
            .rank_first_operations = host_array(rank_first_operations),
            .types = host_array(trace.types),
            .cpus = host_array(trace.cpus),
            .nics = host_array(trace.nics),
            .peers = host_array(trace.peers),
            .tags = host_array(trace.tags),
            .sizes = host_array(trace.sizes),
            .custom_values = host_array(trace.custom_values),
            .dependents = host_array(dependencies.dependents),
            .prerequisites = host_array(dependencies.prerequisites),
            .start_dependencies = host_array(dependencies.start_dependencies),
        });
        if (failed_line != SCAN_NO_FAILURE) throw std::runtime_error(describe_line(failed_line));
        rank_first_dependencies = std::move(ranks.rank_first_dependencies);
    }
    collect_dependency_lists(trace, dependencies, {rank_first_dependencies.data(), trace.num_ranks + std::size_t{1}});
    return trace;
}

} // namespace

std::expected<ScannedTrace, ScanFailure> scan_goal(const std::string& path, std::span<const FieldValueInfo> custom_fields,
                                                   ScanProcessor processor, int threads,
                                                   std::optional<std::uint64_t> memory_limit) {
    try {
        return scan(path, custom_fields, processor, threads, memory_limit);
    } catch (const TooLarge& error) {
        return std::unexpected(ScanFailure{ScanFailure::Reason::TooLarge, error.what()});
    } catch (const std::exception& error) {
        return std::unexpected(ScanFailure{ScanFailure::Reason::Unreadable, error.what()});
    }
}

} // namespace traceschema
