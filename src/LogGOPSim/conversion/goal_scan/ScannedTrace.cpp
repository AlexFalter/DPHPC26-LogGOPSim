#include "conversion/goal_scan/ScannedTrace.hpp"
#include "goal_parsing/Goal.hpp"

#include <algorithm>
#include <stdexcept>

namespace traceschema {
namespace {

// The first number on a line the scan accepted as "rank N {" or "num_ranks N".
std::uint64_t read_line_number(std::span<const std::uint64_t> line_ends, std::string_view text, std::uint32_t line) {
    const auto start = line == 0 ? 0 : line_ends[line - 1] + 1;
    auto position = text.find_first_of("0123456789", start);
    std::uint64_t number = 0;
    for (; position < text.size() && text[position] >= '0' && text[position] <= '9'; ++position)
        number = number * 10 + static_cast<std::uint64_t>(text[position] - '0');
    return number;
}

} // namespace

std::expected<ScannedLineIndex, std::uint32_t> ScannedLineIndexer::index(std::span<const ScannedLineKind> kinds,
                                                                         std::span<const std::uint64_t> line_ends,
                                                                         std::string_view text) {
    const auto line_count = static_cast<std::uint32_t>(kinds.size());
    const auto operation_count = std::ranges::count(kinds, ScannedLineKind::Operation);
    const auto dependency_count = std::ranges::count(kinds, ScannedLineKind::Dependency);
    ScannedLineIndex index{
        .operation_lines = PageArray<std::uint32_t>(operation_count),
        .operation_ranks = PageArray<std::uint32_t>(operation_count),
        .dependency_lines = PageArray<std::uint32_t>(dependency_count),
        .dependency_ranks = PageArray<std::uint32_t>(dependency_count),
    };
    std::uint32_t operation = 0, dependency = 0;
    for (std::uint32_t line = 0; line < line_count; ++line) {
        switch (kinds[line]) {
        case ScannedLineKind::Blank:
            break;
        case ScannedLineKind::NumRanks: {
            const auto num_ranks = read_line_number(line_ends, text, line);
            if (position_ != Position::BeforeNumRanks || num_ranks == 0 || num_ranks > max_ranks_)
                return std::unexpected(line);
            ranks_.num_ranks = static_cast<std::uint32_t>(num_ranks);
            ranks_.rank_first_operations = PageArray<std::uint64_t>(ranks_.num_ranks + std::size_t{1});
            ranks_.rank_first_dependencies = PageArray<std::uint64_t>(ranks_.num_ranks + std::size_t{1});
            position_ = Position::BetweenRanks;
            break;
        }
        case ScannedLineKind::Rank:
            if (position_ != Position::BetweenRanks || read_line_number(line_ends, text, line) != rank_)
                return std::unexpected(line);
            ranks_.rank_first_operations[rank_] = operation_count_ + operation;
            ranks_.rank_first_dependencies[rank_] = dependency_count_ + dependency;
            position_ = Position::InRank;
            break;
        case ScannedLineKind::Close:
            if (position_ != Position::InRank) return std::unexpected(line);
            ++rank_;
            position_ = rank_ == ranks_.num_ranks ? Position::AfterRanks : Position::BetweenRanks;
            break;
        case ScannedLineKind::Operation:
            if (position_ != Position::InRank) return std::unexpected(line);
            index.operation_lines[operation] = line;
            index.operation_ranks[operation++] = rank_;
            break;
        case ScannedLineKind::Dependency:
            if (position_ != Position::InRank) return std::unexpected(line);
            index.dependency_lines[dependency] = line;
            index.dependency_ranks[dependency++] = rank_;
            break;
        case ScannedLineKind::Unsupported:
            return std::unexpected(line);
        }
    }
    operation_count_ += operation;
    dependency_count_ += dependency;
    return index;
}

std::optional<ScannedRanks> ScannedLineIndexer::finish() {
    if (position_ != Position::AfterRanks) return std::nullopt;
    ranks_.rank_first_operations[rank_] = operation_count_;
    ranks_.rank_first_dependencies[rank_] = dependency_count_;
    return std::move(ranks_);
}

std::expected<IndexedLines, std::uint32_t> index_scanned_lines(std::span<const ScannedLineKind> kinds,
                                                               std::span<const std::uint64_t> line_ends,
                                                               std::string_view text) {
    const auto line_count = static_cast<std::uint32_t>(kinds.size());
    ScannedLineIndexer indexer(line_count);
    auto lines = indexer.index(kinds, line_ends, text);
    if (!lines) return std::unexpected(lines.error());
    auto ranks = indexer.finish();
    if (!ranks) return std::unexpected(line_count);
    return IndexedLines{std::move(*lines), std::move(*ranks)};
}

ScannedRankView ScannedTrace::load(std::uint32_t rank) const {
    return ScannedRankView(*this, rank);
}

void collect_dependency_lists(ScannedTrace& trace, const ScannedDependencies& dependencies,
                              std::span<const std::uint64_t> rank_first_dependencies) {
    const auto operation_count = trace.types.size();
    trace.dependency_counts = PageArray<std::uint32_t>(operation_count);
    trace.finish_dependent_counts = PageArray<std::uint32_t>(operation_count);
    trace.start_dependent_counts = PageArray<std::uint32_t>(operation_count);
    trace.first_dependents = PageArray<std::uint32_t>(operation_count);
    trace.dependents = PageArray<std::uint32_t>(dependencies.dependents.size());
    trace.rank_root_counts = PageArray<std::uint32_t>(trace.num_ranks);
    // Every rank's list entries are its dependencies, so its entries start where they do.
    trace.rank_first_entries = PageArray<std::uint64_t>(trace.num_ranks + std::size_t{1});
    std::ranges::copy(rank_first_dependencies, trace.rank_first_entries.data());
    // Where each node's next entry goes; for the finish dependents, then for the start dependents.
    PageArray<std::uint32_t> next_entries(operation_count);
    for (std::uint32_t rank = 0; rank < trace.num_ranks; ++rank) {
        const auto first_operation = trace.rank_first_operations[rank];
        const auto node_count = trace.get_node_count(rank);
        const auto first_dependency = rank_first_dependencies[rank], last_dependency = rank_first_dependencies[rank + 1];
        for (auto dependency = first_dependency; dependency < last_dependency; ++dependency) {
            ++trace.dependency_counts[first_operation + dependencies.dependents[dependency]];
            const auto prerequisite = first_operation + dependencies.prerequisites[dependency];
            ++(dependencies.start_dependencies[dependency] ? trace.start_dependent_counts
                                                           : trace.finish_dependent_counts)[prerequisite];
        }
        std::uint32_t next = 0;
        for (auto operation = first_operation; operation < first_operation + node_count; ++operation) {
            trace.first_dependents[operation] = next_entries[operation] = next;
            next += trace.finish_dependent_counts[operation] + trace.start_dependent_counts[operation];
            trace.rank_root_counts[rank] += trace.dependency_counts[operation] == 0;
        }
        const auto place = [&](bool start) {
            for (auto dependency = first_dependency; dependency < last_dependency; ++dependency) {
                if ((dependencies.start_dependencies[dependency] != 0) != start) continue;
                const auto prerequisite = first_operation + dependencies.prerequisites[dependency];
                trace.dependents[first_dependency + next_entries[prerequisite]++] = dependencies.dependents[dependency];
            }
        };
        place(false);
        // The finish dependents end where the start dependents begin.
        place(true);
    }
}

ScannedRankView::ScannedRankView(const ScannedTrace& trace, std::uint32_t rank)
    : trace_(&trace), rank_(rank), first_operation_(trace.rank_first_operations[rank]),
      first_entry_(trace.rank_first_entries[rank]), node_count_(trace.get_node_count(rank)),
      dependency_count_(static_cast<std::uint32_t>(trace.rank_first_entries[rank + 1] - first_entry_)) {}

std::uint64_t ScannedRankView::get_operation(std::uint32_t node) const {
    if (node >= node_count_) throw std::out_of_range("Node index outside its rank");
    return first_operation_ + node;
}

FieldValue ScannedRankView::get_operation_value(std::uint32_t node, FieldId id) const {
    const auto operation = get_operation(node);
    switch (id) {
    case FieldId::DependencyCount: return std::uint64_t{trace_->dependency_counts[operation]};
    case FieldId::Type: return std::uint64_t{trace_->types[operation]};
    case FieldId::Peer:
        if (trace_->peers[operation] == Node::any_source) return Wildcard{};
        return std::uint64_t{trace_->peers[operation]};
    case FieldId::Size: return trace_->sizes[operation];
    case FieldId::Tag:
        if (trace_->tags[operation] == Node::any_tag) return Wildcard{};
        return std::uint64_t{trace_->tags[operation]};
    case FieldId::Cpu: return std::uint64_t{trace_->cpus[operation]};
    case FieldId::Nic: return std::uint64_t{trace_->nics[operation]};
    default: throw std::invalid_argument("Not an operation field");
    }
}

FieldValue ScannedRankView::get_custom_value(std::uint32_t node, std::size_t custom) const {
    const auto bits = trace_->custom_values[get_operation(node) * trace_->custom_types.size() + custom];
    if (trace_->custom_types.at(custom) == FieldType::SignedInteger) return static_cast<std::int64_t>(bits);
    return bits;
}

std::uint32_t ScannedRankView::get_dependent(std::uint32_t node, std::uint32_t position) const {
    if (position >= get_finish_dependent_count(node) + get_start_dependent_count(node))
        throw std::out_of_range("Dependent position outside the node's lists");
    return trace_->dependents[first_entry_ + get_first_dependent_entry(node) + position];
}

} // namespace traceschema
