#ifndef LOGGOPSIM_RECORDLAYOUT_HPP
#define LOGGOPSIM_RECORDLAYOUT_HPP

#include "trace_format/FieldIdentity.hpp"
#include "trace_format/FieldEncoding.hpp"

#include <array>
#include <concepts>
#include <cstdint>
#include <limits>
#include <optional>
#include <string>
#include <string_view>
#include <type_traits>
#include <utility>
#include <vector>

namespace traceschema {

// How a field's encoding is chosen. Dictionary and Renumber need distinct_values. Auto lets
// TraceAnalysis pick offset or dictionary, whichever stores the trace in fewer bits; AutoRenumber
// picks offset or renumber, renumbering whenever its codes are narrower, as it stores no values.
// Both are offset without trace statistics. The chosen encoding is a FieldEncoding.
enum class EncodingMode : std::uint8_t { Auto, Offset, Dictionary, Renumber, AutoRenumber };

// Configuration spells the modes in lower case: "auto", "offset", "dictionary", "renumber",
// "auto-renumber".
[[nodiscard]] EncodingMode parse_encoding_mode(std::string_view name);
[[nodiscard]] std::string get_encoding_mode_name(EncodingMode mode);
// The mode a chosen encoding corresponds to: Offset, Dictionary or Renumber.
[[nodiscard]] EncodingMode get_encoding_mode(const FieldEncoding& encoding);

// Whether a field may use a mode. Not a dictionary for the dependency count, which the simulators
// decrement in place and so must store the count itself, nor for the three operation types, which
// need two bits either way. Renumbered codes keep only equality and order of the values, so only
// custom fields, whose meaning the user knows, and tags, which are only matched, use them, with
// Renumber or AutoRenumber.
[[nodiscard]] bool can_use_encoding(const FieldIdentity& field, EncodingMode mode);
// Throws std::invalid_argument naming the field unless it can use mode; returns mode.
EncodingMode require_encoding(const FieldIdentity& field, EncodingMode mode);

// How each standard field's encoding is chosen, indexed by FieldId - 1.
using StandardEncodingModes = std::array<EncodingMode, standard_fields.size()>;
// Every standard field uses mode where it can, and Auto otherwise.
[[nodiscard]] StandardEncodingModes create_standard_encoding_modes(EncodingMode mode);

// Information about one field across the trace, not a single node value.
// Used to choose its width, offset, and encoding.
struct FieldValueInfo {
    FieldIdentity field;
    FieldType type;
    std::optional<FieldValueRange> value_range;
    std::optional<std::uint32_t> width; // nullopt = infer; explicit widths: 1..64 bits.
    // Reserve maximum_offset + 1 for ANY; requires a known numeric range.
    bool has_wildcard = false;
    // Only modes that can_use_encoding allows.
    EncodingMode encoding = EncodingMode::Offset;
    // Dictionary fields: the distinct values observed, as 64-bit patterns in any order.
    std::vector<std::uint64_t> distinct_values;

    [[nodiscard]] static FieldValueInfo create_standard(
        FieldId id, std::optional<std::uint32_t> requested_width = std::nullopt,
        std::optional<FieldValueRange> value_range = std::nullopt);

    [[nodiscard]] static FieldValueInfo create_custom(
        std::string_view name, FieldType type, std::optional<std::uint32_t> requested_width = std::nullopt,
        std::optional<FieldValueRange> value_range = std::nullopt);
};

// Consumer destination capacity; this does not set the field's on-disk width.
struct FieldRequirement {
    FieldIdentity field;
    FieldType type;
    std::uint32_t capacity_bits;
};

// Built by the consumer and passed to Decoder at setup; the decoder checks
// these requirements and retains the matching field layouts, not this list.
using FieldRequirements = std::vector<FieldRequirement>;

template<std::integral Integer>
requires (!std::same_as<std::remove_cv_t<Integer>, bool>)
[[nodiscard]] FieldRequirement require_field(FieldIdentity field) {
    constexpr bool is_signed = std::numeric_limits<Integer>::is_signed;
    constexpr auto bit_capacity = std::numeric_limits<Integer>::digits + (is_signed ? 1 : 0);
    static_assert(bit_capacity <= 64, "Destination must fit within 64 bits");

    using Value = std::conditional_t<is_signed, std::int64_t, std::uint64_t>;
    return {std::move(field), FieldTypeTraits<Value>::type, bit_capacity};
}

struct FieldStorageInfo {
    FieldIdentity field;
    FieldType type;
    std::uint32_t bit_width; // Bits occupied by the value in the trace record.
    std::uint64_t bit_offset; // Relative to the beginning of each node record.
    FieldEncoding encoding;
};

struct RecordLayout {
    std::vector<FieldStorageInfo> fields;
    std::uint64_t record_size_bits; // Includes padding; must be byte-sized.

    // nullptr if absent; returned pointers follow vector element lifetime.
    [[nodiscard]] const FieldStorageInfo* find_field(FieldId id) const;
    [[nodiscard]] const FieldStorageInfo* find_field(std::string_view custom_name) const;

    // Throws std::invalid_argument for malformed field layouts.
    void validate_layout() const;
    // Reader setup: check required fields and decoded ranges against consumer storage types.
    // Also validates the layout; do not call per node.
    void check_requirements(const FieldRequirements& requirements) const;
    // Accessor for a validated layout.
    [[nodiscard]] std::uint64_t get_record_size_bytes() const;
};

// Reassign offsets consecutively and pad the record to a whole byte.
[[nodiscard]] RecordLayout create_packed_schema(std::vector<FieldStorageInfo> fields);

// The offset encoding build_record_layout gives a field: its supplied range, or the built-in
// Type/Peer bounds. num_ranks = 0 means unknown.
[[nodiscard]] OffsetEncoding create_offset_encoding(const FieldValueInfo& input, std::uint64_t num_ranks);

// Offset fields use create_offset_encoding, so a range is required even with an explicit width;
// dictionary fields use distinct_values. Checks explicit widths too. num_ranks = 0 means unknown.
// Does not scan trace data or validate actual values.
[[nodiscard]] RecordLayout build_record_layout(const std::vector<FieldValueInfo>& fields,
                           std::uint64_t num_ranks = 0);

} // namespace traceschema

#endif
