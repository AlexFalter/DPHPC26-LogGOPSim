# LogGOPSim bugs

Two lists: what was wrong in **our** code and was fixed before the final measurements, and the timing bugs
**inherited from upstream** (found 2026-12-14), most of which we keep on purpose.

## Fixed on 30 December 2026 (branch `final-code`, commit 52351b2)

The final measurements use this commit: the submission 294e689, Mykhaylo's change to `auto` (dd48207) and
the fixes below. None of them changes a finishing time of a trace that simulates to the end, except for
rendezvous messages of 4 GiB and more (fix 3).

| # | Bug | Effect | From | Commit |
|---|---|---|---|---|
| 1 | If the C compiler could not be started, stopping the "compilation" called `kill(-0, SIGKILL)`. | The simulator killed itself and every process of its group, for example the script that started it. | ours (dd48207) | 8b77250 |
| 2 | The legacy reader did not check a record's peer, CPU and NIC against the header. Sends to ANY were not rejected in either format. | A damaged legacy file made the simulator read and write outside its arrays. | ours and upstream | 2474ec0 |
| 3 | The queue of unexpected messages kept sizes in 32 bits (bug 5 below). | A rendezvous message of 4 GiB and more could count as eager; its sender's dependents never ran. Upstream 76451de is not affected: there, a receive decides by its own size (64 bits; bug 3 in Appendix G of the report). | ours | 9dc058b |
| 4 | `--qstat` read the start time of posted receives without setting it. | An uninitialised value, not written to any file. | upstream | 9dc058b |
| 5 | Exit status 0 although messages stayed unmatched or operations never became ready. | A stuck simulation looked like a success; a dependency cycle was not reported at all. Now exit status 1 and a line on standard error; standard output is still upstream's. | upstream | 8bd57ad |
| 6 | The timeline file (`-V`) printed message sizes in 32 bits. | Sizes of 2 GiB and more were negative. | upstream | 52351b2 |
| 7 | The unit test `GoalReader.ReadsCustomValuesAt64BitLimits` used nodes of a destroyed rank; temporary files of the unit tests had fixed names. | The test crashed with g++ 13; two test runs at the same time broke each other. | ours | 34abe73 |
| 8 | README and CMake named an old branch of the ATLAHS fork. | Following them gave a version without the final changes. | ours | 3fff839 |
| 9 | ATLAHS: an operation whose peer is its own rank was executed twice. | Upstream starts its dependents too early and reports nothing; the fork (672b8eb) aborts with "Dependency counter is already zero", for example on OpenMX (303 such messages) and ICON (8). | upstream ATLAHS | **not in this repository**: f085639 in the fork (`bench/atlahs/self_messages.patch`) |

**Tests:** all 263 unit tests that apply to a build without CUDA; the integration tests (the scan tests with a CUDA build);
random valid programs through every reader, encoding, decoder and mode, compared with upstream; random damage to GOAL files (all
readers must agree) and to binary files (an error, never a crash), with the address and undefined-behaviour sanitizers.
**Other LogGOPS parameters:** `other_parameters.py` compares 15 traces with four other sets of parameters (rendezvous, eager, slow CPU,
slow NIC) against upstream, with the legacy and the new file: 120 of 120 simulations have the same finishing times and the same start and
end of every operation (`bench/results/gate/20261231-DESKTOP-FIJTQDO-other-parameters`, 76451de against 52351b2).
With the patch of 9, OpenMX and ICON run to the end. On OpenMX (10 seeds, two queue sizes), the finishing time then differs from upstream's by at most 0.0041%
(`bench/results/atlahs-compare/20261231-DESKTOP-FIJTQDO-openmx`).

**Cost of fix 2:** the check runs once per record of a legacy file. In a test on a PC in use (7 alternating pinned runs, median CPU time)
the simulation of the legacy file took 1.0% longer with it on Llama 7B and 0.4% longer on the stencil with 10^7 operations. The
self-describing reader takes these limits from the ranges in the header when it opens the file, so comparisons of the two files favour ours by about that much.

**Known and not fixed:**
* A damaged version-4 header can claim billions of empty ranks. The simulator then runs out of memory or takes long; it does not
  read outside its arrays.
* A self-receive in ATLAHS completes without waiting for its self-send (upstream's model).
* Timing bugs 1 to 4 below: upstream's behaviour. Fixing them changes simulated times, and the results would no
  longer be comparable with upstream.

# Timing bugs inherited from upstream (found 2026-12-14)

Small GOAL programs that show where LogGOPSim's event loop
(`src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp`) does not follow the LogGOPS model. Each
case comes with a control that differs only in the property the bug depends on (CPU index,
size), and with the finishing times worked out by hand from the default parameters
(L=2500, o=1500, g=1000, G=6, O=0, S=65535).

```sh
bench/lgs_bugs/run.sh ~/lgs-bench/build/main     # any build directory with txt2bin and LogGOPSim
```

On main, 5 of 10 cases are wrong; the team's upstream base, 76451de, gives the same times except for `t5_rndv_uq_4gib`,
which it simulates correctly (run again on 2 January 2027):

| case | got | expected | bug |
|---|---|---|---|
| `t1_cross_cpu`: calc on cpu 1 requires a calc on cpu 0 | 1000 | 2000 | 1 |
| `t2_recv_other_cpu`: receive and calc on cpu 1, send on cpu 0 | host 1: 5542 | 5642 | 1, 2 |
| `t3_zero_bytes`: two 0-byte messages | host 1: 6994 | 7000 | 4 |
| `t3_zero_bytes -G 2000`: the same with G > g | hosts 500 / 3000 | 3000 / 7000 | 4 |
| `t4_rndv_uq_cpu1`: rendezvous send on cpu 1, receive posted late | 1000000 / 1000000 | 1000100 / 1601494 | 2, 3 |
| `t5_rndv_uq_4gib`: rendezvous of 2^32+1 bytes, receive posted late | host 0: 1500 | 1000100 | 5 |

The controls (`t1_same_cpu`, `t2_recv_same_cpu`, `t4_rndv_uq_cpu0`, `t5_rndv_uq_4gib_minus`)
give the expected times.

In the final code (52351b2), 4 of 10 are wrong: `t5_rndv_uq_4gib` is fixed.

## The bugs

1. **A dependency on another CPU does not delay the dependent.** A node is marked done when its
   event is processed, i.e. when it *starts* (`MarkNodeAsDone` in the `OP_LOCOP` branch, eager
   sends, received messages), and a newly ready node gets the free time of its own CPU
   (`freeop->time = nexto[host][freeop->proc]`, line ~541). No node records when it finished.
   On the same CPU this works, because that CPU's `nexto` is the predecessor's end. On another
   CPU, the dependent starts at that CPU's free time, which can lie before the predecessor's end,
   and even before the current simulation time (the event queue then goes back in time).
2. **The receive overhead is charged to the wrong CPU and NIC.** A message event (`OP_MSG`) is a
   copy of the send, so `elem.proc` and `elem.nic` are the *sender's*; the receiving host is
   charged `nexto[elem.host][elem.proc]` and `nextgr[elem.host][elem.nic]` (lines ~427-432), not
   the CPU of the matching receive. In `t4_rndv_uq_cpu1` the receiver's 600 µs of `o + (s-1)G` go
   to its cpu 1, which it never uses, so they vanish from its finishing time.
3. **Rendezvous from the unexpected queue uses the receiver's indices on the sender.** In the
   `OP_RECV` branch, `nexto[matched_elem.src][elem.proc]` and `nextgs[matched_elem.src][elem.nic]`
   (lines ~389-390) index the sender's arrays with the receive's CPU and NIC. The other
   rendezvous path (`OP_MSG`, lines ~465-466) uses the send's indices, which is right.
4. **Zero-byte messages underflow `(size-1)`.** `size` is `uint64_t`, so `(elem.size-1)*G` is
   `-G` modulo 2^64: every 0-byte message is charged G too little, and if G > g (or O > o) the
   sender's `nextgs`/`nexto` wrap around to about 2^64 and the clock overflows (the finishing times
   in `t3 -G 2000` are smaller than the start of the second message).
5. **The unexpected queue stores sizes in 32 bits** (main, not upstream). `ruqelem_t::size` is `uint32_t`. A rendezvous
   message of 2^32 bytes or more that arrives before its receive is truncated, the receiver then
   takes it for eager (`matched_elem.size > S` is false) and never completes the send. The
   sender's dependents never run, but the queues are empty, so the run ends without an error:
   LogGOPSim only checks that the match queues are empty, not that every node executed.

Minor:
* The `--qstat` initialisation loop (`for (int i : rq_max) rq_max[i] = 0;`) iterates over values,
  not indices. It is harmless, because `resize` already zeroes.
* `ruqelem_t::starttime` is not set for posted receives, so `rq_times` in the `--qstat` output
  reads an uninitialised value.
* The `PERFORMANCE` line divides by whole seconds, so runs under 1 s show `inf ev/s`.
* A run that stops early exits with status 0. With messages left in the queues, it prints them
  but no host times; with empty queues (bug 5), it reports nothing at all. Scripts have to check
  for the `Host` lines themselves.

## Not a LogGOPSim bug: the mmada and vllm deadlocks

The ATLAHS traces `mmada_8` and `vllm_8` stop after 9,632 and 155 events, with receives left in
the queues. This happens in every build, with the original and with renumbered tags, and with
rendezvous switched off (`-S 2147483647`). The traces themselves cannot run.
`bench/atlahs/check_goal.py` checks a GOAL file for dependency cycles inside each rank, for
unmatched messages, and for wait cycles through communication:

* **Both traces have dependency cycles inside a rank, without any communication.** In vllm,
  only 350 of rank 0's 2.3 million events (start and end of 1.16 million operations) can run;
  the rest wait on a cycle. A shortest cycle has 9 operations:
  `l6353` → `l6355` → `l851081` → `l851082` → `l850951` → `l6227` → `l6022` → `l6020` →
  `l6351` → `l6353`. It closes through `l6227 requires l850951`, at about line 2.65 million, in
  the block of dependencies appended after the operations. There, an early receive waits for an
  operation about 845,000 labels later, which itself waits for that receive. mmada's rank 0 has a
  shortest cycle of 129 operations.
* **mmada also has 352 receives without a matching send and 358 sends without a matching
  receive**, between the same pair of ranks.
* The other 9 ATLAHS traces checked pass: dlrm, cloverleaf, lammps, openmx, icon, lulesh, hpcg,
  grok and llama7b (up to 48 s and 5.7 GB in CPython for llama). moe8x8b and milc are too large
  for the checker's memory here, but they simulate to completion in the correctness gate.

The appended dependencies look like stream or event synchronisation edges (between `cpu` values,
i.e. execution contexts) that point to the wrong iteration. This is for the ATLAHS authors. The
benchmarks use mmada and vllm for conversion only.

## Which traces are affected

| trace group | CPUs / NICs | sizes | bugs that apply |
|---|---|---|---|
| ATLAHS AI (dlrm, grok, llama7b, mmada, moe, vllm) | 18-69 CPUs, up to 4 NICs | 0 B .. 4.0 GB | 1, 2, 3, 4 |
| ATLAHS HPC (cloverleaf, hpcg, icon, lammps, lulesh, milc, openmx) | 1 / 1 | 0 B .. 2.1 GB | 4 |
| synthetic `wide` | 255 / 255 | up to 1.1 TB | 1, 2, 3, 5 |
| other synthetic (stencil, allreduce, alltoall, dp_nccl, moe_alltoall, pipeline) | 1 / 1 | ≥ 2 KB | none |

The AI traces use up to 69 `cpu` values per rank, i.e. concurrent execution contexts (in
ATLAHS's generator presumably GPU streams or NCCL channels; not verified), with dependencies
between them. Bug 1 lets a dependent on another context start before what it waits for, so
their simulated times are likely too short; by how much was not measured. For this project's comparisons (main vs. the disk-scan branch vs. upstream; trace
formats and decoders) the bugs do not matter: every build runs the same event loop, and the
correctness gate compares their outputs with each other. They matter for anyone reading the
simulated times of the AI traces as predictions.

## What ATLAHS changed

ATLAHS's copy of LogGOPSim (`sim/LogGOPSim/LogGOPSim.cpp` in spcl/atlahs, main, read 2026-12-14)
fixes 1 (completion times passed to `MarkNodeAsDone`, ready time
`max(starttime, nexto[cpu])`), 2 for messages that find a posted receive (charges
`matched_elem.proc`), and 4 (`if (elem.size == 0) elem.size = 1;`). It keeps 3. Upstream
spcl/LogGOPSim (master) has 1 to 4. Not checked: whether ATLAHS's queue elements still store
32-bit sizes (5).

## Suggested fixes (only 5 is applied)

* 1: release dependents at the predecessor's end, not its start: push a completion event at
  `elem.time + size + noise` (calc), `+ o + (s-1)O` (eager send, receive), and call
  `MarkNodeAsDone` when it is processed; or keep a per-node ready time (8 bytes per node) as
  ATLAHS does. Either changes simulated times of multi-CPU traces and the event count.
* 2, 3: store the posted receive's `proc`/`nic` in `ruqelem_t` and the send's in the message, and
  charge each host with its own operation's indices.
* 4: `std::max<uint64_t>(size, 1) - 1`.
* 5: `uint64_t size` in `ruqelem_t`; and count executed nodes and fail if any did not run.

5 is fixed (see above). 1 to 4 are not: the fixes change the simulated times, and the comparison with upstream
needs equal results.
