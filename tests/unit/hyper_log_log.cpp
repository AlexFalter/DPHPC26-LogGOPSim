#include "conversion/HyperLogLog.hpp"

#include <gtest/gtest.h>

#include <cstdint>

using traceschema::HyperLogLog;

namespace {

// Within 5%, three times the typical error of 2^12 registers.
void expect_close(std::uint64_t estimate, std::uint64_t actual) {
    EXPECT_NEAR(static_cast<double>(estimate), static_cast<double>(actual), 0.05 * actual + 1) << actual << " values";
}

} // namespace

TEST(HyperLogLog, EstimatesSmallAndLargeCounts) {
    EXPECT_EQ(HyperLogLog{}.estimate(), 0u);
    for (const std::uint64_t count : {1u, 3u, 100u, 5000u, 100000u, 1000000u}) {
        HyperLogLog consecutive, spread;
        for (std::uint64_t value = 0; value < count; ++value) {
            consecutive.add(value);
            spread.add(value << 40);
        }
        expect_close(consecutive.estimate(), count);
        expect_close(spread.estimate(), count);
    }
}

TEST(HyperLogLog, IgnoresRepeatedValues) {
    HyperLogLog sketch;
    for (int repeat = 0; repeat < 100; ++repeat)
        for (std::uint64_t value : {8u, 4096u, 1u << 20}) sketch.add(value);
    EXPECT_EQ(sketch.estimate(), 3u);
}

// Merging two sketches gives the sketch of all their values, overlapping or not.
TEST(HyperLogLog, MergesIntoTheUnion) {
    HyperLogLog first, second, both;
    for (std::uint64_t value = 0; value < 30000; ++value) {
        (value < 20000 ? first : second).add(value);
        if (value >= 10000) second.add(value - 10000); // Overlaps first.
        both.add(value);
    }
    first.merge(second);
    EXPECT_EQ(first.estimate(), both.estimate());
    expect_close(first.estimate(), 30000);
}

// The bound stays below the true count, but small counts, which fill distinct registers, keep it
// exact, so a few values are never mistaken for fewer.
TEST(HyperLogLog, BoundsTheCountFromBelow) {
    EXPECT_EQ(HyperLogLog{}.estimate_lower_bound(), 0u);
    for (const std::uint64_t count : {1u, 2u, 3u, 10u, 100u, 5000u, 100000u, 1000000u}) {
        HyperLogLog sketch;
        for (std::uint64_t value = 0; value < count; ++value) sketch.add(value << 20);
        EXPECT_LE(sketch.estimate_lower_bound(), count);
        EXPECT_GE(static_cast<double>(sketch.estimate_lower_bound()), 0.9 * static_cast<double>(count)) << count;
        if (count <= 10) EXPECT_EQ(sketch.estimate_lower_bound(), count);
    }
}
