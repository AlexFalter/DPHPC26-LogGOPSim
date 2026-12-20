#ifndef LOGGOPSIM_TRACEWRITER_HPP
#define LOGGOPSIM_TRACEWRITER_HPP

#include "conversion/writing/RankPacking.hpp"
#include "format/BinaryFormat.hpp"

#include <cstddef>
#include <cstdint>
#include <ostream>
#include <vector>

class Goal;

namespace traceschema {

// Output must be an empty, seekable binary stream positioned at byte zero.
// The caller owns the stream and calls finish() after writing every rank in order. Rank data
// follows the header directly; finish() appends the rank table, whose encodings depend on every
// rank's counts (kept in memory until then, 20 bytes per rank), and rewrites the header with
// them. Ranks can be packed elsewhere (e.g. on several threads, with one RankPacker each) and
// written packed.
class TraceWriter {
public:
    TraceWriter(std::ostream& output, RecordLayout layout,
                std::uint32_t rank_count, std::vector<FieldValueInfo> custom_fields = {});
    TraceWriter(const TraceWriter&) = delete;
    TraceWriter& operator=(const TraceWriter&) = delete;

    void write_rank(const Goal& graph);
    // A rank packed with this writer's layout.
    void write_packed_rank(const PackedRankData& packed, std::uint32_t node_count);
    void finish();

private:
    std::ostream& output_;
    RankPacker rank_packer_;
    const std::uint32_t rank_count_;
    std::uint64_t next_rank_offset_;
    std::vector<RankTableEntry> ranks_;
    bool finished_ = false;
};

} // namespace traceschema
#endif
