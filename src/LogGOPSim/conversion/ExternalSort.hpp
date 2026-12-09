#ifndef LOGGOPSIM_EXTERNALSORT_HPP
#define LOGGOPSIM_EXTERNALSORT_HPP

#include "conversion/PageArray.hpp"
#include "conversion/TemporaryFile.hpp"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <memory>
#include <span>
#include <type_traits>
#include <utility>
#include <vector>

namespace traceschema {

// The records an ExternalSorter gives back, smallest first: a merge of its sorted runs.
template<class Record>
class SortedRecords {
public:
    SortedRecords() = default;
    SortedRecords(std::vector<Record> in_memory, PageArray<Record> mapping,
                  std::span<const std::span<const Record>> runs)
        : in_memory_(std::move(in_memory)), mapping_(std::move(mapping)) {
        for (const auto run : runs)
            if (!run.empty()) cursors_.push_back({run.data(), run.data() + run.size()});
        std::ranges::make_heap(cursors_, comes_later);
    }

    // The next record, or nullptr after the last; valid until this object is destroyed.
    [[nodiscard]] const Record* next() {
        if (cursors_.empty()) return nullptr;
        std::ranges::pop_heap(cursors_, comes_later);
        auto& cursor = cursors_.back();
        const Record* record = cursor.next++;
        if (cursor.next == cursor.end) cursors_.pop_back();
        else std::ranges::push_heap(cursors_, comes_later);
        return record;
    }

private:
    struct Cursor {
        const Record* next;
        const Record* end;
    };
    // The heap keeps the cursor with the smallest next record on top.
    static bool comes_later(const Cursor& a, const Cursor& b) { return *b.next < *a.next; }

    std::vector<Record> in_memory_;
    PageArray<Record> mapping_; // The runs on disk.
    std::vector<Cursor> cursors_;
};

// Sorts records, ordered by their operator<, that need not fit in memory. Pushed records are
// collected in a buffer of at most memory_bytes; when it is full, threads sort it in parts, each of
// which is written to a temporary file as one sorted run. Sorting then sorts what is left in the
// buffer and merges all runs. Records that fit in the buffer are never written. Records that
// compare equal come back in no particular order.
template<class Record>
class ExternalSorter {
    static_assert(std::is_trivially_copyable_v<Record>, "runs store records as bytes");

public:
    ExternalSorter(std::filesystem::path directory, std::uint64_t memory_bytes, int threads)
        : directory_(std::move(directory)),
          capacity_(static_cast<std::size_t>(std::max<std::uint64_t>(memory_bytes / sizeof(Record), 1))),
          threads_(std::max(threads, 1)) {}

    void push(const Record& record) {
        if (buffer_.size() == capacity_) write_run();
        reserve();
        buffer_.push_back(record);
    }
    void push(std::span<const Record> records) {
        reserve();
        while (!records.empty()) {
            if (buffer_.size() == capacity_) write_run();
            const auto taken = std::min(records.size(), capacity_ - buffer_.size());
            buffer_.insert(buffer_.end(), records.begin(), records.begin() + static_cast<std::ptrdiff_t>(taken));
            records = records.subspan(taken);
        }
    }
    [[nodiscard]] std::uint64_t get_size() const { return written_ + buffer_.size(); }
    // Whether some records went to the temporary file.
    [[nodiscard]] bool has_written() const { return written_ > 0; }

    // All pushed records in order. Call once, after the last push.
    [[nodiscard]] SortedRecords<Record> sort() {
        const auto parts = sort_buffer();
        if (!file_) {
            std::vector<std::span<const Record>> runs;
            for (const auto [first, last] : parts) runs.emplace_back(buffer_.data() + first, last - first);
            return SortedRecords<Record>(std::move(buffer_), {}, runs);
        }
        write_parts(parts);
        buffer_ = {};
        auto mapping = PageArray<Record>::map(*file_);
        madvise(mapping.data(), mapping.get_capacity_bytes(), MADV_SEQUENTIAL);
        const auto* records = mapping.data();
        std::vector<std::span<const Record>> runs;
        for (const auto [first, count] : runs_) runs.emplace_back(records + first, count);
        file_.reset(); // The mapping keeps the data.
        return SortedRecords<Record>({}, std::move(mapping), runs);
    }

private:
    std::filesystem::path directory_;
    std::size_t capacity_;
    int threads_;
    std::vector<Record> buffer_;
    std::unique_ptr<TemporaryFile> file_;
    std::vector<std::pair<std::uint64_t, std::uint64_t>> runs_; // First record and count, in the file.
    std::uint64_t written_ = 0;

    // Sorts the buffer in one part per thread; returns each part's first and last index.
    std::vector<std::pair<std::size_t, std::size_t>> sort_buffer() {
        const auto count = buffer_.size();
        const auto part_count = static_cast<std::size_t>(count < 4096 ? 1 : threads_);
        std::vector<std::pair<std::size_t, std::size_t>> parts;
        for (std::size_t part = 0; part < part_count; ++part)
            parts.emplace_back(count * part / part_count, count * (part + 1) / part_count);
#pragma omp parallel for schedule(static, 1) num_threads(threads_)
        for (std::size_t part = 0; part < part_count; ++part)
            std::sort(buffer_.begin() + static_cast<std::ptrdiff_t>(parts[part].first),
                      buffer_.begin() + static_cast<std::ptrdiff_t>(parts[part].second));
        return parts;
    }

    void write_parts(std::span<const std::pair<std::size_t, std::size_t>> parts) {
        if (!file_) file_ = std::make_unique<TemporaryFile>(directory_);
        for (const auto [first, last] : parts) {
            if (first == last) continue;
            const auto bytes = std::as_bytes(std::span(buffer_).subspan(first, last - first));
            const auto offset = file_->append(bytes);
            runs_.emplace_back(offset / sizeof(Record), last - first);
        }
        written_ += buffer_.size();
        buffer_.clear();
    }

    void write_run() { write_parts(sort_buffer()); }
    // The whole buffer at once, so that it never grows beyond memory_bytes. Pages that no record
    // reaches are never touched, so a small sort takes little memory.
    void reserve() {
        if (buffer_.capacity() < capacity_) buffer_.reserve(capacity_);
    }
};

} // namespace traceschema
#endif
