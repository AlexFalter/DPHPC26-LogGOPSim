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
#include <vector>

class Goal;

namespace traceschema {

class GoalRankView;

enum class ReportedLayoutUsage { ProposedOnly, UsedInOutput };

// Statistics of one pass over a trace, from which it derives the record layout. Fields declared
// Dictionary or Renumber collect their distinct values; Auto fields only estimate how many there
// are, in constant memory. If a dictionary may shrink an Auto field, prepare_dictionary_pass sets
// up another pass that collects its values, and the layout then decides on the exact count.
// The fields that collect values share memory_budget_bytes evenly, and so do the partial analyses
// (copies, e.g. one per thread); a field with more values stops collecting and uses offset
// encoding, even if Dictionary or Renumber was requested. Offset keeps every value, so whatever
// a reader relied on still holds.
class TraceAnalysis {
public:
    explicit TraceAnalysis(
        std::vector<FieldValueInfo> custom_fields = {},
        StandardEncodingModes standard_encodings = create_standard_encoding_modes(EncodingMode::Offset),
        std::uint64_t memory_budget_bytes = std::numeric_limits<std::uint64_t>::max(), std::uint32_t partial_count = 1);
    // A whole rank: observe_rank_totals and observe_nodes over all its nodes.
    template<RankView View>
    void observe_rank(const View& rank);
    void observe_rank(const Goal& goal);
    // What a rank counts as a whole: its nodes, roots and dependencies.
    template<RankView View>
    void observe_rank_totals(const View& rank);
    // Also check that every node carries one value per declared custom field.
    void observe_rank_totals(const GoalRankView& rank);
    // The values of some of a rank's nodes. Every node must be observed once, possibly in ranges
    // observed by different partial analyses.
    template<RankView View>
    void observe_nodes(const View& rank, NodeRange nodes);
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
    // their values; the other Auto fields become Offset fields. AutoRenumber fields alike, judged
    // for renumbering. nullopt if no such field may gain.
    // The candidates and the Dictionary and Renumber fields share memory_budget_bytes (see above).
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
    // Collected values are appended and, whenever the vector is full, sorted and deduplicated, so
    // it holds at most twice as many values as are distinct, at 8 bytes each. Its first
    // sorted_count values are sorted and distinct; only the values after them need sorting.
    struct DistinctValues {
        std::optional<std::vector<std::uint64_t>> collected;
        std::size_t sorted_count = 0;
        std::optional<HyperLogLog> estimated;
        // A field drops its values beyond this many distinct ones, and then uses offset (see
        // limit_collection).
        std::uint64_t collect_limit = std::numeric_limits<std::uint64_t>::max();
        bool exceeded_limit = false;

        [[nodiscard]] static DistinctValues create(EncodingMode mode, const FieldIdentity& field);
        void add(std::uint64_t bits);
        void merge(const DistinctValues& other);
        // The distinct collected values, sorted; nullopt if not collected or beyond the limit.
        [[nodiscard]] std::optional<std::vector<std::uint64_t>> get_values() const;
        [[nodiscard]] bool exceeds_limit() const;

    private:
        // Sorts and deduplicates, drops the values beyond the limit, and leaves room for as many
        // again.
        void compact();
    };

    // Shares the budget among the fields that collect values, at 16 bytes per distinct value (see
    // DistinctValues), in each of partial_count partial analyses.
    void limit_collection(std::uint64_t memory_budget_bytes, std::uint32_t partial_count);
    // A field as observed, before its encoding is resolved.
    [[nodiscard]] FieldValueInfo get_standard_field(FieldId id) const;
    [[nodiscard]] FieldValueInfo get_custom_field(std::size_t index) const;
    // Whether indices into this many distinct values store the field in fewer bits than offsets:
    // for Dictionary with its header included, for Renumber, which stores no values, whenever the
    // indices are narrower.
    [[nodiscard]] bool prefers_indices(const FieldValueInfo& field, EncodingMode indices,
                                       std::uint64_t distinct_values, std::uint64_t num_ranks) const;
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
    observe_rank_totals(rank);
    observe_nodes(rank, get_all_nodes(rank));
}

template<RankView View>
void TraceAnalysis::observe_rank_totals(const View& rank) {
    finish_rank(rank.get_node_count(), rank.get_root_count(), rank.get_dependency_count());
}

template<RankView View>
void TraceAnalysis::observe_nodes(const View& rank, NodeRange nodes) {
    std::uint64_t entry = nodes.first_entry; // Where the node's dependency lists start.
    for (std::uint32_t node = nodes.first; node < nodes.last; ++node) {
        for (std::size_t index = 0; index < custom_fields_.size(); ++index)
            observe_custom_value(index, rank.get_custom_value(node, index));
        // Calculations have no peer or tag.
        const bool calculation = is_calculation(rank, node);
        for (const auto& definition : standard_fields) {
            const auto id = definition.id;
            if (calculation && (id == FieldId::Peer || id == FieldId::Tag)) continue;
            const auto value = get_field_value(rank, node, id, entry);
            if (std::holds_alternative<Wildcard>(value)) observe_wildcard(id);
            else observe(id, std::get<std::uint64_t>(value));
        }
        entry += rank.get_finish_dependent_count(node) + std::uint64_t{rank.get_start_dependent_count(node)};
    }
}

} // namespace traceschema
#endif
