// create_gpu_scan_device without a GPU API: only the CPU can scan the input.
#include "conversion/goal_scan/ScanDevice.hpp"

#include <stdexcept>

namespace traceschema::goal_scan {

std::unique_ptr<ScanDevice> create_gpu_scan_device() {
    throw std::runtime_error("this txt2bin was built without a GPU scan (it needs Metal or CUDA)");
}

} // namespace traceschema::goal_scan
