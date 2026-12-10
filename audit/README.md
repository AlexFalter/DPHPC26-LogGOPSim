# Audit: simulator bugs and differential test of the disk-scan converter

This directory holds everything needed to rerun the December 2026 audit: the traces, the generators
that made them, and one script per check. The findings are written up in `report.pdf`.

Nothing here changes the simulator or the converters. Each check builds the versions it needs from a
`git archive` of a ref, so the checkout you run it from does not matter.

## Requirements

Linux or WSL, with `git`, `bash`, `python3`, CMake, a C++ compiler and `gfortran` (the CMake
project enables Fortran). The audit used Ubuntu 22.04 in WSL with gcc/g++/gfortran 13 and 8 cores.
Builds and results go to `$AUDIT_ROOT` (default `~/loggopsim-audit`), outside the repository.

## Running it

```bash
audit/run_all.sh              # build all four versions, run every check, print a summary
audit/run_all.sh --no-build   # rerun the checks on existing builds
```

The checks take under 10 minutes on 8 cores, plus a few minutes for the builds. Each line of
the summary is `PASS`, `DIFFERS` (output changed from `expected/`) or `PROBLEMS` (the differential
test found a difference). Every check can also be run on its own:

| Script | What it checks | PASS means |
| --- | --- | --- |
| `build.sh [upstream master candidate stable]` | Builds the versions below and the no-op `sync()` shim | All builds succeeded |
| `simulator_bugs.sh` | The 17 hand-written traces on every build | Per-host times equal `expected/simulator_bugs.txt` |
| `sort_and_ring.sh` | schedgen's `allreduce_ring` / `allreduce_recdoub` with `std::sort` and `std::stable_sort` | Equal to `expected/sort_and_ring.txt` |
| `run_differential.sh [simulator random edge]` | The candidate against master on 125 small traces (see below) | No trace with a problem |
| `large_traces.sh` | 9 schedgen workloads and a 480,000-operation trace, 11 read settings, 3 encodings, 3 decoders | Every event log equal to master's |
| `encoding_budget.sh` | Which encoding `--encoding auto` picks for each `--threads` and `--memory-limit` | Equal to `expected/encoding_budget.txt` |
| `pipe_input.sh` | Input from a pipe in every `--read` mode | Equal to `expected/pipe_input.txt` |

A fix to the simulator is meant to change some expected outputs. Rerun with `AUDIT_UPDATE=1` to
rewrite the files in `expected/`, and review their diff in the commit.

## The builds

| Name | Default ref | Purpose |
| --- | --- | --- |
| `upstream` | `76451de` (last upstream LogGOPSim commit) | Shows whether a behaviour was inherited |
| `master` | `origin/master` | Reference for the differential test |
| `candidate` | `origin/feature/disk-scan-conversion` | The converter branch under test |
| `stable` | `origin/master` with `std::stable_sort` at both ready-batch sorts in `LogGOPSim.cpp` | Sort-order experiment |

Settings, all optional, as environment variables (see `env.sh`):

- `AUDIT_ROOT`: where builds, generated traces and results go.
- `UPSTREAM_REF`, `MASTER_REF`, `CANDIDATE_REF`: the refs to build. Point `CANDIDATE_REF` at another
  branch to run the differential test on it; `MASTER_REF` at a fix to see which results change.
- `CANDIDATE_CMAKE_ARGS` (default `-DLOGGOPSIM_GPU_SCAN=OFF`), `CC`, `CXX`, `FC`, `CMAKE`, `JOBS`.
- `AUDIT_THREADS` (default `1 8`): thread counts for the differential test.
- `AUDIT_UPDATE=1`: rewrite `expected/` instead of comparing with it.
- `AUDIT_NO_SHIM=1`: do not preload the shim.

The legacy writer calls the system-wide `sync()`. In WSL that call blocked forever on a stuck FUSE
mount and left the converter in an unkillable state, so every script preloads `shim/nosync.c`, a
`sync()` that does nothing.

## The traces

- `traces/simulator`: 17 hand-written traces, one or more per suspected simulator bug (table below).
- `traces/random`: 60 random valid traces from `generators/gen_random.py` (seeds 0 to 59). They vary
  ranks, wildcards, tags, sizes around the rendezvous threshold, CPUs and NICs, custom fields, and
  the syntax. A `.custom` file next to a trace means it uses the custom fields in
  `configs/fields_*.toml`.
- `traces/edge`: 48 syntax edge cases from `generators/gen_edge.py`: `v_*` should be accepted and
  `x_*` rejected. Two outcomes differ from the prefix, the same way in master and the candidate:
  `v_tag_minus_zero` is rejected, and `x_num_ranks_twice` is accepted.
- `large_traces.sh` and `encoding_budget.sh` generate their larger traces with schedgen and
  `generators/gen_giant.py` / `gen_dict.py` into `$AUDIT_ROOT`.

The traces are committed byte for byte (`.gitattributes` turns off line-ending conversion: some use
CRLF on purpose). `python3 generators/gen_random.py DIR 60` and `gen_edge.py DIR` recreate them.

### Hand-written traces and what they should give

Times in ns with the default parameters. "Observed" is master's output (upstream and the candidate
give the same); "correct" is the result the LogGOPS model gives, worked out by hand.

| Trace | Bug | Observed | Correct under the model |
| --- | --- | --- | --- |
| `h24_sort_order` | 1, sort order | Host 0: 103,350; sends to 2, 1, 15, 14, ..., 3 | Sends in declared order 1 to 15 (`stable`: 99,654) |
| `h24_sort_order_reversed` | 1, sends declared in reverse | Host 0: 98,454 | Declared order (`stable`: 104,756) |
| `h24_sort_order_small` | 1, control: 16 ready operations, still insertion sort | Host 0: 41,048 in `master` and `stable` | Same |
| `h2_calc_only` | 2, several CPUs | 5,000 | 5,100 |
| `h2_dependent_in_past` | 2 | Host 1: 10,000 | Host 1: 15,542 |
| `h1_recv_wrong_cpu` | 2 | Host 0: 5,542; Host 1: 101,542 | Host 0: 11,084; Host 1: 100,000 |
| `h3_rndv_wrong_cpu` | 3, rendezvous | Host 0: 50,000 (dependent ran at 1,500); Host 1: 605,494 | Host 0: 50,010; Host 1 receives after 50,000 |
| `h6_cycle` | 4, silent deadlock | Host 0: 5,000, no warning | An error naming the operations that never ran |
| `h6_self_dep` | 4 | Host 0: 10, no warning | An error |
| `h4_zero_byte` | 5, wraparound | Host 1: 5,494 | At least the 1-byte time |
| `h4_one_byte` | 5, control | Host 1: 5,500 | Same |
| `h17_time_overflow` | 5 | Host 0: 384 | An error (overflow) |
| `h8_tag_alias` | tag 4294967295 is the any-tag wildcard | Matches the tag-5 receive: Host 1: 5,542 | Rejected, or no match |
| `h8_tag_mismatch` | control for `h8_tag_alias` | Message left in the queues | Same |
| `h7_truncation` | 8-byte receive of a 100,000-byte message | Accepted: Host 1: 605,494 | A warning |
| `r_eager_big_recv_msg_first` | regression test of the eager/rendezvous fix | Host 0: 1,700 (upstream: 100,000) | 1,700 |
| `empty_rank` | rank with no operations | Host 1: 0 | Same |
