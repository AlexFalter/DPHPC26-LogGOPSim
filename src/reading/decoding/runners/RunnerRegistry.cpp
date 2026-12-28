#include "reading/decoding/runners/RunnerRegistry.hpp"
#include "reading/decoding/runners/adaptive/AdaptiveRunner.hpp"
#include "reading/decoding/runners/compiled/CompiledRunner.hpp"
#include "reading/decoding/runners/compiled/c/CCompiler.hpp"
#include "reading/decoding/runners/compiled/orc/OrcLoader.hpp"
#include "reading/decoding/runners/interpreted/InterpretedRunner.hpp"

#include <algorithm>
#include <cassert>

namespace traceschema {

namespace {

bool always() { return true; }

const RunnerInfo runners[] = {
    {
        .name = "auto",
        .description = "starts with plan and switches to a compiled decoder built in the background",
        .is_available = always,
        .create = AdaptiveRunner::create,
    },
    {
        .name = "plan",
        .description = "interprets the decode plan's steps in a loop",
        .is_available = always,
        .create = [](const DecodePlan& plan, std::uint64_t) -> std::unique_ptr<const PlanRunner> {
            return std::make_unique<InterpretedRunner>(plan);
        },
    },
    {
        .name = "jit",
        .description = "compiles the plan with the system C compiler and caches the library",
        .is_available = has_c_compiler,
        .create = [](const DecodePlan& plan, std::uint64_t) -> std::unique_ptr<const PlanRunner> {
            return CompiledRunner::create(plan, compile_with_c(plan), "jit");
        },
    },
    {
        .name = "orc",
        .description = "compiles the plan in-process with LLVM ORC",
        .is_available = has_orc_compiler,
        .create = [](const DecodePlan& plan, std::uint64_t) -> std::unique_ptr<const PlanRunner> {
            return CompiledRunner::create(plan, compile_with_orc(plan), "orc");
        },
    },
};

} // namespace

std::span<const RunnerInfo> get_runners() {
    return runners;
}

const RunnerInfo* find_runner(std::string_view name) {
    const auto found = std::ranges::find(runners, name, &RunnerInfo::name);
    return found == std::end(runners) ? nullptr : &*found;
}

const RunnerInfo& get_default_runner() {
    const auto* runner = find_runner("auto");
    assert(runner && "The default auto runner must be registered");
    return *runner;
}

const RunnerInfo& get_fallback_runner() {
    const auto* runner = find_runner("plan");
    assert(runner && "The fallback plan runner must be registered");
    return *runner;
}

} // namespace traceschema
