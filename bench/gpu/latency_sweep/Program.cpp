#include "Program.hpp"

#include "EventRecorder.hpp"

#include <algorithm>
#include <deque>
#include <limits>
#include <memory>
#include <stdexcept>
#include <unordered_map>

namespace latency_sweep {
namespace {

using event_recorder::Record;

struct Closer {
    void operator()(std::FILE* file) const { std::fclose(file); }
};

// Calls visit(record) for every record of the file but the dependencies.
template<class Visit>
void for_each_record(const std::string& path, Visit visit) {
    const std::unique_ptr<std::FILE, Closer> file(std::fopen(path.c_str(), "rb"));
    if (!file) throw std::runtime_error("cannot open " + path);
    std::vector<Record> records(1 << 16);
    std::size_t total = 0;
    for (std::size_t count; (count = std::fread(records.data(), 1, records.size() * sizeof(Record), file.get())) > 0;) {
        if (count % sizeof(Record)) throw std::runtime_error(path + " ends in the middle of a record");
        for (std::size_t i = 0; i < count / sizeof(Record); ++i)
            if (records[i].kind != event_recorder::Dependency) visit(records[i]);
        total += count;
    }
    if (total == 0) throw std::runtime_error(path + " has no records");
}

std::uint64_t operation_key(std::uint32_t host, std::uint32_t node) { return std::uint64_t{host} << 32 | node; }

} // namespace

Program read_recording(const std::string& path) {
    Program program;
    // Receives that release a sender who was already waiting: their time is their CPU's clock when
    // they became ready, so only these need a Post. Values are named by the index of the instruction
    // that writes them until assign_slots.
    std::unordered_map<std::uint64_t, std::uint32_t> posts;
    std::uint64_t messages = 0, instructions = 0;
    for_each_record(path, [&](const Record& record) {
        program.hosts = std::max(program.hosts, record.host + 1);
        program.cpus = std::max<std::uint32_t>(program.cpus, record.cpu + 1);
        program.nics = std::max<std::uint32_t>(program.nics, record.nic + 1);
        if (record.kind == event_recorder::Receive && record.matched && record.rendezvous)
            posts.emplace(operation_key(record.host, record.node), no_slot);
        messages += record.kind == event_recorder::Message;
        instructions += record.kind == event_recorder::Send || record.kind == event_recorder::Message;
    });
    program.messages = messages;
    program.instructions.reserve(instructions + instructions / 8);
    std::unordered_map<std::uint64_t, std::uint32_t> sends; // In flight: their instructions.
    std::vector<std::uint64_t> calculations(std::size_t{program.hosts} * program.cpus);

    const auto emit = [&](Operation operation, std::uint32_t host, std::uint8_t cpu, std::uint8_t nic,
                          std::uint64_t size, std::uint32_t in, bool writes) {
        if (size > std::numeric_limits<std::uint32_t>::max())
            throw std::runtime_error("a message is larger than 4 GiB, which the replay does not support");
        const auto index = program.instructions.size();
        if (index >= no_slot) throw std::runtime_error("the recording has too many events");
        auto& calculation = calculations[std::size_t{host} * program.cpus + cpu];
        program.instructions.push_back({calculation, static_cast<std::uint32_t>(size), in,
                                        writes ? static_cast<std::uint32_t>(index) : no_slot, host, operation, cpu, nic, 0, 0, 0});
        calculation = 0;
        return static_cast<std::uint32_t>(index);
    };
    for_each_record(path, [&](const Record& record) {
        ++program.events;
        switch (record.kind) {
        case event_recorder::Calculation:
            calculations[std::size_t{record.host} * program.cpus + record.cpu] += record.size;
            break;
        case event_recorder::Send:
            sends[operation_key(record.host, record.node)] =
                emit(Send, record.host, record.cpu, record.nic, record.size, no_slot, true);
            break;
        case event_recorder::Post:
            if (const auto post = posts.find(operation_key(record.host, record.node)); post != posts.end())
                post->second = emit(Post, record.host, record.cpu, 0, 0, no_slot, true);
            break;
        case event_recorder::Receive:
            if (record.matched && record.rendezvous)
                emit(Release, record.peer, record.cpu, record.nic, 0,
                     posts.at(operation_key(record.host, record.node)), false);
            break;
        case event_recorder::Message: {
            const auto send = sends.find(operation_key(record.peer, record.peer_node));
            if (send == sends.end()) throw std::runtime_error(path + ": a message arrives that was never sent");
            const auto message = emit(Message, record.host, record.cpu, record.nic, record.size, send->second,
                                      record.rendezvous);
            sends.erase(send);
            if (record.rendezvous) emit(Release, record.peer, record.cpu, record.nic, 0, message, false);
            break;
        }
        default: throw std::runtime_error(path + ": unknown kind of record");
        }
    });
    if (!sends.empty()) throw std::runtime_error(path + ": a message never arrived");
    for (std::uint32_t host = 0; host < program.hosts; ++host)
        for (std::uint32_t cpu = 0; cpu < program.cpus; ++cpu)
            if (calculations[std::size_t{host} * program.cpus + cpu])
                emit(Calculate, host, static_cast<std::uint8_t>(cpu), 0, 0, no_slot, false);
    return program;
}

void assign_slots(Program& program, std::uint32_t most_slots) {
    // Every value is written once and read once, later. A slot is free for the next value once its
    // reader is done, so a writer that waits for that waits for an earlier instruction.
    struct Use {
        std::uint32_t slot = no_slot, use = 0;
    };
    constexpr auto nobody = ~std::size_t{0};
    std::vector<Use> use_of(program.instructions.size()); // By the instruction that writes the value.
    std::deque<Use> free;
    std::vector<std::size_t> last_readers; // By slot.
    program.slots = 0;
    for (std::size_t index = 0; index < program.instructions.size(); ++index) {
        auto& instruction = program.instructions[index];
        if (instruction.out != no_slot) {
            Use use;
            if (most_slots == 0 ? free.empty() : program.slots < most_slots) {
                use = {program.slots++, 0};
                last_readers.push_back(nobody);
            } else {
                if (free.empty()) throw std::runtime_error("too little memory for the messages in flight");
                use = free.front();
                free.pop_front();
                if (most_slots != 0 && use.use >= most_uses)
                    throw std::runtime_error("too little memory: a slot would be used too often");
                program.instructions[last_readers[use.slot]].frees_in = 1;
            }
            use_of[index] = use;
            instruction.out = use.slot;
            instruction.out_use = static_cast<std::uint16_t>(use.use);
        }
        if (instruction.in != no_slot) {
            // Until here, a reader names the instruction that writes its value.
            const auto use = use_of[instruction.in];
            instruction.in = use.slot;
            instruction.in_use = static_cast<std::uint16_t>(use.use);
            last_readers[use.slot] = index;
            if (most_slots == 0) free.push_front({use.slot, use.use + 1});
            else free.push_back({use.slot, use.use + 1});
        }
    }
}

void order_by_host(Program& program) {
    program.first_instructions.assign(program.hosts + std::size_t{1}, 0);
    for (const auto& instruction : program.instructions) ++program.first_instructions[instruction.host + 1];
    for (std::uint32_t host = 0; host < program.hosts; ++host)
        program.first_instructions[host + 1] += program.first_instructions[host];
    auto next = program.first_instructions;
    std::vector<Instruction> ordered(program.instructions.size());
    for (const auto& instruction : program.instructions) ordered[next[instruction.host]++] = instruction;
    program.instructions = std::move(ordered);
}

} // namespace latency_sweep
