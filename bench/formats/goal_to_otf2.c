/* Writes the columns of a GOAL trace (goal_to_parquet.py) as an OTF2 archive, to compare sizes.
 *
 * usage: goal_to_otf2 INPUT.columns OUTPUT_DIRECTORY
 * build: cc -O2 goal_to_otf2.c -o goal_to_otf2 $(otf2-config --cflags --ldflags --libs)
 *
 * OTF2 is an event log, so this is a lower bound, chosen in OTF2's favour:
 *   send, recv  one MpiSend / MpiRecv event, without the Enter and Leave of the MPI call
 *   calc        Enter and Leave of a region "calc"
 *   timestamps  the sum of the calc times before, so an event without a calc before it needs none
 *   lost        dependencies (OTF2 has no event for them; they would follow from the order of time),
 *               cpu and nic
 */
#include <otf2/otf2.h>
#include <stdio.h>
#include <stdlib.h>

#define CHECK(call)                                                             \
    do {                                                                        \
        if ((call) != OTF2_SUCCESS) {                                           \
            fprintf(stderr, "OTF2 error: %s\n", #call);                         \
            exit(1);                                                            \
        }                                                                       \
    } while (0)

static OTF2_FlushType pre_flush(void* u, OTF2_FileType t, OTF2_LocationRef l, void* c, bool f) {
    (void)u, (void)t, (void)l, (void)c, (void)f;
    return OTF2_FLUSH;
}
static OTF2_TimeStamp post_flush(void* u, OTF2_FileType t, OTF2_LocationRef l) {
    (void)u, (void)t, (void)l;
    return 0;
}

static void* column(FILE* in, size_t width, int64_t n) {
    void* p = malloc(width * (size_t)n + 1);
    if (!p || fread(p, width, (size_t)n, in) != (size_t)n) {
        fprintf(stderr, "truncated input\n");
        exit(1);
    }
    return p;
}

int main(int argc, char** argv) {
    FILE* in = argc == 3 ? fopen(argv[1], "rb") : NULL;
    if (!in) {
        fprintf(stderr, "usage: goal_to_otf2 INPUT.columns OUTPUT_DIRECTORY\n");
        return 2;
    }
    OTF2_Archive* archive = OTF2_Archive_Open(argv[2], "trace", OTF2_FILEMODE_WRITE, OTF2_CHUNK_SIZE_EVENTS_DEFAULT,
                                              OTF2_CHUNK_SIZE_DEFINITIONS_DEFAULT, OTF2_SUBSTRATE_POSIX,
                                              OTF2_COMPRESSION_NONE);
    static OTF2_FlushCallbacks flush = {.otf2_pre_flush = pre_flush, .otf2_post_flush = post_flush};
    CHECK(OTF2_Archive_SetFlushCallbacks(archive, &flush, NULL));
    CHECK(OTF2_Archive_SetSerialCollectiveCallbacks(archive));
    CHECK(OTF2_Archive_OpenEvtFiles(archive));

    uint64_t events = 0, ranks = 0, last = 0, counts[1 << 16];
    int64_t n;
    while (ranks < 1 << 16 && fread(&n, sizeof n, 1, in) == 1) {
        uint8_t* kind = column(in, 1, n);
        uint64_t* size = column(in, 8, n);
        int32_t* peer = column(in, 4, n);
        int64_t* tag = column(in, 8, n);
        OTF2_EvtWriter* w = OTF2_Archive_GetEvtWriter(archive, ranks);
        uint64_t now = 0;
        for (int64_t i = 0; i < n; i++) {
            switch (kind[i]) {
                case 4: /* calc */
                    CHECK(OTF2_EvtWriter_Enter(w, NULL, now, 0));
                    now += size[i];
                    CHECK(OTF2_EvtWriter_Leave(w, NULL, now, 0));
                    break;
                case 5:
                    CHECK(OTF2_EvtWriter_MpiSend(w, NULL, now, (uint32_t)peer[i], 0, (uint32_t)tag[i], size[i]));
                    break;
                default:
                    CHECK(OTF2_EvtWriter_MpiRecv(w, NULL, now, (uint32_t)peer[i], 0, (uint32_t)tag[i], size[i]));
            }
        }
        CHECK(OTF2_EvtWriter_GetNumberOfEvents(w, &counts[ranks]));
        CHECK(OTF2_Archive_CloseEvtWriter(archive, w));
        events += counts[ranks++];
        if (now > last) last = now;
        free(kind), free(size), free(peer), free(tag);
    }
    CHECK(OTF2_Archive_CloseEvtFiles(archive));

    /* Definitions: the least a reader needs. */
    CHECK(OTF2_Archive_OpenDefFiles(archive));
    for (uint64_t r = 0; r < ranks; r++) CHECK(OTF2_Archive_CloseDefWriter(archive, OTF2_Archive_GetDefWriter(archive, r)));
    CHECK(OTF2_Archive_CloseDefFiles(archive));
    OTF2_GlobalDefWriter* d = OTF2_Archive_GetGlobalDefWriter(archive);
    CHECK(OTF2_GlobalDefWriter_WriteClockProperties(d, 1000000000, 0, last + 1, OTF2_UNDEFINED_TIMESTAMP));
    CHECK(OTF2_GlobalDefWriter_WriteString(d, 0, ""));
    CHECK(OTF2_GlobalDefWriter_WriteString(d, 1, "calc"));
    CHECK(OTF2_GlobalDefWriter_WriteRegion(d, 0, 1, 1, 0, OTF2_REGION_ROLE_FUNCTION, OTF2_PARADIGM_USER,
                                           OTF2_REGION_FLAG_NONE, 0, 0, 0));
    CHECK(OTF2_GlobalDefWriter_WriteSystemTreeNode(d, 0, 0, 0, OTF2_UNDEFINED_SYSTEM_TREE_NODE));
    uint64_t* members = malloc(ranks * sizeof *members);
    for (uint64_t r = 0; r < ranks; r++) {
        members[r] = r;
        CHECK(OTF2_GlobalDefWriter_WriteLocationGroup(d, r, 0, OTF2_LOCATION_GROUP_TYPE_PROCESS, 0,
                                                      OTF2_UNDEFINED_LOCATION_GROUP));
        CHECK(OTF2_GlobalDefWriter_WriteLocation(d, r, 0, OTF2_LOCATION_TYPE_CPU_THREAD, counts[r], r));
    }
    CHECK(OTF2_GlobalDefWriter_WriteGroup(d, 0, 0, OTF2_GROUP_TYPE_COMM_LOCATIONS, OTF2_PARADIGM_MPI, OTF2_GROUP_FLAG_NONE,
                                          ranks, members));
    CHECK(OTF2_GlobalDefWriter_WriteGroup(d, 1, 0, OTF2_GROUP_TYPE_COMM_GROUP, OTF2_PARADIGM_MPI, OTF2_GROUP_FLAG_NONE,
                                          ranks, members));
    CHECK(OTF2_GlobalDefWriter_WriteComm(d, 0, 0, 1, OTF2_UNDEFINED_COMM, OTF2_COMM_FLAG_NONE));
    CHECK(OTF2_Archive_Close(archive));
    printf("%llu ranks, %llu events\n", (unsigned long long)ranks, (unsigned long long)events);
    return 0;
}
