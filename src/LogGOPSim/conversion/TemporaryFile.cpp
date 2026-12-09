#include "conversion/TemporaryFile.hpp"

#include <fcntl.h>
#include <sys/mman.h>
#include <unistd.h>

#include <cerrno>
#include <cstring>
#include <stdexcept>
#include <string>
#include <utility>

namespace traceschema {

TemporaryFile::TemporaryFile(const std::filesystem::path& directory) : directory_(directory) {
    auto pattern = (directory_ / "txt2bin-XXXXXX").string();
    file_ = mkstemp(pattern.data());
    if (file_ < 0) fail("Cannot create");
    // Unlinked right away, so that the file disappears with its descriptor and mappings.
    std::filesystem::remove(pattern);
}

TemporaryFile::~TemporaryFile() {
    if (file_ >= 0) close(file_);
}

std::uint64_t TemporaryFile::append(std::span<const std::byte> bytes) {
    const auto offset = size_.fetch_add(bytes.size());
    for (std::size_t written = 0; written < bytes.size();) {
        const auto result = pwrite(file_, bytes.data() + written, bytes.size() - written,
                                   static_cast<off_t>(offset + written));
        if (result < 0) {
            if (errno == EINTR) continue;
            fail("Cannot write");
        }
        written += static_cast<std::size_t>(result);
    }
    return offset;
}

void TemporaryFile::fail(std::string_view action) const {
    const std::string reason = std::strerror(errno);
    throw std::runtime_error(std::string(action) + " a temporary file in " + directory_.string() + ": " + reason);
}

FileMapping::FileMapping(const TemporaryFile& file) : size_(static_cast<std::size_t>(file.get_size())) {
    if (size_ == 0) return;
    void* mapping = mmap(nullptr, size_, PROT_READ, MAP_PRIVATE, file.get_descriptor(), 0);
    if (mapping == MAP_FAILED) file.fail("Cannot map");
    data_ = static_cast<const std::byte*>(mapping);
}

FileMapping::~FileMapping() {
    if (data_) munmap(const_cast<std::byte*>(data_), size_);
}

FileMapping::FileMapping(FileMapping&& other) noexcept
    : data_(std::exchange(other.data_, nullptr)), size_(std::exchange(other.size_, 0)) {}

FileMapping& FileMapping::operator=(FileMapping&& other) noexcept {
    std::swap(data_, other.data_);
    std::swap(size_, other.size_);
    return *this;
}

} // namespace traceschema
