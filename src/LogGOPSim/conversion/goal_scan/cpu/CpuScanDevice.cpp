#define SCAN_KERNELS_ON_CPU // Before ScanDevice.hpp includes ScanKernels.h.
#include "conversion/goal_scan/cpu/CpuScanDevice.hpp"

#include <bit>
#include <vector>

namespace traceschema::goal_scan {
namespace {

static_assert(std::endian::native == std::endian::little, "the line ends are searched in little-endian words");

// Kernels are cheap per item, so each thread takes contiguous blocks of them.
constexpr int items_per_block = 4096;

template<class T>
T* as(HostArray array) {
    return static_cast<T*>(array.data);
}

ScanOperationColumns get_columns(const OperationStep& step) {
    return {as<scan_u8>(step.types), as<scan_u8>(step.cpus), as<scan_u8>(step.nics), as<scan_u32>(step.peers),
            as<scan_u32>(step.tags), as<scan_u64>(step.sizes), as<scan_u64>(step.custom_values)};
}

} // namespace

void CpuScanDevice::load(HostArray text, const std::string& custom_names, const std::vector<std::uint32_t>& ranges) {
    text_ = as<const scan_u8>(text);
    custom_names_ = custom_names;
    custom_ranges_ = ranges;
}

void CpuScanDevice::count_line_ends(const ScanParameters& parameters, HostArray counts) {
    auto* chunk_counts = as<scan_u32>(counts);
#pragma omp parallel for schedule(static) num_threads(threads_)
    for (scan_u32 chunk = 0; chunk < parameters.chunk_count; ++chunk)
        scan_count_line_ends(chunk, text_, chunk_counts, parameters);
}

void CpuScanDevice::classify_lines(const ScanParameters& parameters, HostArray first_lines, HostArray line_ends,
                                   HostArray kinds) {
    line_ends_ = as<scan_u64>(line_ends);
    auto* line_kinds = as<scan_u8>(kinds);
#pragma omp parallel num_threads(threads_)
    {
#pragma omp for schedule(static)
        for (scan_u32 chunk = 0; chunk < parameters.chunk_count; ++chunk)
            scan_find_line_ends(chunk, text_, as<const scan_u32>(first_lines), line_ends_, parameters);
        // The implicit barrier: every line end is known before the lines are classified.
#pragma omp for schedule(static, items_per_block)
        for (scan_u32 line = 0; line < parameters.line_count; ++line)
            scan_classify_line(line, text_, line_ends_, line_kinds, parameters);
    }
}

std::uint32_t CpuScanDevice::read_operations(const ScanParameters& parameters, const OperationStep& step) {
    std::vector<scan_u32> label_lengths(parameters.operation_count);
    std::vector<unsigned int> table(std::size_t{parameters.table_mask} + 1);
    unsigned int failed_line = SCAN_NO_FAILURE;
    const ScanOperationArrays arrays{text_, line_ends_, as<const scan_u32>(step.operation_lines),
                                     as<const scan_u32>(step.operation_ranks), label_lengths.data(),
                                     table.data(), &failed_line};
    const auto columns = get_columns(step);
    const ScanDependencyArrays dependencies{as<const scan_u32>(step.dependency_lines),
                                            as<const scan_u32>(step.dependency_ranks),
                                            as<const scan_u32>(step.rank_first_operations),
                                            as<scan_u32>(step.dependents), as<scan_u32>(step.prerequisites),
                                            as<scan_u8>(step.start_dependencies)};
    const ScanCustomFields fields{reinterpret_cast<const scan_u8*>(custom_names_.data()), custom_ranges_.data()};
    // The implicit barriers order the kernels: labels are inserted once read, and looked up
    // once all are inserted.
#pragma omp parallel num_threads(threads_)
    {
#pragma omp for schedule(static, items_per_block)
        for (scan_u32 operation = 0; operation < parameters.operation_count; ++operation)
            scan_read_operation_line(operation, arrays, columns, parameters, fields);
#pragma omp for schedule(static, items_per_block)
        for (scan_u32 operation = 0; operation < parameters.operation_count; ++operation)
            scan_insert_label(operation, arrays, parameters);
#pragma omp for schedule(static, items_per_block)
        for (scan_u32 dependency = 0; dependency < parameters.dependency_count; ++dependency)
            scan_resolve_dependency(dependency, arrays, dependencies, parameters);
    }
    return failed_line;
}

std::uint32_t CpuScanDevice::read_operation_columns(const ScanParameters& parameters, const OperationStep& step,
                                                   std::span<ScannedLabel> labels) {
    std::vector<scan_u32> label_lengths(parameters.operation_count);
    unsigned int failed_line = SCAN_NO_FAILURE;
    const ScanOperationArrays arrays{text_, line_ends_, as<const scan_u32>(step.operation_lines),
                                     as<const scan_u32>(step.operation_ranks), label_lengths.data(), nullptr,
                                     &failed_line};
    const auto columns = get_columns(step);
    const ScanCustomFields fields{reinterpret_cast<const scan_u8*>(custom_names_.data()), custom_ranges_.data()};
#pragma omp parallel for schedule(static, items_per_block) num_threads(threads_)
    for (scan_u32 operation = 0; operation < parameters.operation_count; ++operation) {
        scan_read_operation_line(operation, arrays, columns, parameters, fields);
        const auto length = label_lengths[operation];
        labels[operation] = {length == 0 ? 0 : scan_label_start(arrays, operation), length};
    }
    return failed_line;
}

void CpuScanDevice::read_dependency_lines(const ScanParameters& parameters, HostArray dependency_lines,
                                          std::span<ScannedDependencyLine> lines) {
    const auto* line_indices = as<const scan_u32>(dependency_lines);
#pragma omp parallel for schedule(static, items_per_block) num_threads(threads_)
    for (scan_u32 dependency = 0; dependency < parameters.dependency_count; ++dependency) {
        ScanCursor cursor = scan_open_line(text_, line_ends_, line_indices[dependency]);
        const ScanLine line = scan_read_line(cursor);
        lines[dependency] = {{line.label_start, line.label_length},
                             {line.prerequisite_start, line.prerequisite_length},
                             line.start_dependency};
    }
}

std::unique_ptr<ScanDevice> create_cpu_scan_device(int threads) {
    return std::make_unique<CpuScanDevice>(threads);
}

} // namespace traceschema::goal_scan
