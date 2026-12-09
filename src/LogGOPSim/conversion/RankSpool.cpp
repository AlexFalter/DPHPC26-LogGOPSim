#include "conversion/RankSpool.hpp"
#include "conversion/RankView.hpp"
#include "goal_parsing/Goal.hpp"
#include "trace_format/BinaryIO.hpp"

#include <fcntl.h>
#include <sys/mman.h>
#include <unistd.h>

#include <algorithm>
#include <bit>
#include <cerrno>
#include <cstring>
#include <limits>
#include <stdexcept>
#include <string>
#include <utility>

namespace traceschema {

static_assert(RankView<SpooledRankView>);

namespace {

using StoredField = SpooledRankView::StoredField;
constexpr auto& stored_standard_fields = SpooledRankView::stored_standard_fields;

[[noreturn]] void throw_file_error(std::string_view action, const std::filesystem::path& directory) {
    const std::string reason = std::strerror(errno);
    throw std::runtime_error(std::string(action) + " the temporary file in " + directory.string() + ": " + reason);
}

// Where each standard field is in storage order, by FieldId; none for fields that are not stored.
constexpr auto stored_positions = [] {
    std::array<std::uint8_t, standard_fields.size() + 1> positions{};
    positions.fill(std::numeric_limits<std::uint8_t>::max());
    for (std::size_t position = 0; position < stored_standard_fields.size(); ++position)
        positions[std::to_underlying(stored_standard_fields[position])] = static_cast<std::uint8_t>(position);
    return positions;
}();

// A stored rank: varints for the counts, then per field a flag byte and, if the field has values,
// its smallest value and extent as varints, then the codes. Varints hold 7 bits per byte, low bits
// first; a set high bit means more bytes follow. Signed minimums are zigzag-encoded, so that small
// negative values stay short.
enum FieldFlags : std::uint8_t { has_values = 1, has_wildcard = 2, is_signed = 4 };

void write_varint(std::vector<std::byte>& bytes, std::uint64_t value) {
    for (; value >= 0x80; value >>= 7) bytes.push_back(static_cast<std::byte>(value | 0x80));
    bytes.push_back(static_cast<std::byte>(value));
}

std::uint64_t zigzag(std::uint64_t value) {
    return (value << 1) ^ (static_cast<std::int64_t>(value) < 0 ? ~std::uint64_t{0} : 0);
}

std::uint64_t unzigzag(std::uint64_t value) { return (value >> 1) ^ (0 - (value & 1)); }

class StoredReader {
public:
    explicit StoredReader(std::span<const std::byte> bytes) : bytes_(bytes) {}

    std::uint8_t read_byte() {
        if (position_ == bytes_.size()) throw std::logic_error("Spooled rank is truncated");
        return std::to_integer<std::uint8_t>(bytes_[position_++]);
    }
    std::uint64_t read_varint() {
        std::uint64_t value = 0;
        for (std::uint32_t shift = 0; shift < 64; shift += 7) {
            const auto byte = read_byte();
            value |= std::uint64_t{byte & 0x7fu} << shift;
            if ((byte & 0x80) == 0) return value;
        }
        throw std::logic_error("Spooled rank has an overlong varint");
    }
    std::uint32_t read_count() { return static_cast<std::uint32_t>(read_varint()); }
    std::span<const std::byte> take(std::uint64_t count) {
        if (count > bytes_.size() - position_) throw std::logic_error("Spooled rank is truncated");
        const auto taken = bytes_.subspan(position_, static_cast<std::size_t>(count));
        position_ += taken.size();
        return taken;
    }

private:
    std::span<const std::byte> bytes_;
    std::size_t position_ = 0;
};

// A value other than a wildcard as 64 bits, two's complement for signed values.
std::uint64_t get_bits(const FieldValue& value) {
    if (const auto* number = std::get_if<std::uint64_t>(&value)) return *number;
    return static_cast<std::uint64_t>(std::get<std::int64_t>(value));
}

// The values of one field over a rank.
struct ValueRange {
    bool is_signed = false, has_values = false, has_wildcard = false;
    std::uint64_t minimum = 0, maximum = 0; // Two's complement for signed fields.

    void observe(const FieldValue& value) {
        if (std::holds_alternative<Wildcard>(value)) {
            has_wildcard = true;
            return;
        }
        const auto bits = get_bits(value);
        if (!has_values) {
            has_values = true;
            minimum = maximum = bits;
        } else if (is_signed) {
            minimum = static_cast<std::uint64_t>(std::min(static_cast<std::int64_t>(minimum), static_cast<std::int64_t>(bits)));
            maximum = static_cast<std::uint64_t>(std::max(static_cast<std::int64_t>(maximum), static_cast<std::int64_t>(bits)));
        } else {
            minimum = std::min(minimum, bits);
            maximum = std::max(maximum, bits);
        }
    }
};

// The storage of a field with these flags, smallest value and extent; shared by writer and reader.
StoredField create_stored_field(std::uint8_t flags, std::uint64_t minimum, std::uint64_t extent) {
    const bool values = (flags & has_values) != 0, wildcard = (flags & has_wildcard) != 0;
    if (values && wildcard && extent == std::numeric_limits<std::uint64_t>::max())
        throw std::invalid_argument("A field spans every value and a wildcard");
    // Without values, code 0 is the wildcard.
    const auto wildcard_code = values ? extent + 1 : 0;
    const auto maximum_code = wildcard ? wildcard_code : values ? extent : 0;
    return {.minimum = minimum, .wildcard_code = wildcard_code,
            .bit_width = static_cast<std::uint32_t>(std::bit_width(maximum_code)),
            .is_signed = (flags & is_signed) != 0, .has_wildcard = wildcard};
}

// Lays the fields out one after the other; returns the record size in bits.
std::uint64_t assign_bit_offsets(std::span<StoredField> fields) {
    std::uint64_t offset = 0;
    for (auto& field : fields) {
        field.bit_offset = static_cast<std::uint32_t>(offset);
        offset += field.bit_width;
    }
    return offset;
}

std::uint32_t get_node_index_bits(std::uint32_t node_count) {
    return calculate_required_bits(node_count == 0 ? 0 : node_count - 1);
}

std::uint64_t get_byte_count(std::uint64_t bits) { return round_up_to_byte(bits) / bits_per_byte; }

} // namespace

RankSpool::RankSpool(const std::filesystem::path& directory, std::span<const FieldValueInfo> custom_fields,
                     int threads, std::size_t write_block_bytes)
    : directory_(directory), write_block_bytes_(write_block_bytes),
      buffers_(static_cast<std::size_t>(std::max(threads, 1))) {
    for (const auto& field : custom_fields) custom_types_.push_back(field.type);
    auto pattern = (directory_ / "txt2bin-ranks-XXXXXX").string();
    file_ = mkstemp(pattern.data());
    if (file_ < 0) throw_file_error("Cannot create", directory_);
    // Unlinked right away, so that the file disappears with its descriptor, whatever happens.
    std::filesystem::remove(pattern);
}

RankSpool::~RankSpool() {
    if (mapping_) munmap(const_cast<std::byte*>(mapping_), static_cast<std::size_t>(size_bytes_.load()));
    if (file_ >= 0) close(file_);
}

void RankSpool::append(const Goal& graph, int thread) {
    const GoalRankView rank(graph);
    const auto node_count = rank.get_node_count();
    const auto custom_count = custom_types_.size();
    if (std::ranges::any_of(graph.GetNodes(), [&](const Node* node) {
            return node && node->custom_values.size() != custom_count; }))
        throw std::invalid_argument("Node custom value count does not match declarations");
    const auto field_count = stored_standard_fields.size() + custom_count;
    // Calls visit(field index, value) for every stored value of a node; calculations store no
    // peer or tag.
    const auto for_each_value = [&](std::uint32_t node, std::uint64_t list_index, auto visit) {
        const bool calculation = is_calculation(rank, node);
        for (std::size_t index = 0; index < stored_standard_fields.size(); ++index) {
            const auto id = stored_standard_fields[index];
            if (!(calculation && (id == FieldId::Peer || id == FieldId::Tag)))
                visit(index, get_field_value(rank, node, id, list_index));
        }
        for (std::size_t custom = 0; custom < custom_count; ++custom)
            visit(stored_standard_fields.size() + custom, rank.get_custom_value(node, custom));
    };
    const auto get_list_length = [&](std::uint32_t node) {
        return rank.get_finish_dependent_count(node) + std::uint64_t{rank.get_start_dependent_count(node)};
    };

    std::vector<ValueRange> ranges(field_count);
    for (std::size_t custom = 0; custom < custom_count; ++custom)
        ranges[stored_standard_fields.size() + custom].is_signed = custom_types_[custom] == FieldType::SignedInteger;
    std::uint64_t list_index = 0;
    for (std::uint32_t node = 0; node < node_count; ++node) {
        for_each_value(node, list_index, [&](std::size_t index, const FieldValue& value) { ranges[index].observe(value); });
        list_index += get_list_length(node);
    }

    auto& buffer = buffers_.at(static_cast<std::size_t>(thread));
    auto& bytes = buffer.bytes;
    const auto start = bytes.size();
    const auto index_bits = get_node_index_bits(node_count);
    for (const std::uint64_t count : {node_count, rank.get_dependency_count(), rank.get_root_count()})
        write_varint(bytes, count);
    std::vector<StoredField> fields;
    fields.reserve(field_count);
    for (const auto& range : ranges) {
        const auto flags = static_cast<std::uint8_t>((range.has_values ? has_values : 0) |
                                                     (range.has_wildcard ? has_wildcard : 0) |
                                                     (range.is_signed ? is_signed : 0));
        const auto extent = range.maximum - range.minimum;
        bytes.push_back(static_cast<std::byte>(flags));
        if (range.has_values) {
            write_varint(bytes, range.is_signed ? zigzag(range.minimum) : range.minimum);
            write_varint(bytes, extent);
        }
        fields.push_back(create_stored_field(flags, range.minimum, extent));
    }
    const auto record_bits = assign_bit_offsets(fields);

    const auto records_start = bytes.size();
    const auto record_bytes = get_byte_count(std::uint64_t{node_count} * record_bits);
    const auto dependency_bytes = get_byte_count(std::uint64_t{rank.get_dependency_count()} * index_bits);
    bytes.resize(records_start + record_bytes + dependency_bytes);
    const auto records = std::span(bytes).subspan(records_start, record_bytes);
    const auto dependencies = std::span(bytes).subspan(records_start + record_bytes);
    list_index = 0;
    for (std::uint32_t node = 0; node < node_count; ++node) {
        const auto record_offset = node * record_bits;
        for_each_value(node, list_index, [&](std::size_t index, const FieldValue& value) {
            const auto& field = fields[index];
            const auto code = std::holds_alternative<Wildcard>(value) ? field.wildcard_code : get_bits(value) - field.minimum;
            bit_packing::write_bits(records, record_offset + field.bit_offset, field.bit_width, code);
        });
        const auto length = get_list_length(node);
        for (std::uint32_t position = 0; position < length; ++position)
            bit_packing::write_bits(dependencies, (list_index + position) * index_bits, index_bits,
                                    rank.get_dependent(node, position));
        list_index += length;
    }

    buffer.ranks.emplace_back(graph.GetRank(), Extent{start, bytes.size() - start});
    if (bytes.size() >= write_block_bytes_) write(buffer);
}

void RankSpool::write(ThreadBuffer& buffer) {
    if (buffer.bytes.empty()) return;
    // Threads reserve their blocks in completion order and write them independently.
    const auto offset = size_bytes_.fetch_add(buffer.bytes.size());
    for (std::size_t written = 0; written < buffer.bytes.size();) {
        const auto result = pwrite(file_, buffer.bytes.data() + written, buffer.bytes.size() - written,
                                   static_cast<off_t>(offset + written));
        if (result < 0) {
            if (errno == EINTR) continue;
            throw_file_error("Cannot write", directory_);
        }
        written += static_cast<std::size_t>(result);
    }
    {
        const std::lock_guard lock(extents_mutex_);
        for (const auto& [rank, extent] : buffer.ranks) {
            if (extents_.size() <= rank) extents_.resize(rank + std::size_t{1});
            if (extents_[rank]) throw std::logic_error("Rank spooled twice");
            extents_[rank] = Extent{offset + extent.offset, extent.size};
        }
    }
    buffer.bytes.clear();
    buffer.ranks.clear();
}

void RankSpool::finish_writing() {
    if (finished_) throw std::logic_error("The spool was already finished");
    for (auto& buffer : buffers_) write(buffer);
    buffers_ = {};
    finished_ = true;
    const auto size = size_bytes_.load();
    if (size == 0) return;
    void* mapping = mmap(nullptr, static_cast<std::size_t>(size), PROT_READ, MAP_PRIVATE, file_, 0);
    if (mapping == MAP_FAILED) throw_file_error("Cannot map", directory_);
    mapping_ = static_cast<const std::byte*>(mapping);
}

SpooledRankView RankSpool::load(std::uint32_t rank) const {
    // The extents no longer change once writing finished.
    if (!finished_) throw std::logic_error("The spool is still being written");
    if (rank >= extents_.size() || !extents_[rank]) throw std::logic_error("Rank was not spooled");
    const auto& extent = *extents_[rank];
    return SpooledRankView(std::span(mapping_ + extent.offset, static_cast<std::size_t>(extent.size)),
                           custom_types_.size());
}

SpooledRankView::SpooledRankView(std::span<const std::byte> stored, std::size_t custom_count) {
    StoredReader reader(stored);
    node_count_ = reader.read_count();
    dependency_count_ = reader.read_count();
    root_count_ = reader.read_count();
    node_index_bits_ = get_node_index_bits(node_count_);
    fields_.reserve(stored_standard_fields.size() + custom_count);
    for (std::size_t index = 0; index < stored_standard_fields.size() + custom_count; ++index) {
        const auto flags = reader.read_byte();
        std::uint64_t minimum = 0, extent = 0;
        if (flags & has_values) {
            minimum = reader.read_varint();
            if (flags & is_signed) minimum = unzigzag(minimum);
            extent = reader.read_varint();
        }
        fields_.push_back(create_stored_field(flags, minimum, extent));
    }
    record_bits_ = assign_bit_offsets(fields_);
    records_ = reader.take(get_byte_count(std::uint64_t{node_count_} * record_bits_));
    dependencies_ = reader.take(get_byte_count(std::uint64_t{dependency_count_} * node_index_bits_));
}

const StoredField& SpooledRankView::get_standard_field(FieldId id) const {
    const auto position = stored_positions.at(std::to_underlying(id));
    if (position >= stored_standard_fields.size()) throw std::logic_error("Field is not stored in the spool");
    return fields_[position];
}

FieldValue SpooledRankView::decode(const StoredField& field, std::uint32_t node) const {
    const auto code = bit_packing::read_bits(records_, node * record_bits_ + field.bit_offset, field.bit_width);
    if (field.has_wildcard && code == field.wildcard_code) return Wildcard{};
    const auto value = field.minimum + code;
    if (field.is_signed) return static_cast<std::int64_t>(value);
    return value;
}

std::uint64_t SpooledRankView::decode_unsigned(const StoredField& field, std::uint32_t node) const {
    return std::get<std::uint64_t>(decode(field, node));
}

std::uint32_t SpooledRankView::get_dependent(std::uint32_t node, std::uint32_t position) const {
    const auto entry = decode_unsigned(get_standard_field(FieldId::FinishDependentsIndex), node) + position;
    return static_cast<std::uint32_t>(bit_packing::read_bits(dependencies_, entry * node_index_bits_, node_index_bits_));
}

} // namespace traceschema
