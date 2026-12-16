// Records the order in which LogGOPSim executes its events, for bench/gpu/latency_sweep.
// Copied next to LogGOPSim.cpp by apply_recorder.py; not upstream.
//
// With LOGGOPSIM_RECORD_EVENTS=FILE, one 40-byte record per executed event goes to FILE (events
// that the simulator puts back into its queue are not recorded). The order, the resources and the
// message matching are all that latency_sweep needs to compute the same run's times again, or
// those for another L, o, g, G or O. LOGGOPSIM_RECORD_DEPENDENCIES=1 adds one record per
// dependency that an event satisfies. Unset, every hook is one branch on a cached pointer.
#pragma once

#include <cstdint>
#include <cstdio>
#include <cstdlib>

namespace event_recorder {

enum Kind : std::uint8_t {
    Calculation = 1, // host, cpu, size (its duration)
    Send = 2,        // host, cpu, nic, size
    Post = 3,        // host, cpu: the receive `node` becomes ready; its time is the CPU's next free time now
    Receive = 4,     // host: the receive `node` is executed; matched: to the waiting message of peer/peer_node
    Message = 5,     // host, cpu, nic, size: the message of peer/peer_node arrives; matched: to the receive `node`
    Dependency = 6,  // host: `node` started (start = 1) or finished, which its dependent peer_node waited for
};

struct Record {
    std::uint64_t time; // The simulated time of the event.
    std::uint64_t size;
    std::uint32_t host, node, peer, peer_node;
    std::uint8_t kind, cpu, nic, matched, rendezvous, start;
    std::uint8_t unused[2];
};
static_assert(sizeof(Record) == 40);

inline std::FILE* open_recording() {
    const char* path = std::getenv("LOGGOPSIM_RECORD_EVENTS");
    if (!path) return nullptr;
    std::FILE* file = std::fopen(path, "wb");
    if (!file) {
        std::perror(path);
        std::exit(1);
    }
    std::setvbuf(file, nullptr, _IOFBF, std::size_t{4} << 20);
    return file;
}

inline std::FILE* recording() {
    static std::FILE* const file = open_recording();
    return file;
}

inline bool with_dependencies() {
    static const bool value = std::getenv("LOGGOPSIM_RECORD_DEPENDENCIES") != nullptr;
    return value;
}

inline void write(const Record& record) {
    if (std::fwrite(&record, sizeof record, 1, recording()) != 1) {
        std::perror("LOGGOPSIM_RECORD_EVENTS");
        std::exit(1);
    }
}

inline void calculation(std::uint32_t host, std::uint32_t node, std::uint8_t cpu, std::uint64_t size, std::uint64_t time) {
    if (recording()) write({time, size, host, node, 0, 0, Calculation, cpu, 0, 0, 0, 0, {}});
}
inline void send(std::uint32_t host, std::uint32_t node, std::uint8_t cpu, std::uint8_t nic, std::uint64_t size,
                 std::uint64_t time) {
    if (recording()) write({time, size, host, node, 0, 0, Send, cpu, nic, 0, 0, 0, {}});
}
inline void post(std::uint32_t host, std::uint32_t node, std::uint8_t cpu, std::uint64_t time) {
    if (recording()) write({time, 0, host, node, 0, 0, Post, cpu, 0, 0, 0, 0, {}});
}
// cpu, nic: the receive's, which the simulator also uses for the sender it releases.
inline void receive(std::uint32_t host, std::uint32_t node, std::uint8_t cpu, std::uint8_t nic, bool matched,
                    std::uint32_t source, std::uint32_t source_node, bool rendezvous, std::uint64_t time) {
    if (recording())
        write({time, 0, host, node, source, source_node, Receive, cpu, nic, matched, rendezvous, 0, {}});
}
inline void message(std::uint32_t host, std::uint32_t node, std::uint8_t cpu, std::uint8_t nic, std::uint64_t size,
                    std::uint32_t source, std::uint32_t source_node, bool matched, bool rendezvous, std::uint64_t time) {
    if (recording())
        write({time, size, host, node, source, source_node, Message, cpu, nic, matched, rendezvous, 0, {}});
}
inline void dependency(std::uint32_t host, std::uint32_t node, std::uint32_t dependent, bool start) {
    if (recording() && with_dependencies())
        write({0, 0, host, node, host, dependent, Dependency, 0, 0, 0, 0, start, {}});
}
inline void finish() {
    if (recording() && std::fflush(recording()) != 0) {
        std::perror("LOGGOPSIM_RECORD_EVENTS");
        std::exit(1);
    }
}

} // namespace event_recorder
