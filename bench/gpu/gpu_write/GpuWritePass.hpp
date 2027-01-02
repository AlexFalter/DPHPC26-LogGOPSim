// GPU passes for feature/disk-scan-conversion's txt2bin (experiment, not upstream).
// Copied into src/LogGOPSim/conversion/goal_scan/cuda/ by bench/gpu/gpu_write/apply.py.
//
// Session uploads a scanned trace's columns once. Then:
//   distinct_values  a field's distinct values, sorted, and whether it has a wildcard: all that
//                    the statistics and dictionary passes (TraceAnalysis) take from the field's
//                    values, since ranges, HyperLogLog sketches and collected values depend only
//                    on the set of values
//   pack             every rank packed exactly as RankPacker does on CPU threads: the node records
//                    (each field encoded by its offset, dictionary or renumbered encoding), then
//                    the rank's dependency appendix, then its root indices, all bit-packed least
//                    significant bit first
// Plain C++17 types only: nvcc compiles the device code as C++17, the caller is C++23.
#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

namespace traceschema::gpu_write {

// Field sources: the FieldId values 1..11 (Type .. StartDependentsIndex); custom field k is
// custom_source + k, in the order of the converter's custom field declarations.
constexpr std::uint32_t custom_source = 100;
constexpr std::uint32_t standard_field_count = 11;

struct Field {
    std::uint32_t source = 0;
    std::uint32_t bit_width = 0;
    std::uint64_t bit_offset = 0;
    std::uint32_t dictionary = 0;  // 1: the code is the value's index among values (dictionary or renumbered)
    std::uint32_t is_signed = 0;   // values are int64 bit patterns: signed order and range check
    std::uint64_t base = 0;        // offset encoding: code = value - base
    std::uint64_t maximum_code = 0;
    std::uint32_t has_wildcard = 0;
    std::uint64_t wildcard_code = 0;
    const std::uint64_t* values = nullptr;  // sorted dictionary values (host memory)
    std::uint64_t value_count = 0;
};

// The scanned trace's arrays (host memory, ScannedTrace's PageArrays).
struct Columns {
    std::uint32_t num_ranks = 0;
    std::uint64_t operation_count = 0, entry_count = 0;
    const std::uint64_t* rank_first_operations = nullptr;  // num_ranks + 1
    const std::uint64_t* rank_first_entries = nullptr;     // num_ranks + 1
    const std::uint32_t* rank_root_counts = nullptr;       // num_ranks
    const std::uint8_t *types = nullptr, *cpus = nullptr, *nics = nullptr;
    const std::uint32_t *peers = nullptr, *tags = nullptr;
    const std::uint64_t *sizes = nullptr, *custom_values = nullptr;
    std::uint32_t custom_count = 0;
    const std::uint32_t *dependency_counts = nullptr, *finish_dependent_counts = nullptr,
                        *start_dependent_counts = nullptr, *first_dependents = nullptr;
    const std::uint32_t* dependents = nullptr;  // entry_count
    std::uint32_t any_value = 0;                // wildcard peer/tag in the columns
    std::uint8_t calculation_type = 3;          // types[] code of a calculation
};

// Where a rank's parts start in the output, in bytes; end is where the next rank starts.
struct RankSlice {
    std::uint64_t records = 0, appendix = 0, roots = 0, end = 0;
};

// Milliseconds, summed over the session's calls.
struct Times {
    double upload_ms = 0;    // context (if new), allocation, columns to the GPU
    double distinct_ms = 0;  // distinct_values: kernels, sorts, values back
    double kernels_ms = 0;   // pack: dictionaries to the GPU, kernels
    double download_ms = 0;  // pack: packed ranks back
};

// Columns the CUDA scan left on the GPU (TXT2BIN_GPU_WRITE=resident): device memory, owned here
// until a Session adopts it. CudaScanDevice::read_operations fills the scan's columns instead of
// copying them back; build_resident_lists then builds the dependency lists from them.
struct ResidentScan {
    bool filled = false;
    std::uint64_t operation_count = 0, dependency_count = 0;
    void *types = nullptr, *cpus = nullptr, *nics = nullptr, *peers = nullptr, *tags = nullptr, *sizes = nullptr,
         *custom_values = nullptr;
    // By dependency (line order): the dependent and the prerequisite (node indices in their rank),
    // and whether it is a start dependency. Freed by build_resident_lists.
    void *dependents = nullptr, *prerequisites = nullptr, *start_dependencies = nullptr;
    // By operation, and the list entries: as ScannedTrace's (collect_dependency_lists).
    void *dependency_counts = nullptr, *finish_dependent_counts = nullptr, *start_dependent_counts = nullptr,
         *first_dependents = nullptr, *list_dependents = nullptr;
};
ResidentScan& resident_scan();
// Frees what a scan that failed left on the GPU.
void release_resident_scan();
// TXT2BIN_GPU_WRITE=resident, or batched, which scans batch after batch this way.
bool resident_requested();
// The GPU's free memory in bytes.
std::uint64_t get_free_memory();
// As collect_dependency_lists on the host, from the resident scan's dependencies: every
// operation's counts and first entry and the list entries (finish dependents, then start
// dependents, each in line order), on the GPU; root_counts[rank] (host) gets each rank's operations
// without dependencies. Throws std::runtime_error if a node index lies outside its rank.
void build_resident_lists(const std::uint64_t* rank_first_operations, const std::uint64_t* rank_first_dependencies,
                          std::uint32_t num_ranks, std::uint32_t* root_counts);

enum class Column {
    Types, Cpus, Nics, Peers, Tags, Sizes, CustomValues, DependencyCounts, FinishDependentCounts, StartDependentCounts,
    FirstDependents, Dependents
};

class Session {
public:
    // Uploads the columns pack needs for these fields, or every column if fields is null (for
    // distinct_values). The columns are not used after this.
    Session(const Columns& columns, const Field* fields = nullptr, std::size_t field_count = 0);
    // Adopts the resident scan's columns and lists (resident.filled, after build_resident_lists);
    // of columns, only the rank arrays (host) and the scalars are used.
    Session(ResidentScan& resident, const Columns& columns);
    ~Session();
    Session(const Session&) = delete;
    Session& operator=(const Session&) = delete;

    // The sorted (as unsigned) distinct values a field has, as TraceAnalysis::observe_nodes sees
    // them: calculations have no peer or tag, and a peer or tag equal to any_value is a wildcard,
    // not a value. Needs a session of every column.
    void distinct_values(std::uint32_t source, std::vector<std::uint64_t>& values, bool& wildcard);

    // Copies one column back: all of its bytes.
    void download(Column column, void* host, std::size_t bytes) const;

    // Packs all ranks into out (slices[num_ranks - 1].end bytes). Throws std::runtime_error if a
    // value does not fit its encoding, a dependent lies outside its rank or a rank's root count
    // differs from the scan's.
    void pack(const Field* fields, std::size_t field_count, std::uint64_t record_bytes, std::uint32_t node_index_bits,
              const RankSlice* slices, std::byte* out);

    Times times;

private:
    struct State;
    State* state_;
};

} // namespace traceschema::gpu_write
