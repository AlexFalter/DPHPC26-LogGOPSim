# Presenter notes: `final-presentation.tex`

The whole project in **30 minutes**: slides 1–68. Slide numbers match `final-presentation.pdf`. Slides 69–76 are a backup for questions: the rest of the benchmarking suite.

**The common thread:** LogGOPSim's trace format was closed and wasteful. We made it describe itself, then made sure nothing got slower: converting, reading and simulating. Along the way, explicit fields, our tests and an audit turned up seven bugs.

## Timing

| Part | Slides | Time | Ends at | Suggested speaker |
|---|---|---|---|---|
| Title, problem and goals | 1–2 | 1:15 | 1:15 | Mykhaylo |
| Format & decoding: the format, the decoders | 3–10 | 3:55 | 5:10 | Mykhaylo (3–8), Samuel (9–10) |
| Format & decoding: parallel conversion | 11–27 | 7:40 | 12:50 | Mykhaylo (or Alexander for 11–13) |
| Simulator changes | 28–31 | 1:45 | 14:35 | Mykhaylo (29–30), Alexander (31) |
| Benchmarks | 32–45 | 7:30 | 22:05 | Joshua |
| GPU experiments | 46–51 | 3:20 | 25:25 | Joshua |
| Bug reports | 52–65 | 6:55 | 32:20 | Alexander |
| Conclusion, who did what, questions | 66–68 | 0:50 | 33:10 | anyone |

The plan runs 3:10 over, so decide before the talk what to skip: the first six points below save 3:10, all seven 3:50. The pace is brisk: about 30 s per slide. The speaker column follows who worked on what; change it as you like.

**If you run long**, skip in this order:
1. Slides 19 and 21 (steps 4 and 6): say "one thread per line classifies it; one thread per operation reads it into the columns" on slide 20. Saves 20 s.
2. Slide 35 (why these traces): say "16 generated, 13 recorded" on slide 34 and move on. Saves 35 s.
3. Slide 47 (GPU experiments in order): skip to slide 48. Saves 35 s.
4. Slide 43 (file size): give the numbers on slide 7. Saves 30 s.
5. Slide 38 (10^8 operations): say "with lazy decoding, up to 1.36× on the largest trace" on slide 45. Saves 30 s.
6. The fix slides of bugs 6 and 7 (63, 65): one sentence each on the bug slide. Saves 40 s.
7. Slide 49 (why the GPU scan doesn't win): say "after the scan, the CPU still does 42–49% of the work" on slide 50. Saves 40 s.

Numbers are in ns of simulated time unless said otherwise. Default LogGOPS parameters: L = 2,500, o = 1,500, g = 1,000, G = 6, O = 0, S = 65,535. Line numbers refer to `src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp`.

---

## Intro (1:15)

**1. Title (0:15).** Names, supervisor. One sentence: "We made LogGOPSim's trace format describe itself, then made every stage that touches it faster."

**2. The problem, and our goals (1:00).** The only intro slide, so give the context first, then go left to right:
- LogGOPSim predicts how long an MPI program runs from a GOAL schedule: per rank, a dependency graph of sends, receives and computations. `txt2bin` turns the text into a binary that every simulation maps.
- The binary was a fixed 39-byte record per node: wasteful (most traces need 2–4 bytes), closed (no place for extra information such as the GPU a message belongs to) and hard-wired (every simulator copies the byte offsets). ATLAHS, which replays recorded AI training in htsim from the same files, hides five message IDs in the tag and stream and GPU in `cpu` and `nic`; nothing in the file says so. That went wrong: bugs 1 and 2, at the end of the talk.
- Left: the slide's three points are exactly this, as fixed, closed and implicit. The examples above (39 bytes, ATLAHS's IDs in the tag) are for saying aloud if wanted; the slide doesn't need them.
- Right: the four goals of the project description, in plain words; the later slides refer to them by number ("goal 2"). Goal 1 includes the mentor's "full backward compatibility": legacy files are read by the same reader.
- The arrow line is what to remember throughout: the mentor's non-functional requirements, files smaller than legacy and performance at least as good, measured end to end.

## Part 1: Format & decoding (11:35)

**3. Part 1 title (0:10).** Point at the roadmap: five parts, in this order. First what the file looks like and how it is read, then how it is written fast.

*Slides 4–10 are Mykhaylo's slides from `report/presentation.tex` (commit `8173cac`), unchanged. These notes follow his notes in `presentation-notes.md`.*

**4. The file describes itself (0:20).**
- The schema header in front of the records says what is in them, so a reader needs no built-in knowledge of the layout.

**5. The header describes every field (0:30).**
- Per field: kind (standard or custom), type, width in bits, wildcard, position, base, encoding, and the dictionary if any.
- Records still have a fixed size within a file, so node *i* is at a known offset, as in the legacy format.
- A new magic number tells the formats apart; legacy files go through the same reader.

**6. Shrinking fields: compression (0:40).**
- Each field already gets only as many bits as it needs: walk the offset figure (base 1000 in the header, offset 2 in the record, value 1002). If all values are equal, the field takes 0 bits.
- Offset suits values close together, dictionary few values far apart. The dictionary's entries are themselves offset-encoded from the base.
- Arrow line: which one fits depends on the field's values, so ideally the converter looks at the data and decides: the next slide.
- If asked about renumbering: it keeps the dictionary's index but drops the list, so readers see 0, 1, 2, … instead of the values. Only equality and order survive, so only the configuration file can choose it, for tags and custom fields.

**7. `auto` picks the cheaper encoding for each field (0:35).**
- To know which encoding is best for a field, we need a good estimate of how small each would make it.
- Offset: its size is exact from the minimum and maximum, the bits of max − min per record. Pass 1 keeps both anyway.
- Dictionary: index bits per record plus the values in the header, so it needs the number of distinct values. Counting exactly means keeping every value, possibly one per node.
- HyperLogLog estimates the count in 4 KiB per field without keeping values (thread sketches merge exactly). To be safe, the dictionary is judged with an optimistic count (estimate − 3σ); fields where it could win become candidates, all others are offset-encoded at no further cost.
- Pass 2 collects only the candidates' values and decides with the exact count. If a field's values outgrow the memory limit (`--memory-limit`, a quarter of RAM by default), it stays offset-encoded.
- Result on our traces: records of 2–15 bytes instead of 39.
- If asked about renumbering: `auto-renumber` makes the same choice for renumbering, which wins whenever its index is narrower.

**8. Standard and custom fields (example: ATLAHS) (0:30).**
- ATLAHS replays recorded AI training in htsim from the same files. It used to glue five message IDs into the tag and hide stream and GPU in `cpu` and `nic`; nothing in the file said so.
- The TOML file is all a user writes to add a field: a name and a type. Every operation then supplies a value, and the converter infers the range and encoding exactly as for standard fields. No code changes in the converter.
- Before and after the same send, colors show the mapping: the old tag 3050012001 is the digits 3 | 05 | 0012 | 0 | 01, i.e. chunk 3, channel 5, sequence 12, message kind 0, communicator 1, and the GPU was in `nic`. Now each is its own field, written as `name value` on the operation's line like `tag` or `cpu`, and the tag no longer encodes anything.
- Some fields, like ATLAHS's five message-identity fields, are only compared. For them the configuration can pick `auto-renumber`: a dictionary encoding without the dictionary, so readers see 0, 1, 2, … instead of the values; only equality and order survive. It is chosen when its index is narrower than offset encoding (atlahs_64k: records 25 → 13 bytes).
- With all eight ATLAHS fields, the recorded Llama trace is still 63% smaller than the legacy file.

**9. Build the decoder once, run it for every node (0:30).**
- Top row, once when the file is opened: the header and the simulator's bindings become the decode plan. Bottom row, the loop: for every node, the runner applies the plan to the record and fills the node struct, then takes the next record.
- The decode plan is the bridge: one step per field the simulator needs.
- The runner is picked automatically by default: `auto` starts with `plan` (always works: no C compiler, no LLVM, any trace and simulator, no setup cost), compiles `orc` (or `jit`) in the background after 65,536 records, and switches once it is ready; a decoder already in the `jit` cache is used from the start. `LOGGOPSIM_DECODER` still forces one runner, and a runner that can't handle the trace falls back to `plan`. Short runs never start a compilation.
- A differential test checks every runner against the exact decoder on random layouts and records.

**10. Specializing the decoder: compile the plan (0:40).** *(Goal 3)*
- Left, the `plan` runner: a loop over the decode plan's steps. For every field of every node it first loads that field's numbers (bit position, mask, base) from the table, then shifts, masks and adds the base.
- Right, `jit` and `orc` generate code from the same plan: the numbers become constants, so each field is one straight path of a shift and a mask, with no table and no loop. (Fields as in the generated C for bcast_64k; a constant field becomes a single store.)
- `jit` compiles with the system C compiler and caches the library; `orc` compiles in memory with LLVM. The cost of compiling, and when it pays off, is on slide 37: 241 ms for `jit` with an empty cache, worth it from about 8 million operations; 23 ms for `orc`, worth it from about 1 million.
- If asked: `plan` is the default and the fallback, since it always works. Only numbers from the header go into the generated code, so a trace can't inject code.
- How much faster is in the benchmarks (slide 37): decoding alone, `jit` 56.5 ns per operation against 94.4 for `plan`.

### Parallel conversion (slides 11–25, the same slides as on `slides/simulator-bugs`)

**11. Why conversion reads the input several times (0:25).**
- Records already written can't be widened: tags 0–7 fit in 3 bits until a later rank uses tag 1000. So the layout comes first, and conversion reads every rank several times.
- Our first converter, parsing in every pass, was 2.5× slower than the original. Each pass is a loop over independent ranks, so it can run in parallel.

**12. Different ways to read the input (0:35).**
- Every pass needs every rank; how it gets them is the reading mode: parse in every pass, parse once into a temporary file, or scan once into columns, in memory or on disk.
- Colors: red boxes parse the text, blue scans it without a parser, green reads what was stored.
- `auto` doesn't choose up front: it always starts with the scan in memory on CPU threads, the fastest, and falls back only when it must: to disk if the columns would exceed `--memory-limit`, to parsing once if the scan meets a line it can't read (a form of GOAL the scanner doesn't handle, or an invalid line, which the parser then reports; also a pipe instead of a file, or a failed scan to disk), to parsing in every pass if the temporary file can't be written (no disk space). Only the first and last step are about space. It never picks the GPU scan by itself.
- If asked about trade-offs: only scan in memory vs. scan to disk is one (Llama: 0.86 vs. 0.19 GB, about 18% slower). Parsing once is slower and uses more memory than the scan; it is there because it reads all of GOAL.
- All produce byte-identical output.

**13. Old approach: parse in each pass, one rank per thread (0:20).**
- Llama, parsing in every pass: each thread gets a rank, so its four ranks keep 4 of 12 cores busy, pass after pass.

**14. Ideally: tasks of similar size (0:30).**
- Large ranks cut into several tasks, small ones grouped; threads take the next task from one atomic counter, so they start in rank order. Whole ranks fail for Llama (4 ranks) and sparse traces with 65,536 tiny ranks alike.
- A rank is written once its last task is done, in rank order; the thread that completes the next rank writes it, so nobody waits.
- But the text can't be cut like this.

**15. What keeps us from cutting inside a rank? (0:35).**
- We want a second thread to start at node 3 of rank 0.
- The node count, to plan the cuts, is only known at the rank's end.
- Where node 3 starts: lines differ in length, so everything before must be read.
- Node 3's dependency names `l3`, defined before the cut, so the thread can't tell which node it is.
- So the ranks must first become a structure we can index: node counts up front, every node findable, dependencies as node indices.

**16. Approach 1: parsing once into a temporary file (0:35).**
- Threads parse whole ranks in parallel, encode them into their own buffers (offset-encoded over each rank's own ranges), and append full buffers to the temporary file; a table notes where each rank landed.
- Later passes read the ranks in place through a mapping instead of parsing again (0.4 and 0.2 s instead of about 2 s each), and cut them into tasks.
- Parsing stays because it reads all of GOAL and reports errors exactly; the scan only reads the common one-statement-per-line form.

**17. Approach 2: scanning the text into columns (0:25).**
- With the temporary file the later passes are quick, but building it is slow (2.1 s for Llama), because parsing goes rank by rank.
- The idea: parallelize the parse itself. Split it into steps that each work on independent pieces (chunks, lines, operations, dependencies). Only two steps need order and stay serial (gray): the prefix sum touches one number per chunk, finding ranks one byte per line. Result: 0.39 s instead of 2.1 s. Green steps run one thread per item, on CPU threads or the GPU.
- The next slides follow one example: rank 0 sends 8 bytes to rank 1, then computes after the send.

**18. Steps 1–3: find where each line ends (0:35).**
- Each thread takes a chunk of text.
- Step 1 counts each chunk's line ends: a chunk can't know yet where in the array they belong.
- Step 2, a serial prefix sum over the counts, gives each chunk its first line number.
- Step 3 reads each chunk again and writes every line end's offset into one array, from that first line on. No two threads write the same entry.

**19. Step 4: what each line holds (0:10).** Every line's start and end are now known; one thread per line classifies it by its first words.

**20. Step 5: find which rank each line belongs to (0:25).**
- A line's rank depends on the `rank` lines before it, so one thread walks the kinds in order and checks the structure.
- It collects each operation's and dependency's line and rank, and each rank's first operation. It reads one byte per line: 13 million lines of Llama in 28 ms.

**21. Step 6: collect all operations (0:10).** One thread per operation reads its line into one column per field.

**22. Step 7: map labels to operations (0:35).**
- We want to resolve all dependencies in parallel (step 8), but labels repeat across ranks, so a hash table maps (rank, label) to the operation. Nothing new: a standard lock-free hash table with open addressing and linear probing. Slots are claimed with compare-and-swap; on a collision the losing thread tries the next slot.
- The key isn't stored: a lookup compares the slot's operation's rank and label and moves on if they don't match. An empty slot means an undefined label, a key found twice a duplicate; either way the input is parsed instead.

**23. Step 8: turn labels into node indices (0:25).** One thread per dependency looks up both labels. Operations are numbered across the trace, but the file stores a node's position within its rank, so subtract the rank's first operation.

**24. Next steps (0:20).** What the scan keeps: the operation columns, the dependencies, and a rank table with each rank's first operation and dependency (a rank's operations are contiguous). The same passes as before (statistics, dictionaries, writing), but each reads the columns instead of parsing, and cuts ranks into tasks on all cores. Only merging statistics, choosing the layout and appending ranks in order stay serial.

**25. When the columns don't fit: scan to disk (0:35).**
- Problem: the columns, line ends and label table of the whole trace are in memory at once, about the size of the text (0.86 GB for Llama).
- Solution: scan 16 MiB windows, append their columns to temporary files, and let the passes read them back. Only the current window and the labels of ranks still open stay in memory.
- Trade-off: 0.19 instead of 0.86 GB for Llama; over all traces 18% more time (slide 72).

**26. Scan to disk: a rank cut between two windows (0:35).**
- Windows end at a line end and are read in order, so a cut never splits a line, but it can split a rank.
- Operations need only their own line: each window's operation columns are appended to the files. A rank's operations stay contiguous across the cut.
- Carried from one window to the next: the rank walk (which rank is open), a label table of the open ranks only (labels refer to their own rank and to earlier lines; a closed rank's labels are dropped), and the open ranks' dependencies.
- A node's dependency lists are complete only when its rank closes, so they wait in memory and are appended at the rank's `}`.
- So memory holds one window (16 MiB, or a sixteenth of the limit) plus the open rank's labels and dependencies: about 50–65 B per operation and 13 B per dependency of the largest rank, not its columns. The limit leaves three quarters for this but doesn't check it; on our traces it never mattered (Llama: 0.19 GB).

**27. Limitation: the scan needs one statement per line (0:25).**
- The scan cuts the text at line ends and gives each line to its own thread, which reads it as one statement (an operation, a dependency, `rank N {`, `}` or `num_ranks N`).
- GOAL itself already ends every operation and dependency at the newline: two operations on one line are an error for the parser too. What the parser accepts but the scan doesn't: `rank N {`, `}` or `num_ranks N` sharing a line with something else, and block comments `/* */`.
- The scan detects such a line, gives up, and `auto` parses once (slide 12): the same output, just slower.
- Fixable: a thread could first consume leading `}`, `rank N {` and `num_ranks N`, then read one statement; that needs only the line itself. Only block comments spanning lines need earlier lines. Not done: every line would pay for the extra checks, and the rank walk would need several events per line, while generated traces are always well formed (none we saw, generated or recorded, has such a line).

## Part 2: Simulator changes (1:45)

**28. Part 2 title (0:10).**

**29. One reader for every simulator (0:30).**
- Answers "hard-wired". Each simulator declares its node struct and an adapter with bindings. LogGOPSim binds six standard fields; ATLAHS binds more of the same file, including its eight custom fields.
- Both share one `TraceReader`, which detects the format by its magic number. No format code in either scheduler.

**30. Validation before the first node (0:30).** *(Goal 2)*
- When the adapter is created, its bindings are checked against the header: missing fields, wrong types, values that don't fit.
- ATLAHS on a trace without `gpu_id` refuses to start instead of guessing.
- Backward compatibility: legacy files go through the same adapters. Their reader knows the fixed 39-byte record, so the six standard fields LogGOPSim binds work unchanged, and binding a custom field is rejected. ATLAHS on a legacy file binds only the standard fields and keeps the upstream convention (GPU in the NIC field). Neither scheduler has format-specific code.

**31. Lazy decoding: never write the trace (0:35).** *(Alexander)*
- Before: counters are decremented inside the private mapping, so every page written gets copied.
- Lazy: counters in a 4 B-per-node array, ready nodes as indices, each node decoded once when it runs. "Remaining + 1" makes 0 mean "not read yet", so no startup pass.
- Opt-in, both formats, identical event log. What it saves is on slides 38 and 40: 10× less non-reclaimable memory than upstream at 10^8 operations, and the fastest runs.

## Part 3: Benchmarks (7:30) *(Joshua)*

The slides don't give sources or dates; here they are, for questions.

| Slides | Measured | Machine | Details |
|---|---|---|---|
| 36, 39, 43, 44, 72, left half of 73 | 13 Dec, 5,933 runs | PC | main and the converter branch, 29 traces |
| 37, 38, 40, 70, 71, right half of 73 | 17 Nov, 6,559 runs | PC | 3D stencil, 64 ranks, unless the slide says otherwise. Its converter results aren't shown, because the converter has been replaced since |
| 41, upstream in 72 | 16 Dec, 898 runs | PC | upstream's converter against ours, 20 traces |
| 42, cluster rows of 73 | 16 Dec, 352 runs | cluster node | two traces |
| 43, OTF2 and Parquet | 17 Dec | PC | written by `bench/formats/` |
| 47–50, 75, 76 | 18 Nov to 15 Dec | RTX 2080 in the PC | medians of 3–10 runs |
| 51 | 16 Dec | four GPUs of the cluster | medians of 5 runs |

The PC's clock ran fast under WSL: its times are 1–5% too long in December and 5–10% in November. Speedups change by less than 1% (slide 74). Only the times of MoE 8x8B (slides 36 and 44) are corrected.

**Averages over traces are total times**, as if all traces ran one after the other, never means of speedups. Hoefler & Belli, whose method we follow, rule out averaging ratios (rule 4: "Avoid summarizing ratios; summarize the costs or rates that the ratios base on instead"). An earlier version of the slides had geometric means: 1.08× instead of 1.09× for simulating with `jit`, 3.6× instead of 4.3× for converting. The total gives large traces more weight, and they gain most from the scan.

Colours in the charts: grey is upstream, navy the new format with main's converter, gold what came later (scan, dictionaries, lazy decoding). On slide 37, navy is `jit` and gold `orc`.

**32. Part 3 title (0:10).**

**33. Every benchmark answers a question (0:40).**
- Don't read the table. Say: "Each benchmark is there because of one question", then pick three rows.
- *Right first:* the correctness check runs before any timing. If a configuration simulates differently from upstream, its speed doesn't count.
- *Decoding alone:* an operation takes about 500 ns to simulate (10^7-operation stencil in 5.08 s), and decoding 40–95 ns of that. Differences between decoders would drown in a whole run, so they get their own benchmark.
- The questions come from the project goals and from Timo (memory, why these traces, other formats).
- *Worst-case memory:* Timo's question. Scale one property and fix the others, so that we know which one memory depends on. The answer differs: largest rank for parsing per rank, whole trace for the scan.
- *Another machine:* a PC with WSL is one machine, and with a warm cache it never shows what the disk costs. Hence the cluster runs (slide 42).
- If asked for the 12 variants (slide 72): main and the branch, each writing the legacy and the new format; parsing once, parsing in each pass, scanning on the CPU, on the GPU and to disk; offsets only; some with 1 and 8 threads.

**34. How we measured (0:35).**
- Point at the table once: everything ran on one PC, the core of it again on a cluster node, and the GPU experiments on five GPUs.
- Three builds from git with identical flags: upstream (76451de), main (our master: new format, all decoders, restructured simulator) and the converter branch (`feature/disk-scan-conversion`: scan, dictionaries).
- 29 traces: 16 generated, each varying one property (Timo asked why each: size, rank count, rank skew between ranks, field entropy, dependency structure), and 13 recorded by ATLAHS. Five ATLAHS AI traces carry 64-bit tags, which upstream truncates silently and our converters reject; we renumber them, keeping the order, which leaves matching unchanged.
- Method after Hoefler & Belli: 5–20 runs until the CI of the median is within ±5% (large traces are capped at 3–8 runs, so their CIs are wider), pinned processes, runs under load dropped.
- Correctness first: 156 of 156 (trace, configuration) pairs simulate exactly like upstream, including the per-operation timeline on traces up to 10^6 operations. Every reading mode writes byte-identical files.

**35. Why these 29 traces (0:35).**
- Two groups, two reasons. Generated: change one property, so a difference has one cause. Recorded: check that the conclusions hold on real programs.
- What each property showed:
  - Size: cost per operation is constant from 10^6 operations; at 5·10^7 the converter moves to disk by itself.
  - Ranks: parsing per rank goes from 17.8 to 11.6 s with 32,768 ranks; the scan takes 2.3–2.5 s either way.
  - Values: dictionaries save 52% with the custom field (a 64-bit communicator hash with 2 values), 22% with 84,000 different sizes.
  - Structure: the scan's memory grows by 27 B per dependency, so the number of dependencies matters.
- AI recordings have 2–32 ranks, so parsing per rank can't use 8 threads. This is where the scan gains most (Llama 9.8×, vLLM 11.9×).
- The highlight: two problems we'd have missed without recorded traces. Tags above 32 bits are truncated by upstream's converter. MMaDA and vLLM contain dependency cycles and never finish, in upstream either, so we only convert them.

**36. Simulation time against upstream (0:50).**
- Left column: upstream's time. The others: our speedup over it. Grey: within 5%.
- The bold row adds up the times of the 17 traces that every version simulated: 41.4 s with upstream, 37.8 s with `jit`. The row below gives the range, so nothing hides in the sum.
- If asked why not the geometric mean: a mean of ratios isn't the ratio of anything you can measure. See the start of part 3.
- Legacy file through our reader: 1.14×. That's the restructured simulator: it decodes a node once instead of three times, reads dependency lists as views into the file and reuses its ready-node buffers.
- New format with `plan`: 1.03× in total, but large recorded traces lose 6–9% (Llama 0.93, MILC 0.94, MoE 0.91): unpacking bits costs more than copying a 39-byte record.
- With the warm JIT: 1.09×, so the new format is faster than upstream.
- MoE 8x8B has its own row: it takes 7.4 minutes, 11 times as long as all the others together, and would decide the sum alone. `jit` wasn't measured on it.
- Dictionaries cost nothing measurable (branch vs main 0.99×; decoding 1.00×).
- The other workloads show the same picture (slide 70).
- Be honest if asked: the new format isn't free with the interpreter; the gain from restructuring pays for it.

**37. When does compiling the decoder pay off? (0:35).**
- Right table: decoding alone. `jit` and `orc` are 1.7× faster than `plan`, but still slower than reading legacy records (57 against 41 ns).
- `jit` with an empty cache starts the system's C compiler: 241 ms. Divided by the saving per operation, it pays off after 6.4 million operations (7.8 million when reading in dependency order).
- `orc` compiles in memory with LLVM: 7 ms to compile and 16 ms to load.
- The plot measures whole simulations: above the dashed line, compiling has paid off. `jit` with an empty cache crosses it at about 8 million operations, `orc` at about 1 million. The model's 6 million is close: it only counts decoding.
- In practice: small traces use `plan` or a cached `jit`, large ones `jit` or `orc`. `orc` needs a build with LLVM, `jit` a C compiler at run time.

**38. 10^8 operations: up to 1.36× faster (0:30).**
- Read the bars top to bottom: grey is upstream, navy our simulator, gold lazy decoding. The new format with `plan` barely differs from upstream; the compiled decoders gain about 10%.
- The big steps come from the restructured simulator (1.22× on the legacy file) and lazy decoding (1.36×), not from the format.
- `jit` with an empty cache is as fast as with a filled one: 241 ms is 0.5% of the run.
- Grey numbers: within 5%. The same code built with and without our timing hooks differs by 5%, because the compiler places it differently, so we don't claim smaller gaps.
- If asked about the number of ranks: with 8 ranks at 10^7 operations, `plan` is 11% slower than upstream; from 512 ranks it is 7–12% faster.

**39. Memory: the converter and the simulator (0:30).**
- Left plot, converter: parsing per rank (navy) grows with threads × largest rank. The scan (gold) grows with the whole trace, 49 B per operation + 27 B per dependency, up to a quarter of the RAM; at 5·10^7 operations it switches to the disk scan by itself and drops to 0.42 GB. On every trace, the disk scan stayed at or below 0.43 GB, at 18% more time.
- The worst cases are on slide 44. If asked: Llama needs 0.97 GB when parsing per rank, 0.50 GB with the scan in memory and 0.19 GB with a 256 MB limit.
- Right plot, simulator: memory follows the file. 39 B per operation upstream, 10 for main, 7 for the branch: 2.8× and 3.5× less, adding up the 16 traces with a million operations or more. Extrapolated to 10^9 operations: 39 GB upstream, 7–8 GB for the branch.

**40. Lazy decoding: memory (0:30).**
- "Non-reclaimable" is anonymous memory: the kernel can't drop it, only swap it out. Clean file pages can simply be read again.
- Upstream decrements counters inside the private mapping, so every page it touches becomes a private copy: 3.9 GB. Main copies less because its file is 3× smaller. Lazy never writes the file; what remains is the counter array, 4 B per operation.
- If someone knows upstream's `--save-mem`: it needs under 1 MB, but writes the counters into the trace file, which can't be used again (slide 73).
- Right table: 8 simulations of the same trace at once. They share the file's pages, so lazy needs 0.32 GB in total against 3.1 GB upstream, and it finishes the most simulations per second.
- If asked why lazy's total memory (2.0 GB) is higher than main's (1.6 GB): the total also counts shared file pages, and lazy keeps its counters next to them.
- On a recorded trace (Llama, on the cluster) lazy decoding is as fast as `plan` without it (slide 42). Not measured: files with dictionaries.

**41. Conversion: the scan is 4.3× faster than upstream (0:40).**
- Plot: 20 traces from small to large; higher is faster. The dashed line is upstream, which has one thread. Gold squares: the scan, filled with 8 threads, hollow with one. Navy dots: main, parsing per rank on 8 threads, below the line on every trace.
- All 20 traces take upstream 84 s and the scan 19 s on 8 threads: 4.3× faster, on the traces with 10 million operations or more 3.4–5.3×. On one thread they are about equally fast (79 s; 0.67–1.26×), although the scan also works out the layout and packs the bits.
- Main was slower than upstream, even with 8 threads: it parses the text again in every pass, and a rank can't be split between threads. The scan is 7× faster than main; the few-rank AI traces gain most (vLLM 11×, Llama 10×).
- Scaling from 1 to 8 threads: 4.1× with the scan, 1.5× when parsing per rank. Parsing once alone is already 3.4× faster than main.
- *Memory:* upstream holds one rank at a time, at most 0.3 GB on these traces; the scan holds the whole trace, up to 1.1 GB. With a memory limit it scans to disk, at 18% more time (slides 72 and 73).
- If asked whether it is fair: upstream's converter ends with `sync()`, which waits for the disk; without it the scan is still 4.2× faster. Upstream writes the legacy format, and on the trace with custom fields it reads a version without them. Its files are identical to our legacy files on all 20 traces.

**42. On the cluster: the same picture, and better from disk (0:35).**
- Say: "We repeated the core of it on a cluster node: another CPU, no WSL, four cores, and the disk." Then the first and the last column.
- Cached, the speedups are 4–7% lower than on the PC for the stencil (1.07× instead of 1.11× with `jit`) and the same within 1% on Llama. The order of the versions is the same.
- From disk, the file's size counts: 142 instead of 464 MB for the stencil. The new format reaches 1.10× with `plan` and 1.19× with `jit`; on Llama, where `plan` loses 7% when cached, it is at 1.04×.
- Conversion: on one thread the scan is as fast as upstream (12.2 against 11.8 s), on four it needs 4.5 s. Parsing per rank stays slower than upstream: 18.8 s.
- Correctness here, too: 10 of 10 pairs identical to upstream.
- If asked why only two traces: one job, one node, and a local disk that was nearly full. The 5·10^7-operation stencil didn't fit, so one planned experiment didn't run: simulating with less memory than the trace needs.

**43. File size: would an existing format do? (0:30).**
- Say: "Two columns matter: does the format know the dependencies, and can a simulator read one operation at a time?" Then the rows Chakra, Parquet and ours.
- *Chakra* is the closest format: also a dependency graph per rank. The published recording of the same run is 2.2 GB (one GPU's file measured, times 16), because it stores PyTorch operators with their metadata. Our schedule written as Chakra is 184 MB, over nine traces 1.7–4.4× larger than our offset encoding. Operation *i* can't be reached without parsing the ones before it.
- *OTF2* is the standard log of HPC tools. It is small, but has no event for a dependency, so this is only part of the content.
- *Parquet* is the fair competitor, and its file is smaller: 38 MB, and 9 MB with zstd. It stores columns, so equal neighbours collapse, while our records have a fixed size. The price: a column can only be read page by page, and LogGOPSim jumps between operations and ranks. So the file must be decoded first: fast (20 ns per operation), but then everything sits in memory, 48 B per operation that the kernel can't reclaim.
- If asked for the consequence: for archiving traces, a columnar file is the better choice; for simulating, records of a fixed size. A reader that decodes a window per rank would be possible; we haven't tried it.
- Dictionaries make the 29 files together 18% smaller than offsets alone, up to 52% on the custom schema, where a 64-bit communicator hash with two values becomes a 1-bit index.
- Why not DUMPI, SimGrid's or BigSim's traces: MPI logs like OTF2, or tied to one simulator (`bench/formats/README.md`). ns-3 has no workload trace format; ATLAHS feeds it GOAL.
- If asked about compression: xz brings our files to 0.2–4.3 B per operation, but then they can't be read in place.

**44. Worst cases: which trace is the hardest? (0:35).**
- Timo's question. Say: "The answer depends on the step, but one recording comes up most: mixture-of-experts training, MoE 8x8B on 64 GPUs." Then the first row and one converter row.
- *Simulation:* about 8 minutes for 11.5 million operations, while the other traces take at most 12 s. We counted why: LogGOPSim puts an operation back into the event queue whenever its CPU or network card is busy. MoE has an operation that waits for 22,656 others, so thousands compete for one CPU: 3.57 billion events for 11.5 million operations. Upstream does the same (7.4 minutes).
- It isn't message matching: replacing the list search with a lookup table gave identical results on 21 traces, but no speedup on the five we timed, MoE included.
- If asked about the numbers: the two simulation times are corrected for WSL's clock, which ran 4.6% fast at that point of the campaign (the raw results say 505 s and 461 s). Other local times on the slides aren't corrected: those of this campaign are 1-5% too long, those of November 5-10%. Comparisons between versions change by less than 1%, because the versions ran in alternation. The cluster isn't affected.
- *Parsing per rank:* few huge ranks. MMaDA and vLLM have 2 ranks, so 2 of 8 threads work and each holds a whole rank. The 25 GB are an extrapolation.
- *Scan:* the rank shape doesn't matter, only the trace's total size. The worst trace lies just below the limit; above it the converter scans from disk. There, one huge rank is worst, as its labels stay in memory (Llama, 223 MB; 0.41 GB on the largest trace).
- If asked about the largest trace, the stencil with 5·10^7 operations: parsing per rank 92.7 s and 1.5 GB, the scan 16.9 s and 0.41 GB.
- If asked for a fix: let waiting operations wait in a list per CPU and network card instead of the event queue. Not tried; the order of events must stay the same.

**45. What the benchmarks show (0:15).** Read the four cards, then the highlight: the one place the format still costs is the interpreter on large AI traces, and only while the file is cached.

## Part 4: GPU experiments (3:20) *(Joshua)*

Prototypes on branch `cuda-experiments`, not merged. Slides 47–50: one RTX 2080 (PCIe 3.0) under WSL2. Slide 51: the student cluster. Backup slides 75 and 76 show experiments 2, 5 and 6 in detail.

**46. Part 4 title (0:10).** Timo asked: can the file be created on the GPU? And can the GPU read it?

**47. Each GPU experiment led to the next (0:35).**
- Tell it as a story; the number is the order. Reading works, but the copy dominates. Timo asked about creating the file: packing takes 0.45–0.53 ns per record, against 48–62 ns on one CPU core. The converter's own GPU scan still lost to 8 threads, so we timed every step, found the passes on the CPU, and moved them.
- Row 5: batches of whole ranks work because a label only names operations of its own rank. 8.1 GB of text on an 8 GB GPU: 11.6 s against 37.9 s for the scan to disk, page cache warm; cold, 24.4 against 41.7 s. 16.2 GB: 58 against 95 s. 300 of 300 checks identical.
- Row 6, be honest: one recorded run replayed for 1,024 latencies in 6–760 ms on most traces, exact at the recorded setting. But far from it the order of events changes, with errors up to 35% on recordings. Three ordinary simulations with straight lines between them are usually better and need no GPU.

**48. Decoding a whole trace on the GPU (0:40).**
- `gpu_decode_bench` decodes every record, one GPU thread each. Like our `jit`, it generates its kernel from the header, here with NVRTC: 22 ms to compile, 2 ms from the cache.
- Table: the kernel takes 7.7 ms for 10^8 records; copying the 1.6 GB file in takes 171 ms. One CPU core needs 5.6–9 s.
- The point: on the GPU, bytes are the bottleneck. The compact file is scanned 2–3.5× faster than the legacy file, although on the CPU the legacy record decodes 2.6× faster. The format's small records pay off once decoding isn't instruction-bound.
- Starting CUDA costs 0.44 s, so a full scan only pays from about 6 million records. LogGOPSim's event loop needs one node at a time, so the simulator stays on the CPU; the GPU fits whole-trace passes like validation and statistics.

**49. Where the GPU scan spends its time (0:40).**
- The converter branch can already scan on the GPU (`--read scan-gpu`). We added timing marks to a copy.
- The kernels are fast: 93–203 ms against 0.5–1.1 s on 8 threads. But starting CUDA (0.41–0.44 s) and copies (0.2–0.5 s) eat the gain, so at 8 threads the GPU scan is slower than the CPU scan.
- Surprise: the biggest copy isn't the text but a round trip of the line ends (the whole array goes to the GPU and comes back for the serial step 5).
- And after the scan, the passes still run on the CPU: 42–49% of the conversion. Hence the next slide.

**50. Every conversion pass on the GPU (0:40).**
- We moved the statistics, dictionary and write passes to the GPU and kept the scan's columns there (CUB sort and unique for the distinct values; the GPU builds the dependency lists and packs the records).
- Bars: `scan-cpu` 2.63 s, `scan-gpu` 2.77 s, everything on the GPU 1.15 s. Table: 1.25–2.3× faster than 8 CPU threads, 6–10× faster than one; CPU threads no longer matter.
- Byte-identical files in all 193 checks, over every encoding, memory limit, custom fields and the disk scan.
- Starting CUDA is now the largest part (31–47%). Limit: text and columns must fit in GPU memory, about 6·10^7 operations on 8 GB.
- If asked: a windowed upload overlapping copy and kernel, as ParPaRaw does, gained nothing measurable.

**51. The same conversions on the student cluster's GPUs (0:35).**
- The same job on four GPU types, with the predictions written down before the runs.
- Table: the fewer CPU cores a job gets, the more the GPU gains, because the GPU conversion takes 1.2–1.5 s on every PCIe GPU while the CPU scan slows down. Speedups are ranges over the stencil, Llama and MoE.
- Predictions: CUDA starts in 0.15–0.27 s on bare Linux (0.40 s on WSL). On the GB10, reading the binary file in place takes 0.9–2.8 ms against 2.6–6.7 ms with a copy. The gain is 2.5–6.2×; we expected nearer to 6–10×. The link decides where the copy runs at the link's speed, from locked memory: 15.2 ms on the 1080 Ti, 23.1 ms on the newer 5060 Ti with half the lanes (stencil). From ordinary memory they are within 10%.
- The GB10 surprise: copying the text took 1.2–2.8 of 1.9–3.9 s, only 0.3 GB/s, although the binary file copies at 60 GB/s. We suspected page faults: the binary file's pages had been read by the CPU before, the text's had not, and the time fits 13–14 µs per 4 KB page.
- The second run confirms it: the CPU maps the pages first, and mapping plus copying takes 25–49 ms. The whole conversion is then 955 ms on the stencil (20 CPU threads: 1,095), 1,070 on MoE (1,013) and 760 on Llama (517), and 4.2–6.5× faster than one CPU thread. On the PCIe GPUs this step doesn't help.

## Part 5: Bug reports (6:55) *(Alexander)*

**52. Part 5 title (0:10).** Explicit fields exposed two htsim bugs; comparing with the original and then an audit found five in LogGOPSim.

**53. Seven bugs, all inherited from upstream (0:30).**
- Status: 1–3 fixed in our fork, 4 measured, 5 prototyped as an option, 6–7 written down but not applied.
- None comes from our changes: upstream, our master and the converter branch give the same numbers, so every benchmark compares like with like.
- The audit is a script (`audit/run_all.sh`, branch `audit/simulator-converter`): 17 hand-written traces, plus a differential test of the converter branch (about 2,900 conversions, no difference). It records today's outputs, so a fix shows up as a reviewed diff.
- If someone remembers an earlier version with eight: the rendezvous bug on the wrong CPU is part of bug 5 now (slide 60).

**54. Bugs 1–2: explicit fields exposed two htsim bugs (0:35).**
- Tag collision: ATLAHS glued five message IDs together as decimal digits, so chunk 1, channel 02, sequence 12345 and chunk 10, channel 21, sequence 2345 both give tag 10212345001 (the diagram). htsim could match a receive with the wrong send, silently. Fix: compare the five fields separately.
- Wrong GPU: upstream used the sender's GPU at both ends, so a message from GPU 0 to GPU 2 arrived at GPU 0. Fix: send from `gpu_id` to the new `peer_gpu_id`, a field the old record had no place for.

**55. Bug 3: the protocol is chosen by the wrong size (0:40).**
- Eager below S: the send is done at once. Rendezvous above: the sender waits for the receive.
- Rank 0 sends 8 B, eager, done. Rank 1 posts a 100,000 B receive after computing; the message is already waiting.
- The original checks the *receive's* size there (`:370`, `elem` is the receive), takes the rendezvous branch, completes rank 0's send a second time and moves its clock to 100,000. Correct: 1,700. The counter decrement has no check, so it underflows silently.
- It contradicts itself: the sender (`:328`) and the receive-first path (`:447`) decide by the message size. Fix: `matched_elem.size`; regression test in `tests/integration/test_simulation_equivalence.py`.
- Real traces: Schedgen gives a recorded receive the posted buffer's size, and MPI allows it to be larger than the message.

The next ten slides are the audit's four bugs, each with its fix; between bug 5 and its fix come one slide on when an operation ends and one on rendezvous. About 35 s per bug slide and 20 s per fix slide.

**56. Bug 4: the order of ready operations is left to chance (0:35).**
- Rank 0 has 15 sends and 15 receives, all ready at time 0. Each batch of ready operations is sorted with `gnp_op_comp_func`, which compares only the type.
- `std::sort` is not stable. libstdc++ uses insertion sort up to 16 elements, which keeps the order by accident; above, introsort: the sends go to ranks 2, 1, 15, 14, …, 3. Rank 0: 103,350 instead of 99,654. A control trace with 16 ready operations gives the same result with both sorts; libc++ (macOS) gives yet another.
- The deadlock: in Schedgen's `allreduce_ring` and `allreduce_recdoub` every receive is ready at the start, with the same source and tag. Posted out of order, an early message matches a late receive, and the ring stops. We first thought the workloads were broken.

**57. Fix 4: `std::stable_sort` (0:20).**
- At `:227` (roots at startup) and `:525` (each released batch). Same-type operations keep the order they became ready in.
- Measured: a build with only this change completes every Schedgen size we tried (table). Results change only where more than 16 operations become ready together, and those were arbitrary before.

**58. Bug 5: a dependent on another CPU starts too early (0:35).**
- A calc is marked done when it starts (`:286–287`), an eager send when issued (`:333`). Its dependents are scheduled at their own CPU's clock (`:541–549`).
- On the same CPU that clock is already past the prerequisite's end, which hides the bug. On another CPU it can be 0: `b` runs 0–100 while `a` runs until 5,000. Reported 5,000, correct 5,100.
- Schedgen patterns use only CPU 0 and NIC 0. ATLAHS traces use many `cpu` values per rank, so their absolute times are affected.

**59. An operation ends when its CPU is free (0:40).**
- Fixing bug 5 needs an end time for every operation type. The rule: an operation ends when its own CPU is free again. That is exactly where a dependent on the *same* CPU starts today, so every single-CPU result, including all Schedgen workloads, stays the same.
- Both traces: `l2: calc 100 cpu 1` depends on an operation on CPU 0. Today `l2` runs at 0–100 in both, before the operation it depends on has done its work.
- Eager send, 1,001 B: the CPU only pays o, so it ends at 1,500. The bytes leave on the NIC, which has its own clock (`:309–310`); a dependent *send* waits for the NIC anyway (`:545`). The send doesn't wait for the receiver: in eager, nothing comes back.
- Receive: the first byte arrives at 4,000 (o + L), then the receiver's CPU pays o + (s−1)G (`:431`), so all bytes are copied at 11,500.
- Tables: host time is the latest clock over the host's CPUs. Today `l2` hides behind CPU 0; with the fix the host gets exactly 100 later (1,600 and 11,600). "Wanted" is measured: the same traces with `l2` on CPU 0. Times in ns, default parameters; upstream and our master agree.

**60. How to handle rendezvous (0:40).**
- What a rendezvous is: above S, the receiver shouldn't have to buffer a large message nobody waits for yet. So only a small request goes first; the data moves once the receive is posted (here at 50,000).
- Today, at the match, the simulator raises the sender's clock to the match time (`:389–390`). Upstream's own comment there says why: dependents start at their CPU's clock, so this is their workaround for bug 5. It also raised the receiver's CPU index instead of the sender's, which made `l2` on CPU 1 start too early. With fix 5 the match time is passed on to the dependents, so the raise and its wrong index don't matter any more.
- Upstream knew about both problems. Their comment at the match (`:379–388`, the same at `:455–464`) has two TODOs:
  - *"uh, this is ugly ... we actually need to set the time of the remote freed elements to elem.time now :-/ however, there is no simple way to do this :-("*: the freed send's dependents can't be given the match time, so they raise the sender's clock instead. That is bug 5, and fix 5 does exactly what they asked for: the end time is passed on with `MarkNodeAsDone`.
  - *"do we need to add some latency for the ACK to travel??? -- this can \*not\* be added here safely!"*: that is the +L row. It can't go at the match, because raising the clock to match + L there would block the sender's CPU for L. We add it as its own confirmation event at match + L instead (prototype: `--rndv-ack L`).
  - So both TODOs are what we're fixing now: the first with fix 5, the second as the opt-in +L.
- Simplified: the sender learns of the match instantly, as if the confirmation took no time. The table: with fix 5, `l2` starts at the match (50,000; host 0 at 50,100). Modelling the confirmation's latency moves it to 52,500 (52,600). All three rows are measured: today on master, the other two with the fix 5 prototype (`--end-times`, and `--end-times --rndv-ack L`).
- This treats the send as done at the match: the data is assumed to be buffered or copied on the side, still in flight but blocking nothing. If asked about the alternative: the send ends only once the data is injected, at the match + o + (s−1)G = 651,494.
- If asked how the +L works in detail: at the match, a confirmation event for the sender goes into the queue at match + L; when it comes up, the send is marked done. At that point match + L is the current time, so touching the sender's clock is safe. The UQ path then needs the sender's `proc` and `nic` in `ruqelem_t`.
- Also if asked: the receiver is charged for the data when the request arrives, not after the match (`:427`, `:431`). That is a model question of its own.

**61. Fix 5: pass the end time on, keep the latest per operation (0:20).**
- Each handler knows when its operation ends (the last two slides): a calc at `:281`, an eager send at `:309`, a receive once copied (`:431`), a rendezvous send at the match. `MarkNodeAsDone` passes that time to the dependents, and the release loop starts them at the later of it and their CPU's clock.
- What a handler can't know is when the *other* prerequisites ended. Two prerequisites, one ending at 5,000 on CPU 0 and one at 3,000 on CPU 1: the second releases the operation but knows nothing of the 5,000. So every operation keeps the latest end so far, one `max` per dependency, in an array next to its counter: 8 B per operation, only with the option on.
- Lazy decoding (slide 31) is the same idea: per-operation state in an array in memory instead of the mapped file. Its counters take 4 B per operation; the end time would sit next to them, in the same loop.
- Prototyped on the local branch `prototype/fix5-end-times`, as `--end-times` (and `--rndv-ack L` for the +L row). Without the options, results are identical to master on 30 traces, including large Schedgen ones; with them, the times on slides 59–60. On one CPU nothing changes.
- If asked why not one end time per finished event (the earlier sketch): with prerequisites on different CPUs, the one that releases an operation last doesn't have to be the one that ends latest.
- If asked about `irequires`: those dependents are released at the start, so they get the start time.
- If asked about a completion event per operation: also possible, but it roughly doubles the events, and for calcs, sends and receives the end is already known when they start.

**62. Bug 6: operations in a cycle never run, silently (0:35).**
- `a` and `b` wait for each other, so their counters never reach 0. `c` runs, and the run ends when the event queue is empty.
- The final check (`:579–600`) only looks at the message queues. Output: `Host 0: 5000`, no warning.
- It happens: two of the 13 published ATLAHS traces (vLLM, MMaDA) contain such cycles, so no simulator can finish them; LogGOPSim stops with exit status 0.

**63. Fix 6 (0:20).** Count in `MarkNodeAsDone` and compare with `GetNumNodes()` at the end. Exact, because each operation is marked done exactly once (calc `:287`, eager send `:333`, rendezvous send `:376`/`:453`, receive `:398`/`:474`). A converter could also reject cycles: a topological check is linear.

**64. Bug 7: times wrap around (0:35).**
- Sizes and times are `uint64_t`. For 0 bytes, `size − 1` wraps to 2^64 − 1; times G = 6 that is −6. The message arrives at 4,000 and costs 4,000 + 1,500 − 6 = 5,494, earlier than a 1-byte message (5,500).
- Schedgen writes 0-byte messages unless given `--datasize`: small per message, but systematic.
- Second trace: 18,446,744,073,709,551,000 is 616 below 2^64; adding 1,000 wraps to 384.
- If asked why the wraparound doesn't give a huge time: unsigned arithmetic works modulo 2^64, and the huge value is added to a time right away, which wraps a second time. At `:431`: (2^64 − 1)·6 = 2^64 − 6; `std::max` with (2^64 − 1)·O = 0 picks it; 4,000 + 1,500 + (2^64 − 6) = 2^64 + 5,494, which wraps to 5,494. In effect the simulator computes 5,500 − 6. The send side works the same way (`nextgs` = time + g − 6 at `:310`). Overflows therefore produce times that are slightly or absurdly too *small*, never visibly huge, which is why nothing in the output looks broken.

**65. Fix 7 (0:20).** `rest = max(size, 1) − 1` at the four places that charge bytes (`:309–310`, `:431–432`). Reject a calc whose end doesn't fit: a trace that large is a mistake, so an error is better than a result.
- If asked why 0 bytes should cost the same as 1 byte: in LogGP, o, g and L are paid once per message, and L already covers the first byte; G is only charged for the bytes after the first, (s − 1)·G. A 1-byte message has none, and neither does a 0-byte one, so both cost o + L + o. In MPI, a message without data still sends a header (source, tag, communicator) that the receiver has to match, so it isn't free either.

## Wrap-up (0:50)

**66. Conclusion (0:35).** One sentence per goal, then the highlight.

**67. Who did what (0:15).** Read the columns briefly. "Coordination" covers organizing the team and the presentation; the OpenMP passes were the first parallel converter, later replaced by the scan.

**68. Questions.** Likely questions:
- *Why is the new format slower than upstream with the interpreter on AI traces?* Unpacking bits costs instructions; the legacy record is a plain copy. The JIT recovers it (1.09× in total).
- *Which decoder should be the default?* Short runs `plan` or a cached `jit`; long runs `jit`. With an empty cache, `jit` pays off from 8 million operations, `orc` from about 1 million (slide 37).
- *Do the bugs change your benchmark numbers?* No: every build runs the same event loop, so the comparisons hold. The absolute simulated times of multi-CPU AI traces are affected (bug 5).
- *Why not just fix bugs 5–7?* 6 and 7 are small and local. 5 changes the predictions of every multi-CPU trace, and rendezvous needs a modelling choice (slide 60). Fix 4 has been run, fix 5 as an opt-in prototype (slide 61).
- *What's next?* Simulating with less memory than the trace needs: the cluster job is written, but the node's disk was too full for the trace. `auto` encoding should compare padded record sizes: on the 5·10^7 stencil it chose dictionaries that saved 2 bits but not a byte, adding 4.1 MB of header.
- *Why WSL and not bare metal?* It was the machine we had for days at a time. The core of the CPU campaign (slide 42) and the GPU conversions (slide 51) were repeated on bare Linux; the CPU speedups are within 7%.
- *Did you benchmark …?* Slide 69 lists every experiment with its slide.
- *Why isn't the GPU conversion the default?* It needs a CUDA GPU, the trace must fit into its memory, and below about 1.5 million operations starting CUDA alone takes longer than converting on 8 CPU threads.
- *Why isn't lazy decoding the default?* It could be; it's opt-in so the default doesn't change.

## Backup (69–76): only for questions

**69. Everything we ran, and where to find it.** The map of the whole suite. Use it for "did you measure …?" and jump to the slide.

**70. Simulation: other workloads and fields.** The generated workloads that slide 36 leaves out, from the November study. alltoall gains nothing with any version: nearly all its events are retries because the CPU or the network card is busy, which is independent of the format.

**71. Decoding alone: order, fields, cold cache.**
- Random order costs every reader the most: each record is a cache miss. LogGOPSim reads in dependency order, which costs no more than file order.
- From disk, `jit` takes 60 ns per operation against 103 for upstream's reader, because the file is smaller.
- A simulator that doesn't ask for the custom fields doesn't pay for them.

**72. Conversion: every variant we measured.**
- The column adds up the conversion times of all 20 traces. Read two steps: parsing once instead of in every pass (145 to 43 s), then the scan (20 s).
- For one encoding, all variants write byte-identical files.
- The scan to disk is the one to use when memory is short: 223 MB at most, and still 24 s.
- The scan on the GPU here is the branch's own, with the passes on the CPU (slide 49). Offsets only is faster because it skips the dictionary pass.

**73. Memory limits, and upstream's `--save-mem`.**
- On the cluster, the job's limit of 1 GiB was enforced by the system. Every converter finished Llama within it.
- On the 5·10^7 stencil, the smaller limit is faster: it also makes the converter give up dictionaries that save nothing on this trace, which saves a pass.
- Open: simulating with less memory than the trace needs. Upstream should suffer most, since its private copies can only be swapped out.

**74. Can the numbers be trusted?** One row per threat. The most useful one: WSL's clock runs fast, so our seconds on the PC are too long, but the versions ran in alternation, so the speedups hold. The cluster has no such problem, and its speedups are within 7% of the PC's.

**75. GPU: creating the file, and traces beyond its memory.** Timo's question in numbers: 53 ms on the GPU for 10^8 operations against 5.7 s on one core. On the right, text that doesn't fit into the GPU's 8 GB.

**76. GPU: one run replayed for 1,024 latencies.** An honest negative result. The replay is exact at the recorded latency, but the order of messages changes far from it. Three simulations and straight lines between them are more accurate on almost every trace and need no GPU.

## Sources

- Benchmarks (part 3): `bench/results/dsc/README.md` and `tables.md` on branch `cuda-experiments` (campaign `20261213-132514`); slide 41: `bench/results/dsc/upstream-convert.md`. Slides 37, 38, 40, 70, 71 and the right half of 73: campaigns `20261117-005653` and `20261117-090628`, tables in `bench/results/tables/`. Slide 42 and the cluster half of 73: campaign `20261216-140240` on the student cluster.
- GPU (part 4): `bench/gpu/README.md`, `bench/gpu/latency_sweep/README.md`, `bench/results/gpu/` and, for the cluster, `bench/results/gpu-compare/` on `cuda-experiments`.
- Why each trace (slide 35): `bench/results/dsc/why-these-traces.md` and `traces.md` on `cuda-experiments`.
- Bugs 4–7: `audit/report.pdf` on `audit/simulator-converter` (there numbered 1–5; its rendezvous bug is part of bug 5 here).
- Bugs 1–2 slide: as in `af3dacc`. Slides 59–60: traces run on the audit's upstream and master builds, 16 Dec 2026; the fix 5 values with the prototype on `prototype/fix5-end-times`.
- Format and decoding slides 4–10: unchanged from Mykhaylo's `report/presentation.tex` at `8173cac`.
- Conversion and bug slides 11–25, 56–58 and 62–65: from `report/presentation.tex` on `slides/simulator-bugs`; bugs 7 and 8 there are bugs 6 and 7 here.

## Building the PDF

From `report/`:

```sh
mkdir -p build
pdflatex -interaction=nonstopmode -output-directory=build final-presentation.tex
pdflatex -interaction=nonstopmode -output-directory=build final-presentation.tex
cp build/final-presentation.pdf final-presentation.pdf
```

The slides use the diagrams in `diagrams/`. The charts of parts 3 and 4 are drawn in the `.tex` itself (pgfplots), with their numbers next to them; the images in `figures/benchmarks/` belong to the older presentations.

Slide numbers inside the slides come from `\slidelabel` and `\ref`, so they follow when slides move; the numbers in these notes don't.
