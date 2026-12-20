#include "conversion/writing/TraceWriter.hpp"
#include "format/BinaryFormat.hpp"
#include "conversion/writing/RankPacking.hpp"
#include "conversion/goal_parsing/Goal.hpp"

#include <span>
#include <stdexcept>
#include <utility>

namespace traceschema {

static void write_bytes(std::ostream& output, std::span<const std::byte> bytes) {
    if (!std::in_range<std::streamsize>(bytes.size()))
        throw std::invalid_argument("Trace section is too large for stream output");
    if (!bytes.empty())
        output.write(reinterpret_cast<const char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
    if (!output) throw std::runtime_error("Failed to write trace bytes");
}

static void seek_to(std::ostream& output, std::uint64_t offset) {
    output.seekp(static_cast<std::streamoff>(offset), std::ios::beg);
    if (!output) throw std::runtime_error("Failed to seek in trace output");
}

TraceWriter::TraceWriter(std::ostream& output, RecordLayout layout,
                         std::uint32_t rank_count, std::vector<FieldValueInfo> custom_fields)
    : output_(output), rank_packer_(std::move(layout), custom_fields), rank_count_(rank_count) {
    if (output_.tellp() != std::streampos{0})
        throw std::invalid_argument("Trace output must be seekable and positioned at byte zero");
    // Placeholders for the rank table's offset and encodings; finish() writes the final values.
    const auto header = write_binary_header(rank_packer_.get_layout(), rank_count_);
    next_rank_offset_ = header.size();
    write_bytes(output_, header);
    ranks_.reserve(rank_count_);
}

void TraceWriter::write_rank(const Goal& graph) {
    write_packed_rank(rank_packer_.pack(graph), static_cast<std::uint32_t>(graph.GetNodes().size()));
}

void TraceWriter::write_packed_rank(const PackedRankData& packed, std::uint32_t node_count) {
    if (finished_ || ranks_.size() == rank_count_)
        throw std::logic_error("No more ranks expected by trace writer");
    const auto end_offset = next_rank_offset_ + packed.bytes.size();
    if (!std::in_range<std::streamoff>(end_offset))
        throw std::invalid_argument("Trace file exceeds stream capacity");
    write_bytes(output_, packed.bytes);
    ranks_.push_back({next_rank_offset_, node_count, packed.dependency_count, packed.root_count});
    next_rank_offset_ = end_offset;
}

void TraceWriter::finish() {
    if (finished_) return;
    if (ranks_.size() != rank_count_)
        throw std::logic_error("Trace writer has not received every rank");
    const auto encodings = calculate_rank_count_encodings(ranks_);
    write_bytes(output_, write_rank_table(ranks_, encodings));
    // Same length as the placeholder header.
    seek_to(output_, 0);
    write_bytes(output_, write_binary_header(rank_packer_.get_layout(), rank_count_, encodings, next_rank_offset_));
    output_.flush();
    if (!output_) throw std::runtime_error("Failed to flush trace output");
    finished_ = true;
}

} // namespace traceschema
