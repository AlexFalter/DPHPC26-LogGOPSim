#include "reading/decoding/runners/adaptive/AdaptiveRunner.hpp"
#include "reading/decoding/runners/compiled/CompiledRunner.hpp"
#include "reading/decoding/runners/compiled/c/CCompiler.hpp"
#include "reading/decoding/runners/compiled/orc/OrcLoader.hpp"
#include "reading/decoding/runners/interpreted/InterpretedRunner.hpp"

#include <cstdlib>
#include <iostream>
#include <utility>

namespace traceschema {

namespace {

// ORC compiles in milliseconds, without a process or a file; the C compiler takes a few hundred
// milliseconds but needs no LLVM. ORC is tried first, and the C compiler if ORC is not in this
// build or fails, for example because its plugin cannot be loaded.
class FastestCompilation final : public BackgroundCompilation {
public:
    explicit FastestCompilation(const DecodePlan& plan) : plan_(plan), current_(start_orc_compilation(plan)) {
        if (!current_) start_c();
    }

    [[nodiscard]] std::optional<CompiledCode> poll() override {
        if (!current_) return CompiledCode{};
        auto result = current_->poll();
        if (!result || *result || tried_c_) return result;
        start_c();
        return current_ ? std::nullopt : std::optional(CompiledCode{});
    }
    [[nodiscard]] std::string_view get_name() const override { return current_ ? current_->get_name() : "plan"; }

private:
    void start_c() {
        tried_c_ = true;
        current_ = has_c_compiler() ? start_c_compilation(plan_) : nullptr;
    }

    DecodePlan plan_;
    std::unique_ptr<BackgroundCompilation> current_;
    bool tried_c_ = false;
};

std::unique_ptr<BackgroundCompilation> start_fastest_compilation(const DecodePlan& plan) {
    return std::make_unique<FastestCompilation>(plan);
}

} // namespace

std::unique_ptr<const PlanRunner> AdaptiveRunner::create(const DecodePlan& plan) {
    if (auto cached = CompiledRunner::create(plan, load_cached_c(plan), "jit"))
        return std::unique_ptr<const PlanRunner>(new AdaptiveRunner(plan, std::move(cached)));
    return std::make_unique<AdaptiveRunner>(plan, start_fastest_compilation, Schedule{});
}

AdaptiveRunner::AdaptiveRunner(const DecodePlan& plan, StartCompilation start, Schedule schedule)
    : PlanRunner(plan), interpreted_(std::make_unique<InterpretedRunner>(plan)), active_(interpreted_.get()),
      start_(start), schedule_(schedule), countdown_(start ? schedule.start_after : 0), countdown_period_(countdown_) {
    if (countdown_ == 0 && start_) advance(); // start_after 0: compile at once
}

AdaptiveRunner::AdaptiveRunner(const DecodePlan& plan, std::unique_ptr<const PlanRunner> compiled)
    : PlanRunner(plan), interpreted_(std::make_unique<InterpretedRunner>(plan)), compiled_(std::move(compiled)),
      active_(compiled_.get()), start_(nullptr), schedule_{}, countdown_(0), countdown_period_(0) {}

void AdaptiveRunner::advance() const {
    decoded_ += countdown_period_;
    if (!compilation_) {
        compilation_ = start_(plan_);
        countdown_ = countdown_period_ = compilation_ ? schedule_.poll_interval : 0;
        return;
    }
    const auto result = compilation_->poll();
    if (!result) {
        countdown_ = schedule_.poll_interval;
        return;
    }
    // A failed compilation leaves the interpreter in place for the rest of the run.
    compiled_ = CompiledRunner::create(plan_, *result, compilation_->get_name());
    if (compiled_) active_ = compiled_.get();
    if (std::getenv("LOGGOPSIM_TRACE_DECODER"))
        std::cerr << "Trace decoder: auto uses " << active_->get_name() << " after " << decoded_ << " records\n";
    compilation_.reset();
    countdown_ = countdown_period_ = 0;
}

} // namespace traceschema
