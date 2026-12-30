#pragma once

#include "SimulationEvents.hpp"
#include "LogGOPSimAdapter.hpp"

#include <algorithm>
#include <cstdio>
#include <limits>
#include <memory>
#include <optional>
#include <variant>
#include <vector>

// How ready nodes and dependency counts are kept during the simulation.
enum class ScheduleMode {
    // Ready nodes are stored decoded; counts are decremented in the mapped file.
    Eager,
    // Ready nodes are stored as indices and decoded once, when the simulator takes them; counts are
    // kept in memory, so the mapped file is never written and its pages are never copied.
    Lazy,
};

// Lazy mode's dependency counters, one per node: the remaining count + 1, and 0 means "not read yet".
// On traces with few ranks they are most of lazy mode's memory, so they are as narrow as the trace's
// largest dependency count allows. The width is chosen once per file; the loops over the counters are
// compiled per width.
using LazyCounters = std::variant<std::vector<std::uint8_t>, std::vector<std::uint16_t>, std::vector<std::uint32_t>>;

// The narrowest counters that hold every count of the trace: at most the largest dependency count + 1.
// A self-describing header gives the largest count (the reader rejects records above it); a legacy
// file does not, so it keeps 32 bits.
inline LazyCounters narrowest_lazy_counters(const traceschema::LogGOPSimAdapter& adapter) {
    if (adapter.is_legacy()) return std::vector<std::uint32_t>{};
    const auto largest_counter = adapter.get_resource_count(traceschema::FieldId::DependencyCount);
    if (largest_counter <= std::numeric_limits<std::uint8_t>::max()) return std::vector<std::uint8_t>{};
    if (largest_counter <= std::numeric_limits<std::uint16_t>::max()) return std::vector<std::uint16_t>{};
    return std::vector<std::uint32_t>{};
}

// The event the simulator queues for a decoded node.
inline graph_node_properties to_event(const LogGOPSimNode& node) {
    graph_node_properties event{};
    event.target = node.Peer;
    event.size = node.Size;
    event.tag = node.Tag;
    event.proc = node.Proc;
    event.nic = node.Nic;
    switch (static_cast<traceschema::OperationType>(node.Type)) {
    case traceschema::OperationType::Send: event.type = OP_SEND; break;
    case traceschema::OperationType::Receive: event.type = OP_RECV; break;
    case traceschema::OperationType::Calculation: event.type = OP_LOCOP; break;
    default: throw std::invalid_argument("Invalid schedule operation type");
    }
    if (event.type == OP_SEND && event.target == ANY_SOURCE)
        throw std::invalid_argument("A send needs one receiver, not ANY");
    event.node_index = node.node_index;
    return event;
}

// Eager mode for one rank: ready nodes are stored decoded, and counts are decremented in the
// mapped file. The adapter handles the binary representation of either format.
class RankSchedule {
public:
    RankSchedule(traceschema::LogGOPSimAdapter& reader, std::uint32_t rank)
        : reader_(&reader), rank_(rank), ready_nodes_(reader.read_root_nodes(rank)) {}

    std::uint32_t GetNumNodes() const { return reader_->get_node_count(rank_); }
    // Recycle both vectors' capacity between ready batches.
    void GetExecutableNodes_DSN(std::vector<LogGOPSimNode>& output) {
        output.clear();
        output.swap(ready_nodes_);
    }

    using nodelist_t = std::vector<graph_node_properties>;
    void GetExecutableNodes(nodelist_t* output) {
        for (const auto& node : ready_nodes_) output->push_back(to_event(node));
        ready_nodes_.clear();
    }

    // Starting and finishing a node need only its lists of dependents, not its other fields.
    void MarkNodeAsStarted(std::uint32_t node_index) {
        release_dependents(reader_->read_dependents(rank_, node_index, traceschema::DependencyEvent::Start));
    }

    void MarkNodeAsDone(std::uint32_t node_index) {
        release_dependents(reader_->read_dependents(rank_, node_index, traceschema::DependencyEvent::Finish));
    }

private:
    void release_dependents(const traceschema::DependencyListView& dependents) {
        for (const auto index : dependents)
            if (reader_->decrement_dependency_count(rank_, index) == 0)
                ready_nodes_.push_back(reader_->read_node(rank_, index));
    }

    traceschema::LogGOPSimAdapter* reader_;
    std::uint32_t rank_;
    std::vector<LogGOPSimNode> ready_nodes_;
};

// Lazy mode for all ranks at once: the file is never written, and a node is decoded once, when the
// simulator takes it. There is one counter per node of the trace, at the rank's first node plus the
// node's index, and one list of the nodes released in the current round, for all ranks. Per-rank
// containers would cost each rank its own allocations and scatter the counters over the heap.
//
// The simulator asks for a round's ready nodes host by host, in ascending order, and every host that
// had a node released is asked in that round; end_round checks that every released node was taken.
class LazySchedule {
public:
    using nodelist_t = RankSchedule::nodelist_t;

    // counters: an empty vector of the counter type to use; 32 bits hold any count.
    explicit LazySchedule(traceschema::LogGOPSimAdapter& reader, LazyCounters counters = std::vector<std::uint32_t>{})
        : reader_(&reader), counters_(std::move(counters)) {
        const auto ranks = reader.get_rank_count();
        rank_start_.resize(std::size_t{ranks} + 1);
        for (std::uint32_t rank = 0; rank < ranks; ++rank) {
            rank_start_[rank + 1] = rank_start_[rank] + reader.get_node_count(rank);
            check_roots(rank);
        }
        // Each count is read from the file on its first decrement: entries hold the remaining
        // count + 1, and 0 means "not read yet".
        std::visit([&](auto& counters) { counters.resize(rank_start_.back()); }, counters_);
    }

    std::uint32_t GetNumNodes(std::uint32_t rank) const { return reader_->get_node_count(rank); }

    // The roots in the first round, the nodes released for the host in later ones.
    void GetExecutableNodes(std::uint32_t host, nodelist_t* output) {
        if (first_round_) {
            for (std::uint32_t position = 0; position < reader_->get_root_count(host); ++position)
                output->push_back(to_event(reader_->read_node(host, reader_->read_root(host, position))));
            return;
        }
        if (!ready_sorted_) {
            // Stable, so each host's nodes stay in release order.
            std::ranges::stable_sort(ready_, {}, &Ready::host);
            ready_sorted_ = true;
        }
        if (next_ready_ < ready_.size() && ready_[next_ready_].host < host)
            throw std::logic_error("A host with released nodes was not asked for them");
        for (; next_ready_ < ready_.size() && ready_[next_ready_].host == host; ++next_ready_)
            output->push_back(to_event(reader_->read_node(host, ready_[next_ready_].index)));
    }

    void end_round() {
        if (next_ready_ != ready_.size()) throw std::logic_error("A host with released nodes was not asked for them");
        first_round_ = false;
        ready_.clear();
        next_ready_ = 0;
        ready_sorted_ = true;
    }

    // Starting and finishing a node need only its lists of dependents, not its other fields.
    void MarkNodeAsStarted(std::uint32_t rank, std::uint32_t node_index) {
        release(rank, reader_->read_dependents(rank, node_index, traceschema::DependencyEvent::Start));
    }

    void MarkNodeAsDone(std::uint32_t rank, std::uint32_t node_index) {
        release(rank, reader_->read_dependents(rank, node_index, traceschema::DependencyEvent::Finish));
    }

private:
    struct Ready {
        std::uint32_t host, index;
    };

    // Rejects a malformed root list when the file is loaded, as eager mode does.
    void check_roots(std::uint32_t rank) const {
        for (std::uint32_t position = 0; position < reader_->get_root_count(rank); ++position) {
            const auto root = reader_->read_root(rank, position);
            if (position > 0 && root <= reader_->read_root(rank, position - 1))
                throw std::invalid_argument("Root indices must be ordered and distinct");
            if (reader_->read_dependency_count(rank, root) != 0)
                throw std::invalid_argument("Root node must have zero dependencies");
        }
    }

    void release(std::uint32_t rank, const traceschema::DependencyListView& dependents) {
        std::visit([&](auto& counters) { release(counters.data() + rank_start_[rank], rank, dependents); }, counters_);
    }

    template <typename Counter>
    void release(Counter* counters, std::uint32_t rank, const traceschema::DependencyListView& dependents) {
        for (const auto index : dependents) {
            auto& counter = counters[index];
            if (counter == 0) {
                const auto count = reader_->read_dependency_count(rank, index);
                // The width was chosen from the header's largest count, which the reader enforces;
                // this only guards against a reader that does not.
                if (count >= std::numeric_limits<Counter>::max())
                    throw std::invalid_argument("Dependency count exceeds the counter width");
                counter = static_cast<Counter>(count + 1);
            }
            if (counter == 1) throw std::invalid_argument("Dependency counter is already zero");
            if (--counter == 1) {
                if (!ready_.empty() && ready_.back().host > rank) ready_sorted_ = false;
                ready_.push_back({rank, index});
            }
        }
    }

    traceschema::LogGOPSimAdapter* reader_;
    LazyCounters counters_;
    std::vector<std::uint64_t> rank_start_; // a rank's first node among all; the last entry is the total
    std::vector<Ready> ready_;              // released this round, in release order unless sorted
    std::size_t next_ready_ = 0;
    bool ready_sorted_ = true;
    bool first_round_ = true;
};

class SimulationSchedule {
private:
    std::unique_ptr<traceschema::LogGOPSimAdapter> trace_adapter_;
    std::optional<LazySchedule> lazy_;

public:
    using schedules_t = std::vector<RankSchedule>;
    schedules_t schedules; // Eager mode only

    // The plan runner decoding a self-describing schedule, or "legacy".
    [[nodiscard]] std::string_view get_runner_name() const { return trace_adapter_->get_runner_name(); }
    // A hint that the node will be read soon; it changes no result.
    void prefetch_node(std::uint32_t rank, std::uint32_t index) const { trace_adapter_->prefetch_node(rank, index); }

    SimulationSchedule(const char* filename, bool save_mem, ScheduleMode mode = ScheduleMode::Eager)
        : trace_adapter_(create_adapter(filename, save_mem, mode)) {
        if (trace_adapter_->get_rank_count() == 0) throw std::invalid_argument("Simulation requires at least one rank");
        if (mode == ScheduleMode::Lazy) {
            lazy_.emplace(*trace_adapter_, narrowest_lazy_counters(*trace_adapter_));
        } else {
            schedules.reserve(trace_adapter_->get_rank_count());
            for (std::uint32_t rank = 0; rank < trace_adapter_->get_rank_count(); ++rank)
                schedules.emplace_back(*trace_adapter_, rank);
        }
        if (save_mem) {
            // The shared mapping writes counter updates back to the file; mark it as consumed.
            trace_adapter_->invalidate_shared_input();
            std::printf("The schedule will be invalid after this simulation!\n");
        }
    }

    std::uint32_t GetNumRanks() const { return trace_adapter_->get_rank_count(); }
    std::uint32_t GetNumNodes(std::uint32_t rank) const { return trace_adapter_->get_node_count(rank); }

    // Within a round, hosts are asked in ascending order; end_round closes the round.
    void GetExecutableNodes(std::uint32_t host, RankSchedule::nodelist_t* output) {
        if (lazy_) lazy_->GetExecutableNodes(host, output);
        else schedules[host].GetExecutableNodes(output);
    }
    void end_round() {
        if (lazy_) lazy_->end_round();
    }
    void MarkNodeAsStarted(std::uint32_t rank, std::uint32_t node_index) {
        if (lazy_) lazy_->MarkNodeAsStarted(rank, node_index);
        else schedules[rank].MarkNodeAsStarted(node_index);
    }
    void MarkNodeAsDone(std::uint32_t rank, std::uint32_t node_index) {
        if (lazy_) lazy_->MarkNodeAsDone(rank, node_index);
        else schedules[rank].MarkNodeAsDone(node_index);
    }

    std::uint32_t GetNumCPU() const {
        return static_cast<std::uint32_t>(trace_adapter_->get_resource_count(traceschema::FieldId::Cpu));
    }
    std::uint32_t GetNumNIC() const {
        return static_cast<std::uint32_t>(trace_adapter_->get_resource_count(traceschema::FieldId::Nic));
    }

private:
    // Lazy mode never writes the file, so a shared mapping would only invalidate it. Checked
    // before mapping, so a rejected combination leaves the file untouched.
    static std::unique_ptr<traceschema::LogGOPSimAdapter> create_adapter(
        const char* filename, bool save_mem, ScheduleMode mode) {
        if (save_mem && mode == ScheduleMode::Lazy)
            throw std::invalid_argument("--save-mem cannot be combined with --lazy-decoding");
        return std::make_unique<traceschema::LogGOPSimAdapter>(filename, save_mem);
    }
};
