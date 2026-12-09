#ifndef LOGGOPSIM_TRACE_ANALYSIS_HPP
#define LOGGOPSIM_TRACE_ANALYSIS_HPP

#include "conversion/HyperLogLog.hpp"
#include "conversion/RankView.hpp"
#include "trace_format/RecordLayout.hpp"

#include <array>
#include <cstddef>
#include <limits>
#include <ostream>
#include <optional>
#include <span>
#include <unordered_set>

class Goal;

namespace traceschema {

class GoalRankView;

enum class ReportedLayoutUsage { ProposedOnly, UsedInOutput };

// Statistics of one pass over a trace, from which it derives the record layout. Fields declared
// Dictionary or Renumber collect their distinct values; Auto fields only estimate how many there
// are, in constant memory. If a dictionary may shrink an Auto field, prepare_dictionary_pass sets
// up another pass that collects its values, and the layout then decides on the exact count.
class TraceAnalysis {
public:
    explicit TraceAnalysis(
        std::vector<FieldValueInfo> custom_fields = {},
        StandardEncodingModes standard_encodings = create_standard_encoding_modes(EncodingMode::Offset));
    template<RankView View>
    void observe_rank(const View& rank);
    // Also check that every node carries one value per declared custom field.
    void observe_rank(const GoalRankView& rank);
    void observe_rank(const Goal& goal);
    void observe_custom_values(std::span<const FieldValue> values);
    void observe_custom_value(std::size_t index, const FieldValue& value);
    void observe(FieldId field, std::uint64_t value);
    void observe_wildcard(FieldId field);
    void finish_rank(std::uint64_t nodes, std::uint64_t roots, std::uint64_t edges);
    // Adds statistics collected separately (e.g. by another thread) over other ranks.
    // The result does not depend on the order in which partial statistics are merged.
    void merge(const TraceAnalysis& other);
    [[nodiscard]] std::uint32_t get_node_index_bits() const;
    // An empty analysis for another pass over the trace. The Auto fields a dictionary may shrink,
    // judged by an optimistic bound on their estimated distinct values, stay Auto and collect
    // their values; the other Auto fields become Offset fields. nullopt if no Auto field may gain.
    // The collected values of the partial analyses (copies, e.g. one per thread) together stay
    // within about memory_budget_bytes: a field with more values stops collecting and uses offset
    // encoding instead.
    [[nodiscard]] std::optional<TraceAnalysis> prepare_dictionary_pass(
        std::uint64_t num_ranks, std::uint64_t memory_budget_bytes = std::numeric_limits<std::uint64_t>::max(),
        std::uint32_t partial_count = 1) const;
    // The fields with their observed ranges and resolved encodings: the standard fields in
    // standard_fields order, then the custom fields. An Auto field uses a dictionary if it
    // collected its values and a dictionary of exactly those values stores it in fewer bits;
    // otherwise offset encoding. See prepare_dictionary_pass.
    [[nodiscard]] std::vector<FieldValueInfo> resolve_fields(std::uint64_t num_ranks) const;
    // The record layout of the resolved fields.
    [[nodiscard]] RecordLayout create_schema(std::uint64_t num_ranks) const;
    void print_report(std::ostream& output, const RecordLayout& schema,
                      ReportedLayoutUsage layout_usage = ReportedLayoutUsage::ProposedOnly) const;

private:
    // The distinct values (64-bit patterns) a field has: collected for a Dictionary or Renumber
    // field and for the Auto fields of a dictionary pass, estimated for the other Auto fields
    // that can use a dictionary, neither otherwise.
    struct DistinctValues {
        std::optional<std::unordered_set<std::uint64_t>> collected;
        std::optional<HyperLogLog> estimated;
        // A dictionary pass's candidate drops its values beyond this many, and then uses offset.
        std::uint64_t collect_limit = std::numeric_limits<std::uint64_t>::max();
        bool exceeded_limit = false;

        [[nodiscard]] static DistinctValues create(EncodingMode mode, const FieldIdentity& field);
        void add(std::uint64_t bits);
        void merge(const DistinctValues& other);
    };

    // A field as observed, before its encoding is resolved.
    [[nodiscard]] FieldValueInfo get_standard_field(FieldId id) const;
    [[nodiscard]] FieldValueInfo get_custom_field(std::size_t index) const;
    // Whether a dictionary of this many entries stores the field in fewer bits, header included.
    [[nodiscard]] bool prefers_dictionary(const FieldValueInfo& field, std::uint64_t distinct_values,
                                          std::uint64_t num_ranks) const;
    // The field with its encoding resolved (see create_schema); a dictionary gets its values.
    [[nodiscard]] FieldValueInfo resolve_encoding(FieldValueInfo field, const DistinctValues& distinct,
                                                  std::uint64_t num_ranks) const;

    std::vector<FieldValueInfo> custom_fields_;
    StandardEncodingModes standard_encodings_;
    // Indexed like fields_ (FieldId - 1) and like custom_fields_.
    std::array<DistinctValues, standard_fields.size()> standard_distinct_;
    std::vector<DistinctValues> custom_distinct_;
    bool is_dictionary_pass_ = false; // Set up by prepare_dictionary_pass.
    struct FieldStatistics {
        std::optional<UnsignedRange> range;
        bool has_wildcard = false;
    };
    // FieldId values are contiguous and one-based; array indices are ID - 1.
    static constexpr std::size_t field_count = standard_fields.size();
    std::array<FieldStatistics, field_count> fields_{};
    std::uint64_t ranks_ = 0, nodes_ = 0, edges_ = 0;
    std::uint64_t max_nodes_ = 0, max_roots_ = 0, max_edges_ = 0;
};

template<RankView View>
void TraceAnalysis::observe_rank(const View& rank) {
    std::uint64_t roots = 0, edges = 0;
    const auto node_count = rank.get_node_count();
    for (std::uint32_t node = 0; node < node_count; ++node) {
        for (std::size_t index = 0; index < custom_fields_.size(); ++index)
            observe_custom_value(index, rank.get_custom_value(node, index));
        // Calculations have no peer or tag.
        const bool calculation = is_calculation(rank, node);
        for (const auto& definition : standard_fields) {
            const auto id = definition.id;
            if (calculation && (id == FieldId::Peer || id == FieldId::Tag)) continue;
            const auto value = get_field_value(rank, node, id, edges);
            if (std::holds_alternative<Wildcard>(value)) observe_wildcard(id);
            else observe(id, std::get<std::uint64_t>(value));
        }
        if (rank.get_operation_value(node, FieldId::DependencyCount) == FieldValue{std::uint64_t{0}}) ++roots;
        edges += rank.get_finish_dependent_count(node) + std::uint64_t{rank.get_start_dependent_count(node)};
    }
    finish_rank(node_count, roots, edges);
}

} // namespace traceschema
#endif
