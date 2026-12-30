#pragma once

#include "conversion/writing/RecordPacking.hpp"
#include "format/BinaryFormat.hpp"
#include "format/BinaryIO.hpp"

#include <gmock/gmock.h>
#include <unistd.h>

#include <algorithm>
#include <atomic>
#include <bit>
#include <cstdint>
#include <limits>
#include <cstddef>
#include <cstdlib>
#include <optional>
#include <filesystem>
#include <fstream>
#include <span>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace test_helpers {

// Matches a callable that throws std::invalid_argument whose message contains text:
// EXPECT_THAT([&] { parse(bad); }, RejectsWith("name"));
inline auto RejectsWith(std::string text) {
    return testing::ThrowsMessage<std::invalid_argument>(testing::HasSubstr(std::move(text)));
}

// A file in GoogleTest's temporary directory, named after the running test and process, and removed
// when the object goes out of scope. Pass contents to create it, or leave it for the code under test.
class TestFile {
public:
    explicit TestFile(const std::string& contents = {}, bool create = true) : path_(make_path()) {
        if (!create) return;
        std::ofstream output(path_, std::ios::binary);
        output << contents;
        if (!output) throw std::runtime_error("Cannot write " + path_);
    }
    ~TestFile() {
        std::error_code ignored;
        std::filesystem::remove(path_, ignored);
    }
    TestFile(const TestFile&) = delete;
    TestFile& operator=(const TestFile&) = delete;

    [[nodiscard]] const std::string& path() const { return path_; }

private:
    static std::string make_path() {
        static std::atomic<unsigned> sequence{0};
        const auto* test = testing::UnitTest::GetInstance()->current_test_info();
        auto name = test ? std::string(test->test_suite_name()) + "." + test->name() : std::string("global");
        std::ranges::replace(name, '/', '_'); // parameterized tests have names like Suite/Test/0
        return testing::TempDir() + name + "." + std::to_string(::getpid()) + "." + std::to_string(sequence++);
    }

    std::string path_;
};

// Private directories avoid sharing JIT caches or generated files across test processes.
class TemporaryDirectory {
public:
    TemporaryDirectory() {
        auto pattern = testing::TempDir() + "loggopsim-test-XXXXXX";
        const auto* created = ::mkdtemp(pattern.data());
        if (!created) throw std::runtime_error("Cannot create temporary directory");
        path_ = created;
    }
    ~TemporaryDirectory() {
        std::error_code ignored;
        std::filesystem::remove_all(path_, ignored);
    }
    TemporaryDirectory(const TemporaryDirectory&) = delete;
    TemporaryDirectory& operator=(const TemporaryDirectory&) = delete;
    const std::filesystem::path& path() const { return path_; }
private:
    std::filesystem::path path_;
};

class ScopedEnvironment {
public:
    ScopedEnvironment(const char* name, const std::string& value) : name_(name) {
        if (const char* previous = std::getenv(name)) previous_ = previous;
        if (::setenv(name, value.c_str(), 1) != 0) throw std::runtime_error("Cannot set test environment");
    }
    ~ScopedEnvironment() {
        if (previous_) ::setenv(name_.c_str(), previous_->c_str(), 1);
        else ::unsetenv(name_.c_str());
    }
    ScopedEnvironment(const ScopedEnvironment&) = delete;
    ScopedEnvironment& operator=(const ScopedEnvironment&) = delete;
private:
    std::string name_;
    std::optional<std::string> previous_;
};

// Independent bit-by-bit oracle: keep test expectations separate from production runners.
inline std::vector<traceschema::FieldValue> decode_record(
    const traceschema::RecordLayout& layout, std::span<const std::byte> bytes) {
    using namespace traceschema;
    if (bytes.size() != layout.get_record_size_bytes())
        throw std::invalid_argument("Incorrect reference record size");
    std::vector<FieldValue> values;
    std::optional<std::uint64_t> operation;
    bool wildcard_peer = false;
    for (const auto& field : layout.fields) {
        if (field.bit_width > 64 || std::uint64_t{field.bit_offset} + field.bit_width > bytes.size() * 8)
            throw std::invalid_argument("Reference field outside record");
        std::uint64_t code = 0;
        for (unsigned bit = 0; bit < field.bit_width; ++bit) {
            const auto position = std::uint64_t{field.bit_offset} + bit;
            if ((std::to_integer<unsigned>(bytes[position / 8]) >> (position % 8)) & 1u)
                code |= std::uint64_t{1} << bit;
        }
        FieldValue value;
        if (code > field.encoding.get_maximum_code()) {
            if (field.encoding.get_wildcard_code() != code) throw std::invalid_argument("Invalid reference field code");
            value = Wildcard{};
        } else if (const auto* dictionary = field.encoding.get_dictionary()) {
            value = integer_from_bits(field.type, (*dictionary->values)[code]);
        } else if (field.type == FieldType::UnsignedInteger) {
            const auto& encoding = *field.encoding.get_offset();
            const auto base = std::get<std::uint64_t>(encoding.value_base);
            if (code > UINT64_MAX - base) throw std::invalid_argument("Reference unsigned overflow");
            value = base + code;
        } else {
            const auto base = std::get<std::int64_t>(field.encoding.get_offset()->value_base);
            if (code > std::uint64_t{INT64_MAX} - static_cast<std::uint64_t>(base))
                throw std::invalid_argument("Reference signed overflow");
            value = std::bit_cast<std::int64_t>(static_cast<std::uint64_t>(base) + code);
        }
        if (field.field == FieldIdentity{FieldId::Type}) operation = std::get<std::uint64_t>(value);
        if (field.field == FieldIdentity{FieldId::Peer}) wildcard_peer = std::holds_alternative<Wildcard>(value);
        values.push_back(value);
    }
    if (operation == std::to_underlying(OperationType::Send) && wildcard_peer)
        throw std::invalid_argument("Send cannot use a wildcard destination");
    return values;
}

// Packs one record into a new buffer of the layout's record size.
inline std::vector<std::byte> pack_record(const traceschema::RecordPacker& packer,
                                          const traceschema::RecordValues& values) {
    std::vector<std::byte> bytes(static_cast<std::size_t>(packer.get_layout().get_record_size_bytes()));
    packer.pack(values, bytes);
    return bytes;
}

// Changes the counts in a version 4 file's rank table and leaves the rank data alone; the
// header is rewritten with the encodings the new counts need, at the same length.
template<typename Change>
void change_rank_counts(std::vector<std::byte>& file, Change change) {
    using namespace traceschema;
    const auto header = read_binary_header(file);
    auto ranks = read_rank_table(file, header);
    change(ranks);
    const auto encodings = calculate_rank_count_encodings(ranks);
    const auto table = write_rank_table(ranks, encodings);
    file.resize(static_cast<std::size_t>(header.rank_table_offset_bytes));
    file.insert(file.end(), table.begin(), table.end());
    const auto updated = write_binary_header(header.layout, header.rank_count, encodings, header.rank_table_offset_bytes);
    std::ranges::copy(updated, file.begin());
}

// The same trace as a version 3 file: the table of offsets and counts follows the header, and
// every dependency and root entry takes index_bits.
inline std::vector<std::byte> write_as_version3(std::span<const std::byte> file, std::uint32_t index_bits) {
    using namespace traceschema;
    const auto header = read_binary_header(file);
    const auto ranks = read_rank_table(file, header);
    auto bytes = write_version3_binary_header(header.layout, header.rank_count, index_bits);
    const auto record_size = header.layout.get_record_size_bytes();
    auto offset = bytes.size() + std::size_t{header.rank_count} * rank_table_entry_size_bytes;
    std::vector<std::byte> data;
    for (const auto& rank : ranks) {
        const auto entry = write_rank_table_entry({offset, rank.node_count, rank.dependency_count, rank.root_count});
        bytes.insert(bytes.end(), entry.begin(), entry.end());
        const auto old_bits = get_node_index_bits(header, rank.node_count);
        auto source = file.subspan(static_cast<std::size_t>(rank.data_offset_bytes));
        const auto records = take_next_bytes(source, std::uint64_t{rank.node_count} * record_size);
        data.insert(data.end(), records.begin(), records.end());
        for (const auto count : {rank.dependency_count, rank.root_count}) {
            const auto old_array = take_next_bytes(source, bit_packing::calculate_index_array_size_bytes(count, old_bits));
            std::vector<std::byte> array(bit_packing::calculate_index_array_size_bytes(count, index_bits));
            for (std::uint64_t index = 0; index < count; ++index)
                bit_packing::write_bits(array, index * index_bits, index_bits,
                                        bit_packing::read_bits(old_array, index * old_bits, old_bits));
            data.insert(data.end(), array.begin(), array.end());
            offset += array.size();
        }
        offset += records.size();
    }
    bytes.insert(bytes.end(), data.begin(), data.end());
    return bytes;
}

} // namespace test_helpers
