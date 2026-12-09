#ifndef LOGGOPSIM_RANKVIEW_HPP
#define LOGGOPSIM_RANKVIEW_HPP

#include "trace_format/FieldIdentity.hpp"
#include "trace_format/FieldTypes.hpp"

#include <concepts>
#include <cstddef>
#include <cstdint>
#include <utility>

namespace traceschema {

// One rank's operations as the converter's statistics and packing read them, whatever holds
// them: a parsed GOAL graph (GoalRankView), a rank kept in a temporary file (SpooledRankView) or a
// rank scanned on CPU threads or the GPU (ScannedRankView).
// Node indices are 0..get_node_count() - 1.
template<class View>
concept RankView = requires(const View& view, std::uint32_t node, FieldId id, std::size_t custom,
                            std::uint32_t position) {
    { view.get_node_count() } -> std::same_as<std::uint32_t>;
    // Total dependency list entries and root nodes of the rank.
    { view.get_dependency_count() } -> std::same_as<std::uint32_t>;
    { view.get_root_count() } -> std::same_as<std::uint32_t>;
    // depcnt, type, peer, size, tag, cpu or nic. Peer and tag of calculations are unspecified.
    { view.get_operation_value(node, id) } -> std::same_as<FieldValue>;
    // The custom field with this index in declaration order.
    { view.get_custom_value(node, custom) } -> std::same_as<FieldValue>;
    { view.get_finish_dependent_count(node) } -> std::same_as<std::uint32_t>;
    { view.get_start_dependent_count(node) } -> std::same_as<std::uint32_t>;
    // The node index of a node's dependent at this position: finish dependents first, then
    // start dependents.
    { view.get_dependent(node, position) } -> std::same_as<std::uint32_t>;
};

// Nodes first..last - 1 of a rank. Their dependency lists start at entry first_entry of the
// rank's dependency appendix, where the lists of all nodes follow each other in node order.
struct NodeRange {
    std::uint32_t first = 0, last = 0;
    std::uint64_t first_entry = 0;
};

template<RankView View>
[[nodiscard]] NodeRange get_all_nodes(const View& view) {
    return {0, view.get_node_count(), 0};
}

// A RankView that also says where any node's dependency lists start, without counting the lists
// before it, so that ranges of its nodes can be read on their own (SpooledRankView and
// ScannedRankView, but not a parsed graph).
template<class View>
concept SplittableRankView = RankView<View> && requires(const View& view, std::uint32_t node) {
    { view.get_first_dependent_entry(node) } -> std::same_as<std::uint64_t>;
};

template<SplittableRankView View>
[[nodiscard]] NodeRange get_node_range(const View& view, std::uint32_t first, std::uint32_t last) {
    return {first, last, first < view.get_node_count() ? view.get_first_dependent_entry(first) : view.get_dependency_count()};
}

template<RankView View>
[[nodiscard]] bool is_calculation(const View& view, std::uint32_t node) {
    return view.get_operation_value(node, FieldId::Type) ==
           FieldValue{std::uint64_t{std::to_underlying(OperationType::Calculation)}};
}

// Any standard field's value. The list counts and indices follow from the dependents; a node's
// lists start at dependency_appendix_index, counted in entries.
template<RankView View>
[[nodiscard]] FieldValue get_field_value(const View& view, std::uint32_t node, FieldId id,
                                         std::uint64_t dependency_appendix_index) {
    switch (id) {
    case FieldId::FinishDependentsCount: return std::uint64_t{view.get_finish_dependent_count(node)};
    case FieldId::FinishDependentsIndex: return dependency_appendix_index;
    case FieldId::StartDependentsCount: return std::uint64_t{view.get_start_dependent_count(node)};
    case FieldId::StartDependentsIndex: return dependency_appendix_index + view.get_finish_dependent_count(node);
    default: return view.get_operation_value(node, id);
    }
}

} // namespace traceschema
#endif
