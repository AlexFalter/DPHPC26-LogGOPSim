#include "conversion/TemporaryFile.hpp"

#include <fcntl.h>
#include <unistd.h>

#include <cerrno>
#include <cstring>
#include <stdexcept>
#include <string>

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

} // namespace traceschema
