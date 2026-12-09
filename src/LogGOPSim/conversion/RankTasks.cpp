#include "conversion/RankTasks.hpp"

#include <atomic>
#include <condition_variable>
#include <exception>
#include <limits>
#include <mutex>

#ifdef _OPENMP
#include <omp.h>
#endif

namespace rank_tasks {

int get_thread_count(int threads) {
    if (threads > 0) return threads;
#ifdef _OPENMP
    return omp_get_max_threads();
#else
    return 1;
#endif
}

static int get_thread_number() {
#ifdef _OPENMP
    return omp_get_thread_num();
#else
    return 0;
#endif
}

void run(std::uint32_t count, int threads, const std::function<void(std::uint32_t rank, int thread)>& process,
         const std::function<void(std::uint32_t rank)>& finish, bool in_rank_order) {
    // Ranks above the lowest failure so far are skipped; ranks below it still run, so the
    // reported error is the first one in rank order, as in a sequential pass.
    std::atomic<std::uint32_t> first_failure{std::numeric_limits<std::uint32_t>::max()};
    std::mutex error_mutex;
    std::exception_ptr error;
    const auto fail = [&](std::uint32_t rank) {
        const std::lock_guard lock(error_mutex);
        if (rank < first_failure.load()) {
            error = std::current_exception();
            first_failure.store(rank);
        }
    };
    const auto skipped = [&](std::uint32_t rank) { return rank > first_failure.load(std::memory_order_relaxed); };
    const auto run_process = [&](std::uint32_t rank) {
        if (skipped(rank)) return false;
        try {
            process(rank, get_thread_number());
            return true;
        } catch (...) {
            fail(rank);
            return false;
        }
    };
    const auto run_finish = [&](std::uint32_t rank) {
        if (!finish || skipped(rank)) return;
        try {
            finish(rank);
        } catch (...) {
            fail(rank);
        }
    };

    const auto ranks = static_cast<std::int64_t>(count);
    const int team = get_thread_count(threads);
    if (finish && in_rank_order) {
        // Each rank waits until the previous one is finished. Waiting threads sleep: with
        // `omp ordered` they spin, and when every core runs a thread the spinning starves the
        // thread that finishes. Ranks are handed out in order, so the previous rank is always
        // already being processed by another thread.
        std::mutex order_mutex;
        std::condition_variable order_changed;
        std::int64_t next_to_finish = 0;
        #pragma omp parallel for schedule(dynamic, 1) num_threads(team)
        for (std::int64_t rank = 0; rank < ranks; ++rank) {
            const bool processed = run_process(static_cast<std::uint32_t>(rank));
            {
                std::unique_lock lock(order_mutex);
                order_changed.wait(lock, [&] { return next_to_finish == rank; });
            }
            // Only this rank can pass the wait until next_to_finish advances.
            if (processed) run_finish(static_cast<std::uint32_t>(rank));
            {
                const std::lock_guard lock(order_mutex);
                ++next_to_finish;
            }
            order_changed.notify_all();
        }
    } else {
        #pragma omp parallel for schedule(dynamic, 1) num_threads(team)
        for (std::int64_t rank = 0; rank < ranks; ++rank) {
            if (run_process(static_cast<std::uint32_t>(rank)) && finish) {
                #pragma omp critical(rank_tasks_finish)
                run_finish(static_cast<std::uint32_t>(rank));
            }
        }
    }
    if (error) std::rethrow_exception(error);
}

} // namespace rank_tasks
