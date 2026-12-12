#include "TestHelpers.hpp"
#include "conversion/TraceAnalysis.hpp"
#include "trace_format/BinaryIO.hpp"
#include "trace_format/RecordLayout.hpp"

#include <gmock/gmock.h>
#include <gtest/gtest.h>

#include <bit>
#include <limits>
#include <memory>
#include <sstream>
#include <tuple>
#include <string>
#include <string_view>

using namespace traceschema;
using test_helpers::RejectsWith;

namespace {

constexpr auto u = FieldType::UnsignedInteger;
constexpr auto uint64_max = std::numeric_limits<std::uint64_t>::max();
constexpr auto int64_min = std::numeric_limits<std::int64_t>::min();
constexpr auto int64_max = std::numeric_limits<std::int64_t>::max();
constexpr std::uint64_t rank_count = 8;

// A field using all codes of its width, from zero or from the most negative value.
FieldStorageInfo layout(FieldIdentity identity, FieldType type, std::uint32_t bits, std::uint64_t offset) {
    const auto maximum = low_bit_mask(bits);
    const auto base = type == FieldType::SignedInteger ? FieldValue{-static_cast<std::int64_t>(maximum >> 1) - 1}
                                                       : FieldValue{std::uint64_t{0}};
    return {std::move(identity), type, bits, offset, OffsetEncoding{base, maximum}};
}

FieldValueInfo tag_with_range() {
    return FieldValueInfo::create_standard(FieldId::Tag, std::nullopt, UnsignedRange{0, 42});
}

FieldValueInfo with_wildcard(FieldValueInfo field) {
    field.has_wildcard = true;
    return field;
}

RecordLayout inferred_layout() {
    return build_record_layout({
        FieldValueInfo::create_standard(FieldId::Type), FieldValueInfo::create_standard(FieldId::Peer),
        tag_with_range(), FieldValueInfo::create_standard(FieldId::Size, std::nullopt, UnsignedRange{0, 1024}),
        FieldValueInfo::create_custom("gpu_id", u, std::nullopt, UnsignedRange{0, 7}),
        FieldValueInfo::create_custom("delta", FieldType::SignedInteger, std::nullopt, SignedRange{-8, 7})},
        rank_count);
}

RecordLayout offset_tags() {
    return build_record_layout({FieldValueInfo::create_standard(FieldId::Tag, 1, UnsignedRange{1000, 1001})});
}

RecordLayout high_unsigned() {
    return build_record_layout({FieldValueInfo::create_standard(
        FieldId::Size, std::nullopt, UnsignedRange{uint64_max - 1, uint64_max})});
}

RecordLayout constant_size() {
    return build_record_layout({FieldValueInfo::create_standard(FieldId::Size, std::nullopt, UnsignedRange{1024, 1024})});
}

FieldValueInfo full_signed_range() {
    return FieldValueInfo::create_custom("delta", FieldType::SignedInteger, std::nullopt,
                                         SignedRange{int64_min, int64_max});
}

} // namespace

TEST(RecordLayout, RoundsBitsUpToBytes) {
    EXPECT_EQ(round_up_to_byte(0), 0u);
    EXPECT_EQ(round_up_to_byte(1), 8u);
    EXPECT_EQ(round_up_to_byte(8), 8u);
    EXPECT_EQ(round_up_to_byte(9), 16u);
    EXPECT_EQ(round_up_to_byte(uint64_max - 7), uint64_max - 7);
    EXPECT_EQ(round_up_to_byte(uint64_max - 8), uint64_max - 7);
    EXPECT_THAT([] { (void)round_up_to_byte(uint64_max); }, RejectsWith("overflows"));
}

TEST(RecordLayout, FormatsValuesAndTypes) {
    using schema_helpers::format_field_value;
    using schema_helpers::get_value_type;
    EXPECT_EQ(format_field_value(Wildcard{}), "ANY");
    EXPECT_THAT([] { (void)get_value_type(Wildcard{}); }, RejectsWith("numeric value type"));
    EXPECT_EQ(get_value_type(FieldValue{std::uint64_t{1}}), FieldType::UnsignedInteger);
    EXPECT_EQ(get_value_type(FieldValue{std::int64_t{-1}}), FieldType::SignedInteger);
    EXPECT_EQ(format_field_value(FieldValue{uint64_max}), "18446744073709551615");
    EXPECT_EQ(format_field_value(FieldValue{int64_min}), "-9223372036854775808");
    EXPECT_THAT([] { (void)schema_helpers::get_field_type_name(static_cast<FieldType>(99)); },
                RejectsWith("Unsupported"));
}

TEST(RecordLayout, PacksFieldsAndFindsThem) {
    const auto packed = create_packed_schema({layout(FieldId::Type, u, 2, 0), layout(FieldId::Peer, u, 3, 0),
                                              layout(FieldId::Tag, u, 6, 0), layout(std::string("gpu_id"), u, 8, 0)});
    EXPECT_EQ(packed.fields[2].bit_offset, 5u);
    EXPECT_EQ(packed.record_size_bits, 24u);
    EXPECT_EQ(packed.get_record_size_bytes(), 3u);
    EXPECT_NE(packed.find_field("gpu_id"), nullptr);
    EXPECT_EQ(packed.find_field("absent"), nullptr);
    EXPECT_EQ(packed.find_field(FieldId::Tag), &packed.fields[2]);
    EXPECT_EQ(packed.find_field(FieldId::Size), nullptr);

    std::string source_name = "prefix_gpu_id_suffix";
    const std::string_view slice(source_name.data() + 7, 6);
    EXPECT_EQ(packed.find_field(slice), &packed.fields[3]);
    const auto owned_spec = FieldValueInfo::create_custom(slice, u);
    source_name.assign(source_name.size(), 'x');
    EXPECT_EQ(std::get<std::string>(owned_spec.field), "gpu_id") << "the spec did not own its name";
}

TEST(RecordLayout, ChecksRequirementsAgainstFields) {
    const auto packed = create_packed_schema({layout(FieldId::Type, u, 2, 0), layout(FieldId::Peer, u, 3, 0),
                                              layout(FieldId::Tag, u, 6, 0), layout(std::string("gpu_id"), u, 8, 0)});
    // A custom field named tag cannot impersonate the standard Tag ID.
    const auto custom_tag = create_packed_schema({layout(std::string("tag"), u, 6, 0)});
    EXPECT_THAT([&] { custom_tag.check_requirements({require_field<std::uint32_t>(FieldId::Tag)}); }, RejectsWith("tag"));
    const auto unnamed = create_packed_schema({layout(FieldId::Tag, u, 6, 0)});
    EXPECT_NO_THROW(unnamed.check_requirements({require_field<std::uint32_t>(FieldId::Tag)}));
    EXPECT_NO_THROW(packed.check_requirements({require_field<std::uint8_t>(std::string("gpu_id"))}));
    // Extra and custom fields are allowed.
    EXPECT_NO_THROW(packed.check_requirements({require_field<std::uint32_t>(FieldId::Tag)}));
    EXPECT_THAT([&] { packed.check_requirements({require_field<std::uint32_t>(std::string("comm_id"))}); },
                RejectsWith("comm_id"));
    EXPECT_THAT([&] { packed.check_requirements({require_field<std::int32_t>(FieldId::Tag)}); }, RejectsWith("tag"));

    const auto wide_tag = create_packed_schema({layout(FieldId::Tag, u, 40, 0)});
    EXPECT_THAT([&] { wide_tag.check_requirements({require_field<std::uint32_t>(FieldId::Tag)}); }, RejectsWith("tag"));
    EXPECT_NO_THROW(wide_tag.check_requirements({require_field<std::uint64_t>(FieldId::Tag)}));
    const auto signed_field = create_packed_schema({layout(std::string("delta"), FieldType::SignedInteger, 8, 0)});
    EXPECT_NO_THROW(signed_field.check_requirements({require_field<std::int8_t>(std::string("delta"))}));
    EXPECT_THAT([&] { signed_field.check_requirements({require_field<std::uint8_t>(std::string("delta"))}); },
                RejectsWith("delta"));
}

TEST(RecordLayout, RejectsInvalidPackedSchemas) {
    EXPECT_THAT([] { (void)create_packed_schema({layout(FieldId::Tag, u, 6, 0), layout(FieldId::Tag, u, 6, 0)}); },
                RejectsWith("Duplicate"));
    EXPECT_THAT([] { (void)create_packed_schema({layout(static_cast<FieldId>(99), u, 8, 0)}); }, RejectsWith("ID"));
    EXPECT_THAT([] { (void)create_packed_schema({layout(std::string(""), u, 8, 0)}); }, RejectsWith("name"));
    EXPECT_THAT([] { (void)create_packed_schema({layout(std::string("x"), u, 65, 0)}); }, RejectsWith("0..64"));
    EXPECT_THAT([] { (void)create_packed_schema({layout(std::string("x"), static_cast<FieldType>(99), 8, 0)}); },
                RejectsWith("type"));
    EXPECT_THAT([] { (void)create_packed_schema({layout(std::string("x"), u, 8, 0), layout(std::string("x"), u, 8, 0)}); },
                RejectsWith("Duplicate"));
}

// Explicit layouts need not be in offset order and may contain padding.
TEST(RecordLayout, ValidatesExplicitLayouts) {
    const RecordLayout unordered_with_padding{{layout(FieldId::Tag, u, 16, 16), layout(FieldId::Peer, u, 8, 0)}, 40};
    const RecordLayout no_fields{{}, 8};
    const RecordLayout partial_byte{{layout(std::string("x"), u, 1, 0)}, 7};
    const RecordLayout overlapping{{layout(std::string("x"), u, 8, 0), layout(std::string("y"), u, 8, 4)}, 16};
    const RecordLayout past_the_end{{layout(std::string("x"), u, 16, 1)}, 16};
    const RecordLayout offset_overflow{{layout(std::string("x"), u, 8, uint64_max)}, 16};
    EXPECT_NO_THROW(unordered_with_padding.validate_layout());
    EXPECT_THAT([&] { no_fields.validate_layout(); }, RejectsWith("at least one"));
    EXPECT_THAT([&] { partial_byte.validate_layout(); }, RejectsWith("multiple of 8"));
    EXPECT_THAT([&] { overlapping.validate_layout(); }, RejectsWith("Overlapping"));
    EXPECT_THAT([&] { past_the_end.validate_layout(); }, RejectsWith("exceeds"));
    EXPECT_THAT([&] { offset_overflow.validate_layout(); }, RejectsWith("exceeds"));
    EXPECT_NO_THROW(create_packed_schema({layout(std::string("signed"), FieldType::SignedInteger, 64, 0)}).validate_layout());
}

// Constant fields take no bits; a record still occupies at least one byte.
TEST(RecordLayout, StoresConstantFieldsInZeroBits) {
    EXPECT_EQ(create_packed_schema({layout(std::string("x"), u, 0, 0)}).record_size_bits, 8u);
    const auto with_constant = create_packed_schema(
        {layout(FieldId::Type, u, 2, 0), layout(std::string("x"), u, 0, 0), layout(std::string("y"), u, 3, 0)});
    EXPECT_EQ(with_constant.find_field("x")->bit_offset, 2u);
    EXPECT_EQ(with_constant.find_field("y")->bit_offset, 2u);
    EXPECT_EQ(with_constant.record_size_bits, 8u);
    EXPECT_EQ(constant_size().fields[0].bit_width, 0u);
}

TEST(BuildRecordLayout, InfersWidthsFromRanges) {
    const auto inferred = inferred_layout();
    EXPECT_EQ(inferred.find_field(FieldId::Type)->bit_width, 2u);
    EXPECT_EQ(inferred.find_field(FieldId::Peer)->bit_width, 3u);
    EXPECT_EQ(inferred.find_field(FieldId::Tag)->bit_width, 6u);
    EXPECT_EQ(inferred.find_field(FieldId::Size)->bit_width, 11u);
    EXPECT_EQ(inferred.find_field("gpu_id")->bit_width, 3u);
    EXPECT_EQ(inferred.find_field("delta")->bit_width, 4u);
    EXPECT_EQ(inferred.record_size_bits, 32u);
    EXPECT_EQ(build_record_layout({FieldValueInfo::create_standard(FieldId::Tag, 24, UnsignedRange{0, 42})})
                  .fields[0].bit_width, 24u) << "explicit width was not preserved";
    EXPECT_EQ(build_record_layout({FieldValueInfo::create_standard(FieldId::Tag, std::nullopt, UnsignedRange{1000, 1001})})
                  .fields[0].bit_width, 1u) << "base-offset inference failed";
    EXPECT_EQ(build_record_layout({FieldValueInfo::create_custom("delta", FieldType::SignedInteger, std::nullopt,
                                                                 SignedRange{-1001, -1000})}).fields[0].bit_width, 1u)
        << "negative range did not shrink";
    EXPECT_EQ(build_record_layout({full_signed_range()}).fields[0].bit_width, 64u);
    for (auto id : {FieldId::Cpu, FieldId::Nic, FieldId::DependencyCount, FieldId::FinishDependentsCount,
                    FieldId::FinishDependentsIndex, FieldId::StartDependentsCount, FieldId::StartDependentsIndex})
        EXPECT_EQ(build_record_layout({FieldValueInfo::create_standard(id, std::nullopt, UnsignedRange{0, 255})})
                      .fields[0].bit_width, 8u) << "field " << static_cast<int>(id);
}

TEST(BuildRecordLayout, RejectsInvalidDefinitions) {
    EXPECT_THAT([] { (void)build_record_layout({FieldValueInfo::create_standard(FieldId::Tag, 24)}); },
                RejectsWith("Missing value range"));
    EXPECT_THAT([] { (void)build_record_layout({FieldValueInfo::create_standard(FieldId::Tag)}); },
                RejectsWith("Missing value range"));
    EXPECT_THAT([] { (void)build_record_layout({FieldValueInfo::create_standard(FieldId::Tag, 5, UnsignedRange{0, 42})}); },
                RejectsWith("too small"));
    for (int width : {0, -1, 65})
        EXPECT_THAT([&] { (void)build_record_layout({FieldValueInfo::create_standard(FieldId::Tag, width)}); },
                    RejectsWith("1..64")) << "width " << width;
    EXPECT_THAT([] { (void)build_record_layout({FieldValueInfo::create_standard(FieldId::Type, 1)}); },
                RejectsWith("too small"));
    EXPECT_THAT([] { (void)build_record_layout({FieldValueInfo::create_custom("unknown", static_cast<FieldType>(99), 8,
                                                                              UnsignedRange{0, 7})}); },
                RejectsWith("type"));
    auto signed_tag = tag_with_range();
    signed_tag.type = FieldType::SignedInteger;
    EXPECT_THAT([&] { (void)build_record_layout({signed_tag}); }, RejectsWith("type"));
    EXPECT_THAT([] { (void)build_record_layout({tag_with_range(), tag_with_range()}); }, RejectsWith("Duplicate"));
    EXPECT_THAT([] { (void)build_record_layout({FieldValueInfo::create_standard(FieldId::Peer, std::nullopt,
                                                                                UnsignedRange{0, 8})}, rank_count); },
                RejectsWith("num_ranks"));
    EXPECT_THAT([] { (void)build_record_layout({FieldValueInfo::create_custom("delta", FieldType::SignedInteger,
                                                                              std::nullopt, SignedRange{8, 7})}); },
                RejectsWith("value range"));
    auto wrong_range = tag_with_range();
    wrong_range.value_range = SignedRange{0, 42};
    EXPECT_THAT([&] { (void)build_record_layout({wrong_range}); }, RejectsWith("unsigned value range"));
    wrong_range.value_range = UnsignedRange{43, 42};
    EXPECT_THAT([&] { (void)build_record_layout({wrong_range}); }, RejectsWith("unsigned value range"));
    auto unsigned_range_for_signed = full_signed_range();
    unsigned_range_for_signed.value_range = UnsignedRange{0, 42};
    EXPECT_THAT([&] { (void)build_record_layout({unsigned_range_for_signed}); }, RejectsWith("signed value range"));
    EXPECT_THAT([] { (void)build_record_layout({FieldValueInfo::create_custom("", u, 8)}); }, RejectsWith("name"));
    EXPECT_THAT([] { (void)build_record_layout({FieldValueInfo::create_standard(static_cast<FieldId>(99), 8)}); },
                RejectsWith("ID"));
}

TEST(BuildRecordLayout, ReservesWildcardCodes) {
    EXPECT_EQ(build_record_layout({with_wildcard(FieldValueInfo::create_standard(FieldId::Peer))}, 8).fields[0].bit_width, 4u);
    auto custom = with_wildcard(FieldValueInfo::create_custom("channel", u, std::nullopt, UnsignedRange{0, 7}));
    EXPECT_EQ(build_record_layout({custom}).fields[0].bit_width, 4u);
    custom.type = FieldType::SignedInteger;
    custom.value_range = SignedRange{-8, 7};
    EXPECT_EQ(build_record_layout({custom}).fields[0].bit_width, 5u) << "signed wildcard capacity";
    custom.value_range = SignedRange{-7, 7};
    EXPECT_EQ(build_record_layout({custom}).fields[0].bit_width, 4u) << "signed spare code ignored";
    custom.value_range = SignedRange{int64_min, int64_max};
    EXPECT_THAT([&] { (void)build_record_layout({custom}); }, RejectsWith("No room for wildcard"));

    auto tag = with_wildcard(FieldValueInfo::create_standard(FieldId::Tag, std::nullopt, UnsignedRange{0, 63}));
    EXPECT_EQ(build_record_layout({tag}).fields[0].bit_width, 7u) << "tag wildcard collision";
    std::get<UnsignedRange>(*tag.value_range).maximum = uint64_max;
    EXPECT_THAT([&] { (void)build_record_layout({tag}); }, RejectsWith("wildcard"));
    tag.has_wildcard = false;
    EXPECT_EQ(build_record_layout({tag}).fields[0].bit_width, 64u);

    auto explicit_width = with_wildcard(FieldValueInfo::create_standard(FieldId::Tag, std::nullopt, UnsignedRange{42, 42}));
    explicit_width.value_range.reset();
    explicit_width.width = 8;
    EXPECT_THAT([&] { (void)build_record_layout({explicit_width}); }, RejectsWith("Missing value range"));
}

TEST(OffsetEncoding, EncodesRelativeToTheBase) {
    const auto tags = offset_tags();
    const auto& encoding = *tags.fields[0].encoding.get_offset();
    EXPECT_EQ(std::get<std::uint64_t>(encoding.value_base), 1000u);
    EXPECT_EQ(encoding.encode(std::uint64_t{1000}), 0u);
    EXPECT_EQ(encoding.encode(std::uint64_t{1001}), 1u);
    EXPECT_EQ(std::get<std::uint64_t>(encoding.decode(1)), 1001u);
    EXPECT_THAT([&] { (void)encoding.encode(std::uint64_t{999}); }, RejectsWith("below"));
    EXPECT_THAT([&] { (void)encoding.encode(std::uint64_t{1002}); }, RejectsWith("exceeds"));
    EXPECT_THAT([&] { (void)encoding.decode(2); }, RejectsWith("exceeds"));
    EXPECT_THAT([&] { (void)encoding.encode(std::int64_t{1000}); }, RejectsWith("type"));
    EXPECT_THAT([&] { (void)encoding.encode(Wildcard{}); }, RejectsWith("wildcard"));
}

// Small encoded offsets must not hide values too large for the reader.
TEST(OffsetEncoding, RequirementsSeeDecodedValues) {
    const auto tags = offset_tags();
    EXPECT_THAT([&] { tags.check_requirements({require_field<std::uint8_t>(FieldId::Tag)}); }, RejectsWith("tag"));
    EXPECT_NO_THROW(tags.check_requirements({require_field<std::uint16_t>(FieldId::Tag)}));
    const auto narrow_signed = build_record_layout({FieldValueInfo::create_custom(
        "delta", FieldType::SignedInteger, std::nullopt, SignedRange{-1001, -1000})});
    EXPECT_NO_THROW(narrow_signed.check_requirements({require_field<std::int16_t>(std::string("delta"))}));
    EXPECT_THAT([&] { narrow_signed.check_requirements({require_field<std::int8_t>(std::string("delta"))}); },
                RejectsWith("delta"));
}

TEST(OffsetEncoding, RoundTripsBoundaryValues) {
    const auto signed_schema = build_record_layout({full_signed_range()});
    const auto& signed_encoding = signed_schema.fields[0].encoding;
    for (auto value : {int64_min, std::int64_t{-1}, std::int64_t{0}, int64_max})
        EXPECT_EQ(std::get<std::int64_t>(signed_encoding.decode(signed_encoding.encode(value))), value);
    const auto high = high_unsigned();
    EXPECT_EQ(std::get<std::uint64_t>(high.fields[0].encoding.decode(1)), uint64_max);
    const OffsetEncoding signed_upper{int64_max, 1};
    const OffsetEncoding signed_negative{std::int64_t{-1}, uint64_max};
    EXPECT_THAT([&] { (void)signed_upper.decode(1); }, RejectsWith("overflows signed"));
    EXPECT_THAT([&] { (void)signed_negative.decode(uint64_max); }, RejectsWith("overflows signed"));
}

TEST(OffsetEncoding, EncodesWildcardsAfterTheRange) {
    const auto constant_schema = build_record_layout(
        {with_wildcard(FieldValueInfo::create_standard(FieldId::Tag, std::nullopt, UnsignedRange{42, 42}))});
    EXPECT_EQ(constant_schema.fields[0].bit_width, 1u) << "a constant plus ANY needs only two codes";
    const auto& constant = constant_schema.fields[0].encoding;
    EXPECT_EQ(constant.get_wildcard_code(), 1u);
    EXPECT_EQ(constant.encode(Wildcard{}), 1u);
    EXPECT_TRUE(std::holds_alternative<Wildcard>(constant.decode(1)));
    EXPECT_EQ(std::get<std::uint64_t>(constant.decode(0)), 42u);
    EXPECT_THAT([&] { (void)constant.decode(2); }, RejectsWith("exceeds"));

    const auto pair_schema = build_record_layout(
        {with_wildcard(FieldValueInfo::create_standard(FieldId::Tag, std::nullopt, UnsignedRange{1000, 1001}))});
    const auto& pair = pair_schema.fields[0].encoding;
    EXPECT_EQ(pair_schema.fields[0].bit_width, 2u);
    EXPECT_EQ(pair.encode(Wildcard{}), 2u);
    EXPECT_TRUE(std::holds_alternative<Wildcard>(pair.decode(2)));
    EXPECT_EQ(std::get<std::uint64_t>(pair.decode(1)), 1001u);

    const auto signed_schema = build_record_layout({with_wildcard(
        FieldValueInfo::create_custom("signed_any", FieldType::SignedInteger, std::nullopt, SignedRange{-1, 1}))});
    EXPECT_TRUE(std::holds_alternative<Wildcard>(signed_schema.fields[0].encoding.decode(3)));
    EXPECT_EQ(signed_schema.fields[0].encoding.encode(Wildcard{}), 3u);
}

// Codes are indices in numeric order, so signed values sort by value, not bit pattern.
TEST(DictionaryEncoding, EncodesIndicesInNumericOrder) {
    const auto bits = [](std::int64_t value) { return std::bit_cast<std::uint64_t>(value); };
    const auto dictionary = create_dictionary_encoding(
        FieldType::SignedInteger, {bits(int64_max), bits(-5), bits(1000), bits(-5), bits(int64_min)}, true);
    EXPECT_EQ(dictionary.get_maximum_code(), 3u) << "duplicates are dropped";
    EXPECT_EQ(dictionary.encode(int64_min), 0u);
    EXPECT_EQ(dictionary.encode(std::int64_t{-5}), 1u);
    EXPECT_EQ(dictionary.encode(std::int64_t{1000}), 2u);
    EXPECT_EQ(dictionary.encode(int64_max), 3u);
    EXPECT_EQ(dictionary.encode(Wildcard{}), 4u);
    for (std::uint64_t code = 0; code <= 4; ++code)
        EXPECT_EQ(dictionary.encode(dictionary.decode(code)), code);
    EXPECT_THAT([&] { (void)dictionary.encode(std::int64_t{0}); }, RejectsWith("not in the field's dictionary"));
    EXPECT_THAT([&] { (void)dictionary.encode(std::uint64_t{1000}); }, RejectsWith("type"));
    EXPECT_THAT([&] { (void)dictionary.decode(5); }, RejectsWith("exceeds"));

    const FieldEncoding encoding = dictionary;
    EXPECT_EQ(encoding.get_kind(), EncodingKind::Dictionary);
    EXPECT_EQ(encoding.get_minimum(), FieldValue{int64_min});
    EXPECT_EQ(encoding.get_maximum(), FieldValue{int64_max});
}

// Renumbered codes decode to themselves: readers see the index, and the header stores no values.
TEST(DictionaryEncoding, RenumberedCodesDecodeToThemselves) {
    const auto bits = [](std::int64_t value) { return std::bit_cast<std::uint64_t>(value); };
    const FieldEncoding renumbered = create_dictionary_encoding(
        FieldType::SignedInteger, {bits(1000), bits(-5), bits(int64_min)}, true, true);
    EXPECT_EQ(renumbered.encode(std::int64_t{-5}), 1u);
    EXPECT_EQ(renumbered.decode(1), FieldValue{std::int64_t{1}});
    EXPECT_TRUE(std::holds_alternative<Wildcard>(renumbered.decode(3)));
    EXPECT_EQ(renumbered.get_minimum(), FieldValue{std::int64_t{0}});
    EXPECT_EQ(renumbered.get_maximum(), FieldValue{std::int64_t{2}});
    EXPECT_EQ(renumbered.get_first_value(), FieldValue{int64_min}) << "what code 0 encodes";
    EXPECT_EQ(renumbered.get_kind(), EncodingKind::Offset) << "stored as offset codes";
    EXPECT_EQ(renumbered.get_stored_dictionary(), nullptr);
    EXPECT_EQ(get_encoding_mode(renumbered), EncodingMode::Renumber);

    // Renumbering keeps only equality and order, so only custom fields and tags may use it.
    for (const auto id : {FieldId::Size, FieldId::Peer, FieldId::DependencyCount, FieldId::FinishDependentsIndex})
        EXPECT_FALSE(can_use_encoding(id, EncodingMode::Renumber)) << schema_helpers::get_standard_field_name(id);
    EXPECT_TRUE(can_use_encoding(FieldId::Tag, EncodingMode::Renumber));
    EXPECT_TRUE(can_use_encoding(std::string("gpu_id"), EncodingMode::Renumber));
    EXPECT_EQ(parse_encoding_mode("RENUMBER"), EncodingMode::Renumber);
    EXPECT_EQ(get_encoding_mode_name(EncodingMode::Renumber), "renumber");
    EXPECT_THAT([] { (void)parse_encoding_mode("index"); }, RejectsWith("index"));
}

TEST(DictionaryEncoding, RejectsInvalidDictionaries) {
    using Values = std::vector<std::uint64_t>;
    const auto shared = [](Values values) { return std::make_shared<const Values>(std::move(values)); };
    EXPECT_THAT([&] { DictionaryEncoding(u, shared({})); }, RejectsWith("at least one"));
    EXPECT_THAT([&] { DictionaryEncoding(u, nullptr); }, RejectsWith("at least one"));
    EXPECT_THAT([&] { DictionaryEncoding(u, shared({2, 1})); }, RejectsWith("ascending"));
    EXPECT_THAT([&] { DictionaryEncoding(u, shared({1, 1})); }, RejectsWith("distinct"));
    EXPECT_THAT([&] { DictionaryEncoding(FieldType::SignedInteger, shared({0, uint64_max})); }, RejectsWith("ascending"))
        << "-1 sorts before 0";

    // The simulators decrement depcnt in place; type needs two bits either way.
    for (const auto id : {FieldId::DependencyCount, FieldId::Type}) {
        auto standard = FieldValueInfo::create_standard(id, std::nullopt, UnsignedRange{1, 2});
        standard.encoding = EncodingMode::Dictionary;
        EXPECT_THAT([&] { (void)build_record_layout({standard}); }, RejectsWith("cannot use dictionary encoding"));
    }
    auto size = FieldValueInfo::create_standard(FieldId::Size, std::nullopt, UnsignedRange{8, 1u << 30});
    size.encoding = EncodingMode::Dictionary;
    size.distinct_values = {8, 1u << 30};
    EXPECT_EQ(build_record_layout({size}).fields[0].bit_width, 1u);
    auto custom = FieldValueInfo::create_custom("x", u);
    custom.encoding = EncodingMode::Dictionary;
    custom.distinct_values = {3, 9, 27};
    custom.width = 1;
    EXPECT_THAT([&] { (void)build_record_layout({custom}); }, RejectsWith("too small"));
    custom.width = std::nullopt;
    auto layout = build_record_layout({custom});
    EXPECT_EQ(layout.fields[0].bit_width, 2u);
    layout.fields[0].type = FieldType::SignedInteger;
    EXPECT_THAT([&] { layout.validate_layout(); }, RejectsWith("Dictionary type"));
    layout.fields[0].type = u;
    layout.fields[0].bit_width = 1;
    layout.fields[0].encoding = create_dictionary_encoding(u, {3, 9, 27}, false);
    EXPECT_THAT([&] { layout.validate_layout(); }, RejectsWith("width"));
}

TEST(RecordLayout, ValidateRejectsInconsistentEncodings) {
    auto mismatched_base = inferred_layout();
    mismatched_base.fields[0].encoding.get_offset()->value_base = std::int64_t{1};
    EXPECT_THAT([&] { mismatched_base.validate_layout(); }, RejectsWith("base type"));
    auto wildcard_base = offset_tags();
    wildcard_base.fields[0].encoding.get_offset()->value_base = Wildcard{};
    EXPECT_THAT([&] { wildcard_base.validate_layout(); }, RejectsWith("numeric value type"));

    auto narrow_wildcard = build_record_layout({with_wildcard(FieldValueInfo::create_standard(FieldId::Peer))}, 8);
    narrow_wildcard.fields[0].bit_width = 3;
    EXPECT_THAT([&] { narrow_wildcard.validate_layout(); }, RejectsWith("width"));
    auto no_wildcard_code = high_unsigned();
    no_wildcard_code.fields[0].encoding.get_offset()->maximum_offset = uint64_max;
    no_wildcard_code.fields[0].encoding.get_offset()->has_wildcard = true;
    EXPECT_THAT([&] { no_wildcard_code.validate_layout(); }, RejectsWith("wildcard"));

    auto offset_beyond_width = constant_size();
    offset_beyond_width.fields[0].encoding.get_offset()->maximum_offset = 2;
    EXPECT_THAT([&] { offset_beyond_width.validate_layout(); }, RejectsWith("width"));
    auto overflowing = high_unsigned();
    overflowing.fields[0].bit_width = 2;
    overflowing.record_size_bits = 8;
    overflowing.fields[0].encoding.get_offset()->maximum_offset = 2;
    EXPECT_THAT([&] { overflowing.validate_layout(); }, RejectsWith("overflows"));
}

TEST(TraceAnalysis, SizesNodeIndicesForTheLargestRank) {
    TraceAnalysis statistics;
    EXPECT_EQ(statistics.get_node_index_bits(), 1u);
    statistics.finish_rank(1, 1, 0);
    EXPECT_EQ(statistics.get_node_index_bits(), 1u);
    statistics.finish_rank(256, 1, 255);
    EXPECT_EQ(statistics.get_node_index_bits(), 8u);
    statistics.finish_rank(257, 1, 256);
    EXPECT_EQ(statistics.get_node_index_bits(), 9u);
    statistics.finish_rank(1000, 1, 999);
    statistics.finish_rank(2, 1, 1);
    EXPECT_EQ(statistics.get_node_index_bits(), 10u);
}

TEST(TraceAnalysis, InfersSchemaFromObservedValues) {
    TraceAnalysis observed;
    observed.observe(FieldId::Type, 1);
    observed.observe(FieldId::Size, 1000);
    observed.finish_rank(1, 1, 0);
    observed.observe(FieldId::Type, 2);
    observed.observe(FieldId::Size, 1001);
    observed.observe(FieldId::Tag, 42);
    observed.observe_wildcard(FieldId::Tag);
    observed.finish_rank(3, 1, 2);
    const auto schema = observed.create_schema(2);

    const auto* size = schema.find_field(FieldId::Size);
    ASSERT_NE(size, nullptr);
    EXPECT_EQ(size->bit_width, 1u);
    EXPECT_EQ(size->encoding.encode(FieldValue{std::uint64_t{1000}}), 0u);
    EXPECT_EQ(size->encoding.encode(FieldValue{std::uint64_t{1001}}), 1u);
    const auto* tag = schema.find_field(FieldId::Tag);
    ASSERT_NE(tag, nullptr);
    EXPECT_EQ(tag->encoding.get_wildcard_code(), 1u);
    EXPECT_EQ(tag->encoding.decode(0), FieldValue{std::uint64_t{42}});
    EXPECT_EQ(schema.find_field(FieldId::Type)->bit_width, 2u);
    EXPECT_EQ(schema.find_field(FieldId::Peer)->encoding.get_offset()->maximum_offset, 1u);

    std::ostringstream report;
    observed.print_report(report, schema);
    EXPECT_THAT(report.str(), testing::HasSubstr("Proposed node record: " + std::to_string(schema.record_size_bits)));
}

// Each analysis collects its own distinct values; merging unites them.
TEST(TraceAnalysis, CollectsDictionaryValues) {
    auto declared = FieldValueInfo::create_custom("stream", u);
    declared.encoding = EncodingMode::Dictionary;
    const std::vector<FieldValueInfo> custom_fields{declared};
    TraceAnalysis first(custom_fields), second(custom_fields);
    for (const auto value : {std::uint64_t{1} << 40, std::uint64_t{7}, std::uint64_t{7}})
        first.observe_custom_values(std::vector{FieldValue{value}});
    second.observe_custom_values(std::vector{FieldValue{std::uint64_t{123456}}});
    first.merge(second);
    const auto schema = first.create_schema(2);
    const auto* stream = schema.find_field(std::string("stream"));
    ASSERT_NE(stream, nullptr);
    ASSERT_NE(stream->encoding.get_dictionary(), nullptr);
    EXPECT_EQ(*stream->encoding.get_dictionary()->values, (std::vector<std::uint64_t>{7, 123456, std::uint64_t{1} << 40}));
    EXPECT_EQ(stream->bit_width, 2u) << "an offset encoding would need 41 bits";

    std::ostringstream report;
    first.print_report(report, schema);
    EXPECT_THAT(report.str(), testing::HasSubstr("dictionary (3 values)"));
}

// Observes the values of field "x" and finishes one rank of the given node count.
TraceAnalysis analyse(TraceAnalysis analysis, const std::vector<std::uint64_t>& values, std::uint64_t nodes) {
    for (const auto value : values) analysis.observe_custom_values(std::vector{FieldValue{value}});
    analysis.finish_rank(nodes, 1, 0);
    return analysis;
}

// The encoding field "x" gets, given its mode, values and node count, as in txt2bin: a dictionary
// pass follows when the first pass's estimates call for one.
EncodingKind chosen_encoding(EncodingMode mode, const std::vector<std::uint64_t>& values, std::uint64_t nodes) {
    auto declared = FieldValueInfo::create_custom("x", u);
    declared.encoding = mode;
    auto analysis = analyse(TraceAnalysis({declared}), values, nodes);
    if (auto dictionary_pass = analysis.prepare_dictionary_pass(2))
        analysis = analyse(std::move(*dictionary_pass), values, nodes);
    return analysis.create_schema(2).find_field(std::string("x"))->encoding.get_kind();
}

TEST(TraceAnalysis, AutoPicksTheSmallerEncoding) {
    const std::vector<std::uint64_t> sparse{7, 123456, std::uint64_t{1} << 40}; // 2 bits instead of 40
    EXPECT_EQ(chosen_encoding(EncodingMode::Auto, sparse, 100), EncodingKind::Dictionary);
    // The header packs 3 entries of 40 bits (2^40 - 7) after a width byte: 128 bits. 38 bits saved
    // on each of 3 nodes do not pay for them; 4 nodes do.
    EXPECT_EQ(chosen_encoding(EncodingMode::Auto, sparse, 3), EncodingKind::Offset);
    EXPECT_EQ(chosen_encoding(EncodingMode::Auto, sparse, 4), EncodingKind::Dictionary);
    // Dense values save no bits, so offset keeps the header free of entries.
    EXPECT_EQ(chosen_encoding(EncodingMode::Auto, {0, 1, 2, 3}, 1000), EncodingKind::Offset);
    EXPECT_EQ(chosen_encoding(EncodingMode::Auto, {}, 0), EncodingKind::Offset);
    // Explicit modes are kept.
    EXPECT_EQ(chosen_encoding(EncodingMode::Offset, sparse, 100), EncodingKind::Offset);
    EXPECT_EQ(chosen_encoding(EncodingMode::Dictionary, {0, 1, 2, 3}, 1), EncodingKind::Dictionary);
}

// auto-renumber renumbers whenever the indices are narrower than offsets, as it stores no values:
// even where every value is distinct and a dictionary's header would never pay.
TEST(TraceAnalysis, AutoRenumberRenumbersWhenTheIndicesAreNarrower) {
    const auto chosen_mode = [](const std::vector<std::uint64_t>& values, std::uint64_t nodes) {
        auto declared = FieldValueInfo::create_custom("x", u);
        declared.encoding = EncodingMode::AutoRenumber;
        auto analysis = analyse(TraceAnalysis({declared}), values, nodes);
        if (auto dictionary_pass = analysis.prepare_dictionary_pass(2))
            analysis = analyse(std::move(*dictionary_pass), values, nodes);
        return get_encoding_mode(analysis.create_schema(2).find_field(std::string("x"))->encoding);
    };
    const std::vector<std::uint64_t> sparse{7, 123456, std::uint64_t{1} << 40}; // 2 bits instead of 40
    EXPECT_EQ(chosen_mode(sparse, 3), EncodingMode::Renumber) << "a dictionary needs 4 nodes here";
    EXPECT_EQ(chosen_encoding(EncodingMode::Auto, sparse, 3), EncodingKind::Offset);
    // Dense values: the indices are as wide as the offsets.
    EXPECT_EQ(chosen_mode({0, 1, 2, 3}, 1000), EncodingMode::Offset);
    EXPECT_EQ(chosen_mode({}, 0), EncodingMode::Offset);

    EXPECT_EQ(parse_encoding_mode("Auto-Renumber"), EncodingMode::AutoRenumber);
    EXPECT_EQ(get_encoding_mode_name(EncodingMode::AutoRenumber), "auto-renumber");
    EXPECT_FALSE(can_use_encoding(FieldId::Size, EncodingMode::AutoRenumber));
    EXPECT_TRUE(can_use_encoding(FieldId::Tag, EncodingMode::AutoRenumber));
    EXPECT_EQ(create_standard_encoding_modes(EncodingMode::AutoRenumber)[std::to_underlying(FieldId::Size) - 1],
              EncodingMode::Auto) << "fields that cannot renumber choose between offset and dictionary";
}

// The first pass only estimates; its schema stores Auto fields as offsets, and the dictionary
// pass lists exactly the values.
TEST(TraceAnalysis, AutoCollectsDictionariesInAnotherPass) {
    const std::vector<std::uint64_t> sparse{7, 123456, std::uint64_t{1} << 40, 7};
    auto declared = FieldValueInfo::create_custom("x", u);
    declared.encoding = EncodingMode::Auto;
    const auto first = analyse(TraceAnalysis({declared}), sparse, 100);
    EXPECT_EQ(first.create_schema(2).fields.back().encoding.get_kind(), EncodingKind::Offset);
    auto dictionary_pass = first.prepare_dictionary_pass(2);
    ASSERT_TRUE(dictionary_pass);
    EXPECT_FALSE(dictionary_pass->prepare_dictionary_pass(2)) << "no Auto field is left";
    const auto schema = analyse(std::move(*dictionary_pass), sparse, 100).create_schema(2);
    ASSERT_NE(schema.fields.back().encoding.get_dictionary(), nullptr);
    EXPECT_EQ(*schema.fields.back().encoding.get_dictionary()->values,
              (std::vector<std::uint64_t>{7, 123456, std::uint64_t{1} << 40}));
    EXPECT_FALSE(analyse(TraceAnalysis({declared}), {0, 1, 2}, 100).prepare_dictionary_pass(2));
}

// A candidate whose values exceed its share of the memory budget stops collecting them and is
// stored with offset encoding; the report names it. The budget is split among the partial
// analyses (threads) and the candidates, at 16 bytes per value.
TEST(TraceAnalysis, AutoFallsBackToOffsetBeyondTheMemoryBudget) {
    const std::vector<std::uint64_t> sparse{7, 123456, std::uint64_t{1} << 40};
    auto declared = FieldValueInfo::create_custom("x", u);
    declared.encoding = EncodingMode::Auto;
    const auto first = analyse(TraceAnalysis({declared}), sparse, 100);
    for (const auto [budget, partials, kind] : {std::tuple{std::uint64_t{3 * 16}, 1u, EncodingKind::Dictionary},
                                                {std::uint64_t{2 * 16}, 1u, EncodingKind::Offset},
                                                {std::uint64_t{3 * 16}, 2u, EncodingKind::Offset}}) {
        SCOPED_TRACE(std::to_string(budget) + " bytes, " + std::to_string(partials) + " partial analyses");
        auto dictionary_pass = first.prepare_dictionary_pass(2, budget, partials);
        ASSERT_TRUE(dictionary_pass);
        // Values split over two partial analyses fit each, but not once merged.
        auto whole = analyse(*dictionary_pass, {sparse[0], sparse[1]}, 50);
        whole.merge(analyse(std::move(*dictionary_pass), {sparse[2]}, 50));
        const auto schema = whole.create_schema(2);
        EXPECT_EQ(schema.find_field(std::string("x"))->encoding.get_kind(), kind);
        std::ostringstream report;
        whole.print_report(report, schema, ReportedLayoutUsage::UsedInOutput);
        EXPECT_EQ(report.str().find("exceeded the memory for collecting them: x") != std::string::npos,
                  kind == EncodingKind::Offset) << report.str();
    }
}

// Dictionary and Renumber fields collect their values within the same budget, shared with each
// other and, in a dictionary pass, with the candidates. Beyond it they keep every value as offsets.
TEST(TraceAnalysis, RequestedEncodingsFallBackToOffsetBeyondTheMemoryBudget) {
    const std::vector<std::uint64_t> sparse{7, 123456, std::uint64_t{1} << 40};
    for (const auto mode : {EncodingMode::Dictionary, EncodingMode::Renumber}) {
        auto declared = FieldValueInfo::create_custom("x", u);
        declared.encoding = mode;
        for (const auto [budget, partials, kind] : {std::tuple{std::uint64_t{3 * 16}, 1u, EncodingKind::Dictionary},
                                                    {std::uint64_t{2 * 16}, 1u, EncodingKind::Offset},
                                                    {std::uint64_t{3 * 16}, 2u, EncodingKind::Offset}}) {
            SCOPED_TRACE(std::to_string(budget) + " bytes, " + std::to_string(partials) + " partial analyses");
            const auto analysis = analyse(TraceAnalysis({declared}, create_standard_encoding_modes(EncodingMode::Offset),
                                                        budget, partials), sparse, 100);
            const auto schema = analysis.create_schema(2);
            const auto& field = *schema.find_field(std::string("x"));
            // A renumbered field is stored as offsets from 0 over its indices, in 2 bits; the
            // values themselves need 40.
            EXPECT_EQ(field.bit_width == 40, kind == EncodingKind::Offset);
            std::ostringstream report;
            analysis.print_report(report, schema, ReportedLayoutUsage::UsedInOutput);
            EXPECT_EQ(report.str().find("exceeded the memory for collecting them: x") != std::string::npos,
                      kind == EncodingKind::Offset) << report.str();
        }
    }

    // In a dictionary pass, a candidate and a Dictionary field share the budget: 3 values each fit
    // 6 values' worth, not 5.
    auto candidate = FieldValueInfo::create_custom("x", u);
    candidate.encoding = EncodingMode::Auto;
    auto requested = FieldValueInfo::create_custom("y", u);
    requested.encoding = EncodingMode::Dictionary;
    const auto observe = [&](TraceAnalysis analysis) {
        for (const auto value : sparse) analysis.observe_custom_values(std::vector{FieldValue{value}, FieldValue{value}});
        analysis.finish_rank(100, 1, 0);
        return analysis;
    };
    for (const auto [values, fits] : {std::pair{std::uint64_t{6}, true}, {std::uint64_t{5}, false}}) {
        const auto first = observe(TraceAnalysis({candidate, requested}));
        auto dictionary_pass = first.prepare_dictionary_pass(2, values * 16);
        ASSERT_TRUE(dictionary_pass);
        const auto schema = observe(std::move(*dictionary_pass)).create_schema(2);
        for (const auto* name : {"x", "y"})
            EXPECT_EQ(schema.find_field(std::string(name))->encoding.get_kind() == EncodingKind::Dictionary, fits)
                << name << ", " << values << " values";
    }
}

// Without a size limit, the share of distinct values decides: a dictionary needs
// distinct values / nodes < saved bits / entry bits. Merged sketches estimate the union.
TEST(TraceAnalysis, AutoWeighsDistinctValuesAgainstTheSaving) {
    // 50000 values up to 2^45.6: 16 instead of 46 bits, so it pays below 30/46 distinct values,
    // above 76,667 nodes; the estimate's 1.6% error keeps 70,000 and 85,000 nodes on either side.
    std::vector<std::uint64_t> values(50000);
    for (std::size_t index = 0; index < values.size(); ++index) values[index] = std::uint64_t{index} << 30;
    EXPECT_EQ(chosen_encoding(EncodingMode::Auto, values, 70000), EncodingKind::Offset) << "71% distinct";
    EXPECT_EQ(chosen_encoding(EncodingMode::Auto, values, 85000), EncodingKind::Dictionary) << "59% distinct";
    EXPECT_EQ(chosen_encoding(EncodingMode::Dictionary, values, 100000), EncodingKind::Dictionary);

    auto declared = FieldValueInfo::create_custom("x", u);
    declared.encoding = EncodingMode::Auto;
    for (const auto [nodes, gains] : {std::pair{std::uint64_t{70000}, false}, {std::uint64_t{85000}, true}}) {
        TraceAnalysis first({declared}), second({declared});
        for (std::size_t index = 0; index < values.size(); ++index)
            (index % 2 ? first : second).observe_custom_values(std::vector{FieldValue{values[index]}});
        first.merge(second);
        first.finish_rank(nodes, 1, 0);
        EXPECT_EQ(first.prepare_dictionary_pass(2).has_value(), gains) << nodes << " nodes";
    }
}

// Standard fields choose too, except depcnt and type; analyses only merge with equal choices.
TEST(TraceAnalysis, StandardFieldsChooseTheirEncoding) {
    auto modes = create_standard_encoding_modes(EncodingMode::Dictionary);
    EXPECT_EQ(modes[std::to_underlying(FieldId::DependencyCount) - 1], EncodingMode::Auto);
    EXPECT_EQ(modes[std::to_underlying(FieldId::Type) - 1], EncodingMode::Auto);
    EXPECT_EQ(modes[std::to_underlying(FieldId::Size) - 1], EncodingMode::Dictionary);
    modes[std::to_underlying(FieldId::Type) - 1] = EncodingMode::Dictionary;
    EXPECT_THAT([&] { TraceAnalysis({}, modes); }, RejectsWith("'standard:type' cannot use dictionary encoding"));

    const auto observe_sizes = [](TraceAnalysis analysis) {
        for (const auto size : {std::uint64_t{8}, std::uint64_t{1} << 20, std::uint64_t{1} << 30}) {
            analysis.observe(FieldId::Size, size);
            analysis.observe(FieldId::DependencyCount, size);
        }
        analysis.finish_rank(1000, 1, 0);
        return analysis;
    };
    const auto first = observe_sizes(TraceAnalysis({}, create_standard_encoding_modes(EncodingMode::Auto)));
    auto dictionary_pass = first.prepare_dictionary_pass(2);
    ASSERT_TRUE(dictionary_pass);
    const auto schema = observe_sizes(std::move(*dictionary_pass)).create_schema(2);
    EXPECT_EQ(schema.find_field(FieldId::Size)->encoding.get_kind(), EncodingKind::Dictionary);
    EXPECT_EQ(schema.find_field(FieldId::Size)->bit_width, 2u);
    EXPECT_EQ(schema.find_field(FieldId::DependencyCount)->encoding.get_kind(), EncodingKind::Offset);

    TraceAnalysis offset_only;
    EXPECT_THAT([&] { offset_only.merge(first); }, RejectsWith("encodings"));
}

TEST(TraceAnalysis, EmptyTraceStillYieldsASchema) {
    const auto schema = TraceAnalysis{}.create_schema(2);
    EXPECT_EQ(schema.fields.size(), 11u);
    EXPECT_EQ(schema.find_field(FieldId::Size)->bit_width, 0u);
    EXPECT_EQ(schema.record_size_bits, 8u);
}
