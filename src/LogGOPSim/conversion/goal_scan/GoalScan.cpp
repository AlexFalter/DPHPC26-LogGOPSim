#include "conversion/goal_scan/GoalScan.hpp"
#include "conversion/goal_scan/ScanDevice.hpp"
#include "goal_parsing/Goal.hpp"

#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#include <algorithm>
#include <bit>
#include <exception>
#include <limits>
#include <stdexcept>
#include <utility>

namespace traceschema {
namespace {

static_assert(SCAN_TYPE_SEND == std::to_underlying(OperationType::Send));
static_assert(SCAN_TYPE_RECEIVE == std::to_underlying(OperationType::Receive));
static_assert(SCAN_TYPE_CALCULATION == std::to_underlying(OperationType::Calculation));
static_assert(SCAN_ANY == Node::any_source && SCAN_ANY == Node::any_tag);

constexpr std::uint64_t chunk_size = 4096;
static_assert(chunk_size % 8 == 0, "the line ends are searched 8 bytes at a time");

// The input file, mapped read-only in whole pages, so that the CPU or a GPU sharing memory with
// the host reads it in place.
class MappedText {
public:
    explicit MappedText(const std::string& path) {
        const int file = open(path.c_str(), O_RDONLY);
        if (file < 0) throw std::runtime_error("cannot open the input");
        struct stat status {};
        if (fstat(file, &status) != 0 || !S_ISREG(status.st_mode) || status.st_size == 0) {
            close(file);
            throw std::runtime_error("the input is not a non-empty regular file");
        }
        size_ = static_cast<std::size_t>(status.st_size);
        const auto page = static_cast<std::size_t>(getpagesize());
        mapped_bytes_ = (size_ + page - 1) / page * page;
        void* memory = mmap(nullptr, mapped_bytes_, PROT_READ, MAP_PRIVATE, file, 0);
        close(file);
        if (memory == MAP_FAILED) throw std::runtime_error("cannot map the input");
        data_ = static_cast<char*>(memory);
    }
    ~MappedText() { munmap(data_, mapped_bytes_); }
    MappedText(const MappedText&) = delete;
    MappedText& operator=(const MappedText&) = delete;

    [[nodiscard]] std::string_view get_text() const { return {data_, size_}; }
    [[nodiscard]] goal_scan::HostArray get_array() const { return {data_, size_, mapped_bytes_}; }

private:
    char* data_ = nullptr;
    std::size_t size_ = 0, mapped_bytes_ = 0;
};

template<class T>
goal_scan::HostArray host_array(const PageArray<T>& array) {
    return {array.data(), array.size() * sizeof(T), array.get_capacity_bytes()};
}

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

// An input too large for the scan.
class TooLarge : public std::runtime_error {
public:
    using std::runtime_error::runtime_error;
};

// The text's lines, extrapolated from its first sample_bytes.
std::uint64_t estimate_line_count(std::string_view text, std::size_t sample_bytes) {
    const auto sample = text.substr(0, sample_bytes);
    const auto sample_lines = static_cast<double>(std::ranges::count(sample, '\n') + 1);
    return static_cast<std::uint64_t>(sample_lines * static_cast<double>(text.size()) / static_cast<double>(sample.size()));
}

std::string describe_megabytes(std::uint64_t bytes) {
    return std::to_string((bytes + 999'999) / 1'000'000) + " MB";
}

std::string describe_line(std::uint64_t line) {
    return "the scan does not read line " + std::to_string(line + 1) + " of the input";
}

ScannedTrace scan(const std::string& path, std::span<const FieldValueInfo> custom_fields, ScanProcessor processor,
                  int threads, std::optional<std::uint64_t> memory_limit) {
    if (custom_fields.size() > SCAN_MAX_CUSTOM_FIELDS)
        throw std::runtime_error("the scan reads at most " + std::to_string(SCAN_MAX_CUSTOM_FIELDS) + " custom fields");
    const auto device = processor == ScanProcessor::Cpu ? goal_scan::create_cpu_scan_device(threads)
                                                        : goal_scan::create_gpu_scan_device();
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

    ScanParameters parameters{.text_size = text.size(), .chunk_size = chunk_size,
                              .custom_count = static_cast<std::uint32_t>(custom_fields.size())};
    ScannedTrace trace;
    std::string custom_names;
    std::vector<std::uint32_t> custom_ranges;
    for (std::size_t field = 0; field < custom_fields.size(); ++field) {
        const auto& name = std::get<std::string>(custom_fields[field].field);
        custom_ranges.insert(custom_ranges.end(), {static_cast<std::uint32_t>(custom_names.size()),
                                                   static_cast<std::uint32_t>(name.size())});
        custom_names += name;
        trace.custom_types.push_back(custom_fields[field].type);
        if (custom_fields[field].type == FieldType::SignedInteger)
            (field < 32 ? parameters.custom_signed_mask_low : parameters.custom_signed_mask_high) |=
                std::uint32_t{1} << (field % 32);
    }
    device->load(mapped.get_array(), custom_names, custom_ranges);

    // Lines: count the line ends in each chunk, then let each chunk write its own.
    const auto chunk_count = (text.size() + chunk_size - 1) / chunk_size;
    if (chunk_count > std::numeric_limits<std::uint32_t>::max()) throw TooLarge("the input is too large");
    parameters.chunk_count = static_cast<std::uint32_t>(chunk_count);
    PageArray<std::uint32_t> first_lines(chunk_count);
    device->count_line_ends(parameters, host_array(first_lines));
    std::uint64_t line_ends_before = 0;
    for (std::size_t chunk = 0; chunk < chunk_count; ++chunk)
        line_ends_before += std::exchange(first_lines[chunk], static_cast<std::uint32_t>(line_ends_before));
    // The parser ends the input with a line end if it lacks one.
    const auto line_count = line_ends_before + (text.back() != '\n');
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
