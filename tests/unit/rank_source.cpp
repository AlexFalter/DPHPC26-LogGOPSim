// The temporary file of parsed ranks must give back what the parser produced, and every way of
// reading the input (parsed once and spooled, or parsed in every pass) the same passes.
#include "TestHelpers.hpp"
#include "binary_writing/RankPacking.hpp"
#include "conversion/RankSpool.hpp"
#include "conversion/ConverterConfig.hpp"
#include "goal_parsing/GoalReader.hpp"
#include "conversion/RankSource.hpp"
#include "conversion/TraceAnalysis.hpp"

#include <gtest/gtest.h>

#include <filesystem>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <variant>
#include <vector>

using namespace traceschema;
using test_helpers::TemporaryFile;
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
            .analyse = [&](std::uint32_t, int thread, const AnyRankView& view) {
                std::visit([&](const auto& rank) { partial.at(thread).observe_rank(rank); }, view);
            },
            .finish = [&](std::uint32_t rank, const AnyRankView& view) {
                EXPECT_EQ(rank, next_finished++);
                ranks[rank] = describe(view, fields.size());
            },
            .finish_in_rank_order = true,
        }, "read");
        TraceAnalysis statistics(fields);
        for (const auto& part : partial) statistics.merge(part);
        result.ranks.push_back(std::move(ranks));
        result.statistics.push_back(report(statistics, num_ranks));
    }
    return result;
}

} // namespace

// Also when every rank is written on its own (blocks of 1 byte), interleaved from two threads.
class RankSpoolBlocks : public testing::TestWithParam<std::size_t> {};
INSTANTIATE_TEST_SUITE_P(RankSpool, RankSpoolBlocks, testing::Values(std::size_t{1}, std::size_t{1} << 20));

TEST_P(RankSpoolBlocks, GivesBackTheParsedRanks) {
    const auto fields = custom_declarations();
    TemporaryFile input(sample_ranks(23));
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

TEST(RankSpool, LoadsOnlyAfterWriting) {
    TemporaryFile input(sample_ranks(1));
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
    TemporaryFile input(sample_ranks(37));
    RankSource reference(input.path(), fields, 1, false, std::nullopt);
    const auto expected = run_passes(reference, fields, 3);
    EXPECT_EQ(reference.describe(), "Input parsed in each of the 3 passes (reparse = true).");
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

TEST(RankSource, DescribesOneLaterPass) {
    const auto fields = custom_declarations();
    TemporaryFile input(sample_ranks(3));
    RankSource source(input.path(), fields, 1, false, std::filesystem::path(testing::TempDir()));
    run_passes(source, fields, 2);
    EXPECT_TRUE(source.describe().starts_with("Input parsed once; the other pass reads the parsed ranks from a temporary file"))
        << source.describe();
}

// Without a usable temporary directory, a regular file is parsed again in every pass.
TEST(RankSource, FallsBackToParsingAgain) {
    const auto fields = custom_declarations();
    TemporaryFile input(sample_ranks(9));
    RankSource reference(input.path(), fields, 2, false, std::nullopt);
    RankSource fallback(input.path(), fields, 2, false, std::filesystem::path("/nonexistent/txt2bin"));
    EXPECT_EQ(run_passes(fallback, fields, 2).ranks, run_passes(reference, fields, 2).ranks);
    EXPECT_TRUE(fallback.describe().starts_with("Input parsed in each of the 2 passes, as the temporary file failed: "
                                                "Cannot create the temporary file in /nonexistent/txt2bin"))
        << fallback.describe();
}

TEST(RankSource, ReportsParseErrorsInEveryMode) {
    TemporaryFile input("num_ranks 3\nrank 0 {\n}\nrank 1 {\nl1: send\n}\nrank 2 {\n}\n");
    for (const auto& directory : {std::optional<std::filesystem::path>{}, std::optional<std::filesystem::path>(testing::TempDir())}) {
        RankSource source(input.path(), {}, 2, false, directory);
        EXPECT_THROW((void)source.read_all({}, "read"), std::invalid_argument);
    }
}

