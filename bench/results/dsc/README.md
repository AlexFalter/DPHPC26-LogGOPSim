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
| Thread scaling t1 → t8 (8 cores) | 1.48× (1.03–1.75×) | **3.54×** (1.1–4.6×) | dsc scales whatever the rank count |
| Converter memory, 1e7 ops, 64 ranks | 304 MB | 1,015 MB in memory, 88 MB scanning to disk | dsc holds the whole trace unless it exceeds the limit |
| Converter memory, 5e7 ops | 1,525 MB, 92.7 s | **414 MB, 16.9 s** (scans to disk by itself) | |
| File size (geometric mean) | 1× | **0.78×** (0.48–0.87×) | dictionary encoding |
| Simulation time (geometric mean) | 1× | 0.99× (no change) | the event loop dominates |
| Simulator memory | 1× | 0.7–0.86× (custom schema: 0.41×) | follows the file size |
| Decoding, ns per record | 1× | 1.00× | dictionaries cost nothing measurable |

**Correctness.** Every (trace, configuration) pair simulates exactly like upstream LogGOPSim on the
legacy file: 156/156 pairs on 27 traces, including the per-operation `-V` timeline on the 12
traces up to 1e6 operations. All 21 validation tests pass. Every `--read` mode of the branch
(parse once, parse each pass, scan on CPU, scan on GPU, forced scan to disk) writes byte-identical
files, and main's self-describing writer is byte-identical to master's and omp's. The branch also
reads main's files, and main and dsc decode identical values (equal checksums).

**Bottom line.** The branch converts 6× faster and writes 22% smaller files, at the cost of more
converter memory on large balanced traces. That memory is capped: above a quarter of RAM it scans
to disk, at 12% extra time. Simulation is unaffected.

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
* **Scanning to disk costs 12%** (0.88×, range 0.77–0.98×) compared with scanning in memory.
* **Legacy output is equally fast** in both builds (1.06×).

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
  dependencies. Its scan to disk then bounds it to ~0.1–0.4 GB at 12% extra time, except for one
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
  * Not measured, an estimate for stencil 1e7: the transfers would take ~0.1 s (0.76 GB of text
    in, 0.11 GB of file out) and the packing ~5 ms. What remains is the GPU scan itself, which we
    did not isolate, and 0.45 s of CUDA context, against 2.5 s for the branch's 8-thread CPU
    scan. Today `scan-gpu` runs the statistics, dictionary and packing passes on CPU threads,
    which is why it gains little at 8 threads.
  * Limits: GPU memory caps the trace size (text + columns ≈ 120 B per operation; 8 GB holds
    ~6e7 operations), so it would need windows like the disk scan. Dictionaries would need a GPU
    sort/unique, which the prototype does not have.

### (e) Comparison with other trace formats

[`bench/formats/README.md`](../../formats/README.md) compares GOAL with Chakra ET, ns-3, OTF2 and
DUMPI qualitatively. [`bench/results/formats/sizes.md`](../formats/sizes.md) measures the same
workload in each representation, written by `goal_to_chakra.py` (MLCommons Chakra ET, protobuf):

| bytes per operation | GOAL text | legacy | main | dsc | Chakra ET |
|---|---|---|---|---|---|
| raw | 49–130 | 44–47 | 12–21 | 9–17 | 29–56 |
| xz -6 | 0.9–4.1 | 0.3–3.2 | 0.2–4.1 | 0.2–4.3 | 2.0–4.0 |

* **Chakra ET is 1.7–4.4× larger than main's self-describing file:** it repeats attribute names and
  varint tags per node, and has no fixed record size. A reader must parse sequentially, so it
  cannot reach node *i* directly.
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
* **mmada and vllm deadlock in upstream LogGOPSim:** 46 unmatched messages after 9,632 events.
  The original tags behave identically, so the renumbering is not the cause. They are used for
  conversion only.
* **Syntax:** ATLAHS writes `cpu 3nic 0`, with no space before `nic`. LogGOPSim's lexer accepts
  it; a whitespace tokeniser does not.

## Findings for the team

1. **`--encoding auto` ignores byte padding.** On stencil 5e7 it stores `depIx` and `sDepIx` as
   dictionaries of 781,237 values, using 20 instead of 21 bits each. The record is 64 bits after
   padding either way, so the dictionaries only add 4.1 MB of header: the file is 634.9 MB instead
   of 630.8 MB (+0.65%), as a 256 MB memory limit shows by dropping them. The "dictionary pays"
   rule should compare padded record bytes.
2. **64-bit tags in the ATLAHS AI traces** (see (f)). Upstream truncates silently; our converters
   reject them.
3. **mmada_8 and vllm_8 deadlock in upstream LogGOPSim** (see (f)).
4. **main's `txt2bin` defaults to `--format legacy`; the branch defaults to self-describing.**
5. **Calc operations decode their `tag` differently by format:** legacy files give 0,
   self-describing files give the field's base (the trace's smallest tag). LogGOPSim ignores tags
   on calc, so results agree. See `bench/gpu/README.md`.

## Caveats

* **One machine, WSL2:** no frequency control, a shared host. Results are medians with bootstrap
  CIs, not cross-machine claims. The branch's own numbers (M3 Pro, cluster) are an independent
  check: they convert their own Llama recording (5.7M operations, 8 custom fields) in 0.76 s at 12
  threads on an M3 Pro; we convert ATLAHS llama7b (5.3M operations) in 1.29 s at 8 threads.
* **Warm page cache only.** Conversion from a cold cache measures the disk.
* **Large cells reached their repetition cap** (see Setup); their CIs are wider than ±5%.
* **moe8x8b end to end** has 3 repetitions per configuration, no warm-up and 8-minute runs.
* **GPU results are on an RTX 2080 over PCIe 3.0** only; GB10 (unified memory) was not run.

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
