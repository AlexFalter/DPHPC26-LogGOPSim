#include "conversion/RankTasks.hpp"

#include <algorithm>
#include <atomic>
#include <exception>
#include <limits>
#include <mutex>
#include <stdexcept>
#include <vector>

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
         const std::function<void(std::uint32_t rank)>& finish) {
    // Each rank a task of its own: the work of a rank is unknown until it is processed.
    run_pieces(count, threads, {
        .get_work = [](std::uint32_t) { return std::uint64_t{1}; },
        .work_per_task = 1,
        .process = [&](std::uint32_t rank, std::uint32_t, int thread) { process(rank, thread); },
        .finish = finish,
    });
}

namespace {

// Ranks first_rank .. end_rank - 1 whole, or one piece of a single rank.
struct Task {
    std::uint32_t first_rank, end_rank, piece;
};

// The tasks in rank order, with each rank's piece count and first task.
struct TaskList {
    std::vector<Task> tasks;
    std::vector<std::uint32_t> piece_counts, first_tasks;
};

TaskList create_tasks(std::uint32_t count, const PieceCallbacks& callbacks) {
    if (callbacks.work_per_task == 0) throw std::invalid_argument("Tasks need some work");
    TaskList list{.piece_counts = std::vector<std::uint32_t>(count), .first_tasks = std::vector<std::uint32_t>(count)};
    std::uint32_t group_start = 0; // The first rank not in a task yet.
    std::uint64_t group_work = 0;
    const auto close_group = [&](std::uint32_t end) {
        if (group_start < end) list.tasks.push_back({group_start, end, 0});
        group_start = end;
        group_work = 0;
    };
    for (std::uint32_t rank = 0; rank < count; ++rank) {
        const auto work = callbacks.get_work(rank);
        const auto pieces = (work + callbacks.work_per_task - 1) / callbacks.work_per_task;
        if (pieces > 1) {
            if (pieces > std::numeric_limits<std::uint32_t>::max()) throw std::invalid_argument("A rank has too many pieces");
            close_group(rank);
            list.piece_counts[rank] = static_cast<std::uint32_t>(pieces);
            list.first_tasks[rank] = static_cast<std::uint32_t>(list.tasks.size());
            for (std::uint32_t piece = 0; piece < pieces; ++piece) list.tasks.push_back({rank, rank + 1, piece});
            group_start = rank + 1;
        } else {
            list.piece_counts[rank] = 1;
            list.first_tasks[rank] = static_cast<std::uint32_t>(list.tasks.size()); // The group's task.
            group_work += std::max<std::uint64_t>(work, 1);
            if (group_work >= callbacks.work_per_task) close_group(rank + 1);
        }
    }
    close_group(count);
    if (list.tasks.size() > std::numeric_limits<std::uint32_t>::max()) throw std::invalid_argument("Too many tasks");
    return list;
}

} // namespace

void run_pieces(std::uint32_t count, int threads, const PieceCallbacks& callbacks) {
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

    const auto list = create_tasks(count, callbacks);
    std::vector<std::atomic<std::uint32_t>> remaining_pieces(count);
    for (std::uint32_t rank = 0; rank < count; ++rank)
        remaining_pieces[rank].store(list.piece_counts[rank], std::memory_order_relaxed);
    std::vector<std::atomic<bool>> failed(count);
    // Processes a piece; true if it was its rank's last, which then completed the rank.
    const auto run_piece = [&](std::uint32_t rank, std::uint32_t piece) {
        if (!skipped(rank)) {
            try {
                callbacks.process(rank, piece, get_thread_number());
            } catch (...) {
                fail(rank);
                failed[rank].store(true);
            }
        }
        if (remaining_pieces[rank].fetch_sub(1) != 1) return false;
        if (callbacks.complete) {
            try {
                callbacks.complete(rank);
            } catch (...) {
                fail(rank);
                failed[rank].store(true);
            }
        }
        return true;
    };

    // The threads take the tasks one at a time, in order, from one counter. OpenMP's dynamic
    // schedule does not do: by default (nonmonotonic) libomp gives each thread a block of tasks of
    // its own up front and lets threads steal from each other's blocks, so later ranks start
    // before earlier ones and finishing in order stalls; its monotonic dynamic schedule hands out
    // tasks in order, but at about 1.5 us each. Tasks of consecutive ranks also keep each thread's
    // per-rank data apart from the others'.
    const auto task_count = static_cast<std::uint32_t>(list.tasks.size());
    std::atomic<std::uint32_t> next_task{0};
    const auto take_task = [&] { return next_task.fetch_add(1, std::memory_order_relaxed); };
    const int team = get_thread_count(threads);

    if (!callbacks.finish) {
        #pragma omp parallel num_threads(team)
        for (auto task = take_task(); task < task_count; task = take_task()) {
            const auto& [first_rank, end_rank, piece] = list.tasks[task];
            for (auto rank = first_rank; rank < end_rank; ++rank) run_piece(rank, piece);
        }
        if (error) std::rethrow_exception(error);
        return;
    }

    // A processed rank does not wait for its turn: the thread that completes the next rank to
    // finish finishes it and every following completed rank, while the other threads go on
    // processing. A thread waits only before a task team or more tasks beyond the last task of
    // the next rank to finish, so at most about team tasks of work are processed but not yet
    // finished. Counting from the last task lets the pieces of a split rank all run.
    // Nothing takes a lock, as a contended mutex hands over through the kernel, which for many
    // small ranks cost more than the ranks themselves.
    enum State : std::uint8_t { Pending, Processed, Skipped };
    std::vector<std::atomic<std::uint8_t>> states(count);
    std::atomic<std::uint32_t> next_to_finish{0};
    std::atomic<bool> finishing{false}; // Whether a thread is finishing ranks.
    const auto completed = [&](std::uint32_t rank) { return rank < count && states[rank].load() != Pending; };
    const auto run_finish = [&](std::uint32_t rank) {
        if (skipped(rank)) return;
        try {
            callbacks.finish(rank);
        } catch (...) {
            fail(rank);
        }
    };
    // Finishes the completed ranks from next_to_finish on, unless another thread does. That
    // thread checks next_to_finish again after it stops, so no completed rank is left behind.
    // Waiting threads are woken whenever the next rank to finish moves to another task.
    const auto finish_completed = [&] {
        for (bool expected = false; finishing.compare_exchange_strong(expected, true); expected = false) {
            auto next = next_to_finish.load();
            while (completed(next)) {
                if (states[next].load() == Processed) run_finish(next);
                next_to_finish.store(++next);
                if (next == count || list.first_tasks[next] != list.first_tasks[next - 1]) next_to_finish.notify_all();
            }
            finishing.store(false);
            if (!completed(next)) return;
        }
    };
    const auto window = static_cast<std::uint32_t>(team);
    #pragma omp parallel num_threads(team)
    for (auto task = take_task(); task < task_count; task = take_task()) {
        // Tasks are taken in order, so the next rank to finish is already being processed.
        const auto too_far_ahead = [&](std::uint32_t next) {
            if (next >= count) return false;
            const auto last = list.first_tasks[next] + list.piece_counts[next] - 1;
            return task > last && task - last >= window;
        };
        for (auto next = next_to_finish.load(); too_far_ahead(next); next = next_to_finish.load())
            next_to_finish.wait(next);
        const auto& [first_rank, end_rank, piece] = list.tasks[task];
        for (auto rank = first_rank; rank < end_rank; ++rank)
            if (run_piece(rank, piece)) states[rank].store(failed[rank].load() ? Skipped : Processed);
        finish_completed();
    }
    if (error) std::rethrow_exception(error);
}

} // namespace rank_tasks
