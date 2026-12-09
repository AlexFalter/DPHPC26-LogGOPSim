#ifndef LOGGOPSIM_SCANDEVICE_HPP
#define LOGGOPSIM_SCANDEVICE_HPP

// What the scan of a GOAL text runs on: CPU threads (cpu/), or a GPU through Metal (metal/) or
// CUDA (cuda/); GoalScan.cpp runs the scan. Only C++17 here, so that every GPU compiler reads it.
#include "conversion/goal_scan/ScanKernels.h"

#include <cstddef>
#include <cstdint>
#include <memory>
#include <string>
#include <vector>

namespace traceschema::goal_scan {

// Host memory a device reads or fills: whole, page-aligned pages, which the CPU and a GPU that
// shares memory with the host (Metal) use in place.
struct HostArray {
    void* data = nullptr;
    std::size_t bytes = 0; // Used.
    std::size_t capacity_bytes = 0; // Mapped: whole pages, at least one.
};

// The host arrays of the operation step, by operation or dependency; see ScanKernels.h.
struct OperationStep {
    HostArray operation_lines, operation_ranks, dependency_lines, dependency_ranks, rank_first_operations;
    // Filled by the step.
    HostArray types, cpus, nics, peers, tags, sizes, custom_values;
    HostArray dependents, prerequisites, start_dependencies;
};

// Runs the scan's steps on CPU threads or one GPU. Each step runs its kernels in order and
// returns once their results are in host memory. Throws std::runtime_error if the GPU fails.
class ScanDevice {
public:
    virtual ~ScanDevice() = default;

    // The text, which every step reads, and the custom field names: back to back, with each
    // one's offset and length in ranges.
    virtual void load(HostArray text, const std::string& custom_names, const std::vector<std::uint32_t>& ranges) = 0;
    // counts[chunk]: the lines that end in each chunk of text.
    virtual void count_line_ends(const ScanParameters& parameters, HostArray counts) = 0;
    // From the lines ending before each chunk: each line's end and kind. The line ends stay on
    // the device for the operation step.
    virtual void classify_lines(const ScanParameters& parameters, HostArray first_lines, HostArray line_ends,
                                HostArray kinds) = 0;
    // Reads the operations and resolves the dependencies' labels; the first line that fails, or
    // SCAN_NO_FAILURE.
    virtual std::uint32_t read_operations(const ScanParameters& parameters, const OperationStep& step) = 0;
};

// Runs the kernels on threads CPU threads (OpenMP; serially in a build without it).
[[nodiscard]] std::unique_ptr<ScanDevice> create_cpu_scan_device(int threads);
// The device of the GPU API this txt2bin was built with. Throws std::runtime_error if there is
// none, or no GPU.
[[nodiscard]] std::unique_ptr<ScanDevice> create_gpu_scan_device();

} // namespace traceschema::goal_scan
#endif
