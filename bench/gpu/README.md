# GPU bulk decoding (experimental, branch `cuda-experiments`)

Decodes **every** record of a trace on an NVIDIA GPU, one thread per record, in both formats.
The GPU reads the self-describing header and builds its own decoder kernel at load time,
compiled with NVRTC. This is the GPU counterpart of the C JIT (`LOGGOPSIM_DECODER=jit`).

## Scope: what this is and is not

* **Not a GPU LogGOPSim.** LogGOPSim's event loop is a sequential discrete-event simulation that
  decodes only the frontier. `simulate` is ~95% of wall time and decoding ~10–20% of that, so
  even infinitely fast decoding would change end-to-end simulation time by at most that much.
* **Whole-trace passes**: decoding into columns for analytics, validation (the O(edges)
  `validate_dependency_indices` scan) and statistics. Here the question is how fast a
  self-describing trace can be consumed by a second, very different reader, and what limits it.

## Build and run

The CUDA toolkit must be installed (driver API + NVRTC only; no nvcc and no CMake CUDA language).
The kernels are compiled at run time.

```sh
cmake -S src -B build -DLOGGOPSIM_BUILD_CUDA=ON -DCUDAToolkit_ROOT=/usr/local/cuda   # + usual options
cmake --build build --target gpu_decode_bench
build/gpu/gpu_decode_bench --trace x.sd.bin --kernel specialized --cpu-check --validate
```

| Option | Meaning |
|---|---|
| `--kernel specialized` (default) | kernel generated from the trace's header: every offset, shift, mask and base a constant (≈ `jit`) |
| `--kernel generic` | one kernel for every schema; the plan is read from `__constant__` memory (≈ `plan`) |
| `--fields sim` / `scalar` | with or without reading the dependency lists (as `decode_bench_micro --fields`) |
| `--transfer copy` (default) | `cuMemcpyHtoD` from the pageable `mmap` |
| `--transfer pinned` | page-lock the mapping once (`cuMemHostRegister`, reported as setup), then DMA |
| `--transfer mapped` | page-locked and mapped: the kernel reads host memory over PCIe, no copy |
| `--transfer direct` | the kernel reads the pageable mapping itself; needs pageable memory access (GB10) |
| `--output columns [--columns-to-host]` | also write the decoded fields as 11 column arrays (and copy them back) |
| `--dump-columns PREFIX` | write the decoded columns to `PREFIX.<field>.u<bits>` (`numpy.fromfile`-ready) |
| `--validate` | also run the dependency-index check on the GPU |
| `--cpu-check` | decode the same file on the CPU through `LogGOPSimAdapter` and compare checksums |
| `--gpu-cache DIR`, `--gpu-cold` | NVRTC cubin cache (default `$LOGGOPSIM_GPU_CACHE`, else `~/.cache/loggopsim-gpu`); `--gpu-cold` uses a fresh empty one |

It reads legacy files and self-describing files of format versions 2 and 3 with offset encoding, which the
converters of `origin/master` and `feature/disk-scan-conversion` (`--encoding offset`) write. It rejects
dictionary fields and version 4, the format that the converter in this checkout writes: version 4 stores
each rank's node indices in their own width and leaves out `sDepIx`, which the kernels don't support.

Output is one JSON object: setup phases (`context`, `generate`, `compile`, `module_load`,
`alloc`, `register`), median `h2d` / `kernel` / `validate` / `d2h` / `total` per repetition,
ns/record, GB/s, the checksum and, with `--cpu-check`, the CPU result.

## Design

| File | Role |
|---|---|
| `src/reading/decoding/gpu/GpuPlan.{hpp,cpp}` | Builds the decode plan LogGOPSim's reader would build (same bindings, same checks) and flattens it into POD structs. Builds the rank table. Holds the CUDA sources (generic kernel, specialised-kernel generator, validation kernel). Legacy files map onto the same plan: fixed byte offsets, ANY = `~0`, 32-bit indices. |
| `src/reading/decoding/gpu/GpuRuntime.{hpp,cpp}` | Driver-API context, NVRTC compile with an on-disk cubin cache (key: FNV-1a of source + target + options + NVRTC version; atomic rename, as in `CCompiler.cpp`), module loading. Falls back to PTX when NVRTC does not know the device. |
| `bench/gpu/gpu_decode_bench.cpp` | The driver. |

* The whole file is copied (padded with 16 zero bytes). A field is read as two aligned 64-bit
  words and a funnel shift, so any record size and alignment works (9-byte SD records, 39-byte
  legacy records). The specialised kernel loads each record word once and extracts fields with
  constant shifts.
* Thread → (rank, index): thread 0 of each block binary-searches the rank of the block's first
  node; the other threads walk forward from there. Empty ranks are handled.
* Same validity rules as the CPU: out-of-range offsets, wildcard codes, sends to ANY and list
  slices outside the rank's appendix. Invalid records are counted, and a non-zero count fails
  the run.
* **Checksum = `bench/micro/decode_bench.cpp`'s `node_hash`**, summed with a block reduction. The
  GPU result is therefore directly comparable with `decode_bench_micro` and the campaign tables.

## Correctness

All 33 `*.sd.bin` traces of the local campaign up to 250 MB were checked: every workload, the
`inferred`/`custom`/`wide` schemas, and 8–32768 ranks. Each ran with both kernels, with and
without lists, and with GPU validation. **All 132 cases equal the CPU checksum, with 0 invalid
records.** The legacy files checked (6 traces × 2 kernels) also equal their CPU checksum.

## Results so far (local, WSL2, i9-9900K + RTX 2080 on PCIe 3.0 x16; not yet a reportable campaign)

Medians of 5–10 repetitions after one warm-up, warm page cache, `--fields sim`,
stencil3d-p64-*-inferred (9–10 B/record):

| records | file | H2D copy (pageable) | specialised kernel | generic kernel | GPU validate | total per scan |
|---|---|---|---|---|---|---|
| 1e6 | 12 MB | 1.4 ms (8.7 GB/s) | 0.14 ms | 0.20 ms | 0.08 ms | 1.9 ms |
| 1e7 | 142 MB | 16.4 ms | 1.16 ms | 1.31 ms | 0.66 ms | 20 ms |
| 5e7 | 731 MB | 82 ms | 4.7 ms | 6.0 ms | 3.0 ms | 97 ms |
| 1e8 | 1.58 GB | 171 ms (9.2 GB/s) | 7.7 ms (0.077 ns/rec, 143 GB/s) | 12.0 ms (0.12 ns/rec) | 5.1 ms | 200 ms |

For comparison, the CPU (one core, same process) decodes at 56–90 ns/record, i.e. 5.6–9 s for
1e8 records. `validate_dependency_indices` takes 15 ms at 1e6 and 1.9 s at 1e8 in the campaign.

Fixed costs: **CUDA context ≈ 0.44 s per process**. NVRTC cold compile ≈ 22 ms
(21–23 ms over 5 runs; ≈ 250 ms only on the very first run, while NVRTC's own libraries are
loaded). A cache hit costs ≈ 2 ms (`cuModuleLoadData`). For comparison, the cc-based C JIT
takes 240 ms.

### Format comparison on the GPU (1e7 records, specialised kernel, copy)

| trace | legacy file → GPU total | self-describing file → GPU total | CPU ns/record, legacy vs SD `plan` |
|---|---|---|---|
| stencil3d-p32768 | 454 MB → 51.4 ms | 109 MB → 14.5 ms | 31 vs 76 |
| dp_nccl-p64 | 439 MB → 50.9 ms | 137 MB → 16.8 ms | 28 vs 77 |
| stencil3d-p64-wide | 464 MB → 50.5 ms | 222 MB → 24.7 ms | 29 vs 75 |

These numbers of 18 November have no raw data and no recorded trace among them. `legacy_vs_new.py` measures the
same comparison again on five traces (two recorded), at least 6 processes per file, with the raw data kept:

```sh
export BENCH_WORK=~/lgs-bench-verify BENCH_TRACES=~/lgs-bench/traces    # idle machine
~/venvs/ezgatr/bin/python -B bench/gpu/legacy_vs_new.py                 # results in bench/results/gpu/
```

### What this shows

1. **On the GPU, bytes are the bottleneck, not instructions.** About 85% of a scan is the host-to-device copy at
   1e8 records. The compact self-describing records (≈ 10 B vs 39 B) therefore make the GPU scan
   **2–3.5× faster than legacy**. On the CPU the legacy reader is ≈ 2.6× faster per record. The
   format's narrow fields pay off once decoding is no longer instruction-bound.
2. **Specialisation still helps, but barely matters on the GPU.** The specialised kernel is
   1.4–1.6× faster than the generic one (as `jit` vs `plan` on the CPU), but that saves ~4 ms
   out of 200 ms at 1e8. Break-even of specialised vs generic, counting transfer, is about
   22 ms / 0.043 ns ≈ 5e8 records. Below that, pick the generic kernel. Above it, or when the
   trace stays resident on the device, specialise.
3. **GPU vs one CPU core for a one-shot full scan:** ≈ 0.65 s (context + copy + kernel) vs
   5.6–7.8 s at 1e8. Break-even ≈ 0.46 s / (78 − 2) ns ≈ 6e6 records, similar to the C JIT's
   N* ≈ 6.4e6. Below a few million records the CUDA context alone loses.
4. **Pinning and zero-copy do not pay off on a discrete GPU for a single scan.**
   `cuMemHostRegister` costs ≈ 7.5 GB/s worth of time, more than the faster DMA saves, and WSL
   refuses to pin 1.58 GB. `mapped` reads over PCIe at ≈ 7 GB/s, slower than copy + kernel. GB10
   (coherent unified memory, `direct`) is expected to differ and is the main cluster experiment.
5. **Materialising decoded columns costs more than decoding them.** The 11 columns are
   39 B/record (≈ 4× the packed record), and copying them back took 34 ms at 1e7. The compact
   form should stay compact as long as possible.

## Creating the file on the GPU (supervisor question, 2026-12-13)

A converter has three steps:

1. Read the GOAL text into per-operation values.
2. Run a statistics pass: each field's range gives its base and width (and, on
   `feature/disk-scan-conversion`, which distinct values a dictionary needs).
3. Run a packing pass: write the bit-packed records and dependency lists.

The branch already does step 1 on the GPU (`txt2bin --read scan-gpu`, CUDA or Metal); its
statistics, dictionary and packing passes run on CPU threads. `gpu_decode_bench --encode`
implements steps 2 and 3 on the GPU (kernels `lgs_stats`, `lgs_encode`,
`lgs_encode_dependencies` in `GpuPlan.cpp`). It starts from the columns that decoding a file
produces, the form a GPU scan delivers, and checks the result byte for byte against the file.
The CPU's part is only the header and the rank table.

```sh
gpu_decode_bench --trace stencil3d-p64-n1e8-inferred.sd.bin --encode --reps 5
```

* **Correct:** every trace tried, from 1.7e4 to 1e8 records (stencil3d at 64–32768 ranks,
  alltoall, dp_nccl, `wide`, ATLAHS dlrm/icon/llama/grok/milc), is **byte-identical** to the CPU writer's
  file. The layout implied by the GPU statistics (base = minimum, width = bits of max − min, plus
  one code if the wildcard occurs) equals the header's for every field.
* **Fast:** the three kernels take 0.45–0.53 ns per record on the RTX 2080 (1e8 records: statistics
  12 ms, records 36 ms, lists 5 ms). Copying the packed file back adds 179 ms at 1e8 (1.6 GB over
  PCIe). The same statistics and packing take 48–62 ns per record on one i9-9900K thread (1e8:
  5.7 s), so even eight perfectly scaling threads (~0.7 s) are about 3× slower than kernels + copy.
* **Limits:** standard fields only (custom fields are rejected), offset encoding only (main's
  format; dictionaries need a GPU sort/unique, e.g. CUB radix sort, which is not written).
  Packing 1e8 records needs the input buffer freed first: with every buffer resident (7.8 of 8 GB)
  a kernel faulted. That was not investigated further.

**Answer: yes, but it is not where the time goes.** Packing on the GPU is cheap. The expensive
part of a GPU converter is getting the GOAL text onto the device: text is 49–130 B per operation
on the campaign's traces, 3.2–6.3× main's packed file (3.9–14× the branch's), and crosses PCIe at
~9 GB/s. The branch's measurements of `scan-gpu` vs
`scan-cpu` in `bench/results/dsc/README.md` show the consequence: the GPU scan wins only with few
CPU threads. A full GPU converter (scan + statistics + packing, columns kept on the device) would
be bound by the text copy, on this machine roughly 1 s per 10 GB of GOAL text, unless the device
reads host memory in place (GB10, Apple unified memory).

## Where the branch's `--read scan-gpu` spends its time (2026-12-14)

`bench/gpu/scan_marks.py` adds timing marks to a copy of `feature/disk-scan-conversion`: around
the scan's steps, its CUDA context, copies and kernels, and the three passes. With
`TXT2BIN_SCAN_MARKS=1`, each mark prints a `CLOCK_MONOTONIC` time to stderr.
`bench/gpu/profile_scan.py` runs that build and turns the marks into intervals. The only change
besides the marks: the context is created one call earlier (`cudaFree(nullptr)` before the first
copy), so that it shows apart from the copy. nsys under WSL records only the CUDA API, not the
GPU side, so it could not split copies from kernels.

```sh
python3 bench/gpu/scan_marks.py <copy of the branch checkout>   # then build txt2bin as usual
python3 bench/gpu/profile_scan.py --txt2bin <build>/txt2bin --trace A.goal --read scan-gpu,scan-cpu \
    --threads 1,4,8 --reps 5 --out runs.jsonl
```

RTX 2080 + i9-9900K, WSL2, warm cache, 5 runs per cell after a warm-up, medians in ms. Every
output was byte-identical to the campaign's file. Full tables are in
[`bench/results/gpu/scan-profile-rtx2080/`](../results/gpu/scan-profile-rtx2080/tables.md).

| trace (ops) | read | threads | total | scan | statistics | dictionary | write |
|---|---|---|---|---|---|---|---|
| stencil 1e7 | scan-cpu | 1 | 11,391 | 5,204 | 1,256 | 1,565 | 3,319 |
| stencil 1e7 | scan-gpu | 1 | 7,545 | 1,323 | 1,270 | 1,579 | 3,329 |
| stencil 1e7 | scan-cpu | 8 | 2,592 | 1,144 | 197 | 403 | 869 |
| stencil 1e7 | scan-gpu | 8 | 2,915 | 1,390 | 220 | 419 | 795 |
| llama7b (5.3e6) | scan-cpu | 8 | 1,250 | 627 | 89 | 92 | 454 |
| llama7b (5.3e6) | scan-gpu | 8 | 1,564 | 865 | 97 | 96 | 470 |
| moe8x8b (1.1e7) | scan-cpu | 8 | 2,695 | 1,330 | 192 | 189 | 1,017 |
| moe8x8b (1.1e7) | scan-gpu | 8 | 2,797 | 1,360 | 201 | 198 | 913 |

"Scan" is everything before the first pass's statistics: on the GPU, setup, copies, kernels and
the host's serial steps. The GPU scan at 8 threads, in ms (stencil / llama / moe):

| part | ms |
|---|---|
| CUDA driver start (`cudaGetDeviceCount`) and mapping the input | 242 / 244 / 237 |
| CUDA context | 199 / 173 / 173 |
| copy the text in (0.76 / 0.38 / 0.82 GB) | 122 / 57 / 123 |
| all kernels (steps 1–8) | 174 / 93 / 203 |
| copy line ends and line kinds back | 230 / 97 / 213 |
| copy the line index in, clear the label table | 35 / 18 / 37 |
| copy the columns back | 130 / 44 / 141 |
| host: step 5 (find ranks, serial) and dependency lists | 218 / 97 / 202 |

What this shows:
* **The kernels are fast.** Steps 1–8 take 93–203 ms on the GPU, against 0.5–1.1 s on 8 CPU threads
  and 2.8–6.0 s on one.
* **Fixed costs and copies make the GPU scan slower at 8 threads.** Starting CUDA costs 0.41–0.46 s
  (on WSL; native Linux should start faster), and copies cost another 0.21–0.52 s.
* **The largest copy is not the text.** Line ends make a round trip: the host's whole array of
  line ends (8 bytes per line) is copied to the GPU, although only its last entry is set, and then
  copied back with the line kinds for the serial step 5. That takes 97–230 ms, against 57–123 ms
  for the text. Copies back into freshly allocated host memory run at only 1–3 GB/s, because each
  first touch of a page faults.
* **After the scan, the CPU passes dominate.** Statistics, dictionary and write passes take the
  same time in both read modes, because they read the same host columns. They make up 42–49% of a
  GPU conversion at 8 threads and 74–82% at 1 thread. The write pass alone is 27–33% at 8 threads,
  and it scales worst: 2.9–4.2× from 1 to 8 threads, against 5.8–6.4× for the statistics pass.

**Consequence for a GPU converter.** A path that keeps the columns on the GPU and also runs the
passes there would drop the copies back and the passes. The estimate for stencil 1e7 was about
1.0–1.1 s; the next section builds that path and measures 1.15 s, against 2.6 s for the CPU scan
at 8 threads and 11.0 s at 1 thread.

Cheap improvements to the branch that need no new path:
* copy only the last line end to the GPU instead of the whole array (the resident mode below does);
* page-lock or pre-fault the destination arrays of the copies back.

## All passes on the GPU, in the branch's converter (2026-12-14)

`bench/gpu/gpu_write/apply.py` patches a copy of `feature/disk-scan-conversion` (and adds the
timing marks of `scan_marks.py`). The patched `txt2bin` is the branch's unless
`TXT2BIN_GPU_WRITE` is set; then passes run on the GPU (`GpuWritePass.{hpp,cu}`, CUDA + CUB) and
write the branch's own format, with offset and dictionary encodings and custom fields:

| `TXT2BIN_GPU_WRITE` | on the GPU | over PCIe |
|---|---|---|
| `1` | write pass: every rank's packed records, dependency appendix and root indices. The branch's `TraceWriter` writes header and ranks | used columns in, packed file out |
| `all` | also the statistics and dictionary passes: for each field, the distinct values (gather kernel, CUB radix sort and unique) go to the host, which feeds them to the branch's own `TraceAnalysis` | all columns in once; distinct values and packed file out |
| `resident` (with `--read scan-gpu`) | as `all`, but the scan's column buffers stay on the GPU, and the dependency lists are built there (count kernel, stable CUB pair sort, prefix sums). The scan copies only the last line end in, not all of them | text in; line kinds and ends out (for the serial step 5); distinct values and file out |

**Why the GPU passes give the same file.** `TraceAnalysis` depends only on each field's set of
values: ranges, wildcard flags, HyperLogLog registers (a maximum over hashed values), the collected
dictionaries, and the memory-limit cut, which triggers exactly when the number of distinct values
exceeds the limit. Feeding every distinct value once therefore gives the statistics of observing
every record. The CPU lists a node's finish dependents, then its start dependents, in line order;
a stable sort by (prerequisite × 2 + start flag) gives that order.

**Correctness.** `bench/gpu/gpu_write/check_identity.sh TXT2BIN TRACE_DIR [THREADS]`:
**193/193 byte-identical**
([`identity.txt`](../results/gpu/gpu-passes-rtx2080/identity.txt)).
* Part 1: 31 cases × 3 modes against the campaign's files: 15 traces including every ATLAHS trace,
  custom fields, `--encoding offset`, `scan-cpu`, the forced disk scan, and `parse-once`, which
  falls back to the CPU passes with a warning.
* Part 2: 5 traces × 5 encodings × 2 memory limits (default, 2 MB) × `all`/`resident`, against the
  CPU passes of the same binary; file and `--report-schema`.

Every profiled output was identical too (390 runs).

**Results** (RTX 2080 + i9-9900K, WSL2, warm cache, 5 runs per cell after a warm-up, wall ms,
medians; [`tables.md`](../results/gpu/gpu-passes-rtx2080/tables.md) has 4 threads and every
interval). `profile_scan.py` does not pin processes to CPUs, unlike the campaign. Its `scan-cpu`
times at 8 threads are within ±10% of the campaign's pinned medians: stencil 2,627 vs 2,490 ms,
moe 2,695 vs 2,561, llama 1,173 vs 1,293. Compare within this table:

| trace | threads | `scan-cpu` (branch default) | `scan-gpu` (branch) | `+gw` (write pass) | `+ga` (all passes) | `+gr` (resident) | `scan-cpu` + all passes on GPU |
|---|---|---|---|---|---|---|---|
| llama7b (5.3e6 ops) | 1 | 5,390 | 3,392 | 2,109 | 1,098 | **916** | 3,635 |
| llama7b | 8 | 1,173 | 1,646 | 1,259 | 1,132 | **938** | 1,322 |
| moe8x8b (1.1e7) | 1 | 11,399 | 6,530 | 3,894 | 1,923 | **1,353** | 7,207 |
| moe8x8b | 8 | 2,695 | 2,758 | 2,017 | 2,020 | **1,366** | 2,139 |
| stencil3d (1e7) | 1 | 11,008 | 7,250 | 4,175 | 1,582 | **1,142** | 5,950 |
| stencil3d | 8 | 2,627 | 2,772 | 2,059 | 1,511 | **1,146** | 1,847 |

* **Resident conversion is 1.25×/1.97×/2.29× faster than the branch's default at 8 threads**
  (llama/moe/stencil), and 5.9×/8.4×/9.6× at 1 thread. It needs no CPU threads: 1 and 8 threads
  give the same time.
* **Each step pays.** At 8 threads on stencil:
  * packing on the GPU takes the write pass from 812 to 165 ms (+gw);
  * moving statistics and dictionary to the GPU takes them from 581 to 8 ms of host time (+ga),
    plus about 35 ms of GPU work for the distinct values;
  * keeping the columns resident drops their round trip: copies 533 → 218 ms (+gr).
* **GPU passes after the CPU scan** (`scan-cpu` + all passes on GPU) also pay at 8 threads on
  stencil (1.42×) but not on llama (0.89×): uploading the columns costs 0.48–0.52 s.

Where the resident conversion's time goes, 8 threads, ms (stencil / llama / moe):

| part | ms |
|---|---|
| CUDA driver start and context | 423 / 440 / 425 |
| copy the text in | 110 / 58 / 117 |
| scan on the GPU (kernels, small copies, line kinds and ends back) | 230 / 124 / 270 |
| host, serial: line-count estimate and step 5 (find ranks) | 125 / 84 / 176 |
| passes on the GPU (lists, distinct values, feeding `TraceAnalysis`, packing, copying the file back) | 147 / 118 / 200 |
| write the file | 58 / 52 / 114 |
| exit (free, unmap) | 47 / 45 / 46 |

**Starting CUDA is now the largest part: 31–47% of the conversion**, and the GPU does not touch
it. The GB10 job measures it on native Linux.

### Windowed text upload (item 4)

`TXT2BIN_GPU_WINDOW=N` copies the text in N MiB windows on one stream and counts the line ends of
each window on a second stream while the next window is copied, as ParPaRaw streams its input.
It is byte-identical in 68/68 checks: 7 traces, windows of 1–256 MiB, with and without the GPU
passes; also in all 120 profiled runs.

| trace (`+gr`, 8 threads, 10 runs) | no windows | 16 MiB | 64 MiB | 256 MiB |
|---|---|---|---|---|
| llama7b: wall | 936 | 906 | 941 | 941 |
| llama7b: copy + count | 80 | 62 | 63 | 65 |
| moe8x8b: wall | 1,335 | 1,399 | 1,345 | 1,339 |
| moe8x8b: copy + count | 161 | 133 | 128 | 139 |
| stencil3d: wall | 1,197 | 1,210 | 1,166 | 1,174 |
| stencil3d: copy + count | 153 | 121 | 120 | 134 |

The overlap hides the count kernel (17–33 ms, about 20% of copy and count) but **the conversion
gets no measurably faster**: the saving is below the run-to-run spread of ±3%
([`window-tables.md`](../results/gpu/gpu-passes-rtx2080/window-tables.md)). The kernel that could
overlap is too short. The later steps need every window's line counts first (a global prefix
sum), so they cannot overlap without restructuring the scan. Windows do not help with capacity
either, as the whole text and its columns still have to fit in the GPU's memory. The next section
solves that.

### Traces larger than the GPU's memory (2026-12-15)

The modes above need the text and its columns in GPU memory: about 6e7 operations on 8 GB.
`TXT2BIN_GPU_WRITE=batched` (`gpu_write/BatchScan.{hpp,cpp}`) removes that limit. A label only names
operations of its own rank, so the text can be cut between ranks, and no label has to be carried
across a cut. The batches share only the statistics and the record layout that follows from them,
so the trace takes two rounds:

1. For each batch: text in, scan, dependency lists, distinct values of every field; the columns go
   to temporary files.
2. Once the layout is known, for each batch: columns in, pack, write.

Batches are as large as the GPU's free memory and `--memory-limit` allow, or `TXT2BIN_GPU_BATCH=N` MiB of text.
A trace that fits in one batch never leaves the GPU and takes the same time as `resident`. What
remains is that the largest single rank must fit in the GPU's memory.

**Correctness:** 300/300 checks of file and report are identical, with one batch and with batches
of 8 MiB ([`identity.txt`](../results/gpu/batched-rtx2080/identity.txt)).

**Results** (RTX 2080 with 8 GB, PC with 16 GB of RAM, 8 threads, medians of 3 runs, every output
identical; [`summary.md`](../results/gpu/batched-rtx2080/summary.md)). The branch's default does not
have enough memory for the columns either, and scans into temporary files on the CPU:

| trace | page cache | branch, disk scan on the CPU | batched on the GPU | speedup |
|---|---|---|---|---|
| stencil 1e8 (8.1 GB of text) | warm | 37.9 s | **11.6 s** | 3.3× |
| stencil 1e8 | cold | 41.7 s | **24.4 s** | 1.7× |
| stencil 2e8 (16.2 GB, more than the PC's RAM) | warm | 94.6 s | **57.9 s** | 1.6× |
| stencil 2e8 | cold | 90.7 s | **56.3 s** | 1.6× |

* **The disk decides once the text is not in memory.** That is always the case for the second
  trace, so "warm" and "cold" are the same there.
* **It needs more host memory:** 1.5 and 1.8 GB against 0.9 and 1.2 GB (peak anonymous memory).
* **Cutting a trace that would fit costs time:** at 1e7 operations, 1.1 s in one batch, 1.5 s in two
  and 1.6 s in six (stencil), mostly for the columns' way to the files and back
  ([`profile.md`](../results/gpu/batched-rtx2080/profile.md)).

**Side finding for the branch:** `--read scan-gpu` does not check the GPU's memory. With
`--memory-limit 15G`, so that the 1e8 trace is scanned in one piece, it needs more than the 8 GB.
Windows then moves GPU memory to main memory, and the conversion takes 62–66 s, longer than the
disk scan. In one of two runs the scan also stopped at a line it could not read and the converter
fell back to parsing; the output was still correct. That may be the local GPU's fault, not the
branch's (see Caveats), so reproduce it on another GPU before reporting it.

## Comparing the student cluster's GPUs (run 2026-12-16)

`bench/cluster/gpu_compare.sbatch` runs the same experiments on each GPU type of the ETH D-INFK student
cluster: byte identity, whole conversions (main, the branch's CPU and GPU scan, all passes on the
GPU), where the time goes, decoding/packing of the binary file, and the replay of one simulation for
1,024 latencies ([`latency_sweep/`](latency_sweep/README.md)). Three traces: stencil 1e7,
ATLAHS Llama 7B on 16 GPUs and MoE 8x8B on 64. `bench/gpu/compare_gpus.py` makes one table of all GPUs.

```sh
bash bench/cluster/submit_gpu_compare.sh <course-tag> 5060ti     # or 2080ti, 1080ti, gb10
python3 bench/gpu/compare_gpus.py --out bench/results/gpu-compare/tables.md
```

### Results ([all tables](../results/gpu-compare/tables.md))

Jobs 15965 (2080 Ti), 15966 (5060 Ti), 16045 (GB10) and 16046 (1080 Ti), commits ad231fa and 1d3d29f, which
differ only in how the replay reads the GPU's clock rate. On every cluster GPU, all 18 checks gave byte-identical
files. Whole conversions, medians of 5 runs, warm page cache:

| GPU | CPU threads | stencil 1e7: CPU scan | all passes on the GPU | CPU scan / all on GPU, three traces | start CUDA |
|---|---|---|---|---|---|
| GTX 1080 Ti | 2 | 9.90 s | 1.59 s | **4.6–6.2×** | 0.26–0.27 s |
| RTX 5060 Ti | 3 | 6.32 s | 1.22 s | **3.4–5.2×** | 0.22–0.23 s |
| RTX 2080 Ti | 4 | 4.55 s | 1.17 s | **2.5–3.9×** | 0.15–0.16 s |
| RTX 2080 (local, WSL2) | 8 | 2.55 s | 1.14 s | 1.4–2.2× | 0.39–0.40 s |
| GB10 | 20 | 1.04 s | 3.47 s | 0.25–0.30× | 0.25 s |
| GB10, pages mapped first | 20 | 1.10 s | **0.96 s** | 0.68–1.15× | 0.25 s |

(The last row is from the profile runs, the others from the runs without timing marks.) The GPU conversion
takes about the same time on every PCIe GPU. What differs is the CPU scan, which has 2 to 8 threads. A first
round on 2026-12-15 (jobs 15789–15791 and 15822, in the same folder) gave the same conversion times within 7%,
except the branch's GPU scan of the stencil on the 1080 Ti (24%) and of Llama on the 2080 Ti (10%).

**The GB10's GPU loses to its CPU only because of page faults.** Copying the text in took 1.2–2.8 s of
1.9–3.9 s, 0.3 GB/s, although `gpu_decode_bench` copies the binary file at 60 GB/s. The GPU's copy is the first
to touch the mapped file, at 13–14 µs per 4 KB page. With `TXT2BIN_GPU_TOUCH=1` the CPU maps the pages first
(`scan-gpu+gr+t`), and mapping and copying together take 25–49 ms, about 50× less:

| GB10 | CPU scan, 20 threads | all on the GPU | all on the GPU, pages mapped first | CPU scan, 1 thread |
|---|---|---|---|---|
| Llama 7B | 517 ms | 1,913 ms | 760 ms | 3,200 ms |
| MoE 8x8B | 1,013 ms | 3,885 ms | 1,070 ms | 6,994 ms |
| stencil 1e7 | 1,095 ms | 3,531 ms | 955 ms | 6,220 ms |

So the GPU then matches about 20 CPU threads, and is 4.2–6.5× faster than one. On the PCIe GPUs, mapping first
does not help (up to 9% slower with all of a job's threads). The branch's own `--read scan-gpu` copies the text the same way, so on the
GB10 it should gain as much from this change (not measured).

**Reading the binary file:** on the 2080 Ti the plain copy reaches only 4.9 GB/s, but locked (`pinned`) memory
makes the whole pass 2.4× faster. With their newer driver (620) the 2080 Ti and 5060 Ti can also read the file
in place (`direct`): faster than the copy on the 2080 Ti (16 against 30 ms on the stencil), 2.6–3.9× slower on
the 5060 Ti.

**One simulation, 1,024 latencies:** the replay equals LogGOPSim at the recorded setting in 4 of 4 cases on every
GPU. The GPU beats the job's CPU threads 13–22× on the stencil and 1.5–3.4× on Llama with 2–4 threads, but with the
GB10's 20 threads only 1.8× on the stencil, and it loses on Llama (0.3×). Its limits are in
[`latency_sweep/`](latency_sweep/README.md).

### The nodes

| GPU | node (cluster pages, Dec 2026) | CPUs per job | memory per job | why it is interesting |
|---|---|---|---|---|
| GTX 1080 Ti (sm_61) | 2 × Xeon E5-2630 v4 | 2 | 24 GiB | oldest GPU, slowest CPU; CUDA 12.9 is the last version for it |
| RTX 2080 Ti (sm_75) | 2 × Xeon Gold 6240 | 4 | 36 GiB | same generation as the local RTX 2080, on bare Linux |
| RTX 5060 Ti (sm_120) | 2 × Xeon E5-2680 v4 | 3 | 24 GiB | newest GPU, but only 8 PCIe lanes, and these CPUs only have PCIe 3.0 |
| GB10 (sm_121) | 10 Cortex-X925 + 10 A725, aarch64 | 20 | 112 GiB | CPU and GPU share one memory: no PCIe copy |

### Predictions, written down before the runs

1. **The link decides, not the GPU.** On PCIe 3.0, the 5060 Ti's 8 lanes carry about half of what the
   others' 16 lanes do (~6 instead of ~12 GB/s), so it should decode a file *slower* than the 1080 Ti.
   → **Confirmed with `pinned` memory**, where the link is the limit: 1.4–1.5× slower. With the plain copy they are
   within 10%, as the 1080 Ti's copy from pageable memory stays below its link's speed (7.5 against 6.5 GB/s).
2. **The GPU conversion gains more than on the local machine**, because the jobs get only 2–4 slow
   CPU cores: nearer to the 1-thread factor (6–10×) than to the 8-thread one (1.3–2.3×).
   → **Partly:** 2.5–6.2×, and more with fewer CPUs, but only the 1080 Ti gets into that range.
3. **Starting CUDA takes less than WSL's 0.42 s** on bare Linux. → **Confirmed:** 0.15–0.27 s.
4. **GB10:** `direct` (no copy) beats `copy`, and with 20 cores the CPU scan is the strongest of all nodes.
   → **Confirmed:** 0.9–2.8 ms against 2.6–6.7 ms, and CPU scans of 0.49–1.04 s. Not foreseen: the slow text copy.

### How the job works

The job asks for CUDA 12.9 on every GPU and compiles for exactly the detected one. The GB10 job
got 13.5 instead (its node seems to have no 12.9 module). All kernels compile with 12.9 for sm_61, 75,
120 and 121, and with 13.5 for sm_121 (checked locally). Before 2026-12-16 the latency sweep did not
compile with 13.5, which no longer has `cudaDeviceProp::clockRate`, and the whole job stopped there. Now
only the sweep is skipped if it does not build. The job uses the node's g++ if it is 13 or newer, and
installs what is missing from conda-forge (`TOOLCHAIN=tools|conda` forces either). Builds and traces stay in
`/scratch/users/$USER/lgs-gpu` (~4 GB), so only the first job is slow. Run all GPU types from the same
commit: otherwise the programs are built again, and the results do not compare the same code. `gpu_compare.sha256` checks
that each machine produces the same traces and files as the local one.

## Long GB10 run on the student cluster (prepared, not yet run)

The GB10's CPU and GPU share one coherent LPDDR5x memory, so it tests what the RTX 2080 could not:
whether the GPU paths pay once a copy costs no PCIe transfer. `bench/cluster/gb10_followup.sbatch`
runs everything in one job of up to 24 h, in phases:

| phase | what | output in `bench/results/gb10/<job>/` |
|---|---|---|
| build | `bench/build.sh` (main, dsc with the CUDA scan, base, master), the marked dsc, `gpu_decode_bench` | `build-*.log` |
| fetch | 13 ATLAHS traces, plus with `HUGE=1` (default) Grok 256, Llama 7B 128 and Grok 512 (31 GB, tags renumbered) | `atlahs-SHA256SUMS`, `*_rt.json` |
| traces | `gen_traces.py` for `bench/configs/dsc-gb10.json` | `trace-manifest.json` |
| profile | `check_identity.sh` for the GPU passes; `profile_scan.py`: scan-cpu, scan-gpu and the GPU-pass modes (+gw, +ga, +gr, +gr+w64, scan-cpu+ga) at 1/4/10/20 threads | `gpu-passes-identity.txt`, `scan-profile.{md,jsonl}` |
| large | `convert_large.py`: main vs the branch's modes on the huge traces, warm and cold cache, 20 threads | `convert-large.{md,jsonl}` |
| gpu | `gpu_decode_bench`: decode with copy vs direct vs mapped, generic vs specialised; packing (`--encode`); CPU check | `gpu-*.jsonl` |
| campaign | harness campaign `dsc-gb10` (both converters at 1/4/10/20 threads, scan-gpu, parse-once, disk scan; 5e7/1e8 records) in the time left | `campaign.log`, tables in `bench/results/tables/gb10-<job>/` |

Before submitting (once):
1. Clone the repository on the cluster and switch to `cuda-experiments`.
2. On the login node, run `git fetch origin` in the checkout, because `bench/build.sh` builds fixed
   commits of several branches (`bench/configs/builds.json`).
3. The job creates the toolchain in `~/.lgs-bench-env/aarch64` itself if it is missing (about
   10 min, ~1.5 GB of the 20 GiB home quota). CUDA comes from `module load cuda` or
   `/usr/local/cuda`; the job stops with a message if there is no `nvcc`.

Submit from the repository root on the login node:

```sh
bash bench/cluster/submit_gb10_followup.sh <course-tag>                         # all phases, ~24 h
bash bench/cluster/submit_gb10_followup.sh <course-tag> env,build,traces,profile,gpu --time 4:00:00
HUGE=0 bash bench/cluster/submit_gb10_followup.sh <course-tag>                  # without the 31 GB traces
```

The campaign's budget comes from the job's remaining time (`squeue %L`) minus 30 minutes. Only
one job per user runs at a time.

## Caveats

* **The local RTX 2080 was not reliable with all its cores busy until 2026-12-16.** On 2026-12-15 the latency replay
  crashed once with an illegal memory access and hung once. A separate test that only compares known
  results, with no code from this repository, crashed the same way in 2 of 6 runs of up to a minute, after
  the same inputs had passed up to 20 times. Each of the 46 cores alone passed. The card ran with a
  raised power limit (306 W, default 245 W). After a reset to the default settings the test passed 12 of
  12 one-minute runs, so the raised settings were probably the cause. No result here
  depends on an unchecked run: files are compared byte by byte and decoded values by checksum.
* **Local absolute times can be up to about 10% too long:** WSL's monotonic clock runs fast, by an amount that grows after each
  start of WSL (see the caveats in `bench/results/dsc/README.md`). Speedups measured side by side are barely affected, and the
  cluster's times not at all.
* Single machine, WSL2 (no frequency control, WSL pinned-memory cap), warm page cache, no CIs
  yet. Run the harness methodology (repetitions until CI ±5%) before reporting numbers.
* The kernels decode LogGOPSim's eleven fields, not custom fields (`--fields all` of
  `decode_bench_micro` is not implemented).
* `check_peer_range` (peer < rank count, an O(1) header check) and NodeValidator's ATLAHS
  checks are not repeated on the GPU.

## Side finding (pre-existing, not caused by this code)

Legacy and self-describing files of the same GOAL input decode to different `tag` values on
**calc** operations (`--dump-columns` + diff). Legacy stores 0. The self-describing writer stores
offset 0, which decodes to the field's base, i.e. the trace's smallest tag (7 in alltoall, 12345 in
`wide`). LogGOPSim ignores tags on calc, so simulation results agree, but the decoded node
differs. That is why the micro-benchmark checksums of the two formats agree for most traces but
not these.

## Next steps

* Cluster: run `gpu_compare` again from a newer commit (decoding on the 2080 Ti and 5060 Ti, the GB10's page
  faults, the replay and the batched mode), then the long GB10 job.
* Done, with a negative result: latency sweeps ([`latency_sweep/`](latency_sweep/README.md)). The GPU
  replays one simulation for 1,024 latencies in 6–760 ms on most traces, but three ordinary
  simulations with straight lines between them give a more accurate curve. A replay could still pay
  for hundreds of parameters, such as a latency for every pair of hosts or random noise.
* Harness integration (a `gpu_micro` experiment kind in `run.py`, a table in `analyze.py`) with
  the usual repetition/CI rules; cold page cache (disk → GPU).
* Optional: chunked, pipelined copy + decode (overlapping the PCIe transfer with the kernel);
  decoding custom fields. The windowed upload in the converter (above) suggests the gain is small
  on PCIe when the kernel is much shorter than the copy.
* Converter: hide the CUDA start (now the largest part) by starting the context on a thread at
  process start. In batches: prepare the next batch on the CPU while the GPU works on this one.
