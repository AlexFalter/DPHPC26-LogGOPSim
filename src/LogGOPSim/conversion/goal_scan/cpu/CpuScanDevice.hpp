#ifndef LOGGOPSIM_CPUSCANDEVICE_HPP
#define LOGGOPSIM_CPUSCANDEVICE_HPP

#include "conversion/goal_scan/ScanDevice.hpp"

#include <cstdint>
#include <span>
#include <string>
#include <vector>

namespace traceschema::goal_scan {

// Where a label is in the text; length 0 for none.
struct ScannedLabel {
    std::uint64_t start = 0;
    std::uint32_t length = 0;
};

// The labels of a dependency line, and whether it is irequires.
struct ScannedDependencyLine {
    ScannedLabel dependent, prerequisite;
    bool start = false;
};

// The scan device on CPU threads: the kernels of ScanKernels.h, compiled for the host, as loops
// that OpenMP spreads over the threads. Unlike parsing, which runs one rank per thread, the scan
// splits the work by chunk, line, operation and dependency, so a trace with fewer ranks than
// threads still uses every thread. The kernels work on the host arrays in place, so the text may
// be any part of a mapped file that starts at a line, as the windows of the scan to disk are.
class CpuScanDevice final : public ScanDevice {
public:
    explicit CpuScanDevice(int threads) : threads_(threads) {}

    void load(HostArray text, const std::string& custom_names, const std::vector<std::uint32_t>& ranges) override;
    void count_line_ends(const ScanParameters& parameters, HostArray counts) override;
    void classify_lines(const ScanParameters& parameters, HostArray first_lines, HostArray line_ends,
                        HostArray kinds) override;
    std::uint32_t read_operations(const ScanParameters& parameters, const OperationStep& step) override;

    // The steps of the scan to disk, which resolves the labels itself. Reads the operations into
    // their columns and labels[operation] (only the operation arrays of step are used); returns
    // the first line that fails, or SCAN_NO_FAILURE.
    std::uint32_t read_operation_columns(const ScanParameters& parameters, const OperationStep& step,
                                         std::span<ScannedLabel> labels);
    // The labels of the dependency lines, lines[dependency].
    void read_dependency_lines(const ScanParameters& parameters, HostArray dependency_lines,
                               std::span<ScannedDependencyLine> lines);

private:
    int threads_;
    const scan_u8* text_ = nullptr;
    std::string custom_names_;
    std::vector<std::uint32_t> custom_ranges_;
    scan_u64* line_ends_ = nullptr;
};

} // namespace traceschema::goal_scan
#endif
