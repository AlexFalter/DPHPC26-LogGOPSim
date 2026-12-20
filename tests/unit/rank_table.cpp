#include "format/BinaryFormat.hpp"
#include "format/RecordLayout.hpp"

#include <gtest/gtest.h>

#include <algorithm>
#include <array>
#include <limits>
#include <span>
#include <stdexcept>
#include <vector>

using namespace traceschema;

namespace {

const RankTableEntry entry{0x0102030405060708, 0x11223344, 0x55667788, 0x00112233};
const std::array entry_bytes{
    std::byte{0x08}, std::byte{0x07}, std::byte{0x06}, std::byte{0x05},
    std::byte{0x04}, std::byte{0x03}, std::byte{0x02}, std::byte{0x01},
    std::byte{0x44}, std::byte{0x33}, std::byte{0x22}, std::byte{0x11},
    std::byte{0x88}, std::byte{0x77}, std::byte{0x66}, std::byte{0x55},
    std::byte{0x33}, std::byte{0x22}, std::byte{0x11}, std::byte{0x00}};
const RankTableEntry empty_entry{128, 0, 0, 0};

// One-byte records.
const RecordLayout layout =
    build_record_layout({FieldValueInfo::create_standard(FieldId::Tag, 3, UnsignedRange{1000, 1007})});

// Node counts 2, 0, 3; dependency counts 1, 0, 2; root counts 1, 0, 1. Ranks of two and three
// nodes take 1- and 2-bit indices, so their data takes 2 + 1 + 1 and 3 + 1 + 1 bytes.
const std::vector<RankTableEntry> ranks{{0, 2, 1, 1}, {0, 0, 0, 0}, {0, 3, 2, 1}};

// A version 4 file of these ranks with zeroed rank data.
std::vector<std::byte> make_file() {
    const auto encodings = calculate_rank_count_encodings(ranks);
    const auto data_offset = write_binary_header(layout, 3).size();
    auto file = write_binary_header(layout, 3, encodings, data_offset + 9);
    file.resize(data_offset + 9);
    const auto table = write_rank_table(ranks, encodings);
    file.insert(file.end(), table.begin(), table.end());
    return file;
}

} // namespace

// Version 4 stores counts minus their smallest value, in the bits the largest difference needs.
TEST(RankTable, EncodesCountsByTheirRange) {
    EXPECT_EQ(calculate_rank_count_encodings(ranks), (RankCountEncodings{{0, 2}, {0, 2}, {0, 1}}));
    const std::vector<RankTableEntry> equal{{0, 7, 9, 1}, {0, 7, 9, 1}};
    EXPECT_EQ(calculate_rank_count_encodings(equal), (RankCountEncodings{{7, 0}, {9, 0}, {1, 0}}));
    EXPECT_EQ(calculate_rank_table_size_bytes(2, calculate_rank_count_encodings(equal)), 0u) << "no table at all";
    const std::vector<RankTableEntry> spread{{0, 5, 0, 0}, {0, 8, 0xffffffff, 0}};
    EXPECT_EQ(calculate_rank_count_encodings(spread), (RankCountEncodings{{5, 2}, {0, 32}, {0, 0}}));
    EXPECT_EQ(calculate_rank_count_encodings({}), RankCountEncodings{});
}

TEST(RankTable, PacksCountsInRankOrder) {
    // Rank 0 in bits 0..4 (2, 1, 1), rank 1 in bits 5..9 (zeros), rank 2 in bits 10..14 (3, 2, 1).
    const std::vector expected{std::byte{0x16}, std::byte{0x6c}};
    EXPECT_EQ(write_rank_table(ranks, calculate_rank_count_encodings(ranks)), expected);
    EXPECT_THROW((void)write_rank_table(ranks, {{0, 1}, {0, 2}, {0, 1}}), std::invalid_argument) << "3 nodes in 1 bit";
    EXPECT_THROW((void)write_rank_table(ranks, {{1, 2}, {0, 2}, {0, 1}}), std::invalid_argument) << "0 below minimum";
}

TEST(RankTable, DerivesRankOffsetsFromTheDataSizes) {
    const auto file = make_file();
    const auto header = read_binary_header(file);
    const auto data_offset = header.header_size_bytes;
    EXPECT_EQ(read_rank_table(file, header),
              (std::vector<RankTableEntry>{{data_offset, 2, 1, 1}, {data_offset + 4, 0, 0, 0}, {data_offset + 4, 3, 2, 1}}));
}

TEST(RankTable, RejectsTablesThatDoNotMatchTheData) {
    const auto rejects = [](const char* corruption, auto change) {
        auto file = make_file();
        change(file);
        EXPECT_THROW((void)read_rank_table(file, read_binary_header(file)), std::invalid_argument) << corruption;
    };
    rejects("truncated table", [](auto& file) { file.pop_back(); });
    rejects("trailing byte", [](auto& file) { file.push_back(std::byte{0}); });
    rejects("nonzero padding", [](auto& file) { file.back() |= std::byte{0x80}; });
    // Rank 0 with three nodes or with one.
    rejects("data larger than the space before the table", [](auto& file) { file[file.size() - 2] = std::byte{0x17}; });
    rejects("data smaller than the space before the table", [](auto& file) { file[file.size() - 2] = std::byte{0x15}; });
}

TEST(RankTable, KeepsByteAndFieldOrder) {
    EXPECT_EQ(write_rank_table_entry(entry), entry_bytes);
    EXPECT_EQ(read_rank_table_entry(entry_bytes), entry);
}

TEST(RankTable, RejectsWrongEntryLengths) {
    for (std::size_t length = 0; length < entry_bytes.size(); ++length)
        EXPECT_THROW((void)read_rank_table_entry(std::span(entry_bytes).first(length)), std::invalid_argument)
            << "length " << length;
    EXPECT_THROW((void)read_rank_table_entry(std::vector<std::byte>(rank_table_entry_size_bytes + 1)),
                 std::invalid_argument);
}

TEST(RankTable, RoundTripsMaximumAndEmptyEntries) {
    const auto maximum_count = std::numeric_limits<std::uint32_t>::max();
    const RankTableEntry maximum{std::numeric_limits<std::uint64_t>::max(), maximum_count, maximum_count,
                                 maximum_count};
    EXPECT_EQ(read_rank_table_entry(write_rank_table_entry(maximum)), maximum);
    EXPECT_EQ(read_rank_table_entry(write_rank_table_entry(empty_entry)), empty_entry);
}

TEST(RankTable, ReadsConsecutiveUnalignedEntries) {
    std::vector<std::byte> table(1 + 2 * rank_table_entry_size_bytes, std::byte{0xff});
    std::ranges::copy(write_rank_table_entry(entry), table.begin() + 1);
    std::ranges::copy(write_rank_table_entry(empty_entry), table.begin() + 1 + rank_table_entry_size_bytes);
    EXPECT_EQ(table.front(), std::byte{0xff});
    EXPECT_EQ(read_rank_table_entry(std::span(table).subspan(1, rank_table_entry_size_bytes)), entry);
    EXPECT_EQ(read_rank_table_entry(std::span(table).subspan(1 + rank_table_entry_size_bytes)), empty_entry);
}
