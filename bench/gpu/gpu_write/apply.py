#!/usr/bin/env python3
"""Add the GPU write pass to a copy of feature/disk-scan-conversion (CUDA builds only).

Usage: apply.py SOURCE_ROOT   (the checkout's root, which holds src/LogGOPSim)

Also applies bench/gpu/scan_marks.py (timing marks). The patched txt2bin runs passes on the GPU
when TXT2BIN_GPU_WRITE is set and the input was scanned (--read scan-gpu, scan-cpu or auto, in
memory or to disk):
  TXT2BIN_GPU_WRITE=1    write pass: GpuWritePass.cu packs every rank's records, dependency
                         appendix and root indices; the branch's TraceWriter writes them
  TXT2BIN_GPU_WRITE=all  also the statistics and dictionary passes, from every field's distinct
                         values (found on the GPU; see GpuConversion in GLUE below)
  TXT2BIN_GPU_WRITE=resident
                         as all, and with --read scan-gpu the columns stay on the GPU: the CUDA scan
                         hands its column buffers over instead of copying them back, builds the
                         dependency lists on the GPU (ScanDevice::keep_columns), and copies only the
                         last line end in instead of every line's slot; other read modes as all
  TXT2BIN_GPU_WRITE=batched
                         for traces larger than the GPU's memory: as resident, but with --read
                         scan-gpu the text is cut between ranks into batches that fit (BatchScan.hpp);
                         TXT2BIN_GPU_BATCH=MiB sets their size. If it fails, the branch's scan to
                         disk on CPU threads takes over, with a warning
TXT2BIN_GPU_WINDOW=MiB (with --read scan-gpu, any TXT2BIN_GPU_WRITE): the CUDA scan copies the
text in windows of that size and counts the line ends of window k while window k+1 is copied.
TXT2BIN_GPU_TOUCH=1 (likewise): the CPU maps the text's pages before the copy. For GPUs that read
pageable memory through the CPU's page tables (GB10), where a copy of untouched pages may fault on each.
The file must be byte-identical to the CPU passes'. Without the variable, txt2bin is the branch's.
Experiment only; idempotent; fails if an anchor is missing.
"""
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent

GLUE = r'''
// GPU passes (bench/gpu/gpu_write, not upstream), chosen by TXT2BIN_GPU_WRITE:
//   1    the write pass packs every rank on the GPU from the scanned columns
//   all  also the statistics and dictionary passes: the input is scanned before them, its
//        columns go to the GPU once, and each pass observes every field's distinct values
//        (found once, on the GPU) instead of every node's values. The statistics depend only on
//        the set of values (ranges, wildcards, HyperLogLog sketches, collected values), so they
//        are the same.
//   batched
//        as all, for traces larger than the GPU's memory: the input is scanned on the GPU batch by
//        batch (BatchScan.hpp), which finds each batch's distinct values, and packed batch by batch
// All need a scanned input (--read scan-gpu, scan-cpu or auto, in memory or on disk); otherwise
// the passes run on CPU threads as without the variable, with a warning.
class GpuConversion {
public:
    static std::unique_ptr<GpuConversion> start(RankSource& source,
                                                const std::vector<traceschema::FieldValueInfo>& custom_fields,
                                                bool self_describing) {
        const char* requested = std::getenv("TXT2BIN_GPU_WRITE");
        if (!self_describing || !requested || !*requested) return nullptr;
        std::unique_ptr<GpuConversion> gpu(new GpuConversion(source, custom_fields));
        if (traceschema::gpu_write::batches_requested()) {
            auto& batches = traceschema::gpu_write::scanned_batches();
            if (!source.scan_before_passes() || batches.first_ranks.empty()) {
                std::fprintf(stderr, "Warning: TXT2BIN_GPU_WRITE=batched needs --read scan-gpu and an input it can scan; "
                                     "the passes run on CPU threads.\n");
                return nullptr;
            }
            gpu->first_ranks_ = batches.first_ranks;
            gpu->distinct_ = std::move(batches.distinct);
            gpu->session_ = std::move(batches.session);
            gpu->analyses_ = true;
            scan_marks::mark("gpu.uploaded");
            return gpu;
        }
        if (std::string_view(requested) == "all" || std::string_view(requested) == "resident") {
            if (const auto* trace = source.scan_before_passes()) {
                namespace gw = traceschema::gpu_write;
                auto& resident = gw::resident_scan();
                const auto all = gw::get_rank_range(*trace, 0, trace->num_ranks, !resident.filled);
                gpu->session_ = resident.filled ? std::make_unique<gw::Session>(resident, all.columns)
                                                : std::make_unique<gw::Session>(all.columns);
                gpu->analyses_ = true;
                scan_marks::mark("gpu.uploaded");
            } else {
                std::fprintf(stderr, "Warning: TXT2BIN_GPU_WRITE needs a scanned input; the passes run on CPU threads.\n");
            }
        }
        return gpu;
    }

    [[nodiscard]] bool analyses() const { return analyses_; }

    // A statistics or dictionary pass: every rank's totals, then every field's distinct values.
    std::uint32_t analyse(TraceAnalysis& statistics) {
        const auto& trace = *source_.get_scanned_trace();
        namespace gw = traceschema::gpu_write;
        if (distinct_.empty()) {
            auto& distinct = distinct_.emplace_back(gw::standard_field_count + custom_fields_.size());
            for (std::uint32_t index = 0; index < distinct.size(); ++index) {
                const auto source = index < gw::standard_field_count ? index + 1 : gw::custom_source + (index - gw::standard_field_count);
                session_->distinct_values(source, distinct[index].values, distinct[index].wildcard);
            }
            scan_marks::mark("gpu.distinct");
        }
        for (std::uint32_t rank = 0; rank < trace.num_ranks; ++rank)
            statistics.finish_rank(trace.get_node_count(rank), trace.rank_root_counts[rank],
                                   trace.rank_first_entries[rank + 1] - trace.rank_first_entries[rank]);
        // A value that several batches have is observed several times, which changes nothing.
        for (const auto& distinct : distinct_) {
            for (std::uint32_t index = 0; index < gw::standard_field_count; ++index) {
                const auto id = static_cast<traceschema::FieldId>(index + 1);
                if (distinct[index].wildcard) statistics.observe_wildcard(id);
                for (const auto value : distinct[index].values) statistics.observe(id, value);
            }
            for (std::size_t custom = 0; custom < custom_fields_.size(); ++custom) {
                const bool is_signed = trace.custom_types.at(custom) == traceschema::FieldType::SignedInteger;
                for (const auto bits : distinct[gw::standard_field_count + custom].values)
                    statistics.observe_custom_value(custom, is_signed ? traceschema::FieldValue(static_cast<std::int64_t>(bits))
                                                                      : traceschema::FieldValue(bits));
            }
        }
        return trace.num_ranks;
    }

    // The write pass; false if the input was not scanned (the caller then writes on CPU threads).
    bool write(const TraceAnalysis& statistics, const traceschema::RecordLayout& schema, std::uint32_t num_ranks,
               const char* path) {
        namespace gw = traceschema::gpu_write;
        const auto* trace = source_.get_scanned_trace();
        if (!trace) {
            std::fprintf(stderr, "Warning: TXT2BIN_GPU_WRITE needs a scanned input; writing on CPU threads.\n");
            return false;
        }
        std::vector<gw::Field> fields;
        for (const auto& field : schema.fields) {
            gw::Field gpu{};
            if (const auto* id = std::get_if<traceschema::FieldId>(&field.field)) gpu.source = static_cast<std::uint32_t>(*id);
            else {
                const auto found = std::ranges::find(custom_fields_, field.field, &traceschema::FieldValueInfo::field);
                if (found == custom_fields_.end())
                    throw std::invalid_argument("Undeclared node field '" + std::get<std::string>(field.field) + "'");
                gpu.source = gw::custom_source + static_cast<std::uint32_t>(found - custom_fields_.begin());
            }
            gpu.bit_width = field.bit_width;
            gpu.bit_offset = field.bit_offset;
            gpu.is_signed = field.type == traceschema::FieldType::SignedInteger;
            gpu.has_wildcard = field.encoding.has_wildcard();
            gpu.wildcard_code = field.encoding.get_wildcard_code().value_or(0);
            gpu.maximum_code = field.encoding.get_maximum_code();
            if (const auto* dictionary = field.encoding.get_dictionary()) {
                gpu.dictionary = 1;
                gpu.values = dictionary->values->data();
                gpu.value_count = dictionary->values->size();
            } else gpu.base = traceschema::integer_to_bits(field.encoding.get_offset()->value_base);
            fields.push_back(gpu);
        }
        const auto record_bytes = schema.get_record_size_bytes();
        const auto index_bits = statistics.get_node_index_bits();
        std::vector<char> buffer(std::size_t{1} << 20);
        std::ofstream output;
        output.rdbuf()->pubsetbuf(buffer.data(), static_cast<std::streamsize>(buffer.size()));
        output.open(path, std::ios::binary | std::ios::trunc);
        if (!output) throw std::invalid_argument("Cannot open binary output file");
        traceschema::TraceWriter writer(output, schema, num_ranks, index_bits, custom_fields_);
        if (first_ranks_.empty()) first_ranks_ = {0, num_ranks}; // One batch: the whole trace.
        gw::Times times;
        std::uint64_t packed_bytes = 0;
        std::vector<std::byte> packed;
        for (std::size_t batch = 0; batch + 1 < first_ranks_.size(); ++batch) {
            const auto first_rank = first_ranks_[batch], last_rank = first_ranks_[batch + 1];
            std::vector<gw::RankSlice> slices(last_rank - first_rank);
            std::uint64_t offset = 0;
            for (auto rank = first_rank; rank < last_rank; ++rank) {
                const std::uint64_t nodes = trace->get_node_count(rank);
                if (nodes > 0 && std::bit_width(nodes - 1) > index_bits)
                    throw std::invalid_argument("Node index width cannot represent this rank");
                const auto entries = static_cast<std::uint32_t>(trace->rank_first_entries[rank + 1] - trace->rank_first_entries[rank]);
                auto& slice = slices[rank - first_rank];
                slice.records = offset;
                slice.appendix = offset + nodes * record_bytes;
                slice.roots = slice.appendix + traceschema::bit_packing::calculate_index_array_size_bytes(entries, index_bits);
                slice.end = slice.roots + traceschema::bit_packing::calculate_index_array_size_bytes(trace->rank_root_counts[rank], index_bits);
                offset = slice.end;
            }
            // The columns are on the GPU already, except without TXT2BIN_GPU_WRITE=all or resident
            // and with several batches.
            if (!session_)
                session_ = std::make_unique<gw::Session>(gw::get_rank_range(*trace, first_rank, last_rank, true).columns,
                                                         fields.data(), fields.size());
            if (packed.size() < offset) packed.resize(offset);
            session_->pack(fields.data(), fields.size(), record_bytes, index_bits, slices.data(), packed.data());
            times.upload_ms += session_->times.upload_ms;
            times.distinct_ms += session_->times.distinct_ms;
            times.kernels_ms += session_->times.kernels_ms;
            times.download_ms += session_->times.download_ms;
            packed_bytes += offset;
            if (first_ranks_.size() > 2) session_.reset(); // Makes room for the next batch.
            scan_marks::mark("gpu.write_packed");

            for (auto rank = first_rank; rank < last_rank; ++rank) {
                const auto& slice = slices[rank - first_rank];
                traceschema::PackedRankData data{
                    std::vector<std::byte>(packed.begin() + static_cast<std::ptrdiff_t>(slice.records),
                                           packed.begin() + static_cast<std::ptrdiff_t>(slice.end)),
                    static_cast<std::size_t>(slice.appendix - slice.records),
                    static_cast<std::uint32_t>(trace->rank_first_entries[rank + 1] - trace->rank_first_entries[rank]),
                    static_cast<std::size_t>(slice.roots - slice.records), trace->rank_root_counts[rank]};
                writer.write_packed_rank(data, trace->get_node_count(rank));
            }
            if (first_ranks_.size() > 2) scan_marks::mark("batch.written");
        }
        writer.finish();
        output.close();
        if (!output) throw std::runtime_error("Failed to close binary output file");
        if (std::getenv("TXT2BIN_SCAN_MARKS"))
            std::fprintf(stderr, "GPUWRITE upload_ms %.3f distinct_ms %.3f kernels_ms %.3f download_ms %.3f bytes %llu batches %zu\n",
                         times.upload_ms, times.distinct_ms, times.kernels_ms, times.download_ms,
                         static_cast<unsigned long long>(packed_bytes), first_ranks_.size() - 1);
        return true;
    }

private:
    GpuConversion(RankSource& source, const std::vector<traceschema::FieldValueInfo>& custom_fields)
        : source_(source), custom_fields_(custom_fields) {}

    RankSource& source_;
    const std::vector<traceschema::FieldValueInfo>& custom_fields_;
    std::unique_ptr<traceschema::gpu_write::Session> session_;
    bool analyses_ = false; // TXT2BIN_GPU_WRITE=all, resident or batched, with a scanned input
    // By batch (one without batches): the standard fields by FieldId - 1, then the custom fields.
    std::vector<std::vector<traceschema::gpu_write::DistinctValues>> distinct_;
    std::vector<std::uint32_t> first_ranks_; // By batch, plus one past the last.
};

'''

INCLUDES = ('#include "conversion/goal_scan/cuda/GpuWritePass.hpp"\n'
            '#include "conversion/goal_scan/BatchScan.hpp"\n'
            '#include "conversion/goal_scan/ScannedTrace.hpp"\n'
            '#include "binary_writing/RankPacking.hpp"\n'
            '#include "trace_format/BinaryIO.hpp"\n'
            '#include "trace_format/OffsetEncoding.hpp"\n'
            '#include <algorithm>\n#include <bit>\n#include <memory>\n#include <string_view>\n')

# The windowed text upload (TXT2BIN_GPU_WINDOW, item 4), inserted into CudaScanDevice.cu.
WINDOW_KERNEL = r"""// bench/gpu/gpu_write: TXT2BIN_GPU_WINDOW=MiB copies the text in windows of that size on one
// stream and counts each window's line ends on another while the next window is copied (the
// scan's chunks are 4096 bytes, see ScanInput.hpp; a window is a whole number of chunks).
constexpr std::uint64_t window_chunk_size = 4096;

__global__ void count_line_ends_window(const scan_u8* text, scan_u32* counts, ScanParameters parameters,
                                       scan_u32 first, scan_u32 end) {
    const unsigned long long chunk = first + static_cast<unsigned long long>(blockIdx.x) * blockDim.x + threadIdx.x;
    if (chunk < end) scan_count_line_ends(static_cast<scan_u32>(chunk), text, counts, parameters);
}

// bench/gpu/gpu_write: TXT2BIN_GPU_TOUCH=1 maps the pages of the text (a mapped file) before the copy,
// so that a GPU using the CPU's page tables (GB10) does not fault on each. Only speed depends on it.
void touch_pages(HostArray text) {
    const char* value = std::getenv("TXT2BIN_GPU_TOUCH");
    if (!value || *value != '1' || text.bytes == 0) return;
#ifdef MADV_POPULATE_READ
    if (madvise(text.data, text.bytes, MADV_POPULATE_READ) != 0)
#endif
    {
        const auto* const bytes = static_cast<const volatile char*>(text.data);
        for (std::size_t offset = 0; offset < text.bytes; offset += 4096) static_cast<void>(bytes[offset]);
    }
    scan_marks::mark("gpu.text_touched");
}

std::size_t text_window_bytes() {
    const char* value = std::getenv("TXT2BIN_GPU_WINDOW");
    if (!value || !*value) return 0;
    return static_cast<std::size_t>(std::strtoull(value, nullptr, 10)) << 20;
}

void upload_and_count(HostArray text, std::size_t window, scan_u8* device_text, scan_u32* counts) {
    ScanParameters parameters{};
    parameters.text_size = text.bytes;
    parameters.chunk_size = window_chunk_size;
    const auto chunk_count = (text.bytes + window_chunk_size - 1) / window_chunk_size;
    parameters.chunk_count = static_cast<scan_u32>(chunk_count);
    cudaStream_t copies = nullptr, kernels = nullptr;
    cudaEvent_t copied = nullptr;
    check(cudaStreamCreateWithFlags(&copies, cudaStreamNonBlocking), "create a stream");
    check(cudaStreamCreateWithFlags(&kernels, cudaStreamNonBlocking), "create a stream");
    check(cudaEventCreateWithFlags(&copied, cudaEventDisableTiming), "create an event");
    const auto* host = static_cast<const scan_u8*>(text.data);
    for (std::size_t offset = 0; offset < text.bytes; offset += window) {
        const auto bytes = std::min(window, text.bytes - offset);
        check(cudaMemcpyAsync(device_text + offset, host + offset, bytes, cudaMemcpyHostToDevice, copies),
              "copy to the GPU");
        check(cudaEventRecord(copied, copies), "record an event");
        check(cudaStreamWaitEvent(kernels, copied, 0), "wait for an event");
        const auto first = offset / window_chunk_size;
        const auto end = std::min<std::uint64_t>((offset + bytes + window_chunk_size - 1) / window_chunk_size, chunk_count);
        const auto blocks = static_cast<unsigned>((end - first + 255) / 256);
        count_line_ends_window<<<blocks, 256, 0, kernels>>>(device_text, counts, parameters,
                                                             static_cast<scan_u32>(first), static_cast<scan_u32>(end));
        check(cudaGetLastError(), "start a kernel");
    }
    check(cudaStreamSynchronize(copies), "copy to the GPU");
    check(cudaStreamSynchronize(kernels), "run the kernels");
    cudaEventDestroy(copied);
    cudaStreamDestroy(copies);
    cudaStreamDestroy(kernels);
}

"""

PATCHES = {
    "CMakeLists.txt": [  # relative to src/
        ("  add_library(gpu_scan_device STATIC ${gpu_scan_source_dir}/cuda/CudaScanDevice.cu)\n",
         "  add_library(gpu_scan_device STATIC ${gpu_scan_source_dir}/cuda/CudaScanDevice.cu\n"
         "    ${gpu_scan_source_dir}/cuda/GpuWritePass.cu)  # bench/gpu/gpu_write\n"),
        ("  LogGOPSim/conversion/goal_scan/ScanInput.cpp LogGOPSim/conversion/goal_scan/DiskScan.cpp\n",
         "  LogGOPSim/conversion/goal_scan/ScanInput.cpp LogGOPSim/conversion/goal_scan/DiskScan.cpp\n"
         "  LogGOPSim/conversion/goal_scan/BatchScan.cpp\n"),
    ],
    "LogGOPSim/conversion/RankSource.hpp": [
        ("    [[nodiscard]] std::string describe() const;\n",
         "    [[nodiscard]] std::string describe() const;\n"
         "    // bench/gpu/gpu_write: the scanned columns once a scan succeeded, else nullptr.\n"
         "    [[nodiscard]] const ScannedTrace* get_scanned_trace() const { return scanned_ ? &*scanned_ : nullptr; }\n"
         "    // bench/gpu/gpu_write: runs the scan the first pass would run, now; the columns, or nullptr\n"
         "    // if there is no scan or it failed (the passes then parse, as they would have).\n"
         "    const ScannedTrace* scan_before_passes() {\n"
         "        if (passes_ == 0 && !scanned_ && scan_) {\n"
         "            scan();\n"
         "            if (scanned_) passes_ = 1;\n"
         "            else scan_.reset(); // the first pass must not scan again\n"
         "        }\n"
         "        return get_scanned_trace();\n"
         "    }\n"),
    ],
    "LogGOPSim/conversion/RankSource.cpp": [
        ('#include "conversion/goal_scan/GoalScan.hpp"\n',
         '#include "conversion/goal_scan/GoalScan.hpp"\n#include "conversion/goal_scan/BatchScan.hpp"  // bench/gpu/gpu_write\n'),
        ("    if (rereadable_ && scan_->force_disk) {\n",
         "    if (rereadable_ && gpu_write::batches_requested() && scan_->processor == ScanProcessor::Gpu && !scan_->force_disk) {\n"
         "        // bench/gpu/gpu_write: TXT2BIN_GPU_WRITE=batched.\n"
         "        scanned = gpu_write::scan_goal_in_batches(path_, custom_fields_, spool_directory_, memory_limit_);\n"
         "        if (!scanned) {\n"
         "            scan_failure_ = std::move(scanned.error().message);\n"
         "            std::fprintf(stderr, \"Warning: %s; scanning to disk on CPU threads instead.\\n\", scan_failure_->c_str());\n"
         "            scanned = scan_to_disk();\n"
         "        }\n"
         "    } else if (rereadable_ && scan_->force_disk) {\n"),
    ],
    "LogGOPSim/conversion/goal_scan/ScanDevice.hpp": [
        ("    virtual std::uint32_t read_operations(const ScanParameters& parameters, const OperationStep& step) = 0;\n",
         "    virtual std::uint32_t read_operations(const ScanParameters& parameters, const OperationStep& step) = 0;\n"
         "    // bench/gpu/gpu_write: true if the device kept the operation step's columns (not copied\n"
         "    // back) and built the dependency lists itself; root_counts (num_ranks) gets each rank's roots.\n"
         "    virtual bool keep_columns(const std::uint64_t* /*rank_first_operations*/,\n"
         "                              const std::uint64_t* /*rank_first_dependencies*/, std::uint32_t /*num_ranks*/,\n"
         "                              std::uint32_t* /*root_counts*/) {\n"
         "        return false;\n"
         "    }\n"),
    ],
    "LogGOPSim/conversion/goal_scan/cuda/CudaScanDevice.cu": [
        ('#include "conversion/goal_scan/ScanDevice.hpp"\n',
         '#include "conversion/goal_scan/ScanDevice.hpp"\n#include "conversion/goal_scan/cuda/GpuWritePass.hpp"  // bench/gpu/gpu_write\n'),
        ("#include <stdexcept>\n", "#include <algorithm>\n#include <cstdlib>\n#include <stdexcept>\n\n#include <sys/mman.h>\n"),
        ("constexpr unsigned block_size = 256;\n", WINDOW_KERNEL + "constexpr unsigned block_size = 256;\n"),
        ("        text_ = DeviceArray(text);\n",
         "        text_size_ = text.bytes;\n"
         "        touch_pages(text);\n"
         "        if (const auto window = text_window_bytes(); window && text.bytes > window) {\n"
         "            // bench/gpu/gpu_write: copy window by window, counting each window's line ends\n"
         "            // while the next is copied; count_line_ends then only copies the counts back.\n"
         "            text_ = DeviceArray(text.bytes);\n"
         "            window_chunks_ = (text.bytes + window_chunk_size - 1) / window_chunk_size;\n"
         "            window_counts_ = DeviceArray(window_chunks_ * sizeof(scan_u32));\n"
         "            upload_and_count(text, window, text_.as<scan_u8>(), window_counts_.as<scan_u32>());\n"
         "        } else {\n"
         "            text_ = DeviceArray(text);\n"
         "        }\n"),
        ("        DeviceArray device_counts(counts.bytes);\n",
         "        if (window_counts_.as<void>() && parameters.chunk_size == window_chunk_size &&\n"
         "            parameters.chunk_count == window_chunks_ && parameters.text_size == text_size_) {  // bench/gpu/gpu_write\n"
         "            window_counts_.copy_to(counts);\n"
         "            window_counts_ = DeviceArray();\n"
         "            scan_marks::mark(\"gpu.count_done\");\n"
         "            return;\n"
         "        }\n"
         "        window_counts_ = DeviceArray();\n"
         "        DeviceArray device_counts(counts.bytes);\n"),
        ("    void copy_to(HostArray host) const {\n",
         "    void* release() { return std::exchange(data_, nullptr); }  // bench/gpu/gpu_write\n"
         "    void copy_to(HostArray host) const {\n"),
        ("        line_ends_ = DeviceArray(line_ends);\n",
         "        if (gpu_write::resident_requested() && line_ends.bytes >= sizeof(scan_u64)) {\n"
         "            // bench/gpu/gpu_write: the kernel writes every line end but a last one without '\\n',\n"
         "            // which the host set: copy only that.\n"
         "            line_ends_ = DeviceArray(line_ends.bytes);\n"
         "            const auto last = line_ends.bytes - sizeof(scan_u64);\n"
         "            check(cudaMemcpy(line_ends_.as<char>() + last, static_cast<const char*>(line_ends.data) + last,\n"
         "                             sizeof(scan_u64), cudaMemcpyHostToDevice), \"copy to the GPU\");\n"
         "        } else {\n"
         "            line_ends_ = DeviceArray(line_ends);\n"
         "        }\n"),
        ("        if (failed != SCAN_NO_FAILURE) return failed;\n",
         "        if (failed != SCAN_NO_FAILURE) return failed;\n"
         "        if (gpu_write::resident_requested()) {  // bench/gpu/gpu_write: the columns stay on the GPU\n"
         "            auto& kept = gpu_write::resident_scan();\n"
         "            kept.operation_count = parameters.operation_count;\n"
         "            kept.dependency_count = parameters.dependency_count;\n"
         "            kept.types = types.release();\n"
         "            kept.cpus = cpus.release();\n"
         "            kept.nics = nics.release();\n"
         "            kept.peers = peers.release();\n"
         "            kept.tags = tags.release();\n"
         "            kept.sizes = sizes.release();\n"
         "            kept.custom_values = custom_values.release();\n"
         "            kept.dependents = dependents.release();\n"
         "            kept.prerequisites = prerequisites.release();\n"
         "            kept.start_dependencies = start_dependencies.release();\n"
         "            kept.filled = true;\n"
         "            return failed;\n"
         "        }\n"),
        ("private:\n    DeviceArray text_, custom_names_, custom_ranges_, line_ends_;\n",
         "    bool keep_columns(const std::uint64_t* rank_first_operations, const std::uint64_t* rank_first_dependencies,\n"
         "                      std::uint32_t num_ranks, std::uint32_t* root_counts) override {  // bench/gpu/gpu_write\n"
         "        if (!gpu_write::resident_scan().filled) return false;\n"
         "        // The scan is over: make room for the lists.\n"
         "        text_ = DeviceArray();\n"
         "        line_ends_ = DeviceArray();\n"
         "        gpu_write::build_resident_lists(rank_first_operations, rank_first_dependencies, num_ranks, root_counts);\n"
         "        return true;\n"
         "    }\n\n"
         "private:\n    DeviceArray text_, custom_names_, custom_ranges_, line_ends_;\n"
         "    DeviceArray window_counts_;  // bench/gpu/gpu_write: TXT2BIN_GPU_WINDOW\n"
         "    std::uint64_t window_chunks_ = 0, text_size_ = 0;\n"),
    ],
    "LogGOPSim/conversion/goal_scan/GoalScan.cpp": [
        ("    collect_dependency_lists(trace, dependencies, {rank_first_dependencies.data(), trace.num_ranks + std::size_t{1}});\n",
         "    // bench/gpu/gpu_write: a device that kept the columns builds the dependency lists itself.\n"
         "    trace.rank_root_counts = PageArray<std::uint32_t>(trace.num_ranks);\n"
         "    if (device->keep_columns(trace.rank_first_operations.data(), rank_first_dependencies.data(), trace.num_ranks,\n"
         "                             trace.rank_root_counts.data())) {\n"
         "        trace.rank_first_entries = PageArray<std::uint64_t>(trace.num_ranks + std::size_t{1});\n"
         "        std::copy_n(rank_first_dependencies.data(), trace.num_ranks + std::size_t{1}, trace.rank_first_entries.data());\n"
         "    } else {\n"
         "        collect_dependency_lists(trace, dependencies, {rank_first_dependencies.data(), trace.num_ranks + std::size_t{1}});\n"
         "    }\n"),
    ],
    "LogGOPSim/txt2bin.cpp": [
        ('#include "conversion/TraceAnalysis.hpp"\n', '#include "conversion/TraceAnalysis.hpp"\n' + INCLUDES),
        ("// Packs the ranks on the source's threads, one packer each", GLUE.lstrip("\n") + "// Packs the ranks on the source's threads, one packer each"),
        ("    const auto num_ranks = run_analysis_pass(source, statistics, self_describing ? nullptr : args.output_arg,\n",
         "    // bench/gpu/gpu_write: TXT2BIN_GPU_WRITE (see GpuConversion).\n"
         "    const auto gpu = GpuConversion::start(source, custom_fields, self_describing);\n"
         "    const auto num_ranks = gpu && gpu->analyses() ? gpu->analyse(statistics)\n"
         "                         : run_analysis_pass(source, statistics, self_describing ? nullptr : args.output_arg,\n"),
        ('            run_analysis_pass(source, statistics, nullptr, "collected dictionaries of");\n',
         '            if (gpu && gpu->analyses()) gpu->analyse(statistics);\n'
         '            else run_analysis_pass(source, statistics, nullptr, "collected dictionaries of");\n'),
        ("    if (self_describing) write_self_describing(source, statistics, schema, num_ranks, custom_fields, args.output_arg);\n",
         "    if (self_describing && !(gpu && gpu->write(statistics, schema, num_ranks, args.output_arg)))\n"
         "        write_self_describing(source, statistics, schema, num_ranks, custom_fields, args.output_arg);\n"),
    ],
}


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1])
    subprocess.run([sys.executable, str(HERE.parent / "scan_marks.py"), str(root)], check=True)
    src = root / "src"
    cuda = src / "LogGOPSim" / "conversion" / "goal_scan" / "cuda"
    for name in ("GpuWritePass.hpp", "GpuWritePass.cu"):
        shutil.copyfile(HERE / name, cuda / name)
    for name in ("BatchScan.hpp", "BatchScan.cpp"):
        shutil.copyfile(HERE / name, cuda.parent / name)
    for name, edits in PATCHES.items():
        path = src / name
        text = path.read_text(encoding="utf-8")
        if "gpu_write" in text:
            continue  # already patched
        for anchor, replacement in edits:
            if text.count(anchor) != 1:
                raise SystemExit(f"{name}: anchor found {text.count(anchor)} times: {anchor[:80]!r}")
            text = text.replace(anchor, replacement)
        path.write_text(text, encoding="utf-8")
    print(f"GPU write pass added to {src}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
