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
// processed rank, one rank at a time, in rank order if in_rank_order. A failing rank skips the
// ranks above it, and the error of the lowest failing rank is rethrown, as in a sequential loop.
void run(std::uint32_t count, int threads, const std::function<void(std::uint32_t rank, int thread)>& process,
         const std::function<void(std::uint32_t rank)>& finish = {}, bool in_rank_order = false);

} // namespace rank_tasks
#endif
