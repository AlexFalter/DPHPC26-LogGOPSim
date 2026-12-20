#include "lgs/MessageMatching.hpp"

#include <gtest/gtest.h>

#include <cstdint>
#include <list>
#include <random>

namespace {

// A message to rank 3 with a complete ATLAHS identity, and the receive that matches it.
class AtlahsMatching : public testing::Test {
protected:
    AtlahsMatching() {
        message.target = 3;
        message.tag = 0;
        message.message_id = {true, UINT64_MAX, 123, std::uint64_t{1} << 40, 5, UINT64_MAX};
        receive.src = 3;
        receive.message_id = message.message_id;
        receive.offset = 7;
    }

    graph_node_properties message{};
    ruqelem_t receive{};
};

} // namespace

// Each identity field alone distinguishes messages, also with values wider than upstream's
// decimal tag encoding allows.
TEST_F(AtlahsMatching, EveryIdentityFieldDistinguishesMessages) {
    for (int component = 0; component < 5; ++component) {
        SCOPED_TRACE("identity field " + std::to_string(component));
        auto wrong = receive;
        switch (component) {
        case 0: --wrong.message_id.communicator; break;
        case 1: --wrong.message_id.channel; break;
        case 2: --wrong.message_id.sequence; break;
        case 3: --wrong.message_id.kind; break;
        case 4: --wrong.message_id.chunk; break;
        }
        wrong.offset = 0; // A tempting earlier receive must remain unmatched.
        ruq_t queue{wrong, receive};
        ruqelem_t result;
        EXPECT_EQ(match(message, &queue, &result), 2);
        EXPECT_EQ(result.offset, 7);
        ASSERT_EQ(queue.size(), 1u);
        EXPECT_EQ(queue.front().offset, 0);
    }
}

TEST_F(AtlahsMatching, ChecksTheSourceUnlessItIsAny) {
    auto wrong_source = receive;
    wrong_source.src = 4;
    ruq_t sources{wrong_source};
    EXPECT_EQ(match(message, &sources), -1);
    EXPECT_EQ(sources.size(), 1u);
    message.target = ANY_SOURCE;
    EXPECT_GT(match(message, &sources), 0);
    EXPECT_TRUE(sources.empty());
}

// Explicit endpoint pairs disambiguate otherwise identical message identities.
TEST_F(AtlahsMatching, ChecksBothGpus) {
    message.gpu = receive.gpu = 2;
    message.peer_gpu = receive.peer_gpu = 0;
    for (bool wrong_local : {false, true}) {
        SCOPED_TRACE(wrong_local ? "wrong local GPU" : "wrong peer GPU");
        auto wrong = receive;
        if (wrong_local) wrong.gpu = 1;
        else wrong.peer_gpu = 1;
        ruq_t endpoints{wrong, receive};
        ruqelem_t chosen;
        EXPECT_GT(match(message, &endpoints, &chosen), 0);
        EXPECT_EQ(endpoints.size(), 1u);
        EXPECT_EQ(chosen.gpu, 2);
        EXPECT_EQ(chosen.peer_gpu, 0);
    }
}

// The lowest operation index wins, whatever the insertion order.
TEST_F(AtlahsMatching, PicksTheEarliestEligibleReceive) {
    auto first = receive, second = receive, third = receive;
    first.offset = 9;
    second.offset = 2;
    third.offset = 5;
    ruq_t ordered{first, second, third};
    ruqelem_t result;
    EXPECT_GT(match(message, &ordered, &result), 0);
    EXPECT_EQ(result.offset, 2);
}

TEST_F(AtlahsMatching, KeepsLegacyAndExplicitMatchingApart) {
    graph_node_properties legacy{};
    legacy.target = 3;
    legacy.tag = 42;
    auto legacy_receive = receive;
    legacy_receive.message_id = {};
    legacy_receive.tag = ANY_TAG;
    ruq_t mixed{receive, legacy_receive};
    ruqelem_t result;
    EXPECT_GT(match(legacy, &mixed, &result), 0);
    EXPECT_FALSE(result.message_id.explicit_fields);
    EXPECT_EQ(mixed.size(), 1u);
    EXPECT_EQ(match(legacy, &mixed), -1) << "a legacy message matched an explicit receive";
}

// The indexed queue chooses exactly what upstream's list scan chooses: the matching entry with the
// smallest offset, and among equal offsets the one queued first. Random queues mix wildcards on
// both sides, equal offsets, legacy and explicit entries, and re-queued entries.
TEST(AtlahsMatchingIndex, AgreesWithAFullScan) {
    struct Reference {
        std::list<ruqelem_t> entries;
        int match(const graph_node_properties& elem, ruqelem_t* result) {
            int attempts = 0;
            auto selected = entries.end();
            for (auto iter = entries.begin(); iter != entries.end(); ++iter) {
                ++attempts;
                if (!matches(elem, *iter)) continue;
                if (selected == entries.end() || iter->offset < selected->offset) selected = iter;
            }
            if (selected == entries.end()) return -1;
            *result = *selected;
            entries.erase(selected);
            return attempts;
        }
    };
    std::mt19937 random(7);
    const auto pick = [&random](std::uint32_t values) { return static_cast<std::uint32_t>(random() % values); };
    const auto identity = [&](bool explicit_fields) {
        MessageIdentity id;
        if (explicit_fields) id = {true, pick(2), pick(2), pick(3), pick(2), pick(2)};
        return id;
    };
    for (int round = 0; round < 2000; ++round) {
        ruq_t queue;
        Reference reference;
        for (int step = 0; step < 60; ++step) {
            const bool explicit_fields = pick(3) == 0;
            if (pick(2) == 0) {
                ruqelem_t entry;
                entry.src = pick(5) == 0 ? ANY_SOURCE : pick(3);
                entry.tag = !explicit_fields && pick(5) == 0 ? ANY_TAG : pick(3);
                entry.message_id = identity(explicit_fields);
                entry.gpu = pick(2);
                entry.peer_gpu = pick(2);
                entry.offset = pick(8); // equal offsets are common
                entry.size = static_cast<std::uint32_t>(step); // tells entries apart
                queue.push_back(entry);
                reference.entries.push_back(entry);
            } else {
                graph_node_properties elem{};
                elem.target = pick(5) == 0 ? ANY_SOURCE : pick(3);
                elem.tag = !explicit_fields && pick(5) == 0 ? ANY_TAG : pick(3);
                elem.message_id = identity(explicit_fields);
                elem.gpu = pick(2);
                elem.peer_gpu = pick(2);
                ruqelem_t indexed{}, scanned{};
                const int indexed_result = match(elem, &queue, &indexed);
                ASSERT_EQ(indexed_result, reference.match(elem, &scanned));
                if (indexed_result >= 0) {
                    ASSERT_EQ(indexed.size, scanned.size);
                    if (pick(3) == 0) { // re-queued, as a message retry does
                        queue.push_back(indexed);
                        reference.entries.push_back(scanned);
                    }
                }
            }
            ASSERT_EQ(queue.size(), reference.entries.size());
            auto expected = reference.entries.begin();
            for (const auto& entry : queue) ASSERT_EQ(entry.size, (expected++)->size);
        }
    }
}
