#include "conversion/goal_scan/ScanInput.hpp"

#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#include <limits>
#include <utility>
#include <variant>

namespace traceschema::goal_scan {

MappedText::MappedText(const std::string& path) {
    const int file = open(path.c_str(), O_RDONLY);
    if (file < 0) throw std::runtime_error("cannot open the input");
    struct stat status {};
    if (fstat(file, &status) != 0 || !S_ISREG(status.st_mode) || status.st_size == 0) {
        close(file);
        throw std::runtime_error("the input is not a non-empty regular file");
    }
    size_ = static_cast<std::size_t>(status.st_size);
    const auto page = static_cast<std::size_t>(getpagesize());
    mapped_bytes_ = (size_ + page - 1) / page * page;
    void* memory = mmap(nullptr, mapped_bytes_, PROT_READ, MAP_PRIVATE, file, 0);
    close(file);
    if (memory == MAP_FAILED) throw std::runtime_error("cannot map the input");
    data_ = static_cast<char*>(memory);
}

MappedText::~MappedText() {
    munmap(data_, mapped_bytes_);
}

CustomFieldNames set_custom_fields(std::span<const FieldValueInfo> custom_fields, ScanParameters& parameters) {
    if (custom_fields.size() > SCAN_MAX_CUSTOM_FIELDS)
        throw std::runtime_error("the scan reads at most " + std::to_string(SCAN_MAX_CUSTOM_FIELDS) + " custom fields");
    parameters.custom_count = static_cast<std::uint32_t>(custom_fields.size());
    CustomFieldNames names;
    for (std::size_t field = 0; field < custom_fields.size(); ++field) {
        const auto& name = std::get<std::string>(custom_fields[field].field);
        names.ranges.insert(names.ranges.end(), {static_cast<std::uint32_t>(names.names.size()),
                                                 static_cast<std::uint32_t>(name.size())});
        names.names += name;
        if (custom_fields[field].type == FieldType::SignedInteger)
            (field < 32 ? parameters.custom_signed_mask_low : parameters.custom_signed_mask_high) |=
                std::uint32_t{1} << (field % 32);
    }
    return names;
}

std::vector<FieldType> get_custom_types(std::span<const FieldValueInfo> custom_fields) {
    std::vector<FieldType> types;
    for (const auto& field : custom_fields) types.push_back(field.type);
    return types;
}

std::uint64_t count_lines(ScanDevice& device, std::string_view text, ScanParameters& parameters,
                          PageArray<std::uint32_t>& first_lines) {
    const auto chunk_count = (text.size() + chunk_size - 1) / chunk_size;
    if (chunk_count > std::numeric_limits<std::uint32_t>::max()) throw TooLarge("the input is too large");
    parameters.text_size = text.size();
    parameters.chunk_size = chunk_size;
    parameters.chunk_count = static_cast<std::uint32_t>(chunk_count);
    first_lines = PageArray<std::uint32_t>(chunk_count);
    device.count_line_ends(parameters, host_array(first_lines));
    std::uint64_t line_ends_before = 0;
    for (auto& first_line : first_lines)
        line_ends_before += std::exchange(first_line, static_cast<std::uint32_t>(line_ends_before));
    // The parser ends the input with a line end if it lacks one.
    return line_ends_before + (text.back() != '\n');
}

std::string describe_megabytes(std::uint64_t bytes) {
    return std::to_string((bytes + 999'999) / 1'000'000) + " MB";
}

std::string describe_line(std::uint64_t line) {
    return "the scan does not read line " + std::to_string(line + 1) + " of the input";
}

} // namespace traceschema::goal_scan
