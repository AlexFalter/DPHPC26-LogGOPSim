#include "conversion/ExternalSort.hpp"

#include <gtest/gtest.h>

#include <algorithm>
#include <compare>
#include <cstdint>
#include <filesystem>
#include <random>
#include <vector>

using namespace traceschema;

namespace {

struct Record {
    std::uint64_t key;
    std::uint32_t value;
    friend bool operator<(const Record& a, const Record& b) { return a.key < b.key; }
    friend bool operator==(const Record&, const Record&) = default;
};

std::vector<Record> random_records(std::size_t count, std::uint64_t keys) {
    std::mt19937_64 random(count);
    std::vector<Record> records(count);
    for (std::uint32_t index = 0; index < count; ++index) records[index] = {random() % keys, index};
    return records;
}

// The sorted keys, and per key its values in any order, match std::sort's.
void expect_sorted(SortedRecords<Record> sorted, std::vector<Record> expected) {
    std::vector<Record> actual;
    while (const auto* record = sorted.next()) actual.push_back(*record);
    const auto by_key_then_value = [](const Record& a, const Record& b) {
        return std::pair(a.key, a.value) < std::pair(b.key, b.value);
    };
    ASSERT_EQ(actual.size(), expected.size());
    EXPECT_TRUE(std::is_sorted(actual.begin(), actual.end()));
    std::ranges::sort(actual, by_key_then_value);
    std::ranges::sort(expected, by_key_then_value);
    EXPECT_EQ(actual, expected);
}

} // namespace

// Records that fit in memory are sorted there; more are written as runs and merged.
class ExternalSortMemory : public testing::TestWithParam<std::uint64_t> {};
INSTANTIATE_TEST_SUITE_P(ExternalSort, ExternalSortMemory,
                         testing::Values(std::uint64_t{1} << 30, 1000 * sizeof(Record), sizeof(Record)));

TEST_P(ExternalSortMemory, SortsLikeStdSort) {
    for (const std::size_t count : {std::size_t{0}, std::size_t{1}, std::size_t{9999}, std::size_t{100000}}) {
        SCOPED_TRACE(count);
        if (GetParam() == sizeof(Record) && count > 9999) continue; // One run per record: slow.
        const auto records = random_records(count, count / 3 + 1);
        ExternalSorter<Record> sorter(testing::TempDir(), GetParam(), 4);
        // Pushed one by one and in blocks.
        const auto half = records.size() / 2;
        for (std::size_t index = 0; index < half; ++index) sorter.push(records[index]);
        sorter.push(std::span(records).subspan(half));
        EXPECT_EQ(sorter.get_size(), count);
        EXPECT_EQ(sorter.has_written(), count * sizeof(Record) > GetParam());
        expect_sorted(sorter.sort(), records);
    }
}

TEST(ExternalSort, ReportsTheDirectoryItCannotWriteTo) {
    ExternalSorter<Record> sorter("/nonexistent/txt2bin", sizeof(Record), 1);
    sorter.push(Record{1, 0});
    try {
        sorter.push(Record{2, 0});
        FAIL() << "the second record needs a run on disk";
    } catch (const std::runtime_error& error) {
        EXPECT_TRUE(std::string_view(error.what()).starts_with("Cannot create a temporary file in /nonexistent/txt2bin"))
            << error.what();
    }
}
