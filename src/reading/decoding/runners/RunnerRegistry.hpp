#ifndef LOGGOPSIM_RUNNERREGISTRY_HPP
#define LOGGOPSIM_RUNNERREGISTRY_HPP

#include "reading/decoding/DecodePlan.hpp"
#include "reading/decoding/runners/PlanRunner.hpp"

#include <cstdint>
#include <memory>
#include <span>
#include <string_view>

namespace traceschema {

// One plan runner. RunnerRegistry.cpp lists them all; the Decoder, the benchmarks and the tests
// take their runners from that list, so adding or removing a runner changes only its folder,
// runners/CMakeLists.txt and the list (see runners/README.md).
struct RunnerInfo {
    std::string_view name;        // the LOGGOPSIM_DECODER value, and the runner's get_name()
    std::string_view description; // one line, for messages and documentation
    // Whether this build and system have what create needs, such as a compiler.
    bool (*is_available)();
    // The runner for the plan; nothing if it is unavailable, for example if compiling failed.
    // record_count: how many records it will decode (0 if unknown); only auto uses it.
    std::unique_ptr<const PlanRunner> (*create)(const DecodePlan& plan, std::uint64_t record_count);
};

// Every registered runner; list order does not determine the default.
[[nodiscard]] std::span<const RunnerInfo> get_runners();
// The runner used when LOGGOPSIM_DECODER is unset: auto.
[[nodiscard]] const RunnerInfo& get_default_runner();
// The interpreted runner used when the requested one is unavailable for a plan: plan.
[[nodiscard]] const RunnerInfo& get_fallback_runner();
// The runner with this name; nothing for an unknown name.
[[nodiscard]] const RunnerInfo* find_runner(std::string_view name);

} // namespace traceschema
#endif
