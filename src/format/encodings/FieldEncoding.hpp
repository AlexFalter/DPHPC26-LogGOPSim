#ifndef LOGGOPSIM_FIELDENCODING_HPP
#define LOGGOPSIM_FIELDENCODING_HPP

#include "format/encodings/DictionaryEncoding.hpp"
#include "format/encodings/OffsetEncoding.hpp"

#include <bit>
#include <cstdint>
#include <optional>
#include <variant>

namespace traceschema {

// Which encoding a field uses. The values are the codes in each field descriptor of the binary
// header, so they must not change.
enum class EncodingKind : std::uint8_t { Offset = 0, Dictionary = 1 };

// How one field's values become the unsigned codes stored in a record: an offset encoding or a
// dictionary (possibly renumbered). Either way codes 0..get_maximum_code() are values, and the next
// code stands for ANY if the field has a wildcard. decode gives what a reader of the file sees.
class FieldEncoding {
public:
    FieldEncoding(OffsetEncoding encoding) : encoding_(std::move(encoding)) {}
    FieldEncoding(DictionaryEncoding encoding) : encoding_(std::move(encoding)) {}

    // The encoding of that kind, or nullptr.
    [[nodiscard]] const OffsetEncoding* get_offset() const { return std::get_if<OffsetEncoding>(&encoding_); }
    [[nodiscard]] OffsetEncoding* get_offset() { return std::get_if<OffsetEncoding>(&encoding_); }
    [[nodiscard]] const DictionaryEncoding* get_dictionary() const { return std::get_if<DictionaryEncoding>(&encoding_); }
    // The dictionary whose values the header lists and codes index; nullptr for offset and
    // renumbered fields, which decode like an offset encoding.
    [[nodiscard]] const DictionaryEncoding* get_stored_dictionary() const {
        const auto* dictionary = get_dictionary();
        return dictionary && !dictionary->renumbered ? dictionary : nullptr;
    }
    // How the header stores the field.
    [[nodiscard]] EncodingKind get_kind() const {
        return get_stored_dictionary() ? EncodingKind::Dictionary : EncodingKind::Offset;
    }

    [[nodiscard]] bool has_wildcard() const;
    [[nodiscard]] std::uint64_t get_maximum_code() const;
    [[nodiscard]] std::optional<std::uint64_t> get_wildcard_code() const;
    // Bits needed to store every code, ANY's included; 0 for a constant field.
    [[nodiscard]] std::uint32_t get_code_bits() const {
        return static_cast<std::uint32_t>(std::bit_width(get_wildcard_code().value_or(get_maximum_code())));
    }
    [[nodiscard]] std::uint64_t encode(const FieldValue& value) const;
    [[nodiscard]] FieldValue decode(std::uint64_t code) const;
    // The smallest and largest values the codes decode to.
    [[nodiscard]] FieldValue get_minimum() const;
    [[nodiscard]] FieldValue get_maximum() const { return decode(get_maximum_code()); }
    // The value code 0 encodes. It is get_minimum() except for renumbered codes, which decode to the
    // code itself: then it is the smallest value encode accepts.
    [[nodiscard]] FieldValue get_first_value() const;
    // Throws if the encoding's values are not of the field's type or do not fit in 64 bits.
    void validate(FieldType type) const;

private:
    std::variant<OffsetEncoding, DictionaryEncoding> encoding_;
};

} // namespace traceschema
#endif
