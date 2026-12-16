// GPU passes (see GpuWritePass.hpp). Distinct values of a field: gather_values (one thread per
// operation: the value, and whether it counts), then CUB: select the flagged values, their maximum
// (how many bits to sort), radix sort, unique. Packing, three kernels over the whole trace at once:
//   pack_records   one thread per operation: its record, every field encoded (the record's bytes
//                  are its own, so plain byte stores into the zeroed output)
//   pack_appendix  one thread per dependency entry: the dependent's node index; neighbouring
//                  entries share bytes, so 32-bit atomicOr into the zeroed output
//   pack_roots     one thread per operation without dependencies: its node index at its position
//                  among its rank's roots (an exclusive scan of the root flags)
#include "conversion/goal_scan/cuda/GpuWritePass.hpp"

#include <cub/cub.cuh>
#include <cuda_runtime.h>

#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <stdexcept>
#include <string>
#include <vector>

namespace traceschema::gpu_write {
namespace {

void check(cudaError_t status, const char* what) {
    if (status != cudaSuccess) throw std::runtime_error(std::string("GPU write pass: ") + what + ": " + cudaGetErrorString(status));
}

enum : unsigned { encode_failed = 1, dependent_outside = 2, root_count_differs = 4 };

struct DeviceColumns {
    std::uint32_t num_ranks;
    std::uint64_t operation_count, entry_count;
    const std::uint64_t *rank_first_operations, *rank_first_entries;
    const std::uint32_t* rank_root_counts;
    const std::uint8_t *types, *cpus, *nics;
    const std::uint32_t *peers, *tags;
    const std::uint64_t *sizes, *custom_values;
    std::uint32_t custom_count;
    const std::uint32_t *dependency_counts, *finish_dependent_counts, *start_dependent_counts, *first_dependents;
    const std::uint32_t* dependents;
    std::uint32_t any_value;
    std::uint8_t calculation_type;
};

// Device buffers freed together.
class Buffers {
public:
    Buffers() = default;
    Buffers(const Buffers&) = delete;
    Buffers& operator=(const Buffers&) = delete;
    ~Buffers() { release(); }
    void release() {
        for (void* buffer : buffers_) cudaFree(buffer);
        buffers_.clear();
    }
    // Takes over memory allocated elsewhere (cudaMalloc).
    template<class T>
    const T* adopt(void* device) {
        if (device) buffers_.push_back(device);
        return static_cast<const T*>(device);
    }
    void* allocate(std::size_t bytes) {
        void* buffer = nullptr;
        check(cudaMalloc(&buffer, bytes ? bytes : 1), "allocate memory");
        buffers_.push_back(buffer);
        return buffer;
    }
    template<class T>
    const T* upload(const T* host, std::size_t count) {
        if (!host || count == 0) return nullptr;
        void* device = allocate(count * sizeof(T));
        check(cudaMemcpy(device, host, count * sizeof(T), cudaMemcpyHostToDevice), "copy to the GPU");
        return static_cast<const T*>(device);
    }

private:
    std::vector<void*> buffers_;
};

__device__ std::uint64_t global_index() {
    return static_cast<std::uint64_t>(blockIdx.x) * blockDim.x + threadIdx.x;
}

// The rank holding index: the last rank whose first index is <= index (empty ranks share it).
__device__ std::uint32_t find_rank(const std::uint64_t* firsts, std::uint32_t num_ranks, std::uint64_t index) {
    std::uint32_t low = 0, high = num_ranks - 1;
    while (low < high) {
        const std::uint32_t middle = low + (high - low + 1) / 2;
        if (firsts[middle] <= index) low = middle;
        else high = middle - 1;
    }
    return low;
}

__device__ std::uint64_t low_bits(std::uint64_t code, std::uint32_t count) {
    return count >= 64 ? code : code & ((std::uint64_t{1} << count) - 1);
}

// Into bytes this thread owns, which are zero: least significant bit first.
__device__ void store_bits(unsigned char* bytes, std::uint64_t bit_offset, std::uint32_t bit_count, std::uint64_t code) {
    code = low_bits(code, bit_count);
    std::uint64_t byte = bit_offset >> 3;
    std::uint32_t shift = static_cast<std::uint32_t>(bit_offset & 7);
    while (bit_count > 0) {
        const std::uint32_t take = min(bit_count, 8u - shift);
        bytes[byte] |= static_cast<unsigned char>(low_bits(code, take) << shift);
        code >>= take;
        bit_count -= take;
        shift = 0;
        ++byte;
    }
}

// Into bytes other threads share, which are zero: 32-bit atomicOr, little endian like the CPU's
// byte order. base is 4-byte aligned (cudaMalloc).
__device__ void or_bits(unsigned char* base, std::uint64_t bit_offset, std::uint32_t bit_count, std::uint64_t code) {
    code = low_bits(code, bit_count);
    while (bit_count > 0) {
        const std::uint64_t word = bit_offset >> 5;
        const std::uint32_t shift = static_cast<std::uint32_t>(bit_offset & 31);
        const std::uint32_t take = min(bit_count, 32u - shift);
        const auto part = static_cast<unsigned int>(low_bits(code, take));
        if (part) atomicOr(reinterpret_cast<unsigned int*>(base) + word, part << shift);
        code >>= take;
        bit_count -= take;
        bit_offset += take;
    }
}

__device__ bool signed_less(std::uint64_t left, std::uint64_t right) {
    return static_cast<long long>(left) < static_cast<long long>(right);
}

// As FieldEncoding::encode: false where the CPU encoder throws.
__device__ bool encode(const Field& field, std::uint64_t value, bool wildcard, std::uint64_t& code) {
    if (wildcard) {
        code = field.wildcard_code;
        return field.has_wildcard != 0;
    }
    if (field.dictionary) {
        std::uint64_t low = 0, high = field.value_count;
        while (low < high) {
            const std::uint64_t middle = low + (high - low) / 2;
            const bool less = field.is_signed ? signed_less(field.values[middle], value) : field.values[middle] < value;
            if (less) low = middle + 1;
            else high = middle;
        }
        code = low;
        return low < field.value_count && field.values[low] == value;
    }
    if (field.is_signed ? signed_less(value, field.base) : value < field.base) return false;
    code = value - field.base;
    return code <= field.maximum_code;
}

// An operation's value of a field as TraceAnalysis::observe_nodes sees it; false if it has none
// (calculations have no peer or tag). A peer or tag equal to any_value is a wildcard.
__device__ bool field_value(const DeviceColumns& c, std::uint32_t source, std::uint64_t operation,
                            std::uint64_t& value, bool& wildcard) {
    wildcard = false;
    switch (source) {
    case 1: value = c.types[operation]; return true;
    case 2:
    case 4:
        if (c.types[operation] == c.calculation_type) return false;
        value = source == 2 ? c.peers[operation] : c.tags[operation];
        wildcard = value == c.any_value;
        return true;
    case 3: value = c.sizes[operation]; return true;
    case 5: value = c.cpus[operation]; return true;
    case 6: value = c.nics[operation]; return true;
    case 7: value = c.dependency_counts[operation]; return true;
    case 8: value = c.finish_dependent_counts[operation]; return true;
    case 9: value = c.first_dependents[operation]; return true;
    case 10: value = c.start_dependent_counts[operation]; return true;
    case 11: value = std::uint64_t{c.first_dependents[operation]} + c.finish_dependent_counts[operation]; return true;
    default: value = c.custom_values[operation * c.custom_count + (source - custom_source)]; return true;
    }
}

__global__ void gather_values(DeviceColumns c, std::uint32_t source, std::uint64_t* values, std::uint8_t* flags,
                              unsigned* wildcard) {
    const std::uint64_t operation = global_index();
    if (operation >= c.operation_count) return;
    std::uint64_t value = 0;
    bool is_wildcard = false;
    const bool has = field_value(c, source, operation, value, is_wildcard);
    values[operation] = value;
    flags[operation] = has && !is_wildcard ? 1 : 0;
    // One atomic per warp that saw a wildcard.
    const unsigned saw = __ballot_sync(__activemask(), has && is_wildcard);
    if (saw && (threadIdx.x & 31) == static_cast<unsigned>(__ffs(saw) - 1)) atomicOr(wildcard, 1u);
}

__global__ void pack_records(DeviceColumns c, const Field* fields, unsigned field_count, std::uint64_t record_bytes,
                             const RankSlice* slices, unsigned char* out, unsigned* error) {
    const std::uint64_t operation = global_index();
    if (operation >= c.operation_count) return;
    const std::uint32_t rank = find_rank(c.rank_first_operations, c.num_ranks, operation);
    const std::uint64_t node = operation - c.rank_first_operations[rank];
    unsigned char* record = out + slices[rank].records + node * record_bytes;
    for (unsigned index = 0; index < field_count; ++index) {
        const Field& field = fields[index];
        if (field.bit_width == 0) continue;
        std::uint64_t value = 0, code = 0;
        bool wildcard = false;
        // Calculations have no peer or tag: RankPacker stores the first value, code 0.
        if (field_value(c, field.source, operation, value, wildcard) && !encode(field, value, wildcard, code)) {
            atomicOr(error, encode_failed);
            return;
        }
        store_bits(record, field.bit_offset, field.bit_width, code);
    }
}

__global__ void pack_appendix(DeviceColumns c, std::uint32_t index_bits, const RankSlice* slices, unsigned char* out,
                              unsigned* error) {
    const std::uint64_t entry = global_index();
    if (entry >= c.entry_count) return;
    const std::uint32_t rank = find_rank(c.rank_first_entries, c.num_ranks, entry);
    const std::uint64_t node_count = c.rank_first_operations[rank + 1] - c.rank_first_operations[rank];
    const std::uint32_t dependent = c.dependents[entry];
    if (dependent >= node_count) {
        atomicOr(error, dependent_outside);
        return;
    }
    const std::uint64_t local = entry - c.rank_first_entries[rank];
    or_bits(out, slices[rank].appendix * 8 + local * index_bits, index_bits, dependent);
}

__global__ void flag_roots(DeviceColumns c, std::uint32_t* flags) {
    const std::uint64_t operation = global_index();
    if (operation < c.operation_count) flags[operation] = c.dependency_counts[operation] == 0 ? 1u : 0u;
}

__global__ void pack_roots(DeviceColumns c, const std::uint32_t* positions, std::uint32_t index_bits,
                           const RankSlice* slices, unsigned char* out) {
    const std::uint64_t operation = global_index();
    if (operation >= c.operation_count || c.dependency_counts[operation] != 0) return;
    const std::uint32_t rank = find_rank(c.rank_first_operations, c.num_ranks, operation);
    const std::uint64_t first = c.rank_first_operations[rank];
    const std::uint64_t local = positions[operation] - positions[first];
    or_bits(out, slices[rank].roots * 8 + local * index_bits, index_bits, operation - first);
}

// Each rank's root count must be the scan's (RankPacker checks the same).
__global__ void check_roots(DeviceColumns c, const std::uint32_t* positions, std::uint32_t total, unsigned* error) {
    const std::uint64_t rank = global_index();
    if (rank >= c.num_ranks) return;
    const auto position = [&](std::uint64_t operation) {
        return operation < c.operation_count ? positions[operation] : total;
    };
    const std::uint32_t count = position(c.rank_first_operations[rank + 1]) - position(c.rank_first_operations[rank]);
    if (count != c.rank_root_counts[rank]) atomicOr(error, root_count_differs);
}

unsigned blocks(std::uint64_t threads, unsigned block) {
    return static_cast<unsigned>((threads + block - 1) / block);
}

double since(std::chrono::steady_clock::time_point start) {
    return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count();
}

// Resident lists, step 1, one thread per dependency: count it for its dependent and its
// prerequisite, and give it the sort key (prerequisite's operation, start flag).
__global__ void count_dependencies(std::uint64_t dependency_count, std::uint32_t num_ranks,
                                   const std::uint64_t* rank_first_operations, const std::uint64_t* rank_first_dependencies,
                                   const std::uint32_t* dependents, const std::uint32_t* prerequisites,
                                   const std::uint8_t* start_dependencies, std::uint32_t* dependency_counts,
                                   std::uint32_t* finish_counts, std::uint32_t* start_counts, std::uint64_t* keys,
                                   unsigned* error) {
    const std::uint64_t dependency = global_index();
    if (dependency >= dependency_count) return;
    const std::uint32_t rank = find_rank(rank_first_dependencies, num_ranks, dependency);
    const std::uint64_t first = rank_first_operations[rank], nodes = rank_first_operations[rank + 1] - first;
    const std::uint32_t dependent = dependents[dependency], prerequisite = prerequisites[dependency];
    if (dependent >= nodes || prerequisite >= nodes) {
        atomicOr(error, dependent_outside);
        keys[dependency] = 0;
        return;
    }
    const bool start = start_dependencies[dependency] != 0;
    atomicAdd(dependency_counts + first + dependent, 1u);
    atomicAdd((start ? start_counts : finish_counts) + first + prerequisite, 1u);
    keys[dependency] = (first + prerequisite) * 2 + (start ? 1 : 0);
}

__global__ void list_lengths(std::uint64_t operation_count, const std::uint32_t* finish_counts,
                             const std::uint32_t* start_counts, std::uint32_t* lengths) {
    const std::uint64_t operation = global_index();
    if (operation < operation_count) lengths[operation] = finish_counts[operation] + start_counts[operation];
}

// first_dependents is rank-local: the global position less the rank's first entry.
__global__ void set_first_dependents(std::uint64_t operation_count, std::uint32_t num_ranks,
                                     const std::uint64_t* rank_first_operations, const std::uint64_t* rank_first_dependencies,
                                     const std::uint32_t* positions, std::uint32_t* first_dependents) {
    const std::uint64_t operation = global_index();
    if (operation >= operation_count) return;
    const std::uint32_t rank = find_rank(rank_first_operations, num_ranks, operation);
    first_dependents[operation] = static_cast<std::uint32_t>(positions[operation] - rank_first_dependencies[rank]);
}

__global__ void flag_zero(std::uint64_t count, const std::uint32_t* values, std::uint32_t* flags) {
    const std::uint64_t index = global_index();
    if (index < count) flags[index] = values[index] == 0 ? 1u : 0u;
}

__global__ void count_per_rank(std::uint32_t num_ranks, std::uint64_t operation_count,
                               const std::uint64_t* rank_first_operations, const std::uint32_t* positions,
                               std::uint32_t total, std::uint32_t* counts) {
    const std::uint64_t rank = global_index();
    if (rank >= num_ranks) return;
    const auto position = [&](std::uint64_t operation) {
        return operation < operation_count ? positions[operation] : total;
    };
    counts[rank] = position(rank_first_operations[rank + 1]) - position(rank_first_operations[rank]);
}

void* device_zeroed(std::size_t bytes) {
    void* buffer = nullptr;
    check(cudaMalloc(&buffer, bytes ? bytes : 1), "allocate memory");
    check(cudaMemset(buffer, 0, bytes ? bytes : 1), "clear memory");
    return buffer;
}

void copy_back(void* host, const void* device, std::size_t bytes) {
    check(cudaMemcpy(host, device, bytes, cudaMemcpyDeviceToHost), "copy back");
}

} // namespace

ResidentScan& resident_scan() {
    static ResidentScan resident;
    return resident;
}

bool resident_requested() {
    const char* mode = std::getenv("TXT2BIN_GPU_WRITE");
    return mode && (std::string(mode) == "resident" || std::string(mode) == "batched");
}

void release_resident_scan() {
    auto& r = resident_scan();
    for (void* column : {r.types, r.cpus, r.nics, r.peers, r.tags, r.sizes, r.custom_values, r.dependents, r.prerequisites,
                         r.start_dependencies, r.dependency_counts, r.finish_dependent_counts, r.start_dependent_counts,
                         r.first_dependents, r.list_dependents})
        if (column) cudaFree(column);
    r = ResidentScan{};
}

std::uint64_t get_free_memory() {
    std::size_t free = 0, total = 0;
    check(cudaMemGetInfo(&free, &total), "read the free memory");
    return free;
}

void build_resident_lists(const std::uint64_t* rank_first_operations, const std::uint64_t* rank_first_dependencies,
                          std::uint32_t num_ranks, std::uint32_t* root_counts) {
    auto& r = resident_scan();
    const std::uint64_t operations = r.operation_count, dependencies = r.dependency_count;
    if (operations > 0x7fffffffu || dependencies > 0x7fffffffu)
        throw std::runtime_error("GPU passes: more than 2^31 - 1 operations or dependencies");
    Buffers buffers;
    const auto* first_operations = buffers.upload(rank_first_operations, num_ranks + std::size_t{1});
    const auto* first_dependencies = buffers.upload(rank_first_dependencies, num_ranks + std::size_t{1});
    auto* counts = static_cast<std::uint32_t*>(device_zeroed(operations * 4));
    r.dependency_counts = counts;
    auto* finish = static_cast<std::uint32_t*>(device_zeroed(operations * 4));
    r.finish_dependent_counts = finish;
    auto* start = static_cast<std::uint32_t*>(device_zeroed(operations * 4));
    r.start_dependent_counts = start;
    auto* first = static_cast<std::uint32_t*>(device_zeroed(operations * 4));
    r.first_dependents = first;
    auto* entries = static_cast<std::uint32_t*>(device_zeroed(dependencies * 4));
    r.list_dependents = entries;
    auto* error = static_cast<unsigned*>(buffers.allocate(sizeof(unsigned)));
    check(cudaMemset(error, 0, sizeof(unsigned)), "clear memory");
    auto* keys = static_cast<std::uint64_t*>(buffers.allocate(dependencies * 8));
    auto* sorted_keys = static_cast<std::uint64_t*>(buffers.allocate(dependencies * 8));
    auto* flags = static_cast<std::uint32_t*>(buffers.allocate((operations + 1) * 4));
    auto* positions = static_cast<std::uint32_t*>(buffers.allocate((operations + 1) * 4));
    auto* rank_counts = static_cast<std::uint32_t*>(buffers.allocate(num_ranks * std::size_t{4}));
    const int n_deps = static_cast<int>(dependencies), n_ops = static_cast<int>(operations);
    std::size_t temp_bytes = 0, bytes = 0;
    check(cub::DeviceRadixSort::SortPairs(nullptr, bytes, keys, sorted_keys, static_cast<const std::uint32_t*>(r.dependents),
                                          entries, n_deps), "size");
    temp_bytes = std::max(temp_bytes, bytes);
    check(cub::DeviceScan::ExclusiveSum(nullptr, bytes, flags, positions, n_ops), "size");
    temp_bytes = std::max(temp_bytes, bytes);
    void* temp = buffers.allocate(temp_bytes);

    constexpr unsigned block = 256;
    if (dependencies > 0) {
        count_dependencies<<<blocks(dependencies, block), block>>>(
            dependencies, num_ranks, first_operations, first_dependencies, static_cast<const std::uint32_t*>(r.dependents),
            static_cast<const std::uint32_t*>(r.prerequisites), static_cast<const std::uint8_t*>(r.start_dependencies),
            counts, finish, start, keys, error);
        // Stable: a node's finish dependents, then its start dependents, each in line order.
        const int end_bit = 64 - __builtin_clzll(2 * operations + 1);
        bytes = temp_bytes;
        check(cub::DeviceRadixSort::SortPairs(temp, bytes, keys, sorted_keys, static_cast<const std::uint32_t*>(r.dependents),
                                              entries, n_deps, 0, end_bit), "sort the dependencies");
    }
    std::uint32_t total = 0;
    if (operations > 0) {
        list_lengths<<<blocks(operations, block), block>>>(operations, finish, start, flags);
        bytes = temp_bytes;
        check(cub::DeviceScan::ExclusiveSum(temp, bytes, flags, positions, n_ops), "scan");
        set_first_dependents<<<blocks(operations, block), block>>>(operations, num_ranks, first_operations,
                                                                    first_dependencies, positions, first);
        flag_zero<<<blocks(operations, block), block>>>(operations, counts, flags);
        bytes = temp_bytes;
        check(cub::DeviceScan::ExclusiveSum(temp, bytes, flags, positions, n_ops), "scan");
        std::uint32_t last_position = 0, last_flag = 0;
        copy_back(&last_position, positions + operations - 1, sizeof last_position);
        copy_back(&last_flag, flags + operations - 1, sizeof last_flag);
        total = last_position + last_flag;
    }
    count_per_rank<<<blocks(num_ranks, block), block>>>(num_ranks, operations, first_operations, positions, total, rank_counts);
    check(cudaGetLastError(), "start the kernels");
    check(cudaDeviceSynchronize(), "build the dependency lists");
    unsigned failed = 0;
    copy_back(&failed, error, sizeof failed);
    if (failed) throw std::runtime_error("GPU lists: a dependency's node lies outside its rank");
    copy_back(root_counts, rank_counts, num_ranks * std::size_t{4});
    for (void** column : {&r.dependents, &r.prerequisites, &r.start_dependencies}) {
        cudaFree(*column);
        *column = nullptr;
    }
}

struct Session::State {
    Buffers columns;     // the uploaded columns
    Buffers scratch;     // distinct_values' buffers, freed by pack
    DeviceColumns c{};
    bool all_columns = false;
    std::uint64_t* values = nullptr;
    std::uint64_t* selected = nullptr;
    std::uint8_t* flags = nullptr;
    int* count = nullptr;
    unsigned* wildcard = nullptr;
    std::uint64_t* maximum = nullptr;
    void* temp = nullptr;
    std::size_t temp_bytes = 0;
};

Session::Session(const Columns& columns, const Field* fields, std::size_t field_count) : state_(new State) {
    const auto start = std::chrono::steady_clock::now();
    auto& s = *state_;
    const std::uint64_t operations = columns.operation_count, entries = columns.entry_count;
    if (operations > 0x7fffffffu || entries > 0x7fffffffu)
        throw std::runtime_error("GPU passes: more than 2^31 - 1 operations or dependencies");
    bool used[standard_field_count + 1] = {};
    s.all_columns = fields == nullptr;
    for (std::size_t index = 0; index < field_count; ++index)
        if (fields[index].bit_width > 0 && fields[index].source <= standard_field_count) used[fields[index].source] = true;
    if (s.all_columns)
        for (bool& use : used) use = true;
    const bool custom = columns.custom_count > 0;
    auto& b = s.columns;
    auto& c = s.c;
    c.num_ranks = columns.num_ranks;
    c.operation_count = operations;
    c.entry_count = entries;
    c.rank_first_operations = b.upload(columns.rank_first_operations, columns.num_ranks + std::size_t{1});
    c.rank_first_entries = b.upload(columns.rank_first_entries, columns.num_ranks + std::size_t{1});
    c.rank_root_counts = b.upload(columns.rank_root_counts, columns.num_ranks);
    c.types = b.upload(columns.types, operations);  // also tells calculations apart
    c.peers = used[2] ? b.upload(columns.peers, operations) : nullptr;
    c.sizes = used[3] ? b.upload(columns.sizes, operations) : nullptr;
    c.tags = used[4] ? b.upload(columns.tags, operations) : nullptr;
    c.cpus = used[5] ? b.upload(columns.cpus, operations) : nullptr;
    c.nics = used[6] ? b.upload(columns.nics, operations) : nullptr;
    c.dependency_counts = b.upload(columns.dependency_counts, operations);  // also finds the roots
    c.finish_dependent_counts = used[8] || used[11] ? b.upload(columns.finish_dependent_counts, operations) : nullptr;
    c.first_dependents = used[9] || used[11] ? b.upload(columns.first_dependents, operations) : nullptr;
    c.start_dependent_counts = used[10] ? b.upload(columns.start_dependent_counts, operations) : nullptr;
    c.custom_values = custom ? b.upload(columns.custom_values, operations * columns.custom_count) : nullptr;
    c.custom_count = columns.custom_count;
    c.dependents = b.upload(columns.dependents, entries);
    c.any_value = columns.any_value;
    c.calculation_type = columns.calculation_type;
    check(cudaDeviceSynchronize(), "upload");
    times.upload_ms += since(start);
}

Session::Session(ResidentScan& resident, const Columns& columns) : state_(new State) {
    const auto start = std::chrono::steady_clock::now();
    auto& s = *state_;
    if (!resident.filled || resident.dependents) throw std::logic_error("GPU passes: no resident columns with lists");
    s.all_columns = true;
    auto& b = s.columns;
    auto& c = s.c;
    c.num_ranks = columns.num_ranks;
    c.operation_count = resident.operation_count;
    c.entry_count = resident.dependency_count;
    c.rank_first_operations = b.upload(columns.rank_first_operations, columns.num_ranks + std::size_t{1});
    c.rank_first_entries = b.upload(columns.rank_first_entries, columns.num_ranks + std::size_t{1});
    c.rank_root_counts = b.upload(columns.rank_root_counts, columns.num_ranks);
    c.types = b.adopt<std::uint8_t>(resident.types);
    c.cpus = b.adopt<std::uint8_t>(resident.cpus);
    c.nics = b.adopt<std::uint8_t>(resident.nics);
    c.peers = b.adopt<std::uint32_t>(resident.peers);
    c.tags = b.adopt<std::uint32_t>(resident.tags);
    c.sizes = b.adopt<std::uint64_t>(resident.sizes);
    c.custom_values = b.adopt<std::uint64_t>(resident.custom_values);
    c.custom_count = columns.custom_count;
    c.dependency_counts = b.adopt<std::uint32_t>(resident.dependency_counts);
    c.finish_dependent_counts = b.adopt<std::uint32_t>(resident.finish_dependent_counts);
    c.start_dependent_counts = b.adopt<std::uint32_t>(resident.start_dependent_counts);
    c.first_dependents = b.adopt<std::uint32_t>(resident.first_dependents);
    c.dependents = b.adopt<std::uint32_t>(resident.list_dependents);
    c.any_value = columns.any_value;
    c.calculation_type = columns.calculation_type;
    resident = ResidentScan{};
    check(cudaDeviceSynchronize(), "upload");
    times.upload_ms += since(start);
}

Session::~Session() {
    delete state_;
}

void Session::distinct_values(std::uint32_t source, std::vector<std::uint64_t>& values, bool& wildcard) {
    auto& s = *state_;
    if (!s.all_columns) throw std::logic_error("GPU passes: distinct_values needs a session of every column");
    const auto start = std::chrono::steady_clock::now();
    values.clear();
    wildcard = false;
    const auto n = static_cast<int>(s.c.operation_count);
    if (n == 0) return;
    if (!s.values) {  // first call: buffers for every field
        auto& b = s.scratch;
        s.values = static_cast<std::uint64_t*>(b.allocate(std::size_t(n) * 8));
        s.selected = static_cast<std::uint64_t*>(b.allocate(std::size_t(n) * 8));
        s.flags = static_cast<std::uint8_t*>(b.allocate(std::size_t(n)));
        s.count = static_cast<int*>(b.allocate(sizeof(int)));
        s.wildcard = static_cast<unsigned*>(b.allocate(sizeof(unsigned)));
        s.maximum = static_cast<std::uint64_t*>(b.allocate(sizeof(std::uint64_t)));
        std::size_t bytes = 0;
        check(cub::DeviceSelect::Flagged(nullptr, bytes, s.values, s.flags, s.selected, s.count, n), "size");
        s.temp_bytes = std::max(s.temp_bytes, bytes);
        check(cub::DeviceReduce::Max(nullptr, bytes, s.selected, s.maximum, n), "size");
        s.temp_bytes = std::max(s.temp_bytes, bytes);
        check(cub::DeviceRadixSort::SortKeys(nullptr, bytes, s.selected, s.values, n), "size");
        s.temp_bytes = std::max(s.temp_bytes, bytes);
        check(cub::DeviceSelect::Unique(nullptr, bytes, s.values, s.selected, s.count, n), "size");
        s.temp_bytes = std::max(s.temp_bytes, bytes);
        s.temp = b.allocate(s.temp_bytes);
    }
    constexpr unsigned block = 256;
    check(cudaMemset(s.wildcard, 0, sizeof(unsigned)), "clear memory");
    gather_values<<<blocks(s.c.operation_count, block), block>>>(s.c, source, s.values, s.flags, s.wildcard);
    check(cudaGetLastError(), "start the kernel");
    std::size_t bytes = s.temp_bytes;
    check(cub::DeviceSelect::Flagged(s.temp, bytes, s.values, s.flags, s.selected, s.count, n), "select");
    int selected = 0;
    copy_back(&selected, s.count, sizeof selected);
    unsigned saw_wildcard = 0;
    copy_back(&saw_wildcard, s.wildcard, sizeof saw_wildcard);
    wildcard = saw_wildcard != 0;
    if (selected > 0) {
        // Sort only the bits the largest value has.
        bytes = s.temp_bytes;
        check(cub::DeviceReduce::Max(s.temp, bytes, s.selected, s.maximum, selected), "maximum");
        std::uint64_t maximum = 0;
        copy_back(&maximum, s.maximum, sizeof maximum);
        const int end_bit = maximum == 0 ? 1 : 64 - __builtin_clzll(maximum);
        bytes = s.temp_bytes;
        check(cub::DeviceRadixSort::SortKeys(s.temp, bytes, s.selected, s.values, selected, 0, end_bit), "sort");
        bytes = s.temp_bytes;
        check(cub::DeviceSelect::Unique(s.temp, bytes, s.values, s.selected, s.count, selected), "unique");
        int distinct = 0;
        copy_back(&distinct, s.count, sizeof distinct);
        values.resize(static_cast<std::size_t>(distinct));
        copy_back(values.data(), s.selected, values.size() * sizeof(std::uint64_t));
    }
    times.distinct_ms += since(start);
}

void Session::download(Column column, void* host, std::size_t bytes) const {
    const auto& c = state_->c;
    const void* device = nullptr;
    switch (column) {
    case Column::Types: device = c.types; break;
    case Column::Cpus: device = c.cpus; break;
    case Column::Nics: device = c.nics; break;
    case Column::Peers: device = c.peers; break;
    case Column::Tags: device = c.tags; break;
    case Column::Sizes: device = c.sizes; break;
    case Column::CustomValues: device = c.custom_values; break;
    case Column::DependencyCounts: device = c.dependency_counts; break;
    case Column::FinishDependentCounts: device = c.finish_dependent_counts; break;
    case Column::StartDependentCounts: device = c.start_dependent_counts; break;
    case Column::FirstDependents: device = c.first_dependents; break;
    case Column::Dependents: device = c.dependents; break;
    }
    if (bytes) copy_back(host, device, bytes);
}

void Session::pack(const Field* fields, std::size_t field_count, std::uint64_t record_bytes,
                   std::uint32_t node_index_bits, const RankSlice* slices, std::byte* out) {
    auto& s = *state_;
    const auto& c = s.c;
    if (c.num_ranks == 0) return;
    s.scratch.release();
    s.values = s.selected = nullptr;
    const auto start = std::chrono::steady_clock::now();
    const std::uint64_t operations = c.operation_count, entries = c.entry_count;
    const std::uint64_t out_bytes = slices[c.num_ranks - 1].end;
    Buffers buffers;
    std::vector<Field> device_fields(fields, fields + field_count);
    for (auto& field : device_fields)
        if (field.dictionary) field.values = buffers.upload(field.values, field.value_count);
    const Field* d_fields = buffers.upload(device_fields.data(), device_fields.size());
    const RankSlice* d_slices = buffers.upload(slices, c.num_ranks);
    auto* d_out = static_cast<unsigned char*>(buffers.allocate((out_bytes + 7) / 4 * 4));
    auto* d_error = static_cast<unsigned*>(buffers.allocate(sizeof(unsigned)));
    auto* d_flags = static_cast<std::uint32_t*>(buffers.allocate((operations + 1) * sizeof(std::uint32_t)));
    auto* d_positions = static_cast<std::uint32_t*>(buffers.allocate((operations + 1) * sizeof(std::uint32_t)));
    std::size_t scan_bytes = 0;
    check(cub::DeviceScan::ExclusiveSum(nullptr, scan_bytes, d_flags, d_positions, static_cast<int>(operations)), "size the scan");
    void* d_scan = buffers.allocate(scan_bytes);
    check(cudaMemset(d_out, 0, (out_bytes + 7) / 4 * 4), "clear memory");
    check(cudaMemset(d_error, 0, sizeof(unsigned)), "clear memory");

    constexpr unsigned block = 256;
    if (operations > 0) {
        pack_records<<<blocks(operations, block), block>>>(c, d_fields, static_cast<unsigned>(field_count), record_bytes,
                                                          d_slices, d_out, d_error);
        flag_roots<<<blocks(operations, block), block>>>(c, d_flags);
        check(cub::DeviceScan::ExclusiveSum(d_scan, scan_bytes, d_flags, d_positions, static_cast<int>(operations)), "scan");
        pack_roots<<<blocks(operations, block), block>>>(c, d_positions, node_index_bits, d_slices, d_out);
    }
    if (entries > 0)
        pack_appendix<<<blocks(entries, block), block>>>(c, node_index_bits, d_slices, d_out, d_error);
    check(cudaGetLastError(), "start the kernels");
    if (operations > 0) {
        std::uint32_t last_position = 0, last_flag = 0;
        copy_back(&last_position, d_positions + operations - 1, sizeof last_position);
        copy_back(&last_flag, d_flags + operations - 1, sizeof last_flag);
        check_roots<<<blocks(c.num_ranks, block), block>>>(c, d_positions, last_position + last_flag, d_error);
    }
    check(cudaDeviceSynchronize(), "run the kernels");
    times.kernels_ms += since(start);

    const auto download = std::chrono::steady_clock::now();
    unsigned error = 0;
    copy_back(&error, d_error, sizeof error);
    if (error & encode_failed) throw std::runtime_error("GPU write pass: a value does not fit its field's encoding");
    if (error & dependent_outside) throw std::runtime_error("GPU write pass: a dependency points outside its rank");
    if (error & root_count_differs) throw std::runtime_error("GPU write pass: a rank's root count does not match");
    check(cudaMemcpy(out, d_out, out_bytes, cudaMemcpyDeviceToHost), "copy the packed ranks back");
    times.download_ms += since(download);
}

} // namespace traceschema::gpu_write
