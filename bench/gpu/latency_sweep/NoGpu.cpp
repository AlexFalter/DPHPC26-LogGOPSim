// For a build without CUDA.
#include "Program.hpp"

#include <stdexcept>

namespace latency_sweep {

std::string describe_gpu() { return ""; }
Result replay_on_gpu(const Program&, const Settings&, const GpuOptions&) {
    throw std::runtime_error("this latency_sweep was built without CUDA");
}

} // namespace latency_sweep
