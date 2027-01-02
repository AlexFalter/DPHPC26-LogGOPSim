# bench/atlahs

| File | What it does |
|---|---|
| `fetch.sh` | Fetches ATLAHS's recorded GOAL traces; renumbers tags above 32 bits (`renumber_tags.py`). |
| `check_goal.py`, `renumber_tags.py` | Checks and rewrites GOAL files. |
| `self_messages.patch` | Fix for the fork (672b8eb): executes a message to the own rank once (`git apply` in the fork). |
| `htsim_compare.sh` | Builds htsim of upstream ATLAHS and of each commit of the fork. |
| `htsim_compare.py`, `htsim_experiment.json` | Runs them on the same traces and seeds; summarises. |
| `recorded_fields.py` | A recorded Llama 7B with ATLAHS's eight custom fields against the same trace with the decimal tag. |
| `recorded_congestion.py` | The same two files on networks with fewer links between the switches. |

## htsim: does the fork change simulated results, and why?

```sh
git clone https://github.com/mgman03/atlahs.git ~/lgs-bench/atlahs-fork/repo   # branch loggopsim-trace-reader
export BENCH_WORK=~/lgs-bench-verify ATLAHS_FORK=~/lgs-bench/atlahs-fork BENCH_ATLAHS=~/lgs-bench/atlahs
bash bench/build.sh --builds base           # schedgen and the legacy-format converter
bash bench/atlahs/fetch.sh                  # recorded traces
bash bench/atlahs/htsim_compare.sh          # one directory per version in atlahs-fork/versions
python3 bench/atlahs/htsim_compare.py run     --results DIR          # all groups; --jobs 4
python3 bench/atlahs/htsim_compare.py summary --results DIR          # text, and CSV files in DIR/csv
```

Everything compared is simulated time, so runs may go in parallel. `ATLAHS_FORK`, `BENCH_WORK` and
`BENCH_ATLAHS` move the inputs. Converted traces are kept in `atlahs-fork/versions/traces`.
`run` resumes a results directory; `summary` refuses to overwrite a `csv` directory (`--csv NEW`).

The numbers below are from `bench/results/atlahs-compare/20261226-DESKTOP-FIJTQDO` (26 Dec 2026).
Its `runs.jsonl` also holds runs of superseded version names (`upstream`, `upstream-list`, ...),
which `summary` ignores.

### Versions

Each contains the ones above it.

| Version | What it changes | May change results |
|---|---|---|
| `fb51a99` (`upstream-make`) | | |
| `5459a53` (not built) | NCCL generator writes explicit fields; no htsim code | no |
| `5bae646` | Shared trace reader; `LIST_MATCH` matching; built as C++23; GPU routing and message identity for explicit fields; unmatched messages are an error | **yes, mixes causes** (below) |
| `c4a4a3f` | NDP sink's path count: fixes a read past the end of an array | possibly |
| `53bb414` | Pooled event-list nodes, `hasEventNow` | no |
| `ecb83d8` | Matching through an index instead of a list scan | no |
| `672b8eb` | Insertion order for equal times, radix heap, uninitialised pointers, reads of an empty queue | **yes, mixes causes** |
| `f085639` | A message to the own rank is executed once (`self_messages.patch`) | only with such messages |

The fork versions link the trace reader of this repository at `LGS_REV` (default 294e689).

Variants that separate the causes. `upstream-make*` are built with upstream's own Makefiles and
flags (`-std=c++11 -O3`), and print how many operations completed (a counter added for this).

| Variant | Change | Pull queue |
|---|---|---|
| `upstream-make` | fb51a99, the baseline | Prio |
| `upstream-make-fairpull` | `#elifdef` in `ndp.h` made to apply | Fair |
| `upstream-make-list` | `-DLIST_MATCH` | Prio |
| `upstream-make-list-fairpull` | both | Fair |
| `ecb83d8-priopull`, `672b8eb-priopull` | the `#elifdef` line disabled | Prio |
| `672b8eb-heap` | 672b8eb with `std::priority_queue` instead of the radix heap | Fair |
| `672b8eb-heap-anyorder` | the same without the comparison of insertion stamps: equal times in the heap's order, as before 672b8eb | Fair |

`htsim_experiment.json` lists which two versions differ in which cause (`causes`). The pull queue
of every binary is read from its disassembly before it is run.

**Matching (lost messages).** Upstream's htsim is compiled without `LIST_MATCH`. It matches through
a hash map by (tag, source), first posted first, and operations posted at the same time are posted
in the order the binary heap yields them. A message can then complete a later receive of the same
key. Where the schedule depends on the earlier one, the simulation stops with operations left, and
upstream, whose check for unmatched messages is compiled out too, exits 0 and prints a finishing
time. The script counts the flows against the sends
of the trace (and, where the binary prints it, completed against all operations) and records such a
run as `lost_messages`.

**Pull queue.** `ndp.h` selects the NDP receiver's pull queue with `#elifdef`, a C++23 directive.
Older strict standards skip it: `PrioPullQueue`. The fork compiles with `-std=c++23`:
`FairPullQueue`, as the header's `#define FAIR_PULL_QUEUE` reads.

**Uninitialised event handlers.** Before 672b8eb the compute and null event handler pointers have no
initial value. With `MALLOC_PERTURB_=165` the 1,024-rank dissemination (64 KiB) dies with a bus error.
Without it, the runs tried here completed.

### Parameters

ATLAHS's `scripts/run_validation_exp.py` runs `-strat ecmp_host -mtu 4096 -paths 128 -q 1000000`,
AI traces on `leaf_spine_1024.topo` with `-linkspeed 200000 -nodes 1024`, HPC traces on
`leaf_spine_1024_hpc.topo` with `-linkspeed 43000 -lgs_o 5000`. It runs `htsim_uec`; the fork
supports NDP only, so these runs use `htsim_ndp`, which has no `-lgs_o` (left out).
`-q 50000` (bytes) is our small queue, to force trims. `-lgs_flow_stats` is added for the number of
NACKs and of flows. Schedgen traces run on `leaf_spine_16_1os`, `leaf_spine_64_1os` and, for 256
ranks, `leaf_spine_1024`. The group `trial` leaves link speed and MTU at htsim's defaults, like the
first trial it reproduces.

Schedgen's `-d` is the whole vector for ring allreduce and recursive doubling and the message for
the other patterns. htsim sends whole packets, so messages below the MTU cost one packet.

### Results

All numbers are simulated time. "Outside" means: the median of the later version over the seeds lies
outside the [min, max] of the earlier one. Schedgen: binomial-tree broadcast, ring and recursive-doubling
allreduce, dissemination at 16, 64, 256 ranks, linear alltoall at 16, 64; 64 KiB and 1 MiB; both
queues; seeds 1-10. Recorded: `dlrm_4`, `cloverleaf_8`, `openmx_32`.

**Order of equal times** (`ecb83d8` to `672b8eb`, same pull queue):

| Traces | Cases outside | Change of the median |
|---|---|---|
| binomial broadcast | 12 of 12, ranges disjoint | -47.3 to -5.3 % |
| linear alltoall | 8 of 8, disjoint | -24.3 to -11.9 % |
| `dlrm_4` | 2 of 2, disjoint | +10.0 % |
| `cloverleaf_8` | 2 of 2 (all seeds equal) | below 0.01 % |
| ring, recursive doubling | 0 of 24 | -2.5 to +1.4 % |
| dissemination | 0 of 12 | -18.0 to +9.7 % (large spread between seeds) |

So the change is not generally "of the size of the spread between seeds". With `PrioPullQueue` on
both sides the picture is the same, except one dissemination case outside (ranges overlap). The radix
heap changes nothing (`672b8eb-heap`). The event-list allocator and the matching index change nothing.

`672b8eb` also corrects uninitialised pointers and reads of an empty queue. The results directory
`20261227-DESKTOP-FIJTQDO-order` separates them (question `order_alone`): without the comparison of
stamps (`672b8eb-heap-anyorder`), every completed run gives exactly the time of `ecb83d8`, and adding that one
comparison gives the whole change of the table above.

**Lost messages.** Without `LIST_MATCH`, upstream does not complete any ring or recursive-doubling
case: exit code 0, and a finishing time is printed. With it (and from `5bae646`) they complete.
Smallest case: ring allreduce on 2 ranks, 4 of 8 operations, 341 ns where the complete run takes 683 ns.

**Sends to the own rank.** Upstream marks such a send done more than once and so releases the
operations that depend on it early. Every fork version from `5bae646` to `672b8eb` aborts instead
("Dependency counter is already zero"). `openmx_32` has 303 such sends. `f085639` executes the message
once and runs it (31 Dec, `../results/atlahs-compare/20261231-DESKTOP-FIJTQDO-openmx`: 10 seeds, two queues,
20 of 20 runs complete); its median finishing time differs from upstream's by at most 0.004%, so upstream's error
hardly shows on this trace. It can be large elsewhere. Smallest case:

```
num_ranks 2
rank 0 {
l1: send 8b to 0 tag 1
l2: recv 8b from 0 tag 1
l3: calc 1000
l4: calc 1000000 cpu 1
l5: calc 10
l5 requires l1
l5 requires l4
l6: send 8b to 1 tag 2
l6 requires l5
}
rank 1 {
l1: recv 8b from 0 tag 2
}
```

Rank 1 should finish after 1,000,000 ns; upstream reports 1,355 ns (`leaf_spine_16_1os`, the
parameters below, `-q 1000000 -seed 1`); `5bae646` and `672b8eb` abort.

**Pull queue** (same matching on both sides): no case outside the seed range.

**Same seed twice.** `upstream-make*` and `5bae646` differ by a few ns in 16 of 82 cases (1 MiB
broadcast, dissemination, alltoall); from `c4a4a3f` (NDP path count) on, none does.

**1,024-rank dissemination.** Normal runs complete (versions `upstream-make`, `upstream-make-list`,
`5bae646`, `ecb83d8`, `672b8eb`; seeds 1-5; 8 B, 4 KiB and 64 KiB). With a filled heap, 64 KiB, seed 1,
all of them but `672b8eb` die with a bus error. We have not seen upstream fail to complete otherwise.

```sh
V=~/lgs-bench/atlahs-fork/versions; S=$V/upstream-make/source/sim/htsim-backend/sim/datacenter
MALLOC_PERTURB_=165 $S/htsim_ndp -goal $V/traces/dissemination-r1024-d65536.bin \
  -topo $S/topologies/leaf_spine_1024.topo -nodes 1024 -linkspeed 200000 -strat ecmp_host \
  -mtu 4096 -paths 128 -q 1000000 -seed 1 -lgs_flow_stats
```

(The trace: `schedgen -p dissemination -s 1024 -d 65536`, then `txt2bin`.)

### Weaknesses

- One topology per rank count; `-q 50000` is our choice; ranges come from 10 seeds only.
- htsim sends whole MTU packets, so small messages all cost the same.
- Completion is judged from delivered flows against sends and, for `upstream-make*`, from a count of
  `MarkNodeAsDone` calls (operations + 2 per send to the own rank). Finishing times have no
  independent check.
- No trace of this comparison carries the fork's custom fields for the message identity and the GPUs. They are covered by
  `recorded_fields.py` (next section) and by the integration tests of this repository: 13 of 13 pass with 52351b2 and the fork at
  f085639 (31 Dec 2026, `bench/results/atlahs-compare/20261231-DESKTOP-FIJTQDO-tests/integration-tests.txt`). How to run them: section
  "Tests" of `src/simulators/atlahs/README.md`.
- The fork versions have no operation counter.
- HPC traces run without `-lgs_o 5000`, and nothing was run with `htsim_uec`.

### Result files

`runs.jsonl`: one line per run (below). `csv/runs.csv`: `group, trace, ranks, size_bytes, queue_bytes,
version, seeds, min_ns, median_ns, max_ns, incomplete_runs, seeds_repeated, seeds_differing_on_repeat`.
`csv/compare_<question>.csv` (`tie_order`, `pull_queue`, `lost_messages`, `same_seed`, `other_causes`,
`overall`): `group, trace, ranks, size_bytes, queue_bytes, before, after, common_seeds,
before_incomplete, after_incomplete, before_differing_on_repeat, after_differing_on_repeat,
before_min_ns, before_median_ns, before_max_ns, after_min_ns, after_median_ns, after_max_ns,
identical_seeds, change_median_pct, before_range_pct, median_outside_before_range, ranges_disjoint`.
The time columns are empty if either side has an incomplete run.

#### Fields of `runs.jsonl`

One line per run: group, version, commit, binary and trace hashes, trace, ranks, size, queue, seed,
repetition, topology, arguments, `finish_ns`, `host_finish_ns` (up to 128 ranks), `nacks`, `flows`,
`sends`, `self_sends`, `unmatched` (`null` for upstream without `LIST_MATCH`, which cannot tell), `exit_code`, `status` (`ok`,
`lost_messages`, `incomplete`, `crash`, `timeout`) and `wall_s`, which is only for planning.
A run that does not complete is recorded, never dropped; a case with one is not counted.

### Left out

Listed with reasons in `htsim_experiment.json` (`excluded`, `excluded_versions`): linear alltoall at
256 ranks; `lammps_64`, `lulesh_27`, `icon_64`, `hpcg_32`, `grok_32`, `milc_32` (run time);
`llama7b_16`, `moe8x8b_64` (over 300 s); `mmada_8`, `vllm_8` (dependency cycles inside their ranks:
they can never complete). `openmx_32` runs of `upstream-make` without list matching took up to 72 s
with 4 in parallel; all seeds and both queues were run all the same.

## What do ATLAHS's new fields cost, and do they matter?

`recorded_fields.py` takes a real recording (Llama 7B, 4 nodes, 16 GPUs; 5,680,774 operations) and writes it once with
upstream's encoding (GPU in the NIC field, message identity in the decimal tag) and once with the eight custom fields. Its
docstring says what it needs. Result (1 Jan 2027, 52351b2, fork f085639,
`../results/atlahs-recorded/20270101-010132-DESKTOP-FIJTQDO-recorded-fields`):

| File | MB | Bytes per operation |
|---|---|---|
| legacy, tag | 252.3 | 44.4 |
| ours, tag | 77.0 | 13.6 |
| ours, eight fields | 82.7 | 14.6 |

- The eight fields take 31 bits per record, instead of 25 for the (renumbered) tag, the NIC and the CPU, which are constant then.
  Records are padded to whole bytes, so they grow from 80 to 88 bits: 1.000 byte per operation.
- 356,520 of the 475,452 sends (75%) go to a GPU with another index than the sender's. The legacy file cannot say so, and
  ATLAHS uses the sender's index, so they reach the wrong GPU.
- The finishing time hardly shows it: over 10 seeds the medians are 2,069.45 ms (legacy file) and 2,070.41 ms (fields), 0.05%
  apart; the seeds of one file differ by up to 0.10%. This run is data-parallel on a network without oversubscription; other
  runs may differ more.
- It is the recording behind `llama7b_16`, one of the 29 traces, generated again with a newer generator (5.68 instead of 5.32
  million operations), with reductions and copies taking no time. Its sizes therefore differ from that trace's.
- The repository's own test on this recording (`tests/integration/test_atlahs_recorded.py`) passes: upstream's ATLAHS and ours
  match the same 475,452 pairs (`../results/atlahs-recorded/20270101-DESKTOP-FIJTQDO-integration-test`).

Each simulation needs up to 5.4 GB of memory and about 3 minutes, so `--jobs 2` is the most for 16 GB.

### The same run with fewer links between the switches

`recorded_congestion.py` repeats the simulations of both files on the two other networks that ATLAHS ships for 16 GPUs, with 2
and 1 uplinks instead of 4 per switch with 4 GPUs. Both networks were chosen before the first run. Result
(`../results/atlahs-recorded/20270102-DESKTOP-FIJTQDO-congestion`, medians and ranges of 10 seeds, ms):

| Uplinks | tag | fields | seeds (tag) | seeds (fields) | fields end later |
|---|---|---|---|---|---|
| 2 | 2,743.57 | 2,747.27 | 2,713.57 to 2,755.33 | 2,736.01 to 2,752.85 | 7 of 10 seeds |
| 1 | 4,405.44 | 4,403.95 | 4,322.83 to 4,428.69 | 4,282.81 to 4,471.15 | 6 of 10 seeds |

- **Why the encoding does not matter here** (`traffic.json`): the simulator puts GPU g of node n at place 4n+g, so a node's four GPUs
  share one switch. A message to the wrong GPU of the right node crosses the same switches: with either encoding, each of the four
  pairs of nodes that talk to each other exchanges 80.86 GB, and each GPU receives 20.1 to 20.2 GB. A network with fewer uplinks
  therefore cannot show a difference for this run; one whose GPUs differ in load or switch could.
- The links of these two networks also have 1,000 ns latency instead of 1, so compare the encodings on one network, not the networks.
- On the network with 1 uplink, a simulation needs up to 14 GB. The first attempt ran two at once on 16 GB, and Linux killed 16 of the
  20 (exit code -9 in `runs.jsonl`); they were repeated one at a time. No run was left out for its result.
