#include "format/encodings/FieldEncoding.hpp"

#include <stdexcept>

namespace traceschema {

bool FieldEncoding::has_wildcard() const {
    return std::visit([](const auto& encoding) { return encoding.has_wildcard; }, encoding_);
}

std::uint64_t FieldEncoding::get_maximum_code() const {
    if (const auto* offset = get_offset()) return offset->maximum_offset;
    return get_dictionary()->get_maximum_code();
}

std::optional<std::uint64_t> FieldEncoding::get_wildcard_code() const {
    return std::visit([](const auto& encoding) { return encoding.get_wildcard_code(); }, encoding_);
}

std::uint64_t FieldEncoding::encode(const FieldValue& value) const {
    return std::visit([&](const auto& encoding) { return encoding.encode(value); }, encoding_);
}

FieldValue FieldEncoding::decode(std::uint64_t code) const {
    return std::visit([&](const auto& encoding) { return encoding.decode(code); }, encoding_);
}

FieldValue FieldEncoding::get_minimum() const {
    if (const auto* offset = get_offset()) return offset->value_base;
    return decode(0); // Dictionary values are ascending.
}

FieldValue FieldEncoding::get_first_value() const {
    if (const auto* dictionary = get_dictionary()) return integer_from_bits(dictionary->type, dictionary->values->front());
    return get_minimum();
}

void FieldEncoding::validate(FieldType type) const {
    if (const auto* dictionary = get_dictionary()) {
        if (dictionary->type != type) throw std::invalid_argument("Dictionary type does not match field type");
        return; // Its constructor checked the values.
    }
    if (schema_helpers::get_value_type(get_offset()->value_base) != type)
        throw std::invalid_argument("Offset base type does not match field type");
    // If the largest offset decodes, every smaller one fits as well; this also checks that ANY
    // has a code of its own.
    (void)decode(get_maximum_code());
}

} // namespace traceschema
