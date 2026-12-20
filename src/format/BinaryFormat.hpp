#ifndef LOGGOPSIM_BINARYFORMAT_HPP
#define LOGGOPSIM_BINARYFORMAT_HPP

#include "format/RecordLayout.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <span>
#include <vector>

namespace traceschema {

inline constexpr std::uint64_t legacy_format_magic = 4223;
inline constexpr std::uint64_t invalid_schedule_magic = 2342;

[[nodiscard]] bool has_binary_header_magic(std::span<const std::byte> bytes);

// One count of a version 4 rank table: each rank stores its count minus the smallest of all
// ranks, in as many bits as the largest difference needs (none when all ranks agree).
struct RankCountEncoding {
    std::uint32_t minimum = 0;
    std::uint8_t bits = 0;

    bool operator==(const RankCountEncoding&) const = default;
};

struct RankCountEncodings {
    RankCountEncoding node_count;
    RankCountEncoding dependency_count;
    RankCountEncoding root_count;

    [[nodiscard]] std::uint32_t get_entry_bits() const {
        return std::uint32_t{node_count.bits} + dependency_count.bits + root_count.bits;
    }
    bool operator==(const RankCountEncodings&) const = default;
};

struct BinaryHeader {
    RecordLayout layout;
    std::uint64_t header_size_bytes; // Start of the data following this header.
    std::uint32_t rank_count;
    std::uint64_t rank_table_offset_bytes; // Absolute file offset.
    // Version 4: the rank table holds only each rank's counts, packed with these encodings, and
    // follows the rank data, which starts right after the header; read_rank_table derives the
    // offsets. nullopt for versions 2 and 3, whose table directly follows the header and holds
    // each rank's offset and 32-bit counts.
    std::optional<RankCountEncodings> rank_count_encodings;
    // Versions 2 and 3 store one index width for all ranks; see get_node_index_bits.
    std::uint32_t legacy_node_index_bits = 0;
};

// Bits per entry of a rank's dependency and root arrays. Version 4 uses the fewest bits that
// can index the rank's nodes; versions 2 and 3 store one width for all ranks.
[[nodiscard]] std::uint32_t get_node_index_bits(const BinaryHeader& header, std::uint32_t node_count);
[[nodiscard]] std::uint32_t calculate_node_index_bits(std::uint64_t node_count);

// Writes a version 4 header. The writer knows the rank table's offset and encodings only after
// the ranks, so it writes the header once with placeholders and again with the final values;
// both have the same length. Without an offset, the table directly follows the header.
[[nodiscard]] std::vector<std::byte> write_binary_header(
    const RecordLayout& layout, std::uint32_t rank_count = 0, const RankCountEncodings& rank_counts = {},
    std::optional<std::uint64_t> rank_table_offset = std::nullopt);
// Accepts a header or a whole file; validates the header and leaves following data alone.
[[nodiscard]] BinaryHeader read_binary_header(std::span<const std::byte> bytes);

struct RankTableEntry {
    std::uint64_t data_offset_bytes; // Absolute file offset of this rank's first node record.
    std::uint32_t node_count;
    std::uint32_t dependency_count;
    std::uint32_t root_count;

    bool operator==(const RankTableEntry&) const = default;
};

// Version 4 rank table: the encodings the ranks' counts need, and the table they produce,
// padded to a whole byte. Data offsets are not stored.
[[nodiscard]] RankCountEncodings calculate_rank_count_encodings(std::span<const RankTableEntry> ranks);
[[nodiscard]] std::uint64_t calculate_rank_table_size_bytes(std::uint32_t rank_count,
                                                           const RankCountEncodings& encodings);
[[nodiscard]] std::vector<std::byte> write_rank_table(std::span<const RankTableEntry> ranks,
                                                      const RankCountEncodings& encodings);

// Every rank's offset and counts, for any version. Version 4 offsets are the sums of the
// previous ranks' data sizes, which must end exactly where the rank table begins, and the table
// must end the file. Version 3 offsets are stored; each rank's data must follow the table and
// the previous rank's data. Either way, each rank's data lies in the file. The counts' meaning
// (roots at most nodes, indices within the rank) is checked by TraceFileView.
[[nodiscard]] std::vector<RankTableEntry> read_rank_table(std::span<const std::byte> file,
                                                          const BinaryHeader& header);

// Version 3 entries: a 64-bit offset and three 32-bit counts, 20 bytes. Still read; written
// only to test that path.
inline constexpr std::size_t rank_table_entry_size_bytes =
    sizeof(RankTableEntry::data_offset_bytes)
    + sizeof(RankTableEntry::node_count)
    + sizeof(RankTableEntry::dependency_count)
    + sizeof(RankTableEntry::root_count);

[[nodiscard]] std::array<std::byte, rank_table_entry_size_bytes> write_rank_table_entry(
    const RankTableEntry& entry);
[[nodiscard]] RankTableEntry read_rank_table_entry(std::span<const std::byte> entry_bytes);
// A version 3 header, which its table of version 3 entries directly follows.
[[nodiscard]] std::vector<std::byte> write_version3_binary_header(
    const RecordLayout& layout, std::uint32_t rank_count = 0, std::uint32_t node_index_bits = 1);

} // namespace traceschema
#endif
