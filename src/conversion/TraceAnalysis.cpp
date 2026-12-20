#include "conversion/TraceAnalysis.hpp"
#include "goal_parsing/Goal.hpp"
#include "conversion/ConverterConfig.hpp"
#include "trace_format/BinaryIO.hpp"

#include <algorithm>
#include <array>
#include <bit>
#include <iomanip>
#include <limits>
#include <stdexcept>

namespace traceschema {

void TraceAnalysis::observe_rank(const Goal& goal) {
    observe_rank(GoalRankView(goal));
}

void TraceAnalysis::observe_rank_totals(const GoalRankView& rank) {
    if (std::ranges::any_of(rank.get_goal().GetNodes(), [&](const Node* node) {
            return node && node->custom_values.size() != custom_fields_.size(); }))
        throw std::invalid_argument("Custom value count does not match declarations");
    observe_rank_totals<GoalRankView>(rank);
}

// The indices an automatic mode may choose instead of offsets; nullopt for the other modes.
static std::optional<EncodingMode> get_automatic_indices(EncodingMode mode) {
    if (mode == EncodingMode::Auto) return EncodingMode::Dictionary;
    if (mode == EncodingMode::AutoRenumber) return EncodingMode::Renumber;
    return std::nullopt;
}

TraceAnalysis::DistinctValues TraceAnalysis::DistinctValues::create(EncodingMode mode, const FieldIdentity& field) {
    require_encoding(field, mode);
    DistinctValues distinct;
    if (mode == EncodingMode::Dictionary || mode == EncodingMode::Renumber) distinct.collected.emplace();
    if ((mode == EncodingMode::Auto && can_use_encoding(field, EncodingMode::Dictionary)) ||
        mode == EncodingMode::AutoRenumber)
        distinct.estimated.emplace();
    return distinct;
}

// Sorts and deduplicates values whose first sorted_count are sorted and distinct already.
static void sort_distinct(std::vector<std::uint64_t>& values, std::size_t sorted_count) {
    const auto middle = values.begin() + static_cast<std::ptrdiff_t>(sorted_count);
    std::sort(middle, values.end());
    std::inplace_merge(values.begin(), middle, values.end());
    values.erase(std::ranges::unique(values).begin(), values.end());
}

void TraceAnalysis::DistinctValues::compact() {
    sort_distinct(*collected, sorted_count);
    sorted_count = collected->size();
    if (collected->size() > collect_limit) {
        collected.reset();
        sorted_count = 0;
        exceeded_limit = true;
        return;
    }
    constexpr std::size_t minimum_capacity = 4096;
    const auto capacity = std::max(2 * collected->size(), minimum_capacity);
    if (collected->capacity() > 2 * capacity) collected->shrink_to_fit();
    collected->reserve(capacity);
}

void TraceAnalysis::DistinctValues::add(std::uint64_t bits) {
    if (collected) {
        if (collected->size() == collected->capacity()) compact();
        if (collected) collected->push_back(bits);
    }
    if (estimated) estimated->add(bits);
}

void TraceAnalysis::DistinctValues::merge(const DistinctValues& other) {
    if (other.exceeded_limit) {
        collected.reset();
        sorted_count = 0;
        exceeded_limit = true;
    }
    if (collected && other.collected) {
        collected->insert(collected->end(), other.collected->begin(), other.collected->end());
        compact();
    }
    if (estimated) estimated->merge(*other.estimated);
}

std::optional<std::vector<std::uint64_t>> TraceAnalysis::DistinctValues::get_values() const {
    if (!collected) return std::nullopt;
    auto values = *collected;
    sort_distinct(values, sorted_count);
    if (values.size() > collect_limit) return std::nullopt;
    return values;
}

bool TraceAnalysis::DistinctValues::exceeds_limit() const {
    // Values beyond the last compaction may still exceed it.
    return exceeded_limit || (collected && collected->size() > collect_limit && !get_values());
}

TraceAnalysis::TraceAnalysis(std::vector<FieldValueInfo> custom_fields, StandardEncodingModes standard_encodings,
                             std::uint64_t memory_budget_bytes, std::uint32_t partial_count)
    : custom_fields_(std::move(custom_fields)), standard_encodings_(standard_encodings) {
    validate_custom_fields(custom_fields_);
    for (const auto& definition : standard_fields) {
        const auto index = std::to_underlying(definition.id) - 1;
        standard_distinct_[index] = DistinctValues::create(standard_encodings_[index], definition.id);
    }
    for (const auto& field : custom_fields_) custom_distinct_.push_back(DistinctValues::create(field.encoding, field.field));
    limit_collection(memory_budget_bytes, partial_count);
}

void TraceAnalysis::limit_collection(std::uint64_t memory_budget_bytes, std::uint32_t partial_count) {
    constexpr std::uint64_t bytes_per_value = 16;
    const auto collects = [](const DistinctValues& distinct) { return distinct.collected.has_value(); };
    const auto fields = static_cast<std::uint64_t>(std::ranges::count_if(standard_distinct_, collects) +
                                                   std::ranges::count_if(custom_distinct_, collects));
    if (fields == 0) return;
    const auto limit = memory_budget_bytes / bytes_per_value / std::max<std::uint32_t>(partial_count, 1) / fields;
    const auto apply = [&](DistinctValues& distinct) {
        if (distinct.collected) distinct.collect_limit = limit;
    };
    std::ranges::for_each(standard_distinct_, apply);
    std::ranges::for_each(custom_distinct_, apply);
}

void TraceAnalysis::observe_custom_values(std::span<const FieldValue> values) {
    if (values.size() != custom_fields_.size())
        throw std::invalid_argument("Custom value count does not match declarations");
    for (std::size_t index = 0; index < values.size(); ++index) observe_custom_value(index, values[index]);
}

void TraceAnalysis::observe_custom_value(std::size_t index, const FieldValue& value) {
    auto& field = custom_fields_.at(index);
    schema_helpers::observe_field_value(field.value_range, field.type, value, std::get<std::string>(field.field));
    custom_distinct_[index].add(integer_to_bits(value));
}

static void add_checked(std::uint64_t& total, std::uint64_t value) {
    if (value > std::numeric_limits<std::uint64_t>::max() - total)
        throw std::invalid_argument("Trace statistics total overflows");
    total += value;
}

void TraceAnalysis::observe(FieldId field, std::uint64_t value) {
    const auto index = static_cast<std::size_t>(field) - 1;
    auto& range = fields_.at(index).range;
    if (!range) range = UnsignedRange{value, value};
    else {
        range->minimum = std::min(range->minimum, value);
        range->maximum = std::max(range->maximum, value);
    }
    standard_distinct_[index].add(value);
}

void TraceAnalysis::observe_wildcard(FieldId field) {
    fields_.at(static_cast<std::size_t>(field) - 1).has_wildcard = true;
}

void TraceAnalysis::finish_rank(std::uint64_t nodes, std::uint64_t roots, std::uint64_t edges) {
    add_checked(ranks_, 1);
    add_checked(nodes_, nodes);
    add_checked(edges_, edges);
    max_nodes_ = std::max(max_nodes_, nodes);
    max_roots_ = std::max(max_roots_, roots);
    max_edges_ = std::max(max_edges_, edges);
}

template<class Range>
static void merge_range(std::optional<Range>& into, const std::optional<Range>& other) {
    if (!other) return;
    if (!into) {
        into = other;
        return;
    }
    into->minimum = std::min(into->minimum, other->minimum);
    into->maximum = std::max(into->maximum, other->maximum);
}

void TraceAnalysis::merge(const TraceAnalysis& other) {
    if (other.custom_fields_.size() != custom_fields_.size())
        throw std::invalid_argument("Merged statistics declare different custom fields");
    // Both analyses were set up with the same encodings, so they track the same statistics.
    if (other.standard_encodings_ != standard_encodings_ ||
        !std::ranges::equal(other.custom_fields_, custom_fields_, {}, &FieldValueInfo::encoding, &FieldValueInfo::encoding))
        throw std::invalid_argument("Merged statistics choose encodings differently");
    for (std::size_t index = 0; index < field_count; ++index) {
        merge_range(fields_[index].range, other.fields_[index].range);
        fields_[index].has_wildcard |= other.fields_[index].has_wildcard;
    }
    for (std::size_t index = 0; index < custom_fields_.size(); ++index) {
        auto& range = custom_fields_[index].value_range;
        const auto& other_range = other.custom_fields_[index].value_range;
        if (!other_range) continue;
        if (!range) {
            range = other_range;
            continue;
        }
        std::visit([&]<class Bounds>(Bounds& bounds) {
            const auto* other_bounds = std::get_if<Bounds>(&*other_range);
            if (!other_bounds) throw std::invalid_argument("Observed value range type mismatch");
            bounds.minimum = std::min(bounds.minimum, other_bounds->minimum);
            bounds.maximum = std::max(bounds.maximum, other_bounds->maximum);
        }, *range);
    }
    for (std::size_t index = 0; index < field_count; ++index) standard_distinct_[index].merge(other.standard_distinct_[index]);
    for (std::size_t index = 0; index < custom_fields_.size(); ++index) custom_distinct_[index].merge(other.custom_distinct_[index]);
    add_checked(ranks_, other.ranks_);
    add_checked(nodes_, other.nodes_);
    add_checked(edges_, other.edges_);
    max_nodes_ = std::max(max_nodes_, other.max_nodes_);
    max_roots_ = std::max(max_roots_, other.max_roots_);
    max_edges_ = std::max(max_edges_, other.max_edges_);
}

std::uint32_t TraceAnalysis::get_node_index_bits() const {
    const auto maximum_index = max_nodes_ == 0 ? 0 : max_nodes_ - 1;
    return calculate_required_bits(maximum_index);
}

FieldValueInfo TraceAnalysis::get_standard_field(FieldId id) const {
    auto field = FieldValueInfo::create_standard(id);
    const auto& statistics = fields_.at(static_cast<std::size_t>(id) - 1);
    if (statistics.range) field.value_range = *statistics.range;
    field.has_wildcard = statistics.has_wildcard;
    // No numeric observations (empty trace, unused field, or wildcard-only).
    if (!field.value_range && id != FieldId::Type && id != FieldId::Peer) field.value_range = UnsignedRange{0, 0};
    field.encoding = standard_encodings_[static_cast<std::size_t>(id) - 1];
    return field;
}

FieldValueInfo TraceAnalysis::get_custom_field(std::size_t index) const {
    auto field = custom_fields_.at(index);
    // No operations means no numeric observations; use zero for an empty field.
    if (!field.value_range) field.value_range = schema_helpers::make_zero_range(field.type);
    return field;
}

// Compares the field's total size in both encodings. Indices never need more bits per node than
// offsets, as they only cover the values that occur. Renumbering pays whenever they are narrower,
// as it stores nothing else; a dictionary pays when the bits it saves over all nodes exceed its
// header: a width byte and one entry per value, each as wide as the observed range (value -
// smallest value).
// Decoding adds no penalty because decode_bench measured none: a field read through a dictionary
// and the same field stored as renumbered codes (equal records, no lookup) decode within noise of
// each other, sequentially and in random order, for tables of 2 to 900,000 entries (8 MB; Apple
// M3 Pro, every runner). Smaller records, in contrast, made random reads measurably faster.
bool TraceAnalysis::prefers_indices(const FieldValueInfo& field, EncodingMode indices,
                                    std::uint64_t distinct_values, std::uint64_t num_ranks) const {
    if (distinct_values == 0) return false;
    const auto offset_bits = FieldEncoding(create_offset_encoding(field, num_ranks)).get_code_bits();
    const auto dictionary_bits =
        static_cast<std::uint32_t>(std::bit_width(distinct_values - 1 + (field.has_wildcard ? 1 : 0)));
    if (dictionary_bits >= offset_bits) return false;
    if (indices == EncodingMode::Renumber) return true;
    const auto entry_bits = std::bit_width(create_integer_encoding(field.type, *field.value_range, false).maximum_offset);
    // 128-bit products cannot overflow.
    using Bits = unsigned __int128;
    return Bits{nodes_} * (offset_bits - dictionary_bits) > Bits{distinct_values} * entry_bits + bits_per_byte;
}

std::optional<TraceAnalysis> TraceAnalysis::prepare_dictionary_pass(
    std::uint64_t num_ranks, std::uint64_t memory_budget_bytes, std::uint32_t partial_count) const {
    bool any_candidate = false;
    // Fewer distinct values only favour indices, so the optimistic bound keeps every field that
    // may gain; the exact count decides in the next pass.
    const auto choose = [&](const FieldValueInfo& field, const DistinctValues& distinct) {
        const auto indices = get_automatic_indices(field.encoding);
        if (!indices) return field.encoding;
        const bool candidate = distinct.estimated &&
            prefers_indices(field, *indices, distinct.estimated->estimate_lower_bound(), num_ranks);
        any_candidate |= candidate;
        return candidate ? field.encoding : EncodingMode::Offset;
    };
    auto standard_encodings = standard_encodings_;
    for (const auto& definition : standard_fields) {
        const auto index = std::to_underlying(definition.id) - 1;
        standard_encodings[index] = choose(get_standard_field(definition.id), standard_distinct_[index]);
    }
    auto custom_fields = custom_fields_;
    for (std::size_t index = 0; index < custom_fields.size(); ++index) {
        custom_fields[index].encoding = choose(get_custom_field(index), custom_distinct_[index]);
        custom_fields[index].value_range.reset(); // The new pass observes them again.
    }
    if (!any_candidate) return std::nullopt;
    TraceAnalysis dictionary_pass(std::move(custom_fields), standard_encodings);
    dictionary_pass.is_dictionary_pass_ = true;
    // The candidates collect their values instead of estimating them, sharing the budget with the
    // Dictionary and Renumber fields, which collect theirs again.
    const auto collect = [](DistinctValues& distinct) {
        if (distinct.estimated) distinct = {.collected = std::vector<std::uint64_t>{}, .estimated = std::nullopt};
    };
    std::ranges::for_each(dictionary_pass.standard_distinct_, collect);
    std::ranges::for_each(dictionary_pass.custom_distinct_, collect);
    dictionary_pass.limit_collection(memory_budget_bytes, partial_count);
    return dictionary_pass;
}

FieldValueInfo TraceAnalysis::resolve_encoding(FieldValueInfo field, const DistinctValues& distinct,
                                               std::uint64_t num_ranks) const {
    // A field that ran out of memory for its values keeps them all with offset encoding instead.
    auto values = distinct.get_values();
    if (distinct.exceeds_limit()) field.encoding = EncodingMode::Offset;
    if (const auto indices = get_automatic_indices(field.encoding))
        field.encoding = values && prefers_indices(field, *indices, values->size(), num_ranks)
                             ? *indices : EncodingMode::Offset;
    if (values && field.encoding != EncodingMode::Offset) field.distinct_values = std::move(*values);
    return field;
}

std::vector<FieldValueInfo> TraceAnalysis::resolve_fields(std::uint64_t num_ranks) const {
    std::vector<FieldValueInfo> fields;
    for (const auto& definition : standard_fields)
        fields.push_back(resolve_encoding(get_standard_field(definition.id),
                                          standard_distinct_[std::to_underlying(definition.id) - 1], num_ranks));
    for (std::size_t index = 0; index < custom_fields_.size(); ++index)
        fields.push_back(resolve_encoding(get_custom_field(index), custom_distinct_[index], num_ranks));
    return fields;
}

RecordLayout TraceAnalysis::create_schema(std::uint64_t num_ranks) const {
    return build_record_layout(resolve_fields(num_ranks), num_ranks);
}

// "base <value>" for an offset encoding, "dictionary (<n> values)" or "renumber (<n> values)".
static std::string format_encoding(const FieldEncoding& encoding) {
    if (const auto* dictionary = encoding.get_dictionary())
        return get_encoding_mode_name(get_encoding_mode(encoding)) + " (" + std::to_string(dictionary->values->size()) + " values)";
    return "base " + schema_helpers::format_field_value(encoding.get_minimum());
}

void TraceAnalysis::print_report(std::ostream& output, const RecordLayout& schema,
                                  ReportedLayoutUsage layout_usage) const {
    const bool layout_used = layout_usage == ReportedLayoutUsage::UsedInOutput;
    output << (layout_used ? "Schema report (written to self-describing output)\n"
                       : "Schema report (proposal only; output remains legacy format)\n")
           << "Ranks: " << ranks_ << "; nodes: " << nodes_ << "; dependency edges: " << edges_ << '\n';
    // Each column is two spaces wider than its widest cell, so long ranges and names stay apart.
    using Row = std::array<std::string, 6>;
    std::vector<Row> rows{{"Field", "Observed numeric range", "Wildcard", "Encoding", "Bits", "Bit offset"}};
    for (const auto& field : schema.fields) {
        const auto* id = std::get_if<FieldId>(&field.field);
        const auto* statistics = id ? &fields_.at(static_cast<std::size_t>(*id) - 1) : nullptr;
        std::string range = "none";
        if (statistics && statistics->range)
            range = std::to_string(statistics->range->minimum) + ".." + std::to_string(statistics->range->maximum);
        if (!id) {
            const auto observed = std::ranges::find(custom_fields_, field.field, &FieldValueInfo::field);
            if (observed != custom_fields_.end() && observed->value_range)
                range = schema_helpers::format_value_range(*observed->value_range);
        }
        rows.push_back({id ? std::string(schema_helpers::get_standard_field_name(*id)) : std::get<std::string>(field.field),
                        range, field.encoding.has_wildcard() ? "yes" : "no", format_encoding(field.encoding),
                        std::to_string(field.bit_width), std::to_string(field.bit_offset)});
    }
    constexpr auto columns = std::tuple_size_v<Row>;
    std::array<std::size_t, columns> widths{};
    for (const auto& row : rows)
        for (std::size_t column = 0; column < columns; ++column)
            widths[column] = std::max(widths[column], row[column].size() + 2);
    for (const auto& row : rows) {
        for (std::size_t column = 0; column + 1 < columns; ++column)
            output << std::left << std::setw(static_cast<int>(widths[column])) << row[column];
        output << row.back() << '\n';
    }
    std::string exceeded;
    const auto note_exceeded = [&](const DistinctValues& distinct, std::string_view name) {
        if (distinct.exceeds_limit()) exceeded += (exceeded.empty() ? "" : ", ") + std::string(name);
    };
    for (const auto& definition : standard_fields)
        note_exceeded(standard_distinct_[std::to_underlying(definition.id) - 1], definition.name);
    for (std::size_t index = 0; index < custom_fields_.size(); ++index)
        note_exceeded(custom_distinct_[index], std::get<std::string>(custom_fields_[index].field));
    if (!exceeded.empty())
        output << "Offset-encoded because their values exceeded the memory for collecting them: " << exceeded << '\n';
    output << (layout_used ? "Node record: " : "Proposed node record: ") << schema.record_size_bits << " bits / "
           << schema.get_record_size_bytes() << " bytes including byte padding (legacy: 39 bytes)\n"
           << "Largest rank: nodes=" << max_nodes_ << "; roots=" << max_roots_
           << "; edges=" << max_edges_ << '\n'
           << (layout_used ? "Root/dependency node indices: " : "Proposed root/dependency node indices: ")
           << get_node_index_bits()
           << " bits each, shared file-wide; base 0 (legacy: 32 bits).\n"
           << "Header and root/dependency array sizes are not included in the node record size.\n"
           << "Numeric storage: offset fields store value - base (unsigned), dictionary fields the value's\n"
           << "index in the header's dictionary, renumbered fields that index as the value; constant fields\n"
           << "use 0 bits.\n"
           << "Type uses codes 1..3; Peer uses the declared rank count. "
           << (!layout_used ? "No extra pass.\n"
               : is_dictionary_pass_ ? "Three passes: statistics, dictionary values, then writing.\n"
                                     : "Two passes: statistics, then writing.\n");
}

} // namespace traceschema
