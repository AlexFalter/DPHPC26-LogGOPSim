#include "conversion/RankSource.hpp"
#include "goal_parsing/GoalReader.hpp"
#include "goal_parsing/ParallelGoalReader.hpp"
#include "conversion/RankTasks.hpp"

#include <atomic>
#include <cmath>
#include <cstdio>
#include <exception>
#include <iostream>
#include <mutex>
#include <stdexcept>
#include <utility>

namespace traceschema {
namespace {

// Prints a line whenever the completed percentage of a pass grows. Not thread-safe: ranks are
// counted where they finish, one at a time.
class Progress {
public:
    Progress(bool show, std::string_view phase) : show_(show), phase_(phase) {}

    void advance(std::uint32_t total) {
        ++completed_;
        if (!show_) return;
        const auto percent = static_cast<int>(std::round(static_cast<double>(completed_) / total * 100));
        if (percent <= last_percent_) return;
        last_percent_ = percent;
        // Flushed, so that progress also shows when the output goes to a pipe or a log.
        std::cout << "Progress " << percent << "% - " << phase_ << " rank " << completed_ << '/' << total << std::endl;
    }

private:
    bool show_;
    std::string_view phase_;
    std::uint32_t completed_ = 0;
    int last_percent_ = 0;
};

} // namespace

RankSource::RankSource(std::string path, std::vector<FieldValueInfo> custom_fields, int threads, bool show_progress,
                       std::optional<std::filesystem::path> spool_directory)
    : path_(std::move(path)), custom_fields_(std::move(custom_fields)),
      threads_(rank_tasks::get_thread_count(threads)), show_progress_(show_progress),
      rereadable_(ParallelGoalReader::supports(path_)) {
    if (!spool_directory) return;
    try {
        spool_ = std::make_unique<RankSpool>(*spool_directory, custom_fields_, threads_);
    } catch (const std::exception& error) {
        drop_spool(error.what());
    }
}

RankSource::~RankSource() = default;

void RankSource::drop_spool(std::string reason) {
    spool_.reset();
    if (!rereadable_)
        throw std::runtime_error(reason + "; the input is not a regular file, so it cannot be parsed again instead "
                                 "([conversion] temporary_directory picks another directory)");
    std::fprintf(stderr, "Warning: %s; later passes parse the input again instead "
                         "([conversion] temporary_directory picks another directory).\n", reason.c_str());
    spool_failure_ = std::move(reason);
}

std::uint32_t RankSource::read_all(const Callbacks& callbacks, std::string_view progress_phase) {
    if (passes_ > 0 && spool_) {
        read_spool(callbacks, progress_phase);
    } else {
        if (passes_ > 0 && !rereadable_)
            throw std::invalid_argument("The input is not a regular file, so it can be read only once; "
                                        "keep the parsed ranks in a temporary file instead (reparse = false)");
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
        const auto finish = [&](Goal& graph) {
            if (callbacks.finish) callbacks.finish(graph.GetRank(), GoalRankView(graph));
            progress.advance(num_ranks);
        };
        reader.read_all(threads_, {
            .analyse = [&](int thread, const Goal& graph) {
                keep(graph, thread);
                if (callbacks.analyse) callbacks.analyse(graph.GetRank(), thread, GoalRankView(graph));
            },
            .finish = callbacks.finish || show_progress_ ? finish : std::function<void(Goal&)>{},
            .finish_in_rank_order = callbacks.finish_in_rank_order,
        });
    } else {
        GoalReader reader(path_, custom_fields_);
        while (const auto graph = reader.read_rank()) {
            keep(*graph, 0);
            const AnyRankView view = GoalRankView(*graph);
            if (callbacks.analyse) callbacks.analyse(graph->GetRank(), 0, view);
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

void RankSource::read_spool(const Callbacks& callbacks, std::string_view progress_phase) {
    Progress progress(show_progress_, progress_phase);
    // A rank lives from its load until it is finished.
    std::vector<std::optional<AnyRankView>> loaded(callbacks.finish ? num_ranks_ : 0);
    const auto finish = [&](std::uint32_t rank) {
        if (callbacks.finish) {
            callbacks.finish(rank, *loaded[rank]);
            loaded[rank].reset();
        }
        progress.advance(num_ranks_);
    };
    rank_tasks::run(
        num_ranks_, threads_,
        [&](std::uint32_t rank, int thread) {
            AnyRankView view = spool_->load(rank);
            if (callbacks.analyse) callbacks.analyse(rank, thread, view);
            if (callbacks.finish) loaded[rank].emplace(std::move(view));
        },
        callbacks.finish || show_progress_ ? finish : std::function<void(std::uint32_t)>{},
        callbacks.finish_in_rank_order);
}

std::string RankSource::describe() const {
    if (passes_ <= 1) return "Input parsed once.";
    const auto passes = std::to_string(passes_);
    if (spool_) {
        const auto others = passes_ == 2 ? std::string("the other pass reads")
                                         : "the other " + std::to_string(passes_ - 1) + " passes read";
        return "Input parsed once; " + others + " the parsed ranks from a temporary file of " +
               std::to_string(spool_->get_size_bytes()) + " bytes.";
    }
    if (spool_failure_) return "Input parsed in each of the " + passes + " passes, as the temporary file failed: " + *spool_failure_ + '.';
    return "Input parsed in each of the " + passes + " passes (reparse = true).";
}

} // namespace traceschema
