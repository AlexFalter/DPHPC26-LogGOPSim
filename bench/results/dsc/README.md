# main vs `feature/disk-scan-conversion`, and the supervisor's notes

Before/after benchmark of `main` (`origin/master`, 18ee959) against Mischa's
`feature/disk-scan-conversion` (8173cac, "dsc" below), plus the follow-ups to Timo's notes (a)–(f).
All tables: [`tables.md`](tables.md) (generated, with 95% CIs). Traces: [`traces.md`](traces.md).
Plots: [`plots/`](plots/). Campaign: `bench/results/raw/20261213-132514-DESKTOP-FIJTQDO-dsc`
(5,933 runs, 13 Dec 2026).

## Summary

| | main | dsc | |
|---|---|---|---|
| Conversion, 8 threads (geometric mean over 20 traces) | 1× | **6.1× faster** (1.9–11.9×) | few-rank AI traces gain most: vllm 11.9×, llama 9.8×, moe 9.3× |
| Conversion, 1 thread | 1× | **2.5× faster** (1.9–3.1×) | |
| Conversion against upstream (1 thread) | 0.58× | **3.6× faster** (1.1–5.3×) on 8 threads, 1.00× on 1 | measured 16 Dec, see [Conversion](#conversion) |
| Thread scaling t1 → t8 (8 cores) | 1.48× (1.03–1.75×) | **3.54×** (1.1–4.6×) | dsc scales whatever the rank count |
| Converter memory, 1e7 ops, 64 ranks | 304 MB | 1,015 MB in memory, 88 MB scanning to disk | dsc holds the whole trace unless it exceeds the limit |
| Converter memory, 5e7 ops | 1,525 MB, 92.7 s | **414 MB, 16.9 s** (scans to disk by itself) | |
| File size (geometric mean) | 1× | **0.78×** (0.48–0.87×) | dictionary encoding |
| Simulation time (geometric mean) | 1× | 0.99× (no change) | the event loop dominates |
| Simulator memory | 1× | 0.7–0.86× (custom schema: 0.41×) | follows the file size |
| Decoding, ns per record | 1× | 1.00× | dictionaries cost nothing measurable |

**Totals instead of means.** The table gives geometric means of speedups. Hoefler & Belli
([SC'15](https://htor.inf.ethz.ch/publications/img/hoefler-scientific-benchmarking.pdf), rule 4) advise against that: "Avoid summarizing
ratios; summarize the costs or rates that the ratios base on instead." The final talk therefore uses the total time, as if all traces ran
one after the other. Large traces weigh more in it, and they gain most from the scan:

| | total | | geometric mean |
|---|---|---|---|
| Simulation, 17 traces (without moe8x8b): upstream | 41.4 s | | |
| legacy file / main `plan` / main `jit` | 36.2 / 40.2 / 37.8 s | 1.14× / 1.03× / 1.09× | 1.19× / 0.99× / 1.08× |
| moe8x8b: upstream / main `plan` | 461 / 505 s | 0.91× | |
| Conversion, 20 traces (16 Dec): upstream | 83.8 s | | |
| main t8 / scan t1 / scan t8 | 136.4 / 79.2 / 19.4 s | 0.61× / 1.06× / **4.3×** | 0.58× / 1.00× / 3.6× |
| upstream without `sync()` | 81.4 s | scan t8 4.2× | 3.4× |
| Conversion, 20 traces (13 Dec): main t8 / scan t8 / to disk / on the GPU t8 | 144.6 / 20.3 / 23.9 / 27.0 s | 7.1× / 6.1× / 5.4× over main | 6.1× / 5.4× / 3.1× |
| Simulator memory, 16 traces from 1e6 operations: upstream / main / dsc | 3,283 / 1,165 / 926 MB | 2.8× / 3.5× less | 2.9× / 3.9× less |
| Files, 29 traces: legacy / main / dsc | 7,215 / 2,382 / 1,960 MB | dsc 0.82× main | 0.78× |

**Correctness.** Every (trace, configuration) pair simulates exactly like upstream LogGOPSim on the
legacy file: 156/156 pairs on 27 traces, including the per-operation `-V` timeline on the 12
traces up to 1e6 operations. All 21 validation tests pass. Every `--read` mode of the branch
(parse once, parse each pass, scan on CPU, scan on GPU, forced scan to disk) writes byte-identical
files, and main's self-describing writer is byte-identical to master's and omp's. The branch also
reads main's files, and main and dsc decode identical values (equal checksums).

**Bottom line.** The branch converts 6× faster and writes 22% smaller files, at the cost of more
converter memory on large balanced traces. That memory is capped: above a quarter of RAM it scans
to disk, at 14% extra time. Simulation is unaffected.

## Setup

* **Machine:** WSL2 Ubuntu 24.04 on an i9-9900K (8 cores / 16 threads), 15.5 GiB RAM, RTX 2080,
  warm page cache, processes pinned (`taskset`) and memory bound to the node.
* **Builds:** identical compiler flags for all builds (`bench/build.sh`). dsc is built with
  `LOGGOPSIM_GPU_SCAN=CUDA` (sm_75).
* **Repetitions:** at least 5, up to 20, until the 95% CI of the median is within ±5%. For traces
  ≥ 5e6 operations the caps are 3–8, and for ≥ 3e7 they are 3–4. One warm-up run each.
  126 of 493 cells stopped at the cap without reaching ±5%, mostly large conversions with 8
  repetitions. With n ≤ 8 the distribution-free CI of the median spans min to max, so ±5% needs a
  very tight range. Their CIs are in `tables.md`.
* **Load filter:** runs started while the load average exceeded 0.25 per CPU are dropped. This
  removed 214 runs, about 6% of the conversions (load from the previous 8-thread run), and left
  every cell with ≥ 3 runs.
* **Memory metric:** peak anonymous RSS, sampled every 20 ms. `ru_maxrss` has a 20–28 MB floor
  (the forked Python image).
* **Conversion tools:**
  * main: `txt2bin --format self-describing` (OpenMP, parses every rank in both passes).
  * dsc default: `--read auto --encoding auto`, which scans on CPU threads and uses a dictionary
    wherever that is smaller.
  * dsc variants: `parse-once`, `parse-each-pass`, `scan-gpu`, forced scan to disk, offset-only
    encoding, and memory limits of 1 GB and 256 MB.

## Conversion

![conversion time](plots/convert_time.png)

* **The branch's default is 6.1× faster than main at 8 threads.** The gap is largest on traces
  with few large ranks, which main cannot parallelise: it parses per rank, so 2 ranks means 2
  threads.
  * vllm (2 ranks): 6.7 s → 0.56 s.
  * llama (4 ranks): 12.7 s → 1.29 s.
  * moe8x8b (11.5M operations): 23.9 s → 2.56 s.
  * Only the tiny dlrm trace (17k operations) gains less (1.9×).
* **Not only the scan:** parsing once instead of in every pass is already 3.1× faster than main
  (geometric mean).
* **Scanning to disk takes 14% longer** than scanning in memory (geometric mean; 2–30%).
* **Legacy output is equally fast** in both builds (1.06×).

### Against upstream's converter

![conversion time against upstream](plots/upstream_convert.png)

The campaign of 13 Dec compares only our own converters. On 16 Dec upstream's `txt2bin` was timed against them on the same 20
traces (798 runs, `bench/configs/upstream-convert.json`, all numbers in [`upstream-convert.md`](upstream-convert.md)):

* **On 8 threads, the scan is 3.6× faster than upstream** (geometric mean, 1.1–5.3×; 3.4–5.3× from 1e7 operations).
* **On one thread, they are equally fast** (1.00×, 0.67–1.26×). Upstream has only one thread.
* **main is 1.7× slower than upstream**, even with 8 threads: it parses the text in every pass.
* **The scan needs more memory:** at most 1,084 MB on these traces, upstream 298 MB (it holds one rank at a time).
* **Fairness:** upstream ends with `sync()`, which waits for the disk. Without it the scan is still 3.4× faster. Upstream writes the
  legacy format; its files are identical to main's legacy files on all 20 traces. On the trace with custom fields it reads a version
  without them.

## (b) Worst-case memory: scaling one dimension at a time

![memory vs operations](plots/memory_vs_ops.png)

The sweep varies one dimension at a time, all else fixed:
* operations (1e5 → 5e7);
* ranks (64 → 32,768 at 1e7 operations);
* field entropy (inferred / custom / wide);
* dependency structure (7 workloads at 1e6);
* rank skew (ATLAHS, 2–64 ranks).

Full tables are in `tables.md`, section "Worst-case memory", which also lists both of the branch's
formulas evaluated on each trace.

**Converter, main and dsc `parse-once` (parsing).** Memory ≈ min(threads, ranks) × largest rank ×
≈ 180–250 B per operation. The branch's report assumes 350 B; our measurements are 0.5–0.7× of that.
* **Independent of trace size for a fixed rank shape:** 30 B per operation at 64 ranks from 1e6
  to 5e7 operations.
* **Falls with the rank count:** 304 MB at 64 ranks, 1 MB at 32,768 ranks (1e7 operations).
* **Worst case: few huge ranks.** vllm (2 ranks): 542 MB for 2.3M operations (234 B per
  operation). Llama: 966 MB.
* **Extrapolation:** a single-rank trace of 1e8 operations would need ~25 GB with any thread
  count.

**Converter, dsc default (scan in memory).** Memory ≈ ops × (49 + 27 × dependencies per operation
+ 8 × custom fields) bytes.
* **Fitted on 19 traces:** 79–101 B per operation. The custom schema's 4 extra fields add exactly
  32 B per operation.
* **The branch's bound holds:** it predicts lines × (52 + 8C), and every trace stays below it,
  measuring 0.54–0.72× of it.
* **What it depends on:** ranks, threads and field entropy do not matter; only the total trace
  does.
* **Worst case under the default limit:** a trace just below the limit (a quarter of RAM, 4,182 MB
  here). Above it, the branch scans to disk.

**Converter, dsc scan to disk.** 0.06–0.43 GB on every trace, whether automatic (5e7) or
forced (`--memory-limit 1G/256M`, `TXT2BIN_FORCE_DISK_SCAN`).
* **Fixed part:** 16 MiB windows per thread.
* **Unbounded part:** the labels of the ranks still open. This is why few-rank traces need more:
  llama needs 190 MB with a 256 MB limit, against 88 MB for stencil.
* **Bound:** O(threads × window + largest rank × a few tens of bytes), as the branch's report
  says.

**Dictionary collection** is capped by the limit: 16 B × threads × fields × distinct values. Under
a 256 MB limit, stencil 5e7 drops its two 781k-value dictionaries. See the finding on `auto` below.

**Simulator.** Anonymous memory ≈ 0.65–1.0 × the file size, plus ≈ 3 KB per rank.
* **Why:** private copy-on-write pages of the mapped trace (in-place dependency counters) plus
  per-rank state.
* **Upstream on legacy files:** 39 B per operation.
* **main:** 10 B per operation.
* **dsc:** 7 B per operation; its smaller files save 14–31% of the simulator's memory (59% on
  the custom schema).
* **Worst case:** a large file with many ranks (32,768 ranks: 20 B per operation for main against
  10 B at 64 ranks).
* **Extrapolation to 1e9 operations:** about 39 GB upstream, 10 GB main, 7–8 GB dsc.

**Memory limit** (8 threads; time / peak memory / output):

| trace | main | dsc default | dsc, 1 GB limit | dsc, 256 MB limit |
|---|---|---|---|---|
| stencil3d 1e7 | 17.5 s / 304 MB | 2.46 s / 1,015 MB (scan in memory) | 3.11 s / 88 MB (disk) | 3.00 s / 88 MB (disk) |
| stencil3d 5e7 | 92.7 s / 1,525 MB | 16.9 s / 414 MB (disk, automatic) | 16.2 s / 425 MB | 14.8 s / 191 MB |
| llama7b (4 ranks) | 12.5 s / 966 MB | 1.21 s / 503 MB | 1.24 s / 503 MB | 1.62 s / 190 MB (disk) |
| moe8x8b | 23.7 s / 1,407 MB | 2.69 s / 1,084 MB | 3.47 s / 173 MB (disk) | 3.37 s / 171 MB (disk) |

Parsing once under 256 MB has to cut its thread count, so it is slow: 78 s on stencil 5e7.
The scan to disk is the better way to stay within a small limit.

## Which trace is the worst?

No trace is the worst at everything, but ATLAHS's **MoE 8x8B on 64 GPUs** (`moe8x8b_64`, 16 ranks, 11.5M operations)
comes closest. Values are for 8 threads; "per operation" compares the traces with at least 9e5 operations.

| measure | worst trace | value | median of the traces |
|---|---|---|---|
| **simulation time** | **MoE 8x8B** | **505 s (dsc), 461 s (upstream): 40–44 µs per operation** | 0.5 µs per operation |
| loss of the self-describing format against legacy, interpreter | **MoE 8x8B** | +10% simulation time | +3% |
| file size, dsc | **MoE 8x8B** | 18.1 B per operation | 11.2 B |
| converter memory, main | **MoE 8x8B** | 1,415 MB | 97 MB |
| converter memory, dsc in memory | **MoE 8x8B** | 1,085 MB | 217 MB |
| converter memory, dsc scan to disk | Llama 7B (4 ranks) | 223 MB | 84 MB |
| conversion time per operation, main | vLLM (2 ranks) | 2.88 µs | 1.62 µs |
| conversion time per operation, dsc | stencil with 4 custom fields | 0.40 µs | 0.24 µs |
| memory per operation, main | mmada, vLLM (2 ranks) | 234–246 B | 40 B |
| memory per operation, dsc in memory | stencil with 4 custom fields | 129 B | 91 B |
| smallest gain from the dictionaries | stencil 5e7, then MoE 8x8B | 0.87×, 0.86× of main's size | 0.80× |

The absolute values grow with the trace, and the 5e7 stencil is not in the table they come from: main needs 1,525 MB
and 92.7 s for it, the branch 414 MB and 16.9 s.

**Why MoE 8x8B simulates so slowly.** The event loop is the cause, not the format. LogGOPSim puts an operation back into its event
queue whenever its CPU or network card is busy, and tries again later. Counted with
[`count_retries.patch`](../../lgs_bugs/count_retries.patch):

| trace | operations | events | put back |
|---|---|---|---|
| MoE 8x8B | 11.5M | 3,569M | 99.6% |
| alltoall, 64 ranks | 1M | 32.2M | 95%, all sends |
| DLRM | 16,676 | 2.85M | 99% |

* One MoE operation waits for 22,656 others, so thousands of operations compete for the same CPU. The queue grows to 148,423 events.
* **Message matching is not the cause.** A lookup table instead of the linear list search gives identical results on 21 traces, but no
  speedup on the five that were timed (two alltoall traces, DLRM, Llama, MoE). The lists are short.
* Not tried: keeping waiting operations in a list per CPU and network card. The order of events must stay the same.

## On a cluster node (16 Dec 2026)

Campaign `20261216-140240-studgpu-node13-cluster-limits` (352 runs, `bench/configs/cluster-limits.json`): one node of the student
cluster, Xeon Gold 6240, 4 CPUs, bare Linux, the node's local disk. Tables in
`bench/results/tables/20261216-140240-studgpu-node13-cluster-limits/`. All 10 (trace, configuration) pairs simulate like upstream.

Simulation, speedup over upstream (medians of 6 runs):

| | stencil 1e7, cached | from disk | Llama 7B, cached | from disk |
|---|---|---|---|---|
| upstream | 5.36 s | 6.37 s | 2.76 s | 3.33 s |
| main, `plan` | 0.98× | 1.10× | 0.93× | 1.04× |
| main, `jit` (warm) | 1.07× | 1.19× | 1.00× | 1.12× |
| dsc, `plan` | 0.96× | 1.10× | 0.92× | 1.06× |
| lazy, `plan` | 0.99× | 1.12× | 0.93× | 1.05× |

* **The speedups are close to the PC's** while the trace is cached: 4–7% lower on the stencil (main `plan` 1.03×, `jit` 1.11×, lazy 1.06×
  there), within 1% on Llama.
* **From disk, the smaller file wins:** 142 MB instead of 464 MB for the stencil. Even `plan` is then faster than upstream on both.

Conversion, seconds:

| | upstream, 1 thread | main t1 / t2 / t4 | dsc scan t1 / t2 / t4 | dsc, scan to disk, t2 |
|---|---|---|---|---|
| stencil 1e7, cached | 11.8 | 27.6 / 22.0 / 18.8 | 12.2 / 6.7 / **4.5** | 7.1 |
| stencil 1e7, from disk | 12.1 | – / 23.9 / – | – / 8.7 / – | 9.2 |
| Llama 7B, cached | 7.0 | – / 14.4 / – | – / 4.2 / – | 4.7 |
| Llama 7B, from disk | 7.1 | – / 15.4 / – | – / 4.3 / – | 5.7 |

* On one thread the scan is as fast as upstream (0.97×), on four 2.6× faster. From disk with two threads: 1.4× (stencil), 1.6× (Llama).
* **Memory limits** (enforced, one Slurm step per run) on Llama: every converter finishes within 1 GiB: main 15.5 s with 638 MB, the
  scan 4.7 s with 503 MB, with `--memory-limit 256M` 5.8 s with 209 MB.
* **Not measured:** the node's disk had only about 9 GB free, so the stencil with 5e7 operations was skipped. With it went the
  experiment that simulates with less memory than the trace needs. `bench/configs/cluster-memory.json` repeats it with 2e7 operations:
  `bash bench/cluster/submit.sh <tag> 2080ti cluster-memory`.

## File size

![file size](plots/file_size.png)

The branch's files are 22% smaller than main's (geometric mean, 0.48–0.87×).
* **Best case:** the custom schema, 144 → 56 bits per record. A 64-bit communicator hash with 2
  values becomes a 1-bit dictionary index.
* **ATLAHS traces:** 14–26% smaller.
* **`--encoding offset`:** writes exactly main's size.
* **Generic compression changes the picture.** xz makes the branch's files slightly *larger* than
  main's on most traces (e.g. stencil 1e6: 0.32 vs 0.21 B per operation), because dictionary
  indices hide regularity. See (e).

## End-to-end simulation and decoding

* **Simulation time does not change:** dsc vs main on their own files is 0.99× (geometric mean
  over 19 traces).
* **dsc's load phase is longer on dictionary-heavy traces:**
  * stencil 1e7: 169 ms vs 152 ms;
  * `wide` with the warm JIT: 33 ms vs 15 ms;
  * this costs up to 6% end to end on 1e6 traces (`wide`, openmx, JIT path).
* **The self-describing format versus legacy, for reference** (unchanged by the branch):
  * Upstream on legacy files is 6–9% faster than main/dsc on their self-describing files for the
    large AI traces: moe8x8b 461 s vs 505 s, llama 2.47 s vs 2.67 s.
  * main's own build reading legacy files is 3–25% faster than upstream.
* **Decoding micro-benchmark** (ns per record, LogGOPSim's fields, sequential):

  | | legacy | plan | jit |
  |---|---|---|---|
  | main | 37.5–39.0 | 80.6–95.8 | 47.3–55.8 |
  | dsc | 37.2–38.0 | 80.3–96.1 | 47.8–56.1 |

  Dictionary lookups are not measurable.

## The supervisor's notes

### (a) Why these traces

[`why-these-traces.md`](why-these-traces.md) gives the reason for each trace: one property per
synthetic trace, plus the ATLAHS collection as real workloads. [`traces.md`](traces.md) lists each
trace's ranks, operations, dependencies per operation, rank skew, record bits, dictionaries and
operation mix. What each property turned out to show:

| property | traces | what it showed |
|---|---|---|
| size | stencil3d 1e5 → 5e7 | per-operation costs are constant from 1e6. 5e7 crosses the default limit, so `auto` scans to disk (414 MB instead of ~5 GB) |
| rank count | stencil3d 64 → 32,768 ranks | main's memory falls 300× with more ranks; dsc's stays the same. dsc's time stays the same too (2.3–2.5 s), main gets faster with many small ranks (17.8 → 11.6 s) |
| rank skew | vllm/mmada (2 ranks), llama (4) vs HPC (27–64) | main's parallelism is capped at the rank count (t1→t8: 1.03–1.29×); dsc's is not (4.0–4.2×). This is where the branch gains most (9.8–11.9×) |
| field entropy | inferred / custom / wide | dictionaries pay with few distinct values (custom: −52%), less with wide ranges (−22%). Memory is unaffected except +8 B per op per custom field |
| structure | 7 workloads at 1e6 | scan memory grows with dependencies per operation (+27 B per edge). Parse memory does not |
| real HPC / AI | 13 ATLAHS traces | same conclusions as the synthetic counterparts; the large AI traces are 82–86% calc operations and carry 64-bit tags (see (f)) |

### (b) Worst-case memory

See the section above. In short:
* main's worst case is **few large ranks**: memory ∝ threads × largest rank.
* The branch's worst case is **total trace size up to the memory limit**: ∝ operations +
  dependencies. Its scan to disk then bounds it to ~0.1–0.4 GB at 14% extra time, except for one
  huge rank, whose labels stay in memory.
* The simulator's worst case is **file size**, so the compact format matters for simulation
  memory too: 4–5× less than legacy.

### (c) Parallelisation

The branch's line-parallel scan is what scales. On 8 physical cores, going from 1 to 8 threads
speeds it up 3.54× (geometric mean, up to 4.55×), against main's per-rank parallelism at 1.48×
(at most 1.75×). The branch's scaling is the same for 2 ranks (vllm: 3.98×) as for 32,768 ranks
(4.24×). Main stays at ≈ 1.0× for 2-rank traces.

### (d) Can we create the file on the GPU?

There are two parts.

**1. The branch already scans on the GPU** (`--read scan-gpu`, CUDA). Measured against its CPU scan:

| ops | scan-gpu vs scan-cpu, 1 thread | 8 threads |
|---|---|---|
| < 1e6 (dlrm, cloverleaf) | 4–25× slower (0.45 s CUDA context) | 9–25× slower |
| 1e6–1.4e6 | 0.8–1.0× | 2–3× slower |
| 1.9e6–1.1e7 | **1.2–1.8× faster** | 0.57–1.08× (break-even only at ~1e7) |

The GPU scan only pays when CPU threads are scarce. This matches the branch's own conclusion.

**2. The packing passes on the GPU: our prototype.** `gpu_decode_bench --encode` runs the statistics
pass and the packing pass on the GPU. The statistics pass computes each field's min/max/wildcard,
which gives the layout. The packing pass writes the bit-packed records and the dependency lists.
The CPU keeps only the header and the rank table. Details are in `bench/gpu/README.md`.
* **Byte-identical** to the CPU writer on every trace tried: 1.7e4–1e8 operations, stencil at
  64–32,768 ranks, alltoall, dp_nccl, `wide`, and the ATLAHS traces dlrm, icon, llama, grok and
  milc. The layout derived from the GPU statistics is exactly the header's.
* **0.44–0.57 ns per record on the RTX 2080:** 1e8 records take 12 ms (statistics), 36 ms
  (packing) and 5 ms (lists), plus 179 ms to copy the 1.6 GB file back. The same work takes
  48–62 ns per record on one CPU thread, 5.7 s at 1e8.
* **Answer: yes, and packing on the GPU is cheap.** The cost of a GPU converter is moving the
  GOAL text to the device: 49–130 B per operation, 3–6× main's file, at ~9 GB/s over PCIe.
  * **Where `scan-gpu`'s time goes** (profiled since; `bench/gpu/README.md`, "Where the branch's
    `--read scan-gpu` spends its time"):
    * The scan's kernels take 93–203 ms, against 0.5–1.1 s on 8 CPU threads.
    * Starting CUDA costs 0.41–0.46 s, and copies cost 0.21–0.52 s. The biggest copy is a
      round trip of the line ends, not the text.
    * The statistics, dictionary and write passes stay on the CPU and take 42–49% of a GPU
      conversion at 8 threads. This is why `scan-gpu` gains little at 8 threads.
  * **Built since: every pass on the GPU, inside the branch's converter** (`bench/gpu/gpu_write/`,
    `bench/gpu/README.md`, "All passes on the GPU"). With `TXT2BIN_GPU_WRITE=resident` and
    `--read scan-gpu`, the scan's columns stay on the GPU. The statistics and dictionary passes
    run from each field's distinct values (CUB sort and unique), and the GPU builds the
    dependency lists and packs the file. Output is byte-identical to the branch's: 193/193 cases
    over encodings, memory limits, custom fields and the disk scan.

    | 8 threads, wall s | branch `scan-cpu` | branch `scan-gpu` | all passes on GPU, resident |
    |---|---|---|---|
    | stencil 1e7 | 2.63 | 2.77 | **1.15** |
    | llama7b | 1.17 | 1.65 | **0.94** |
    | moe8x8b | 2.70 | 2.76 | **1.37** |

    At 1 thread it is 5.9–9.6× faster than the CPU scan, since it needs no CPU threads.
    Starting CUDA (0.42 s on WSL) is now 31–47% of the conversion. Copying the text in windows,
    overlapped with the first kernel as ParPaRaw streams its input, gains nothing measurable.
  * **Larger than the GPU's memory** (built 2026-12-15): in one piece, 8 GB hold text and columns of
    ~6e7 operations. `TXT2BIN_GPU_WRITE=batched` converts whole ranks in batches instead. A 16.2 GB
    text takes 58 s on the 8 GB GPU, against 95 s for the branch's disk scan on 8 CPU threads, and
    an 8.1 GB text 12 s against 38 s (warm cache; cold: 24 s against 42 s). Output is identical in
    300/300 checks.
  * **On the student cluster** (run 2026-12-16, `bench/gpu/README.md`, "Comparing the student cluster's
    GPUs"): all passes on the GPU are 2.5–6.2× faster than the CPU scan on the three PCIe GPUs, whose
    jobs get 2–4 CPUs. On the GB10 they are 3–4× slower than its 20 CPU threads, because the GPU's copy
    of the text runs into a page fault for every 4 KB. If the CPU maps the pages first, the copy takes
    25–49 ms instead of 1.2–2.8 s, and the GPU is about as fast as the 20 threads (0.7–1.2×).

### (e) Comparison with other trace formats

[`bench/formats/README.md`](../../formats/README.md) compares GOAL with Chakra ET, ns-3, OTF2 and
DUMPI qualitatively. [`bench/results/formats/sizes.md`](../formats/sizes.md) measures the same
workload in each representation, written by `goal_to_chakra.py` (MLCommons Chakra ET, protobuf):

| bytes per operation | GOAL text | legacy | main | dsc | Chakra ET | OTF2, without dependencies | Parquet |
|---|---|---|---|---|---|---|---|
| raw | 49–130 | 44–47 | 12–21 | 9–17 | 29–56 | 10–13 | 1.7–7.1 |
| xz -6 | 0.9–4.1 | 0.3–3.2 | 0.2–4.1 | 0.2–4.3 | 2.0–4.0 | 0.1–2.5 | 0.01–0.6 |

* **Parquet is 2.2–7.2× smaller than dsc** (added 17 Dec), but has to be decoded before a simulator can jump between operations, which
  takes 47–50 B per operation in memory. Our format is the smallest of these that can be read one operation at a time. Which other
  formats are worth comparing, and why: [`bench/formats/README.md`](../../formats/README.md).

* **Chakra ET is 1.7–4.4× larger than main's self-describing file:** it repeats attribute names and
  varint tags per node, and has no fixed record size. A reader must parse sequentially, so it
  cannot reach node *i* directly. This is a lower bound: `goal_to_chakra.py` writes only what GOAL
  holds.
* **Real Chakra traces of the same recording are far larger.** The ATLAHS collection also has
  Chakra ETs for six of its AI runs (`astra-sim-traces/`). For Llama 7B on 16 GPUs, the same run
  as our `llama7b_16`, `bench/formats/chakra_stats.py` reads one GPU's file:

  | Llama7B, 16 GPUs | units | size | bytes per unit |
  |---|---|---|---|
  | Chakra ET, as recorded (16 files) | 290,224 nodes per GPU: PyTorch operators, each collective one node (406 per GPU) | ≈ 2.2 GB | 483 per node |
  | GOAL text | 5.32M operations; collectives expanded into point-to-point messages (222,900 sends and receives on the first of 4 nodes) | 379 MB | 71 |
  | main, self-describing | same operations | 108 MB | 20.2 |
  | dsc, default | same operations | 92 MB | 17.2 |

  Inputs and outputs (tensor shapes) take 48% of the Chakra bytes and 9 attributes per node take
  43%: operator metadata that a network simulator does not use. The two traces describe different
  things: Chakra keeps collectives whole and leaves their algorithm to the simulator, while GOAL
  holds the point-to-point schedule NCCL actually ran.
* **It cannot express GOAL's start-to-start dependencies** (`irequires`). The converter maps them
  to control dependencies, which changes their meaning.
* **ns-3 has no workload trace format.** ATLAHS feeds GOAL to its ns-3 backend, so "ns-3 traces"
  are these GOAL schedules.
* **Generic compression:** xz brings every format to 0.2–4.3 B per operation. Random access and
  on-demand decoding are what the packed formats keep.

### (f) ATLAHS traces

`bench/atlahs/fetch.sh` downloads 13 of the ATLAHS paper's GOAL traces (2.9 GB) from
http://storage2.spcl.ethz.ch/traces/:
* AI: llama7b, grok, moe8x8b, vllm, mmada and dlrm.
* HPC: lammps, openmx, icon, lulesh, hpcg, milc and cloverleaf.

All are used in the conversion experiments. 11 are used end to end; mmada and vllm are excluded
(see below). Three things came up:
* **64-bit tags:** five of the six AI traces carry tags up to 2.5e12. Upstream `txt2bin` stores
  them in a `uint32_t`, truncating silently. main and dsc reject them ("Legacy tag exceeds
  uint32_t"). The campaign uses an order-preserving renumbering (`renumber_tags.py`, `*_rt`),
  which keeps matching and therefore the simulation unchanged. For these five traces, truncation
  would happen to merge no tags.
* **mmada and vllm cannot run in any simulator:** both traces contain dependency cycles inside a
  rank. In vllm's rank 0, 9 operations wait on each other in a circle, closed by a dependency
  appended at the end of the rank. mmada also has 352 receives without a matching send.
  `bench/atlahs/check_goal.py` finds both. LogGOPSim stops after 9,632 and 155 events, with the
  original tags too and with rendezvous switched off. Details are in `bench/lgs_bugs/README.md`.
  Both are used for conversion only.
* **Syntax:** ATLAHS writes `cpu 3nic 0`, with no space before `nic`. LogGOPSim's lexer accepts
  it; a whitespace tokeniser does not.

## Related work

The branch's report cites format designs (Avro, Arrow, OTF2, Chakra, Cap'n Proto, HyPer). This
section adds work on parallel parsing, GPU data movement and simulation, and relates each to the
converter. We found no prior work that converts communication traces on GPUs; the closest is GPU
parsing of CSV and JSON. This is a short search, not a systematic review.

**Parsing text in parallel and on GPUs**
* [ParPaRaw](https://arxiv.org/pdf/1905.13415) (Stehle & Jacobsen, PVLDB 13(5), 2020) parses
  delimiter-separated data on the GPU with a parallel finite-state machine, at up to 14.2 GB/s; 4.8 GB
  take 0.44 s including transfers, because it streams over PCIe in both directions. It is the closest
  prior work to the branch's scan. GOAL is easier, as most lines can be read on their own, and
  ParPaRaw's streaming is the template for a GPU scan in windows. Our windowed upload overlaps
  only the first kernel with the copy and gains nothing measurable on the RTX 2080. Windows
  would pay through capacity instead: traces larger than GPU memory.
* [Data-parallel finite-state machines](https://www.microsoft.com/en-us/research/publication/data-parallel-finite-state-machines/)
  (Mytkowicz, Musuvathi & Schulte, ASPLOS 2014): the general technique when a chunk's starting state
  is unknown. A scan would need it if GOAL lines were not self-contained.
* [GpJSON](https://www.vldb.org/pvldb/vol18/p3216-bonetta.pdf) (PVLDB 18, 2025) and
  [cuJSON](https://github.com/AutomataLab/cuJSON) parse JSON on GPUs by first building an index of
  the text's structure, then parsing. The branch's scan has the same shape: find the line ends,
  classify the lines, then read them.

**Hash tables on GPUs**
* [WarpCore](https://arxiv.org/abs/2009.07914v1) (Jünger et al., HiPC 2020) reports up to 1.6 billion
  inserts and 4.3 billion lookups per second on one V100-class GPU;
  [Better GPU Hash Tables](https://arxiv.org/abs/2108.07232) (Awad et al.) studies bucketed cuckoo
  and related tables. The scan's label table is this workload: resolving labels takes 827 ms of the
  branch's 2.2 s single-thread scan of Llama and waits on memory.

**Bit-packing**
* [Tile-based Lightweight Integer Compression in GPU](https://par.nsf.gov/biblio/10329825-tile-based-lightweight-integer-compression-gpu)
  (Shanbhag, Yogatama, Yu & Madden, SIGMOD 2022): frame-of-reference bit-packing (GPU-FOR,
  GPU-DFOR, GPU-RFOR), decoded tile by tile inside the query. Frame of reference is the branch's
  offset encoding; our GPU decoder and packer do the same per record.
* [FastLanes](https://vldb.org/pvldb/volumes/16/paper/The%20FastLanes%20Compression%20Layout%3A%20Decoding%20%3E100%20Billion%20Integers%20per%20Second%20with%20Scalar%20Code)
  (Afroozeh & Boncz, PVLDB 16(9), 2023) interleaves and transposes columns to decode over 100
  billion integers per second on CPUs. Our records are stored row by row instead, because the
  simulator reads single records as their dependencies resolve: a column layout would speed up bulk
  scans, not the simulation.

**Moving data between CPU and GPU**
* [Crystal](https://arxiv.org/abs/2003.01178v1) (Shanbhag, Madden & Yu, SIGMOD 2020): GPU speedups
  for analytics assume the data already sits in GPU memory. Our GPU measurements agree: copying
  takes about 95% of the decoder's GPU time. The branch's report measured 0.7–1.0 s of 5.1 s for
  copying the text on an RTX 5060 Ti node. On our RTX 2080, the text takes 57–123 ms, but all
  the scan's copies together take 0.21–0.52 s.
* [Pump Up the Volume](https://users.cs.utah.edu/~pandey/courses/cs6530/fall24/papers/GPU/3318464.3389705.pdf)
  (Lutz et al., SIGMOD 2020): a fast CPU–GPU link (NVLink 2.0) is up to 18× faster than PCIe 3.0 for
  data larger than GPU memory. This predicts that the GB10, whose CPU and GPU share
  [coherent memory](https://docs.nvidia.com/dgx/dgx-spark/hardware.html?pubDate=20261012), should
  remove most of the copy, as Metal did on the branch's M3 Pro.
* [Harnessing Integrated CPU-GPU System Memory for HPC](https://arxiv.org/html/2407.07850v1)
  (Schieffer et al., 2024) measures first-touch, page-table and page-migration costs on Grace Hopper:
  the effects to watch for when the GPU reads a mapped trace on the GB10.
* [GPUDirect Storage with cuDF](https://developer.nvidia.com/blog/boosting-data-ingest-throughput-with-gpudirect-storage-and-rapids-cudf)
  and [KvikIO](https://github.com/rapidsai/kvikio/) read files straight into GPU memory, skipping the
  host copy. They need a supported file system, which the student cluster may not have.

**Trace formats and tracing (note (e))**
* [Chakra](https://arxiv.org/abs/2305.14516) (Sridharan et al., 2023;
  [MLSys 2026 version](https://proceedings.mlsys.org/paper_files/paper/2026/hash/53fe824f289060ce705ed7c01dae59d2-Abstract-Conference.html)):
  a graph schema for execution traces that drives ASTRA-sim. Compared in (e).
* [ATLAHS](https://arxiv.org/html/2505.08936v1) (Shen et al., 2025): converts AI and HPC traces to
  GOAL and simulates them with LogGOPSim, htsim or ns-3. Source of the traces in (f).
* [Pilgrim](https://sc21.supercomputing.org/proceedings/tech_paper/tech_paper_pages/pap177.html)
  (Wang, Balaji & Snir, SC21) compresses MPI traces of regular codes to constant size, whatever the
  scale. It is a different trade-off from our format: Pilgrim stores repeated patterns once and
  must expand them, while we store every operation in a fixed-size record that can be read directly.

**Why the simulation itself stays on the CPU**
* [Kunz et al.](https://www.comsys.rwth-aachen.de/fileadmin/papers/2012/2012-kunz-pads-gpu.pdf)
  (PADS 2012): GPU threads run in lockstep, which clashes with the unrelated events of discrete-event
  simulation, so the scheme must feed warps uniform work.
  [Sang et al.](https://www.doi.org/10.1007/S11227-018-2254-4) (J. Supercomputing, 2019) and
  [Andelfinger](https://publikationen.bibliothek.kit.edu/1000054019/3872286) (KIT dissertation)
  report further GPU attempts.
* [DONS](https://homes.cs.washington.edu/%7Evincent/files/gao23dons.pdf) (Gao et al., SIGCOMM 2023)
  and Unison (Bai et al., EuroSys 2024; see this
  [survey](https://arxiv.org/pdf/2603.28394)) speed up network simulation by restructuring the
  simulator, not by porting it to a GPU. A GPU LogGOPSim would be a research project of its own;
  the GPU fits the bulk passes over a trace (conversion, decoding, validation).

**Further traces and examples** (checked 14 Dec 2026; what each could add):

| source | what is there | usable as | status |
|---|---|---|---|
| [ATLAHS collection](http://storage2.spcl.ethz.ch/traces/), `ai/` | more scales of the same AI runs: Llama 7B on 8/16/128 GPUs, 13B on 64, 70B on 256; MoE 8x8B/8x13B/8x70B on 64/128/256; Grok-1 on 16 to 4,096 GPUs (9 scales); vLLM DeepSeek-V3.1 (16 GPUs) and Llama-3.1-70B (8) | GOAL text, like ours. The Grok series is a real-trace sweep over rank count and size for (b) | we use 6 runs; the GB10 job adds Grok 256/512 and Llama 7B 128 |
| same, `astra-sim-traces/` | Chakra ETs of six of those runs | the same recording in both formats, for (e) | Llama 7B / 16 GPUs measured (table in (e)) |
| same, `case-studies/` | LogGOPSim legacy binaries: Llama and LULESH with packed and random placement (231–263 MB), and `storage.bin`, 88 ranks, the collection's only storage workload | simulation only: there is no GOAL text to convert | `storage.bin` simulates identically on base and main (3.68 s) |
| [NERSC Design Forward](https://portal.nersc.gov/project/CAL/designforward.htm) and [DOE mini-app traces](https://portal.nersc.gov/project/CAL/doe-miniapps.htm) | DUMPI MPI traces of AMG, MOCFE, CNS, MultiGrid, LULESH and others, up to 13,824 ranks | HPC traces at far more ranks than ATLAHS (≤ 64) | needs a DUMPI → GOAL converter (Schedgen reads liballprof traces, ATLAHS's generator PMPI traces); not done |
| [MLCommons Chakra](https://github.com/mlcommons/chakra) | a "Chakra trace benchmark suite" from several companies was announced | more AI workloads | no public download found |
| [LogGOPSim2](https://github.com/spcl/LogGOPSim2) | LogGOPSim v2.0: packet-switched network module, gem5 integration; reads GOAL through its own `txt2bin` | another consumer of GOAL | not run; whether its `loggop` module has the timing bugs is unchecked |
| [LogGOPSim issues](https://github.com/spcl/LogGOPSim/issues) | 7 open issues (profiling, documentation, a binary Schedgen output, noise, …) | | none reports the timing bugs in `bench/lgs_bugs/` |

## Findings for the team

1. **`--encoding auto` ignores byte padding.** On stencil 5e7 it stores `depIx` and `sDepIx` as
   dictionaries of 781,237 values, using 20 instead of 21 bits each. The record is 64 bits after
   padding either way, so the dictionaries only add 4.1 MB of header: the file is 634.9 MB instead
   of 630.8 MB (+0.65%), as a 256 MB memory limit shows by dropping them. They also cost time:
   16.2 s with a 1 GB limit, which keeps them, against 14.75 s with 256 MB, which drops them
   (4 runs each, ranges 16.0–16.4 and 13.9–15.0 s). The "dictionary pays" rule should compare
   padded record bytes.
2. **64-bit tags in the ATLAHS AI traces** (see (f)). Upstream truncates silently; our converters
   reject them.
3. **mmada_8 and vllm_8 contain dependency cycles** (see (f)), so no simulator can run them. A
   converter could reject such a trace: a topological check is O(operations + dependencies).
   Today LogGOPSim stops silently with exit status 0.
6. **LogGOPSim's event loop has timing bugs** (`bench/lgs_bugs/`, with reproducers): a
   dependency on another CPU does not delay its dependent; receive overheads go to the sender's
   CPU and NIC index; rendezvous from the unexpected queue indexes the sender with the receiver's
   CPU and NIC; 0-byte messages underflow `(size-1)·G`; the unexpected queue truncates sizes to
   32 bits. They affect the ATLAHS AI traces (many `cpu` values per rank) and `wide`. Every build
   runs the same loop, so the comparisons here are unaffected. The simulated times of the AI
   traces are not, and the correctness gate cannot see them, because it compares builds with each
   other. ATLAHS's own copy fixes 1, 2 (partly) and 4.
4. **main's `txt2bin` defaults to `--format legacy`; the branch defaults to self-describing.**
5. **Calc operations decode their `tag` differently by format:** legacy files give 0,
   self-describing files give the field's base (the trace's smallest tag). LogGOPSim ignores tags
   on calc, so results agree. See `bench/gpu/README.md`.

## Caveats

* **Absolute times are 1–5% too long.** WSL's monotonic clock, which the harness used then, ran fast: by 1.2–3.4% during the
  conversions, 2.7–4.6% end to end and 4.0–4.8% for moe8x8b (505 s are really about 483 s, 461 s about 442 s). This follows from the
  wall-clock timestamps of the runs and is a lower bound, as it ignores the time between runs. The versions ran in alternation, so ratios between them change by 0.1% (median of 432, at most
  0.8%). Nothing in this file is corrected. The November campaigns are 5–10% too long (ratios: at most 0.4%).
  `CLOCK_MONOTONIC_RAW` was exact in a test against Windows' clock. The harness's wall times use it since 16 Dec 2026
  (`"clock": "monotonic_raw"` in `runs.jsonl`); the simulator's phase timer and the GPU tools don't yet.
* **One machine, WSL2:** no frequency control, a shared host. Results are medians with bootstrap
  CIs. Two of the traces were repeated on a [cluster node](#on-a-cluster-node-16-dec-2026); the simulation speedups are within 7%. The branch's own numbers (M3 Pro, cluster) are an independent
  check: they convert their own Llama recording (5.7M operations, 8 custom fields) in 0.76 s at 12
  threads on an M3 Pro; we convert ATLAHS llama7b (5.3M operations) in 1.29 s at 8 threads.
* **Warm page cache only** on the PC; from disk: [cluster node](#on-a-cluster-node-16-dec-2026).
* **Large cells reached their repetition cap** (see Setup); their CIs are wider than ±5%.
* **Memory of very short runs is a lower bound.** The sampler reads RssAnon every 20 ms, so
  runs under ~60 ms (dlrm, cloverleaf, stencil 1e5) may miss the peak; dlrm's 0.1 MB is a sample
  taken right after exec. `tables.md` marks these cells with †. The memory formulas are fitted on
  traces ≥ 1e6 operations only.
* **Simulated times inherit LogGOPSim's timing bugs** (finding 6). Comparisons between builds
  are unaffected; absolute times of the multi-CPU AI traces are not predictions.
* **moe8x8b end to end** has 3 repetitions per configuration, no warm-up and 8-minute runs.
* **GPU results here are from an RTX 2080 over PCIe 3.0.** The cluster's GPUs, GB10 included, are in `bench/gpu/README.md`.

## Reproduce

```sh
export BENCH_WORK=~/lgs-bench
bash bench/build.sh --builds main,dsc            # plus base, master, omp
bash bench/atlahs/fetch.sh                       # 13 ATLAHS traces, tag renumbering
python3 bench/gen_traces.py --config bench/configs/dsc.json --jobs 8
python3 bench/run.py --config bench/configs/dsc.json        # gate + all experiments (~7 h)
python3 bench/trace_characteristics.py --config bench/configs/dsc.json --op-mix
python3 bench/analyze_dsc.py bench/results/raw/<campaign>   # tables.md, summary.json, plots/
python3 bench/formats/compare_formats.py <trace ids>        # bench/results/formats/sizes.md
```

`bench/configs/dsc-quick.json` is a 10-minute smoke test of the same pipeline.
