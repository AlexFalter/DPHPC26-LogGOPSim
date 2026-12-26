# CLAUDE.md

Working notes for Claude Code sessions in this repository. Read `README.md` (toolchain, source
layout) and `bench/README.md` (benchmark harness, system under test) first.

## `cuda-experiments` merged into `paper-benchmarks` (2026-12-26)

- `src/` has a new layout here (`src/LogGOPSim/binary_reading` -> `src/reading`, `trace_format` -> `src/format`); the GPU decoder is in
  `src/reading/decoding/gpu/`. Older sections below still name the old paths.
- Leave the old paths in `apply.py`, `apply_recorder.py`, `apply_phase_timing.py`, `scan_marks.py`, `count_retries.patch`, `bench/build.sh` and
  `bench/micro/decode_bench.cpp`: they are for checkouts of pinned commits and `origin/master`, which have the old layout.
- `gpu_decode_bench` reads legacy files and versions 2 and 3 with offset encoding (what the cluster jobs use); it rejects dictionary fields and
  version 4, which this branch's txt2bin writes (index width per rank, no `sDepIx`). Not ported.
- `GoalReader.ReadsCustomValuesAt64BitLimits` crashes (segfault, WSL, 20/20), also on 294e689 before the merge. Not investigated.

## Final talk: benchmark slides (user asked 2026-12-16)

"After finishing everything you are currently working on, please add some new slides on the branch presentation/final-talk
that explains what benchmarks were run and why they ran." Commit locally on that branch; ask before pushing.

- [x] Slides: commit 37d5e37 on local `presentation/final-talk` (pushed 2026-12-16 at the user's request). New: 32 questions behind
      the benchmarks, 34 why these 29 traces, 41 GPU experiments in order; 45 cluster results replace the "Prepared" slide;
      outlook, notes (renumbered, 29:05 of 30 min). Build: latexmk in WSL with -outdir elsewhere, copy the PDF to report/.

**Cluster GPU results** arrived 2026-12-16 (`bench/results/gpu-compare/{1080ti-15791,2080ti-15790,5060ti-15789,gb10-15822}`,
from 7625f0f, i.e. without sweep and batched mode). 12/12 files identical everywhere. All passes on the GPU vs CPU scan:
1080 Ti 4.6-7.0x, 5060 Ti 3.5-5.6x, 2080 Ti 2.5-4.1x, GB10 0.26-0.30x. Written up in `bench/gpu/README.md`.
- decode failed on 2080 Ti/5060 Ti (libnvrtc-builtins.so.12.9 not found) -> `gpu_compare.sbatch` sets LD_LIBRARY_PATH.
- GB10 copies the text at 0.3 GB/s (13-14 us per 4 KB page; hypothesis: page faults on the untouched mapping). Test:
  `TXT2BIN_GPU_TOUCH=1` (apply.py), `scan-gpu+gr+t` in profile_scan.py, in both cluster jobs. Needs a new cluster run.
- [x] 2026-12-16: the GB10 job of ad231fa probably died in the build: CUDA 13.5 (GB10 only) has no `cudaDeviceProp::clockRate`,
      used by `ReplayGpu.cu`. Reproduced with conda-forge's nvcc 13.5.79 (x86); fixed (cudaDeviceGetAttribute), and a sweep that
      does not build now only skips its phase. Also checked: recorder + CPU replay on emulated aarch64 = x86 (3 traces),
      replay built with 13.5 = CPU on the RTX 2080 (3 traces); changed job tested locally (18/18 identical, replay exact 4/4, broken sweep is
      skipped). Not committed yet. The job's log was not seen yet. GB10 must be resubmitted from the fix.
- [x] Second cluster run (1d3d29f) in `bench/results/gpu-compare/{1080ti-16046,2080ti-15965,5060ti-15966,gb10-16045}`: 18/18 files identical and
      replay exact on every GPU; GB10 page faults confirmed (pages mapped first: copy 25-49 ms instead of 1.2-2.8 s). tables.md, READMEs done.

**Worst-case slide (user asked 2026-12-16)**
- [x] Slide 39 + notes (talk is 29:30 of 30 min), commit 1e0e8b5 on `presentation/final-talk` (with 1534d24 = slide 45); pushed 2026-12-16.
      README section "Which trace is the worst?" in `bench/results/dsc/README.md`. MoE 8x8B: 99.6% of 3.57e9 events are operations put back
      because their CPU/NIC is busy. NOT message matching (lookup table: identical on 21 traces, no faster). Counts: `bench/lgs_bugs/count_retries.patch`.
- [x] Samuel's slide 9 and its notes said "alltoall_256 spends almost all its time matching messages"; corrected at the user's request
      (b8a001e, pushed). `presentation.tex`, `presentation-notes.md` and `project_report.tex` still say it (told the user).
- **WSL's monotonic clock runs fast** (0.6% after a start of WSL, up to 8-10% hours later; two programs steer it: systemd-timesyncd and probably
  WSL's own chrony). Local absolute times are too long: 13 Dec 1-5%, November 5-10%; ratios change < 1%. Only the MoE times on slide 39 are
  corrected. CLOCK_MONOTONIC_RAW is exact; `benchlib.run_measured` uses it since 2026-12-16, PhaseTiming.hpp and the GPU tools don't.
- `bench/results/gpu-compare-old/` (untracked) is the user's backup, identical to the committed first run; not committed.

**Upstream's converter + November slides (user asked 2026-12-16)**
- [x] `bench/configs/upstream-convert.json`, `bench/analyze_upstream_convert.py`, `bench/results/dsc/upstream-convert.md`: the scan is 3.6x faster than
      upstream on 8 threads, 1.00x on 1; main is 1.7x slower than upstream (the old 6.1x was against main). `run_measured` uses CLOCK_MONOTONIC_RAW.
- [x] Final talk: commit 414907b, pushed (on top of Alexander's f575b01). 66 slides: 36 JIT break-even, 37 10^8 operations, 39 lazy memory (from the
      November deck), 40 conversion against upstream, 43 and 64 updated. Plan 32:00 of 30 min; the notes list what to skip (2:40).
- Lazy decoding: benchmarked only in November (20 generated traces: 8.9x less memory than upstream, 2.7x less than main, same speed); not on recorded
  traces or dictionary files. `cluster-limits` has LAZY-interp on Llama.
- [x] CPU jobs on the cluster: `quick` and `cluster-limits` are back, see the next section.
- Offered, not answered: correct "message matching" in `project_report.tex` (lines 1551, 1732).

**GPU fault (local RTX 2080):** unreliable with all cores busy. The replay crashed once and hung once (4.5 h: the host loop
restarted the kernel forever; now it stops with "the GPU replay is stuck", tested on a broken copy); fixed replay 6/6 equal to the
CPU. A test without repo code crashed in 2 of 6 full-load runs; each of the 46 cores alone passed. Power limit 306 W (default 245),
GPU Tweak III installed. **User reset it to defaults 2026-12-16 (245 W): smtest2 60 passed 12/12.** `evaluate.py` records failed replays and goes on.

## Slides reworked, cluster CPU results (user asked 2026-12-16)

"So I have now the new-raw folder. Please go through the final talk slides and also check the formating, as it is all over the place
currently in the benchmarking and gpu experiments part. Please add things and recheck if the entire benchmarking suite is now covered."

- [x] Slides: commit 879e431 on `presentation/final-talk` (on top of Mykhaylo's f63937b), pushed 2026-12-17. One layout for parts 3 and 4
      (macros `benchcols`, `benchtable`, `benchitems`, `\takeaway`, `\benchsource`, `\slidelabel` in the preamble; charts are pgfplots now). New slide 42
      (cluster node), orc on 37, backup slides 69-76 (69 = map of every experiment). Notes updated: 33:10 of 30 min, list of what to skip.
- [x] Cluster CPU runs (`quick`, `cluster-limits` on node13): copied to `bench/results/raw/`, written up in `bench/results/dsc/README.md` ("On a cluster
      node"), tables generated. `bench/results/new-raw/` is the user's copy (the PC campaigns in it equal `raw/`); not committed.
- [ ] Simulating under a memory limit didn't run (node disk had ~9 GB free, 5e7 trace skipped). New `bench/configs/cluster-memory.json` (2e7, ~1 h):
      `bash bench/cluster/submit.sh dphpc 2080ti cluster-memory`. When it is back: slide 73 (backup) and the last source line there, notes 42/68/73.
- `cluster-x86`: running since 2026-12-17 (user); `cluster-memory` can run since cuda-experiments was pushed (d37f28f). When they are back: slides 34, 42, 73.

**Slide feedback (user, 2026-12-17)** - all done in 02323c7 on `presentation/final-talk`, pushed 2026-12-17:
- No grey source line at the bottom of any slide (parts 3, 4 and backup); the sources are a table in the presenter notes (start of part 3). No dates on slides.
- **No geometric means any more:** Hoefler & Belli rule 4 says not to average ratios. Slides use total times (simulation `jit` 1.09x, `plan` 1.03x, legacy
  1.14x; conversion 4.3x; simulator memory 2.8-3.5x). The dsc README has both. Use totals for new summaries.
- Slide 43 compares with Chakra, OTF2 and Parquet (`bench/formats/`: `goal_to_parquet.py`, `goal_to_otf2.c`, `compare_formats.py --otf2`; pyarrow and OTF2 are
  in `~/lgs-bench/formats-env`, no root needed: PYTHONPATH=site, LD_LIBRARY_PATH=otf2/usr/lib/x86_64-linux-gnu). Parquet is smaller (38 vs 92 MB) but
  must be decoded whole (48 B/op).

## Three follow-ups + "Who did what" slide (user asked 2026-12-15, second request)

"Please implement the three items what else I could do and update the who did what slide (slides branch),
as I also did some profiling and developed the benchmarking suite; extend it with everything I did."
State before: slides 45bf5de pushed; cluster files committed by the user (7625f0f); user runs the GPU jobs.
Rules: cuda-experiments is committed/pushed by the user (or when asked); slides: commit locally, ask before push.

- [x] 1. GPU latency sweep: `bench/gpu/latency_sweep/` (README.md there; results
      `bench/results/gpu/latency-sweep-rtx2080/`). Recorder patch + replay on GPU/CPU, GPU = CPU everywhere, exact at
      the recorded setting. **Honest result: not the method to use.** 3 LogGOPSim runs + straight lines
      (`adaptive_sweep.py`) beat the replay for latency curves on almost every trace (`compare_methods.py` → methods.md);
      the replay is up to 35% off (alltoall 270%) at 40x the recorded L; dp_nccl is slower on the GPU than on the CPU.
- [x] 2. Traces larger than GPU memory: `TXT2BIN_GPU_WRITE=batched` (`bench/gpu/gpu_write/BatchScan.*`, whole ranks per
      batch, columns in temp files between two rounds; TXT2BIN_GPU_BATCH=MiB). 300/300 identical. 8 GB GPU, 16 GB RAM:
      stencil 1e8 (8.1 GB) 11.6 s warm / 24.4 cold vs 37.9 / 41.7 for the branch's disk scan; 2e8 (16.2 GB) 57.9 / 56.3 vs
      94.6 / 90.7. `bench/results/gpu/batched-rtx2080/`, section in `bench/gpu/README.md`, dsc README (d).
      `profile_scan.py --summarise F --details` relabels old files. Finding for Mischa: the branch's scan-gpu with
      --memory-limit 15G overfills the GPU (WDDM pages; 62-66 s; one run misread a line and fell back to parsing:
      maybe this PC's GPU, reproduce elsewhere before telling Mischa).
- [x] 3. CPU harness on the cluster: `submit.sh ACCOUNT NODE [CONFIG]` (no --cpus/--mem), `job.sbatch`, shared
      `toolchain.sh` (also sourced by gpu_compare.sbatch), `bench/lib/memlimit.py` (srun step --mem or systemd-run, tests
      that a limit really kills; WSL: not enforced), config `cluster-limits.json` (cold cache, memory limits, main+dsc),
      builds.json pins commits (branches had moved), gate uses the job's CPUs. convert kind: `cache`, `limits_gb`.
      The branch's default memory limit is 1/4 of the NODE's RAM (sysconf), it ignores a job's cgroup limit (tell Mischa).
      Whole job tested locally with a stand-in srun (kills recorded, gate ok). NOT tried on the cluster.
      gpu_compare.sbatch got phase `sweep` + batched identity checks; local test 2026-12-16: all phases ok (18/18 identical, decode = CPU, replay exact).
- [x] 4. Slides: commit 0f31a8f on local `slides/simulator-bugs` (Joshua's entry, slide 64, outlook, notes), PDF built and
      looked at; worktree removed. pushed 2026-12-16 at the user's request.

## Cluster GPU comparison + slides (user asked 2026-12-15)

Request: commands to benchmark on the student cluster's GPUs, benchmark results on the branch
`slides/simulator-bugs`, ideas for other benchmarks / CUDA experiments. `cuda-experiments` was committed and
pushed by the user (0ba7c30); the files below followed in 7625f0f.

- [x] `bench/cluster/gpu_compare.sbatch` + `submit_gpu_compare.sh ACCOUNT 1080ti|2080ti|5060ti|gb10`: same
      experiments on every GPU (identity, convert, profile, decode), builds/traces cached in
      `/scratch/users/$USER/lgs-gpu`, results `bench/results/gpu-compare/<gpu>-<job>/`, table
      `bench/gpu/compare_gpus.py`, trace checksums `bench/cluster/gpu_compare.sha256`. Account per Mischa's
      job: `dphpc`. CUDA 12.9 everywhere (last with sm_61, knows sm_120/121); no --cpus/--mem flags (the
      cluster gives each GPU type its CPUs). Predictions are in `bench/gpu/README.md`. NOT submitted.
      Tested completely on the RTX 2080 (`bench/results/gpu-compare/2080-local`, 14 min; build 6 min on 2 cores;
      system, tools and conda toolchains all give byte-identical output).
      Never edit the .sbatch while a local run of it is going: bash reads it as it runs.
- [x] `fetch.sh --only`, `setup_env.sh --tools-only`; gb10_followup: cuda/12.9, /usr/bin/drop-caches.
- [x] Slides: commit 45bf5de on local `slides/simulator-bugs` (5 new slides 61-65, summary, outlook, notes
      renumbered), pushed. Build: latexmk in WSL (outdir elsewhere), then copy the PDF to report/.
- [x] dsc README: disk scan takes 14% longer (0.88x speed), not 12%.
- [x] `bench/gpu/graph_width.py`: recorded traces have 12-80 operations per dependency level, so a GPU
      critical-path pass only pays for many network settings at once (proposed next CUDA experiment).
- [ ] After the cluster runs: copy `bench/results/gpu-compare/` back, run compare_gpus.py, add a slide.

## Current work (2026-12-13): main vs `feature/disk-scan-conversion` + supervisor notes

Request: benchmark main (`origin/master` = 18ee959, "before") against Mischa's
`origin/feature/disk-scan-conversion` (8173cac, 15 commits on main, "after"), and act on the
supervisor's (Timo's) notes: (a) explain why each trace is benchmarked, (b) worst-case memory
analysis scaling different dimensions, (c) praise for parallelization, (d) "can we create the file
on the GPU?", (e) compare with other trace formats (Chakra, ns-3, ...), (f) use the ATLAHS paper's
traces as sources. Still on branch `cuda-experiments`; nothing committed for this task yet.

What the branch changes (from its README/report, `git show origin/feature/disk-scan-conversion:report/project_report.tex`):
txt2bin `--config` TOML (`[[custom]]`, not `[[fields]]`), `--encoding auto|offset|dictionary|renumber|auto-renumber`
(default auto ⇒ dictionary where smaller), `--read auto|parse-once|parse-each-pass|scan-cpu|scan-gpu`
(default auto = scan-cpu), scan to disk in 16 MiB windows when columns exceed `--memory-limit`
(default ¼ RAM; `TXT2BIN_FORCE_DISK_SCAN=1` forces it), CMake `LOGGOPSIM_GPU_SCAN=CUDA`. Decoder:
dictionary lookups in plan/jit/orc. Its own numbers are one-run, one laptop (M3 Pro) + cluster.

Harness changes (uncommitted):
- [x] `bench/configs/builds.json`: builds `main` (origin/master) and `dsc` (branch, `gpu_scan: true`).
- [x] `bench/build.sh`: `gpu_scan` → `-DLOGGOPSIM_GPU_SCAN=CUDA` + nvcc from PATH/CUDA_HOME//usr/local/cuda.
- [x] `bench/.gitattributes` (`*.sh eol=lf`): with `core.autocrlf=true` the .sh files had CRLF and
      bash in WSL failed (`set: pipefail: invalid option`); renormalised.
- [x] Built main + dsc in WSL (`BENCH_WORK=~/lgs-bench bash bench/build.sh --builds main,dsc`); flags
      identical across all builds; dsc has the CUDA scan (sm_75).
- [x] `gen_traces.py`: file kinds `dsc` (default auto encoding) and `dsc-offset` (`--encoding offset`),
      `<id>.dsc.schema.txt`, byte identity of every `--read` mode (+ forced disk scan, scan-gpu) and of
      main's sd output; `atlahs:<name>` workloads (hard link from `$BENCH_WORK/atlahs`), ids sanitised.
- [x] `run.py`: convert tools with `read`, `encoding`, `memory_limit`, `env`, `config_style`
      (`--temporary-directory` only for dsc and not with parse-each-pass); micro experiments with
      `build`/`file`; `benchlib.fields_toml`; `bench/workloads/dsc/*.toml`; runner header hash for dsc.
- [x] `configs.json`: MAIN-*, DSC-* runtime configs, main-*/dsc-* convert tools; campaigns
      `bench/configs/dsc.json` (full) and `dsc-quick.json` (smoke, passed: gate all pass, all read
      modes byte-identical, dsc reads main's files).
- [x] ATLAHS: `bench/atlahs/fetch.sh` (13 traces, 2.9 GB, from http://storage2.spcl.ethz.ch/traces/),
      `renumber_tags.py`: 5 AI traces (dlrm, llama7b, mmada, vllm, moe) have tags up to 2.5e12;
      upstream txt2bin truncates silently (uint32), main AND dsc reject ("Legacy tag exceeds
      uint32_t") → `<name>_rt.goal` (order-preserving renumbering; truncation would not merge tags).
- [x] Traces generated (29, 0 failed); manifest has dsc/dsc-offset files + byte identity.
- [x] Full campaign **done 2026-12-13 20:18** (5,933 runs, gate 156/156 pass): `bench/results/raw/20261213-132514-DESKTOP-FIJTQDO-dsc`, log
      `~/lgs-bench/dsc-campaign.log` (gate → dsc_convert → dsc_memory_limit → mem_sweep_convert →
      dsc_e2e → dsc_e2e_large → mem_sweep_e2e → micro). dsc tools pass `--report-schema`; run.py records
      `read_how` (how the branch read the input) per convert run. The first run was stopped in the gate
      (moe8x8b = ~4 min per simulation × 9 configs). Changes since: `check_correctness.py` caches each
      trace in `<dir>/correctness/per-trace/<id>.json` (resumable, keyed by manifest file hashes) and
      records `wall_s`; run.py experiments accept `warmup` and `max_reps`; moe8x8b moved to
      `dsc_e2e_large` (BASE/MAIN-interp/DSC-interp, warmup 0, ≤3 reps); mmada_8_rt/vllm_8_rt removed
      from e2e: they **deadlock in upstream LogGOPSim too** (46 unmatched messages after 9632 events,
      identical with the original tags) → conversion-only. Gate re-run standalone 13:50:
      `BENCH_WORK=~/lgs-bench python3 bench/check_correctness.py --config bench/configs/dsc.json
      --out <dir>/correctness --jobs 8`, then `python3 bench/run.py --config bench/configs/dsc.json
      --resume <dir>` (reads `<dir>/correctness/correctness.json`).
- [x] `bench/analyze_dsc.py CAMPAIGN_DIR` → `bench/results/dsc/tables.md` (convert/size/memory-limit/e2e/
      micro/sweep tables, bootstrap CIs); tested on the quick campaign.
- [x] `bench/results/dsc/README.md` written (summary, conversion, worst-case memory model (b) with fitted
      formulas, file size, e2e/decoding, notes (a)-(f), team findings, caveats, reproduce);
      `tables.md`/`summary.json`/`plots/` from `~/venvs/ezgatr/bin/python bench/analyze_dsc.py <dir>`
      (memory in MB = 1e6 B, sampled RssAnon everywhere); `bench/results/formats/sizes.md`;
      `traces.md/json`. Headline: dsc converts 6.1x faster (t8), files 0.78x, sim unchanged, scan memory
      49 B/op + 27 B/edge (+8/custom field) up to 1/4 RAM then disk scan 0.06-0.43 GB.
      New finding: `--encoding auto` ignores byte padding (stencil 5e7: depIx/sDepIx dictionaries save
      2 bits but the record stays 64 bits -> +4.1 MB header, file 634.9 vs 630.8 MB).
- [ ] Not done / optional: nothing committed (user did not ask); GB10/cluster runs; tell Mischa the
      auto-encoding padding finding.
- [x] (d) `gpu_decode_bench --encode`: GPU statistics pass (min/max/wildcard per field → layout) +
      packing pass (records, byte stores; dependency lists, 32-bit atomicOr) from decoded columns;
      byte-identical to main's files on every trace tried (1e4–1e8 records, ATLAHS too); layout from
      GPU stats is exactly the header's. RTX 2080: kernels ≈0.45–0.53 ns/record (1e8: 53 ms) + D2H
      (1e8: 179 ms) vs 1 CPU thread 48–62 ns/record (1e8: 5.7 s). Needed: free the input buffer
      before packing at 1e8 (all buffers = 7.8 GB of 8 GB → a kernel faulted; not investigated).
      Standard fields only (custom fields rejected). Results in `~/lgs-bench/gpu-encode/*.json`;
      re-run 1e6/1e7 stencil after the campaign (gen was rewriting them → "Truncated node records").
- [x] (e) `bench/formats/goal_to_chakra.py` (hand-written protobuf wire format, per-rank .et,
      length-prefixed), `bench/formats/compare_formats.py` (raw/gzip/xz sizes). dlrm: Chakra 55 B/op
      vs GOAL 78, legacy 47, main sd 15.3, dsc 12.3. Run after the campaign (CPU-heavy).
- [x] (a) `bench/trace_characteristics.py --config ... --op-mix` (schema reports + GOAL op mix).

## Next: GPU follow-ups (user asked 2026-12-13 22:30; start at 2026-12-14 00:00, not before)

Context: Mischa's `scan-gpu` (branch `goal_scan/`, `ScanKernels.h` shared by CPU/CUDA/Metal,
`cuda/CudaScanDevice.cu`) does text → columns on the GPU and copies text in (~1 GB Llama) and
columns back (~0.8 GB); the statistics/dictionary/write passes and the whole disk scan
(`DiskScan.cpp`, `CpuScanDevice` only) stay on the CPU. Ours (`gpu_decode_bench`) does
file → columns (decode) and columns → file (`--encode`: stats + packing, main's offset format,
standard fields only). Campaign: scan-gpu 1.2–1.8× faster at t1 (≥1.9e6 ops), 0.51× at t8.
Related work is in `bench/results/dsc/README.md` ("Related work", added 22:30).

- [x] 1. Profiled `scan-gpu` (2026-12-14 ~00:00): nsys on WSL records only the CUDA API (no GPU
      activity), so instead `bench/gpu/scan_marks.py` patches a copy of the branch (marks →
      stderr with TXT2BIN_SCAN_MARKS=1; built at `~/lgs-bench/build/dsc-prof`, source
      `~/lgs-bench/src/dsc-prof`), `bench/gpu/profile_scan.py` runs it (+ `--summarise`). Results
      `bench/results/gpu/scan-profile-rtx2080/`, write-up `bench/gpu/README.md` "Where the branch's
      --read scan-gpu spends its time" + pointer in dsc README (d). Headline: kernels 93–203 ms vs
      CPU scan 0.5–1.1 s (t8); CUDA start 0.41–0.46 s; copies 0.21–0.52 s (line-ends round trip
      97–230 ms > text 57–123 ms); CPU passes 42–49% of a GPU conversion at t8, write pass alone
      27–33% and scales worst (2.9–4.2× t1→t8). → item 3 justified.
- [x] 2. GB10 job written, NOT submitted: `bench/cluster/gb10_followup.sbatch` (phases env, build,
      fetch, traces, profile, large, gpu, campaign; PHASES=..., HUGE=0/1) +
      `bench/cluster/submit_gb10_followup.sh ACCOUNT [PHASES]`; `bench/configs/dsc-gb10.json`
      (gb10_convert 130 cells: main/dsc at t1/4/10/20 + scan-gpu + parse-once + disk; memory sweep
      5e7/1e8); new tools in configs.json (t4/t10/t20); `bench/atlahs/fetch.sh --huge` (grok_256
      7.8G, llama7b_128 7.3G, grok_512 16G; listing at storage2.spcl.ethz.ch/traces/ai/{grok,llama}/);
      `bench/gpu/convert_large.py` (huge traces, benchlib.run_measured, warm+cold, byte identity;
      tested on dlrm copy). Instructions in `bench/gpu/README.md` "GB10 run". Checked: bash -n,
      config dry-run (88 cells locally, t20 tools skipped on 16 CPUs), cmake-arg rewrite. User must
      copy the uncommitted tree to the cluster and fetch origin refs.
- [ ] 3. Fuse: GPU-resident conversion (Mischa's scan kernels → our stats + packing on device →
      only packed file D2H). Needs dictionary encoding (CUB sort/unique), custom fields, the branch's
      file format. Byte-identity check vs dsc. Only if 1 shows CPU passes/D2H matter.
      - [x] 3a. GPU write pass (2026-12-14): `bench/gpu/gpu_write/{GpuWritePass.hpp,.cu,apply.py}`;
            apply.py patches a branch copy (also runs scan_marks.py) → `TXT2BIN_GPU_WRITE=1` packs
            records/appendix/roots on the GPU from the scanned host columns (offset + dictionary,
            custom fields, branch format), TraceWriter writes. Build `~/lgs-bench/build/dsc-gw`
            (src `~/lgs-bench/src/dsc-gw`). **Byte-identical in 23/23 cases** (15 traces scan-gpu,
            custom, dsc-offset, scan-cpu, forced disk scan; parse-once falls back with a warning).
            Profile: `profile_scan.py --read scan-gpu+gw,...` → `~/lgs-bench/scan-profile/gw/`.
            3a numbers (`~/lgs-bench/scan-profile/gw/`, t8): write pass 448–1000 ms (CPU) →
            116–290 ms (kernels 3–9 ms, column re-upload 37–79, D2H 10–23, file write 53–130);
            wall scan-gpu+gw 1259/1978/2041 ms vs scan-cpu 1172/2689/2691 (llama/moe/stencil 1e7).
      - [x] 3b. GPU statistics + dictionary passes (`TXT2BIN_GPU_WRITE=all`): `gw::Session` uploads
            columns once; `distinct_values(field)` = gather kernel + CUB Flagged/Max/RadixSort/Unique;
            host feeds each field's distinct values to the branch's own `TraceAnalysis`
            (finish_rank per rank, observe/observe_wildcard/observe_custom_value) for both passes —
            exact because ranges, HLL registers, collected sets and the memory-limit cut depend only
            on the value set. `RankSource::scan_before_passes()` patch scans before the passes.
            Byte-identical: 23/23 refs for both modes; CPU vs GPU same binary: 40/40 (5 traces ×
            auto/dictionary/renumber/auto-renumber × default/2M memory limit; file and report).
            Profile (`+ga` suffix in profile_scan.py) → `~/lgs-bench/scan-profile/ga/`.
            3b numbers (t8 wall, llama/moe/stencil): scan-gpu+ga 1095/1822/1524 ms (thread-
            independent; t1 1103/1794/1548) vs scan-cpu 1365/2654/2609 (t1 5270/11281/11037).
            Results `bench/results/gpu/gpu-passes-rtx2080/` (runs.jsonl, tables.md, identity.txt).
      - [x] 3c. `TXT2BIN_GPU_WRITE=resident` (+ scan-gpu): CudaScanDevice::read_operations hands its
            column buffers to `gw::resident_scan()` instead of D2H; new virtual
            `ScanDevice::keep_columns` (default false) → `gw::build_resident_lists` (count kernel with
            atomics + stable CUB SortPairs by (op*2+start) + scans; rank root counts to host);
            GoalScan.cpp calls it instead of collect_dependency_lists; Session adopts the buffers;
            also copies only the last line end in (classify_lines). Other read modes = all.
            `bench/gpu/gpu_write/check_identity.sh TXT2BIN TRACES [THREADS]`: **193/193 identical**
            (part 1: 31 cases × resident/all/1 vs reference files; part 2: 5 traces × 5 encodings ×
            2 memory limits × all/resident vs CPU passes, file + report). Profile `+gr` (6 modes,
            270 runs, all identical) → `bench/results/gpu/gpu-passes-rtx2080/{runs.jsonl,tables.md}`.
            t8 wall llama/moe/stencil: scan-cpu 1173/2695/2627, scan-gpu 1646/2758/2772, +gr
            938/1366/1146 (t1 916/1353/1142). CUDA start 0.42 s = 31–47% of +gr. Written up in
            `bench/gpu/README.md` "All passes on the GPU, in the branch's converter" + dsc README (d).
            GB10 job: marked build = apply.py (marks + GPU passes), check_identity in profile phase,
            profile modes +gw/+ga/+gr, convert_large tools dsc-gpu-write/all/resident (--dsc-gpu).
- [x] 4. Windowed text upload (2026-12-14): `TXT2BIN_GPU_WINDOW=MiB` in apply.py (2 streams,
      copy window k+1 while counting line ends of k; count_line_ends then only copies counts back).
      68/68 identical (+120 profiled runs). profile_scan suffix `+wN` (e.g. scan-gpu+gr+w64).
      Copy+count −17..33 ms (~20%), wall unchanged within ±3% → not worth it on PCIe; results
      `bench/results/gpu/gpu-passes-rtx2080/window-{runs.jsonl,tables.md}`. Capacity windows not built.
- [x] 5. Review (user, 2026-12-14):
      - Benchmarks: t8 pinned one CPU per physical core (ok); sampled memory of runs < 60 ms is a
        lower bound (dlrm 0.1 MB) → analyze_dsc.py marks † (tables.md regenerated), fit uses ≥1e6
        only (ok); stencil 5e7 256M faster than 1G = dropped useless dictionaries (−1.5 s, finding
        1 extended); profile_scan.py does not pin (±10% vs campaign, noted).
      - LogGOPSim: `bench/lgs_bugs/` (5 bugs + minor incl. exit 0 on deadlock). mmada/vllm are NOT
        a LogGOPSim bug: dependency cycles inside a rank (+ mmada 352 unmatched recvs); same with
        -S 2147483647 and original tags; new `bench/atlahs/check_goal.py` (9 other ATLAHS pass).
      - Literature/traces: dsc README "Further traces and examples" table (ATLAHS ai/ scales,
        astra-sim-traces Chakra of the same runs → (e) table: real Chakra Llama7B/16 = 483 B/node,
        ≈2.2 GB vs GOAL 379 MB vs dsc 92 MB, `bench/formats/chakra_stats.py`; case-studies legacy
        .bin incl. storage.bin (88 ranks, simulates on base/main); NERSC DUMPI needs converter;
        LogGOPSim2; upstream issues don't mention the bugs). Downloads in `~/lgs-bench/chakra-real`,
        `~/lgs-bench/case-studies`.

Caveats found: `ru_maxrss` has a ~19.7 MB floor (Python's forked image before exec) → use sampled
`peak_rss_anon_kb` for small runs. `scan-gpu` pays ~0.45 s CUDA context per process.
main's txt2bin defaults to `--format legacy`, dsc's to self-describing.

Supervisor notes, plan:
- (a) `bench/trace_characteristics.py`: per-trace table (ranks, records/rank skew, op mix, deps/node,
      record bits per field, distinct values) + "why this trace" rationale doc, correlated with results.
- (b) memory sweep experiment (ranks, records/rank, fan-out, field entropy, custom fields) for
      txt2bin (main vs dsc read modes, memory limits) and LogGOPSim; analytical bytes/record model.
- (d) dsc's `scan-gpu` measured vs `scan-cpu` (t1/t8) + GPU encoder prototype in
      `gpu_decode_bench` (columns → packed records, byte-identical round trip) for the writing pass.
- (e) Chakra ET (protobuf) / ns-3 / OTF2: qualitative table + sizes (raw, zstd) of the same workload.
- (f) ATLAHS traces (Llama/Grok recordings used by the branch; spcl/atlahs artifact) as `goal:` workloads.

## Previous work: CUDA exploration (branch `cuda-experiments`)

Started 2026-11-18. If a session ends mid-task, continue from "Next steps" below and keep this
file up to date after every step.

### Decision: does a CUDA path make sense?

Yes, but only as a **bulk decode/scan backend for the self-describing format**, not as a GPU
LogGOPSim. Evidence from the local campaign (`bench/results/tables/*/phases.md`, `decode.md`):

* `simulate` is ~95% of wall time; LogGOPSim's event loop is a sequential discrete-event loop
  (global priority queue, matching queues). Porting it to the GPU is a separate research project
  and has nothing to do with the trace format.
* Per-record decode on the CPU costs 40-95 ns (legacy 39-45, jit 50-59, plan 90-95), against
  roughly 500 ns of simulation per record, so even infinitely fast frontier decoding would buy at
  most 10-20% end to end. Frontier-only decoding also cannot be batched for a GPU.
* What the GPU *can* show for the project's research question: fixed-size bit-packed records are
  exactly what GPUs unpack well (one thread per record, cf. FastLanes / GPU Parquet decoding), and
  the self-describing header lets a second consumer generate its **own specialised kernel at load
  time** (NVRTC), mirroring the C JIT. This gives: GPU interpreter vs GPU NVRTC-specialised
  kernel, NVRTC cold vs warm cache (a GPU break-even N*), transfer cost (PCIe on the RTX 2080 /
  2080 Ti, unified memory on the cluster's GB10), and whole-trace passes such as the O(edges)
  `validate_dependency_indices` scan (~4% of NEW's end-to-end time at 1e8 records).
* Honest framing for the report: the GPU path accelerates bulk decoding, validation and analytics
  over a trace; it does not accelerate LogGOPSim's event loop.

### Design

* `src/LogGOPSim/binary_reading/decoding/gpu/` (optional, CMake `-DLOGGOPSIM_BUILD_CUDA=ON`):
  * `GpuPlanPod.h`: POD step/plan structs shared by host C++23 code and device code (nvcc C++17,
    which cannot include the C++23 project headers).
  * `GpuPlan.{hpp,cpp}` (g++, C++23): `DecodePlan` → POD plan with semantic roles; CUDA source
    generator for the specialised kernel (mirrors `CCompiler::generate_decoder_source`).
  * `GpuKernels.cu` (nvcc): generic interpreter kernel (plan in `__constant__` memory),
    dependency-index validation kernel.
  * `NvrtcCompiler.cpp`: NVRTC compile + on-disk cubin cache (`$LOGGOPSIM_GPU_CACHE`, key = FNV-1a
    of source + arch + options), driver-API module load and launch.
* `bench/gpu/gpu_decode_bench.cpp`: driver. Same checksum (`node_hash` + `mix`) as
  `bench/micro/decode_bench.cpp`, so the GPU checksum must equal the CPU one for the same trace and
  `--fields`. JSON output like `decode_bench_micro`. Measures H2D, kernel, D2H, NVRTC
  (cold/warm), records/s and GB/s, for the generic and specialised kernels, with transfer modes
  `copy` (pageable), `pinned` (cudaHostRegister on the mapping), `chunked` (pipelined streams)
  and `direct` (pageable memory access, GB10 only).

### Environment

* Local: WSL2 Ubuntu 24.04, i9-9900K, RTX 2080 (sm_75, 8 GB), driver 581.57 (CUDA 13.0),
  toolkit **CUDA 12.9 at `/usr/local/cuda`, not on PATH** (`export PATH=/usr/local/cuda/bin:$PATH`).
  Build outside `/mnt/c`, e.g. `~/lgs-bench/cuda-build`.
* Cluster: 2080 Ti nodes (sm_75, PCIe) and GB10 (`--gpus gb10:1`, aarch64, unified memory);
  see the memory note on the student cluster for Slurm limits.

### Progress

- [x] Decision and design (this file).
- [x] `gpu/GpuPlan.{hpp,cpp}`: POD plan/rank table, generic + specialised CUDA sources (as raw
      strings; both kernels go through NVRTC, so there is **no .cu file and no nvcc/CMake CUDA
      language**; the design above originally planned a `GpuKernels.cu`).
- [x] `gpu/GpuRuntime.{hpp,cpp}`: driver-API context, NVRTC compile + cubin cache, module, buffers.
- [x] `bench/gpu/gpu_decode_bench.cpp` + CMake (`-DLOGGOPSIM_BUILD_CUDA=ON`, target
      `gpu_decode_bench`, binary at `<build>/gpu/gpu_decode_bench`).
- [x] Builds in WSL; **checksums equal the CPU's** (in-process `--cpu-check` and
      `decode_bench_micro`) for both kernels, `--fields sim` and `scalar`, on
      stencil3d-p64-n1e6-inferred (712de9eed30a6184 / bba8f24f58baba15).
- [x] Correctness on all 33 `~/lgs-bench/traces/*.sd.bin` ≤ 250 MB (every workload, inferred /
      custom / wide, 8–32768 ranks) × both kernels × sim/scalar: **132/132 match the CPU**.
- [x] Numbers at 1e6–1e8 for copy/pinned/mapped; NVRTC cold vs warm (see below).
- [x] Legacy format on the GPU (same kernels) + `--dump-columns`; format comparison done.
- [x] GPU break-even N* written up in `bench/gpu/README.md` ("What this shows").
- [x] `bench/gpu/README.md` (scope, usage, design, correctness, results, caveats, side finding);
      pointer section in `bench/README.md`.
- [x] `--columns-to-host` pageable fallback verified at 5e7 (1.95 GB columns, D2H 210 ms).
- [ ] Integrate into the harness (`configs`, `run.py` kind `gpu_micro`, `analyze.py` table) with
      the CI/repetition rules; cold page cache.
- [ ] Cluster runs: GB10 (`--transfer direct`), 2080 Ti.
- [ ] Report/slides paragraph (honest framing, see Decision) — only if the user asks.
- Nothing is committed yet (the user did not ask); all changes are in the working tree of
  `cuda-experiments`.

### First numbers (2026-11-18, RTX 2080, stencil3d-p64-n1e6-inferred, 9 B records)

| | kernel ns/record (sim / scalar) | CPU same process (plan) |
|---|---|---|
| specialised (NVRTC) | 0.138 / 0.090 | 93 / 58 ns |
| generic (constant-memory plan) | 0.192 / 0.137 | |

H2D of the 12 MB file ≈ 1.3 ms (~9.5 GB/s, pageable). GPU dependency validation 0.08 ms vs CPU
`validate_dependency_indices` 15 ms. NVRTC cold compile ≈ 250 ms (C JIT: 240 ms), cubin cache hit
≈ 0 ms. **CUDA context creation ≈ 0.5 s** per process: a fixed cost that dominates small traces.

### Scale sweep (2026-11-18, RTX 2080 PCIe 3.0, stencil3d-p64-*-inferred, --fields sim, medians)

| records | file | copy H2D (pageable) | pinned H2D | spec kernel | generic kernel | GPU validate | total (copy) |
|---|---|---|---|---|---|---|---|
| 1e6 | 12 MB | 1.4 ms (8.7 GB/s) | 1.0 ms (12.1) | 0.14 ms | 0.20 ms | 0.08 ms | 1.9 ms |
| 1e7 | 142 MB | 16.4 ms | 11.5 ms | 1.16 ms | 1.31 ms | 0.66 ms | 20 ms |
| 5e7 | 731 MB | 82 ms | 59 ms | 4.7 ms | 6.0 ms | 3.0 ms | 97 ms |
| 1e8 | 1.58 GB | 171 ms (9.2 GB/s) | WSL refuses | 7.7 ms (0.077 ns/rec, 143 GB/s) | 12.0 ms (0.12 ns/rec) | 5.1 ms | 200 ms |

* Transfer dominates (~95% of GPU time); kernel specialisation saves ~4 ms of 200 ms at 1e8.
  GPU spec-vs-generic break-even ≈ 22 ms / 0.043 ns ≈ 5e8 records: specialisation hardly matters
  on the GPU unless the trace stays resident. What matters is bytes moved → the compact format
  (≈10 B/record vs 39 B legacy) directly cuts PCIe time ~4×.
* `pinned`: cuMemHostRegister costs ~7.5 GB/s (724 ms for 731 MB), more than it saves for one
  scan; WSL refuses to pin 1.58 GB. `mapped` (zero-copy over PCIe): kernel reads at ~7 GB/s,
  slower than copy + kernel. Both are expected to differ on GB10 (coherent unified memory).
* Columns output (39 B/record of decoded SoA) back to host: 34 ms at 1e7, i.e. materialising
  decoded data costs more than decoding; `--columns-to-host` now falls back to pageable memory
  when pinned allocation fails (WSL cap) — not yet re-run at 5e7/1e8.
* NVRTC: first compile in a fresh boot/page cache ≈ 250 ms (loading NVRTC itself); a cold
  cache miss afterwards ≈ **22 ms** (5 runs: 21.3–23.1); cache hit: cuModuleLoadData ≈ 2 ms.
  cc-based C JIT: 240 ms. CUDA context creation ≈ 0.44 s per process.
* One-shot full scan of 1e8 records: GPU ≈ 0.44 s context + 0.2 s ≈ 0.65 s vs CPU single thread
  5.6 s (jit, 56 ns/rec) – 7.8 s (plan). GPU vs CPU-plan break-even ≈ 0.46 s / (78 − 2) ns ≈ 6e6
  records (similar to the C JIT's N* ≈ 6.4e6).

### Legacy files on the GPU (same kernels; `create_legacy_plan/create_legacy_image`)

Legacy 39-byte records fit the same Plan (fixed byte offsets, ANY = ~0 as wildcard = max + 1,
32-bit indices), so `gpu_decode_bench` reads both formats. All checked cases match the CPU.
Medians, 1e7 records, copy transfer, specialised kernel:

| trace | legacy file → GPU total | SD file → GPU total | CPU ns/record legacy vs SD plan |
|---|---|---|---|
| stencil3d-p32768-n1e7 | 454 MB → 51.4 ms | 109 MB → 14.5 ms | 31 vs 76 |
| dp_nccl-p64-n1e7 | 439 MB → 50.9 ms | 137 MB → 16.8 ms | 28 vs 77 |
| stencil3d-p64-n1e7-wide | 464 MB → 50.5 ms | 222 MB → 24.7 ms | 29 vs 75 |

**Headline:** on the CPU the legacy reader is ~2.6× faster per record than the self-describing
plan interpreter; on the GPU the self-describing file is 2–3.5× faster end to end, because the
bottleneck is bytes over PCIe, not instructions.

**Side finding (pre-existing, CPU-side, not a GPU bug):** legacy and SD checksums differ for
alltoall-p64-n1e6 and the `wide` traces. Diffing the GPU's decoded columns (`--dump-columns`)
shows the only difference is `tag` on **calc** operations: legacy stores 0, the self-describing
writer stores offset 0, which decodes to the field's base = the trace's smallest tag (7, 12345).
LogGOPSim ignores tags on calc, so simulations agree (the gate passed). Worth telling the team:
a field absent on an operation decodes to the field's base, not 0. Not changed.

### How to build and test (WSL)

Scripts in the session scratchpad are not durable; the equivalent commands:

```sh
R=/mnt/c/Users/Joshua/Desktop/Programing/DPHPC26-LogGOPSim; B=~/lgs-bench/cuda-build
cmake -S $R/src -B $B -G Ninja -DLOGGOPSIM_BUILD_CUDA=ON -DCUDAToolkit_ROOT=/usr/local/cuda \
  -DLOGGOPSIM_BUILD_BENCHMARKS=OFF -DBUILD_TESTING=OFF -DBUILD_ATLAHS=OFF -DLOGGOPSIM_WITH_LLVM=OFF \
  -DCMAKE_DISABLE_FIND_PACKAGE_Clang=ON -DCMAKE_PROJECT_LogGOPSim_INCLUDE=$R/bench/micro/inject.cmake
ninja -C $B gpu_decode_bench bench_decode_micro
LOGGOPSIM_GPU_CACHE=~/lgs-bench/gpu-cache $B/gpu/gpu_decode_bench \
  --trace ~/lgs-bench/traces/stencil3d-p64-n1e6-inferred.sd.bin --kernel specialized --cpu-check --validate
```

From Git Bash, call WSL as `MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu -- bash script.sh` (inline
`bash -lc '...'` loses `$VARS`). `CMAKE_DISABLE_FIND_PACKAGE_Clang=ON` is needed because the WSL
LLVM 18 Clang CMake package is broken (missing libclangBasic.a).

### Next steps

1. Harness integration: read `bench/run.py` + `bench/lib/runner.py` for how `decode_micro` cells
   are defined/run, add a `gpu_micro` kind that calls `<build>/gpu/gpu_decode_bench` (build via
   `bench/build.sh` with `-DLOGGOPSIM_BUILD_CUDA=ON` when `nvcc`/CUDA is found), and a
   `gpu_decode` table in `analyze.py`. Keep `--quick` working without a GPU (skip the kind).
2. Cluster job variants for GB10 (`--transfer direct`) and 2080 Ti.
3. Optional: pipelined chunked copy + decode; custom fields.
