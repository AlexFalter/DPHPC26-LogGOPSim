// The temporary file of parsed ranks and the scans must give back what the parser produced, and
// every way of reading the input (parsed once and spooled, parsed in every pass, or scanned on CPU
// threads, the GPU or to disk) the same passes. The GPU tests are skipped where this txt2bin has
// no GPU scan.
#include "TestHelpers.hpp"
#include "binary_writing/RankPacking.hpp"
#include "conversion/RankSpool.hpp"
#include "conversion/ConverterConfig.hpp"
#include "goal_parsing/GoalReader.hpp"
#include "conversion/RankSource.hpp"
#include "conversion/TraceAnalysis.hpp"
#include "conversion/goal_scan/GoalScan.hpp"

#include <gtest/gtest.h>

#include <array>
#include <atomic>
#include <expected>
#include <filesystem>
#include <memory>
#include <map>
#include <span>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <variant>
#include <vector>

using namespace traceschema;
using test_helpers::TestFile;
using Fields = std::vector<FieldValueInfo>;

namespace {

Fields custom_declarations() {
    std::istringstream declarations(
        "[[custom]]\nname = 'gpu_id'\ntype = 'unsigned'\n[[custom]]\nname = 'priority'\ntype = 'signed'\n");
    return read_converter_config(declarations).custom_fields;
}

// Ranks with sends, wildcard receives, calculations, both dependency kinds, negative custom
// values and an empty rank, each with its own value ranges.
std::string sample_ranks(int ranks) {
    std::string text = "num_ranks " + std::to_string(ranks) + "\n";
    for (int rank = 0; rank < ranks; ++rank) {
        text += "rank " + std::to_string(rank) + " {\n";
        for (int op = 0; op < rank % 5; ++op) {
            const auto peer = std::to_string((rank + op + 1) % ranks);
            const auto custom = " gpu_id " + std::to_string(rank * 1000 + op) + " priority " +
                                std::to_string(op % 2 ? -rank * 77 - op : rank);
            text += "s" + std::to_string(op) + ": send " + std::to_string((rank + 1) << op) + "b to " + peer +
                    " tag " + std::to_string(op + rank) + " cpu " + std::to_string(rank % 3) + custom + "\n";
            text += "r" + std::to_string(op) + ": recv 8b from " + (op % 2 ? "-1" : peer) + " tag " +
                    (op % 3 ? "-1" : "5") + " nic " + std::to_string(op % 2) + custom + "\n";
            text += "c" + std::to_string(op) + ": calc " + std::to_string(rank * op) + custom + "\n";
            text += "r" + std::to_string(op) + " requires s" + std::to_string(op) + "\n";
            if (op > 0) text += "c" + std::to_string(op) + " irequires c" + std::to_string(op - 1) + "\n";
        }
        text += "}\n";
    }
    return text;
}

// Ranks of operations operations each: chains of sends, receives and calculations, with both
// dependency kinds, large enough that passes over loaded ranks split them into node ranges.
std::string large_ranks(int ranks, int operations) {
    std::string text = "num_ranks " + std::to_string(ranks) + "\n";
    for (int rank = 0; rank < ranks; ++rank) {
        text += "rank " + std::to_string(rank) + " {\n";
        for (int op = 0; op < operations; ++op) {
            const auto label = "l" + std::to_string(op);
            const auto custom = " gpu_id " + std::to_string(op % 7) + " priority " + std::to_string(op % 5 - 2);
            switch (op % 3) {
            case 0: text += label + ": send " + std::to_string(op % 1000) + "b to " + std::to_string((rank + 1) % ranks) +
                            " tag " + std::to_string(op % 11) + custom + "\n"; break;
            case 1: text += label + ": recv 8b from -1 tag " + (op % 2 ? "-1" : "3") + custom + "\n"; break;
            default: text += label + ": calc " + std::to_string(op) + custom + "\n";
            }
            if (op > 0) text += label + (op % 4 ? " requires l" : " irequires l") + std::to_string(op - 1) + "\n";
            if (op > 9 && op % 10 == 0) text += label + " requires l" + std::to_string(op - 10) + "\n";
        }
        text += "}\n";
    }
    return text;
}

// Every value a pass sees of a rank, in a comparable form.
template<RankView View>
std::string describe(const View& rank, std::size_t custom_count) {
    std::ostringstream out;
    out << rank.get_node_count() << " nodes, " << rank.get_dependency_count() << " dependencies, "
        << rank.get_root_count() << " roots\n";
    std::uint64_t edges = 0;
    for (std::uint32_t node = 0; node < rank.get_node_count(); ++node) {
        for (const auto& definition : standard_fields) {
            if (is_calculation(rank, node) && (definition.id == FieldId::Peer || definition.id == FieldId::Tag)) continue;
            out << definition.name << '=' << schema_helpers::format_field_value(get_field_value(rank, node, definition.id, edges)) << ' ';
        }
        for (std::size_t custom = 0; custom < custom_count; ++custom)
            out << schema_helpers::format_field_value(rank.get_custom_value(node, custom)) << ' ';
        const auto dependents = rank.get_finish_dependent_count(node) + rank.get_start_dependent_count(node);
        out << "->";
        for (std::uint32_t position = 0; position < dependents; ++position) out << ' ' << rank.get_dependent(node, position);
        out << '\n';
        edges += dependents;
    }
    return out.str();
}

std::string describe(const AnyRankView& view, std::size_t custom_count) {
    return std::visit([&](const auto& rank) { return describe(rank, custom_count); }, view);
}

std::string report(const TraceAnalysis& statistics, std::uint32_t num_ranks) {
    std::ostringstream out;
    statistics.print_report(out, statistics.create_schema(num_ranks));
    return out.str();
}

// A pass's callbacks that collect statistics, with one partial analysis per thread.
auto analyse_rank(std::vector<TraceAnalysis>& partial) {
    return [&partial](std::uint32_t, int thread, const AnyRankView& view) {
        std::visit([&](const auto& rank) { partial.at(thread).observe_rank_totals(rank); }, view);
    };
}

auto analyse_nodes(std::vector<TraceAnalysis>& partial) {
    return [&partial](std::uint32_t, int thread, const AnyRankView& view, NodeRange nodes) {
        std::visit([&](const auto& rank) { partial.at(thread).observe_nodes(rank, nodes); }, view);
    };
}

// What the passes of a conversion see: per pass, each rank's description, and the statistics.
struct Passes {
    std::vector<std::map<std::uint32_t, std::string>> ranks;
    std::vector<std::string> statistics;
};

Passes run_passes(RankSource& source, const Fields& fields, int passes) {
    Passes result;
    for (int pass = 0; pass < passes; ++pass) {
        std::vector<TraceAnalysis> partial(source.get_thread_count(), TraceAnalysis(fields));
        std::map<std::uint32_t, std::string> ranks;
        std::uint32_t next_finished = 0;
        const auto num_ranks = source.read_all({
            .analyse_rank = analyse_rank(partial),
            .analyse_nodes = analyse_nodes(partial),
            .finish = [&](std::uint32_t rank, const AnyRankView& view) {
                EXPECT_EQ(rank, next_finished++);
                ranks[rank] = describe(view, fields.size());
            },
        }, "read");
        TraceAnalysis statistics(fields);
        for (const auto& part : partial) statistics.merge(part);
        result.ranks.push_back(std::move(ranks));
        result.statistics.push_back(report(statistics, num_ranks));
    }
    return result;
}

// The statistics of passes that only analyse the ranks, which may scan the input on the GPU.
std::vector<std::string> run_analysis_passes(RankSource& source, const Fields& fields, int passes) {
    std::vector<std::string> statistics;
    for (int pass = 0; pass < passes; ++pass) {
        std::vector<TraceAnalysis> partial(source.get_thread_count(), TraceAnalysis(fields));
        const auto num_ranks = source.read_all({.analyse_rank = analyse_rank(partial), .analyse_nodes = analyse_nodes(partial)},
                                               "analysed");
        TraceAnalysis merged(fields);
        for (const auto& part : partial) merged.merge(part);
        statistics.push_back(report(merged, num_ranks));
    }
    return statistics;
}

bool has_gpu_scan() {
    TestFile input("num_ranks 1\nrank 0 {\n}\n");
    return scan_goal(input.path(), {}, ScanProcessor::Gpu, 1).has_value();
}

// The scans: in memory on CPU threads or the GPU, or to disk.
enum class ScanMethod { Cpu, Gpu, Disk };

// What the scan to disk may take in the tests: so little that a window is a few lines and the
// sorts write runs of a few records, unless a test passes more.
constexpr std::uint64_t small_disk_scan_memory = 1;

std::expected<ScannedTrace, ScanFailure> scan(const std::string& path, std::span<const FieldValueInfo> fields,
                                              ScanMethod method, int threads,
                                              std::uint64_t disk_memory = small_disk_scan_memory) {
    if (method == ScanMethod::Disk) return scan_goal_to_disk(path, fields, threads, testing::TempDir(), disk_memory);
    return scan_goal(path, fields, method == ScanMethod::Cpu ? ScanProcessor::Cpu : ScanProcessor::Gpu, threads);
}

ScanRequest request_scan(ScanMethod method) {
    if (method == ScanMethod::Disk) return {.force_disk = true};
    return {.processor = method == ScanMethod::Cpu ? ScanProcessor::Cpu : ScanProcessor::Gpu};
}

// The scan tests run on CPU threads, to disk and, where this build has one, on the GPU.
class Scan : public testing::TestWithParam<ScanMethod> {
protected:
    void SetUp() override {
        if (GetParam() == ScanMethod::Gpu && !has_gpu_scan()) GTEST_SKIP() << "no GPU scan";
    }
};

std::string name_method(const testing::TestParamInfo<ScanMethod>& info) {
    return info.param == ScanMethod::Cpu ? "Cpu" : info.param == ScanMethod::Gpu ? "Gpu" : "Disk";
}

// Valid GOAL in the forms the scanner allows: comments, tabs and CRLF line ends; keywords as
// labels and directly before numbers; attributes without blanks; wildcards; extreme values; no
// line end at the end.
const char* const edge_case_ranks =
    "// header\nnum_ranks 3 // three\n\nrank 0 { // first\n"
    "\tl1: send 10b to 1 tag 5 gpu_id 7 priority -3\n"
    "l2:recv 4b from -1 tag -1 gpu_id 0 priority -9223372036854775808\n"
    "  l3: calc5 priority 1 gpu_id 2\n"
    "requires: calc 0 priority 0 gpu_id 0\n"
    "l3 requires l1\nl2 irequires l3\nrequires requires l1\nl1 requires l1\n"
    "calc 7 gpu_id 1 priority 2\n"
    "l4: send 3bto2tag 0priority 1gpu_id 18446744073709551615\n}\n"
    "rank 1 {\r\nx: recv 1b from 0 cpu 255 nic 3 priority 9223372036854775807 gpu_id 1\r\n}\r\n"
    "rank 2 {\n}";

// Rank by rank: what the scan and the parser give, as described and packed.
void expect_scanned_like_parsed(const std::string& text, ScanMethod method,
                                std::uint64_t disk_memory = small_disk_scan_memory) {
    const auto fields = custom_declarations();
    TestFile input(text);
    auto scanned = scan(input.path(), fields, method, 3, disk_memory);
    ASSERT_TRUE(scanned) << scanned.error().message;
    TraceAnalysis statistics(fields);
    std::vector<std::unique_ptr<Goal>> graphs;
    GoalReader reader(input.path(), fields);
    while (auto graph = reader.read_rank()) {
        statistics.observe_rank(*graph);
        graphs.push_back(std::move(graph));
    }
    ASSERT_EQ(scanned->num_ranks, graphs.size());
    RankPacker packer(statistics.create_schema(graphs.size()), statistics.get_node_index_bits(), fields);
    for (std::uint32_t rank = 0; rank < graphs.size(); ++rank) {
        SCOPED_TRACE("rank " + std::to_string(rank));
        const auto view = scanned->load(rank);
        const GoalRankView parsed(*graphs[rank]);
        EXPECT_EQ(describe(view, fields.size()), describe(parsed, fields.size()));
        EXPECT_EQ(packer.pack(view).bytes, packer.pack(parsed).bytes);
    }
}

// Line kinds for index_scanned_lines, one character per line: n num_ranks, r rank, c close,
// o operation, d dependency, b blank, u unsupported. Each line reads "<k> <number>".
std::expected<IndexedLines, std::uint32_t> index_lines(std::string_view kinds, std::vector<int> numbers) {
    std::string text;
    std::vector<std::uint64_t> line_ends;
    std::vector<ScannedLineKind> line_kinds;
    for (std::size_t line = 0; line < kinds.size(); ++line) {
        text += std::string(1, kinds[line]) + ' ' + std::to_string(numbers.at(line));
        line_ends.push_back(text.size());
        text += '\n';
        const std::string_view letters = "nrcodbu";
        constexpr std::array all_kinds{ScannedLineKind::NumRanks, ScannedLineKind::Rank, ScannedLineKind::Close,
                                       ScannedLineKind::Operation, ScannedLineKind::Dependency,
                                       ScannedLineKind::Blank, ScannedLineKind::Unsupported};
        line_kinds.push_back(all_kinds.at(letters.find(kinds[line])));
    }
    return index_scanned_lines(line_kinds, line_ends, text);
}

} // namespace

// Also when every rank is written on its own (blocks of 1 byte), interleaved from two threads.
class RankSpoolBlocks : public testing::TestWithParam<std::size_t> {};
INSTANTIATE_TEST_SUITE_P(RankSpool, RankSpoolBlocks, testing::Values(std::size_t{1}, std::size_t{1} << 20));

TEST_P(RankSpoolBlocks, GivesBackTheParsedRanks) {
    const auto fields = custom_declarations();
    TestFile input(sample_ranks(23));
    RankSpool spool(testing::TempDir(), fields, 2, GetParam());
    // The layout of the whole trace, which writers pack with.
    TraceAnalysis statistics(fields);
    std::vector<std::unique_ptr<Goal>> graphs;
    GoalReader reader(input.path(), fields);
    while (auto graph = reader.read_rank()) {
        spool.append(*graph, static_cast<int>(graph->GetRank() % 2));
        statistics.observe_rank(*graph);
        graphs.push_back(std::move(graph));
    }
    spool.finish_writing();
    EXPECT_GT(spool.get_size_bytes(), 0u);
    RankPacker packer(statistics.create_schema(graphs.size()), statistics.get_node_index_bits(), fields);
    for (std::uint32_t rank = 0; rank < graphs.size(); ++rank) {
        SCOPED_TRACE("rank " + std::to_string(rank));
        const auto spooled = spool.load(rank);
        const GoalRankView parsed(*graphs[rank]);
        EXPECT_EQ(describe(spooled, fields.size()), describe(parsed, fields.size()));
        EXPECT_EQ(packer.pack(spooled).bytes, packer.pack(parsed).bytes);
    }
    EXPECT_THROW((void)spool.load(static_cast<std::uint32_t>(graphs.size())), std::logic_error);
    EXPECT_THROW(spool.finish_writing(), std::logic_error);
}

// A rank packed and observed in node ranges, in any order, gives what it gives as a whole.
template<SplittableRankView View>
void expect_ranges_like_whole(const View& rank, RankPacker& packer, const Fields& fields, std::uint32_t num_ranks) {
    const auto whole = packer.pack(rank);
    auto pieces = packer.allocate(rank);
    packer.pack_dependencies(rank, pieces);
    TraceAnalysis whole_statistics(fields), piece_statistics(fields);
    whole_statistics.observe_rank(rank);
    piece_statistics.observe_rank_totals(rank);
    const auto node_count = rank.get_node_count();
    for (std::uint32_t last = node_count; last > 0;) {
        const auto first = last > 2 ? last - 2 : 0;
        packer.pack_nodes(rank, get_node_range(rank, first, last), pieces);
        piece_statistics.observe_nodes(rank, get_node_range(rank, first, last));
        last = first;
    }
    EXPECT_EQ(pieces.bytes, whole.bytes);
    EXPECT_EQ(report(piece_statistics, num_ranks), report(whole_statistics, num_ranks));
}

TEST(RankPacker, PacksNodeRangesLikeAWholeRank) {
    const auto fields = custom_declarations();
    TestFile input(sample_ranks(23));
    RankSpool spool(testing::TempDir(), fields, 1);
    TraceAnalysis statistics(fields);
    GoalReader reader(input.path(), fields);
    while (auto graph = reader.read_rank()) {
        spool.append(*graph, 0);
        statistics.observe_rank(*graph);
    }
    spool.finish_writing();
    const auto scanned = scan_goal(input.path(), fields, ScanProcessor::Cpu, 2);
    ASSERT_TRUE(scanned) << scanned.error().message;
    RankPacker packer(statistics.create_schema(23), statistics.get_node_index_bits(), fields);
    for (std::uint32_t rank = 0; rank < 23; ++rank) {
        SCOPED_TRACE("rank " + std::to_string(rank));
        expect_ranges_like_whole(spool.load(rank), packer, fields, 23);
        expect_ranges_like_whole(scanned->load(rank), packer, fields, 23);
    }
}

TEST(RankSpool, LoadsOnlyAfterWriting) {
    TestFile input(sample_ranks(1));
    RankSpool spool(testing::TempDir(), {}, 1);
    GoalReader reader(input.path(), {});
    spool.append(*reader.read_rank(), 0);
    EXPECT_THROW((void)spool.load(0), std::logic_error);
    spool.finish_writing();
    EXPECT_EQ(spool.load(0).get_node_count(), 0u);
}

TEST(RankSpool, RejectsAMissingDirectory) {
    EXPECT_THROW(RankSpool("/nonexistent/txt2bin", {}, 1), std::runtime_error);
}

// Later passes see the same ranks and statistics whether they parse the text again or read the
// spooled ranks, on any number of threads.
TEST(RankSource, ReadsEveryPassAlike) {
    const auto fields = custom_declarations();
    TestFile input(sample_ranks(37));
    RankSource reference(input.path(), fields, 1, false, std::nullopt);
    const auto expected = run_passes(reference, fields, 3);
    EXPECT_EQ(reference.describe(), "Input parsed in each of the 3 passes (--read=parse-each-pass).");
    for (const int threads : {1, 3, 8}) {
        SCOPED_TRACE("threads=" + std::to_string(threads));
        RankSource spooled(input.path(), fields, threads, false, std::filesystem::path(testing::TempDir()));
        const auto actual = run_passes(spooled, fields, 3);
        EXPECT_EQ(actual.ranks, expected.ranks);
        EXPECT_EQ(actual.statistics, expected.statistics);
        EXPECT_TRUE(spooled.describe().starts_with("Input parsed once; the other 2 passes read")) << spooled.describe();
    }
    for (std::size_t pass = 1; pass < expected.ranks.size(); ++pass) EXPECT_EQ(expected.ranks[pass], expected.ranks[0]);
}

// Ranks larger than a piece are analysed in node ranges on several threads, and the passes see
// what parsing gives.
TEST(RankSource, SplitsLargeRanksAcrossThreads) {
    const auto fields = custom_declarations();
    TestFile input(large_ranks(2, 70000));
    RankSource reference(input.path(), fields, 1, false, std::nullopt);
    const auto expected = run_passes(reference, fields, 2);
    // One and two threads have fewer threads than pieces, so the threads must not wait for a rank
    // to finish while pieces of it are still to be taken.
    for (const int threads : {1, 2, 8}) {
        RankSource spooled(input.path(), fields, threads, false, std::filesystem::path(testing::TempDir()));
        RankSource scanned(input.path(), fields, threads, false, std::nullopt, ScanRequest{.processor = ScanProcessor::Cpu});
        for (auto* source : {&spooled, &scanned}) {
            SCOPED_TRACE((source == &spooled ? "spooled, threads=" : "scanned, threads=") + std::to_string(threads));
            const auto actual = run_passes(*source, fields, 2);
            EXPECT_EQ(actual.ranks, expected.ranks);
            EXPECT_EQ(actual.statistics, expected.statistics);
            std::atomic<int> ranges = 0;
            (void)source->read_all({.analyse_nodes = [&](std::uint32_t, int, const AnyRankView&, NodeRange) { ++ranges; }},
                                   "counted");
            EXPECT_GT(ranges.load(), 2);
        }
    }
}

TEST(RankSource, DescribesOneLaterPass) {
    const auto fields = custom_declarations();
    TestFile input(sample_ranks(3));
    RankSource source(input.path(), fields, 1, false, std::filesystem::path(testing::TempDir()));
    run_passes(source, fields, 2);
    EXPECT_TRUE(source.describe().starts_with("Input parsed once; the other pass reads the parsed ranks from a temporary file"))
        << source.describe();
}

// Without a usable temporary directory, a regular file is parsed again in every pass.
TEST(RankSource, FallsBackToParsingAgain) {
    const auto fields = custom_declarations();
    TestFile input(sample_ranks(9));
    RankSource reference(input.path(), fields, 2, false, std::nullopt);
    RankSource fallback(input.path(), fields, 2, false, std::filesystem::path("/nonexistent/txt2bin"));
    EXPECT_EQ(run_passes(fallback, fields, 2).ranks, run_passes(reference, fields, 2).ranks);
    EXPECT_TRUE(fallback.describe().starts_with("Input parsed in each of the 2 passes, as the temporary file failed: "
                                                "Cannot create a temporary file in /nonexistent/txt2bin"))
        << fallback.describe();
}

TEST(RankSource, ReportsParseErrorsInEveryMode) {
    TestFile input("num_ranks 3\nrank 0 {\n}\nrank 1 {\nl1: send\n}\nrank 2 {\n}\n");
    for (const auto& directory : {std::optional<std::filesystem::path>{}, std::optional<std::filesystem::path>(testing::TempDir())}) {
        RankSource source(input.path(), {}, 2, false, directory);
        EXPECT_THROW((void)source.read_all({}, "read"), std::invalid_argument);
    }
}

TEST(ScannedLines, IndexTheRanksOperationsAndDependencies) {
    const auto index = index_lines("bnrodocbrdoc", {0, 2, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0});
    ASSERT_TRUE(index);
    EXPECT_EQ(index->ranks.num_ranks, 2u);
    const auto& lines = index->lines;
    EXPECT_EQ(std::vector(lines.operation_lines.data(), lines.operation_lines.data() + 3),
              (std::vector<std::uint32_t>{3, 5, 10}));
    EXPECT_EQ(std::vector(lines.operation_ranks.data(), lines.operation_ranks.data() + 3),
              (std::vector<std::uint32_t>{0, 0, 1}));
    EXPECT_EQ(std::vector(lines.dependency_lines.data(), lines.dependency_lines.data() + 2),
              (std::vector<std::uint32_t>{4, 9}));
    const auto& ranks = index->ranks;
    EXPECT_EQ(std::vector(ranks.rank_first_operations.data(), ranks.rank_first_operations.data() + 3),
              (std::vector<std::uint64_t>{0, 2, 3}));
    EXPECT_EQ(std::vector(ranks.rank_first_dependencies.data(), ranks.rank_first_dependencies.data() + 3),
              (std::vector<std::uint64_t>{0, 1, 2}));
}

// Stretch by stretch, as the scan to disk indexes its windows: ranks continue across stretches.
TEST(ScannedLines, IndexStretchByStretch) {
    const std::string text = "num_ranks 2\nrank 0 {\no\nd\n}\nrank 1 {\no\n}\n";
    const std::vector<ScannedLineKind> kinds{ScannedLineKind::NumRanks, ScannedLineKind::Rank, ScannedLineKind::Operation,
                                             ScannedLineKind::Dependency, ScannedLineKind::Close, ScannedLineKind::Rank,
                                             ScannedLineKind::Operation, ScannedLineKind::Close};
    std::vector<std::uint64_t> line_ends;
    for (std::size_t end = text.find('\n'); end != std::string::npos; end = text.find('\n', end + 1)) line_ends.push_back(end);
    // Split after line 2 (the first operation): line ends in the second stretch count from its start.
    const auto split = line_ends[2] + 1;
    std::vector<std::uint64_t> second_ends;
    for (std::size_t line = 3; line < line_ends.size(); ++line) second_ends.push_back(line_ends[line] - split);
    ScannedLineIndexer indexer(8);
    const auto first = indexer.index(std::span(kinds).first(3), std::span(line_ends).first(3), text);
    ASSERT_TRUE(first);
    EXPECT_EQ(first->operation_lines.size(), 1u);
    const auto second = indexer.index(std::span(kinds).subspan(3), second_ends, std::string_view(text).substr(split));
    ASSERT_TRUE(second);
    EXPECT_EQ(std::vector(second->dependency_lines.data(), second->dependency_lines.data() + 1), (std::vector<std::uint32_t>{0}));
    EXPECT_EQ(std::vector(second->operation_ranks.data(), second->operation_ranks.data() + 1), (std::vector<std::uint32_t>{1}));
    const auto ranks = indexer.finish();
    ASSERT_TRUE(ranks);
    EXPECT_EQ(std::vector(ranks->rank_first_operations.data(), ranks->rank_first_operations.data() + 3),
              (std::vector<std::uint64_t>{0, 1, 2}));
    EXPECT_EQ(std::vector(ranks->rank_first_dependencies.data(), ranks->rank_first_dependencies.data() + 3),
              (std::vector<std::uint64_t>{0, 1, 1}));
}

// The first line that does not fit, or the line count if ranks are missing.
TEST(ScannedLines, RejectOtherStructures) {
    EXPECT_EQ(index_lines("rc", {0, 0}).error(), 0u); // No num_ranks.
    EXPECT_EQ(index_lines("nnrc", {1, 1, 0, 0}).error(), 1u);
    EXPECT_EQ(index_lines("nrc", {0, 0, 0}).error(), 0u); // No ranks.
    EXPECT_EQ(index_lines("norc", {1, 0, 0, 0}).error(), 1u); // Operation outside a rank.
    EXPECT_EQ(index_lines("nrcrc", {2, 1, 0, 0, 0}).error(), 1u); // Ranks out of order.
    EXPECT_EQ(index_lines("nrrc", {1, 0, 0, 0}).error(), 2u); // Rank inside a rank.
    EXPECT_EQ(index_lines("nrcrc", {1, 0, 0, 1, 0}).error(), 3u); // More ranks than declared.
    EXPECT_EQ(index_lines("nrc", {2, 0, 0}).error(), 3u); // Fewer ranks than declared.
    EXPECT_EQ(index_lines("nrc", {9, 0, 0}).error(), 0u); // More ranks than lines.
    EXPECT_EQ(index_lines("nruc", {1, 0, 0, 0}).error(), 2u);
    EXPECT_EQ(index_lines("nrcd", {1, 0, 0, 0}).error(), 3u);
}

INSTANTIATE_TEST_SUITE_P(Methods, Scan, testing::Values(ScanMethod::Cpu, ScanMethod::Gpu, ScanMethod::Disk), name_method);

TEST_P(Scan, ReadsWhatTheParserReads) {
    expect_scanned_like_parsed(sample_ranks(23), GetParam());
    expect_scanned_like_parsed(edge_case_ranks, GetParam());
}

// Valid input in forms the scan does not read, and invalid input, which the parser reports.
TEST_P(Scan, RejectsWhatItDoesNotRead) {
    for (const char* text : {
    "num_ranks 1\nrank 0 { a: calc 1 gpu_id 0 priority 0\n}\n", // Statement after "{".
    "num_ranks 1\n/* block */\nrank 0 {\n}\n",
    "num_ranks 2\nrank 0 {\n} rank 1 {\n}\n",
    "num_ranks 1\nrank 0 {\na: calc 1 gpu_id 0 priority 0\na: calc 1 gpu_id 0 priority 0\n}\n", // Duplicate label.
    "num_ranks 1\nrank 0 {\na: calc 1 gpu_id 0 priority 0\na requires b\nb: calc 1 gpu_id 0 priority 0\n}\n",
    "num_ranks 1\nrank 0 {\na: send 1b to 1 gpu_id 0 priority 0\n}\n", // Peer outside num_ranks.
    "num_ranks 1\nrank 0 {\na: send 1b to -1 gpu_id 0 priority 0\n}\n",
    "num_ranks 1\nrank 0 {\na: calc 1 gpu_id 0\n}\n", // Missing custom field.
    "num_ranks 1\nrank 0 {\na: calc 1 gpu_id -1 priority 0\n}\n",
    "num_ranks 1\nrank 0 {\na: calc 1 gpu_id 0 priority 0 tag 3\n}\n",
    "num_ranks 1\nrank 0 {\na: calc 1 gpu_id 0 priority 0 cpu 256\n}\n",
    "num_ranks 1\nrank 0 {\na: calc 1 gpu_id 0 priority 0 gpu_id 1\n}\n",
    "num_ranks 1\nrank 0 {\na: recv 1b from 0 tag -01 gpu_id 0 priority 0\n}\n",
    "num_ranks 1\nrank 0 {\na: calc 18446744073709551616 gpu_id 0 priority 0\n}\n",
    "num_ranks 1\nrank 0 {\na: calc 1 gpu_id 0 priority 9223372036854775808\n}\n",
    "num_ranks 1\nrank 0 {\na: calc 1 gpu_id 0 priority 0 // comment\n}\n"}) {
        SCOPED_TRACE(text);
        TestFile input(text);
        const auto scanned = scan(input.path(), custom_declarations(), GetParam(), 3);
        ASSERT_FALSE(scanned);
        EXPECT_EQ(scanned.error().reason, ScanFailure::Reason::Unreadable);
        EXPECT_TRUE(scanned.error().message.starts_with("the scan does not read line ")) << scanned.error().message;
    }
}

// The first pass scans the input; every pass, also one that finishes ranks (writing), reads the
// scan and sees what parsing gives.
TEST_P(Scan, ReadsEveryPassFromOneScan) {
    const auto fields = custom_declarations();
    TestFile input(sample_ranks(37));
    RankSource reference(input.path(), fields, 2, false, std::nullopt);
    RankSource scanned(input.path(), fields, 3, false, std::filesystem::path(testing::TempDir()), request_scan(GetParam()));
    EXPECT_EQ(run_analysis_passes(scanned, fields, 2), run_analysis_passes(reference, fields, 2));
    EXPECT_EQ(run_passes(scanned, fields, 1).ranks, run_passes(reference, fields, 1).ranks);
    EXPECT_TRUE(scanned.describe().starts_with("Input scanned once on ")) << scanned.describe();
}

// What the scan does not read is parsed once, with the temporary file, and errors come from the
// parser.
TEST_P(Scan, ParsesWhatItDoesNotRead) {
    TestFile input("num_ranks 2\nrank 0 {\n} rank 1 {\n}\n");
    RankSource source(input.path(), {}, 1, false, std::filesystem::path(testing::TempDir()), request_scan(GetParam()));
    EXPECT_EQ(run_analysis_passes(source, {}, 2).size(), 2u);
    EXPECT_TRUE(source.describe().starts_with("Input parsed once; the other pass reads the parsed ranks from a "
                                              "temporary file"))
        << source.describe();
    EXPECT_NE(source.describe().find(" The scan was given up: the scan does not read line 3"), std::string::npos)
        << source.describe();
    TestFile invalid("num_ranks 1\nrank 0 {\na: send 1b to 1\n}\n");
    RankSource rejected(invalid.path(), {}, 1, false, std::filesystem::path(testing::TempDir()), request_scan(GetParam()));
    EXPECT_THROW((void)run_analysis_passes(rejected, {}, 1), std::invalid_argument);
}

// With a memory limit, the scan in memory gives up once it has counted the lines, before
// allocating columns that could exceed the limit.
TEST_P(Scan, GivesUpBeyondItsMemoryLimit) {
    if (GetParam() == ScanMethod::Disk) GTEST_SKIP() << "the scan to disk fits any limit";
    const auto processor = GetParam() == ScanMethod::Cpu ? ScanProcessor::Cpu : ScanProcessor::Gpu;
    const auto fields = custom_declarations();
    TestFile input(sample_ranks(5));
    const auto limited = scan_goal(input.path(), fields, processor, 2, 1);
    ASSERT_FALSE(limited);
    EXPECT_EQ(limited.error().reason, ScanFailure::Reason::TooLarge);
    EXPECT_TRUE(limited.error().message.starts_with("its columns could need up to ")) << limited.error().message;
    const auto fits = scan_goal(input.path(), fields, processor, 2, std::uint64_t{1} << 30);
    EXPECT_TRUE(fits) << fits.error().message;
}

// The scan to disk gives the same ranks however many windows its memory makes: windows of a few
// lines, across which ranks continue, one window, and in between.
TEST(DiskScan, ReadsLikeTheParserWithAnyMemory) {
    const auto text = large_ranks(3, 2000);
    for (const std::uint64_t memory : {std::uint64_t{1}, std::uint64_t{1} << 16, std::uint64_t{1} << 30}) {
        SCOPED_TRACE("memory " + std::to_string(memory));
        expect_scanned_like_parsed(text, ScanMethod::Disk, memory);
    }
}

// Labels of any length resolve within their rank, also when their definition lies windows before
// their use; a label defined twice in a rank, or used before its definition, is not read, windows
// apart too.
TEST(DiskScan, ResolvesLabelsWithinTheirRank) {
    std::string filler;
    for (int operation = 0; operation < 500; ++operation)
        filler += "f" + std::to_string(operation) + ": calc 1 gpu_id 0 priority 0\n";
    const std::string first(100, 'z'), second = "Z_9" + std::string(100, 'z');
    const auto rank = [&](int number) {
        return "rank " + std::to_string(number) + " {\n" + first + ": calc 1 gpu_id 0 priority 0\n" + filler + second +
               ": calc 2 gpu_id 0 priority 0\n" + second + " requires " + first + "\n}\n";
    };
    expect_scanned_like_parsed("num_ranks 2\n" + rank(0) + rank(1), ScanMethod::Disk);
    const auto filler_lines = 500;
    for (const auto& [text, line] : {
             std::pair{"num_ranks 1\nrank 0 {\na: calc 1 gpu_id 0 priority 0\n" + filler +
                           "a: calc 1 gpu_id 0 priority 0\n}\n", 4 + filler_lines},
             std::pair{"num_ranks 1\nrank 0 {\na: calc 1 gpu_id 0 priority 0\nb requires a\n" + filler +
                           "b: calc 1 gpu_id 0 priority 0\n}\n", 4}}) {
        TestFile input(text);
        const auto scanned = scan(input.path(), custom_declarations(), ScanMethod::Disk, 2);
        ASSERT_FALSE(scanned);
        EXPECT_EQ(scanned.error().message, "the scan does not read line " + std::to_string(line) + " of the input");
    }
}

TEST(DiskScan, ReportsTheDirectoryItCannotWriteTo) {
    TestFile input(sample_ranks(3));
    const auto scanned = scan_goal_to_disk(input.path(), custom_declarations(), 2, "/nonexistent/directory", 1);
    ASSERT_FALSE(scanned);
    EXPECT_EQ(scanned.error().reason, ScanFailure::Reason::Unreadable);
    EXPECT_TRUE(scanned.error().message.starts_with("Cannot create a temporary file in /nonexistent/directory"))
        << scanned.error().message;
}

// An input whose first 64 MiB show that it is far beyond the limit is given up before the scan
// counts all its lines.
TEST(Scan, GivesUpEarlyOnAFarTooLargeInput) {
    std::string text = "num_ranks 1\nrank 0 {\n";
    for (int operation = 0; operation < 8'000'000; ++operation) text += "l: calc 1\n";
    text += "}\n";
    TestFile input(text);
    const auto limited = scan_goal(input.path(), {}, ScanProcessor::Cpu, 2, std::uint64_t{1} << 20);
    ASSERT_FALSE(limited);
    EXPECT_EQ(limited.error().reason, ScanFailure::Reason::TooLarge);
    EXPECT_TRUE(limited.error().message.starts_with("its columns would need about ")) << limited.error().message;
    EXPECT_NE(limited.error().message.find("judging by its first 64 MiB"), std::string::npos) << limited.error().message;
}

// --read=auto scans on CPU threads, to disk if the scan's columns would not fit its memory limit,
// and parses once if the scan to disk cannot read the input, without a warning; the passes see
// the same ranks either way.
TEST(RankSource, ScansOrParsesAutomatically) {
    const auto fields = custom_declarations();
    TestFile input(sample_ranks(9));
    RankSource reference(input.path(), fields, 2, false, std::nullopt);
    const auto expected = run_passes(reference, fields, 2).ranks;
    const std::filesystem::path directory(testing::TempDir());
    RankSource fits(input.path(), fields, 2, false, directory, ScanRequest{.automatic = true}, std::uint64_t{1} << 30);
    EXPECT_EQ(run_passes(fits, fields, 2).ranks, expected);
    EXPECT_EQ(fits.describe(), "Input scanned once on CPU threads (--read=auto).");
    testing::internal::CaptureStderr();
    RankSource too_large(input.path(), fields, 2, false, directory, ScanRequest{.automatic = true}, 1);
    EXPECT_EQ(run_passes(too_large, fields, 2).ranks, expected);
    EXPECT_EQ(testing::internal::GetCapturedStderr(), "");
    EXPECT_TRUE(too_large.describe().starts_with("Input scanned once on CPU threads into temporary files (--read=auto), "
                                                 "as its columns did not fit in memory: its columns could need up to "))
        << too_large.describe();

    TestFile two_on_a_line("num_ranks 2\nrank 0 {\n} rank 1 {\n}\n");
    RankSource unreadable(two_on_a_line.path(), fields, 2, false, directory, ScanRequest{.automatic = true}, 1);
    testing::internal::CaptureStderr();
    EXPECT_EQ(run_analysis_passes(unreadable, fields, 2).size(), 2u);
    EXPECT_EQ(testing::internal::GetCapturedStderr(), "");
    EXPECT_TRUE(unreadable.describe().starts_with("Input parsed once; the other pass reads")) << unreadable.describe();
    EXPECT_NE(unreadable.describe().find("The scan was given up: its columns could need up to "), std::string::npos)
        << unreadable.describe();
    EXPECT_NE(unreadable.describe().find("; so did the scan to disk: the scan does not read line 3 of the input."),
              std::string::npos)
        << unreadable.describe();
}

// Parsing runs on as many threads as the largest rank's graph fits the memory limit, at least
// one; the passes see the same ranks.
TEST(RankSource, ParsesOnFewerThreadsToFitTheMemoryLimit) {
    const auto fields = custom_declarations();
    TestFile input(sample_ranks(9));
    RankSource reference(input.path(), fields, 4, false, std::nullopt);
    const auto expected = run_passes(reference, fields, 2).ranks;
    EXPECT_EQ(reference.describe().find("Parsing ran on"), std::string::npos) << reference.describe();
    for (const bool spooled : {false, true}) {
        SCOPED_TRACE(spooled ? "parse once" : "parse in each pass");
        RankSource limited(input.path(), fields, 4, false,
                           spooled ? std::optional(std::filesystem::path(testing::TempDir())) : std::nullopt, std::nullopt, 1);
        EXPECT_EQ(run_passes(limited, fields, 2).ranks, expected);
        EXPECT_NE(limited.describe().find(" Parsing ran on 1 of 4 threads to reduce memory use."),
                  std::string::npos) << limited.describe();
    }
}

// A build without a GPU scan parses instead and says why.
TEST(RankSource, ParsesWithoutAGpu) {
    if (has_gpu_scan()) GTEST_SKIP() << "this build has a GPU scan";
    const auto fields = custom_declarations();
    TestFile input(sample_ranks(3));
    RankSource source(input.path(), fields, 1, false, std::nullopt, ScanRequest{.processor = ScanProcessor::Gpu});
    (void)run_analysis_passes(source, fields, 1);
    EXPECT_NE(source.describe().find("The scan was given up: this txt2bin was built without a GPU scan"),
              std::string::npos)
        << source.describe();
}
