#include "binary_writing/RankPacking.hpp"
#include "trace_format/BinaryIO.hpp"
#include "goal_parsing/Goal.hpp"
#include "conversion/RankSpool.hpp"

#include <algorithm>
#include <stdexcept>
#include <utility>

namespace traceschema {

RankPacker::RankPacker(RecordLayout layout, std::uint32_t node_index_bits,
                       std::span<const FieldValueInfo> custom_fields)
    : record_packer_(std::move(layout)), node_index_bits_(node_index_bits),
      custom_field_count_(custom_fields.size()) {
    if (node_index_bits < 1 || node_index_bits > 64)
        throw std::invalid_argument("Node index width must be 1..64 bits");
    for (const auto& field : get_layout().fields) {
        if (const auto* id = std::get_if<FieldId>(&field.field)) value_origins_.push_back(*id);
        else {
            const auto definition = std::ranges::find(custom_fields, field.field, &FieldValueInfo::field);
            if (definition == custom_fields.end())
                throw std::invalid_argument("Undeclared node field '" + std::get<std::string>(field.field) + "'");
            value_origins_.push_back(static_cast<std::size_t>(definition - custom_fields.begin()));
        }
    }
    field_values_.reserve(value_origins_.size());
}

template<RankView View>
void RankPacker::collect_field_values(const View& rank, std::uint32_t node, std::uint64_t dependency_appendix_index) {
    field_values_.clear();
    const bool calculation = is_calculation(rank, node);
    for (std::size_t index = 0; index < value_origins_.size(); ++index) {
        const auto& origin = value_origins_[index];
        if (const auto* id = std::get_if<FieldId>(&origin)) {
            // Calculations have no peer or tag; store whatever code 0 stands for.
            if (calculation && (*id == FieldId::Peer || *id == FieldId::Tag))
                field_values_.push_back(get_layout().fields[index].encoding.get_first_value());
            else field_values_.push_back(get_field_value(rank, node, *id, dependency_appendix_index));
        } else field_values_.push_back(rank.get_custom_value(node, std::get<std::size_t>(origin)));
    }
}

static void validate_node_index_width(std::size_t node_count, std::uint32_t node_index_bits) {
    const auto maximum_node_index = node_count == 0 ? 0 : node_count - 1;
    const auto required_index_bits = calculate_required_bits(maximum_node_index);
    if (node_index_bits < required_index_bits)
        throw std::invalid_argument("Node index width cannot represent this rank");
}

static std::vector<std::byte> allocate_rank_bytes(
    std::size_t node_count, std::size_t record_size_bytes, std::uint64_t index_arrays_size_bytes) {
    std::vector<std::byte> bytes;
    if (index_arrays_size_bytes > bytes.max_size())
        throw std::invalid_argument("Packed rank is too large for a byte buffer");
    const auto available_node_bytes = bytes.max_size() - index_arrays_size_bytes;
    if (node_count > available_node_bytes / record_size_bytes)
        throw std::invalid_argument("Packed rank is too large for a byte buffer");

    const auto total_size_bytes = node_count * record_size_bytes
        + static_cast<std::size_t>(index_arrays_size_bytes);
    bytes.resize(total_size_bytes, std::byte{0});
    return bytes;
}

static PackedRankData allocate_packed_rank(
    std::size_t node_count, std::uint32_t dependency_count, std::uint32_t root_count,
    std::size_t record_size_bytes, std::uint32_t node_index_bits) {
    validate_node_index_width(node_count, node_index_bits);

    const auto appendix_bytes = bit_packing::calculate_index_array_size_bytes(dependency_count, node_index_bits);
    const auto root_bytes = bit_packing::calculate_index_array_size_bytes(root_count, node_index_bits);
    auto bytes = allocate_rank_bytes(node_count, record_size_bytes, appendix_bytes + root_bytes);

    const auto appendix_offset = node_count * record_size_bytes;
    const auto root_indices_offset = appendix_offset + static_cast<std::size_t>(appendix_bytes);
    return {std::move(bytes), appendix_offset, dependency_count, root_indices_offset, root_count};
}

// Writes the rank's dependency lists, in node order, into the appendix.
class DependencyAppendixWriter {
public:
    DependencyAppendixWriter(std::span<std::byte> bytes, std::uint32_t node_count,
                             std::uint32_t index_bits, std::uint32_t entry_count)
        : bytes_(bytes), node_count_(node_count), index_bits_(index_bits), entry_count_(entry_count) {}

    std::uint64_t get_entry_index() const { return entry_index_; }

    template<RankView View>
    void append(const View& rank, std::uint32_t node) {
        const auto count = rank.get_finish_dependent_count(node) + std::uint64_t{rank.get_start_dependent_count(node)};
        if (count > entry_count_ - entry_index_)
            throw std::invalid_argument("Dependency count does not match the graph");
        for (std::uint32_t position = 0; position < count; ++position) {
            const auto dependent = rank.get_dependent(node, position);
            if (dependent >= node_count_) throw std::invalid_argument("Dependency points outside its rank");
            bit_packing::write_bits(bytes_, entry_index_ * index_bits_, index_bits_, dependent);
            ++entry_index_;
        }
    }

    void validate_complete() const {
        if (entry_index_ != entry_count_)
            throw std::invalid_argument("Dependency count does not match the graph");
    }

private:
    std::span<std::byte> bytes_;
    std::uint32_t node_count_;
    std::uint32_t index_bits_;
    std::uint32_t entry_count_;
    std::uint64_t entry_index_ = 0;
};

template<RankView View>
PackedRankData RankPacker::pack(const View& rank) {
    const auto& layout = get_layout();
    const auto node_index_bits = node_index_bits_;
    const auto record_size_bytes = static_cast<std::size_t>(layout.get_record_size_bytes());
    const auto node_count = rank.get_node_count();
    auto packed_rank = allocate_packed_rank(node_count, rank.get_dependency_count(),
        rank.get_root_count(), record_size_bytes, node_index_bits);

    const auto rank_bytes = std::span(packed_rank.bytes);
    auto remaining_node_records = rank_bytes.first(packed_rank.dependency_appendix_offset);
    const auto dependency_appendix_bytes = rank_bytes.subspan(
        packed_rank.dependency_appendix_offset,
        packed_rank.root_indices_offset - packed_rank.dependency_appendix_offset);
    const auto root_indices_bytes = rank_bytes.subspan(packed_rank.root_indices_offset);
    DependencyAppendixWriter appendix(
        dependency_appendix_bytes, node_count, node_index_bits, packed_rank.dependency_count);

    std::uint64_t root_bit_offset = 0;
    for (std::uint32_t node = 0; node < node_count; ++node) {
        if (rank.get_operation_value(node, FieldId::DependencyCount) == FieldValue{std::uint64_t{0}}) {
            if (root_bit_offset == std::uint64_t{packed_rank.root_count} * node_index_bits)
                throw std::invalid_argument("Root count does not match the graph");
            bit_packing::write_bits(root_indices_bytes, root_bit_offset, node_index_bits, node);
            root_bit_offset += node_index_bits;
        }
        collect_field_values(rank, node, appendix.get_entry_index());
        const auto record_bytes = take_next_bytes(remaining_node_records, record_size_bytes);
        record_packer_.pack(field_values_, record_bytes);
        // Finish dependents precede start dependents, matching the record's list indices.
        appendix.append(rank, node);
    }
    appendix.validate_complete();
    return packed_rank;
}

PackedRankData RankPacker::pack(const Goal& graph) {
    return pack(GoalRankView(graph));
}

PackedRankData RankPacker::pack(const GoalRankView& rank) {
    if (std::ranges::any_of(rank.get_goal().GetNodes(), [&](const Node* node) {
            return node && node->custom_values.size() != custom_field_count_; }))
        throw std::invalid_argument("Node custom value count does not match declarations");
    return pack<GoalRankView>(rank);
}

template PackedRankData RankPacker::pack<GoalRankView>(const GoalRankView&);
template PackedRankData RankPacker::pack<SpooledRankView>(const SpooledRankView&);

} // namespace traceschema
