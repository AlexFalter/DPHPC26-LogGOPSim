#ifndef LOGGOPSIM_DICTIONARYENCODING_HPP
#define LOGGOPSIM_DICTIONARYENCODING_HPP

#include "trace_format/FieldTypes.hpp"

#include <bit>
#include <cstdint>
#include <memory>
#include <optional>
#include <vector>

namespace traceschema {

// Stores each value as its index in a dictionary of the field's distinct values, which the
// header holds. It pays off when a field has few distinct values spread over a wide range.
// A renumbering dictionary drops the values instead: each value becomes its index (0, 1, 2, ...),
// which keeps equality and order but nothing else, and the header stores it as an offset field.
struct DictionaryEncoding {
    // 64-bit patterns (two's complement if signed) in ascending numeric order. Shared, so that
    // copies of a layout and the decode plans built from it do not copy the values.
    using Values = std::shared_ptr<const std::vector<std::uint64_t>>;

    // Rejects an empty dictionary and values that are not distinct and ascending.
    DictionaryEncoding(FieldType type, Values values, bool wildcard = false, bool renumbered = false);

    FieldType type;
    Values values;
    bool has_wildcard;
    bool renumbered; // Codes decode to themselves; the values are only used for encoding.

    [[nodiscard]] std::uint64_t get_maximum_code() const { return values->size() - 1; }
    // The header stores each entry as value - smallest value in this many bits.
    [[nodiscard]] std::uint32_t get_entry_bits() const {
        return static_cast<std::uint32_t>(std::bit_width(values->back() - values->front()));
    }
    // Code get_maximum_code() + 1 stands for ANY.
    [[nodiscard]] std::optional<std::uint64_t> get_wildcard_code() const;
    [[nodiscard]] std::uint64_t encode(const FieldValue& value) const;
    [[nodiscard]] FieldValue decode(std::uint64_t code) const;
};

// values: the field's distinct values as 64-bit patterns, in any order, at least one.
[[nodiscard]] DictionaryEncoding create_dictionary_encoding(
    FieldType type, std::vector<std::uint64_t> values, bool has_wildcard, bool renumbered = false);

} // namespace traceschema
#endif
