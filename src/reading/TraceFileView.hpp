#ifndef LOGGOPSIM_TRACEFILEVIEW_HPP
#define LOGGOPSIM_TRACEFILEVIEW_HPP

#include "format/BinaryFormat.hpp"
#include "reading/DependencyListView.hpp"

#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace traceschema {

// Borrows a writable mapped file. Record/array views refer directly to that mapping.
class TraceFileView {
public:
    explicit TraceFileView(std::span<std::byte> file);

    [[nodiscard]] const RecordLayout& get_layout() const { return header_.layout; }
    [[nodiscard]] std::uint32_t get_rank_count() const { return header_.rank_count; }
    [[nodiscard]] std::uint32_t get_node_count(std::uint32_t rank) const;
    // Nodes of all ranks: how many records a run decodes, as each node is decoded once.
    [[nodiscard]] std::uint64_t get_total_node_count() const;
    [[nodiscard]] std::uint32_t get_root_count(std::uint32_t rank) const;
    [[nodiscard]] std::uint32_t read_root(std::uint32_t rank, std::uint32_t index) const;
    [[nodiscard]] std::span<std::byte> get_node_record_bytes(std::uint32_t rank, std::uint32_t index) const;
    // Asks the CPU to start loading the node's record; does nothing for a node outside the file.
    void prefetch_node(std::uint32_t rank, std::uint32_t index) const {
        if (rank >= ranks_.size() || index >= ranks_[rank].entry.node_count) return;
        __builtin_prefetch(ranks_[rank].nodes.data() + std::size_t{index} * record_size_bytes_);
    }
    // Mapped bytes from the start of a record to the end of the file; fast decoders may read
    // past the record itself.
    [[nodiscard]] std::size_t get_readable_bytes(std::span<const std::byte> record) const {
        return static_cast<std::size_t>(file_end_ - record.data());
    }
    // Graph setup checks every appendix index once. Dependency storage must
    // remain unchanged afterwards; counter updates touch only node records.
    void validate_dependency_indices();
    // A slice of the rank's dependency list; entries are decoded when iterated. The whole list
    // is checked once by validate_dependency_indices, which must be called first.
    [[nodiscard]] DependencyListView get_dependents(
        std::uint32_t rank, std::uint64_t begin, std::uint64_t count) const;

private:
    struct RankSections {
        RankTableEntry entry;
        std::uint32_t index_bits; // width of the rank's dependency and root entries
        std::span<std::byte> nodes;
        std::span<std::byte> dependencies;
        std::span<std::byte> roots;
    };

    BinaryHeader header_;
    std::size_t record_size_bytes_; // fixed by the layout; computed once
    std::vector<RankSections> ranks_;
    const std::byte* file_end_;
    bool dependency_indices_validated_ = false;

    // Splits each rank's data, located and bounds-checked by read_rank_table, into its node
    // records, dependency list and roots.
    [[nodiscard]] RankSections get_rank_sections(std::span<std::byte> file, const RankTableEntry& entry) const;
};

} // namespace traceschema
#endif
