#include "conversion/ConverterConfig.hpp"

#include <toml++/toml.hpp>

#include <algorithm>
#include <array>
#include <optional>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <utility>

namespace traceschema {

static constexpr std::array<std::string_view, 3> allowed_document_properties{"standard", "custom", "conversion"};
static constexpr std::array<std::string_view, 2> allowed_conversion_properties{"reparse", "temporary_directory"};
static constexpr std::array<std::string_view, 3> allowed_custom_properties{"name", "type", "encoding"};
static constexpr std::array<std::string_view, 9> reserved_goal_keywords{
    "send", "recv", "calc", "rank", "num_ranks", "to", "from", "requires", "irequires"};

static void check_keys(const toml::table& table, std::span<const std::string_view> allowed) {
    for (const auto& [key, value] : table) {
        if (std::ranges::find(allowed, key.str()) == allowed.end())
            throw std::invalid_argument("Unknown configuration property '" + std::string(key.str()) + "'");
    }
}

static std::string read_string(const toml::node* node, std::string_view key) {
    const auto value = node ? node->value<std::string>() : std::nullopt;
    if (!value) throw std::invalid_argument("Expected a string for '" + std::string(key) + "'");
    return *value;
}

static EncodingMode read_encoding(const toml::node* node, const FieldIdentity& field) {
    return require_encoding(field, parse_encoding_mode(read_string(node, "encoding")));
}

void validate_custom_fields(std::span<const FieldValueInfo> fields) {
    std::unordered_set<std::string> names;
    for (const auto& field : fields) {
        const auto* name = std::get_if<std::string>(&field.field);
        const auto is_ascii_letter = [](char c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z'); };
        if (!name || name->empty() || !is_ascii_letter(name->front()) ||
            !std::ranges::all_of(*name, [&](char c) { return is_ascii_letter(c) || (c >= '0' && c <= '9') || c == '_'; }))
            throw std::invalid_argument("Custom field names must be GOAL identifiers");
        const auto standard_name = std::ranges::find(standard_fields, *name, &StandardFieldDefinition::name);
        if (standard_name != standard_fields.end() ||
            std::ranges::find(reserved_goal_keywords, *name) != reserved_goal_keywords.end() ||
            !names.insert(*name).second)
            throw std::invalid_argument("Reserved or duplicate custom field name '" + *name + "'");
        if (!schema_helpers::is_supported_field_type(field.type))
            throw std::invalid_argument("Unsupported custom field type");
    }
}

static StandardEncodingModes read_standard_encodings(const toml::node* node, EncodingMode default_encoding) {
    auto modes = create_standard_encoding_modes(default_encoding);
    if (!node) return modes;
    const auto* table = node->as_table();
    if (!table) throw std::invalid_argument("Expected a [standard] table of field encodings");
    for (const auto& [key, value] : *table) {
        const auto field = std::ranges::find(standard_fields, key.str(), &StandardFieldDefinition::name);
        if (field == standard_fields.end())
            throw std::invalid_argument("Unknown standard field '" + std::string(key.str()) + "'");
        modes[std::to_underlying(field->id) - 1] = read_encoding(&value, field->id);
    }
    return modes;
}

static std::vector<FieldValueInfo> read_custom_fields(const toml::node* node, EncodingMode default_encoding) {
    std::vector<FieldValueInfo> fields;
    if (!node) return fields;
    const auto* declarations = node->as_array();
    if (!declarations) throw std::invalid_argument("Expected [[custom]] declarations");
    for (const auto& entry : *declarations) {
        const auto* declaration = entry.as_table();
        if (!declaration) throw std::invalid_argument("Each custom field must be a table");
        check_keys(*declaration, allowed_custom_properties);
        auto field = FieldValueInfo::create_custom(
            read_string(declaration->get("name"), "name"),
            schema_helpers::parse_field_type(read_string(declaration->get("type"), "type")));
        const auto* encoding = declaration->get("encoding");
        field.encoding = encoding ? read_encoding(encoding, field.field) : default_encoding;
        fields.push_back(std::move(field));
    }
    validate_custom_fields(fields);
    return fields;
}

static ConversionSettings read_conversion_settings(const toml::node* node) {
    ConversionSettings settings;
    if (!node) return settings;
    const auto* table = node->as_table();
    if (!table) throw std::invalid_argument("Expected a [conversion] table");
    check_keys(*table, allowed_conversion_properties);
    if (const auto* reparse = table->get("reparse")) {
        // value<bool>() would also accept integers.
        const auto* value = reparse->as_boolean();
        if (!value) throw std::invalid_argument("Expected true or false for 'reparse'");
        settings.reparse = value->get();
    }
    if (const auto* directory = table->get("temporary_directory")) {
        settings.temporary_directory = read_string(directory, "temporary_directory");
        if (settings.temporary_directory->empty())
            throw std::invalid_argument("'temporary_directory' must not be empty");
    }
    return settings;
}

ConverterConfig read_converter_config(std::istream& input, EncodingMode default_encoding) {
    try {
        const auto document = toml::parse(input);
        check_keys(document, allowed_document_properties);
        return {.standard_encodings = read_standard_encodings(document.get("standard"), default_encoding),
                .custom_fields = read_custom_fields(document.get("custom"), default_encoding),
                .conversion = read_conversion_settings(document.get("conversion"))};
    } catch (const toml::parse_error& error) {
        throw std::invalid_argument("Invalid configuration TOML: " + std::string(error.description()));
    }
}

} // namespace traceschema
