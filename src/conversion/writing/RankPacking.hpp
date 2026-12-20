#ifndef LOGGOPSIM_RANKPACKING_HPP
#define LOGGOPSIM_RANKPACKING_HPP

#include "conversion/RankView.hpp"
#include "format/RecordLayout.hpp"
#include "conversion/writing/RecordPacking.hpp"

#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>
#include <variant>

class Goal;

namespace traceschema {

class GoalRankView;

struct PackedRankData {
    std::vector<std::byte> bytes; // Node records, dependency appendix, then root indices.
    std::size_t dependency_appendix_offset; // Byte offset within bytes.
    std::uint32_t dependency_count;
    std::size_t root_indices_offset; // Byte offset within bytes.
    std::uint32_t root_count;
};

// Resolves where each field value comes from and validates the layout once; reuses the value
// buffer across nodes and ranks, so each thread needs its own packer.
class RankPacker {
public:
    // Dependency and root entries take the fewest bits that index the rank's nodes.
    explicit RankPacker(RecordLayout layout, std::span<const FieldValueInfo> custom_fields = {});
    // A whole rank: allocate, then pack_nodes over all nodes and pack_dependencies. The
    // templates are instantiated for GoalRankView, SpooledRankView and ScannedRankView.
    template<RankView View>
    [[nodiscard]] PackedRankData pack(const View& rank);
    [[nodiscard]] PackedRankData pack(const Goal& graph);

    // A rank can also be packed in parts, on several threads with a packer each: allocate its
    // bytes once, then pack its dependency lists and roots, and ranges of its nodes that cover
    // each node once, in any order and concurrently. Each part writes bytes of its own.
    template<RankView View>
    [[nodiscard]] PackedRankData allocate(const View& rank) const;
    // Also check that every node carries one value per declared custom field.
    [[nodiscard]] PackedRankData allocate(const GoalRankView& rank) const;
    // The records of these nodes.
    template<RankView View>
    void pack_nodes(const View& rank, NodeRange nodes, PackedRankData& packed);
    // The dependency appendix and the root indices.
    template<RankView View>
    void pack_dependencies(const View& rank, PackedRankData& packed) const;
    [[nodiscard]] const RecordLayout& get_layout() const { return record_packer_.get_layout(); }

private:
    using ValueOrigin = std::variant<FieldId, std::size_t>; // a standard field, or an index into the custom values
    RecordPacker record_packer_;
    std::size_t custom_field_count_;
    std::vector<ValueOrigin> value_origins_;
    RecordValues field_values_;
    template<RankView View>
    void collect_field_values(const View& rank, std::uint32_t node, std::uint64_t dependency_appendix_index);
};

} // namespace traceschema
#endif
