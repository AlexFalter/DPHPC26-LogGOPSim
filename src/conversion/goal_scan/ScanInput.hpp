#ifndef LOGGOPSIM_SCANINPUT_HPP
#define LOGGOPSIM_SCANINPUT_HPP

// What the scan in memory (GoalScan.cpp) and the scan to disk (DiskScan.cpp) share: the input,
// the custom fields, the line count and the messages.
#include "conversion/PageArray.hpp"
#include "conversion/goal_scan/ScanDevice.hpp"
#include "trace_format/FieldTypes.hpp"
#include "trace_format/RecordLayout.hpp"

#include <cstdint>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace traceschema::goal_scan {

// The input file, mapped read-only in whole pages, so that the CPU or a GPU sharing memory with
// the host reads it in place. Throws std::runtime_error if it cannot be mapped.
class MappedText {
public:
    explicit MappedText(const std::string& path);
    ~MappedText();
    MappedText(const MappedText&) = delete;
    MappedText& operator=(const MappedText&) = delete;

    [[nodiscard]] std::string_view get_text() const { return {data_, size_}; }
    [[nodiscard]] HostArray get_array() const { return {data_, size_, mapped_bytes_}; }

private:
    char* data_ = nullptr;
    std::size_t size_ = 0, mapped_bytes_ = 0;
};

template<class T>
HostArray host_array(const PageArray<T>& array) {
    return {array.data(), array.size() * sizeof(T), array.get_capacity_bytes()};
}

// An input too large for a scan.
class TooLarge : public std::runtime_error {
public:
    using std::runtime_error::runtime_error;
};

// The custom fields as a device loads them: their names back to back, with each one's offset and
// length in ranges.
struct CustomFieldNames {
    std::string names;
    std::vector<std::uint32_t> ranges;
};

// Sets the custom fields' count and signedness in parameters and returns their names. Throws
// std::runtime_error if there are more than the scan reads.
[[nodiscard]] CustomFieldNames set_custom_fields(std::span<const FieldValueInfo> custom_fields,
                                                 ScanParameters& parameters);
[[nodiscard]] std::vector<FieldType> get_custom_types(std::span<const FieldValueInfo> custom_fields);

// The bytes of text one thread searches for line ends.
constexpr std::uint64_t chunk_size = 4096;
static_assert(chunk_size % 8 == 0, "the line ends are searched 8 bytes at a time");

// The lines of text, loaded on device: sets the chunks in parameters and returns the lines ending
// before each chunk in first_lines, and the line count, with a last line that lacks its end.
// Throws TooLarge if text has too many chunks.
[[nodiscard]] std::uint64_t count_lines(ScanDevice& device, std::string_view text, ScanParameters& parameters,
                                        PageArray<std::uint32_t>& first_lines);

[[nodiscard]] std::string describe_megabytes(std::uint64_t bytes);
// That the scan does not read the line (counted from 0).
[[nodiscard]] std::string describe_line(std::uint64_t line);

} // namespace traceschema::goal_scan
#endif
