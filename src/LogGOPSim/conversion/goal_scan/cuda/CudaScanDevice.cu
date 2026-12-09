// The scan device on CUDA. The kernels only hand their arguments to the scan_* functions in
// ScanKernels.h. The GPU has memory of its own, so each step copies its inputs to the GPU and its
// results back; the text and the line ends stay on the GPU between steps.
#include "conversion/goal_scan/ScanDevice.hpp"

#include <cuda_runtime.h>

#include <stdexcept>
#include <string>
#include <utility>

namespace traceschema::goal_scan {
namespace {

void check(cudaError_t status, const char* what) {
    if (status != cudaSuccess)
        throw std::runtime_error(std::string("the GPU failed to ") + what + ": " + cudaGetErrorString(status));
}

// Memory on the GPU.
class DeviceArray {
public:
    DeviceArray() = default;
    explicit DeviceArray(std::size_t bytes) { check(cudaMalloc(&data_, bytes ? bytes : 1), "allocate memory"); }
    DeviceArray(const void* host, std::size_t bytes) : DeviceArray(bytes) {
        if (bytes) check(cudaMemcpy(data_, host, bytes, cudaMemcpyHostToDevice), "copy to the GPU");
    }
    explicit DeviceArray(HostArray host) : DeviceArray(host.data, host.bytes) {}
    ~DeviceArray() {
        if (data_) cudaFree(data_);
    }
    DeviceArray(DeviceArray&& other) noexcept : data_(std::exchange(other.data_, nullptr)) {}
    DeviceArray& operator=(DeviceArray&& other) noexcept {
        std::swap(data_, other.data_);
        return *this;
    }

    template<class T>
    [[nodiscard]] T* as() const {
        return static_cast<T*>(data_);
    }
    void copy_to(HostArray host) const {
        if (host.bytes) check(cudaMemcpy(host.data, data_, host.bytes, cudaMemcpyDeviceToHost), "copy from the GPU");
    }

private:
    void* data_ = nullptr;
};

// One thread per chunk, line, operation or dependency; the scan_* functions skip threads past the
// count, which is below 2^32.
__device__ scan_u32 thread_index() {
    const unsigned long long index = static_cast<unsigned long long>(blockIdx.x) * blockDim.x + threadIdx.x;
    return index > 0xFFFFFFFFull ? 0xFFFFFFFFu : static_cast<scan_u32>(index);
}

__global__ void count_line_ends(const scan_u8* text, scan_u32* counts, ScanParameters parameters) {
    scan_count_line_ends(thread_index(), text, counts, parameters);
}

__global__ void find_line_ends(const scan_u8* text, const scan_u32* first_lines, scan_u64* line_ends,
                               ScanParameters parameters) {
    scan_find_line_ends(thread_index(), text, first_lines, line_ends, parameters);
}

__global__ void classify_lines(const scan_u8* text, const scan_u64* line_ends, scan_u8* kinds,
                               ScanParameters parameters) {
    scan_classify_line(thread_index(), text, line_ends, kinds, parameters);
}

__global__ void read_operations(ScanOperationArrays arrays, ScanOperationColumns columns, ScanParameters parameters,
                                ScanCustomFields fields) {
    scan_read_operation_line(thread_index(), arrays, columns, parameters, fields);
}

__global__ void insert_labels(ScanOperationArrays arrays, ScanParameters parameters) {
    scan_insert_label(thread_index(), arrays, parameters);
}

__global__ void resolve_dependencies(ScanOperationArrays arrays, ScanDependencyArrays dependencies,
                                     ScanParameters parameters) {
    scan_resolve_dependency(thread_index(), arrays, dependencies, parameters);
}

constexpr unsigned block_size = 256;

// Launches kernel on threads threads, if any.
template<class... KernelArguments, class... Arguments>
void launch(void (*kernel)(KernelArguments...), std::size_t threads, Arguments&&... arguments) {
    if (threads == 0) return;
    const auto blocks = static_cast<unsigned>((threads + block_size - 1) / block_size);
    kernel<<<blocks, block_size>>>(std::forward<Arguments>(arguments)...);
    check(cudaGetLastError(), "start a kernel");
}

void wait() {
    check(cudaDeviceSynchronize(), "run the kernels");
}

class CudaScanDevice final : public ScanDevice {
public:
    CudaScanDevice() {
        int devices = 0;
        if (cudaGetDeviceCount(&devices) != cudaSuccess || devices == 0) throw std::runtime_error("no CUDA GPU");
    }

    void load(HostArray text, const std::string& custom_names, const std::vector<std::uint32_t>& ranges) override {
        text_ = DeviceArray(text);
        custom_names_ = DeviceArray(custom_names.data(), custom_names.size());
        custom_ranges_ = DeviceArray(ranges.data(), ranges.size() * sizeof(std::uint32_t));
    }

    void count_line_ends(const ScanParameters& parameters, HostArray counts) override {
        DeviceArray device_counts(counts.bytes);
        launch(goal_scan::count_line_ends, parameters.chunk_count, text_.as<scan_u8>(), device_counts.as<scan_u32>(),
               parameters);
        wait();
        device_counts.copy_to(counts);
    }

    void classify_lines(const ScanParameters& parameters, HostArray first_lines, HostArray line_ends,
                        HostArray kinds) override {
        const DeviceArray device_first_lines(first_lines);
        // Holds the end of a last line without '\n', which the host set.
        line_ends_ = DeviceArray(line_ends);
        DeviceArray device_kinds(kinds.bytes);
        launch(goal_scan::find_line_ends, parameters.chunk_count, text_.as<scan_u8>(), device_first_lines.as<scan_u32>(),
               line_ends_.as<scan_u64>(), parameters);
        launch(goal_scan::classify_lines, parameters.line_count, text_.as<scan_u8>(), line_ends_.as<scan_u64>(),
               device_kinds.as<scan_u8>(), parameters);
        wait();
        line_ends_.copy_to(line_ends);
        device_kinds.copy_to(kinds);
    }

    std::uint32_t read_operations(const ScanParameters& parameters, const OperationStep& step) override {
        const DeviceArray operation_lines(step.operation_lines), operation_ranks(step.operation_ranks);
        const DeviceArray dependency_lines(step.dependency_lines), dependency_ranks(step.dependency_ranks);
        const DeviceArray rank_first_operations(step.rank_first_operations);
        DeviceArray label_lengths(std::size_t{parameters.operation_count} * sizeof(scan_u32));
        const std::size_t table_bytes = (std::size_t{parameters.table_mask} + 1) * sizeof(scan_u32);
        DeviceArray table(table_bytes);
        check(cudaMemset(table.as<void>(), 0, table_bytes), "clear memory");
        const std::uint32_t no_failure = SCAN_NO_FAILURE;
        const DeviceArray failed_line(&no_failure, sizeof no_failure);
        DeviceArray types(step.types.bytes), cpus(step.cpus.bytes), nics(step.nics.bytes), peers(step.peers.bytes),
            tags(step.tags.bytes), sizes(step.sizes.bytes), custom_values(step.custom_values.bytes);
        DeviceArray dependents(step.dependents.bytes), prerequisites(step.prerequisites.bytes),
            start_dependencies(step.start_dependencies.bytes);

        const ScanOperationArrays arrays{text_.as<scan_u8>(), line_ends_.as<scan_u64>(),
                                         operation_lines.as<scan_u32>(), operation_ranks.as<scan_u32>(),
                                         label_lengths.as<scan_u32>(), table.as<unsigned int>(),
                                         failed_line.as<unsigned int>()};
        const ScanOperationColumns columns{types.as<scan_u8>(), cpus.as<scan_u8>(), nics.as<scan_u8>(),
                                           peers.as<scan_u32>(), tags.as<scan_u32>(), sizes.as<scan_u64>(),
                                           custom_values.as<scan_u64>()};
        const ScanDependencyArrays dependencies{dependency_lines.as<scan_u32>(), dependency_ranks.as<scan_u32>(),
                                                rank_first_operations.as<scan_u32>(), dependents.as<scan_u32>(),
                                                prerequisites.as<scan_u32>(), start_dependencies.as<scan_u8>()};
        launch(goal_scan::read_operations, parameters.operation_count, arrays, columns, parameters, get_custom_fields());
        launch(goal_scan::insert_labels, parameters.operation_count, arrays, parameters);
        launch(goal_scan::resolve_dependencies, parameters.dependency_count, arrays, dependencies, parameters);
        wait();

        std::uint32_t failed = SCAN_NO_FAILURE;
        failed_line.copy_to({&failed, sizeof failed, sizeof failed});
        if (failed != SCAN_NO_FAILURE) return failed;
        types.copy_to(step.types);
        cpus.copy_to(step.cpus);
        nics.copy_to(step.nics);
        peers.copy_to(step.peers);
        tags.copy_to(step.tags);
        sizes.copy_to(step.sizes);
        custom_values.copy_to(step.custom_values);
        dependents.copy_to(step.dependents);
        prerequisites.copy_to(step.prerequisites);
        start_dependencies.copy_to(step.start_dependencies);
        return failed;
    }

private:
    DeviceArray text_, custom_names_, custom_ranges_, line_ends_;

    [[nodiscard]] ScanCustomFields get_custom_fields() const {
        return ScanCustomFields{custom_names_.as<scan_u8>(), custom_ranges_.as<scan_u32>()};
    }
};

} // namespace

std::unique_ptr<ScanDevice> create_gpu_scan_device() {
    return std::make_unique<CudaScanDevice>();
}

} // namespace traceschema::goal_scan
