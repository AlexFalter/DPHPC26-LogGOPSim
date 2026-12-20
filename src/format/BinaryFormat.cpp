#include "format/BinaryFormat.hpp"
#include "format/BinaryIO.hpp"

#include <magic_enum/magic_enum.hpp>


#include <algorithm>
#include <array>
#include <bit>
#include <limits>
#include <stdexcept>
#include <tuple>
#include <utility>

namespace traceschema {

static constexpr std::array<std::byte, 8> format_magic{
    std::byte{'G'}, std::byte{'O'}, std::byte{'A'}, std::byte{'L'},
    std::byte{'S'}, std::byte{'D'}, std::byte{'0'}, std::byte{'1'}};
// Version 4 packs the rank table's counts, moves it behind the rank data and drops its offsets
// and the file-wide index width. Version 3 adds an encoding to each field descriptor and the
// dictionaries; version 2 fields all use offset encoding. Both are still read.
static constexpr std::uint16_t format_version = 4;
static constexpr std::uint16_t offset_table_format_version = 3;
static constexpr std::uint16_t offset_only_format_version = 2;
static constexpr std::size_t header_length_offset = format_magic.size() + sizeof(format_version);
// Fields up to the rank count are common to all versions.
static constexpr std::size_t common_prefix_size = header_length_offset
    + sizeof(BinaryHeader::header_size_bytes)
    + sizeof(RecordLayout::record_size_bits)
    + sizeof(std::uint32_t) // Field count.
    + sizeof(BinaryHeader::rank_count);
static constexpr std::size_t rank_table_offset_position = common_prefix_size;
static constexpr std::size_t version3_prefix_size = common_prefix_size
    + sizeof(std::uint8_t) // Index width.
    + sizeof(BinaryHeader::rank_table_offset_bytes);
// Without the custom name and dictionary; version 2 descriptors lack the encoding byte.
static constexpr std::size_t field_descriptor_size = 33;

bool has_binary_header_magic(std::span<const std::byte> bytes) {
    return bytes.size() >= format_magic.size() &&
           std::ranges::equal(bytes.first(format_magic.size()), format_magic);
}

enum class FieldIdentityKind : std::uint8_t { Standard = 0, Custom = 1 };

static void validate_node_index_bits(std::uint32_t node_index_bits) {
    if (node_index_bits < 1 || node_index_bits > 64)
        throw std::invalid_argument("Node index width must be 1..64 bits");
}

static void validate_rank_count_encoding(const RankCountEncoding& encoding) {
    if (encoding.bits > 32 || encoding.minimum > low_bit_mask(32) - low_bit_mask(encoding.bits))
        throw std::invalid_argument("Rank count encoding exceeds 32-bit counts");
}

std::uint32_t calculate_node_index_bits(std::uint64_t node_count) {
    return calculate_required_bits(node_count == 0 ? 0 : node_count - 1);
}

std::uint32_t get_node_index_bits(const BinaryHeader& header, std::uint32_t node_count) {
    return header.rank_count_encodings ? calculate_node_index_bits(node_count) : header.legacy_node_index_bits;
}

template<std::unsigned_integral Integer>
static void append_integer(std::vector<std::byte>& bytes, Integer value) {
    std::array<std::byte, sizeof(Integer)> encoded;
    write_little_endian(value, encoded);
    bytes.insert(bytes.end(), encoded.begin(), encoded.end());
}

template<std::unsigned_integral... Integers>
static void append_integers(std::vector<std::byte>& bytes, Integers... values) {
    (append_integer(bytes, values), ...);
}

class HeaderReader {
public:
    explicit HeaderReader(std::span<const std::byte> bytes) : remaining_(bytes) {}

    std::span<const std::byte> take(std::size_t size) {
        return take_next_bytes(remaining_, size);
    }

    template<std::unsigned_integral Integer>
    Integer read_integer() { return read_little_endian<Integer>(take(sizeof(Integer))); }

    template<std::unsigned_integral... Integers>
    auto read_integers() {
        // Braced initialization reads in order, advancing the cursor for each integer.
        return std::tuple{read_integer<Integers>()...};
    }

    std::size_t remaining_size() const { return remaining_.size(); }

private:
    std::span<const std::byte> remaining_;
};

// The entry width, then maximum code + 1 entries of value - smallest value, bit-packed like
// records and padded with zero bits to a whole byte. The count is the descriptor's.
static void append_dictionary_entries(std::vector<std::byte>& bytes, const DictionaryEncoding& dictionary) {
    const auto entry_bits = dictionary.get_entry_bits();
    const auto& values = *dictionary.values;
    append_integer(bytes, static_cast<std::uint8_t>(entry_bits));
    std::vector<std::byte> entries((values.size() * entry_bits + bits_per_byte - 1) / bits_per_byte);
    for (std::size_t index = 0; index < values.size(); ++index)
        bit_packing::write_bits(entries, index * entry_bits, entry_bits, values[index] - values.front());
    bytes.insert(bytes.end(), entries.begin(), entries.end());
}

static void write_field(std::vector<std::byte>& bytes, const FieldStorageInfo& field) {
    const auto* name = std::get_if<std::string>(&field.field);
    if (name && !std::in_range<std::uint32_t>(name->size()))
        throw std::invalid_argument("Custom field name is too long for header");
    const auto identity_kind = name ? FieldIdentityKind::Custom : FieldIdentityKind::Standard;
    const auto bit_width = static_cast<std::uint8_t>(field.bit_width);
    const auto wildcard_flag = static_cast<std::uint8_t>(field.encoding.has_wildcard());
    // A dictionary's base is its smallest value; its entries follow the descriptor relative to it.
    const auto* dictionary = field.encoding.get_stored_dictionary();
    const auto base_bits = integer_to_bits(field.encoding.get_minimum());
    const auto identity = name ? static_cast<std::uint32_t>(name->size())
                               : std::to_underlying(std::get<FieldId>(field.field));
    append_integers(bytes,
        std::to_underlying(identity_kind),
        std::to_underlying(field.type),
        bit_width,
        wildcard_flag,
        field.bit_offset,
        base_bits,
        field.encoding.get_maximum_code(),
        identity,
        std::to_underlying(field.encoding.get_kind()));
    if (name) {
        const auto characters = std::as_bytes(std::span(name->data(), name->size()));
        bytes.insert(bytes.end(), characters.begin(), characters.end());
    }
    if (dictionary) append_dictionary_entries(bytes, *dictionary);
}

static DictionaryEncoding read_dictionary(HeaderReader& reader, FieldType type, std::uint64_t base_bits,
                                          std::uint64_t maximum_code, bool wildcard) {
    const auto entry_bits = reader.read_integer<std::uint8_t>();
    if (entry_bits > 64) throw std::invalid_argument("Dictionary entry width exceeds 64 bits");
    // Bound the entry count by the header extent before allocating. Zero-bit entries are all
    // the base, so only a single one is distinct.
    if (entry_bits == 0 ? maximum_code != 0 : maximum_code >= reader.remaining_size() * bits_per_byte / entry_bits)
        throw std::invalid_argument("Dictionary exceeds binary header length");
    const auto entry_count = static_cast<std::size_t>(maximum_code) + 1;
    const auto entries = reader.take((entry_count * entry_bits + bits_per_byte - 1) / bits_per_byte);
    if (bit_packing::read_bits(entries, entry_count * entry_bits, entries.size() * bits_per_byte - entry_count * entry_bits) != 0)
        throw std::invalid_argument("Dictionary padding is not zero");
    if (bit_packing::read_bits(entries, 0, entry_bits) != 0)
        throw std::invalid_argument("Dictionary base is not its first entry");
    // The offset decoder rejects entries beyond the field's type.
    const OffsetEncoding relative(integer_from_bits(type, base_bits), low_bit_mask(entry_bits));
    std::vector<std::uint64_t> values(entry_count);
    for (std::size_t index = 0; index < entry_count; ++index)
        values[index] = integer_to_bits(relative.decode(bit_packing::read_bits(entries, index * entry_bits, entry_bits)));
    return {type, std::make_shared<const std::vector<std::uint64_t>>(std::move(values)), wildcard};
}

// The enumerator a header code stands for; throws for codes the format does not define.
template<class Enum>
static Enum read_enum_code(std::integral auto code, const char* what) {
    const auto value = magic_enum::enum_cast<Enum>(code);
    if (!value) throw std::invalid_argument(std::string("Invalid ") + what + " in header");
    return *value;
}

static FieldEncoding read_encoding(HeaderReader& reader, EncodingKind kind, FieldType type,
                                   std::uint64_t base_bits, std::uint64_t maximum_code, bool wildcard) {
    switch (kind) {
    case EncodingKind::Offset: return OffsetEncoding{integer_from_bits(type, base_bits), maximum_code, wildcard};
    case EncodingKind::Dictionary: return read_dictionary(reader, type, base_bits, maximum_code, wildcard);
    }
    std::unreachable();
}

static FieldStorageInfo read_field(HeaderReader& reader, std::uint16_t version) {
    const auto [identity_kind, type_code, width, wildcard, offset, base_bits, maximum_offset, identity] =
        reader.read_integers<
            std::uint8_t, std::uint8_t, std::uint8_t, std::uint8_t,
            std::uint64_t, std::uint64_t, std::uint64_t, std::uint32_t>();
    const auto encoding_kind = version == offset_only_format_version
        ? EncodingKind::Offset : read_enum_code<EncodingKind>(reader.read_integer<std::uint8_t>(), "field encoding");
    const auto type = read_enum_code<FieldType>(type_code, "field type");
    if (wildcard > 1) throw std::invalid_argument("Invalid wildcard flag in header");
    FieldIdentity field;
    switch (read_enum_code<FieldIdentityKind>(identity_kind, "field identity kind")) {
    case FieldIdentityKind::Standard: field = read_enum_code<FieldId>(identity, "standard field ID"); break;
    case FieldIdentityKind::Custom: {
        const auto name = reader.take(identity);
        field = std::string(reinterpret_cast<const char*>(name.data()), name.size());
        break;
    }
    }
    auto encoding = read_encoding(reader, encoding_kind, type, base_bits, maximum_offset, wildcard != 0);
    return {std::move(field), type, width, offset, std::move(encoding)};
}

static void append_fields(std::vector<std::byte>& bytes, const RecordLayout& layout) {
    for (const auto& field : layout.fields) write_field(bytes, field);
    // The final length is known after writing the variable-length custom names.
    write_little_endian(static_cast<std::uint64_t>(bytes.size()),
                       std::span(bytes).subspan(header_length_offset, sizeof(std::uint64_t)));
}

static std::vector<std::byte> start_header(const RecordLayout& layout, std::uint16_t version, std::uint32_t rank_count) {
    layout.validate_layout();
    if (!std::in_range<std::uint32_t>(layout.fields.size()))
        throw std::invalid_argument("Too many fields for binary header");
    std::vector<std::byte> bytes(format_magic.begin(), format_magic.end());
    const std::uint64_t header_size_placeholder = 0;
    append_integers(bytes, version, header_size_placeholder, layout.record_size_bits,
                    static_cast<std::uint32_t>(layout.fields.size()), rank_count);
    return bytes;
}

std::vector<std::byte> write_binary_header(const RecordLayout& layout, std::uint32_t rank_count,
                                           const RankCountEncodings& rank_counts,
                                           std::optional<std::uint64_t> rank_table_offset) {
    auto bytes = start_header(layout, format_version, rank_count);
    append_integer(bytes, rank_table_offset.value_or(0)); // Without an offset, filled in below.
    for (const auto* count : {&rank_counts.node_count, &rank_counts.dependency_count, &rank_counts.root_count}) {
        validate_rank_count_encoding(*count);
        append_integers(bytes, count->minimum, count->bits);
    }
    append_fields(bytes, layout);
    if (!rank_table_offset)
        write_little_endian(static_cast<std::uint64_t>(bytes.size()),
                           std::span(bytes).subspan(rank_table_offset_position, sizeof(std::uint64_t)));
    return bytes;
}

std::vector<std::byte> write_version3_binary_header(
    const RecordLayout& layout, std::uint32_t rank_count, std::uint32_t node_index_bits) {
    validate_node_index_bits(node_index_bits);
    auto bytes = start_header(layout, offset_table_format_version, rank_count);
    append_integers(bytes, static_cast<std::uint8_t>(node_index_bits), std::uint64_t{0});
    append_fields(bytes, layout);
    // The version 3 table directly follows the header.
    write_little_endian(static_cast<std::uint64_t>(bytes.size()),
                       std::span(bytes).subspan(version3_prefix_size - sizeof(std::uint64_t), sizeof(std::uint64_t)));
    return bytes;
}

static RankCountEncoding read_rank_count_encoding(HeaderReader& prefix) {
    const auto [minimum, bits] = prefix.read_integers<std::uint32_t, std::uint8_t>();
    const RankCountEncoding encoding{minimum, bits};
    validate_rank_count_encoding(encoding);
    return encoding;
}

BinaryHeader read_binary_header(std::span<const std::byte> bytes) {
    HeaderReader prefix(bytes);
    if (!std::ranges::equal(prefix.take(format_magic.size()), format_magic))
        throw std::invalid_argument("Unrecognized binary header magic");
    const auto [version, header_size, record_size_bits, field_count, rank_count] =
        prefix.read_integers<std::uint16_t, std::uint64_t, std::uint64_t, std::uint32_t, std::uint32_t>();
    if (version != format_version && version != offset_table_format_version && version != offset_only_format_version)
        throw std::invalid_argument("Unsupported binary header version");
    BinaryHeader header{{{}, record_size_bits}, header_size, rank_count, 0, std::nullopt, 0};
    if (version == format_version) {
        header.rank_table_offset_bytes = prefix.read_integer<std::uint64_t>();
        const auto node_count = read_rank_count_encoding(prefix);
        const auto dependency_count = read_rank_count_encoding(prefix);
        const auto root_count = read_rank_count_encoding(prefix);
        header.rank_count_encodings = RankCountEncodings{node_count, dependency_count, root_count};
    } else {
        std::tie(header.legacy_node_index_bits, header.rank_table_offset_bytes) =
            prefix.read_integers<std::uint8_t, std::uint64_t>();
        validate_node_index_bits(header.legacy_node_index_bits);
    }
    const auto read_prefix_size = bytes.size() - prefix.remaining_size();
    if (header_size < read_prefix_size || header_size > bytes.size())
        throw std::invalid_argument("Invalid binary header length");
    if (header.rank_table_offset_bytes < header_size)
        throw std::invalid_argument("Rank table overlaps binary header");
    HeaderReader reader(bytes.subspan(read_prefix_size, static_cast<std::size_t>(header_size) - read_prefix_size));
    const auto descriptor_size = field_descriptor_size - (version == offset_only_format_version ? 1 : 0);
    if (field_count > reader.remaining_size() / descriptor_size)
        throw std::invalid_argument("Field count exceeds binary header length");
    auto& layout = header.layout;
    layout.fields.reserve(field_count);
    for (std::uint32_t index = 0; index < field_count; ++index) layout.fields.push_back(read_field(reader, version));
    if (reader.remaining_size() != 0)
        throw std::invalid_argument("Unexpected data inside binary header");
    layout.validate_layout();
    return header;
}

template<std::unsigned_integral Integer>
static void write_next_integer(std::span<std::byte>& remaining, Integer value) {
    write_little_endian(value, take_next_bytes(remaining, sizeof(value)));
}

template<std::unsigned_integral Integer>
static Integer read_next_integer(std::span<const std::byte>& remaining) {
    return read_little_endian<Integer>(take_next_bytes(remaining, sizeof(Integer)));
}

std::array<std::byte, rank_table_entry_size_bytes> write_rank_table_entry(const RankTableEntry& entry) {
    std::array<std::byte, rank_table_entry_size_bytes> bytes;
    std::span<std::byte> remaining = bytes;
    write_next_integer(remaining, entry.data_offset_bytes);
    write_next_integer(remaining, entry.node_count);
    write_next_integer(remaining, entry.dependency_count);
    write_next_integer(remaining, entry.root_count);
    return bytes;
}

RankTableEntry read_rank_table_entry(std::span<const std::byte> entry_bytes) {
    if (entry_bytes.size() != rank_table_entry_size_bytes)
        throw std::invalid_argument("Byte buffer size does not match rank table entry size");
    return {
        read_next_integer<decltype(RankTableEntry::data_offset_bytes)>(entry_bytes),
        read_next_integer<decltype(RankTableEntry::node_count)>(entry_bytes),
        read_next_integer<decltype(RankTableEntry::dependency_count)>(entry_bytes),
        read_next_integer<decltype(RankTableEntry::root_count)>(entry_bytes)};
}

static constexpr std::array rank_counts{
    std::pair{&RankCountEncodings::node_count, &RankTableEntry::node_count},
    std::pair{&RankCountEncodings::dependency_count, &RankTableEntry::dependency_count},
    std::pair{&RankCountEncodings::root_count, &RankTableEntry::root_count}};

RankCountEncodings calculate_rank_count_encodings(std::span<const RankTableEntry> ranks) {
    RankCountEncodings encodings;
    if (ranks.empty()) return encodings;
    for (const auto [encoding, count] : rank_counts) {
        const auto [minimum, maximum] = std::ranges::minmax(ranks, {}, count);
        encodings.*encoding = {minimum.*count, static_cast<std::uint8_t>(std::bit_width(maximum.*count - minimum.*count))};
    }
    return encodings;
}

std::uint64_t calculate_rank_table_size_bytes(std::uint32_t rank_count, const RankCountEncodings& encodings) {
    return round_up_to_byte(std::uint64_t{rank_count} * encodings.get_entry_bits()) / bits_per_byte;
}

std::vector<std::byte> write_rank_table(std::span<const RankTableEntry> ranks, const RankCountEncodings& encodings) {
    if (!std::in_range<std::uint32_t>(ranks.size())) throw std::invalid_argument("Too many ranks for rank table");
    std::vector<std::byte> table(calculate_rank_table_size_bytes(static_cast<std::uint32_t>(ranks.size()), encodings));
    std::uint64_t bit_offset = 0;
    for (const auto& rank : ranks)
        for (const auto [encoding_member, count] : rank_counts) {
            const auto& encoding = encodings.*encoding_member;
            const auto stored = std::uint64_t{rank.*count} - encoding.minimum;
            if (rank.*count < encoding.minimum || stored > low_bit_mask(encoding.bits))
                throw std::invalid_argument("Rank count does not fit its rank table encoding");
            if (encoding.bits != 0) bit_packing::write_bits(table, bit_offset, encoding.bits, stored);
            bit_offset += encoding.bits;
        }
    return table;
}

// The bytes a rank's data occupies, or nullopt when they would exceed available_bytes.
static std::optional<std::uint64_t> calculate_rank_data_size_bytes(
    const RankTableEntry& rank, std::uint64_t record_size_bytes, std::uint32_t node_index_bits,
    std::uint64_t available_bytes) {
    if (record_size_bytes != 0 && rank.node_count > available_bytes / record_size_bytes) return std::nullopt;
    // Both index arrays have at most 2^32 entries of at most 64 bits; none of the sums overflow.
    const auto size = rank.node_count * record_size_bytes
        + bit_packing::calculate_index_array_size_bytes(rank.dependency_count, node_index_bits)
        + bit_packing::calculate_index_array_size_bytes(rank.root_count, node_index_bits);
    if (size > available_bytes) return std::nullopt;
    return size;
}

static std::vector<RankTableEntry> read_packed_rank_table(std::span<const std::byte> file, const BinaryHeader& header,
                                                         const RankCountEncodings& encodings) {
    const auto table_offset = header.rank_table_offset_bytes;
    if (table_offset > file.size()) throw std::invalid_argument("Truncated rank table");
    const auto table = file.subspan(table_offset);
    const auto table_bits = std::uint64_t{header.rank_count} * encodings.get_entry_bits();
    if (table.size() != round_up_to_byte(table_bits) / bits_per_byte)
        throw std::invalid_argument(table.size() < round_up_to_byte(table_bits) / bits_per_byte
                                        ? "Truncated rank table" : "Unexpected data after rank table");
    if (bit_packing::read_bits(table, table_bits, table.size() * bits_per_byte - table_bits) != 0)
        throw std::invalid_argument("Rank table padding is not zero");
    const auto record_size_bytes = header.layout.get_record_size_bytes();
    std::vector<RankTableEntry> ranks(header.rank_count);
    std::uint64_t bit_offset = 0, data_offset = header.header_size_bytes;
    for (auto& rank : ranks) {
        for (const auto [encoding_member, count] : rank_counts) {
            const auto& encoding = encodings.*encoding_member;
            // The header guarantees minimum + any stored value fits 32 bits.
            rank.*count = encoding.minimum + static_cast<std::uint32_t>(
                encoding.bits == 0 ? 0 : bit_packing::read_bits(table, bit_offset, encoding.bits));
            bit_offset += encoding.bits;
        }
        rank.data_offset_bytes = data_offset;
        const auto size = calculate_rank_data_size_bytes(rank, record_size_bytes, calculate_node_index_bits(rank.node_count),
                                                         table_offset - data_offset);
        if (!size) throw std::invalid_argument("Rank data overlaps rank table");
        data_offset += *size;
    }
    if (data_offset != table_offset) throw std::invalid_argument("Unexpected data before rank table");
    return ranks;
}

static std::vector<RankTableEntry> read_offset_rank_table(std::span<const std::byte> file, const BinaryHeader& header) {
    const auto table_offset = header.rank_table_offset_bytes;
    const auto table_size = std::uint64_t{header.rank_count} * rank_table_entry_size_bytes;
    if (table_offset > file.size() || table_size > file.size() - table_offset)
        throw std::invalid_argument("Truncated rank table");
    auto table = file.subspan(table_offset, table_size);
    const auto record_size_bytes = header.layout.get_record_size_bytes();
    // Each rank's data must start after the rank table and after the previous rank's data.
    auto previous_rank_end = table_offset + table_size;
    std::vector<RankTableEntry> ranks;
    ranks.reserve(header.rank_count);
    for (std::uint32_t index = 0; index < header.rank_count; ++index) {
        const auto rank = read_rank_table_entry(take_next_bytes(table, rank_table_entry_size_bytes));
        if (rank.data_offset_bytes < previous_rank_end || rank.data_offset_bytes > file.size())
            throw std::invalid_argument("Overlapping or out-of-file rank section");
        const auto size = calculate_rank_data_size_bytes(rank, record_size_bytes, header.legacy_node_index_bits,
                                                         file.size() - rank.data_offset_bytes);
        if (!size) throw std::invalid_argument("Truncated rank data");
        previous_rank_end = rank.data_offset_bytes + *size;
        ranks.push_back(rank);
    }
    return ranks;
}

std::vector<RankTableEntry> read_rank_table(std::span<const std::byte> file, const BinaryHeader& header) {
    return header.rank_count_encodings ? read_packed_rank_table(file, header, *header.rank_count_encodings)
                                       : read_offset_rank_table(file, header);
}

} // namespace traceschema
