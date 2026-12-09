#ifndef LOGGOPSIM_HYPERLOGLOG_HPP
#define LOGGOPSIM_HYPERLOGLOG_HPP

#include <array>
#include <cstddef>
#include <cstdint>

namespace traceschema {

// Estimates how many distinct 64-bit values were added, in constant memory (HyperLogLog,
// Flajolet et al. 2007). With 2^12 one-byte registers the typical relative error is 1.6%.
// Sketches of disjoint or overlapping inputs merge into the sketch of their union.
class HyperLogLog {
public:
    void add(std::uint64_t value);
    void merge(const HyperLogLog& other);
    [[nodiscard]] std::uint64_t estimate() const;
    // An estimate the true count exceeds in all but about 0.1% of cases: three standard errors
    // (1.04 / sqrt(registers)) below the estimate, or the number of occupied registers, which
    // the count never falls below, if that is higher.
    [[nodiscard]] std::uint64_t estimate_lower_bound() const;

private:
    static constexpr unsigned precision = 12;
    static constexpr std::size_t register_count = std::size_t{1} << precision;
    // Per bucket: the largest position of the first one bit among the hashes it received.
    std::array<std::uint8_t, register_count> registers_{};
};

} // namespace traceschema
#endif
