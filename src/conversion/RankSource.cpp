#include "conversion/RankSource.hpp"
#include "conversion/goal_parsing/GoalReader.hpp"
#include "conversion/goal_parsing/ParallelGoalReader.hpp"
#include "conversion/RankTasks.hpp"
#include "conversion/goal_scan/GoalScan.hpp"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <exception>
#include <iostream>
#include <mutex>
#include <stdexcept>
#include <type_traits>
#include <utility>

namespace traceschema {
namespace {

// Prints a line whenever the completed percentage of a pass grows. Ranks may complete on several
// threads at once; the lines still show a growing percentage.
class Progress {
public:
    Progress(bool show, std::string_view phase) : show_(show), phase_(phase) {}

    void advance(std::uint32_t total) {
        if (!show_) return;
        const auto completed = completed_.fetch_add(1, std::memory_order_relaxed) + 1;
        const auto percent = static_cast<int>(std::round(static_cast<double>(completed) / total * 100));
        if (percent <= printed_percent_.load(std::memory_order_relaxed)) return;
        const std::lock_guard lock(print_mutex_);
        if (percent <= printed_percent_.load(std::memory_order_relaxed)) return;
        printed_percent_.store(percent, std::memory_order_relaxed);
        // Flushed, so that progress also shows when the output goes to a pipe or a log.
        std::cout << "Progress " << percent << "% - " << phase_ << " rank " << completed << '/' << total << std::endl;
    }

private:
    bool show_;
    std::string_view phase_;
    std::atomic<std::uint32_t> completed_{0};
    std::atomic<int> printed_percent_{0};
    std::mutex print_mutex_;
};

// A parsed rank's graph takes up to about this many bytes per byte of its text: twice for the
// recorded Llama workload, with eight custom fields, up to four for the shorter lines of Grok.
constexpr std::uint64_t parsed_bytes_per_text_byte = 4;

// The threads that parse at once, so that their ranks' graphs fit memory_limit. A pass that
// finishes ranks keeps up to about twice as many graphs, as ranks wait for their turn.
int get_parse_threads(int threads, std::optional<std::uint64_t> memory_limit, std::uint64_t largest_rank_bytes,
                      bool finishes) {
    if (!memory_limit) return threads;
    const auto per_thread = largest_rank_bytes * parsed_bytes_per_text_byte * (finishes ? 2 : 1);
    if (per_thread == 0) return threads;
    return static_cast<int>(std::clamp<std::uint64_t>(*memory_limit / per_thread, 1, static_cast<std::uint64_t>(threads)));
}

// Nodes per task when loaded ranks are analysed (see rank_tasks::run_pieces): a larger rank is
// analysed in pieces of this many nodes, the first of which also analyses the rank as a whole;
// smaller ranks are analysed together. Enough that a task costs much more than handing it out,
// few enough that a rank of a few hundred thousand nodes keeps a dozen threads busy.
constexpr std::uint32_t nodes_per_piece = std::uint32_t{1} << 15;

void analyse_whole(const RankSource::Callbacks& callbacks, std::uint32_t rank, int thread, const AnyRankView& view) {
    if (callbacks.analyse_rank) callbacks.analyse_rank(rank, thread, view);
    if (callbacks.analyse_nodes)
        callbacks.analyse_nodes(rank, thread, view, std::visit([](const auto& ranked) { return get_all_nodes(ranked); }, view));
}

} // namespace

RankSource::RankSource(std::string path, std::vector<FieldValueInfo> custom_fields, int threads, bool show_progress,
                       std::optional<std::filesystem::path> spool_directory, std::optional<ScanRequest> scan,
                       std::optional<std::uint64_t> memory_limit)
    : path_(std::move(path)), custom_fields_(std::move(custom_fields)),
      threads_(rank_tasks::get_thread_count(threads)), show_progress_(show_progress),
      rereadable_(ParallelGoalReader::supports(path_)), spool_directory_(std::move(spool_directory)), scan_(scan),
      memory_limit_(memory_limit) {}

RankSource::~RankSource() = default;

void RankSource::drop_spool(std::string reason) {
    spool_.reset();
    if (!rereadable_)
        throw std::runtime_error(reason + "; the input is not a regular file, so it cannot be parsed again instead "
                                 "(--temporary-directory picks another directory)");
    std::fprintf(stderr, "Warning: %s; later passes parse the input again instead "
                         "(--temporary-directory picks another directory).\n", reason.c_str());
    spool_failure_ = std::move(reason);
}

std::uint32_t RankSource::read_all(const Callbacks& callbacks, std::string_view progress_phase) {
    if (passes_ == 0) {
        scan();
        if (!scanned_ && spool_directory_) create_spool();
    }
    if (scanned_) {
        num_ranks_ = scanned_->num_ranks;
        read_loaded(callbacks, progress_phase, [&](std::uint32_t rank) { return scanned_->load(rank); },
                    [&](std::uint32_t rank) { return scanned_->get_node_count(rank); });
    } else if (passes_ > 0 && spool_) {
        read_loaded(callbacks, progress_phase, [&](std::uint32_t rank) { return spool_->load(rank); },
                    [&](std::uint32_t rank) { return spool_->get_node_count(rank); });
    } else {
        if (passes_ > 0 && !rereadable_)
            throw std::invalid_argument("The input is not a regular file, so it can be read only once; "
                                        "keep the parsed ranks in a temporary file instead (--read=parse-once)");
        const auto num_ranks = parse(callbacks, progress_phase);
        if (passes_ > 0 && num_ranks != num_ranks_) throw std::invalid_argument("Rank count changed between input passes");
        num_ranks_ = num_ranks;
    }
    ++passes_;
    return num_ranks_;
}

std::uint32_t RankSource::parse(const Callbacks& callbacks, std::string_view progress_phase) {
    // Only the first pass fills the spool. After a failure the remaining ranks are not stored.
    std::atomic<bool> spooling = passes_ == 0 && spool_;
    std::mutex failure_mutex;
    std::optional<std::string> failure;
    const auto keep = [&](const Goal& graph, int thread) {
        if (!spooling.load(std::memory_order_relaxed)) return;
        try {
            spool_->append(graph, thread);
        } catch (const std::exception& error) {
            spooling = false;
            const std::lock_guard lock(failure_mutex);
            if (!failure) failure = error.what();
        }
    };
    Progress progress(show_progress_, progress_phase);
    std::uint32_t num_ranks = 0;
    if (rereadable_) {
        ParallelGoalReader reader(path_, custom_fields_);
        num_ranks = reader.get_num_ranks();
        const auto threads = get_parse_threads(threads_, memory_limit_, reader.get_largest_rank_bytes(),
                                               static_cast<bool>(callbacks.finish));
        parse_threads_ = std::min(parse_threads_ == 0 ? threads_ : parse_threads_, threads);
        // A rank is complete once finished, or analysed if there is nothing to finish.
        const auto finish = [&](Goal& graph) {
            callbacks.finish(graph.GetRank(), GoalRankView(graph));
            progress.advance(num_ranks);
        };
        reader.read_all(threads, {
            .analyse = [&](int thread, const Goal& graph) {
                keep(graph, thread);
                analyse_whole(callbacks, graph.GetRank(), thread, GoalRankView(graph));
                if (!callbacks.finish) progress.advance(num_ranks);
            },
            .finish = callbacks.finish ? finish : std::function<void(Goal&)>{},
        });
    } else {
        GoalReader reader(path_, custom_fields_);
        while (const auto graph = reader.read_rank()) {
            keep(*graph, 0);
            const AnyRankView view = GoalRankView(*graph);
            analyse_whole(callbacks, graph->GetRank(), 0, view);
            if (callbacks.finish) callbacks.finish(graph->GetRank(), view);
            progress.advance(reader.get_num_ranks());
        }
        num_ranks = reader.get_num_ranks();
    }
    if (spooling) {
        try {
            spool_->finish_writing();
        } catch (const std::exception& error) {
            failure = error.what();
        }
    }
    if (failure) drop_spool(std::move(*failure));
    return num_ranks;
}

void RankSource::scan() {
    if (!scan_) return;
    std::expected<ScannedTrace, ScanFailure> scanned = std::unexpected(ScanFailure{.message = "the input is not a regular file"});
    if (rereadable_ && scan_->force_disk) {
        scanned = scan_to_disk();
    } else if (rereadable_) {
        scanned = scan_goal(path_, custom_fields_, scan_->processor, threads_, memory_limit_);
        // Columns too large for memory: the scan goes to disk instead.
        if (!scanned && scanned.error().reason == ScanFailure::Reason::TooLarge && spool_directory_) {
            scan_failure_ = std::move(scanned.error().message);
            scanned = scan_to_disk();
            if (!scanned) scanned.error().message = *scan_failure_ + "; so did the scan to disk: " + scanned.error().message;
        }
    }
    if (!scanned) {
        // The parser reads what the scan cannot, and reports the error if the input is invalid.
        auto& message = scanned.error().message;
        if (!scan_->automatic) std::fprintf(stderr, "Warning: %s; the input is parsed instead.\n", message.c_str());
        scan_failure_ = std::move(message);
        return;
    }
    scanned_ = std::move(*scanned);
}

std::expected<ScannedTrace, ScanFailure> RankSource::scan_to_disk() {
    if (!spool_directory_) return std::unexpected(ScanFailure{.message = "the scan to disk needs a temporary directory"});
    scanned_to_disk_ = true;
    return scan_goal_to_disk(path_, custom_fields_, threads_, *spool_directory_,
                             memory_limit_.value_or(default_disk_scan_memory));
}

void RankSource::create_spool() {
    try {
        spool_ = std::make_unique<RankSpool>(*spool_directory_, custom_fields_, threads_);
    } catch (const std::exception& error) {
        drop_spool(error.what());
    }
}

void RankSource::read_loaded(const Callbacks& callbacks, std::string_view progress_phase,
                             const std::function<AnyRankView(std::uint32_t rank)>& load,
                             const std::function<std::uint32_t(std::uint32_t rank)>& get_node_count) {
    Progress progress(show_progress_, progress_phase);
    // A rank is loaded by its first piece to run, and lives until it is finished, or without
    // finishing, until its last piece is done.
    std::vector<std::optional<AnyRankView>> loaded(num_ranks_);
    std::vector<std::once_flag> load_once(num_ranks_);
    std::vector<std::uint32_t> node_counts(num_ranks_);
    for (std::uint32_t rank = 0; rank < num_ranks_; ++rank) node_counts[rank] = get_node_count(rank);
    // Without finishing, a rank is done once its last piece is, in any order.
    const auto release = [&](std::uint32_t rank) {
        loaded[rank].reset();
        progress.advance(num_ranks_);
    };
    rank_tasks::run_pieces(num_ranks_, threads_, {
        .get_work = [&](std::uint32_t rank) { return std::uint64_t{node_counts[rank]}; },
        .work_per_task = nodes_per_piece,
        .process = [&](std::uint32_t rank, std::uint32_t piece, int thread) {
            std::call_once(load_once[rank], [&] { loaded[rank].emplace(load(rank)); });
            const auto& view = *loaded[rank];
            if (piece == 0 && callbacks.analyse_rank) callbacks.analyse_rank(rank, thread, view);
            if (!callbacks.analyse_nodes) return;
            const auto first = piece * nodes_per_piece;
            const auto last = std::min(node_counts[rank], first + nodes_per_piece);
            const auto nodes = std::visit([&](const auto& ranked) -> NodeRange {
                if constexpr (SplittableRankView<std::decay_t<decltype(ranked)>>) return get_node_range(ranked, first, last);
                else throw std::logic_error("A loaded rank cannot be split into node ranges");
            }, view);
            callbacks.analyse_nodes(rank, thread, view, nodes);
        },
        .complete = callbacks.finish ? std::function<void(std::uint32_t)>{} : release,
        .finish = callbacks.finish ? std::function<void(std::uint32_t)>([&](std::uint32_t rank) {
            callbacks.finish(rank, *loaded[rank]);
            release(rank);
        }) : std::function<void(std::uint32_t)>{},
    });
}

std::string RankSource::describe() const {
    if (scanned_ && scanned_to_disk_) {
        const auto read = scan_->automatic ? "auto" : scan_->processor == ScanProcessor::Cpu ? "scan-cpu" : "scan-gpu";
        const auto description = std::string("Input scanned once on CPU threads into temporary files (--read=") + read + ")";
        if (scan_->force_disk) return description + ", as forced by " + std::string(force_disk_scan_variable) + '.';
        return description + ", as its columns did not fit in memory: " + *scan_failure_ + '.';
    }
    if (scanned_) {
        if (scan_->automatic) return "Input scanned once on CPU threads (--read=auto).";
        return scan_->processor == ScanProcessor::Cpu ? "Input scanned once on CPU threads (--read=scan-cpu)."
                                                      : "Input scanned once on the GPU (--read=scan-gpu).";
    }
    auto description = describe_parsing();
    if (parse_threads_ > 0 && parse_threads_ < threads_)
        description += " Parsing ran on " + std::to_string(parse_threads_) + " of " + std::to_string(threads_) +
                       " threads to reduce memory use.";
    if (scan_failure_) description += " The scan was given up: " + *scan_failure_ + '.';
    return description;
}

std::string RankSource::describe_parsing() const {
    if (passes_ <= 1) return "Input parsed once.";
    const auto passes = std::to_string(passes_);
    if (spool_) {
        const auto others = passes_ == 2 ? std::string("the other pass reads")
                                         : "the other " + std::to_string(passes_ - 1) + " passes read";
        return "Input parsed once; " + others + " the parsed ranks from a temporary file of " +
               std::to_string(spool_->get_size_bytes()) + " bytes.";
    }
    if (spool_failure_) return "Input parsed in each of the " + passes + " passes, as the temporary file failed: " + *spool_failure_ + '.';
    return "Input parsed in each of the " + passes + " passes (--read=parse-each-pass).";
}

} // namespace traceschema
