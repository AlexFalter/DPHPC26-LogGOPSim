// Reads single operations of one trace out of Arrow IPC, Parquet, HDF5, Chakra ET, the legacy binary and
// format version 4, in an order written by seekable_bench --write-order. Built and run by
// formats_access.py; the writers of the files are in format_writers.py.
//
//   formats_access --format legacy|v4|arrow|parquet|hdf5|chakra --file FILE (chakra: prefix of the rank
//                  files) --order seq|random|topo --order-file F [--records N] [--reps R] [--warmup W]
//                  [--cache one|rank|all] [--max-cache-mb M] [--hash full|scalar]
//
// The checksum is the one of bench/micro/decode_bench.cpp, so every format must give the value of the
// legacy file: every field and both dependency lists of every operation read ("full"). Chakra stores the
// predecessors of an operation, not its successors, so "scalar" hashes the fields and the number of
// predecessors only.
//
//   formats_access --write-order OUT --file LEGACY --order X      the order (u32 pairs rank, index)
//
// Cache: what a reader keeps decoded. Arrow without compression needs none (values are read in place
// from the mapped file). one = the last record batch (Arrow zstd), row group (Parquet) or chunk per
// dataset (HDF5); rank = as many as there are ranks (the least recently used one is replaced), falls back
// to one above --max-cache-mb ("cache_used"); all = as many as fit into --max-cache-mb.

#define main decode_bench_main
#include "../micro/decode_bench.cpp"
#undef main

#include <arrow/api.h>
#include <arrow/io/file.h>
#include <arrow/ipc/reader.h>
#include <arrow/util/key_value_metadata.h>
#include <hdf5.h>
#include <parquet/arrow/reader.h>
#include <parquet/file_reader.h>
#include <parquet/metadata.h>

#include <fstream>
#include <list>
#include <unordered_map>

namespace {

enum Column { kDepcnt, kType, kPeer, kSize, kTag, kCpu, kNic, kFinish, kStart, kColumns };
const char* const kNames[kColumns] = {"depcnt", "type", "peer", "size", "tag", "cpu", "nic", "requires", "irequires"};

struct OpenResult {
    std::uint64_t cache_bytes = 0;
    std::string cache_used = "none";
};

// Operation (rank, index) out of one format: its checksum contribution.
class Format {
public:
    virtual ~Format() = default;
    virtual std::uint64_t decode(std::uint32_t rank, std::uint32_t index) = 0;
    virtual void reset() {} // forgets what is decoded, ahead of every repetition
    OpenResult info;
    bool full = true;

protected:
    struct List {
        const std::uint32_t* data_;
        std::size_t size_;
        std::size_t size() const { return size_; }
        const std::uint32_t* begin() const { return data_; }
        const std::uint32_t* end() const { return data_ + size_; }
    };
    std::vector<std::uint32_t> finish_, start_;

    std::uint64_t hash(std::uint32_t rank, std::uint32_t index, const Fields& f) const {
        return node_hash(rank, index, f, List{finish_.data(), finish_.size()}, List{start_.data(), start_.size()},
                         full, false);
    }
};

class Simulator final : public Format {
public:
    Simulator(const std::string& path, const std::string& decoder) : reader_(path) {
        if (!decoder.empty() && reader_.runner() != decoder)
            throw std::runtime_error("asked for decoder " + decoder + ", got " + reader_.runner());
    }
    std::uint64_t decode(std::uint32_t rank, std::uint32_t index) override {
        return reader_.decode(rank, index, true);
    }

private:
    AdapterReader reader_;
};

// The legacy file read by hand, for --hash scalar (the reference of Chakra).
class LegacyScalar final : public Format {
public:
    explicit LegacyScalar(const std::string& path) : file_(path.c_str(), false) {
        const auto bytes = file_.bytes();
        base_ = reinterpret_cast<const std::byte*>(bytes.data());
        std::uint32_t ranks;
        std::memcpy(&ranks, base_ + 8, 4);
        for (std::uint32_t r = 0; r < ranks; ++r) {
            std::uint64_t begin;
            std::memcpy(&begin, base_ + 14 + 16ull * r, 8);
            std::uint32_t roots;
            std::memcpy(&roots, base_ + begin + 8 + 4, 4);
            records_.push_back(begin + 8 + 8 + 4ull * roots);
        }
    }
    std::uint64_t decode(std::uint32_t rank, std::uint32_t index) override {
        namespace layout = traceschema::legacy_format;
        const auto* record = base_ + records_[rank] + 39ull * index;
        const auto u32 = [&](std::size_t at) { std::uint32_t v; std::memcpy(&v, record + at, 4); return v; };
        const auto u8 = [&](std::size_t at) { return static_cast<std::uint8_t>(record[at]); };
        std::uint64_t size;
        std::memcpy(&size, record + layout::size_offset, 8);
        const Fields f{u8(layout::type_offset), u32(layout::peer_offset), size, u32(layout::tag_offset),
                       u8(layout::cpu_field_offset), u8(layout::nic_field_offset),
                       u32(layout::dependency_count_offset)};
        return hash(rank, index, f);
    }

private:
    traceschema::MappedTraceFile file_;
    const std::byte* base_ = nullptr;
    std::vector<std::uint64_t> records_;
};

// ------------------------------------------------------------------ Arrow and Parquet

// An integer column, plain or dictionary encoded, read in place.
struct Integers {
    const std::uint8_t* data = nullptr;
    int width = 0;
    bool is_signed = false;
    const Integers* dictionary = nullptr;
    std::shared_ptr<Integers> owned;

    static Integers of(const arrow::Array& array) {
        Integers out;
        const arrow::Array* values = &array;
        if (array.type_id() == arrow::Type::DICTIONARY) {
            const auto& dictionary = static_cast<const arrow::DictionaryArray&>(array);
            out.owned = std::make_shared<Integers>(of(*dictionary.dictionary()));
            out.dictionary = out.owned.get();
            values = dictionary.indices().get(); // shares its buffers with `array`
        }
        if (!arrow::is_integer(values->type_id()) || array.null_count() != 0)
            throw std::runtime_error("not an integer column: " + array.type()->ToString());
        out.width = static_cast<const arrow::FixedWidthType&>(*values->type()).bit_width() / 8;
        out.is_signed = arrow::is_signed_integer(values->type_id());
        out.data = values->data()->buffers[1]->data() + values->data()->offset * out.width;
        return out;
    }

    std::int64_t operator[](std::int64_t i) const {
        std::int64_t value;
        switch (width) {
            case 1: value = is_signed ? std::int64_t{reinterpret_cast<const std::int8_t*>(data)[i]} : data[i]; break;
            case 2: { std::uint16_t v; std::memcpy(&v, data + 2 * i, 2);
                      value = is_signed ? std::int64_t{static_cast<std::int16_t>(v)} : v; break; }
            case 4: { std::uint32_t v; std::memcpy(&v, data + 4 * i, 4);
                      value = is_signed ? std::int64_t{static_cast<std::int32_t>(v)} : v; break; }
            default: { std::uint64_t v; std::memcpy(&v, data + 8 * i, 8); value = static_cast<std::int64_t>(v); }
        }
        return dictionary ? (*dictionary)[value] : value;
    }
};

// One record batch (row group) with its columns ready for single values.
struct Block {
    std::shared_ptr<arrow::RecordBatch> batch;
    Integers column[kColumns];
    const std::int32_t* offsets[2] = {};
    std::uint64_t bytes = 0;

    void set(std::shared_ptr<arrow::RecordBatch> b) {
        batch = std::move(b);
        bytes = 0;
        for (int c = 0; c < kColumns; ++c) {
            const auto array = batch->GetColumnByName(kNames[c]);
            if (!array) throw std::runtime_error(std::string("no column ") + kNames[c]);
            if (c < kFinish) {
                column[c] = Integers::of(*array);
                bytes += static_cast<std::uint64_t>(array->length()) * column[c].width;
            } else {
                if (array->type_id() != arrow::Type::LIST) throw std::runtime_error("not a list column");
                const auto& list = static_cast<const arrow::ListArray&>(*array);
                offsets[c - kFinish] = list.raw_value_offsets();
                column[c] = Integers::of(*list.values());
                bytes += static_cast<std::uint64_t>(list.values()->length()) * column[c].width +
                         4ull * (list.length() + 1);
            }
        }
    }
};

std::vector<std::int64_t> int64_values(const std::string& text) {
    std::vector<std::int64_t> out(text.size() / 8);
    std::memcpy(out.data(), text.data(), out.size() * 8);
    return out;
}

// Rows of all ranks in one table; rank r begins at rank_first[r]. A block holds rows_ rows.
class Blocks : public Format {
public:
    std::uint64_t decode(std::uint32_t rank, std::uint32_t index) override {
        const std::int64_t row = first_.at(rank) + index;
        const Block& block = block_of(row / rows_);
        const std::int64_t at = row % rows_;
        const auto value = [&](int c) { return block.column[c][at]; };
        const Fields f{static_cast<std::uint8_t>(value(kType)), static_cast<std::uint32_t>(value(kPeer)),
                       static_cast<std::uint64_t>(value(kSize)), static_cast<std::uint32_t>(value(kTag)),
                       static_cast<std::uint8_t>(value(kCpu)), static_cast<std::uint8_t>(value(kNic)),
                       static_cast<std::uint32_t>(value(kDepcnt))};
        for (int l = 0; l < 2; ++l) {
            auto& out = l ? start_ : finish_;
            const auto begin = block.offsets[l][at], end = block.offsets[l][at + 1];
            out.resize(static_cast<std::size_t>(end - begin));
            for (auto k = begin; k < end; ++k) // stored as the distance to the operation
                out[k - begin] = static_cast<std::uint32_t>(index + block.column[kFinish + l][k]);
        }
        return hash(rank, index, f);
    }
    void reset() override {
        where_.clear();
        used_.clear();
    }

protected:
    virtual std::shared_ptr<arrow::RecordBatch> load(std::int64_t number) = 0;

    void prepare(const std::string& rank_first, std::int64_t rows, const std::string& cache, double max_bytes) {
        first_ = int64_values(rank_first);
        rows_ = rows;
        std::size_t slots = cache == "rank" ? first_.size() - 1 : 1;
        Block probe;
        probe.set(load(0));
        if (slots > 1 && static_cast<double>(slots) * probe.bytes > max_bytes) slots = 1;
        if (cache == "all") slots = std::max<std::size_t>(1, static_cast<std::size_t>(max_bytes / probe.bytes));
        slots_ = slots;
        const auto blocks = static_cast<std::size_t>((first_.back() + rows - 1) / rows);
        info = {std::min(slots, blocks) * probe.bytes, cache == "all" ? "all" : slots > 1 ? "rank" : "one"};
    }

    std::vector<std::int64_t> first_;
    std::int64_t rows_ = 0;

private:
    // Up to slots_ blocks, the most recently used at the front of used_.
    const Block& block_of(std::int64_t number) {
        if (!used_.empty() && used_.front().first == number) return used_.front().second;
        const auto found = where_.find(number);
        if (found != where_.end()) {
            used_.splice(used_.begin(), used_, found->second);
        } else {
            if (used_.size() == slots_) {
                where_.erase(used_.back().first);
                used_.pop_back();
            }
            used_.emplace_front(number, Block{});
            used_.front().second.set(load(number));
            where_[number] = used_.begin();
        }
        return used_.front().second;
    }
    std::list<std::pair<std::int64_t, Block>> used_;
    std::unordered_map<std::int64_t, std::list<std::pair<std::int64_t, Block>>::iterator> where_;
    std::size_t slots_ = 1;
};

class Arrow final : public Blocks {
public:
    Arrow(const std::string& path, const std::string& cache, double max_bytes) {
        file_ = arrow::io::MemoryMappedFile::Open(path, arrow::io::FileMode::READ).ValueOrDie();
        auto options = arrow::ipc::IpcReadOptions::Defaults();
        options.use_threads = false;
        reader_ = arrow::ipc::RecordBatchFileReader::Open(file_, options).ValueOrDie();
        const auto metadata = reader_->schema()->metadata();
        const auto rank_first = metadata->Get("rank_first").ValueOrDie();
        const bool compressed = std::stoi(metadata->Get("compressed").ValueOrDie()) != 0;
        const std::int64_t rows = std::stoll(metadata->Get("block_rows").ValueOrDie());
        prepare(rank_first, rows, compressed ? cache : "one", max_bytes);
        if (compressed) return;
        if (reader_->num_record_batches() != 1) throw std::runtime_error("uncompressed: expected one batch");
        // Check once that nothing was copied: the values lie in the mapping.
        const auto whole = file_->ReadAt(0, file_->GetSize().ValueOrDie()).ValueOrDie();
        const auto batch = reader_->ReadRecordBatch(0).ValueOrDie();
        for (const auto& array : batch->columns()) {
            const auto& data = array->type_id() == arrow::Type::LIST
                                   ? static_cast<const arrow::ListArray&>(*array).values()->data() : array->data();
            const auto* values = data->buffers[1]->data();
            if (data->length && (values < whole->data() || values >= whole->data() + whole->size()))
                throw std::runtime_error("Arrow copied a column instead of reading it from the mapping");
        }
        info = {0, "none"};
    }

private:
    std::shared_ptr<arrow::RecordBatch> load(std::int64_t number) override {
        return reader_->ReadRecordBatch(static_cast<int>(number)).ValueOrDie();
    }
    std::shared_ptr<arrow::io::MemoryMappedFile> file_;
    std::shared_ptr<arrow::ipc::RecordBatchFileReader> reader_;
};

// Parquet through Arrow's C++ reader, whose smallest unit is the row group.
class Parquet final : public Blocks {
public:
    Parquet(const std::string& path, const std::string& cache, double max_bytes) {
        auto file = arrow::io::MemoryMappedFile::Open(path, arrow::io::FileMode::READ).ValueOrDie();
        reader_ = parquet::arrow::OpenFile(file, arrow::default_memory_pool()).ValueOrDie();
        reader_->set_use_threads(false);
        const auto metadata = reader_->parquet_reader()->metadata();
        const auto rank_first = metadata->key_value_metadata()->Get("rank_first").ValueOrDie();
        prepare(rank_first, metadata->RowGroup(0)->num_rows(), cache, max_bytes);
    }

private:
    std::shared_ptr<arrow::RecordBatch> load(std::int64_t number) override {
        return reader_->ReadRowGroup(static_cast<int>(number)).ValueOrDie()->CombineChunksToBatch().ValueOrDie();
    }
    std::unique_ptr<parquet::arrow::FileReader> reader_;
};

// ------------------------------------------------------------------ HDF5

hid_t checked(hid_t id, const char* what) {
    if (id < 0) throw std::runtime_error(std::string("HDF5: ") + what);
    return id;
}

// One dataset per field, read with H5Dread; the library's chunk cache does the caching.
class Hdf5 final : public Format {
public:
    Hdf5(const std::string& path, const std::string& cache, double max_bytes) {
        file_ = checked(H5Fopen(path.c_str(), H5F_ACC_RDONLY, H5P_DEFAULT), "open");
        const auto rank_first = whole("rank_first");
        first_.assign(rank_first.begin(), rank_first.end());
        const std::size_t ranks = first_.size() - 1;
        const char* names[] = {"depcnt", "type", "peer", "size", "tag", "cpu", "nic", "requires", "irequires",
                               "requires_offsets", "irequires_offsets"};
        // Chunk sizes in bytes, to size the caches.
        std::vector<std::size_t> chunk_bytes;
        std::size_t all = 0;
        bool filtered = false;
        for (const auto* name : names) {
            const hid_t set = checked(H5Dopen2(file_, name, H5P_DEFAULT), name);
            const hid_t plist = H5Dget_create_plist(set), type = H5Dget_type(set);
            hsize_t chunk = 0;
            if (H5Pget_chunk(plist, 1, &chunk) != 1) throw std::runtime_error("HDF5: not chunked");
            filtered = filtered || H5Pget_nfilters(plist) > 0;
            chunk_bytes.push_back(chunk * H5Tget_size(type));
            const auto c = static_cast<std::size_t>(chunk_bytes.size() - 1);
            types_[c] = checked(H5Tget_native_type(type, H5T_DIR_ASCEND), "native type");
            sizes_[c] = H5Tget_size(types_[c]);
            signed_[c] = H5Tget_sign(types_[c]) == H5T_SGN_2;
            all += chunk_bytes.back();
            H5Tclose(type);
            H5Pclose(plist);
            H5Dclose(set);
        }
        std::size_t slots = cache == "rank" ? ranks : 1;
        if (slots > 1 && static_cast<double>(slots) * all > max_bytes) slots = 1;
        // Without a filter the library reads one element straight from the file when no cache is given,
        // which is what a reader with one slot would want for jumps.
        const bool none = !filtered && cache == "one";
        std::vector<std::size_t> cache_bytes;
        for (const auto bytes : chunk_bytes) // all: the budget, shared in proportion to the chunk sizes
            cache_bytes.push_back(cache == "all" ? static_cast<std::size_t>(max_bytes / all * bytes) : slots * bytes);
        info = {none ? 0 : cache == "all" ? static_cast<std::uint64_t>(max_bytes) : slots * all,
                none ? "none" : cache == "all" ? "all" : slots > 1 ? "rank" : "one"};
        for (std::size_t c = 0; c < std::size(names); ++c) {
            const hid_t access = H5Pcreate(H5P_DATASET_ACCESS);
            H5Pset_chunk_cache(access, 100003, none ? 0 : cache_bytes[c], 0.75);
            sets_[c] = checked(H5Dopen2(file_, names[c], access), names[c]);
            spaces_[c] = checked(H5Dget_space(sets_[c]), "space");
            H5Pclose(access);
        }
        memory_ = checked(H5Screate(H5S_SCALAR), "scalar space");
    }

    std::uint64_t decode(std::uint32_t rank, std::uint32_t index) override {
        const std::int64_t row = first_.at(rank) + index;
        const auto value = [&](int c) { return element(c, row); };
        const Fields f{static_cast<std::uint8_t>(value(kType)), static_cast<std::uint32_t>(value(kPeer)),
                       static_cast<std::uint64_t>(value(kSize)), static_cast<std::uint32_t>(value(kTag)),
                       static_cast<std::uint8_t>(value(kCpu)), static_cast<std::uint8_t>(value(kNic)),
                       static_cast<std::uint32_t>(value(kDepcnt))};
        for (int l = 0; l < 2; ++l) {
            auto& out = l ? start_ : finish_;
            const auto begin = element(kColumns + l, row), end = element(kColumns + l, row + 1);
            out.resize(static_cast<std::size_t>(end - begin));
            if (out.empty()) continue;
            list_.resize(out.size() * sizes_[kFinish + l]);
            const hsize_t start = begin, count = out.size();
            const hid_t space = spaces_[kFinish + l], memory = H5Screate_simple(1, &count, nullptr);
            H5Sselect_hyperslab(space, H5S_SELECT_SET, &start, nullptr, &count, nullptr);
            if (H5Dread(sets_[kFinish + l], types_[kFinish + l], memory, space, H5P_DEFAULT, list_.data()) < 0)
                throw std::runtime_error("HDF5: read failed");
            H5Sclose(memory);
            for (std::size_t k = 0; k < out.size(); ++k)
                out[k] = static_cast<std::uint32_t>(index + widen(list_.data() + k * sizes_[kFinish + l], kFinish + l));
        }
        return hash(rank, index, f);
    }
    // The chunk caches are emptied by reopening each dataset with the same access list.
    void reset() override {
        for (auto& set : sets_) {
            const hid_t access = H5Dget_access_plist(set);
            char name[64];
            H5Iget_name(set, name, sizeof name);
            H5Dclose(set);
            set = checked(H5Dopen2(file_, name, access), name);
            H5Pclose(access);
        }
    }

private:
    std::vector<std::int64_t> whole(const char* name) {
        const hid_t set = checked(H5Dopen2(file_, name, H5P_DEFAULT), name), space = H5Dget_space(set);
        std::vector<std::int64_t> out(static_cast<std::size_t>(H5Sget_simple_extent_npoints(space)));
        if (H5Dread(set, H5T_NATIVE_INT64, H5S_ALL, H5S_ALL, H5P_DEFAULT, out.data()) < 0)
            throw std::runtime_error("HDF5: read failed");
        H5Sclose(space);
        H5Dclose(set);
        return out;
    }
    std::int64_t element(int c, std::int64_t at) {
        const hsize_t start = at, count = 1;
        std::uint8_t value[8];
        H5Sselect_hyperslab(spaces_[c], H5S_SELECT_SET, &start, nullptr, &count, nullptr);
        if (H5Dread(sets_[c], types_[c], memory_, spaces_[c], H5P_DEFAULT, value) < 0)
            throw std::runtime_error("HDF5: read failed");
        return widen(value, c);
    }
    // A value in the dataset's own type (asking HDF5 to convert costs tens of microseconds per call).
    std::int64_t widen(const std::uint8_t* at, int c) const {
        Integers one;
        one.data = at;
        one.width = static_cast<int>(sizes_[c]);
        one.is_signed = signed_[c];
        return one[0];
    }

    hid_t file_, memory_;
    hid_t sets_[kColumns + 2], spaces_[kColumns + 2], types_[kColumns + 2];
    std::size_t sizes_[kColumns + 2];
    bool signed_[kColumns + 2];
    std::vector<std::int64_t> first_;
    std::vector<std::uint8_t> list_;
};

// ------------------------------------------------------------------ Chakra

// One file per rank of length-prefixed protobuf messages, without an index: message i is found by
// skipping i length prefixes. To treat it well, the reader remembers while it reads the position of every
// 64th message it has passed (an index of its own, empty at the start of every repetition).
class Chakra final : public Format {
public:
    explicit Chakra(const std::string& prefix) {
        for (std::uint32_t r = 0;; ++r) {
            const auto path = prefix + "." + std::to_string(r) + ".et";
            if (!fs::exists(path)) break;
            files_.push_back(std::make_unique<traceschema::MappedTraceFile>(path.c_str(), false));
        }
        if (files_.empty()) throw std::runtime_error("no " + prefix + ".0.et");
        cursors_.resize(files_.size());
        reset();
        full = false;
    }
    void reset() override {
        for (std::size_t r = 0; r < files_.size(); ++r) {
            const auto* at = reinterpret_cast<const std::uint8_t*>(files_[r]->bytes().data());
            const auto length = varint(at); // the GlobalMetadata message
            cursors_[r] = {0, at + length, {at + length}};
        }
    }
    std::uint64_t decode(std::uint32_t rank, std::uint32_t index) override {
        auto& cursor = cursors_.at(rank);
        // From the last operation read if it lies between the nearest remembered position and the target.
        const auto mark = std::min<std::size_t>(index / kEvery, cursor.marks.size() - 1);
        std::uint32_t current = static_cast<std::uint32_t>(mark * kEvery);
        const std::uint8_t* at = cursor.marks[mark];
        if (cursor.index >= current && cursor.index <= index) {
            current = cursor.index;
            at = cursor.at;
        }
        while (current < index) {
            const auto length = varint(at);
            at += length;
            if (++current % kEvery == 0 && current / kEvery == cursor.marks.size()) cursor.marks.push_back(at);
        }
        cursor.index = index;
        cursor.at = at;
        const auto length = varint(at);
        const std::uint8_t* const end = at + length;
        Fields f{};
        std::uint64_t id = 0;
        std::uint32_t predecessors = 0;
        while (at < end) {
            const auto key = varint(at);
            const auto field = key >> 3;
            if ((key & 7) == 0) {
                const auto value = varint(at);
                if (field == 1) id = value;
                else if (field == 3) f.type = value == 5 ? OP_SEND : value == 6 ? OP_RECV : OP_LOCOP;
                else if (field == 7) f.size = value;
                continue;
            }
            const auto size = varint(at);
            const std::uint8_t* const stop = at + size;
            if (field == 4 || field == 5) {
                while (at < stop) { varint(at); ++predecessors; }
            } else if (field == 10) {
                std::string_view name;
                std::uint64_t value = 0;
                while (at < stop) {
                    const auto inner = varint(at);
                    if ((inner & 7) == 2) {
                        const auto n = varint(at);
                        name = {reinterpret_cast<const char*>(at), n};
                        at += n;
                    } else value = varint(at);
                }
                if (name == "comm_size") f.size = value;
                else if (name == "comm_dst" || name == "comm_src") f.peer = static_cast<std::uint32_t>(value);
                else if (name == "comm_tag") f.tag = static_cast<std::uint32_t>(value);
                else if (name == "cpu") f.proc = value;
                else if (name == "nic") f.nic = value;
                else throw std::runtime_error("unknown attribute " + std::string(name));
            }
            at = stop;
        }
        if (id != index) throw std::runtime_error("Chakra: node id is not its position");
        f.depcnt = predecessors;
        return hash(rank, index, f);
    }

private:
    static std::uint64_t varint(const std::uint8_t*& at) {
        std::uint64_t value = 0;
        for (int shift = 0;; shift += 7) {
            const auto byte = *at++;
            value |= std::uint64_t{byte & 0x7fu} << shift;
            if (!(byte & 0x80)) return value;
        }
    }
    static constexpr std::uint32_t kEvery = 64;
    struct Cursor {
        std::uint32_t index; // of the last operation read
        const std::uint8_t* at;
        std::vector<const std::uint8_t*> marks;
    };
    std::vector<std::unique_ptr<traceschema::MappedTraceFile>> files_;
    std::vector<Cursor> cursors_;
};

// ------------------------------------------------------------------

struct AccessOptions {
    std::string format, file, order = "seq", order_file, cache = "rank", hash_kind = "full", decoder, jit_cache;
    std::uint64_t records = 0;
    std::string write_order;
    std::uint64_t seed = 20261112;
    double max_cache_mb = 1024;
    int reps = 1, warmup = 1;
};

std::uint64_t status_kb(const char* key) {
    std::ifstream status("/proc/self/status");
    std::string line;
    while (std::getline(status, line))
        if (line.rfind(key, 0) == 0) return std::stoull(line.substr(std::strlen(key) + 1));
    throw std::runtime_error(std::string("no ") + key + " in /proc/self/status");
}

std::unique_ptr<Format> open_format(const AccessOptions& o) {
    const double max_bytes = o.max_cache_mb * 1e6;
    if (o.format == "legacy" && o.hash_kind == "scalar") {
        auto reader = std::make_unique<LegacyScalar>(o.file);
        reader->full = false;
        return reader;
    }
    if (o.format == "chakra" && o.hash_kind == "scalar") return std::make_unique<Chakra>(o.file);
    if (o.hash_kind != "full") throw std::runtime_error("--hash scalar is for legacy and chakra");
    if (o.format == "legacy") return std::make_unique<Simulator>(o.file, "");
    if (o.format == "v4") return std::make_unique<Simulator>(o.file, o.decoder);
    if (o.format == "arrow") return std::make_unique<Arrow>(o.file, o.cache, max_bytes);
    if (o.format == "parquet") return std::make_unique<Parquet>(o.file, o.cache, max_bytes);
    if (o.format == "hdf5") return std::make_unique<Hdf5>(o.file, o.cache, max_bytes);
    throw std::runtime_error("unknown --format " + o.format);
}

int run_access(int argc, char** argv) {
    AccessOptions o;
    for (int i = 1; i < argc; ++i) {
        const std::string_view arg = argv[i];
        const auto value = [&]() -> std::string {
            if (i + 1 >= argc) throw std::runtime_error("missing value for " + std::string(arg));
            return argv[++i];
        };
        if (arg == "--format") o.format = value();
        else if (arg == "--file") o.file = value();
        else if (arg == "--order") o.order = value();
        else if (arg == "--order-file") o.order_file = value();
        else if (arg == "--records") o.records = std::stoull(value());
        else if (arg == "--reps") o.reps = std::stoi(value());
        else if (arg == "--warmup") o.warmup = std::stoi(value());
        else if (arg == "--cache") o.cache = value();
        else if (arg == "--max-cache-mb") o.max_cache_mb = std::stod(value());
        else if (arg == "--hash") o.hash_kind = value();
        else if (arg == "--decoder") o.decoder = value();
        else if (arg == "--jit-cache") o.jit_cache = value();
        else if (arg == "--write-order") o.write_order = value();
        else if (arg == "--seed") o.seed = std::stoull(value());
        else throw std::runtime_error("unknown argument " + std::string(arg));
    }
    if (!o.write_order.empty()) {
        pretouch(o.file);
        AdapterReader reader(o.file);
        std::vector<std::uint32_t> flat;
        for (const auto& [r, i] : build_order(reader, o.order, o.seed)) { flat.push_back(r); flat.push_back(i); }
        std::FILE* out = std::fopen(o.write_order.c_str(), "wbx");
        if (!out || std::fwrite(flat.data(), 4, flat.size(), out) != flat.size() || std::fclose(out) != 0)
            throw std::runtime_error("cannot write " + o.write_order + " (it must not exist)");
        return 0;
    }
    if (o.file.empty() || o.order_file.empty() || (o.cache != "one" && o.cache != "rank" && o.cache != "all") || o.reps < 1 ||
        o.warmup < 0 || (o.format == "v4" && (o.decoder != "plan" && o.decoder != "jit")) ||
        (o.decoder == "jit" && o.jit_cache.empty()))
        throw std::runtime_error("bad arguments (see the top of formats_access.cpp)");
    if (o.format != "chakra") pretouch(o.file);
    else
        for (std::uint32_t r = 0; fs::exists(o.file + "." + std::to_string(r) + ".et"); ++r)
            pretouch(o.file + "." + std::to_string(r) + ".et");

    // The order (as seekable_bench writes it): u32 pairs (rank, index).
    const std::uint64_t total = file_size(o.order_file) / 8;
    const auto count = o.records && o.records < total ? o.records : total;
    std::vector<std::uint32_t> order(2 * count);
    std::FILE* in = std::fopen(o.order_file.c_str(), "rb");
    if (!in || std::fread(order.data(), 4, order.size(), in) != order.size())
        throw std::runtime_error("cannot read " + o.order_file);
    std::fclose(in);

    if (!o.decoder.empty()) {
        setenv("LOGGOPSIM_DECODER", o.decoder.c_str(), 1);
        if (!o.jit_cache.empty()) setenv("LOGGOPSIM_JIT_CACHE", o.jit_cache.c_str(), 1);
    }
    evict_cpu_caches(); // allocates its buffer ahead of the first memory reading
    const auto mapped_kb = [] { return status_kb("RssFile:") + status_kb("RssShmem:"); }; // files on tmpfs
    const auto anon0 = status_kb("RssAnon:"), mapped0 = mapped_kb();
    auto start = now_ns();
    auto format = open_format(o);
    const auto setup = now_ns() - start;

    std::ostringstream out;
    out << "{\"tool\":\"formats_access\",\"format\":\"" << o.format << "\",\"order\":\"" << o.order
        << "\",\"total_records\":" << total << ",\"records\":" << count << ",\"setup_ns\":" << setup
        << ",\"cache_used\":\"" << format->info.cache_used << "\",\"cache_bytes\":" << format->info.cache_bytes
        << ",\"reps\":[";
    std::uint64_t first = 0;
    for (int rep = 0; rep < o.warmup + o.reps; ++rep) {
        format->reset();
        evict_cpu_caches();
        std::uint64_t checksum = 0;
        start = now_ns();
        for (std::uint64_t k = 0; k < count; ++k) checksum += format->decode(order[2 * k], order[2 * k + 1]);
        const auto ns = now_ns() - start;
        if (rep == 0) first = checksum;
        else if (checksum != first) throw std::runtime_error("checksum differs between repetitions");
        out << (rep ? "," : "") << "{\"warmup\":" << (rep < o.warmup ? "true" : "false") << ",\"decode_ns\":" << ns
            << "}";
    }
    const auto anon = status_kb("RssAnon:"), mapped = mapped_kb();
    char hex[32];
    std::snprintf(hex, sizeof hex, "%016" PRIx64, first);
    out << "],\"anon_kb\":" << (anon > anon0 ? anon - anon0 : 0)
        << ",\"mapped_kb\":" << (mapped > mapped0 ? mapped - mapped0 : 0) << ",\"checksum\":\"" << hex << "\"}";
    std::puts(out.str().c_str());
    return 0;
}

} // namespace

int main(int argc, char** argv) try {
    return run_access(argc, argv);
} catch (const std::exception& error) {
    std::fprintf(stderr, "formats_access: %s\n", error.what());
    return 1;
}
