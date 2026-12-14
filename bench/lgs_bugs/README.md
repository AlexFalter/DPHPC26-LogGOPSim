# LogGOPSim timing bugs (found 2026-12-14)

Small GOAL programs that show where LogGOPSim's event loop
(`src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp`) does not follow the LogGOPS model. Each
case comes with a control that differs only in the property the bug depends on (CPU index,
size), and with the finishing times worked out by hand from the default parameters
(L=2500, o=1500, g=1000, G=6, O=0, S=65535).

```sh
bench/lgs_bugs/run.sh ~/lgs-bench/build/main     # any build directory with txt2bin and LogGOPSim
```

On main (and on the team's upstream base, 76451de, which has the same lines), 5 of 10 cases are
wrong:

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
5. **The unexpected queue stores sizes in 32 bits.** `ruqelem_t::size` is `uint32_t`. A rendezvous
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
spcl/LogGOPSim (master) has all of them. Not checked: whether ATLAHS's queue elements still store
32-bit sizes (5).

## Suggested fix (not applied)

* 1: release dependents at the predecessor's end, not its start: push a completion event at
  `elem.time + size + noise` (calc), `+ o + (s-1)O` (eager send, receive), and call
  `MarkNodeAsDone` when it is processed; or keep a per-node ready time (8 bytes per node) as
  ATLAHS does. Either changes simulated times of multi-CPU traces and the event count.
* 2, 3: store the posted receive's `proc`/`nic` in `ruqelem_t` and the send's in the message, and
  charge each host with its own operation's indices.
* 4: `std::max<uint64_t>(size, 1) - 1`.
* 5: `uint64_t size` in `ruqelem_t`; and count executed nodes and fail if any did not run.

None of this is changed in the repository: the fixes change the simulated times, which the whole
team's results depend on, so they are the team's decision.
