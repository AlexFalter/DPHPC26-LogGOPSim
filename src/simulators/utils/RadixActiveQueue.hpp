#pragma once

#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <queue>
#include <vector>

// A simulator's active queue: the operations that are ready or in flight, taken in order of time
// and, for equal times, of insertion stamp. Operation needs unsigned 64-bit members time and ts,
// and (time, ts) must be unique among queued operations, so that this order is total. LogGOPSim and
// ATLAHS's GOAL scheduler each instantiate it with their own operation type.
//
// The simulators push operations almost only at or after the last one they took, so the queue is a
// radix heap (Ahuja, Mehlhorn, Orlin and Tarjan, 1990) on the key (time, ts), over 8-bit digits. An
// operation whose key equals the last key taken is in current_; any other is in the bucket of the
// highest digit in which its key differs from the last key taken, and of its value in that digit.
// A push appends to one bucket; a pop takes from current_ and, when it is empty, moves the first
// non-empty bucket to lower digits. With digits instead of single bits, an operation moves only a
// few times before it is taken. The operations themselves are stored in the buckets, so they move
// through contiguous memory and a popped operation is already in cache, instead of sifting through a
// binary heap that outgrows every cache on large traces. Operations pushed below the last key taken,
// which happens on ranks with several CPUs and, in ATLAHS, for messages that return from htsim at the
// current time with the earlier stamp of their send, go to a small binary heap that is served first:
// every key in the buckets is at least the last key taken, so the pop order is exactly that of a binary
// heap.
template <class Operation>
class RadixActiveQueue {
public:
    [[nodiscard]] bool empty() const { return size_ == 0; }
    [[nodiscard]] std::size_t size() const { return size_; }

    void push(const Operation& operation) {
        const Key key = key_of(operation);
        if (key < last_) late_.push(operation);
        else insert(operation, key);
        ++size_;
    }

    [[nodiscard]] const Operation& top() {
        if (!late_.empty()) return late_.top();
        refill();
        return current_.back();
    }

    void pop() {
        if (!late_.empty()) {
            late_.pop();
        } else {
            refill();
            current_.pop_back();
        }
        --size_;
    }

private:
    using Key = unsigned __int128;

    struct Later {
        bool operator()(const Operation& a, const Operation& b) const {
            return key_of(a) > key_of(b);
        }
    };

    static Key key_of(const Operation& operation) {
        return (Key{operation.time} << 64) | operation.ts;
    }

    static constexpr unsigned digit_bits = 8;
    static constexpr unsigned digit_values = 1u << digit_bits;
    static constexpr unsigned digit_count = 128 / digit_bits;
    static constexpr unsigned occupied_words = (digit_values + 63) / 64;
    static_assert(128 % digit_bits == 0 && digit_count <= 32, "levels must fit occupied_levels_");
    static constexpr std::size_t retained_factor = 4;
    static constexpr std::size_t retained_minimum = 1 << 16; // operations
    static constexpr std::size_t released_minimum = 8192; // operations

    // A key equal to the last key taken goes to current_. Any other key agrees with it above some
    // digit and is larger in that digit; it goes to the bucket of that digit's position and value.
    void insert(const Operation& operation, Key key) {
        const Key difference = key ^ last_;
        if (difference == 0) {
            append(current_, operation);
            return;
        }
        const auto high = static_cast<std::uint64_t>(difference >> 64);
        const unsigned highest_bit = high != 0 ? 127 - static_cast<unsigned>(std::countl_zero(high))
            : 63 - static_cast<unsigned>(std::countl_zero(static_cast<std::uint64_t>(difference)));
        const unsigned level = highest_bit / digit_bits;
        const auto value = static_cast<unsigned>(key >> (level * digit_bits)) & (digit_values - 1);
        append(buckets_[level * digit_values + value], operation);
        occupied_[level][value / 64] |= std::uint64_t{1} << (value % 64);
        occupied_levels_ |= 1u << level;
    }

    // Makes current_ hold the smallest key, if the radix part is not empty. Buckets of a lower level
    // hold smaller keys, and within a level, a smaller digit value means smaller keys; the first
    // non-empty bucket is moved to lower levels, around its smallest key.
    void refill() {
        if (!current_.empty()) return;
        const auto level = static_cast<unsigned>(std::countr_zero(occupied_levels_));
        auto& words = occupied_[level];
        unsigned word = 0;
        while (words[word] == 0) ++word;
        const unsigned value = word * 64 + static_cast<unsigned>(std::countr_zero(words[word]));
        words[word] &= words[word] - 1;
        if (std::all_of(words.begin(), words.end(), [](std::uint64_t bits) { return bits == 0; }))
            occupied_levels_ &= ~(1u << level);
        auto& bucket = buckets_[level * digit_values + value];
        Key smallest = key_of(bucket.front());
        for (const auto& operation : bucket) smallest = std::min(smallest, key_of(operation));
        last_ = smallest;
        for (const auto& operation : bucket) insert(operation, key_of(operation));
        release_if_oversized(bucket);
    }

    // Appends to a bucket and keeps count of the capacity of all buckets.
    void append(std::vector<Operation>& bucket, const Operation& operation) {
        const std::size_t before = bucket.capacity();
        bucket.push_back(operation);
        capacity_ += bucket.capacity() - before;
    }

    // An emptied bucket keeps its buffer, so that filling it again needs no allocation. But every
    // bucket keeps the capacity of its fullest moment, and together the buckets could hold many times
    // the operations ever queued at once. When they hold more than retained_factor times the queued
    // operations, an emptied bucket gives its buffer back, if it is large: small buffers are cheap to
    // keep but would be reallocated often.
    void release_if_oversized(std::vector<Operation>& bucket) {
        if (bucket.capacity() >= released_minimum && capacity_ > retained_factor * size_ + retained_minimum) {
            capacity_ -= bucket.capacity();
            std::vector<Operation>().swap(bucket);
        } else {
            bucket.clear();
        }
    }

    std::vector<Operation> current_;
    std::vector<std::vector<Operation>> buckets_ =
        std::vector<std::vector<Operation>>(digit_count * digit_values);
    std::array<std::array<std::uint64_t, occupied_words>, digit_count> occupied_{};
    std::uint32_t occupied_levels_ = 0;
    std::priority_queue<Operation, std::vector<Operation>, Later> late_;
    Key last_ = 0;
    std::size_t size_ = 0;
    std::size_t capacity_ = 0; // operations that the buckets and current_ can hold without allocating
};
