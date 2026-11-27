#ifndef LOGGOPSIM_TRACEWRITER_HPP
#define LOGGOPSIM_TRACEWRITER_HPP

#include "binary_writing/RankPacking.hpp"

#include <cstdint>
#include <ostream>
#include <vector>

class Goal;

namespace traceschema {

// Output must be an empty, seekable binary stream positioned at byte zero.
// The caller owns the stream and calls finish() after writing every rank in order; the rank
// table is kept in memory and written by finish().
class TraceWriter {
public:
    TraceWriter(std::ostream& output, RecordLayout layout,
                std::uint32_t rank_count, std::uint32_t node_index_bits,
                std::vector<FieldValueInfo> custom_fields = {});
    TraceWriter(const TraceWriter&) = delete;
    TraceWriter& operator=(const TraceWriter&) = delete;

    // Packs the next rank and appends it.
    void write_rank(const Goal& graph);
    // Appends the next rank, packed by a copy of get_packer(). This lets ranks be packed on
    // several threads; they must still be written one at a time, in rank order.
    void write_packed_rank(const PackedRankData& packed);
    [[nodiscard]] const RankPacker& get_packer() const { return rank_packer_; }
    void finish();

private:
    std::ostream& output_;
    RankPacker rank_packer_;
    const std::uint32_t rank_count_;
    std::uint32_t ranks_written_ = 0;
    std::uint64_t rank_table_offset_;
    std::uint64_t next_rank_offset_;
    std::vector<std::byte> rank_table_;
    bool finished_ = false;
};

} // namespace traceschema
#endif
