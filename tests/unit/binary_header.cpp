#include "TestHelpers.hpp"
#include "conversion/writing/RecordPacking.hpp"
#include "format/BinaryFormat.hpp"
#include "format/BinaryIO.hpp"
#include "format/RecordLayout.hpp"

#include <gtest/gtest.h>

#include <algorithm>
#include <bit>
#include <limits>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

using namespace traceschema;
using test_helpers::decode_record;
using test_helpers::pack_record;

namespace {

std::vector<std::byte> from_hex(std::string_view text) {
    std::vector<std::byte> bytes;
    for (std::size_t index = 0; index < text.size(); index += 2)
        bytes.push_back(static_cast<std::byte>(std::stoul(std::string(text.substr(index, 2)), nullptr, 16)));
    return bytes;
}

// Same fields in the same order, with the same metadata.
void expect_same_layout(const RecordLayout& expected, const RecordLayout& actual) {
    EXPECT_EQ(actual.record_size_bits, expected.record_size_bits);
    ASSERT_EQ(actual.fields.size(), expected.fields.size());
    for (std::size_t index = 0; index < expected.fields.size(); ++index) {
        SCOPED_TRACE("field " + std::to_string(index));
        const auto& a = expected.fields[index];
        const auto& b = actual.fields[index];
        EXPECT_EQ(b.field, a.field);
        EXPECT_EQ(b.type, a.type);
        EXPECT_EQ(b.bit_width, a.bit_width);
        EXPECT_EQ(b.bit_offset, a.bit_offset);
        ASSERT_EQ(b.encoding.get_kind(), a.encoding.get_kind());
        EXPECT_EQ(b.encoding.get_minimum(), a.encoding.get_minimum());
        EXPECT_EQ(b.encoding.get_maximum_code(), a.encoding.get_maximum_code());
        EXPECT_EQ(b.encoding.has_wildcard(), a.encoding.has_wildcard());
        if (const auto* dictionary = a.encoding.get_dictionary())
            EXPECT_EQ(*b.encoding.get_dictionary()->values, *dictionary->values);
    }
}

FieldValueInfo tag_field() { return FieldValueInfo::create_standard(FieldId::Tag, 3, UnsignedRange{1000, 1007}); }

const RecordLayout simple_layout = build_record_layout({tag_field()});

// The header of a file with one 3-bit tag field and no ranks: the rank table's offset, the
// encodings of the node, dependency and root counts (minimum and bits each), then the field
// descriptor, which ends with its encoding (0 = offset).
const std::vector<std::byte> golden_header = from_hex(
    "474f414c53443031" "0400" "5a00000000000000" "0800000000000000" "01000000"
    "00000000" "5a00000000000000" "0000000000" "0000000000" "0000000000"
    "00010300" "0000000000000000" "e803000000000000" "0700000000000000" "04000000" "00");

// The same file in version 3, with one index width for all ranks instead of the encodings.
const std::vector<std::byte> golden_v3_header = from_hex(
    "474f414c53443031" "0300" "4c00000000000000" "0800000000000000" "01000000"
    "00000000" "01" "4c00000000000000"
    "00010300" "0000000000000000" "e803000000000000" "0700000000000000" "04000000" "00");

// The same file in version 2, whose descriptors have no encoding byte: every field is offset-encoded.
const std::vector<std::byte> golden_v2_header = from_hex(
    "474f414c53443031" "0200" "4b00000000000000" "0800000000000000" "01000000"
    "00000000" "01" "4b00000000000000"
    "00010300" "0000000000000000" "e803000000000000" "0700000000000000" "04000000");

// A custom field storing indices into a dictionary of the given values.
FieldValueInfo dictionary_field(std::string name, FieldType type, std::vector<std::uint64_t> values,
                                bool wildcard = false) {
    auto field = FieldValueInfo::create_custom(std::move(name), type);
    field.encoding = EncodingMode::Dictionary;
    field.distinct_values = std::move(values);
    field.has_wildcard = wildcard;
    return field;
}

// One unsigned dictionary field "d" with values {5, 1000000, 2^40}: 2 bits. The base is the
// smallest value; after the name, a byte gives the entry width, 40 bits for 2^40 - 5, and the
// entries follow relative to the base, bit-packed in ascending order.
// Shown in version 3, whose fields' byte positions the corruption tests below use.
const std::vector<std::byte> golden_dictionary_header = from_hex(
    "474f414c53443031" "0300" "5d00000000000000" "0800000000000000" "01000000"
    "00000000" "01" "5d00000000000000"
    "01010200" "0000000000000000" "0500000000000000" "0200000000000000" "01000000" "01" "64"
    "28" "0000000000" "3b420f0000" "fbffffffff");

RecordLayout mixed_layout() {
    auto tag = tag_field();
    tag.has_wildcard = true;
    tag.width = std::nullopt;
    return build_record_layout({tag,
        FieldValueInfo::create_custom("delta", FieldType::SignedInteger, std::nullopt, SignedRange{-1001, -1000}),
        FieldValueInfo::create_custom("tag", FieldType::UnsignedInteger, std::nullopt, UnsignedRange{7, 7}),
        FieldValueInfo::create_standard(FieldId::Cpu, std::nullopt, UnsignedRange{0, 255})});
}

} // namespace

TEST(BinaryHeader, WritesKnownBytes) {
    EXPECT_EQ(write_binary_header(simple_layout), golden_header);
    expect_same_layout(simple_layout, read_binary_header(golden_header).layout);
}

TEST(BinaryHeader, ReadsVersionThree) {
    EXPECT_EQ(write_version3_binary_header(simple_layout), golden_v3_header);
    const auto header = read_binary_header(golden_v3_header);
    expect_same_layout(simple_layout, header.layout);
    EXPECT_EQ(header.rank_count_encodings, std::nullopt);
}

TEST(BinaryHeader, ReadsVersionTwoAsOffsetEncoded) {
    expect_same_layout(simple_layout, read_binary_header(golden_v2_header).layout);
}

TEST(BinaryHeader, WritesKnownDictionaryBytes) {
    const auto layout = build_record_layout(
        {dictionary_field("d", FieldType::UnsignedInteger, {1000000, 5, std::uint64_t{1} << 40})});
    EXPECT_EQ(write_version3_binary_header(layout), golden_dictionary_header);
    expect_same_layout(layout, read_binary_header(golden_dictionary_header).layout);
    // Version 4 writes the same descriptors after its longer prefix.
    const auto written = write_binary_header(layout);
    EXPECT_TRUE(std::ranges::equal(std::span(written).subspan(golden_header.size() - 33),
                                   std::span(golden_dictionary_header).subspan(golden_v3_header.size() - 33)));
    expect_same_layout(layout, read_binary_header(written).layout);
}

// Renumbered fields store their codes like an offset field with base 0: the header lists no values.
TEST(BinaryHeader, WritesRenumberedFieldsAsOffsetCodes) {
    auto renumbered = dictionary_field("d", FieldType::UnsignedInteger, {1000000, 5, std::uint64_t{1} << 40});
    renumbered.encoding = EncodingMode::Renumber;
    const auto codes = FieldValueInfo::create_custom("d", FieldType::UnsignedInteger, std::nullopt, UnsignedRange{0, 2});
    const auto layout = build_record_layout({renumbered});
    EXPECT_EQ(layout.fields[0].bit_width, 2u);
    EXPECT_EQ(write_binary_header(layout), write_binary_header(build_record_layout({codes})));
}

// Each field is decoded with the encoding its own descriptor names.
TEST(BinaryHeader, RoundTripsMixedEncodings) {
    auto fields = std::vector{tag_field(),
        dictionary_field("signed", FieldType::SignedInteger,
                         {std::bit_cast<std::uint64_t>(std::int64_t{-7}), 3, std::uint64_t{1} << 50}, true),
        FieldValueInfo::create_custom("plain", FieldType::UnsignedInteger, std::nullopt, UnsignedRange{10, 20}),
        dictionary_field("constant", FieldType::UnsignedInteger, {42})};
    const auto layout = build_record_layout(fields);
    EXPECT_EQ(layout.find_field(std::string("signed"))->bit_width, 2u) << "three values plus ANY";
    EXPECT_EQ(layout.find_field(std::string("constant"))->bit_width, 0u);
    auto bytes = write_binary_header(layout);
    const auto header_size = bytes.size();
    const RecordValues values{FieldValue{std::uint64_t{1003}}, FieldValue{std::int64_t{-7}},
                              FieldValue{std::uint64_t{15}}, FieldValue{std::uint64_t{42}}};
    const RecordValues wildcard{FieldValue{std::uint64_t{1000}}, Wildcard{},
                                FieldValue{std::uint64_t{20}}, FieldValue{std::uint64_t{42}}};
    for (const auto& record : {values, wildcard}) {
        const auto packed = pack_record(RecordPacker(layout), record);
        bytes.insert(bytes.end(), packed.begin(), packed.end());
    }
    const auto header = read_binary_header(bytes);
    expect_same_layout(layout, header.layout);
    const auto record_size = layout.get_record_size_bytes();
    EXPECT_EQ(decode_record(header.layout, std::span(bytes).subspan(header_size, record_size)), values);
    EXPECT_EQ(decode_record(header.layout, std::span(bytes).subspan(header_size + record_size)), wildcard);
}

TEST(BinaryHeader, RejectsMalformedDictionaries) {
    for (std::size_t length = 0; length < golden_dictionary_header.size(); ++length)
        EXPECT_THROW((void)read_binary_header(std::span(golden_dictionary_header).first(length)), std::invalid_argument)
            << "length " << length;
    // A first entry other than the base; entry widths of zero for three values, beyond 64 bits,
    // beyond the header, and with nonzero padding; codes wider than the field; the entries read
    // as trailing bytes of an offset field; and an unknown encoding.
    for (const auto [offset, value] :
         {std::pair{78, 1}, {77, 0}, {77, 65}, {77, 41}, {77, 39}, {45, 1}, {75, 0}, {75, 2}}) {
        auto corrupted = golden_dictionary_header;
        corrupted[offset] = static_cast<std::byte>(value);
        EXPECT_THROW((void)read_binary_header(corrupted), std::invalid_argument)
            << "byte " << offset << " = " << value;
    }
}

TEST(BinaryHeader, StoresRankCountAndCountEncodings) {
    const RankCountEncodings encodings{{3, 2}, {0, 0}, {0xfffffffe, 1}};
    const auto header = read_binary_header(write_binary_header(simple_layout, 8, encodings, 1000));
    EXPECT_EQ(header.rank_count, 8u);
    EXPECT_EQ(header.rank_count_encodings, encodings);
    EXPECT_EQ(header.rank_table_offset_bytes, 1000u);
    const auto empty = read_binary_header(golden_header);
    EXPECT_EQ(empty.rank_count, 0u);
    EXPECT_EQ(empty.rank_count_encodings, RankCountEncodings{});
    EXPECT_EQ(empty.rank_table_offset_bytes, golden_header.size()) << "without an offset, the table follows";
    // Counts are 32-bit: more bits, or a minimum that the stored values would push past 2^32 - 1.
    for (const auto& invalid : {RankCountEncoding{0, 33}, RankCountEncoding{0xffffffff, 1},
                                RankCountEncoding{1, 32}})
        EXPECT_THROW((void)write_binary_header(simple_layout, 8, {{}, invalid, {}}), std::invalid_argument);
    EXPECT_NO_THROW((void)write_binary_header(simple_layout, 8, {{0, 32}, {0xffffffff, 0}, {}}));
}

// Version 4 widths follow each rank's node count; version 3 has one width for all ranks.
TEST(BinaryHeader, GivesEachRankItsIndexWidth) {
    const auto header = read_binary_header(golden_header);
    for (const auto [node_count, bits] : {std::pair{0u, 1u}, {1u, 1u}, {2u, 1u}, {3u, 2u}, {256u, 8u}, {257u, 9u},
                                         {0xffffffffu, 32u}})
        EXPECT_EQ(get_node_index_bits(header, node_count), bits) << node_count;
    for (const auto index_bits : {1u, 5u, 64u}) {
        const auto v3 = read_binary_header(write_version3_binary_header(simple_layout, 8, index_bits));
        EXPECT_EQ(v3.rank_count, 8u);
        EXPECT_EQ(v3.rank_table_offset_bytes, v3.header_size_bytes);
        EXPECT_EQ(get_node_index_bits(v3, 3), index_bits);
    }
    for (const auto index_bits : {0u, 65u, 256u})
        EXPECT_THROW((void)write_version3_binary_header(simple_layout, 8, index_bits), std::invalid_argument)
            << index_bits;
}

TEST(BinaryHeader, KeepsAnExplicitRankTableOffset) {
    for (auto [bytes, position] : {std::pair{write_binary_header(simple_layout, 8), 34},
                                   {write_version3_binary_header(simple_layout, 8, 5), 35}}) {
        write_little_endian(std::uint64_t{1024}, std::span(bytes).subspan(position, 8));
        EXPECT_EQ(read_binary_header(bytes).rank_table_offset_bytes, 1024u);
        write_little_endian(std::uint64_t{bytes.size() - 1}, std::span(bytes).subspan(position, 8));
        EXPECT_THROW((void)read_binary_header(bytes), std::invalid_argument) << "table inside the header";
    }
}

TEST(BinaryHeader, IsFollowedByPackedRecords) {
    const auto layout = mixed_layout();
    auto bytes = write_binary_header(layout);
    const auto header_size = bytes.size();
    const RecordValues values{Wildcard{}, FieldValue{std::int64_t{-1000}}, FieldValue{std::uint64_t{7}},
                              FieldValue{std::uint64_t{255}}};
    const auto packed = pack_record(RecordPacker(layout), values);
    bytes.insert(bytes.end(), packed.begin(), packed.end());
    const auto header = read_binary_header(bytes);
    expect_same_layout(layout, header.layout);
    EXPECT_EQ(header.header_size_bytes, header_size);
    EXPECT_EQ(decode_record(header.layout, std::span(bytes).subspan(header.header_size_bytes)), values);
}

TEST(BinaryHeader, RoundTripsExplicitAndExtremeLayouts) {
    auto explicit_layout = mixed_layout();
    explicit_layout.fields[0].bit_offset = 32;
    explicit_layout.fields[1].bit_offset = 16;
    explicit_layout.fields[2].bit_offset = 20;
    explicit_layout.fields[3].bit_offset = 0;
    explicit_layout.record_size_bits = 40;
    expect_same_layout(explicit_layout, read_binary_header(write_binary_header(explicit_layout)).layout);

    const auto extremes = build_record_layout({
        FieldValueInfo::create_custom("u", FieldType::UnsignedInteger, std::nullopt,
                                      UnsignedRange{0, std::numeric_limits<std::uint64_t>::max()}),
        FieldValueInfo::create_custom("s", FieldType::SignedInteger, std::nullopt,
                                      SignedRange{std::numeric_limits<std::int64_t>::min(), std::numeric_limits<std::int64_t>::max()})});
    expect_same_layout(extremes, read_binary_header(write_binary_header(extremes)).layout);
}

TEST(BinaryHeader, RejectsTruncatedHeaders) {
    for (const auto& golden : {golden_header, golden_v3_header})
        for (std::size_t length = 0; length < golden.size(); ++length)
            EXPECT_THROW((void)read_binary_header(std::span(golden).first(length)), std::invalid_argument)
                << "length " << length;
}

TEST(BinaryHeader, RejectsCorruptedBytes) {
    for (const auto [offset, value] : {std::pair{0, 0}, {8, 1}, {10, 29}, {10, 255}, {26, 255}, {34, 0}, {34, 65},
                                       {35, 0}, {43, 2}, {44, 0}, {44, 3}, {45, 0}, {45, 65}, {46, 2}, {47, 255},
                                       {71, 0}, {71, 255}, {75, 2}, {75, 255}}) {
        auto corrupted = golden_v3_header;
        corrupted[offset] = static_cast<std::byte>(value);
        EXPECT_THROW((void)read_binary_header(corrupted), std::invalid_argument)
            << "byte " << offset << " = " << value;
    }
    // Version 4: an unknown version, a table offset inside the header, and count encodings
    // wider than 32 bits.
    for (const auto [offset, value] : {std::pair{8, 5}, {34, 0}, {46, 33}, {51, 255}, {56, 33}}) {
        auto corrupted = golden_header;
        corrupted[offset] = static_cast<std::byte>(value);
        EXPECT_THROW((void)read_binary_header(corrupted), std::invalid_argument)
            << "byte " << offset << " = " << value;
    }
}

TEST(BinaryHeader, RejectsInconsistentSizes) {
    auto extra = golden_v3_header;
    extra.push_back(std::byte{0});
    write_little_endian(std::uint64_t(extra.size()), std::span(extra).subspan(10, 8));
    write_little_endian(std::uint64_t(extra.size()), std::span(extra).subspan(35, 8));
    EXPECT_THROW((void)read_binary_header(extra), std::invalid_argument) << "trailing byte inside the header";

    auto bad_name = write_version3_binary_header(build_record_layout(
        {FieldValueInfo::create_custom("x", FieldType::UnsignedInteger, std::nullopt, UnsignedRange{0, 1})}));
    write_little_endian(std::uint32_t{1000}, std::span(bad_name).subspan(71, 4));
    EXPECT_THROW((void)read_binary_header(bad_name), std::invalid_argument) << "name length past the header";

    auto invalid_layout = simple_layout;
    invalid_layout.fields[0].bit_width = 65;
    EXPECT_THROW((void)write_binary_header(invalid_layout), std::invalid_argument);
}
