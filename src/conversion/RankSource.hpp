#ifndef LOGGOPSIM_RANKSOURCE_HPP
#define LOGGOPSIM_RANKSOURCE_HPP

#include "conversion/RankSpool.hpp"
#include "conversion/RankView.hpp"
#include "conversion/goal_scan/GoalScan.hpp"
#include "conversion/goal_scan/ScannedTrace.hpp"
#include "conversion/goal_parsing/Goal.hpp"
#include "format/RecordLayout.hpp"

#include <cstdint>
#include <expected>
#include <filesystem>
#include <functional>
#include <string_view>
#include <memory>
#include <optional>
#include <string>
#include <string_view>
#include <variant>
#include <vector>

namespace traceschema {

// A rank as one pass over a GOAL trace sees it: parsed from the text, read back from the
// temporary file of an earlier pass, or scanned on CPU threads or the GPU. Pass handlers std::visit it with
// generic code.
using AnyRankView = std::variant<GoalRankView, SpooledRankView, ScannedRankView>;

// The ranks of a GOAL trace, for one or more conversion passes. The first pass parses the text:
// regular files on several threads, other inputs such as pipes serially. Later passes either parse
// the text again or, with a spool directory, read the ranks the first pass kept in a temporary
// file there (see RankSpool), which is faster and also works for pipes. If that file cannot be
// created or written, a warning is printed and later passes parse the text again; for a pipe,
// which cannot be read twice, that is an error.
//
// Instead, the first pass can scan the text on CPU threads or the GPU (see GoalScan.hpp), which
// reads the operations into columns of the whole trace without building graphs; every pass then
// reads the ranks from these columns, which stay in memory, or with the scan to disk, in temporary
// files in the spool directory. If the scan cannot read the input, the passes parse it as without
// the scan, with a warning unless the scan was chosen automatically.
//
// A memory limit bounds what the ranks being parsed take, by parsing on fewer threads when ranks
// are large, what the scan to disk takes, and whether a scan fits in memory: if its columns could
// exceed the limit, the scan to disk on CPU threads takes over.
//
// How to scan the input.
// The environment variable that txt2bin reads to force the scan to disk (ScanRequest::force_disk).
inline constexpr std::string_view force_disk_scan_variable = "TXT2BIN_FORCE_DISK_SCAN";

struct ScanRequest {
    ScanProcessor processor = ScanProcessor::Cpu;
    // Chosen by --read=auto rather than asked for: parsing instead is expected, so it does not warn.
    bool automatic = false;
    // Scan to disk even if the columns fit in memory, to test or measure it; processor is not used.
    bool force_disk = false;
};

class RankSource {
public:
    // What a pass does with each rank. A parsed rank is analysed as a whole on one thread:
    // analyse_rank, then analyse_nodes over all its nodes. A rank read from the temporary file or
    // the scanned columns may instead be analysed in pieces on several threads, so that a trace
    // with fewer ranks than threads still uses every thread: analyse_rank once, and analyse_nodes
    // for ranges that cover each node once, in any order and concurrently. thread is in
    // [0, get_thread_count()); different ranks are analysed concurrently. Each is optional.
    struct Callbacks {
        std::function<void(std::uint32_t rank, int thread, const AnyRankView& view)> analyse_rank;
        std::function<void(std::uint32_t rank, int thread, const AnyRankView& view, NodeRange nodes)> analyse_nodes;
        // After all of a rank's analysis, for one rank at a time, in rank order.
        std::function<void(std::uint32_t rank, const AnyRankView& view)> finish;
    };

    // threads <= 0 selects the OpenMP default. spool_directory: where the first pass keeps the
    // parsed ranks, or the scan to disk its files; nullopt parses the text in every pass, and
    // does not scan to disk. scan: scan the text once instead, parsing only what the scan cannot
    // read. memory_limit: the bytes the ranks being read may take; nullopt for no limit, with
    // which the scan to disk takes default_disk_scan_memory.
    RankSource(std::string path, std::vector<FieldValueInfo> custom_fields, int threads, bool show_progress,
               std::optional<std::filesystem::path> spool_directory,
               std::optional<ScanRequest> scan = std::nullopt,
               std::optional<std::uint64_t> memory_limit = std::nullopt);
    ~RankSource();
    RankSource(const RankSource&) = delete;
    RankSource& operator=(const RankSource&) = delete;

    static constexpr std::uint64_t default_disk_scan_memory = std::uint64_t{1} << 30;

    [[nodiscard]] int get_thread_count() const { return threads_; }
    // Runs one pass over every rank and returns the rank count. progress_phase names the pass in
    // progress lines ("Progress 50% - <phase> rank 2/4"). Rethrows the error of the lowest
    // failing rank.
    std::uint32_t read_all(const Callbacks& callbacks, std::string_view progress_phase);
    // How the passes so far read the input, e.g. for a report line.
    [[nodiscard]] std::string describe() const;

private:
    std::string path_;
    std::vector<FieldValueInfo> custom_fields_;
    int threads_;
    bool show_progress_;
    bool rereadable_;
    std::optional<std::filesystem::path> spool_directory_;
    std::unique_ptr<RankSpool> spool_; // Created by the first pass, unless it scans.
    std::optional<std::string> spool_failure_; // Why the spool was dropped.
    std::optional<ScanRequest> scan_;
    std::optional<std::uint64_t> memory_limit_;
    int parse_threads_ = 0; // The threads the last parse ran on, if fewer than threads_ for memory.
    std::optional<ScannedTrace> scanned_; // Every pass reads it once the scan succeeded.
    bool scanned_to_disk_ = false;
    std::optional<std::string> scan_failure_; // Why the scan was given up, or for auto, why it went to disk.
    std::uint32_t passes_ = 0;
    std::uint32_t num_ranks_ = 0;

    std::uint32_t parse(const Callbacks& callbacks, std::string_view progress_phase);
    // Scans the whole input into scanned_ if scan_ is set; sets scan_failure_ if that fails.
    void scan();
    [[nodiscard]] std::expected<ScannedTrace, ScanFailure> scan_to_disk();
    void create_spool();
    [[nodiscard]] std::string describe_parsing() const;
    // Runs a pass over ranks that load returns, which is called concurrently, once per rank;
    // get_node_count gives a rank's node count before it is loaded.
    void read_loaded(const Callbacks& callbacks, std::string_view progress_phase,
                     const std::function<AnyRankView(std::uint32_t rank)>& load,
                     const std::function<std::uint32_t(std::uint32_t rank)>& get_node_count);
    void drop_spool(std::string reason);
};

} // namespace traceschema
#endif
