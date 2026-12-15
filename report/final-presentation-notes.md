# Presenter notes: `final-presentation.tex`

The whole project in **30 minutes**: slides 1–63. Slide numbers match `final-presentation.pdf`.

**The common thread:** LogGOPSim's trace format was closed and wasteful. We made it describe itself, then made sure nothing got slower: converting, reading and simulating. Along the way, explicit fields, our tests and an audit turned up eight bugs.

## Timing

| Part | Slides | Time | Ends at | Suggested speaker |
|---|---|---|---|---|
| Title, project goals | 1–2 | 1:15 | 1:15 | Mykhaylo |
| Format & decoding: the format, the decoders | 3–17 | 6:50 | 8:05 | Mykhaylo (3–14), Samuel (15–17) |
| Format & decoding: parallel conversion | 18–32 | 6:40 | 14:45 | Mykhaylo (or Alexander for 18–20) |
| Simulator changes | 33–35 | 1:15 | 16:00 | Mykhaylo (33–34), Alexander (35) |
| Benchmarks | 36–42 | 3:40 | 19:40 | Joshua |
| GPU experiments | 43–47 | 2:35 | 22:15 | Joshua |
| Bug reports | 48–60 | 5:55 | 28:10 | Alexander |
| Conclusion, outlook | 61–63 | 0:55 | 29:05 | anyone |

About 55 s of buffer, so plan to skip at least the first two items below. The pace is brisk: about 30 s per slide. The speaker column follows who worked on what; change it as you like.

**If you run long**, skip in this order:
1. Slides 26 and 28 (steps 4 and 6): say "one thread per line classifies it; one thread per operation reads it into the columns" on slide 27. Saves 20 s.
2. Slide 47 (cluster GPUs): mention it on the outlook slide. Saves 25 s.
3. Slide 41 (file size): give the numbers on slide 7. Saves 30 s.
4. Slide 10 (htsim bugs): slide 9 already says that hidden fields give wrong results silently; the overview on slide 49 names both bugs. Saves 25 s.
5. The fix slides of bugs 7 and 8 (58, 60): one sentence each on the bug slide. Saves 40 s.

Numbers are in ns of simulated time unless said otherwise. Default LogGOPS parameters: L = 2,500, o = 1,500, g = 1,000, G = 6, O = 0, S = 65,535. Line numbers refer to `src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp`.

---

## Intro (1:15)

**1. Title (0:15).** Names, supervisor. One sentence: "We made LogGOPSim's trace format describe itself, then made every stage that touches it faster."

**2. Project goals (1:00).** The only intro slide, so give the context while walking through the goals:
- LogGOPSim predicts how long an MPI program runs from a GOAL schedule: per rank, a dependency graph of sends, receives and computations. `txt2bin` turns the text into a binary that every simulation maps.
- The binary was a fixed 39-byte record per node: wasteful (most traces need 2–4 bytes), closed (no place for extra information such as the GPU a message belongs to) and hard-wired (every simulator copies the byte offsets). ATLAHS, which replays recorded AI training in htsim from the same files, hides five message IDs in the tag and stream and GPU in `cpu` and `nic`; nothing in the file says so. That went wrong: two htsim bugs, slide 10.
- Then the table: the four goals of the project description, and the part that answers each. "Beyond the brief" follows from the wish that the format should "ideally improve rather than degrade performance".
- The highlight is what to remember throughout.

## Part 1: Format & decoding (10:15)

**3. Part 1 title (0:10).** Point at the roadmap: five parts, in this order. First what the file looks like and how it is read, then how it is written fast.

*Slides 4–17 are Mykhaylo's slides from `report/presentation.tex` (commit `8173cac`), unchanged. These notes follow his notes in `presentation-notes.md`.*

**4. The file describes itself (0:20).**
- The schema header in front of the records says what is in them, so a reader needs no built-in knowledge of the layout.

**5. The header describes every field (0:30).**
- Per field: kind (standard or custom), type, width in bits, wildcard, position, base, encoding, and the dictionary if any.
- Records still have a fixed size within a file, so node *i* is at a known offset, as in the legacy format.
- A new magic number tells the formats apart; legacy files go through the same reader. Each field names its own encoding, so one file can mix them: the next slides.

**6. Two encodings (0:40).**
- Each field already gets only as many bits as it needs: walk the offset figure (base 1000 in the header, offset 2 in the record, value 1002). If all values are equal, the field takes 0 bits.
- Offset suits values close together, dictionary few values far apart. The dictionary's entries are themselves offset-encoded from the base.
- Renumbering keeps the dictionary's index but drops the list, so readers see 0, 1, 2, … instead of the values. Only equality and order survive. Only the simulator knows whether that is enough, so the converter never chooses it; the configuration file can, for tags and custom fields.

**7. `auto` picks the cheaper encoding for each field (0:35).**
- Walk the figure: pass 1 estimates every field's distinct values with HyperLogLog (4 KiB per field, the thread sketches merge exactly).
- A dictionary pays if the bits it saves on the records exceed its header. Only fields where it may win cost a second pass and memory.
- `auto-renumber` makes the same choice for renumbering, which wins whenever its index is narrower.
- Result on our traces: records of 2–15 bytes instead of 39.

**8. Example: ATLAHS (0:05).** A trace that needs fields of its own.

**9. ATLAHS: hidden fields (0:30).**
- ATLAHS replays recorded AI training in htsim from the same files. Five message IDs are glued into the tag as decimal digits; stream and GPU go into `cpu` and `nic`.
- Nothing in the file says so: htsim has to know, and a wrong guess gives wrong results without an error.

**10. Explicit fields exposed two htsim bugs (0:35).** These are bugs 1 and 2 in the overview of part 5.
- Tag collision: walk the figure. Message A has sequence 12345 (five digits), message B has chunk 10; glued together, both give the same tag. htsim matched on that one number, so it could pair a receive with the wrong send without any error. Now the five fields are compared separately, and a message that never matches stops the run.
- Wrong GPU: upstream used the sender's GPU index on both ends, so the wrong network endpoints were simulated. The new `peer_gpu_id` field had no place in the old trace.
- Point: these bugs were invisible while the information was hidden in other fields.

**11. Standard and custom fields (example: ATLAHS) (0:30).**
- The TOML file is all a user writes to add a field: a name and a type. Every operation then supplies a value, and the converter infers the range and encoding exactly as for standard fields. No code changes in the converter.
- Before and after the same send: the tag no longer encodes anything.
- The five message-identity fields are only compared, so they can be renumbered.
- With all eight ATLAHS fields, the recorded Llama trace is still 63% smaller than the legacy file.

**12. Backward compatibility: one reader, both formats (0:20).**
- Existing legacy files run unchanged: the reader detects the format by its magic number and hands both to the same adapter.

**13. Reusable traces (0:30).** *(Goal 2)*
- One trace can be read by several simulators, even at the same time; each reads only the fields it needs.
- Each adapter checks its bindings against the header when it is created: ATLAHS on a trace without `gpu_id` throws an error before the first node instead of guessing.
- If asked: the check uses the decoded range. A field holding 1000–1003 fits in 2 stored bits but not in a `uint8_t`; copying would silently give 234.

**14. One reader for every simulator (0:30).**
- This answers "hard-wired". Each simulator only declares its node struct and which fields go into which members. LogGOPSim binds six; ATLAHS binds more of the same file, including its eight custom fields.
- Both share one `TraceReader`. Legacy files go through the same bindings; the simulators contain no format code.

**15. Flexibility has a cost at read time (0:25).** *(Samuel)*
- With the first, generic decoder, decoding was 40–47% of the simulation time on broadcast and dissemination: every field of every node went through metadata lookups, a `std::variant` and a function call.
- alltoall shows 2% because message matching dominates there. That's goal 3.

**16. Build the decoder once, run it for every node (0:30).**
- Sequence diagram: setup once (map the file, check bindings), then repeated `read_node` calls.
- The decode plan is the bridge: one step per field the simulator needs.
- A differential test checks every runner against the exact decoder on random layouts and records.

**17. Compiled runners hard-code the layout (0:40).**
- In the generated code, every number is a literal, so the compiler emits a few shifts and masks.
- `jit` costs about 340 ms the first time and is cached after that. `orc` compiles in memory, but loading LLVM makes every run start about 9 ms later than `plan`. The interpreter is the default and the fallback.
- Only numbers from the header go into the code, so a trace can't inject code.
- The highlight's numbers (12–18 ns per node, about 2× faster than the interpreter, within 6% of code compiled ahead of time) are from the earlier measurement. If asked about the campaign of 13 Dec: `jit` 47–56 ns per record, `plan` 81–96 ns, the legacy record 37–39 ns.

### Parallel conversion (slides 18–32, the same slides as on `slides/simulator-bugs`)

**18. Why conversion reads the input several times (0:25).**
- Records already written can't be widened: tags 0–7 fit in 3 bits until a later rank uses tag 1000. So the layout comes first, and conversion reads every rank several times.
- Our first converter, parsing in every pass, was 2.5× slower than the original. Each pass is a loop over independent ranks, so it can run in parallel.

**19. Different ways to read the input (0:35).**
- Every pass needs every rank; how it gets them is the reading mode: parse in every pass, parse once into a temporary file, or scan once into columns, in memory or on disk.
- The default chooses and falls back only when it must: to disk if the columns would exceed `--memory-limit`, to parsing once if the scan can't read the input, to parsing in every pass if the temporary file can't be written.
- All produce byte-identical output.

**20. Old approach: parse in each pass, one rank per thread (0:20).**
- Llama, parsing in every pass: each thread gets a rank, so its four ranks keep 4 of 12 cores busy, pass after pass.

**21. Ideally: tasks of similar size (0:30).**
- Large ranks cut into several tasks, small ones grouped; threads take the next task from one atomic counter, so they start in rank order. Whole ranks fail for Llama (4 ranks) and sparse traces with 65,536 tiny ranks alike.
- A rank is written once its last task is done, in rank order; the thread that completes the next rank writes it, so nobody waits.
- But the text can't be cut like this.

**22. What keeps us from cutting inside a rank? (0:35).**
- We want a second thread to start at node 3 of rank 0.
- The node count, to plan the cuts, is only known at the rank's end.
- Where node 3 starts: lines differ in length, so everything before must be read.
- Node 3's dependency names `l3`, defined before the cut, so the thread can't tell which node it is.
- So the ranks must first become a structure we can index: node counts up front, every node findable, dependencies as node indices.

**23. Approach 1: parsing once into a temporary file (0:35).**
- Threads parse whole ranks in parallel, encode them into their own buffers (offset-encoded over each rank's own ranges), and append full buffers to the temporary file; a table notes where each rank landed.
- Later passes read the ranks in place through a mapping instead of parsing again (0.4 and 0.2 s instead of about 2 s each), and cut them into tasks.
- Parsing stays because it reads all of GOAL and reports errors exactly; the scan only reads the common one-statement-per-line form.

**24. Approach 2: scanning the text into columns (0:25).**
- With the temporary file the later passes are quick, but building it is slow (2.1 s for Llama), because parsing goes rank by rank.
- The scan parallelizes even this pass, split by line instead of by rank (0.39 s). Green steps run one thread per item, on CPU threads or the GPU.
- The next slides follow one example: rank 0 sends 8 bytes to rank 1, then computes after the send.

**25. Steps 1–3: find where each line ends (0:35).**
- Each thread takes a chunk of text.
- Step 1 counts each chunk's line ends: a chunk can't know yet where in the array they belong.
- Step 2, a serial prefix sum over the counts, gives each chunk its first line number.
- Step 3 reads each chunk again and writes every line end's offset into one array, from that first line on. No two threads write the same entry.

**26. Step 4: what each line holds (0:10).** Every line's start and end are now known; one thread per line classifies it by its first words.

**27. Step 5: find which rank each line belongs to (0:25).**
- A line's rank depends on the `rank` lines before it, so one thread walks the kinds in order and checks the structure.
- It collects each operation's and dependency's line and rank, and each rank's first operation. It reads one byte per line: 13 million lines of Llama in 28 ms.

**28. Step 6: collect all operations (0:10).** One thread per operation reads its line into one column per field.

**29. Step 7: map labels to operations (0:35).**
- Step 8 resolves all dependencies at once, but labels repeat across ranks, so a hash table maps (rank, label) to the operation. Slots are claimed with compare-and-swap; on a collision the losing thread tries the next slot.
- The key isn't stored: a lookup compares the slot's operation's rank and label and moves on if they don't match. An empty slot means an undefined label, a key found twice a duplicate; either way the input is parsed instead.

**30. Step 8: turn labels into node indices (0:25).** One thread per dependency looks up both labels. Operations are numbered across the trace, but the file stores a node's position within its rank, so subtract the rank's first operation.

**31. Next steps (0:20).** The same passes as before (statistics, dictionaries, writing), but each reads the columns instead of parsing, and cuts ranks into tasks on all cores. Only merging statistics, choosing the layout and appending ranks in order stay serial.

**32. When the columns don't fit: scan to disk (0:35).**
- Problem: the columns, line ends and label table of the whole trace are in memory at once, about the size of the text (0.86 GB for Llama).
- Solution: scan 16 MiB windows, append their columns to temporary files, and let the passes read them back. Only the current window and the labels of ranks still open stay in memory.
- Trade-off: 0.19 instead of 0.86 GB for Llama; across all traces 14% slower (slide 39).

## Part 2: Simulator changes (2:15)

**33. Part 2 title (0:10).**

**34. LogGOPSim, restructured as the first adapter (0:30).**
- The original decoded a full node, copying both dependency lists into `std::vector`s, three times: when the node became ready, started and finished. Ours decodes once; start and finish read only the list they need, as a view into the file. Ready-node buffers are reused.
- New campaign: on the same legacy file, 1.19× faster than upstream (geometric mean over 17 traces, up to 1.33×), identical results.
- If asked: the attribution to these changes comes from the code and replay benchmarks, not a full profile.

**35. Lazy decoding: never write the trace (0:35).** *(Alexander)*
- Before: counters are decremented inside the private mapping, so every page written gets copied.
- Lazy: counters in a 4 B-per-node array, ready nodes as indices, each node decoded once when it runs. "Remaining + 1" makes 0 mean "not read yet", so no startup pass.
- Opt-in, both formats, identical event log. The new campaign didn't measure it; the earlier study (November) found 10× less non-reclaimable memory at 10^8 nodes.

## Part 3: Benchmarks (3:40) *(Joshua)*

All numbers in this part come from the campaign of 13 Dec 2026 (branch `cuda-experiments`, `bench/results/dsc/`). It replaces the November study.

**36. Part 3 title (0:10).**

**37. How we measured (0:35).**
- Three builds from git with identical flags: upstream (76451de), main (our master: new format, all decoders, restructured simulator) and the converter branch (`feature/disk-scan-conversion`: scan, dictionaries).
- 29 traces: 16 generated, each varying one property (Timo asked why each: size, rank count, rank skew between ranks, field entropy, dependency structure), and 13 recorded by ATLAHS. Five ATLAHS AI traces carry 64-bit tags, which upstream truncates silently and our converters reject; we renumber them, keeping the order, which leaves matching unchanged.
- Method after Hoefler & Belli: 5–20 runs until the CI of the median is within ±5% (large traces are capped at 3–8 runs, so their CIs are wider), pinned processes, runs under load dropped.
- Correctness first: 156 of 156 (trace, configuration) pairs simulate exactly like upstream, including the per-operation timeline on traces up to 10^6 operations. Every reading mode writes byte-identical files.

**38. Simulation time against upstream (0:50).**
- Left column: upstream's time. The others: our speedup over it. Grey: within 5%.
- Legacy file through our reader: 1.19×. That's the restructured simulator (slide 34).
- New format with `plan`: 0.99× overall, but the large AI traces lose 6–9% (Llama 0.93, MILC 0.94, MoE 0.91): unpacking bits costs more than copying a 39-byte record.
- With the warm JIT: 1.08×, so the new format is faster than upstream.
- Dictionaries cost nothing measurable (branch vs main 0.99×; decoding 1.00×).
- Be honest if asked: the new format isn't free with the interpreter; the gain from restructuring pays for it.

**39. Memory: the converter and the simulator (0:40).**
- Left plot, converter: parsing per rank (blue, yellow) grows with threads × largest rank. The scan (red) grows with the whole trace, 49 B per operation + 27 B per dependency, up to a quarter of the RAM; at 5·10^7 operations it switches to the disk scan by itself and drops to 0.41 GB. On every trace, the disk scan stayed at or below 0.43 GB, at 14% more time.
- Worst cases (Timo's question): parsing per rank, few huge ranks (vLLM: 542 MB for 2.3M operations; a single rank of 10^8 operations would need about 25 GB). The scan in memory, a trace just below the limit. The disk scan, one huge rank, whose labels stay in memory. If asked: Llama needs 0.97 GB when parsing per rank, 0.50 GB with the scan in memory and 0.19 GB with a 256 MB limit.
- Right plot, simulator: memory follows the file. 39 B per operation upstream, 10 for main, 7 for the branch: 2.9× and 3.9× less (geometric mean over 16 traces). Extrapolated to 10^9 operations: 39 GB upstream, 7–8 GB for the branch.

**40. Conversion: the scan is 6× faster (0:40).**
- Plot: 20 traces ordered by size. Blue (main, parsing per rank) against red (the scan, now the default).
- 6.1× on 8 threads, 2.5× on one. The few-rank AI traces gain most: vLLM (2 ranks) 6.7 → 0.56 s, Llama 12.7 → 1.29 s.
- Scaling from 1 to 8 threads: 1.48× when parsing per rank, 3.54× with the scan, the same for 2 ranks as for 32,768.
- Parsing once alone is already 3.1× faster than main. Green (scan on the GPU) is the next part.

**41. File size (0:30).**
- 8–18 bytes per operation in the new format, against 43–47 in the legacy file (both including dependency lists).
- Dictionaries make files 22% smaller than offsets alone; up to 52% on the custom schema, where a 64-bit communicator hash with two values becomes a 1-bit index.
- Chakra: the same Llama recording is 2.2 GB, because it stores PyTorch operators with their metadata; even the same GOAL schedule written as Chakra is 1.7–4.4× larger, and node *i* can't be read without parsing the nodes before it.
- If asked about compression: xz brings every format to 0.2–4.3 B per operation, and dictionary indices compress slightly worse. The packed formats keep random access.

**42. What the benchmarks show (0:15).** Read the four cards, then the highlight: the one place the format still costs is the interpreter on large AI traces.

## Part 4: GPU experiments (2:35) *(Joshua)*

Prototypes on branch `cuda-experiments`, all on one RTX 2080 (PCIe 3.0) under WSL2. Not merged.

**43. Part 4 title (0:10).** Timo asked: can the file be created on the GPU? And can the GPU read it?

**44. Decoding a whole trace on the GPU (0:40).**
- `gpu_decode_bench` decodes every record, one GPU thread each. Like our `jit`, it generates its kernel from the header, here with NVRTC: 22 ms to compile, 2 ms from the cache.
- Table: the kernel takes 7.7 ms for 10^8 records; copying the 1.6 GB file in takes 171 ms. One CPU core needs 5.6–9 s.
- The point: on the GPU, bytes are the bottleneck. The compact file is scanned 2–3.5× faster than the legacy file, although on the CPU the legacy record decodes 2.6× faster. The format's small records pay off once decoding isn't instruction-bound.
- Starting CUDA costs 0.44 s, so a full scan only pays from about 6 million records. LogGOPSim's event loop needs one node at a time, so the simulator stays on the CPU; the GPU fits whole-trace passes like validation and statistics.

**45. Where the GPU scan spends its time (0:40).**
- The converter branch can already scan on the GPU (`--read scan-gpu`). We added timing marks to a copy.
- The kernels are fast: 93–203 ms against 0.5–1.1 s on 8 threads. But starting CUDA (0.41–0.44 s) and copies (0.2–0.5 s) eat the gain, so at 8 threads the GPU scan is slower than the CPU scan.
- Surprise: the biggest copy isn't the text but a round trip of the line ends (the whole array goes to the GPU and comes back for the serial step 5).
- And after the scan, the passes still run on the CPU: 42–49% of the conversion. Hence the next slide.

**46. Every conversion pass on the GPU (0:40).**
- We moved the statistics, dictionary and write passes to the GPU and kept the scan's columns there (CUB sort and unique for the distinct values; the GPU builds the dependency lists and packs the records).
- Bars: `scan-cpu` 2.63 s, `scan-gpu` 2.77 s, everything on the GPU 1.15 s. Table: 1.25–2.3× faster than 8 CPU threads, 6–10× faster than one; CPU threads no longer matter.
- Byte-identical files in all 193 checks, over every encoding, memory limit, custom fields and the disk scan.
- Starting CUDA is now the largest part (31–47%). Limit: text and columns must fit in GPU memory, about 6·10^7 operations on 8 GB.
- If asked: a windowed upload overlapping copy and kernel, as ParPaRaw does, gained nothing measurable.

**47. Prepared: the student cluster's four GPUs (0:25).**
- One job script per GPU type, tested end to end locally; not yet run on the cluster.
- State the predictions so the results can confirm or refute them: the link decides, not the GPU (the 5060 Ti has only 8 PCIe lanes); with few CPU cores per job the GPU gains more; CUDA starts faster on bare Linux; on the GB10, which shares memory between CPU and GPU, reading directly beats copying.

## Part 5: Bug reports (6:20) *(Alexander)*

**48. Part 5 title (0:10).** Explicit fields exposed two htsim bugs; comparing with the original and then an audit found six in LogGOPSim.

**49. Eight bugs, all inherited from upstream (0:30).**
- Status: 1–3 fixed in our fork, 4 measured, 5–8 written down but not applied.
- None comes from our changes: upstream, our master and the converter branch give the same numbers, so every benchmark compares like with like.
- The audit is a script (`audit/run_all.sh`, branch `audit/simulator-converter`): 17 hand-written traces, plus a differential test of the converter branch (about 2,900 conversions, no difference). It records today's outputs, so a fix shows up as a reviewed diff.

**50. Bug 3: the protocol is chosen by the wrong size (0:40).**
- Eager below S: the send is done at once. Rendezvous above: the sender waits for the receive.
- Rank 0 sends 8 B, eager, done. Rank 1 posts a 100,000 B receive after computing; the message is already waiting.
- The original checks the *receive's* size there (`:370`, `elem` is the receive), takes the rendezvous branch, completes rank 0's send a second time and moves its clock to 100,000. Correct: 1,700. The counter decrement has no check, so it underflows silently.
- It contradicts itself: the sender (`:328`) and the receive-first path (`:447`) decide by the message size. Fix: `matched_elem.size`; regression test in `tests/integration/test_simulation_equivalence.py`.
- Real traces: Schedgen gives a recorded receive the posted buffer's size, and MPI allows it to be larger than the message.

The next ten slides are the audit's five bugs, each with its fix. About 35 s per bug slide and 20 s per fix slide.

**51. Bug 4: the order of ready operations is left to chance (0:35).**
- Rank 0 has 15 sends and 15 receives, all ready at time 0. Each batch of ready operations is sorted with `gnp_op_comp_func`, which compares only the type.
- `std::sort` is not stable. libstdc++ uses insertion sort up to 16 elements, which keeps the order by accident; above, introsort: the sends go to ranks 2, 1, 15, 14, …, 3. Rank 0: 103,350 instead of 99,654. A control trace with 16 ready operations gives the same result with both sorts; libc++ (macOS) gives yet another.
- The deadlock: in Schedgen's `allreduce_ring` and `allreduce_recdoub` every receive is ready at the start, with the same source and tag. Posted out of order, an early message matches a late receive, and the ring stops. We first thought the workloads were broken.

**52. Fix 4: `std::stable_sort` (0:20).**
- At `:227` (roots at startup) and `:525` (each released batch). Same-type operations keep the order they became ready in.
- Measured: a build with only this change completes every Schedgen size we tried (table). Results change only where more than 16 operations become ready together, and those were arbitrary before.

**53. Bug 5: a dependent on another CPU starts too early (0:35).**
- A calc is marked done when it starts (`:286–287`), an eager send when issued (`:333`). Its dependents are scheduled at their own CPU's clock (`:541–549`).
- On the same CPU that clock is already past the prerequisite's end, which hides the bug. On another CPU it can be 0: `b` runs 0–100 while `a` runs until 5,000. Reported 5,000, correct 5,100.
- Schedgen patterns use only CPU 0 and NIC 0. ATLAHS traces use many `cpu` values per rank, so their absolute times are affected.

**54. Fix 5 (0:20).**
- `check_hosts` carries the end time of the finished operation; released operations start at the later of their CPU's clock and that time. Expected: 5,100.
- Not applied: it changes results for every multi-CPU trace, so the team, and ideally Timo, should agree first. If asked about `irequires`: those dependents are released at the start, so they keep the start time.

**55. Bug 6: rendezvous frees the sender on the wrong CPU (0:35).**
- 100,000 B is a rendezvous message. It reaches rank 1 at 4,000 and waits as unexpected; at 50,000 rank 1 posts the receive.
- The code then frees the sender and raises its clocks (`:389–390`), but at `elem.proc`, the receiver's CPU (0). Rank 0's `l2` runs on CPU 1, still at 1,500, so it runs 1,500–1,510. Rank 0 is reported at 50,000 only because CPU 0 was raised. Correct: 50,010.
- Upstream's own comment at `:379–388` calls this part "ugly".

**56. Fix 6 (0:20).**
- `ruqelem_t` gets `proc` and `nic`, stored when the message is queued; the match raises the right clocks. Expected: 50,010.
- Still open, a model change to decide with fix 5: an arriving message is charged to the receiver at once (`:427`, `:431`), before the receive is posted.

**57. Bug 7: operations in a cycle never run, silently (0:35).**
- `a` and `b` wait for each other, so their counters never reach 0. `c` runs, and the run ends when the event queue is empty.
- The final check (`:579–600`) only looks at the message queues. Output: `Host 0: 5000`, no warning.
- It happens: two of the 13 published ATLAHS traces (vLLM, MMaDA) contain such cycles, so no simulator can finish them; LogGOPSim stops with exit status 0.

**58. Fix 7 (0:20).** Count in `MarkNodeAsDone` and compare with `GetNumNodes()` at the end. Exact, because each operation is marked done exactly once (calc `:287`, eager send `:333`, rendezvous send `:376`/`:453`, receive `:398`/`:474`). A converter could also reject cycles: a topological check is linear.

**59. Bug 8: times wrap around (0:35).**
- Sizes and times are `uint64_t`. For 0 bytes, `size − 1` wraps to 2^64 − 1; times G = 6 that is −6. The message arrives at 4,000 and costs 4,000 + 1,500 − 6 = 5,494, earlier than a 1-byte message (5,500).
- Schedgen writes 0-byte messages unless given `--datasize`: small per message, but systematic.
- Second trace: 18,446,744,073,709,551,000 is 616 below 2^64; adding 1,000 wraps to 384.

**60. Fix 8 (0:20).** `rest = max(size, 1) − 1` at the four places that charge bytes (`:309–310`, `:431–432`). Reject a calc whose end doesn't fit: a trace that large is a mistake, so an error is better than a result.

## Wrap-up (0:55)

**61. Conclusion (0:35).** One sentence per goal, then the highlight.

**62. Outlook (0:20).** Cluster runs are scripted and waiting. `auto` encoding should compare padded record sizes: on the 5·10^7 stencil it chose dictionaries that saved 2 bits but not a byte, adding 4.1 MB of header. Upstream the simulator fixes once agreed.

**63. Questions.** Likely questions:
- *Why is the new format slower than upstream with the interpreter on AI traces?* Unpacking bits costs instructions; the legacy record is a plain copy. The JIT recovers it (1.08× overall).
- *Which decoder should be the default?* Short runs `plan` or a cached `jit`; long runs `jit`. The earlier study measured the JIT's break-even at 8 million nodes with an empty cache.
- *Do the bugs change your benchmark numbers?* No: every build runs the same event loop, so the comparisons hold. The absolute simulated times of multi-CPU AI traces are affected (bugs 5 and 6).
- *Why not just fix bugs 5–8?* 7 and 8 are small and local; 5 and 6 change the model's predictions, which the team and ideally the original authors should agree on. Only fix 4 has been run.
- *Why WSL and not bare metal?* It was the machine we had; the cluster jobs repeat everything on bare Linux.
- *Why isn't the GPU conversion the default?* It needs a CUDA GPU, the trace must fit into its memory, and below about 1.5 million operations starting CUDA alone takes longer than converting on 8 CPU threads.
- *Why isn't lazy decoding the default?* It could be; it's opt-in so the default doesn't change.

## Sources

- Benchmarks (part 3): `bench/results/dsc/README.md` and `tables.md` on branch `cuda-experiments` (campaign `20261213-132514`).
- GPU (part 4): `bench/gpu/README.md` and `bench/results/gpu/` on `cuda-experiments`.
- Bugs 4–8: `audit/report.pdf` on `audit/simulator-converter`.
- Format and decoding slides 4–17: unchanged from Mykhaylo's `report/presentation.tex` at `8173cac`.
- Conversion and bug slides 18–32, 51–60: unchanged from `report/presentation.tex` on `slides/simulator-bugs`.

## Building the PDF

From `report/`:

```sh
mkdir -p build
pdflatex -interaction=nonstopmode -output-directory=build final-presentation.tex
pdflatex -interaction=nonstopmode -output-directory=build final-presentation.tex
cp build/final-presentation.pdf final-presentation.pdf
```

The slides use the diagrams in `diagrams/` and the two campaign plots in `figures/benchmarks/`.
