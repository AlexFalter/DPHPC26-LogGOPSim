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
// them: a parsed GOAL graph (GoalRankView) or a rank kept in a temporary file (SpooledRankView).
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
