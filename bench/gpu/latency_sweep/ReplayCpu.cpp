// The replay on CPU threads: the instructions in recorded order, each for a batch of settings at
// once, in loops that the compiler turns into SIMD instructions (AVX2 on x86, NEON or SVE on ARM).
#include "Program.hpp"

#include <algorithm>
#include <chrono>

#include <omp.h>

namespace latency_sweep {
namespace {

// Signed 64-bit integers: AVX2 compares no unsigned ones, and no simulated time reaches 2^63.
using Time = std::int64_t;

struct Batch {
    std::size_t count;
    std::vector<Time> clocks, slots;
};

void run(const Program& program, const Settings& settings, std::size_t first, std::size_t count, Batch& batch,
         Result& result, bool with_hosts) {
    const std::size_t clocks_per_host = program.cpus + std::size_t{2} * program.nics;
    batch.clocks.assign(program.hosts * clocks_per_host * count, 0);
    batch.slots.resize(std::size_t{program.slots} * count);
    const auto *const L = settings.L.data() + first, *const o = settings.o.data() + first,
               *const g = settings.g.data() + first, *const G = settings.G.data() + first,
               *const O = settings.O.data() + first;
    for (const auto& instruction : program.instructions) {
        auto* const host = batch.clocks.data() + instruction.host * clocks_per_host * count;
        auto* __restrict const no = host + instruction.cpu * count;
        auto* __restrict const gs = host + (program.cpus + std::size_t{2} * instruction.nic) * count;
        auto* __restrict const gr = gs + count;
        const auto* __restrict const in = instruction.in == no_slot ? nullptr : batch.slots.data() + instruction.in * count;
        auto* __restrict const out = instruction.out == no_slot ? nullptr : batch.slots.data() + instruction.out * count;
        const auto calculation = static_cast<Time>(instruction.calculation);
        const std::uint32_t size = instruction.size;
        // (size - 1) * x, where a size of 0 wraps around as in LogGOPSim.
        const auto times = [size](std::uint32_t x) {
            return static_cast<Time>(std::uint64_t{size} * x) - static_cast<Time>(x);
        };
        switch (instruction.operation) {
        case Calculate:
#pragma omp simd
            for (std::size_t k = 0; k < count; ++k) no[k] += calculation;
            break;
        case Send:
#pragma omp simd
            for (std::size_t k = 0; k < count; ++k) {
                const auto t = std::max<Time>(no[k] + calculation, gs[k]);
                no[k] = t + o[k] + times(O[k]);
                gs[k] = t + g[k] + times(G[k]);
                out[k] = t;
            }
            break;
        case Message: {
            // LogGOPSim takes the larger as unsigned numbers, where a wrapped one is the largest.
            const bool wraps = size == 0;
#pragma omp simd
            for (std::size_t k = 0; k < count; ++k) {
                const auto t = std::max<Time>(std::max<Time>(no[k] + calculation, gr[k]), in[k] + o[k] + L[k]);
                const auto a = times(O[k]), b = times(G[k]);
                const auto larger = wraps ? (a == 0 ? b : b == 0 ? a : std::max(a, b)) : std::max(a, b);
                no[k] = t + o[k] + larger;
                gr[k] = t + g[k] + b;
                if (out) out[k] = t;
            }
            break;
        }
        case Post:
#pragma omp simd
            for (std::size_t k = 0; k < count; ++k) out[k] = no[k] += calculation;
            break;
        case Release:
#pragma omp simd
            for (std::size_t k = 0; k < count; ++k) {
                no[k] = std::max<Time>(no[k] + calculation, in[k]);
                gs[k] = std::max<Time>(gs[k], in[k]);
            }
            break;
        }
    }
    for (std::uint32_t host = 0; host < program.hosts; ++host)
        for (std::size_t k = 0; k < count; ++k) {
            Time last = 0;
            for (std::uint32_t cpu = 0; cpu < program.cpus; ++cpu)
                last = std::max(last, batch.clocks[(host * clocks_per_host + cpu) * count + k]);
            auto& finish = result.finish[first + k];
            finish = std::max(finish, static_cast<std::uint64_t>(last));
            if (with_hosts) result.host_finish[host * settings.size() + first + k] = static_cast<std::uint64_t>(last);
        }
}

} // namespace

Result replay_on_cpu(const Program& program, const Settings& settings, int threads, std::size_t batch_size,
                     bool with_hosts) {
    Result result;
    if (batch_size == 0) {
        // As many settings as keep a batch's clocks and slots within about 384 KiB, between 16 and
        // 64: on an i9-9900K (256 KiB L2 per core) larger batches were slower, smaller ones too.
        const std::size_t per_setting = (program.slots + std::size_t{program.hosts} * (program.cpus + 2 * program.nics)) * 8;
        batch_size = std::clamp<std::size_t>((std::size_t{384} << 10) / std::max<std::size_t>(per_setting, 1) / 16 * 16, 16, 64);
    }
    const auto start = std::chrono::steady_clock::now();
    result.finish.assign(settings.size(), 0);
    if (with_hosts) result.host_finish.assign(settings.size() * program.hosts, 0);
    const auto batches = (settings.size() + batch_size - 1) / batch_size;
#pragma omp parallel num_threads(threads)
    {
        Batch batch;
#pragma omp for schedule(dynamic)
        for (std::size_t index = 0; index < batches; ++index) {
            const auto first = index * batch_size;
            run(program, settings, first, std::min(batch_size, settings.size() - first), batch, result, with_hosts);
        }
    }
    result.seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
    result.slots = program.slots;
    result.bytes = (program.slots + std::uint64_t{program.hosts} * (program.cpus + 2 * program.nics)) *
                   std::min(batch_size, settings.size()) * sizeof(Time) * std::min<std::uint64_t>(threads, batches);
    return result;
}

} // namespace latency_sweep
