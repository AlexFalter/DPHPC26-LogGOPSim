#include "reading/TraceFileView.hpp"
#include "format/BinaryIO.hpp"

#include <stdexcept>

namespace traceschema {

TraceFileView::TraceFileView(std::span<std::byte> file)
    : header_(read_binary_header(file)), record_size_bytes_(header_.layout.get_record_size_bytes()),
      file_end_(file.data() + file.size()) {
    const auto entries = traceschema::read_rank_table(file, header_);
    ranks_.reserve(entries.size());
    for (const auto& entry : entries) ranks_.push_back(get_rank_sections(file, entry));
}

TraceFileView::RankSections TraceFileView::get_rank_sections(std::span<std::byte> file,
                                                             const RankTableEntry& entry) const {
    if (entry.root_count > entry.node_count) throw std::invalid_argument("Rank has more roots than nodes");
    const auto index_bits = get_node_index_bits(header_, entry.node_count);
    if (index_bits < calculate_node_index_bits(entry.node_count)) // only a version 3 width can be too narrow
        throw std::invalid_argument("Node index width cannot represent this rank");
    // read_rank_table has checked that the rank's data lies in the file.
    auto remaining = file.subspan(entry.data_offset_bytes);
    const auto nodes = take_next_bytes(remaining, std::uint64_t{entry.node_count} * record_size_bytes_);
    const auto dependencies =
        take_next_bytes(remaining, bit_packing::calculate_index_array_size_bytes(entry.dependency_count, index_bits));
    const auto roots =
        take_next_bytes(remaining, bit_packing::calculate_index_array_size_bytes(entry.root_count, index_bits));
    return {entry, index_bits, nodes, dependencies, roots};
}

std::span<std::byte> TraceFileView::get_node_record_bytes(std::uint32_t rank, std::uint32_t index) const {
    const auto& sections = ranks_.at(rank);
    if (index >= sections.entry.node_count) throw std::invalid_argument("Node index outside rank");
    return sections.nodes.subspan(std::uint64_t{index} * record_size_bytes_, record_size_bytes_);
}

void TraceFileView::validate_dependency_indices() {
    if (dependency_indices_validated_) return;
    for (const auto& rank : ranks_)
        DependencyListView::from_bit_packed(rank.dependencies, 0, rank.entry.dependency_count, rank.index_bits)
            .validate(rank.entry.node_count);
    dependency_indices_validated_ = true;
}

DependencyListView TraceFileView::get_dependents(
    std::uint32_t rank_index, std::uint64_t begin, std::uint64_t count) const {
    if (!dependency_indices_validated_)
        throw std::logic_error("Call validate_dependency_indices before reading dependency lists");
    const auto& rank = ranks_.at(rank_index);
    if (begin > rank.entry.dependency_count || count > rank.entry.dependency_count - begin)
        throw std::invalid_argument("Dependency list exceeds rank appendix");
    return DependencyListView::from_bit_packed(rank.dependencies, static_cast<std::uint32_t>(begin),
                                          static_cast<std::uint32_t>(count), rank.index_bits);
}

std::uint32_t TraceFileView::get_node_count(std::uint32_t rank) const { return ranks_.at(rank).entry.node_count; }
std::uint64_t TraceFileView::get_total_node_count() const {
    std::uint64_t total = 0;
    for (const auto& rank : ranks_) total += rank.entry.node_count;
    return total;
}
std::uint32_t TraceFileView::get_root_count(std::uint32_t rank) const { return ranks_.at(rank).entry.root_count; }
std::uint32_t TraceFileView::read_root(std::uint32_t rank, std::uint32_t index) const {
    const auto& sections = ranks_.at(rank);
    if (index >= sections.entry.root_count) throw std::invalid_argument("Root position out of bounds");
    const auto root = bit_packing::read_bits(sections.roots, std::uint64_t{index} * sections.index_bits,
                                            sections.index_bits);
    if (root >= sections.entry.node_count) throw std::invalid_argument("Root points outside rank");
    return static_cast<std::uint32_t>(root);
}

} // namespace traceschema
