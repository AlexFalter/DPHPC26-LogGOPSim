// Reading single operations from a legacy trace that stays compressed (seekable zstd), against reading
// the raw file and the version-4 file (bench/formats/seekable_bench.py builds and runs this).
//
// usage: seekable_bench --compress IN OUT --frame BYTES --level L
//        seekable_bench --legacy FILE --write-order OUT --order seq|random|topo [--seed S]
//        seekable_bench --legacy FILE --order-file FILE [--records N] [--reps R] [--warmup W]
//          and one of  --reader own|simulator                          the raw legacy file
//                      --compressed FILE --cache one|two|rank|tworank  the legacy file in seekable zstd
//                      --v4 FILE --decoder plan|jit|auto --jit-cache DIR   the version-4 file
//
// The seekable format is contrib/seekable_format of zstd: independent frames of --frame input bytes and
// a table of their sizes (no frame checksums). The frames cut records and dependency lists wherever the
// byte count falls; both are put together from the neighbouring frames.
//
// A node is read as LogGOPSim's legacy reader reads it: the 39-byte record and both dependent lists from
// the rank's appendix, hashed into the checksum of bench/micro/decode_bench.cpp, in its orders (this file
// includes that one, so both are the same code). An order is computed once per trace from the legacy file
// (--write-order: pairs of rank and index, 32 bits each) and read by every variant (--order-file), so all
// read exactly the same sequence; --records takes its first N entries (0 = all). --reader own parses the
// bytes here, over the raw mapping (the control) or over the frame cache; --reader simulator reads the raw
// file through LogGOPSimAdapter, as bench_decode_micro's variant "legacy".
//
// The version-4 file is read through LogGOPSimAdapter of the build's libtrace_schema.a, the call the
// simulator makes. plan interprets the layout. jit: the decoder is compiled with the C compiler into the
// empty --jit-cache before the timed part; compile_ns = opening with the empty cache minus opening again
// with the filled one, setup_ns = the latter. auto: every repetition opens a new reader, which starts as
// plan and, for traces of at least 65,536 records, compiles in the background (LLVM ORC) from the start;
// smaller traces stay plan.
//
// Frame cache: whole decompressed frames in fixed slots; a slot holds the last frame put into it.
//   one      1 slot          two      1 slot for records, 1 for dependency lists
//   rank     1 slot per rank           tworank  2 slots per rank (records, dependency lists)
// The cache is empty at the start of every repetition. memory_bytes = slots * frame size + the seek table
// (16 bytes per frame); the decompression context and the mapped compressed file (in the page cache,
// compressed_bytes) come on top. The raw variants keep the whole file in the page cache instead.
//
// Time: CLOCK_MONOTONIC_RAW around the loop over the order (decoding, decompression and checksum); setup
// (reading the rank table, or opening the file) is apart. Mappings are populated before the timed part;
// the CPU caches are emptied before every repetition, so the files are read from memory.
// Prints one JSON object.

#define main decode_bench_main
#include "../micro/decode_bench.cpp"
#undef main

#include <zstd.h>
#include <zstd_seekable.h>

namespace {

struct Mapping {
    const std::byte* data = nullptr;
    std::size_t size = 0;
    explicit Mapping(const std::string& path) {
        pretouch(path);
        const int fd = open(path.c_str(), O_RDONLY);
        if (fd < 0) throw std::runtime_error("cannot open " + path);
        size = file_size(path);
        void* map = mmap(nullptr, size, PROT_READ, MAP_PRIVATE | MAP_POPULATE, fd, 0);
        close(fd);
        if (map == MAP_FAILED) throw std::runtime_error("mmap failed");
        data = static_cast<const std::byte*>(map);
    }
    Mapping(const Mapping&) = delete;
    ~Mapping() { munmap(const_cast<std::byte*>(data), size); }
};

std::size_t check_zstd(std::size_t code, const char* what) {
    if (ZSTD_isError(code)) throw std::runtime_error(std::string(what) + ": " + ZSTD_getErrorName(code));
    return code;
}

int compress_file(const std::string& in, const std::string& out, unsigned frame, int level) {
    const Mapping input(in);
    auto* stream = ZSTD_seekable_createCStream();
    check_zstd(ZSTD_seekable_initCStream(stream, level, 0, frame), "init");
    std::FILE* file = std::fopen(out.c_str(), "wbx");
    if (!file) throw std::runtime_error("cannot create " + out + " (it must not exist)");
    std::vector<char> buffer(ZSTD_CStreamOutSize());
    ZSTD_inBuffer source{input.data, input.size, 0};
    const auto write = [&](const ZSTD_outBuffer& target) {
        if (std::fwrite(target.dst, 1, target.pos, file) != target.pos) throw std::runtime_error("write failed");
    };
    while (source.pos < source.size) {
        ZSTD_outBuffer target{buffer.data(), buffer.size(), 0};
        check_zstd(ZSTD_seekable_compressStream(stream, &target, &source), "compress");
        write(target);
    }
    for (std::size_t left = 1; left != 0;) {
        ZSTD_outBuffer target{buffer.data(), buffer.size(), 0};
        left = check_zstd(ZSTD_seekable_endStream(stream, &target), "end");
        write(target);
    }
    if (std::fclose(file) != 0) throw std::runtime_error("write failed");
    ZSTD_seekable_freeCStream(stream);
    return 0;
}

enum class Part { records = 0, dependencies = 1 };

// Bytes of the raw file, without copying.
class RawSource {
public:
    explicit RawSource(const std::string& path) : file_(path) {}
    const std::byte* fetch(std::uint64_t offset, std::size_t size, std::uint32_t, Part, std::vector<std::byte>&) {
        if (offset + size > file_.size) throw std::runtime_error("read behind the end of the trace");
        return file_.data + offset;
    }
    void reset() {}
    std::uint64_t decompressed_frames = 0;

private:
    Mapping file_;
};

// Bytes of the raw file, out of decompressed frames of the seekable file.
class FrameSource {
public:
    FrameSource(const std::string& path, const std::string& cache, std::uint32_t ranks)
        : file_(path), context_(ZSTD_createDCtx()), cache_(cache) {
        auto* table = ZSTD_seekable_create();
        check_zstd(ZSTD_seekable_initBuff(table, file_.data, file_.size), "seek table");
        const auto count = ZSTD_seekable_getNumFrames(table);
        frames_.reserve(count);
        for (unsigned i = 0; i < count; ++i) {
            frames_.push_back({ZSTD_seekable_getFrameCompressedOffset(table, i),
                               check_zstd(ZSTD_seekable_getFrameCompressedSize(table, i), "frame size"),
                               check_zstd(ZSTD_seekable_getFrameDecompressedSize(table, i), "frame size")});
            if (i == 0) frame_ = frames_[0].size;
            if (frames_[i].size > frame_ || (i + 1 < count && frames_[i].size != frame_))
                throw std::runtime_error("frames of different sizes");
            raw_size_ += frames_[i].size;
        }
        ZSTD_seekable_free(table);
        if (frames_.empty()) throw std::runtime_error("no frames");
        std::size_t slots;
        if (cache == "one") slots = 1;
        else if (cache == "two") slots = 2;
        else if (cache == "rank") slots = ranks;
        else if (cache == "tworank") slots = std::size_t{2} * ranks;
        else throw std::runtime_error("unknown cache " + cache);
        per_part_ = cache == "two" || cache == "tworank";
        per_rank_ = cache == "rank" || cache == "tworank";
        slots_.resize(slots);
        for (auto& slot : slots_) slot.bytes.resize(frame_); // allocated and touched before any timing
    }
    ~FrameSource() { ZSTD_freeDCtx(context_); }

    void reset() {
        for (auto& slot : slots_) slot.frame = none;
        decompressed_frames = 0;
    }
    std::uint64_t memory_bytes() const { return slots_.size() * frame_ + 16 * frames_.size(); }
    std::uint64_t compressed_bytes() const { return file_.size; }
    std::uint64_t raw_size() const { return raw_size_; }
    std::size_t slot_count() const { return slots_.size(); }
    std::uint64_t frame_bytes() const { return frame_; }

    // Copies size bytes at offset of the raw file into buffer.
    const std::byte* fetch(std::uint64_t offset, std::size_t size, std::uint32_t rank, Part part,
                           std::vector<std::byte>& buffer) {
        if (offset + size > raw_size_) throw std::runtime_error("read behind the end of the trace");
        if (buffer.size() < size) buffer.resize(size);
        std::size_t index = per_rank_ ? rank : 0;
        if (per_part_) index = index * 2 + static_cast<std::size_t>(part);
        for (std::size_t done = 0; done < size;) {
            const auto number = (offset + done) / frame_;
            const auto within = (offset + done) % frame_;
            const auto& slot = load(index, number);
            const auto take = std::min<std::size_t>(size - done, frames_[number].size - within);
            std::memcpy(buffer.data() + done, slot.bytes.data() + within, take);
            done += take;
        }
        return buffer.data();
    }

    std::uint64_t decompressed_frames = 0;

private:
    static constexpr std::uint64_t none = ~std::uint64_t{0};
    struct Frame { std::uint64_t offset; std::size_t compressed, size; };
    struct Slot { std::uint64_t frame = none; std::vector<std::byte> bytes; };

    const Slot& load(std::size_t index, std::uint64_t number) {
        auto& slot = slots_[index];
        if (slot.frame != number) {
            const auto& frame = frames_[number];
            const auto size = check_zstd(ZSTD_decompressDCtx(context_, slot.bytes.data(), slot.bytes.size(),
                                                             file_.data + frame.offset, frame.compressed),
                                         "decompress");
            if (size != frame.size) throw std::runtime_error("frame of an unexpected size");
            slot.frame = number;
            ++decompressed_frames;
        }
        return slot;
    }

    Mapping file_;
    ZSTD_DCtx* context_;
    std::string cache_;
    std::vector<Frame> frames_;
    std::vector<Slot> slots_;
    std::uint64_t frame_ = 0, raw_size_ = 0;
    bool per_part_ = false, per_rank_ = false;
};

// A dependency list of 32-bit indices at any alignment.
struct IndexList {
    const std::byte* data;
    std::size_t count;
    struct iterator {
        const std::byte* at;
        std::uint32_t operator*() const { std::uint32_t v; std::memcpy(&v, at, 4); return v; }
        iterator& operator++() { at += 4; return *this; }
        bool operator!=(const iterator& other) const { return at != other.at; }
    };
    std::size_t size() const { return count; }
    iterator begin() const { return {data}; }
    iterator end() const { return {data + 4 * count}; }
};

template<class T> T load_value(const std::byte* at) {
    T value;
    std::memcpy(&value, at, sizeof value);
    return value;
}

// The legacy layout (src/format/LegacyFormat.hpp) over a source of bytes.
template<class Source>
class LegacyBytes {
public:
    explicit LegacyBytes(Source& source, std::uint32_t rank_count) : source_(source) {
        source_.reset();
        const auto* head = source_.fetch(0, 14, 0, Part::records, record_);
        if (load_value<std::uint64_t>(head) != 4223 || load_value<std::uint32_t>(head + 8) != rank_count)
            throw std::runtime_error("not the legacy trace of the order");
        for (std::uint32_t r = 0; r < rank_count; ++r) {
            const auto begin = load_value<std::uint64_t>(source_.fetch(14 + 16ull * r, 8, 0, Part::records, record_)) + 8;
            const auto* prefix = source_.fetch(begin, 8, r, Part::records, record_);
            const auto nodes = load_value<std::uint32_t>(prefix), roots = load_value<std::uint32_t>(prefix + 4);
            const auto records = begin + 8 + 4ull * roots;
            ranks_.push_back({records, records + 39ull * nodes, nodes});
        }
        source_.reset();
    }

    std::uint64_t decode(std::uint32_t rank, std::uint32_t index) {
        namespace layout = traceschema::legacy_format;
        const auto& at = ranks_.at(rank);
        if (index >= at.nodes) throw std::runtime_error("node index outside the rank");
        std::byte record[layout::record_bytes];
        std::memcpy(record, source_.fetch(at.records + 39ull * index, 39, rank, Part::records, record_), 39);
        const Fields f{load_value<std::uint8_t>(record + layout::type_offset),
                       load_value<std::uint32_t>(record + layout::peer_offset),
                       load_value<std::uint64_t>(record + layout::size_offset),
                       load_value<std::uint32_t>(record + layout::tag_offset),
                       load_value<std::uint8_t>(record + layout::cpu_field_offset),
                       load_value<std::uint8_t>(record + layout::nic_field_offset),
                       load_value<std::uint32_t>(record + layout::dependency_count_offset)};
        const auto list = [&](std::size_t offset, std::vector<std::byte>& buffer) {
            const auto count = load_value<std::uint32_t>(record + offset);
            const auto begin = load_value<std::uint32_t>(record + offset + 4);
            if (count == 0) return IndexList{nullptr, 0};
            return IndexList{source_.fetch(at.dependencies + 4ull * begin, 4ull * count, rank, Part::dependencies,
                                           buffer), count};
        };
        const auto finish = list(layout::finish_count_offset, finish_);
        const auto start = list(layout::start_count_offset, start_);
        return node_hash(rank, index, f, finish, start, true, false);
    }

private:
    struct Rank { std::uint64_t records, dependencies; std::uint32_t nodes; };
    Source& source_;
    std::vector<Rank> ranks_;
    std::vector<std::byte> record_, finish_, start_;
};

struct SeekOptions {
    std::string legacy, compressed, cache = "none", reader = "own", order = "seq", in, out;
    std::string write_order, order_file, v4, decoder, jit_cache;
    std::uint64_t records = 0, seed = 20261112;
    unsigned frame = 0;
    int level = 0, reps = 1, warmup = 1;
};

void write_order(const SeekOptions& options) {
    pretouch(options.legacy);
    AdapterReader reader(options.legacy);
    const auto order = build_order(reader, options.order, options.seed);
    std::vector<std::uint32_t> flat;
    flat.reserve(2 * order.size());
    for (const auto& [r, i] : order) { flat.push_back(r); flat.push_back(i); }
    std::FILE* file = std::fopen(options.write_order.c_str(), "wbx");
    if (!file) throw std::runtime_error("cannot create " + options.write_order + " (it must not exist)");
    if (std::fwrite(flat.data(), 4, flat.size(), file) != flat.size() || std::fclose(file) != 0)
        throw std::runtime_error("write failed");
    std::printf("{\"records\":%zu}\n", order.size());
}

// The first records entries of the order (0: all), and the number it has.
std::pair<Order, std::uint64_t> read_order(const std::string& path, std::uint64_t records) {
    const std::uint64_t total = file_size(path) / 8;
    const auto count = records && records < total ? records : total;
    std::vector<std::uint32_t> flat(2 * count);
    std::FILE* file = std::fopen(path.c_str(), "rb");
    if (!file || std::fread(flat.data(), 4, flat.size(), file) != flat.size())
        throw std::runtime_error("cannot read " + path);
    std::fclose(file);
    Order order(count);
    for (std::uint64_t i = 0; i < count; ++i) order[i] = {flat[2 * i], flat[2 * i + 1]};
    return {std::move(order), total};
}

// before() runs ahead of every repetition, outside the timed part.
template<class Before, class Decode>
std::string repeat(const SeekOptions& options, const Order& order, const std::uint64_t* frames, Before&& before,
                   Decode&& decode) {
    std::ostringstream out;
    std::uint64_t first = 0;
    out << "\"reps\":[";
    for (int rep = 0; rep < options.warmup + options.reps; ++rep) {
        before();
        evict_cpu_caches();
        std::uint64_t checksum = 0;
        const auto start = now_ns();
        for (const auto& [r, i] : order) checksum += decode(r, i);
        const auto ns = now_ns() - start;
        if (rep == 0) first = checksum;
        else if (checksum != first) throw std::runtime_error("checksum differs between repetitions");
        out << (rep ? "," : "") << "{\"rep\":" << rep << ",\"warmup\":" << (rep < options.warmup ? "true" : "false")
            << ",\"decode_ns\":" << ns << ",\"frames_decompressed\":" << (frames ? *frames : 0) << "}";
    }
    char hex[32];
    std::snprintf(hex, sizeof hex, "%016" PRIx64, first);
    out << "],\"checksum\":\"" << hex << "\"";
    return out.str();
}

int run(int argc, char** argv) {
    SeekOptions o;
    for (int i = 1; i < argc; ++i) {
        const std::string_view arg = argv[i];
        const auto value = [&]() -> std::string {
            if (i + 1 >= argc) throw std::runtime_error("missing value for " + std::string(arg));
            return argv[++i];
        };
        if (arg == "--compress") { o.in = value(); o.out = value(); }
        else if (arg == "--frame") o.frame = static_cast<unsigned>(std::stoul(value()));
        else if (arg == "--level") o.level = std::stoi(value());
        else if (arg == "--legacy") o.legacy = value();
        else if (arg == "--compressed") o.compressed = value();
        else if (arg == "--cache") o.cache = value();
        else if (arg == "--reader") o.reader = value();
        else if (arg == "--order") o.order = value();
        else if (arg == "--write-order") o.write_order = value();
        else if (arg == "--order-file") o.order_file = value();
        else if (arg == "--v4") o.v4 = value();
        else if (arg == "--decoder") o.decoder = value();
        else if (arg == "--jit-cache") o.jit_cache = value();
        else if (arg == "--records") o.records = std::stoull(value());
        else if (arg == "--reps") o.reps = std::stoi(value());
        else if (arg == "--warmup") o.warmup = std::stoi(value());
        else if (arg == "--seed") o.seed = std::stoull(value());
        else throw std::runtime_error("unknown argument " + std::string(arg));
    }
    if (!o.in.empty()) {
        if (!o.frame || !o.level) throw std::runtime_error("--compress needs --frame and --level");
        return compress_file(o.in, o.out, o.frame, o.level);
    }
    const bool v4 = !o.v4.empty();
    if (o.legacy.empty() || (o.order != "seq" && o.order != "random" && o.order != "topo"))
        throw std::runtime_error("bad arguments (see the top of seekable_bench.cpp)");
    if (!o.write_order.empty()) {
        write_order(o);
        return 0;
    }
    if (o.order_file.empty() || (o.reader != "own" && o.reader != "simulator") ||
        o.compressed.empty() != (o.cache == "none") || (o.reader == "simulator" && !o.compressed.empty()) ||
        (v4 && (!o.compressed.empty() || (o.decoder != "plan" && o.decoder != "jit" && o.decoder != "auto") ||
                o.jit_cache.empty())) || o.reps < 1 || o.warmup < 0)
        throw std::runtime_error("bad arguments (see the top of seekable_bench.cpp)");
    pretouch(o.legacy);
    const auto [order, total] = read_order(o.order_file, o.records);
    std::uint32_t ranks = 0;
    {
        std::FILE* file = std::fopen(o.legacy.c_str(), "rb");
        std::uint32_t head[3] = {};
        if (!file || std::fread(head, 4, 3, file) != 3 || head[0] != 4223 || head[1] != 0)
            throw std::runtime_error("not a legacy trace: " + o.legacy);
        std::fclose(file);
        ranks = head[2];
    }

    std::ostringstream out;
    out << "{\"tool\":\"seekable_bench\",\"order\":\"" << o.order << "\",\"cache\":\"" << o.cache
        << "\",\"ranks\":" << ranks << ",\"total_records\":" << total << ",\"records\":" << order.size()
        << ",\"raw_bytes\":" << file_size(o.legacy);
    const auto nothing = [] {};
    if (v4) {
        pretouch(o.v4);
        setenv("LOGGOPSIM_JIT_CACHE", o.jit_cache.c_str(), 1);
        setenv("LOGGOPSIM_ORC_REUSE", "0", 1);
        setenv("LOGGOPSIM_DECODER", o.decoder.c_str(), 1);
        std::unique_ptr<AdapterReader> reader;
        const auto open_v4 = [&] {
            reader.reset();
            const auto start = now_ns();
            reader = std::make_unique<AdapterReader>(o.v4);
            return now_ns() - start;
        };
        const auto first = open_v4();
        std::uint64_t setup = first, compile = 0;
        if (o.decoder == "jit") {
            setup = open_v4();
            compile = first > setup ? first - setup : 0;
        }
        if (reader->ranks() != ranks) throw std::runtime_error("the version-4 file is not of this trace");
        const auto runner = reader->runner();
        if (runner != o.decoder) throw std::runtime_error("asked for decoder " + o.decoder + ", got " + runner);
        const bool adaptive = o.decoder == "auto";
        out << ",\"reader\":\"v4-" << o.decoder << "\",\"setup_ns\":" << setup << ",\"compile_ns\":" << compile
            << ",\"v4_bytes\":" << file_size(o.v4) << ","
            << repeat(o, order, nullptr, [&] { if (adaptive) open_v4(); },
                      [&](auto r, auto i) { return reader->decode(r, i, true); });
    } else if (o.reader == "simulator") {
        const auto start = now_ns();
        AdapterReader reader(o.legacy);
        const auto setup = now_ns() - start;
        out << ",\"reader\":\"simulator\",\"setup_ns\":" << setup << ","
            << repeat(o, order, nullptr, nothing, [&](auto r, auto i) { return reader.decode(r, i, true); });
    } else if (o.compressed.empty()) {
        const auto start = now_ns();
        RawSource source(o.legacy);
        LegacyBytes<RawSource> bytes(source, ranks);
        const auto setup = now_ns() - start;
        out << ",\"reader\":\"own\",\"setup_ns\":" << setup << ","
            << repeat(o, order, nullptr, nothing, [&](auto r, auto i) { return bytes.decode(r, i); });
    } else {
        const auto start = now_ns();
        FrameSource source(o.compressed, o.cache, ranks);
        if (source.raw_size() != file_size(o.legacy))
            throw std::runtime_error("the compressed file is not of this trace");
        LegacyBytes<FrameSource> bytes(source, ranks);
        const auto setup = now_ns() - start;
        out << ",\"reader\":\"own\",\"setup_ns\":" << setup << ",\"frame_bytes\":" << source.frame_bytes()
            << ",\"slots\":" << source.slot_count() << ",\"memory_bytes\":" << source.memory_bytes()
            << ",\"compressed_bytes\":" << source.compressed_bytes() << ","
            << repeat(o, order, &source.decompressed_frames, [&] { source.reset(); },
                      [&](auto r, auto i) { return bytes.decode(r, i); });
    }
    out << "}";
    std::puts(out.str().c_str());
    return 0;
}

} // namespace

int main(int argc, char** argv) try {
    return run(argc, argv);
} catch (const std::exception& error) {
    std::fprintf(stderr, "seekable_bench: %s\n", error.what());
    return 1;
}
