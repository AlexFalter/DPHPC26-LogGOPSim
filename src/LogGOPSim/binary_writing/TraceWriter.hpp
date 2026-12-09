#ifndef LOGGOPSIM_TRACEWRITER_HPP
#define LOGGOPSIM_TRACEWRITER_HPP

#include "binary_writing/RankPacking.hpp"

#include <cstddef>
#include <cstdint>
#include <ostream>
#include <vector>

class Goal;

namespace traceschema {

// Output must be an empty, seekable binary stream positioned at byte zero.
// The caller owns the stream and calls finish() after writing every rank in order; finish()
// fills in the rank table, which is kept in memory until then (20 bytes per rank). Ranks can be
// packed elsewhere (e.g. on several threads, with one RankPacker each) and written packed.
class TraceWriter {
public:
    TraceWriter(std::ostream& output, RecordLayout layout,
                std::uint32_t rank_count, std::uint32_t node_index_bits,
                std::vector<FieldValueInfo> custom_fields = {});
    TraceWriter(const TraceWriter&) = delete;
    TraceWriter& operator=(const TraceWriter&) = delete;

    void write_rank(const Goal& graph);
    // A rank packed with this writer's layout and node index width.
    void write_packed_rank(const PackedRankData& packed, std::uint32_t node_count);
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
