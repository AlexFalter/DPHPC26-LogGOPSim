#pragma once

#include "ActiveQueue.hpp"
#include "SimulationEvents.hpp"

#include <algorithm>
#include <cstdint>
#include <queue>
#include <unordered_map>
#include <utility>
#include <vector>

#ifndef STRICT_ORDER
#error "WaitingOperations orders operations by insertion stamp, which needs STRICT_ORDER"
#endif

// Operations that wait for a busy CPU or NIC, retried without each failing again whenever another
// one gets the resources.
//
// LogGOPSim retries an operation whose CPU or NIC is busy by putting it back into the active queue
// at the time its resources are next free. When k operations wait for the same resources, each one
// that gets them makes the others fail again: about k^2/2 attempts, which dominates traces such as
// alltoall. Here, operations that failed and check the same resources (same host, type, CPU and
// NIC) form a group. Only some members, the active ones, are in the active queue; the others are
// parked. A member's effective key is (max(time, floor), stamp), where the floor is when the
// group's resources were next free at its last failure or success.
//
// Why the simulation is unchanged. Keys are (time, stamp), and a retry keeps the stamp.
// - Free times. nexto, nextgs and nextgr are written only by an operation that got the resource,
//   so that its free time was at most the operation's time, or raised to the current operation's
//   time. Hence an operation whose time is below a free time v does not change it.
// - Failed attempts. Under the LogGP backend (the caller disables grouping for the simple one) the
//   network query returns the attempt's time and has no side effects, so an attempt of operation X
//   at time t fails exactly when t < R, R being the latest free time of X's resources, and is then
//   retried at R. A failed attempt changes nothing else (the caller disables grouping where it
//   does: when printing attempts or counting them for the progress output).
// - Success keys. Between two successful attempts the state S is fixed, so X, held at key k,
//   succeeds at its success key s(k) = (max(time(k), R_X(S)), stamp of X): at k, or after failing
//   at k, at (R_X(S), stamp), where it then succeeds. The queue takes the smallest key first, so
//   the next successful attempt is that of the operation with the smallest success key, whatever
//   order the times come in: smaller keys are all failures. Members of a group share R(S).
// - Invariant: every pending operation has the same success key here as in the original. It holds
//   for an operation never retried (same key). A failure here keys X at (R(S), stamp), its success
//   key. Setting the floor to R(S) keeps every member's success key: max(t, R(S)) does not change.
//   When the attempt with key (tau, a) succeeds, an operation whose key k it leaves keeps its
//   success key unless R drops; by the first point, R drops only if it was at most tau, and then
//   k > (tau, a) and s(k) <= (tau, stamp of X) give k = (tau, stamp of X) in both runs.
// - Same next success. Every group with parked members has an active member whose key is at most
//   theirs. If the original's next success is that of a parked member Y, the group's active member
//   has a smaller key than Y's success key, so it comes first here, fails (its success key is
//   larger) and makes the next member active. Each such failure raises a member's key to its
//   success key, so after finitely many Y becomes active and succeeds first, as in the original.
//   Hence both runs perform the same successful attempts, in the same order and at the same times.
// - The floor. A failure here must key its operation at R(S), so the floor must not exceed R(S).
//   It is set only to the current R(S), but a free time can later drop below it: a message of
//   size 0 charges (size-1)*O or (size-1)*G, which wraps around to -O or -G. When the group's
//   R(S) is below the floor, the members at the floor take it as their own time (their effective
//   keys stay), and the floor restarts from R(S).
class WaitingOperations {
public:
    // Call for every operation taken from the queue, before it is attempted. Returns whether it was
    // an active member of a group; if so and its attempt succeeds, call succeeded.
    [[nodiscard]] bool take(const graph_node_properties& operation) {
        const auto group = groups_.find(group_of(operation));
        if (group == groups_.end()) return false;
        auto& active = group->second.active;
        const auto found = std::find(active.begin(), active.end(), key_of(operation));
        if (found == active.end()) return false;
        *found = active.back();
        active.pop_back();
        return true;
    }

    // The attempt of operation at operation.time failed. retry_time: the latest free time of its
    // resources, when the original retries it.
    void failed(graph_node_properties operation, btime_t retry_time, ActiveQueue& queue) {
        const auto key = group_of(operation);
        auto& group = groups_[key];
        set_floor(group, retry_time); // now group.floor == retry_time
        operation.time = retry_time;
        // Usually the operation would be parked at the floor and become active again at once: no
        // parked member has an earlier stamp. Then it goes straight back into the queue.
        if ((group.at_floor.empty() || operation.ts < group.at_floor.top().ts) && before_active(group, key_of(operation))) {
            group.active.push_back(key_of(operation));
            queue.push(operation);
            return;
        }
        group.at_floor.push(operation);
        activate(key, group, queue);
    }

    // An active member, taken with take, got its resources. free_time: the latest free time of
    // its resources now.
    void succeeded(const graph_node_properties& operation, btime_t free_time, ActiveQueue& queue) {
        const auto key = group_of(operation);
        auto& group = groups_.at(key);
        set_floor(group, free_time);
        activate(key, group, queue);
    }

private:
    using Key = std::pair<btime_t, btime_t>; // (time, insertion stamp)

    static Key key_of(const graph_node_properties& operation) { return {operation.time, operation.ts}; }

    struct LaterStamp {
        bool operator()(const graph_node_properties& a, const graph_node_properties& b) const {
            return a.ts > b.ts;
        }
    };
    struct LaterKey {
        bool operator()(const graph_node_properties& a, const graph_node_properties& b) const {
            return key_of(a) > key_of(b);
        }
    };
    template <class Later>
    using Heap = std::priority_queue<graph_node_properties, std::vector<graph_node_properties>, Later>;

    struct Group {
        btime_t floor = 0;
        std::vector<Key> active;     // keys of the members in the active queue
        Heap<LaterStamp> at_floor;   // parked, time <= floor: the effective time is the floor
        Heap<LaterKey> above_floor;  // parked, time > floor
    };

    // Host, type, CPU and NIC: the resources an attempt checks. A calculation uses no NIC.
    // The fields occupy disjoint bits, so different groups never share a key.
    static_assert(sizeof(graph_node_properties::host) <= 4 && sizeof(graph_node_properties::type) == 1 &&
                      sizeof(graph_node_properties::proc) == 1 && sizeof(graph_node_properties::nic) <= 2,
                  "group_of packs host, type, CPU and NIC into disjoint bits of 64");
    static std::uint64_t group_of(const graph_node_properties& operation) {
        const std::uint64_t nic = operation.type == OP_LOCOP ? 0 : operation.nic;
        return std::uint64_t{operation.host} | std::uint64_t{static_cast<std::uint8_t>(operation.type)} << 32 |
               std::uint64_t{operation.proc} << 40 | nic << 48;
    }

    // The group's resources are next free at free_time, in the current state: that is the floor.
    static void set_floor(Group& group, btime_t free_time) {
        if (free_time < group.floor) freeze_floor(group);
        if (free_time <= group.floor) return;
        group.floor = free_time;
        while (!group.above_floor.empty() && group.above_floor.top().time <= free_time) {
            group.at_floor.push(group.above_floor.top());
            group.above_floor.pop();
        }
    }

    // Gives the members at the floor its time as their own, and restarts the floor from 0.
    static void freeze_floor(Group& group) {
        for (; !group.at_floor.empty(); group.at_floor.pop()) {
            graph_node_properties member = group.at_floor.top();
            member.time = group.floor;
            group.above_floor.push(member);
        }
        group.floor = 0;
    }

    // The first parked member by effective key, with its effective time. Members at the floor
    // precede the others, whose times exceed the floor.
    static bool first_parked(const Group& group, graph_node_properties& first) {
        if (!group.at_floor.empty()) {
            first = group.at_floor.top();
            first.time = group.floor;
            return true;
        }
        if (!group.above_floor.empty()) {
            first = group.above_floor.top();
            return true;
        }
        return false;
    }

    // Keeps an active member first: puts the first parked member into the active queue unless an
    // active one precedes it. Ends the group once it has no members.
    // Whether a member with this key comes before every active member of the group.
    static bool before_active(const Group& group, const Key& key) {
        return group.active.empty() || key < *std::min_element(group.active.begin(), group.active.end());
    }

    void activate(std::uint64_t key, Group& group, ActiveQueue& queue) {
        graph_node_properties first;
        if (first_parked(group, first) && before_active(group, key_of(first))) {
            if (!group.at_floor.empty()) group.at_floor.pop();
            else group.above_floor.pop();
            group.active.push_back(key_of(first));
            queue.push(first);
        }
        if (group.active.empty()) groups_.erase(key);
    }

    std::unordered_map<std::uint64_t, Group> groups_;
};
