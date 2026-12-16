// A recorded LogGOPSim run (EventRecorder.hpp) as a program that computes the run's times again,
// for any number of network settings at once.
//
// LogGOPSim keeps three kinds of clocks per host: when each CPU is free (no), and when each NIC
// can send (gs) and receive (gr) again. Every event reads and moves clocks of its host with
// additions and maxima only; hosts influence each other only through the times carried by messages
// and by rendezvous releases. Given the order of the events, the resources they use and which
// receive each message matched, an event is therefore one instruction, whatever L, o, g, G and O
// are:
//
//   every instruction first adds `calculation` to its CPU's clock (calculations are folded into
//   the next instruction on the same CPU)
//   Send      t = max(no, gs);              no = t + o + (size-1) O;  gs = t + g + (size-1) G;  out = t
//   Message   t = max(in + o + L, no, gr);  no = t + o + (size-1) max(O, G);  gr = t + g + (size-1) G;
//             out = t, if it releases a rendezvous sender
//   Post      out = no     (the time of a receive that later releases a waiting rendezvous sender)
//   Release   no = max(no, in);  gs = max(gs, in)
//
// `in` and `out` are slots that each carry one value from one instruction to another, usually of
// another host. At the recorded setting the result equals LogGOPSim's exactly. At another setting
// it assumes the recorded order: LogGOPSim might have started a calculation before a message that
// now arrives later, for example. S must stay as recorded, as it decides which messages use
// rendezvous.
#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace latency_sweep {

constexpr std::uint32_t no_slot = 0xFFFFFFFFu;

// On the GPU, hosts run ahead of the recorded order, so a slot that is used more than once must say
// which use it is at: use n is empty until its writer stores the value, full until its reader has
// read it, and then use n + 1 is empty. The upper 12 bits hold 2 n (empty) or 2 n + 1 (full), the
// lower 52 the time (2^52 ns are 52 days). assign_slots never uses a slot more often than that
// counts, so a state is never mistaken for another.
constexpr unsigned time_bits = 52;
constexpr std::uint64_t time_mask = (std::uint64_t{1} << time_bits) - 1;
constexpr std::uint32_t most_uses = 2047;

enum Operation : std::uint8_t { Calculate = 0, Send = 1, Message = 2, Post = 3, Release = 4 };

struct Instruction {
    std::uint64_t calculation;
    std::uint32_t size;
    std::uint32_t in, out;
    std::uint32_t host;
    std::uint8_t operation, cpu, nic;
    std::uint8_t frees_in; // 1: `in` is used again later, so its reader must mark it empty.
    std::uint16_t in_use, out_use; // Which use of the slots `in` and `out` this is, from 0.
};
static_assert(sizeof(Instruction) == 32);

struct Program {
    std::uint32_t hosts = 0, cpus = 0, nics = 0;
    std::uint64_t events = 0;   // Executed events recorded.
    std::uint64_t messages = 0;
    std::uint64_t recorded_finish = 0; // The last clock at the recorded setting, if it was computed.
    std::vector<Instruction> instructions; // In recorded order, or host by host (order_by_host).
    std::vector<std::uint64_t> first_instructions; // By host, plus one past the last; after order_by_host.
    std::uint32_t slots = 0;
};

// Reads a recording. Throws std::runtime_error if it is damaged or uses sizes beyond 32 bits.
[[nodiscard]] Program read_recording(const std::string& path);

// Gives every value a slot. With most_slots = 0, as few slots as the recorded order needs (the last
// slot freed is used first, which keeps them in the cache). Otherwise up to most_slots, each reused
// as late as possible, so that hosts that run ahead of the recorded order rarely wait for one.
// Throws std::runtime_error if most_slots is too few. Call it once, on a program as read.
void assign_slots(Program& program, std::uint32_t most_slots);

// The instructions host by host, each host's in recorded order. Slots must be assigned before.
void order_by_host(Program& program);

struct Settings {
    // One entry per setting each.
    std::vector<std::uint32_t> L, o, g, G, O;
    [[nodiscard]] std::size_t size() const { return L.size(); }
};

struct Result {
    std::vector<std::uint64_t> finish; // By setting: when the last CPU clock stops.
    std::vector<std::uint64_t> host_finish; // [host * settings + setting], if asked for.
    double seconds = 0;          // Without loading the program.
    double upload_seconds = 0;   // GPU: copying the program.
    std::uint32_t launches = 0;  // GPU: kernel launches.
    std::uint32_t passes = 0;    // GPU: groups of settings run one after another.
    std::uint64_t slots = 0;
    std::uint64_t bytes = 0;     // Memory for the slots and clocks.
};

// On threads CPU threads, each a batch of `batch` settings at a time (0: fitting the cache), in
// recorded order.
[[nodiscard]] Result replay_on_cpu(const Program& program, const Settings& settings, int threads, std::size_t batch,
                                   bool with_hosts);

struct GpuOptions {
    std::size_t settings_per_pass = 0; // 0: as many as fit.
    std::uint64_t memory_bytes = 0;    // 0: 85% of the free GPU memory.
    std::uint64_t slots = 0;           // 0: chosen from the recording.
    bool with_hosts = false;
};
// Takes the program in recorded order without slots: it assigns them for the memory available.
[[nodiscard]] Result replay_on_gpu(const Program& program, const Settings& settings, const GpuOptions& options);
[[nodiscard]] std::string describe_gpu(); // "" without a GPU or in a build without CUDA.

} // namespace latency_sweep
