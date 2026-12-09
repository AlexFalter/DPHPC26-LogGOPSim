#ifndef LOGGOPSIM_RANKSPOOL_HPP
#define LOGGOPSIM_RANKSPOOL_HPP

#include "trace_format/FieldTypes.hpp"
#include "trace_format/RecordLayout.hpp"

#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <mutex>
#include <optional>
#include <span>
#include <vector>

class Goal;

namespace traceschema {

class SpooledRankView;

// Parsed ranks kept in a temporary file, so that later conversion passes read them instead of
// parsing the GOAL text again. Each rank is stored offset-encoded over its own value ranges: a few
// varints (its counts, then per field the smallest value and the extent), followed by the nodes'
// codes bit-packed at the widths these extents need and the dependency lists. A rank never needs
// wider fields than in an offset-encoded output, so the file is at most about that large.
//
// Storing and loading a rank cost no system call each, which matters for traces of many small
// ranks: every thread collects its ranks in a buffer that is written in large blocks, and once
// written, the file is mapped into memory, so a loaded rank refers to the mapping. The file is
// unlinked as soon as it is created, so it disappears when the spool is destroyed, also after a
// crash.
class RankSpool {
public:
    // custom_fields: the declarations, in order. append is called on threads 0..threads - 1, each
    // of which writes its ranks once they fill write_block_bytes.
    RankSpool(const std::filesystem::path& directory, std::span<const FieldValueInfo> custom_fields, int threads,
              std::size_t write_block_bytes = std::size_t{1} << 20);
    ~RankSpool();
    RankSpool(const RankSpool&) = delete;
    RankSpool& operator=(const RankSpool&) = delete;

    // Stores a parsed rank. Concurrent calls must pass different threads.
    void append(const Goal& graph, int thread);
    // Writes the ranks still buffered and maps the file. Call once, after the last append and
    // before the first load.
    void finish_writing();
    // A stored rank, valid as long as the spool. Thread-safe.
    [[nodiscard]] SpooledRankView load(std::uint32_t rank) const;
    [[nodiscard]] std::uint64_t get_size_bytes() const { return size_bytes_.load(); }

private:
    struct Extent {
        std::uint64_t offset;
        std::uint64_t size;
    };
    // Ranks stored by one thread and not yet written; extent offsets are relative to bytes.
    struct alignas(64) ThreadBuffer {
        std::vector<std::byte> bytes;
        std::vector<std::pair<std::uint32_t, Extent>> ranks;
    };
    int file_ = -1;
    std::filesystem::path directory_;
    std::vector<FieldType> custom_types_;
    std::size_t write_block_bytes_;
    std::vector<ThreadBuffer> buffers_;
    std::atomic<std::uint64_t> size_bytes_{0};
    std::mutex extents_mutex_;
    std::vector<std::optional<Extent>> extents_; // By rank.
    bool finished_ = false;
    const std::byte* mapping_ = nullptr;

    void write(ThreadBuffer& buffer);
};

// A spooled rank as a RankView. It refers to the spool's mapped file.
class SpooledRankView {
public:
    // stored: what RankSpool::append stored for the rank, with custom_count custom fields.
    SpooledRankView(std::span<const std::byte> stored, std::size_t custom_count);

    [[nodiscard]] std::uint32_t get_node_count() const { return node_count_; }
    [[nodiscard]] std::uint32_t get_dependency_count() const { return dependency_count_; }
    [[nodiscard]] std::uint32_t get_root_count() const { return root_count_; }
    [[nodiscard]] FieldValue get_operation_value(std::uint32_t node, FieldId id) const {
        return decode(get_standard_field(id), node);
    }
    [[nodiscard]] FieldValue get_custom_value(std::uint32_t node, std::size_t custom) const {
        return decode(fields_.at(stored_standard_fields.size() + custom), node);
    }
    [[nodiscard]] std::uint32_t get_finish_dependent_count(std::uint32_t node) const {
        return static_cast<std::uint32_t>(decode_unsigned(get_standard_field(FieldId::FinishDependentsCount), node));
    }
    [[nodiscard]] std::uint32_t get_start_dependent_count(std::uint32_t node) const {
        return static_cast<std::uint32_t>(decode_unsigned(get_standard_field(FieldId::StartDependentsCount), node));
    }
    [[nodiscard]] std::uint32_t get_dependent(std::uint32_t node, std::uint32_t position) const;

    // The standard fields a spooled rank stores, in storage order: all but the start dependents'
    // list index, which follows from the finish dependents'.
    static constexpr std::array stored_standard_fields{
        FieldId::DependencyCount, FieldId::Type, FieldId::Peer, FieldId::Size, FieldId::Tag, FieldId::Cpu,
        FieldId::Nic, FieldId::FinishDependentsCount, FieldId::FinishDependentsIndex, FieldId::StartDependentsCount};

    // How one field is stored: code = value - minimum, or wildcard_code for a wildcard.
    struct StoredField {
        std::uint64_t minimum = 0;
        std::uint64_t wildcard_code = 0;
        std::uint32_t bit_offset = 0, bit_width = 0;
        bool is_signed = false, has_wildcard = false;
    };

private:
    std::span<const std::byte> records_, dependencies_;
    std::vector<StoredField> fields_; // stored_standard_fields, then the custom fields.
    std::uint32_t node_count_ = 0, dependency_count_ = 0, root_count_ = 0, node_index_bits_ = 0;
    std::uint64_t record_bits_ = 0;

    [[nodiscard]] const StoredField& get_standard_field(FieldId id) const;
    [[nodiscard]] FieldValue decode(const StoredField& field, std::uint32_t node) const;
    [[nodiscard]] std::uint64_t decode_unsigned(const StoredField& field, std::uint32_t node) const;
};

} // namespace traceschema
#endif
