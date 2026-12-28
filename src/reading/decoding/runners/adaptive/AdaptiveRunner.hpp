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
// It decodes with the interpreter (plan) from the first record. If the reader will decode enough
// records, which the header's node counts tell when the file is opened, it starts compiling the
// plan in the background at once and switches to the compiled decoder between two reads when it
// is ready. A decoder already in the jit cache is used from the first record.
// Every runner decodes every record identically, so the switch changes no result.
//
// Not thread-safe: a reader decodes on one thread. The switch happens inside the const run(),
// which is why the state below is mutable; it never changes a decoded value.
class AdaptiveRunner final : public PlanRunner {
public:
    using StartCompilation = std::unique_ptr<BackgroundCompilation> (*)(const DecodePlan& plan);

    struct Schedule {
        // Records decoded between two checks whether the compilation is done.
        std::uint32_t poll_interval = 1u << 12;
    };

    // Fewest records for which a compiler is started: a run should outlast the compilation.
    // Measured on an i9-9900K, a simulation takes about 500 ns per operation, ORC compiles in
    // about 23 ms (about 46,000 operations) and the C compiler in about 240 ms (about 480,000);
    // the thresholds leave a margin for traces that simulate faster. A shorter run with ORC would
    // wait at its end for a compilation it no longer needs, as ORC cannot be stopped; the C
    // compiler is a process that is killed then, but its work is wasted.
    static constexpr std::uint64_t orc_minimum_records = 1u << 16;
    static constexpr std::uint64_t c_minimum_records = 1u << 20;

    // The registry's runner: the cached jit decoder if there is one, otherwise the interpreter,
    // with ORC or the C compiler in the background if record_count, the records the reader will
    // decode (0 if unknown), reaches its threshold.
    [[nodiscard]] static std::unique_ptr<const PlanRunner> create(const DecodePlan& plan, std::uint64_t record_count);

    // Interpreter first; starts the compilation at once (start nothing: never switch).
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
    // Checks whether the compilation is done and switches to its result.
    void advance() const;

    std::unique_ptr<const PlanRunner> interpreted_;
    mutable std::unique_ptr<const PlanRunner> compiled_;
    mutable const PlanRunner* active_;
    Schedule schedule_;
    mutable std::unique_ptr<BackgroundCompilation> compilation_;
    // Records until the next check; 0 once nothing is left to do.
    mutable std::uint32_t countdown_;
    mutable std::uint32_t countdown_period_; // the value countdown_ was last set to
    mutable std::uint64_t decoded_ = 0;      // records decoded before the last check, for messages
};

} // namespace traceschema
#endif
