#include "conversion/HyperLogLog.hpp"

#include <algorithm>
#include <bit>
#include <cmath>

namespace traceschema {

// SplitMix64's finalizer: trace values are often small or consecutive, and the estimate needs
// hashes whose bits look uniform.
static std::uint64_t mix(std::uint64_t value) {
    value = (value ^ (value >> 30)) * 0xbf58476d1ce4e5b9u;
    value = (value ^ (value >> 27)) * 0x94d049bb133111ebu;
    return value ^ (value >> 31);
}

void HyperLogLog::add(std::uint64_t value) {
    const auto hash = mix(value);
    // The top bits pick the register; the rest give the rank of their first one bit.
    const auto index = hash >> (64 - precision);
    const auto rest = hash << precision;
    const auto rank = static_cast<std::uint8_t>(rest == 0 ? 64 - precision + 1 : std::countl_zero(rest) + 1);
    registers_[index] = std::max(registers_[index], rank);
}

void HyperLogLog::merge(const HyperLogLog& other) {
    for (std::size_t index = 0; index < register_count; ++index)
        registers_[index] = std::max(registers_[index], other.registers_[index]);
}

std::uint64_t HyperLogLog::estimate() const {
    constexpr double registers = register_count;
    constexpr double alpha = 0.7213 / (1 + 1.079 / registers);
    double inverse_sum = 0;
    std::size_t empty = 0;
    for (const auto rank : registers_) {
        inverse_sum += std::ldexp(1.0, -rank);
        empty += rank == 0;
    }
    const auto raw = alpha * registers * registers / inverse_sum;
    // Small inputs leave registers empty; counting those (linear counting) is then more accurate.
    // A 64-bit hash needs no correction for large inputs.
    const auto estimate = raw <= 2.5 * registers && empty != 0 ? registers * std::log(registers / empty) : raw;
    return static_cast<std::uint64_t>(std::llround(estimate));
}

std::uint64_t HyperLogLog::estimate_lower_bound() const {
    const double relative_error = 1.04 / std::sqrt(static_cast<double>(register_count));
    const auto statistical = static_cast<std::uint64_t>(static_cast<double>(estimate()) * (1 - 3 * relative_error));
    // Each occupied register saw at least one distinct value; for small inputs, where values
    // rarely share a register, that count is exact.
    const auto occupied = static_cast<std::uint64_t>(std::ranges::count_if(registers_, [](auto rank) { return rank != 0; }));
    return std::max(statistical, occupied);
}

} // namespace traceschema
