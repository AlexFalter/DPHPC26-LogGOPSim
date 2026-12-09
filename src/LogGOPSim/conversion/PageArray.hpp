#ifndef LOGGOPSIM_PAGEARRAY_HPP
#define LOGGOPSIM_PAGEARRAY_HPP

#include "conversion/TemporaryFile.hpp"

#include <sys/mman.h>
#include <unistd.h>

#include <algorithm>
#include <cstddef>
#include <new>
#include <type_traits>
#include <utility>

namespace traceschema {

// An array in page-aligned memory of its own, which the CPU, or a GPU that shares memory with the
// host, uses without a copy: zero-filled memory, or a temporary file mapped into memory. A mapped
// file is read from the disk as its pages are used, and the system may drop them again, so the
// array need not fit in memory; writes stay private to the mapping.
template<class T>
class PageArray {
    static_assert(std::is_trivially_copyable_v<T>, "a mapped file holds the elements as bytes");

public:
    PageArray() = default;
    // Throws std::bad_alloc if the memory cannot be mapped.
    explicit PageArray(std::size_t size) : size_(size) {
        capacity_bytes_ = get_whole_pages(size * sizeof(T));
        void* memory = mmap(nullptr, capacity_bytes_, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
        if (memory == MAP_FAILED) throw std::bad_alloc();
        data_ = static_cast<T*>(memory);
    }
    // The elements written to file so far, mapped; valid after the file is closed. Throws
    // std::runtime_error if the file cannot be mapped.
    [[nodiscard]] static PageArray map(const TemporaryFile& file) {
        const auto size = static_cast<std::size_t>(file.get_size() / sizeof(T));
        if (size == 0) return PageArray(0);
        PageArray array;
        array.size_ = size;
        array.capacity_bytes_ = get_whole_pages(size * sizeof(T));
        void* memory = mmap(nullptr, array.capacity_bytes_, PROT_READ | PROT_WRITE, MAP_PRIVATE,
                            file.get_descriptor(), 0);
        if (memory == MAP_FAILED) file.fail("Cannot map");
        array.data_ = static_cast<T*>(memory);
        return array;
    }
    ~PageArray() {
        if (data_) munmap(data_, capacity_bytes_);
    }
    PageArray(PageArray&& other) noexcept
        : data_(std::exchange(other.data_, nullptr)), size_(std::exchange(other.size_, 0)),
          capacity_bytes_(std::exchange(other.capacity_bytes_, 0)) {}
    PageArray& operator=(PageArray&& other) noexcept {
        std::swap(data_, other.data_);
        std::swap(size_, other.size_);
        std::swap(capacity_bytes_, other.capacity_bytes_);
        return *this;
    }

    [[nodiscard]] T* data() const { return data_; }
    [[nodiscard]] std::size_t size() const { return size_; }
    [[nodiscard]] bool empty() const { return size_ == 0; }
    // The mapped bytes: whole pages, at least one.
    [[nodiscard]] std::size_t get_capacity_bytes() const { return capacity_bytes_; }
    [[nodiscard]] T& operator[](std::size_t index) const { return data_[index]; }
    [[nodiscard]] T* begin() const { return data_; }
    [[nodiscard]] T* end() const { return data_ + size_; }

private:
    T* data_ = nullptr;
    std::size_t size_ = 0;
    std::size_t capacity_bytes_ = 0;

    static std::size_t get_whole_pages(std::size_t bytes) {
        const auto page = static_cast<std::size_t>(getpagesize());
        return std::max<std::size_t>((bytes + page - 1) / page * page, page);
    }
};

} // namespace traceschema
#endif
