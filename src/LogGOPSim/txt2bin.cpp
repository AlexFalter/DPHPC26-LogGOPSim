#include "conversion/ConverterConfig.hpp"
#include "conversion/RankSource.hpp"
#include "conversion/TraceAnalysis.hpp"
#include "binary_writing/LegacyTraceWriter.hpp"
#include "binary_writing/TraceWriter.hpp"
#include "txt2bin_cmdline.h"

#include <unistd.h>

#include <charconv>
#include <cstdio>
#include <cstdlib>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <memory>
#include <mutex>
#include <optional>
#include <string>
#include <string_view>
#include <utility>
#include <variant>
#include <vector>

using traceschema::AnyRankView;
using traceschema::RankSource;
using traceschema::TraceAnalysis;

// Collects field statistics, on the source's threads with one partial analysis each. If
// legacy_output is set, also writes that legacy trace; only the first pass parses the text, which
// it needs.
static std::uint32_t run_analysis_pass(RankSource& source, TraceAnalysis& statistics, const char* legacy_output,
                                       std::string_view phase) {
    std::vector<TraceAnalysis> partial(source.get_thread_count(), statistics);
    std::unique_ptr<traceschema::LegacyTraceWriter> legacy_writer;
    RankSource::Callbacks callbacks{
        .analyse_rank = [&](std::uint32_t, int thread, const AnyRankView& view) {
            std::visit([&](const auto& rank) { partial[thread].observe_rank_totals(rank); }, view);
        },
        .analyse_nodes = [&](std::uint32_t, int thread, const AnyRankView& view, traceschema::NodeRange nodes) {
            std::visit([&](const auto& rank) { partial[thread].observe_nodes(rank, nodes); }, view);
        },
    };
    if (legacy_output) {
        callbacks.finish = [&](std::uint32_t, const AnyRankView& view) {
            const auto& graph = std::get<traceschema::GoalRankView>(view).get_goal();
            if (!legacy_writer)
                legacy_writer = std::make_unique<traceschema::LegacyTraceWriter>(legacy_output, graph.GetNumRanks());
            legacy_writer->write_rank(graph);
        };
    }
    const auto num_ranks = source.read_all(callbacks, phase);
    for (const auto& part : partial) statistics.merge(part);
    if (legacy_writer) legacy_writer->finish();
    return num_ranks;
}

// Packs the ranks on the source's threads, one packer each (large ranks in pieces on several
// threads), and writes them in rank order.
static void write_self_describing(RankSource& source, const TraceAnalysis& statistics,
                                  const traceschema::RecordLayout& schema, std::uint32_t num_ranks,
                                  const std::vector<traceschema::FieldValueInfo>& custom_fields, const char* path) {
    // The stream's default buffer of a few KiB splits each packed rank into as many small writes,
    // which took 0.2 s instead of 0.02 s for the 94 MB of the Llama recording.
    std::vector<char> buffer(std::size_t{1} << 20);
    std::ofstream output;
    output.rdbuf()->pubsetbuf(buffer.data(), static_cast<std::streamsize>(buffer.size()));
    output.open(path, std::ios::binary | std::ios::trunc);
    if (!output) throw std::invalid_argument("Cannot open binary output file");
    const auto node_index_bits = statistics.get_node_index_bits();
    traceschema::TraceWriter writer(output, schema, num_ranks, node_index_bits, custom_fields);
    std::vector<traceschema::RankPacker> packers;
    for (int thread = 0; thread < source.get_thread_count(); ++thread)
        packers.emplace_back(schema, node_index_bits, custom_fields);
    // A rank's packed bytes live from the first of its pieces until it is written; its pieces
    // fill them on several threads.
    std::vector<traceschema::PackedRankData> packed(num_ranks);
    std::vector<std::once_flag> allocated(num_ranks);
    const auto get_packed = [&](std::uint32_t rank, int thread, const auto& view) -> traceschema::PackedRankData& {
        std::call_once(allocated[rank], [&] { packed[rank] = packers[thread].allocate(view); });
        return packed[rank];
    };
    source.read_all({
        .analyse_rank = [&](std::uint32_t rank, int thread, const AnyRankView& view) {
            std::visit([&](const auto& ranked) { packers[thread].pack_dependencies(ranked, get_packed(rank, thread, ranked)); },
                       view);
        },
        .analyse_nodes = [&](std::uint32_t rank, int thread, const AnyRankView& view, traceschema::NodeRange nodes) {
            std::visit([&](const auto& ranked) { packers[thread].pack_nodes(ranked, nodes, get_packed(rank, thread, ranked)); },
                       view);
        },
        .finish = [&](std::uint32_t rank, const AnyRankView& view) {
            const auto node_count = std::visit([](const auto& ranked) { return ranked.get_node_count(); }, view);
            writer.write_packed_rank(std::exchange(packed[rank], {}), node_count);
        },
    }, "written");
    writer.finish();
    output.close();
    if (!output) throw std::runtime_error("Failed to close binary output file");
}

// What the ranks being parsed, the scan's columns with --read=auto and the scan to disk may take,
// and what the dictionary pass may spend on collecting values: --memory-limit, by default a quarter
// of the physical memory.
static std::uint64_t get_memory_limit(const gengetopt_args_info& args) {
    if (args.memory_limit_given) {
        const std::string_view text = args.memory_limit_arg;
        std::uint64_t bytes = 0;
        const auto [end, error] = std::from_chars(text.data(), text.data() + text.size(), bytes);
        const std::string_view suffix(end, text.data() + text.size());
        const int shift = suffix.empty() ? 0 : suffix == "K" ? 10 : suffix == "M" ? 20 : suffix == "G" ? 30 : -1;
        if (error != std::errc{} || end == text.data() || shift < 0 || bytes == 0 || bytes > (~std::uint64_t{0} >> shift))
            throw std::invalid_argument("--memory-limit must be a positive number of bytes, optionally followed by K, M or G");
        return bytes << shift;
    }
    const auto pages = sysconf(_SC_PHYS_PAGES), page_size = sysconf(_SC_PAGE_SIZE);
    if (pages <= 0 || page_size <= 0) return std::uint64_t{1} << 30;
    return static_cast<std::uint64_t>(pages) * static_cast<std::uint64_t>(page_size) / 4;
}

// Reads a configuration file with read. An explicitly requested file must exist; the default
// file is optional, so an installed converter without the source tree uses fallback.
template<class Read, class Fallback>
static auto load_config(const char* requested_path, const char* default_path, std::string_view what,
                        Read read, Fallback fallback) {
    const auto* path = requested_path ? requested_path : default_path;
    std::ifstream file(path);
    if (!file) {
        if (!requested_path && !std::filesystem::exists(path)) return fallback();
        throw std::invalid_argument("Cannot open " + std::string(what) + ": " + path);
    }
    return read(file);
}

int main(int argc, char** argv) try {
    gengetopt_args_info args{};
    if (cmdline_parser(argc, argv, &args) != 0) return EXIT_FAILURE;
    std::error_code path_error;
    if (std::filesystem::equivalent(args.input_arg, args.output_arg, path_error))
        throw std::invalid_argument("Input and output must be different files");
    const bool self_describing = std::string_view(args.format_arg) == "self-describing";
    const auto default_encoding = traceschema::parse_encoding_mode(args.encoding_arg);
    const auto [standard_encodings, custom_fields] = load_config(
        args.config_given ? args.config_arg : nullptr, DEFAULT_CONFIG_PATH, "converter configuration TOML",
        [&](std::istream& file) { return traceschema::read_converter_config(file, default_encoding); },
        [&] { return traceschema::ConverterConfig{traceschema::create_standard_encoding_modes(default_encoding)}; });
    if (!self_describing && !custom_fields.empty())
        std::fprintf(stderr, "Custom values are parsed and reported; legacy output does not store them.\n");
    if (args.threads_arg < 0) throw std::invalid_argument("--threads must not be negative");
    const auto memory_limit = get_memory_limit(args);

    // Self-describing output takes several passes over the input (--read says how they read it);
    // legacy output takes one, which parses. A scan that cannot read the input falls back to
    // parsing once; --read=auto scans to disk if the scan's columns would not fit the memory limit.
    const std::string_view read = args.read_arg;
    if (args.temporary_directory_given && (!self_describing || read == "parse-each-pass"))
        throw std::invalid_argument("--temporary-directory needs self-describing output read without --read=parse-each-pass");
    std::optional<std::filesystem::path> spool_directory;
    if (self_describing && read != "parse-each-pass") {
        const auto output_directory = std::filesystem::path(args.output_arg).parent_path();
        spool_directory = args.temporary_directory_given ? std::filesystem::path(args.temporary_directory_arg)
                          : output_directory.empty()     ? std::filesystem::path(".")
                                                         : output_directory;
    }
    std::optional<traceschema::ScanRequest> scan;
    if (self_describing && read == "auto") scan = {.processor = traceschema::ScanProcessor::Cpu, .automatic = true};
    if (self_describing && read == "scan-cpu") scan = {.processor = traceschema::ScanProcessor::Cpu};
    if (self_describing && read == "scan-gpu") scan = {.processor = traceschema::ScanProcessor::Gpu};
    // For tests and measurements only: scan to disk even if the columns fit in memory.
    if (scan && std::getenv(std::string(traceschema::force_disk_scan_variable).c_str())) scan->force_disk = true;
    RankSource source(args.input_arg, custom_fields, args.threads_arg, args.progress_given, spool_directory, scan,
                      memory_limit);

    TraceAnalysis statistics(custom_fields, standard_encodings, memory_limit,
                             static_cast<std::uint32_t>(source.get_thread_count()));
    const auto num_ranks = run_analysis_pass(source, statistics, self_describing ? nullptr : args.output_arg,
                                             self_describing ? "analysed" : "converted");
    // The first pass only estimated how many distinct values the auto fields have; a dictionary
    // must list them, so the fields that may get one are analysed again.
    if (self_describing) {
        if (auto dictionary_pass = statistics.prepare_dictionary_pass(
                num_ranks, memory_limit, static_cast<std::uint32_t>(source.get_thread_count()))) {
            statistics = std::move(*dictionary_pass);
            run_analysis_pass(source, statistics, nullptr, "collected dictionaries of");
        }
    }
    const auto schema = statistics.create_schema(num_ranks);
    if (self_describing) write_self_describing(source, statistics, schema, num_ranks, custom_fields, args.output_arg);
    if (args.report_schema_flag) {
        statistics.print_report(std::cout, schema, self_describing
            ? traceschema::ReportedLayoutUsage::UsedInOutput
            : traceschema::ReportedLayoutUsage::ProposedOnly);
        std::cout << source.describe() << '\n';
    }
    cmdline_parser_free(&args);
    return EXIT_SUCCESS;
} catch (const std::exception& error) {
    std::fprintf(stderr, "txt2bin: %s\n", error.what());
    return EXIT_FAILURE;
}
