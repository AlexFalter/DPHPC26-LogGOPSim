#include "TestHelpers.hpp"
#include "binary_writing/RecordPacking.hpp"
#include "conversion/ConverterConfig.hpp"
#include "conversion/TraceAnalysis.hpp"

#include <gtest/gtest.h>

#include <filesystem>
#include <sstream>
#include <stdexcept>
#include <string>

using namespace traceschema;
using test_helpers::decode_record;
using test_helpers::pack_record;

namespace {

ConverterConfig parse_config(const char* text, EncodingMode default_encoding = EncodingMode::Auto) {
    std::istringstream input(text);
    return read_converter_config(input, default_encoding);
}

auto parse(const char* text, EncodingMode default_encoding = EncodingMode::Auto) {
    return parse_config(text, default_encoding).custom_fields;
}

EncodingMode mode_of(const StandardEncodingModes& modes, FieldId id) { return modes[std::to_underlying(id) - 1]; }

auto parse_standard(const char* text, EncodingMode default_encoding = EncodingMode::Auto) {
    return parse_config(text, default_encoding).standard_encodings;
}

const char* const declarations = R"(
    # Fields retain declaration order.
    [[custom]]
    name = "gpu_id"
    type = "unsigned"
    [[custom]]
    name = "priority"
    type = "signed"
)";

} // namespace

TEST(CustomFields, ParsesDeclarationsWithoutInventingRanges) {
    const auto fields = parse(declarations);
    ASSERT_EQ(fields.size(), 2u);
    EXPECT_FALSE(fields[0].value_range || fields[0].width || fields[1].value_range || fields[1].width);
    EXPECT_EQ(fields[0].type, FieldType::UnsignedInteger);
    EXPECT_EQ(fields[1].type, FieldType::SignedInteger);
}

TEST(CustomFields, LayoutNeedsCollectedRanges) {
    EXPECT_THROW((void)build_record_layout(parse(declarations)), std::invalid_argument);
}

// Schema resolution also accepts producer-provided bounds through the C++ API.
TEST(CustomFields, KeepsDeclarationOrderAndPacks) {
    auto fields = parse(declarations);
    fields[0].value_range = UnsignedRange{0, 7};
    fields[1].value_range = SignedRange{-2, 2};
    const auto schema = TraceAnalysis(fields).create_schema(2);
    ASSERT_EQ(schema.fields.size(), 13u);
    EXPECT_EQ(std::get<std::string>(schema.fields[11].field), "gpu_id");
    EXPECT_EQ(std::get<std::string>(schema.fields[12].field), "priority");
    const RecordPacker packer(build_record_layout(fields));
    const RecordValues values{FieldValue{std::uint64_t{7}}, FieldValue{std::int64_t{-1}}};
    EXPECT_EQ(decode_record(packer.get_layout(), pack_record(packer, values)), values);
}

TEST(CustomFields, ParsesTheEncoding) {
    const auto fields = parse(R"(
        [[custom]]
        name = "stream"
        type = "unsigned"
        encoding = "dictionary"
        [[custom]]
        name = "gpu_id"
        type = "unsigned"
        encoding = "offset"
        [[custom]]
        name = "hash"
        type = "unsigned"
        encoding = "auto"
        [[custom]]
        name = "rail"
        type = "signed"
        encoding = "Renumber"
    )");
    ASSERT_EQ(fields.size(), 4u);
    EXPECT_EQ(fields[0].encoding, EncodingMode::Dictionary);
    EXPECT_EQ(fields[1].encoding, EncodingMode::Offset);
    EXPECT_EQ(fields[2].encoding, EncodingMode::Auto);
    EXPECT_EQ(fields[3].encoding, EncodingMode::Renumber) << "names are case-insensitive";
    EXPECT_EQ(parse(declarations)[0].encoding, EncodingMode::Auto) << "auto is the default";
}

TEST(CustomFields, UseTheGivenDefaultEncoding) {
    for (const auto mode : {EncodingMode::Dictionary, EncodingMode::Renumber})
        for (const auto& field : parse(declarations, mode)) EXPECT_EQ(field.encoding, mode);
}

TEST(StandardFieldEncodings, OverrideTheDefaultByFieldName) {
    const auto modes = parse_standard(
        "# Comment\n[standard]\nsize = \"dictionary\"\ntag = \"renumber\"\ncpu = \"offset\"\ndepcnt = \"auto\"\n");
    EXPECT_EQ(mode_of(modes, FieldId::Size), EncodingMode::Dictionary);
    EXPECT_EQ(mode_of(modes, FieldId::Tag), EncodingMode::Renumber);
    EXPECT_EQ(mode_of(modes, FieldId::Cpu), EncodingMode::Offset);
    EXPECT_EQ(mode_of(modes, FieldId::Peer), EncodingMode::Auto);
    EXPECT_EQ(mode_of(modes, FieldId::DependencyCount), EncodingMode::Auto) << "auto never picks a dictionary for it";
}

// A default a field cannot use leaves it at auto, which picks offset where no dictionary fits.
TEST(StandardFieldEncodings, KeepAutoWhereTheDefaultDoesNotApply) {
    const auto dictionaries = parse_standard("", EncodingMode::Dictionary);
    EXPECT_EQ(mode_of(dictionaries, FieldId::FinishDependentsIndex), EncodingMode::Dictionary);
    EXPECT_EQ(mode_of(dictionaries, FieldId::DependencyCount), EncodingMode::Auto);
    EXPECT_EQ(mode_of(dictionaries, FieldId::Type), EncodingMode::Auto);
    const auto renumbered = parse_standard("", EncodingMode::Renumber);
    EXPECT_EQ(mode_of(renumbered, FieldId::Tag), EncodingMode::Renumber);
    EXPECT_EQ(mode_of(renumbered, FieldId::Size), EncodingMode::Auto);
}

TEST(StandardFieldEncodings, RejectInvalidEntries) {
    for (const auto* text : {"[standard]\nsizes = 'offset'", "[standard]\ngpu_id = 'offset'", "[standard]\nsize = 'hash'",
                             "[standard]\nsize = 3", "[standard]\nsize = ['offset']", "[standard]\ndepcnt = 'dictionary'",
                             "[standard]\ntype = 'dictionary'", "[standard]\nsize = 'renumber'",
                             "[standard]\npeer = 'renumber'", "[standard.size]\nencoding = 'offset'", "standard = 3",
                             "size = 'offset'"})
        EXPECT_THROW((void)parse_standard(text), std::invalid_argument) << text;
}

TEST(ConverterConfig, ReadsEverySection) {
    const auto config = parse_config(R"(
        [standard]
        size = "dictionary"
        [[custom]]
        name = "gpu_id"
        type = "unsigned"
        [conversion]
        reparse = true
        temporary_directory = "/scratch/txt2bin"
    )");
    EXPECT_EQ(mode_of(config.standard_encodings, FieldId::Size), EncodingMode::Dictionary);
    ASSERT_EQ(config.custom_fields.size(), 1u);
    EXPECT_EQ(std::get<std::string>(config.custom_fields[0].field), "gpu_id");
    EXPECT_TRUE(config.conversion.reparse);
    EXPECT_EQ(config.conversion.temporary_directory, std::filesystem::path("/scratch/txt2bin"));
}

TEST(ConversionSettings, DefaultToATemporaryFileNextToTheOutput) {
    for (const auto* text : {"", "[conversion]"}) {
        const auto settings = parse_config(text).conversion;
        EXPECT_FALSE(settings.reparse) << text;
        EXPECT_FALSE(settings.temporary_directory) << text;
    }
}

TEST(ConversionSettings, RejectInvalidEntries) {
    for (const auto* text : {"conversion = 3", "[conversion]\nreparse = 'yes'", "[conversion]\nreparse = 1",
                             "[conversion]\ntemporary_directory = 3", "[conversion]\ntemporary_directory = ''",
                             "[conversion]\nthreads = 4"})
        EXPECT_THROW((void)parse_config(text), std::invalid_argument) << text;
}

TEST(CustomFields, AcceptsEmptyAndCommentOnlyFiles) {
    EXPECT_TRUE(parse("").empty());
    EXPECT_TRUE(parse(" \n\t# No custom fields\n").empty());
}

class InvalidCustomFields : public testing::TestWithParam<const char*> {};

TEST_P(InvalidCustomFields, AreRejected) {
    EXPECT_THROW((void)parse(GetParam()), std::invalid_argument);
}

INSTANTIATE_TEST_SUITE_P(CustomFields, InvalidCustomFields, testing::Values(
    "[[", "field = []", "custom = 3", "custom = [1]", "[[fields]]\nname = 'x'\ntype = 'unsigned'",
    "[[custom]]\ntype = 'unsigned'",
    "[[custom]]\nname = ''\ntype = 'unsigned'",
    "[[custom]]\nname = 3\ntype = 'unsigned'",
    "[[custom]]\nname = 'cpu'\ntype = 'unsigned'",
    "[[custom]]\nname = 'bad-name'\ntype = 'unsigned'",
    "[[custom]]\nname = 'x'\ntype = 'float'",
    "[[custom]]\nname = 'x'\ntype = 'unsigned'\nrange = {min = 0, max = 7}",
    "[[custom]]\nname = 'x'\ntype = 'unsigned'\nbits = 3",
    "[[custom]]\nname = 'x'\ntype = 'unsigned'\n[[custom]]\nname = 'x'\ntype = 'signed'",
    "[[custom]]\nname = 'x'\nname = 'y'\ntype = 'unsigned'",
    "[[custom]]\nname = 'x'\ntype = 'unsigned'\ndefault = 0",
    "[[custom]]\nname = 'x'\ntype = 'unsigned'\nencoding = 'hash'",
    "[[custom]]\nname = 'x'\ntype = 'unsigned'\nencoding = 1"));
