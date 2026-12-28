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
// milliseconds but needs no LLVM. ORC is tried first, and the C compiler, if allowed, if ORC
// fails, for example because its plugin cannot be loaded.
class FastestCompilation final : public BackgroundCompilation {
public:
    FastestCompilation(const DecodePlan& plan, bool allow_c)
        : plan_(plan), current_(start_orc_compilation(plan)), tried_c_(!allow_c) {
        if (!current_ && !tried_c_) start_c();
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
    bool tried_c_;
};

std::unique_ptr<BackgroundCompilation> start_orc_then_c(const DecodePlan& plan) {
    return std::make_unique<FastestCompilation>(plan, true);
}
std::unique_ptr<BackgroundCompilation> start_orc_only(const DecodePlan& plan) {
    return std::make_unique<FastestCompilation>(plan, false);
}
std::unique_ptr<BackgroundCompilation> start_c(const DecodePlan& plan) {
    return has_c_compiler() ? start_c_compilation(plan) : nullptr;
}

} // namespace

std::unique_ptr<const PlanRunner> AdaptiveRunner::create(const DecodePlan& plan, std::uint64_t record_count) {
    if (auto cached = CompiledRunner::create(plan, load_cached_c(plan), "jit"))
        return std::unique_ptr<const PlanRunner>(new AdaptiveRunner(plan, std::move(cached)));
    const bool use_c = record_count >= c_minimum_records;
    StartCompilation start = nullptr;
    if (has_orc_compiler() && record_count >= orc_minimum_records) start = use_c ? start_orc_then_c : start_orc_only;
    else if (use_c) start = start_c;
    return std::make_unique<AdaptiveRunner>(plan, start, Schedule{});
}

AdaptiveRunner::AdaptiveRunner(const DecodePlan& plan, StartCompilation start, Schedule schedule)
    : PlanRunner(plan), interpreted_(std::make_unique<InterpretedRunner>(plan)), active_(interpreted_.get()),
      schedule_(schedule), compilation_(start ? start(plan_) : nullptr),
      countdown_(compilation_ ? schedule.poll_interval : 0), countdown_period_(countdown_) {}

AdaptiveRunner::AdaptiveRunner(const DecodePlan& plan, std::unique_ptr<const PlanRunner> compiled)
    : PlanRunner(plan), interpreted_(std::make_unique<InterpretedRunner>(plan)), compiled_(std::move(compiled)),
      active_(compiled_.get()), schedule_{}, countdown_(0), countdown_period_(0) {}

void AdaptiveRunner::advance() const {
    decoded_ += countdown_period_;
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
