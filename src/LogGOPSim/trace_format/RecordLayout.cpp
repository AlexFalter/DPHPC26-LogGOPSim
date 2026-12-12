#include "trace_format/RecordLayout.hpp"
#include "trace_format/BinaryIO.hpp"

#include <magic_enum/magic_enum.hpp>

#include <algorithm>
#include <cctype>
#include <limits>
#include <stdexcept>
#include <unordered_set>
#include <utility>

namespace traceschema {
using schema_helpers::get_field_label;
using schema_helpers::get_standard_field_name;
using schema_helpers::get_value_type;
using schema_helpers::is_supported_field_type;
using schema_helpers::validate_field_identity;

FieldValueInfo FieldValueInfo::create_standard(
    FieldId id, std::optional<std::uint32_t> requested_width,
    std::optional<FieldValueRange> value_range) {
    return {.field = id, .type = FieldType::UnsignedInteger,
            .value_range = std::move(value_range), .width = requested_width};
}

FieldValueInfo FieldValueInfo::create_custom(
    std::string_view name, FieldType type, std::optional<std::uint32_t> requested_width,
    std::optional<FieldValueRange> value_range) {
    return {.field = std::string(name), .type = type,
            .value_range = std::move(value_range), .width = requested_width};
}

static void validate_field(const FieldStorageInfo& field) {
    validate_field_identity(field.field);
    if (field.bit_width > 64)
        throw std::invalid_argument("Field '" + get_field_label(field.field) + "' must have a width of 0..64 bits");
    const auto& encoding = field.encoding;
    encoding.validate(field.type);
    if (encoding.get_code_bits() > field.bit_width) throw std::invalid_argument("Code range exceeds field width");
    require_encoding(field.field, get_encoding_mode(encoding));
}

const FieldStorageInfo* RecordLayout::find_field(FieldId id) const {
    get_standard_field_name(id); // Reject unknown IDs.
    for (const auto& field : fields)
        if (const auto* standard = std::get_if<FieldId>(&field.field); standard && *standard == id)
            return &field;
    return nullptr;
}

const FieldStorageInfo* RecordLayout::find_field(std::string_view custom_name) const {
    for (const auto& field : fields)
        if (const auto* name = std::get_if<std::string>(&field.field); name && *name == custom_name)
            return &field;
    return nullptr;
}

void RecordLayout::validate_layout() const {
    if (fields.empty())
        throw std::invalid_argument("Schema must contain at least one field");
    if (record_size_bits == 0 || record_size_bits % bits_per_byte != 0)
        throw std::invalid_argument("Record size must be a positive multiple of 8 bits");

    std::unordered_set<FieldIdentity> identities;
    std::vector<const FieldStorageInfo*> by_offset;
    for (const auto& field : fields) {
        validate_field(field);
        const auto [entry, inserted] = identities.insert(field.field);
        if (!inserted)
            throw std::invalid_argument("Duplicate field '" + get_field_label(*entry) + "'");
        // Subtract before adding, so malicious offsets cannot wrap around.
        if (field.bit_offset > record_size_bits ||
            field.bit_width > record_size_bits - field.bit_offset)
            throw std::invalid_argument("Field '" + get_field_label(field.field) + "' exceeds the record size");
        if (field.bit_width != 0) by_offset.push_back(&field); // 0-bit fields occupy nothing
    }
    std::ranges::sort(by_offset, {}, &FieldStorageInfo::bit_offset);
    std::uint64_t end = 0;
    for (const auto* field : by_offset) {
        if (field->bit_offset < end)
            throw std::invalid_argument("Overlapping field '" + get_field_label(field->field) + "'");
        end = field->bit_offset + field->bit_width;
    }

}

static bool decoded_values_fit_destination(const FieldStorageInfo& field, std::uint32_t capacity_bits) {
    return integer_range_fits_storage(field.type, field.encoding.get_minimum(), field.encoding.get_maximum(),
                                      capacity_bits);
}

void RecordLayout::check_requirements(const FieldRequirements& requirements) const {
    validate_layout();
    for (const auto& requirement : requirements) {
        validate_field_identity(requirement.field);
        const auto it = std::find_if(fields.begin(), fields.end(), [&](const auto& field) {
            return field.field == requirement.field;
        });
        if (it == fields.end())
            throw std::invalid_argument("Trace lacks required field '" + get_field_label(requirement.field) + "'");
        const auto& field = *it;
        if (field.type != requirement.type)
            throw std::invalid_argument("Incompatible type for required field '" + get_field_label(field.field) + "'");
        if (!decoded_values_fit_destination(field, requirement.capacity_bits))
            throw std::invalid_argument("Incompatible type or width for required field '" + get_field_label(requirement.field) + "'");
    }
}

std::uint64_t RecordLayout::get_record_size_bytes() const {
    return record_size_bits / bits_per_byte;
}

RecordLayout create_packed_schema(std::vector<FieldStorageInfo> fields) {
    std::uint64_t end = 0;
    for (auto& field : fields) {
        if (end > std::numeric_limits<std::uint64_t>::max() - field.bit_width)
            throw std::invalid_argument("Packed schema size overflows");
        field.bit_offset = end;
        end += field.bit_width;
    }
    // Whole-byte records allow direct addressing: base + node_index * record_bytes.
    // Records keep at least one byte, even if every field is constant.
    RecordLayout schema{
        .fields = std::move(fields),
        .record_size_bits = std::max<std::uint64_t>(bits_per_byte, round_up_to_byte(end))
    };
    schema.validate_layout();

    return schema;
}

static void validate_standard_field_range(const FieldValueInfo& input, std::uint64_t num_ranks) {
    if (!std::holds_alternative<FieldId>(input.field) || !input.value_range) return;
    // General type/range validation runs first; standard fields are unsigned.
    const auto& range = std::get<UnsignedRange>(*input.value_range);
    if (input.field == FieldIdentity{FieldId::Type} && (range.minimum < std::to_underlying(OperationType::Send) ||
        range.maximum > std::to_underlying(OperationType::Calculation)))
        throw std::invalid_argument("Unknown operation code in value range for '" + get_field_label(input.field) + "'");
    if (input.field == FieldIdentity{FieldId::Peer} && num_ranks != 0 && range.maximum >= num_ranks)
        throw std::invalid_argument("Peer value range exceeds num_ranks");
}

static void validate_layout_input(const FieldValueInfo& input, std::uint64_t num_ranks) {
    validate_field_identity(input.field);
    if (!is_supported_field_type(input.type) ||
        (std::holds_alternative<FieldId>(input.field) && input.type != FieldType::UnsignedInteger))
        throw std::invalid_argument("Invalid type for '" + get_field_label(input.field) + "'");
    if (input.width && (*input.width < 1 || *input.width > 64))
        throw std::invalid_argument("Explicit width must be 1..64 bits for '" + get_field_label(input.field) + "'");
    if (input.value_range)
        schema_helpers::validate_value_range(input.type, *input.value_range, get_field_label(input.field));
    require_encoding(input.field, input.encoding);
    validate_standard_field_range(input, num_ranks);
}

// A dictionary of the observed values, renumbered or not; without observations (no operations),
// the value zero.
static DictionaryEncoding create_dictionary(const FieldValueInfo& input) {
    auto values = input.distinct_values;
    if (values.empty()) values.push_back(0);
    return create_dictionary_encoding(input.type, std::move(values), input.has_wildcard,
                                      input.encoding == EncodingMode::Renumber);
}

static FieldValueRange resolve_value_range(
    const FieldValueInfo& input, std::uint64_t num_ranks) {
    if (input.field == FieldIdentity{FieldId::Type}) return UnsignedRange{std::to_underlying(OperationType::Send), std::to_underlying(OperationType::Calculation)};
    if (input.field == FieldIdentity{FieldId::Peer} && num_ranks != 0)
        return UnsignedRange{0, num_ranks - 1};
    if (!input.value_range)
        throw std::invalid_argument("Missing value range for '" + get_field_label(input.field) +
            "': provide producer bounds or collect statistics first");
    return *input.value_range;
}

OffsetEncoding create_offset_encoding(const FieldValueInfo& input, std::uint64_t num_ranks) {
    return create_integer_encoding(input.type, resolve_value_range(input, num_ranks), input.has_wildcard);
}

// The configuration names in enum order.
static constexpr std::array<std::string_view, magic_enum::enum_count<EncodingMode>()> encoding_mode_names{
    "auto", "offset", "dictionary", "renumber", "auto-renumber"};

EncodingMode parse_encoding_mode(std::string_view name) {
    const auto lower_equal = [](unsigned char a, unsigned char b) { return std::tolower(a) == b; };
    for (const auto mode : magic_enum::enum_values<EncodingMode>())
        if (std::ranges::equal(name, encoding_mode_names[std::to_underlying(mode)], lower_equal)) return mode;
    std::string expected;
    for (const auto known : encoding_mode_names) expected += (expected.empty() ? "" : ", ") + std::string(known);
    throw std::invalid_argument("Unknown encoding '" + std::string(name) + "'; expected one of: " + expected);
}

std::string get_encoding_mode_name(EncodingMode mode) {
    return std::string(encoding_mode_names.at(std::to_underlying(mode)));
}

EncodingMode get_encoding_mode(const FieldEncoding& encoding) {
    if (const auto* dictionary = encoding.get_dictionary())
        return dictionary->renumbered ? EncodingMode::Renumber : EncodingMode::Dictionary;
    return EncodingMode::Offset;
}

bool can_use_encoding(const FieldIdentity& field, EncodingMode mode) {
    const auto* id = std::get_if<FieldId>(&field);
    switch (mode) {
    case EncodingMode::Auto:
    case EncodingMode::Offset: return true;
    case EncodingMode::Dictionary: return !id || (*id != FieldId::DependencyCount && *id != FieldId::Type);
    case EncodingMode::Renumber:
    case EncodingMode::AutoRenumber: return !id || *id == FieldId::Tag;
    }
    std::unreachable();
}

EncodingMode require_encoding(const FieldIdentity& field, EncodingMode mode) {
    if (!can_use_encoding(field, mode))
        throw std::invalid_argument("'" + get_field_label(field) + "' cannot use " + get_encoding_mode_name(mode) + " encoding");
    return mode;
}

StandardEncodingModes create_standard_encoding_modes(EncodingMode mode) {
    StandardEncodingModes modes;
    for (const auto& definition : standard_fields)
        modes[std::to_underlying(definition.id) - 1] = can_use_encoding(definition.id, mode) ? mode : EncodingMode::Auto;
    return modes;
}

static std::uint32_t resolve_field_width(
    const FieldValueInfo& input, const FieldEncoding& encoding) {
    // A constant field needs no bits: every node decodes to its only value.
    const auto required_bits = encoding.get_code_bits();
    if (input.width && *input.width < required_bits)
        throw std::invalid_argument("Explicit width is too small for '" + get_field_label(input.field) + "'");
    return input.width.value_or(required_bits);
}

RecordLayout build_record_layout(const std::vector<FieldValueInfo>& fields,
                            std::uint64_t num_ranks) {
    std::vector<FieldStorageInfo> resolved;
    resolved.reserve(fields.size());
    for (const auto& input : fields) {
        validate_layout_input(input, num_ranks);
        // Without statistics to choose with (TraceAnalysis resolves them), Auto and AutoRenumber
        // mean offset.
        const auto encoding = input.encoding == EncodingMode::Dictionary || input.encoding == EncodingMode::Renumber
            ? FieldEncoding(create_dictionary(input))
            : FieldEncoding(create_offset_encoding(input, num_ranks));
        const auto width = resolve_field_width(input, encoding);
        resolved.push_back({input.field, input.type, width, 0, encoding});
    }
    return create_packed_schema(std::move(resolved));
}

} // namespace traceschema
