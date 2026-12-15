# Presenter notes: `final-presentation.tex`

The final talk about the whole project: **30 minutes**, slides 1–63. Slides 64–70 are backup for questions. Slide numbers match `final-presentation.pdf`.

**The thread through the talk:** LogGOPSim's trace format was closed and wasteful. We made it describe itself, then made sure nothing got slower: converting, reading and simulating. Along the way, explicit fields, our tests and an audit turned up eight bugs.

## Timing

| Part | Slides | Time | Ends at | Suggested speaker |
|---|---|---|---|---|
| Title, motivation | 1–6 | 2:40 | 2:40 | Mykhaylo |
| Format & decoding: the format, the decoders | 7–13 | 3:35 | 6:15 | Mykhaylo (7–10), Samuel (11–13) |
| Format & decoding: parallel conversion | 14–28 | 6:40 | 12:55 | Mykhaylo (or Alexander for 14–16) |
| Simulator changes | 29–33 | 2:15 | 15:10 | Mykhaylo (29–32), Alexander (33) |
| Benchmarks | 34–40 | 3:40 | 18:50 | Joshua |
| GPU experiments | 41–45 | 2:35 | 21:25 | Joshua |
| Bug reports | 46–59 | 6:20 | 27:45 | Alexander |
| Conclusion, outlook, team | 60–63 | 1:05 | 28:50 | anyone |

About 1:10 of buffer. The pace is brisk: about 30 s per slide. The speaker column follows "Who did what" (slide 62); change it as you like.

**If you run long**, skip in this order:
1. Slides 22 and 24 (steps 4 and 6): say "one thread per line classifies it; one thread per operation reads it into the columns" on slide 23. Saves 20 s.
2. Slide 45 (cluster GPUs): mention it on the outlook slide. Saves 25 s.
3. Slide 39 (file size): give the numbers on slide 9. Saves 30 s.
4. Slide 48 (htsim bugs): name them from the overview table on slide 47. Saves 25 s.
5. The fix slides of bugs 7 and 8 (57, 59): one sentence each on the bug slide. Saves 40 s.

Numbers are in ns of simulated time unless said otherwise. Default LogGOPS parameters: L = 2,500, o = 1,500, g = 1,000, G = 6, O = 0, S = 65,535. Line numbers refer to `src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp`.

---

## Part 1: Motivation (2:40)

**1. Title (0:15).** Names, supervisor. One sentence: "We made LogGOPSim's trace format describe itself, then made every stage that touches it faster."

**2. Part 1 title (0:10).** Point at the roadmap: six parts, in this order.

**3. LogGOPSim in one slide (0:45).**
- LogGOPSim predicts how long an MPI program runs. Input: a GOAL schedule, per rank a dependency graph of sends, receives and computations. Output: the finishing time of every rank.
- `txt2bin` parses the text and writes the binary in one pass, one rank at a time. Every simulation then maps the binary.
- The reader lives inside the simulator (`Parser.hpp`) and hard-codes the byte offsets.
- ATLAHS uses the same files to replay recorded AI training in htsim. That's where the format hurts most.

**4. The problem: a fixed 39-byte record (0:40).**
- 39 bytes per node, whatever the values; most traces need 2–4.
- Closed: no place for extra information, such as the GPU a message belongs to.
- Hard-wired: every simulator needs its own copy of the offsets.

**5. In practice: information hidden in other fields (0:30).**
- ATLAHS glues five message IDs into the tag as decimal digits, and puts stream and GPU into `cpu` and `nic`.
- Nothing in the file says so. A wrong guess gives wrong results without an error. It did go wrong: bugs 1 and 2 in part 6.

**6. Project goals (0:20).** The four goals of the description, and where each is answered. "Beyond the brief" follows from the wish that the format should "ideally improve rather than degrade performance".

## Part 2: Format & decoding (10:15)

**7. Part 2 title (0:10).** First what the file looks like and how it is read, then how it is written fast.

**8. The header describes every field (0:40).**
- Per field: kind (standard or custom), type, width in bits, wildcard, position, base, encoding, and the dictionary if any.
- Records still have a fixed size within a file, so node *i* is at a known offset, as in the legacy format.
- A new magic number tells the formats apart; legacy files go through the same reader.

**9. Each field gets only the bits it needs (0:40).**
- Offset: base in the header, value − base in the record. A constant field takes 0 bits.
- Dictionary: for few values far apart (1 and 1,000,000: 20 bits with offsets, 1 bit as a dictionary index).
- `auto` decides per field, estimating distinct values with HyperLogLog in 4 KiB per field.

**10. Custom fields, declared in one file (0:30).**
- A name and a type in `txt2bin.toml`; no code change. Range, width and encoding are inferred as for standard fields.
- Before/after: the tag no longer encodes anything.
- Fields that are only compared can be renumbered to 0, 1, 2, …; only the configuration file can ask for it, since only the simulator knows that equality is enough.
- With all eight ATLAHS fields, the Llama trace is still 63% smaller than the legacy file.

**11. Flexibility has a cost at read time (0:25).** *(Samuel)*
- With the first, generic decoder, decoding was 40–47% of the simulation time: every field of every node went through metadata lookups, a `std::variant` and a function call.
- alltoall: 2%, because message matching dominates. That's goal 3.

**12. Build the decoder once, run it for every node (0:30).**
- Once per file: header + the simulator's bindings → a decode plan, one step per bound field.
- Per node: a runner applies the plan. A differential test checks every runner against the exact decoder on 300 random layouts.

**13. Compiled runners hard-code the layout (0:40).**
- Generated C: every position and mask is a literal, so a few shifts and masks per field.
- `plan` interprets; `jit` compiles with `cc` and caches (240–340 ms the first time); `orc` compiles in memory with LLVM (+9 ms per start).
- Only numbers from the header go into the code, so a trace can't inject code.
- Highlight: in the new campaign, `jit` decodes 47–56 ns per record, `plan` 81–96, the legacy record 37–39.

### Parallel conversion (slides 14–28, the same slides as on `slides/simulator-bugs`)

**14. Why conversion reads the input several times (0:25).**
- Records already written can't be widened: tags 0–7 fit in 3 bits until a later rank uses tag 1000. So the layout comes first, and conversion reads every rank several times.
- Our first converter, parsing in every pass, was 2.5× slower than the original. Each pass is a loop over independent ranks, so it can run in parallel.

**15. Different ways to read the input (0:35).**
- Every pass needs every rank; how it gets them is the reading mode: parse in every pass, parse once into a temporary file, or scan once into columns, in memory or on disk.
- The default chooses and falls back only when it must: to disk if the columns would exceed `--memory-limit`, to parsing once if the scan can't read the input, to parsing in every pass if the temporary file can't be written.
- All produce byte-identical output.

**16. Old approach: parse in each pass, one rank per thread (0:20).**
- Llama, parsing in every pass: each thread gets a rank, so its four ranks keep 4 of 12 cores busy, pass after pass.

**17. Ideally: tasks of similar size (0:30).**
- Large ranks cut into several tasks, small ones grouped; threads take the next task from one atomic counter, so they start in rank order. Whole ranks fail for Llama (4 ranks) and sparse traces with 65,536 tiny ranks alike.
- A rank is written once its last task is done, in rank order; the thread that completes the next rank writes it, so nobody waits.
- But the text can't be cut like this.

**18. What keeps us from cutting inside a rank? (0:35).**
- We want a second thread to start at node 3 of rank 0.
- The node count, to plan the cuts, is only known at the rank's end.
- Where node 3 starts: lines differ in length, so everything before must be read.
- Node 3's dependency names `l3`, defined before the cut, so the thread can't tell which node it is.
- So the ranks must first become a structure we can index: node counts up front, every node findable, dependencies as node indices.

**19. Approach 1: parsing once into a temporary file (0:35).**
- Threads parse whole ranks in parallel, encode them into their own buffers (offset-encoded over each rank's own ranges), and append full buffers to the temporary file; a table notes where each rank landed.
- Later passes read the ranks in place through a mapping instead of parsing again (0.4 and 0.2 s instead of about 2 s each), and cut them into tasks.
- Parsing stays because it reads all of GOAL and reports errors exactly; the scan only reads the common one-statement-per-line form.

**20. Approach 2: scanning the text into columns (0:25).**
- With the temporary file the later passes are quick, but building it is slow (2.1 s for Llama), because parsing goes rank by rank.
- The scan parallelizes even this pass, split by line instead of by rank (0.39 s). Green steps run one thread per item, on CPU threads or the GPU.
- The next slides follow one example: rank 0 sends 8 bytes to rank 1, then computes after the send.

**21. Steps 1–3: find where each line ends (0:35).**
- Each thread takes a chunk of text.
- Step 1 counts each chunk's line ends: a chunk can't know yet where in the array they belong.
- Step 2, a serial prefix sum over the counts, gives each chunk its first line number.
- Step 3 reads each chunk again and writes every line end's offset into one array, from that first line on. No two threads write the same entry.

**22. Step 4: what each line holds (0:10).** Every line's start and end are now known; one thread per line classifies it by its first words.

**23. Step 5: find which rank each line belongs to (0:25).**
- A line's rank depends on the `rank` lines before it, so one thread walks the kinds in order and checks the structure.
- It collects each operation's and dependency's line and rank, and each rank's first operation. It reads one byte per line: 13 million lines of Llama in 28 ms.

**24. Step 6: collect all operations (0:10).** One thread per operation reads its line into one column per field.

**25. Step 7: map labels to operations (0:35).**
- Step 8 resolves all dependencies at once, but labels repeat across ranks, so a hash table maps (rank, label) to the operation. Slots are claimed with compare-and-swap; on a collision the losing thread tries the next slot.
- The key isn't stored: a lookup compares the slot's operation's rank and label and moves on if they don't match. An empty slot means an undefined label, a key found twice a duplicate; either way the input is parsed instead.

**26. Step 8: turn labels into node indices (0:25).** One thread per dependency looks up both labels. Operations are numbered across the trace, but the file stores a node's position within its rank, so subtract the rank's first operation.

**27. Next steps (0:20).** The same passes as before (statistics, dictionaries, writing), but each reads the columns instead of parsing, and cuts ranks into tasks on all cores. Only merging statistics, choosing the layout and appending ranks in order stay serial.

**28. When the columns don't fit: scan to disk (0:35).**
- Problem: the columns, line ends and label table of the whole trace are in memory at once, about the size of the text (0.86 GB for Llama).
- Solution: scan 16 MiB windows, append their columns to temporary files, and let the passes read them back. Only the current window and the labels of ranks still open stay in memory.
- Trade-off: 0.19 instead of 0.86 GB for Llama; across all traces 14% slower (slide 37).

## Part 3: Simulator changes (2:15)

**29. Part 3 title (0:10).**

**30. One reader for every simulator (0:30).**
- Answers "hard-wired". Each simulator declares its node struct and an adapter with bindings. LogGOPSim binds six standard fields; ATLAHS binds more of the same file, including its eight custom fields.
- Both share one `TraceReader`, which detects the format by its magic number. No format code in either scheduler.

**31. Validation before the first node (0:30).** *(Goal 2)*
- When the adapter is created, its bindings are checked against the header: missing fields, wrong types, values that don't fit.
- The check uses the decoded range: 1000–1003 fits in 2 stored bits, but not in a `uint8_t`. Copying would silently give 234.
- ATLAHS on a trace without `gpu_id` refuses to start instead of guessing.

**32. LogGOPSim, restructured as the first adapter (0:30).**
- The original decoded a full node, copying both dependency lists into `std::vector`s, three times: when the node became ready, started and finished. Ours decodes once; start and finish read only the list they need, as a view into the file. Ready-node buffers are reused.
- New campaign: on the same legacy file, 1.19× faster than upstream (geometric mean over 17 traces, up to 1.33×), identical results.
- If asked: the attribution to these changes comes from the code and replay benchmarks, not a full profile.

**33. Lazy decoding: never write the trace (0:35).** *(Alexander)*
- Before: counters are decremented inside the private mapping, so every page written gets copied.
- Lazy: counters in a 4 B-per-node array, ready nodes as indices, each node decoded once when it runs. "Remaining + 1" makes 0 mean "not read yet", so no startup pass.
- Opt-in, both formats, identical event log. The new campaign didn't measure it; the earlier study (November, backup slide 69) found 10× less non-reclaimable memory at 10^8 nodes.

## Part 4: Benchmarks (3:40) *(Joshua)*

All numbers in this part come from the campaign of 13 Dec 2026 (branch `cuda-experiments`, `bench/results/dsc/`). It replaces the November study, which is only in the backup.

**34. Part 4 title (0:10).**

**35. How we measured (0:35).**
- Three builds from git with identical flags: upstream (76451de), main (our master: new format, all decoders, restructured simulator) and the converter branch (`feature/disk-scan-conversion`: scan, dictionaries).
- 29 traces: 16 generated, each varying one property (Timo's note: why each trace, backup slide 65), and 13 recorded by ATLAHS. Five ATLAHS AI traces carry 64-bit tags, which upstream truncates silently and our converters reject; we renumber them, keeping the order, which leaves matching unchanged.
- Method after Hoefler & Belli: 5–20 runs until the CI of the median is within ±5% (large traces are capped at 3–8 runs, so their CIs are wider), pinned processes, runs under load dropped.
- Correctness first: 156 of 156 (trace, configuration) pairs simulate exactly like upstream, including the per-operation timeline on traces up to 10^6 operations. Every reading mode writes byte-identical files.

**36. Simulation time against upstream (0:50).**
- Left column: upstream's time. The others: our speedup over it. Grey: within 5%.
- Legacy file through our reader: 1.19×. That's the restructured simulator (slide 32).
- New format with `plan`: 0.99× overall, but the large AI traces lose 6–9% (Llama 0.93, MILC 0.94, MoE 0.91): unpacking bits costs more than copying a 39-byte record.
- With the warm JIT: 1.08×, so the new format is faster than upstream.
- Dictionaries cost nothing measurable (branch vs main 0.99×; decoding 1.00×).
- Be honest if asked: the new format isn't free with the interpreter; the gain from restructuring pays for it.

**37. Memory: the converter and the simulator (0:40).**
- Left plot, converter: parsing per rank (blue, yellow) grows with threads × largest rank. The scan (red) grows with the whole trace, 49 B per operation + 27 B per dependency, up to a quarter of the RAM; at 5·10^7 operations it switches to the disk scan by itself and drops to 0.41 GB. On every trace, the disk scan stayed at or below 0.43 GB, at 14% more time.
- Worst cases (Timo's question): parsing per rank, few huge ranks (vLLM: 542 MB for 2.3M operations; a single rank of 10^8 operations would need about 25 GB). The scan in memory, a trace just below the limit. The disk scan, one huge rank, whose labels stay in memory. Table: backup slide 66.
- Right plot, simulator: memory follows the file. 39 B per operation upstream, 10 for main, 7 for the branch: 2.9× and 3.9× less (geometric mean over 16 traces). Extrapolated to 10^9 operations: 39 GB upstream, 7–8 GB for the branch.

**38. Conversion: the scan is 6× faster (0:40).**
- Plot: 20 traces ordered by size. Blue (main, parsing per rank) against red (the scan, now the default).
- 6.1× on 8 threads, 2.5× on one. The few-rank AI traces gain most: vLLM (2 ranks) 6.7 → 0.56 s, Llama 12.7 → 1.29 s.
- Scaling from 1 to 8 threads: 1.48× when parsing per rank, 3.54× with the scan, the same for 2 ranks as for 32,768.
- Parsing once alone is already 3.1× faster than main. Green (scan on the GPU) is the next part.

**39. File size (0:30).**
- 8–18 bytes per operation in the new format, against 43–47 in the legacy file (both including dependency lists).
- Dictionaries make files 22% smaller than offsets alone; up to 52% on the custom schema, where a 64-bit communicator hash with two values becomes a 1-bit index.
- Chakra: the same Llama recording is 2.2 GB, because it stores PyTorch operators with their metadata; even the same GOAL schedule written as Chakra is 1.7–4.4× larger, and node *i* can't be read without parsing the nodes before it.
- If asked about compression: xz brings every format to 0.2–4.3 B per operation, and dictionary indices compress slightly worse. The packed formats keep random access.

**40. What the benchmarks show (0:15).** Read the four cards, then the highlight: the one place the format still costs is the interpreter on large AI traces.

## Part 5: GPU experiments (2:35) *(Joshua)*

Prototypes on branch `cuda-experiments`, all on one RTX 2080 (PCIe 3.0) under WSL2. Not merged.

**41. Part 5 title (0:10).** Timo asked: can the file be created on the GPU? And can the GPU read it?

**42. Decoding a whole trace on the GPU (0:40).**
- `gpu_decode_bench` decodes every record, one GPU thread each. Like our `jit`, it generates its kernel from the header, here with NVRTC: 22 ms to compile, 2 ms from the cache.
- Table: the kernel takes 7.7 ms for 10^8 records; copying the 1.6 GB file in takes 171 ms. One CPU core needs 5.6–9 s.
- The point: on the GPU, bytes are the bottleneck. The compact file is scanned 2–3.5× faster than the legacy file, although on the CPU the legacy record decodes 2.6× faster (backup slide 67). The format's small records pay off once decoding isn't instruction-bound.
- Starting CUDA costs 0.44 s, so a full scan only pays from about 6 million records. LogGOPSim's event loop needs one node at a time, so the simulator stays on the CPU; the GPU fits whole-trace passes like validation and statistics.

**43. Where the GPU scan spends its time (0:40).**
- The converter branch can already scan on the GPU (`--read scan-gpu`). We added timing marks to a copy.
- The kernels are fast: 93–203 ms against 0.5–1.1 s on 8 threads. But starting CUDA (0.41–0.44 s) and copies (0.2–0.5 s) eat the gain, so at 8 threads the GPU scan is slower than the CPU scan.
- Surprise: the biggest copy isn't the text but a round trip of the line ends (the whole array goes to the GPU and comes back for the serial step 5).
- And after the scan, the passes still run on the CPU: 42–49% of the conversion. Hence the next slide.

**44. Every conversion pass on the GPU (0:40).**
- We moved the statistics, dictionary and write passes to the GPU and kept the scan's columns there (CUB sort and unique for the distinct values; the GPU builds the dependency lists and packs the records).
- Bars: `scan-cpu` 2.63 s, `scan-gpu` 2.77 s, everything on the GPU 1.15 s. Table: 1.25–2.3× faster than 8 CPU threads, 6–10× faster than one; CPU threads no longer matter.
- Byte-identical files in all 193 checks, over every encoding, memory limit, custom fields and the disk scan.
- Starting CUDA is now the largest part (31–47%). Limit: text and columns must fit in GPU memory, about 6·10^7 operations on 8 GB.
- If asked: a windowed upload overlapping copy and kernel, as ParPaRaw does, gained nothing measurable.

**45. Prepared: the student cluster's four GPUs (0:25).**
- One job script per GPU type, tested end to end locally; not yet run on the cluster.
- State the predictions so the results can confirm or refute them: the link decides, not the GPU (the 5060 Ti has only 8 PCIe lanes); with few CPU cores per job the GPU gains more; CUDA starts faster on bare Linux; on the GB10, which shares memory between CPU and GPU, reading directly beats copying.

## Part 6: Bug reports (6:20) *(Alexander)*

**46. Part 6 title (0:10).** Explicit fields exposed two htsim bugs; comparing with the original and then an audit found six in LogGOPSim.

**47. Eight bugs, all inherited from upstream (0:30).**
- Status: 1–3 fixed in our fork, 4 measured, 5–8 written down but not applied.
- None comes from our changes: upstream, our master and the converter branch give the same numbers, so every benchmark compares like with like.
- The audit is a script (`audit/run_all.sh`, branch `audit/simulator-converter`): 17 hand-written traces, plus a differential test of the converter branch (about 2,900 conversions, no difference). It records today's outputs, so a fix shows up as a reviewed diff.

**48. Bugs 1–2: htsim (0:25).**
- Tag collision: sequence 12345 and chunk 10, glued together as digits, give the same tag, so htsim could match the wrong send. Now the five fields are compared separately.
- Wrong GPU: upstream used the sender's GPU at both ends. The new `peer_gpu_id` field had no place in the old record.

**49. Bug 3: the protocol is chosen by the wrong size (0:40).**
- Eager below S: the send is done at once. Rendezvous above: the sender waits for the receive.
- Rank 0 sends 8 B, eager, done. Rank 1 posts a 100,000 B receive after computing; the message is already waiting.
- The original checks the *receive's* size there (`:370`, `elem` is the receive), takes the rendezvous branch, completes rank 0's send a second time and moves its clock to 100,000. Correct: 1,700. The counter decrement has no check, so it underflows silently.
- It contradicts itself: the sender (`:328`) and the receive-first path (`:447`) decide by the message size. Fix: `matched_elem.size`; regression test in `tests/integration/test_simulation_equivalence.py`.
- Real traces: Schedgen gives a recorded receive the posted buffer's size, and MPI allows it to be larger than the message.

The next ten slides are the audit's five bugs, each with its fix. About 35 s per bug slide and 20 s per fix slide.

**50. Bug 4: the order of ready operations is left to chance (0:35).**
- Rank 0 has 15 sends and 15 receives, all ready at time 0. Each batch of ready operations is sorted with `gnp_op_comp_func`, which compares only the type.
- `std::sort` is not stable. libstdc++ uses insertion sort up to 16 elements, which keeps the order by accident; above, introsort: the sends go to ranks 2, 1, 15, 14, …, 3. Rank 0: 103,350 instead of 99,654. A control trace with 16 ready operations gives the same result with both sorts; libc++ (macOS) gives yet another.
- The deadlock: in Schedgen's `allreduce_ring` and `allreduce_recdoub` every receive is ready at the start, with the same source and tag. Posted out of order, an early message matches a late receive, and the ring stops. We first thought the workloads were broken.

**51. Fix 4: `std::stable_sort` (0:20).**
- At `:227` (roots at startup) and `:525` (each released batch). Same-type operations keep the order they became ready in.
- Measured: a build with only this change completes every Schedgen size we tried (table). Results change only where more than 16 operations become ready together, and those were arbitrary before.

**52. Bug 5: a dependent on another CPU starts too early (0:35).**
- A calc is marked done when it starts (`:286–287`), an eager send when issued (`:333`). Its dependents are scheduled at their own CPU's clock (`:541–549`).
- On the same CPU that clock is already past the prerequisite's end, which hides the bug. On another CPU it can be 0: `b` runs 0–100 while `a` runs until 5,000. Reported 5,000, correct 5,100.
- Schedgen patterns use only CPU 0 and NIC 0. ATLAHS traces use many `cpu` values per rank, so their absolute times are affected.

**53. Fix 5 (0:20).**
- `check_hosts` carries the end time of the finished operation; released operations start at the later of their CPU's clock and that time. Expected: 5,100.
- Not applied: it changes results for every multi-CPU trace, so the team, and ideally Timo, should agree first. If asked about `irequires`: those dependents are released at the start, so they keep the start time.

**54. Bug 6: rendezvous frees the sender on the wrong CPU (0:35).**
- 100,000 B is a rendezvous message. It reaches rank 1 at 4,000 and waits as unexpected; at 50,000 rank 1 posts the receive.
- The code then frees the sender and raises its clocks (`:389–390`), but at `elem.proc`, the receiver's CPU (0). Rank 0's `l2` runs on CPU 1, still at 1,500, so it runs 1,500–1,510. Rank 0 is reported at 50,000 only because CPU 0 was raised. Correct: 50,010.
- Upstream's own comment at `:379–388` calls this part "ugly".

**55. Fix 6 (0:20).**
- `ruqelem_t` gets `proc` and `nic`, stored when the message is queued; the match raises the right clocks. Expected: 50,010.
- Still open, a model change to decide with fix 5: an arriving message is charged to the receiver at once (`:427`, `:431`), before the receive is posted.

**56. Bug 7: operations in a cycle never run, silently (0:35).**
- `a` and `b` wait for each other, so their counters never reach 0. `c` runs, and the run ends when the event queue is empty.
- The final check (`:579–600`) only looks at the message queues. Output: `Host 0: 5000`, no warning.
- It happens: two of the 13 published ATLAHS traces (vLLM, MMaDA) contain such cycles, so no simulator can finish them; LogGOPSim stops with exit status 0.

**57. Fix 7 (0:20).** Count in `MarkNodeAsDone` and compare with `GetNumNodes()` at the end. Exact, because each operation is marked done exactly once (calc `:287`, eager send `:333`, rendezvous send `:376`/`:453`, receive `:398`/`:474`). A converter could also reject cycles: a topological check is linear.

**58. Bug 8: times wrap around (0:35).**
- Sizes and times are `uint64_t`. For 0 bytes, `size − 1` wraps to 2^64 − 1; times G = 6 that is −6. The message arrives at 4,000 and costs 4,000 + 1,500 − 6 = 5,494, earlier than a 1-byte message (5,500).
- Schedgen writes 0-byte messages unless given `--datasize`: small per message, but systematic.
- Second trace: 18,446,744,073,709,551,000 is 616 below 2^64; adding 1,000 wraps to 384.

**59. Fix 8 (0:20).** `rest = max(size, 1) − 1` at the four places that charge bytes (`:309–310`, `:431–432`). Reject a calc whose end doesn't fit: a trace that large is a mistake, so an error is better than a result.

## Wrap-up (1:05)

**60. Conclusion (0:35).** One sentence per goal, then the highlight.

**61. Outlook (0:20).** Cluster runs are scripted and waiting. `auto` encoding should compare padded record sizes: on the 5·10^7 stencil it chose dictionaries that saved 2 bits but not a byte, adding 4.1 MB of header. Upstream the simulator fixes once agreed.

**62. Who did what (0:10).** Point at it.

**63. Questions.** Likely questions:
- *Why is the new format slower than upstream with the interpreter on AI traces?* Unpacking bits costs instructions; the legacy record is a plain copy. The JIT recovers it (1.08× overall).
- *Which decoder should be the default?* Short runs `plan` or a cached `jit`; long runs `jit`. The earlier study measured the JIT's break-even at 8 million nodes with an empty cache (backup slide 70).
- *Do the bugs change your benchmark numbers?* No: every build runs the same event loop, so the comparisons hold. The absolute simulated times of multi-CPU AI traces are affected (bugs 5 and 6).
- *Why not just fix bugs 5–8?* 7 and 8 are small and local; 5 and 6 change the model's predictions, which the team and ideally the original authors should agree on. Only fix 4 has been run.
- *Why WSL and not bare metal?* It was the machine we had; the cluster jobs repeat everything on bare Linux.
- *Why isn't the GPU conversion the default?* It needs a CUDA GPU, the trace must fit into its memory, and below about 1.5 million operations starting CUDA alone takes longer than converting on 8 CPU threads.
- *Why isn't lazy decoding the default?* It could be; it's opt-in so the default doesn't change.

## Backup (slides 64–70)

64 title · 65 why these traces · 66 worst-case converter memory · 67 reading the trace on the GPU · 68 lazy decoding code · 69 earlier study: lazy decoding memory · 70 earlier study: JIT break-even.

## Sources

- Benchmarks (part 4): `bench/results/dsc/README.md` and `tables.md` on branch `cuda-experiments` (campaign `20261213-132514`).
- GPU (part 5): `bench/gpu/README.md` and `bench/results/gpu/` on `cuda-experiments`.
- Bugs 4–8: `audit/report.pdf` on `audit/simulator-converter`.
- Conversion and bug slides 14–28, 50–59: unchanged from `report/presentation.tex` on `slides/simulator-bugs`.

## Building the PDF

From `report/`:

```sh
mkdir -p build
pdflatex -interaction=nonstopmode -output-directory=build final-presentation.tex
pdflatex -interaction=nonstopmode -output-directory=build final-presentation.tex
cp build/final-presentation.pdf final-presentation.pdf
```

The slides use the diagrams in `diagrams/` and the two campaign plots in `figures/benchmarks/`.
