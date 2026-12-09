#ifndef LOGGOPSIM_RANKSOURCE_HPP
#define LOGGOPSIM_RANKSOURCE_HPP

#include "conversion/RankSpool.hpp"
#include "goal_parsing/Goal.hpp"
#include "trace_format/RecordLayout.hpp"

#include <cstdint>
#include <filesystem>
#include <functional>
#include <memory>
#include <optional>
#include <string>
#include <string_view>
#include <variant>
#include <vector>

namespace traceschema {

// A rank as one pass over a GOAL trace sees it: parsed from the text, or read back from the
// temporary file of an earlier pass. Pass handlers std::visit it with generic code.
using AnyRankView = std::variant<GoalRankView, SpooledRankView>;

// The ranks of a GOAL trace, for one or more conversion passes. The first pass parses the text:
// regular files on several threads, other inputs such as pipes serially. Later passes either parse
// the text again or, with a spool directory, read the ranks the first pass kept in a temporary
// file there (see RankSpool), which is faster and also works for pipes. If that file cannot be
// created or written, a warning is printed and later passes parse the text again; for a pipe,
// which cannot be read twice, that is an error.
class RankSource {
public:
    struct Callbacks {
        // Called concurrently for different ranks; thread is in [0, get_thread_count()).
        std::function<void(std::uint32_t rank, int thread, const AnyRankView& view)> analyse;
        // Called after analyse for one rank at a time; optional.
        std::function<void(std::uint32_t rank, const AnyRankView& view)> finish;
        // Call finish in rank order (needed when it writes output sequentially).
        bool finish_in_rank_order = false;
    };

    // threads <= 0 selects the OpenMP default. spool_directory: where the first pass keeps the
    // parsed ranks; nullopt parses the text in every pass.
    RankSource(std::string path, std::vector<FieldValueInfo> custom_fields, int threads, bool show_progress,
               std::optional<std::filesystem::path> spool_directory);
    ~RankSource();
    RankSource(const RankSource&) = delete;
    RankSource& operator=(const RankSource&) = delete;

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
    std::unique_ptr<RankSpool> spool_;
    std::optional<std::string> spool_failure_; // Why the spool was dropped.
    std::uint32_t passes_ = 0;
    std::uint32_t num_ranks_ = 0;

    std::uint32_t parse(const Callbacks& callbacks, std::string_view progress_phase);
    void read_spool(const Callbacks& callbacks, std::string_view progress_phase);
    void drop_spool(std::string reason);
};

} // namespace traceschema
#endif
