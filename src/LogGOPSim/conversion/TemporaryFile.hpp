#ifndef LOGGOPSIM_TEMPORARYFILE_HPP
#define LOGGOPSIM_TEMPORARYFILE_HPP

#include <atomic>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <span>
#include <string_view>

namespace traceschema {

// A file that the converter keeps data in while it runs, in a directory of the user's choice.
// It is unlinked as soon as it is created, so no other process sees it, and it disappears once
// closed and unmapped, also after a crash. Errors name the directory, so that the user can pick
// another (txt2bin --temporary-directory).
class TemporaryFile {
public:
    // Throws std::runtime_error if the file cannot be created.
    explicit TemporaryFile(const std::filesystem::path& directory);
    ~TemporaryFile();
    TemporaryFile(const TemporaryFile&) = delete;
    TemporaryFile& operator=(const TemporaryFile&) = delete;

    // Appends bytes and returns where they start. Concurrent appends reserve their ranges in the
    // order they arrive and write them independently. Throws std::runtime_error if writing fails,
    // for example because the disk is full.
    std::uint64_t append(std::span<const std::byte> bytes);
    [[nodiscard]] std::uint64_t get_size() const { return size_.load(); }
    [[nodiscard]] int get_descriptor() const { return file_; }
    [[nodiscard]] const std::filesystem::path& get_directory() const { return directory_; }
    // Throws std::runtime_error with the reason in errno, naming the action and the directory.
    [[noreturn]] void fail(std::string_view action) const;

private:
    int file_ = -1;
    std::filesystem::path directory_;
    std::atomic<std::uint64_t> size_{0};
};

} // namespace traceschema
#endif
