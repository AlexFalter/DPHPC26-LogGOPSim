#ifndef LOGGOPSIM_ADAPTIVERUNNER_HPP
#define LOGGOPSIM_ADAPTIVERUNNER_HPP

#include "reading/decoding/DecodePlan.hpp"
#include "reading/decoding/runners/PlanRunner.hpp"
#include "reading/decoding/runners/compiled/BackgroundCompilation.hpp"

#include <cstdint>
#include <memory>
#include <string_view>

namespace traceschema {

// Chooses between the interpreter and a compiled decoder without predicting which is faster.
// It decodes with the interpreter (plan) from the first record. Once a run has decoded enough
// records to be worth compiling, it compiles the plan in the background (LLVM ORC if this build
// has it, otherwise the system C compiler) and switches to the compiled decoder between two
// reads when it is ready. A decoder already in the jit cache is used from the first record.
// Every runner decodes every record identically, so the switch changes no result.
//
// Not thread-safe: a reader decodes on one thread. The switch happens inside the const run(),
// which is why the state below is mutable; it never changes a decoded value.
class AdaptiveRunner final : public PlanRunner {
public:
    using StartCompilation = std::unique_ptr<BackgroundCompilation> (*)(const DecodePlan& plan);

    struct Schedule {
        // Records decoded with the interpreter before compiling starts. Runs that end earlier
        // never compile: they are too short to gain from it, and would only wait for it.
        std::uint32_t start_after = 1u << 16;
        // Records decoded between two checks whether the compilation is done.
        std::uint32_t poll_interval = 1u << 12;
    };

    // The registry's runner: the cached jit decoder if there is one, otherwise the interpreter,
    // with ORC or the C compiler in the background.
    [[nodiscard]] static std::unique_ptr<const PlanRunner> create(const DecodePlan& plan);

    // Interpreter first; start compiles in the background (nothing: never switch).
    AdaptiveRunner(const DecodePlan& plan, StartCompilation start, Schedule schedule);

    [[nodiscard]] bool run(const std::byte* record, std::byte* const* targets) const override {
        if (countdown_ != 0 && --countdown_ == 0) [[unlikely]] advance();
        return active_->run(record, targets);
    }
    [[nodiscard]] std::string_view get_name() const override { return "auto"; }
    // The runner that decodes now, such as "plan" or "orc".
    [[nodiscard]] std::string_view get_active_name() const { return active_->get_name(); }

private:
    AdaptiveRunner(const DecodePlan& plan, std::unique_ptr<const PlanRunner> compiled);
    // Starts the compilation, or checks whether it is done and switches to its result.
    void advance() const;

    std::unique_ptr<const PlanRunner> interpreted_;
    mutable std::unique_ptr<const PlanRunner> compiled_;
    mutable const PlanRunner* active_;
    StartCompilation start_;
    Schedule schedule_;
    mutable std::unique_ptr<BackgroundCompilation> compilation_;
    // Records until the next advance(); 0 once nothing is left to do.
    mutable std::uint32_t countdown_;
    mutable std::uint32_t countdown_period_; // the value countdown_ was last set to
    mutable std::uint64_t decoded_ = 0;      // records decoded before the last advance(), for messages
};

} // namespace traceschema
#endif
