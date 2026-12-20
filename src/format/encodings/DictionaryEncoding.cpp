#include "format/encodings/DictionaryEncoding.hpp"
#include "format/encodings/OffsetEncoding.hpp"

#include <algorithm>
#include <bit>
#include <stdexcept>
#include <utility>

namespace traceschema {

// Orders 64-bit patterns by the numeric value they have in the field's type.
static auto numeric_order(FieldType type) {
    return [signed_values = type == FieldType::SignedInteger](std::uint64_t left, std::uint64_t right) {
        return signed_values ? std::bit_cast<std::int64_t>(left) < std::bit_cast<std::int64_t>(right) : left < right;
    };
}

DictionaryEncoding::DictionaryEncoding(FieldType type, Values values, bool wildcard, bool renumbered)
    : type(type), values(std::move(values)), has_wildcard(wildcard), renumbered(renumbered) {
    if (!schema_helpers::is_supported_field_type(type))
        throw std::invalid_argument("Dictionary requires an integer field type");
    if (!this->values || this->values->empty())
        throw std::invalid_argument("A dictionary needs at least one value");
    if (!std::ranges::is_sorted(*this->values, numeric_order(type)) ||
        std::ranges::adjacent_find(*this->values) != this->values->end())
        throw std::invalid_argument("Dictionary values must be distinct and ascending");
}

std::optional<std::uint64_t> DictionaryEncoding::get_wildcard_code() const {
    if (!has_wildcard) return std::nullopt;
    return get_maximum_code() + 1; // A vector cannot hold 2^64 values, so this does not wrap.
}

std::uint64_t DictionaryEncoding::encode(const FieldValue& value) const {
    if (std::holds_alternative<Wildcard>(value)) {
        const auto wildcard = get_wildcard_code();
        if (!wildcard) throw std::invalid_argument("Field does not support a wildcard");
        return *wildcard;
    }
    if (schema_helpers::get_value_type(value) != type)
        throw std::invalid_argument("Dictionary value type does not match its field");
    const auto bits = integer_to_bits(value);
    const auto found = std::ranges::lower_bound(*values, bits, numeric_order(type));
    if (found == values->end() || *found != bits)
        throw std::invalid_argument("Value is not in the field's dictionary");
    return static_cast<std::uint64_t>(found - values->begin());
}

FieldValue DictionaryEncoding::decode(std::uint64_t code) const {
    if (get_wildcard_code() == code) return Wildcard{};
    if (code > get_maximum_code())
        throw std::invalid_argument("Dictionary code exceeds its entries");
    return integer_from_bits(type, renumbered ? code : (*values)[code]);
}

DictionaryEncoding create_dictionary_encoding(FieldType type, std::vector<std::uint64_t> values, bool has_wildcard,
                                              bool renumbered) {
    std::ranges::sort(values, numeric_order(type));
    const auto duplicates = std::ranges::unique(values);
    values.erase(duplicates.begin(), duplicates.end());
    return {type, std::make_shared<const std::vector<std::uint64_t>>(std::move(values)), has_wildcard, renumbered};
}

} // namespace traceschema
