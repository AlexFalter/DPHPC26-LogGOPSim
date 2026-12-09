#ifndef LOGGOPSIM_RANKTASKS_HPP
#define LOGGOPSIM_RANKTASKS_HPP

#include <cstdint>
#include <functional>

// Runs per-rank work on OpenMP threads, with the results and errors of a sequential loop.
namespace rank_tasks {

// Threads run uses; threads <= 0 selects the OpenMP default (one without OpenMP).
[[nodiscard]] int get_thread_count(int threads);

// Runs process(rank, thread) for every rank below count, on up to get_thread_count(threads)
// threads; thread is in [0, that count). If finish is set, finish(rank) then runs for each
// processed rank, one rank at a time, in rank order. A failing rank skips the
// ranks above it, and the error of the lowest failing rank is rethrown, as in a sequential loop.
void run(std::uint32_t count, int threads, const std::function<void(std::uint32_t rank, int thread)>& process,
         const std::function<void(std::uint32_t rank)>& finish = {});

// Per-rank work whose amount is known up front. Threads take tasks of about work_per_task each:
// a rank of more work is processed in ceil(work / work_per_task) pieces, which may run
// concurrently on different threads, and consecutive ranks of less work are processed together.
struct PieceCallbacks {
    // A rank's work, e.g. its node count.
    std::function<std::uint64_t(std::uint32_t rank)> get_work;
    std::uint64_t work_per_task = 1;
    // Piece piece of a rank; thread as for run. A rank of at most work_per_task is piece 0 only.
    std::function<void(std::uint32_t rank, std::uint32_t piece, int thread)> process;
    // Optional: after a rank's last piece, on the thread that processed it, for ranks in any order.
    std::function<void(std::uint32_t rank)> complete;
    // Optional: then, for one rank at a time in rank order, as for run.
    std::function<void(std::uint32_t rank)> finish;
};

// Like run, with tasks of pieces of ranks. A rank fails if any of its pieces fails.
void run_pieces(std::uint32_t count, int threads, const PieceCallbacks& callbacks);

} // namespace rank_tasks
#endif
