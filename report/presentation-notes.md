# Presenter notes: `presentation.tex`

One block per slide; slide numbers match the PDF. Aim for about 1 minute per content slide, 10 seconds per step title slide. If time runs short, skip slide 11 (htsim bugs) first; slide 10 already mentions them.

The thread through the talk: **Step 1 fixes the format; steps 2–4 make sure it costs nothing.** On each step title slide, point at the highlighted box in the pipeline before going into detail.

## Old design and problem

**1. Title.** Who we are, supervisor. One sentence: "We made LogGOPSim's trace format describe itself, then made every stage that touches it faster."

**2. LogGOPSim today.**
- LogGOPSim predicts how long an MPI program runs.
- Two tools: `txt2bin` converts the GOAL text once, and LogGOPSim reads the binary in every run.
- Point at `SerializedGraph`: the reader lives inside the simulator and hard-codes the byte offsets.

**3. A schedule is a dependency graph.**
- Walk the example: the rank 0 calc is a root (counter 0), and the final calc waits for 2 nodes.
- Explain the counters carefully, because step 4 is about where they are stored.
- Output: the finishing time of each rank, and the maximum is the predicted runtime.

**4. The problem.**
- 39 bytes per node, whatever the values; most traces need 2–4.
- Closed: ATLAHS hides the GPU in `nic` and glues five numbers into the tag. Nothing in the file says so, so a wrong guess gives wrong results silently.
- Hard-wired: every simulator needs its own copy of the offsets.

**5. Our design in four steps.**
- Walk the pipeline left to right, then give the order of the talk: format (1), reading (2), converting (3), simulating (4).

## Step 1: Self-describing format

**6. Title slide.** The file itself is the change.

**7. The file describes itself.**
- The schema header holds each field's name, type, bit position, width and base.
- Records have a fixed size within a file, so indexing is direct: no scanning, which is the same property the legacy format had.
- A new magic number distinguishes the formats, and legacy files go through the same reader.

**8. Each field gets only the bits it needs.**
- Walk the figure: base 1000 in the header, offset 2 in the record, value 1002.
- If all values are equal, the offset is always 0, so the field takes 0 bits.
- The grand-picture box connects to the next steps: the layout depends on all values, so conversion needs two passes (step 3), and decoding is no longer a fixed struct copy (step 2).

**Two encodings.**
- Offset suits values close together, dictionary few values far apart. The dictionary's entries are themselves offset-encoded from the base.
- Renumbering keeps the dictionary's index but drops the list, so readers see 0, 1, 2, … instead of the values. Only equality and order survive. Only the simulator knows whether that is enough, so the converter never chooses it; the configuration file can, for tags and custom fields.

**9. One reader for every simulator.**
- This answers the third problem from slide 4 (hard-wired offsets).
- Each simulator only declares its node struct and which fields go into which members. LogGOPSim binds six; ATLAHS binds more of the same file.
- The check uses only the header: the file says 1000–1003, the member is a `uint8_t`, so the run stops before any node is read. Copying would have silently given 234.
- Legacy files go through the same bindings; the simulators contain no format code.

**10. Custom fields: the ATLAHS case.**
- Before and after the same send: the tag no longer encodes anything.
- The TOML file is all a user writes to add a field: a name and a type. Every operation then supplies a value, and the converter infers the range and encoding exactly as for standard fields. No code changes in the converter.
- Each simulator binds only what it uses, and load-time checks reject missing or too-small fields.
- The trace is still 54% smaller. The two htsim bugs come on the next slide.

**11. Explicit fields exposed two htsim bugs.**
- Tag collision: walk the figure. Message A has sequence 12345 (five digits), message B has chunk 10; glued together, both give the same tag. htsim matched on that one number, so it could pair a receive with the wrong send without any error. Now the five fields are compared separately, and a message that never matches stops the run.
- Wrong GPU: upstream used the sender's GPU index on both ends, so the wrong network endpoints were simulated. The new `peer_gpu_id` field had no place in the old trace.
- Point: these bugs were invisible while the information was hidden in other fields.

## Step 2: JIT decoding

**12. Title slide.** Reading: a flexible format must not be slower.

**13. Flexibility has a cost at read time.**
- With the first generic decoder, decoding was 40–47% of the simulation time on broadcast and dissemination.
- alltoall shows 2% because message matching dominates there.
- The generic decoder was slow because every field went through a `std::variant` and its own assignment function call.

**14. Build the decoder once, run it for every node.**
- Sequence diagram: setup once (map the file, check bindings), then repeated `read_node` calls.
- The decode plan is the bridge: one step per field the simulator needs.
- A differential test checks every runner against the exact decoder on random layouts and records.

**15. Compiled runners hard-code the layout.**
- In the generated code, every number is a literal, so the compiler emits a few shifts and masks.
- `jit` costs about 340 ms the first time and is cached after that. On macOS most of this is loading the new library, not compiling it (64 ms compile and 255 ms first load in an earlier measurement).
- `orc` compiles in memory in about 2.5 ms, but loading LLVM makes every run start about 9 ms later than `plan`. None of our benchmark traces is large enough for it to pay off in a complete run.
- The interpreter is the fallback.
- When only decoding, `jit` is about 2× faster than the interpreter and within 6% of code compiled ahead of time, so decoding is no longer the bottleneck.

## Step 3: Parallel conversion

**Title slide.** The layout depends on every rank, so conversion takes several passes; this step makes every pass use all cores, whatever the trace looks like.

**Why conversion reads the input several times.**
- Records already written can't be widened (tags 0–7 fit in 3 bits until a later rank uses tag 1000), so the layout comes first, and conversion reads every rank several times.
- Each pass is a loop over independent ranks, so it can run in parallel.

**Different ways to read the input.**
- Every pass needs every rank; how it gets them is the reading mode: parse in every pass, parse once into a temporary file, or scan once into columns in memory or on disk.
- The default chooses automatically and falls back only when it must: to disk if the columns would exceed `--memory-limit`, to parsing once if the scan can't read the input, to parsing in every pass if the temporary file can't be written.
- All produce byte-identical output.

**Old approach: parse in each pass, one rank per thread.**
- Example: parse-each-pass on Llama. Every pass parses again and gives each thread a rank, so the four ranks keep four of 12 cores busy, pass after pass. (Parse once does this only in its first pass.)

**Ideally: tasks of similar size.**
- Large ranks are cut into several tasks, small ones grouped into one, and an atomic counter divides them among the threads; whole ranks fail for Llama (4 ranks) and sparse_64k (65,536 tiny ranks) alike. A rank is written once its last task is done, in rank order (the "written" row).
- Threads take the next task from one atomic counter, so tasks start in rank order; the thread that completes the next rank writes it, so nobody waits.
- But the text can't be cut like this.

**What keeps us from cutting inside a rank?**
- Example: rank 0 has five nodes, and we want a second thread to start at node 3.
- To plan the cuts we need the node count, but in the text it is only known at the rank's end.
- The thread must find where node 3 starts, but lines differ in length, so everything before must be read.
- Node 3's dependency names l3, a label defined before the cut, so the thread can't tell which node it is.
- So the ranks must first be turned into a structure we can index, with node counts up front, every node findable directly, and dependencies as node indices.

**Approach 1: parsing once into a temporary file.**
- Threads parse whole ranks in parallel. Each encodes its ranks into its own buffer, offset-encoded over the rank's own value ranges, and appends full buffers to the temporary file; a table notes where each rank landed.
- Later passes read the ranks in place through a memory mapping instead of parsing again, which is much faster (0.4 and 0.2 s instead of about 2 s each, if asked), and since each rank's node count is known and it can be read from the middle, they cut the ranks into tasks.
- Parsing is kept because the scan only reads the common forms of GOAL, one statement per line; the parser reads all of GOAL and reports errors exactly. Parsing in every pass remains as the last resort, without disk.

**Approach 2: scanning the text into columns.**
- With the temporary file, the later passes are quick, but building it is slow (2.1 s for Llama), because parsing goes rank by rank.
- The scan parallelizes even this first pass across the whole trace, split by line instead of by rank (0.39 s). Each green step runs one thread per item, on CPU threads or the GPU (the legend).
- Count line ends, prefix sum, record line ends, classify lines, index the ranks (serial, like the prefix sum), collect the operations, map labels to operations, resolve the labels. Each green step runs one thread per item, on CPU threads or the GPU.
- If asked: input the scan can't read (two statements on one line, invalid input) is parsed once instead, and the parser reports any error.
- The next slides follow one example: two ranks; rank 0 sends 8 bytes to rank 1, then computes after the send.

**Steps 1–3: find where each line ends.**
- Chunks are how the line steps run in parallel: each thread takes a chunk of text.
- Step 1 only counts each chunk's line ends (the red ticks): a chunk can't know yet where in the array its line ends belong, as that depends on the chunks before it.
- Step 2, a serial prefix sum over the counts, gives each chunk its first line number.
- Step 3 reads each chunk again and writes the byte offset of every line end into one array, from that first line on (the dashed arrows), so no two threads write the same entry.

**Step 4: what each line holds.**
- The result of steps 1–3 is each line's end, so each line's text is known. One thread per line classifies it by its first words.

**Step 5: find which rank each line belongs to.**
- A line's rank depends on the rank lines before it, so one thread walks the kinds in order. It also checks the structure.
- It collects three tables: each operation's line and rank, each dependency's line and rank, and each rank's first operation. If asked what for: the later steps read these lines, look up labels within the right rank, and turn operation numbers into node indices.
- It only reads one byte per line: 13 million lines of Llama in 28 ms.

**Step 6: collect all operations.**
- Step 5's operations table says where each operation's line is, so one thread per operation reads its line on its own, into one column per field.

**Step 7: map labels to operations.**
- Step 8 resolves all dependencies at once, but labels overlap between ranks, so a hash table maps each rank and label to the operation it refers to. Slots are claimed with compare-and-swap; on a collision (right), the losing thread tries the next slot.
- The table maps a key, rank and label, to a value, the operation. The key isn't stored: a lookup reads the slot's operation, compares its rank and label, and tries the next slot until they match. An empty slot means the label is undefined; a key found twice while inserting is a duplicate label. Either way the input is parsed instead.

**Step 8: turn labels into node indices.**
- One thread per dependency looks up both labels in the label table (marks 1 and 2). Operations are numbered across the trace, but the output stores a node's position in its rank, so the rank's first operation is subtracted (mark 3).

**Next steps.**
- The passes are the same as before: statistics, dictionary values if needed, writing. But each reads its ranks from the columns instead of parsing, and cuts them into tasks on all cores.
- Only small parts stay serial: merging statistics, choosing the layout between passes, appending finished ranks in order.
- If asked for numbers: Llama converts in 0.76 s on the laptop (original converter 6.5 s, parsing once 2.7 s); on a cluster node at a 1 GiB limit the disk scan takes 5.5 s and 0.19 GB, parsing once 17.4 s. Conversion is 0.5% of the pipeline.

**When the columns don't fit: scan to disk.**
- Both rows read the same GOAL text from disk; they differ in where the scan's result goes.
- Problem: the columns of the whole trace, plus the line ends and the label table used to build them, are in memory at once, about the size of the text (0.86 GB for Llama).
- Solution: scan one window of at most 16 MiB at a time, append its columns to temporary files, and let the passes read them back. Only the current window and the labels of ranks still open stay in memory, since a label only names an operation of its own rank.
- Trade-off: 0.19 instead of 0.86 GB for Llama, about 18% slower, mostly from writing the columns to the files and reading them back.

## Step 4: Lazy decoding

**20. Title slide.** Simulating: decode a node only when it runs.

**21. Where the simulator spends memory.**
- Top row: counters are decremented inside the mapped file. The mapping is private (so the file stays reusable), so each written page is copied (4 KiB). Ready nodes are kept as 80-byte decoded copies.
- Bottom row: counters go into an array (4 B/node), ready nodes are 4-byte indices, and each node is decoded once, when it runs.

**22. Implementation.**
- The whole change is this loop. The +1 trick: 0 means "not read from the file yet", so no startup pass over the file is needed.
- Same reader, so it works for both formats and every decoder. Opt-in flag.

**22b. One counter, three meanings.**
- Walk the table: 0 = not read from the file yet, k+1 = k dependencies still open, 1 = ready.
- Walk the example left to right: the first release reads 3 from the file and stores 4. That release is itself one of the 3 dependencies finishing, so it decrements at once to 3 (2 open). The brace marks that both steps happen in one release. Two more releases reach 1, and the index goes to the ready list.
- Why: the array starts zero-filled without touching the file, and each count is read exactly once. Storing +1 frees the 0, so there is no second flag array.
- A release at 1 means more releases than dependencies: corrupt trace, error.

**(No slide) Say before leaving the counter slide:**
- The full `-v` event log is identical in both modes, not just the final time. Checked on dissemination, ResNet and ring traces (14.7M–72.8M log lines), both formats.
- The file is never written, so concurrent runs can share it.
- Cost: 4 B/node up front (about 4 GB at a billion nodes), still much less than the copied pages.
- `--save-mem` is rejected together with `--lazy-decoding`. That's a fact, not a trade-off: `--save-mem` exists only to write counters back into the file, which lazy mode never does.

## Correctness

**(No slide) Say before the bug slide: same results as the original LogGOPSim.**
- The per-step slides each said "identical"; this is the overall evidence.
- One-off audit against the original: 1,480 schedules (60 Schedgen collectives, 1,420 random graphs), four network parameter sets each. Byte-identical legacy files, identical times in all 5,920 simulations.
- Decoders: a differential test with 300 random layouts and 2,000 records each; every runner must accept exactly what the exact decoder accepts.
- Robustness: 2,000 randomly corrupted files never crash; clean under AddressSanitizer and UBSan.
- "Identical" holds everywhere except one case where the original is wrong, which is this slide.

**A bug in the original LogGOPSim** (slide 29).
- Walk the trace: rank 0 sends 8 B (eager, below S = 64 KiB), so its send completes at once. Rank 1 computes for 100,000 and only then posts a 100,000 B receive, so the message is already waiting as unexpected.
- The original (upstream `76451de`, `src/LogGOPSim/LogGOPSim.cpp:370`) checks `elem.size > S`, and `elem` is the receive there. So it takes the rendezvous branch, completes rank 0's send a second time and moves rank 0's clock to the receive time. Result: 100,000 instead of 1,700. Its counter decrement (`Parser.hpp:685`, `(*dep_cnt)--`) has no check, so the extra decrement underflows silently.
- The original contradicts itself: the sender (`:328`) and the receive-posted-first path (`:447`) both decide by the message size.
- Fix: `matched_elem.size > S`, the message. Regression test: `tests/integration/test_simulation_equivalence.py:147`.
- Does it happen in practice? Not in generated collectives, where send and receive sizes match. But when Schedgen converts a recorded MPI run (`src/Schedgen/process_trace.cpp:618`), a receive gets the posted buffer size (`count × type size`), not the size that arrived. MPI allows a larger buffer, so a recorded trace can hit it. We have not seen it in a real trace ourselves.
- The 1,480-schedule audit excluded this case.

## Simulator audit: five more bugs (Alexander)

Slide numbers in this section match the current PDF (43–53). About 7 minutes: 40 seconds per bug slide, 30 per fix slide. If time is short, show bugs 1–3 with their fixes and only name bugs 4 and 5 ("silent cycles, unsigned wraparound; details in the backup").

Times are in ns with the default parameters: L = 2,500, o = 1,500, g = 1,000, G = 6, O = 0, S = 65,535. Line numbers are in `src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp`.

**43. Title slide.**
- After the eager/rendezvous bug, we audited the simulator itself: read the code, list suspicious spots, and write a small GOAL trace for each one that makes it visible.
- All five bugs give the same numbers in upstream (`76451de`), master and Mischa's branch. None comes from our changes, and our speedups compare equal (buggy) behaviour, so the benchmark results still hold.
- The audit is a script that can be rerun (`audit/run_all.sh`). It records today's outputs, so a fix shows up as a reviewed change in the expected results.

**44. Bug 1: the order of ready operations is left to chance.**
- Rank 0 has 15 sends and 15 receives, all ready at time 0. Each batch of ready operations is sorted with `gnp_op_comp_func`, which compares only the type, so it only groups sends, receives and calcs.
- `std::sort` is not stable. libstdc++ uses insertion sort up to 16 elements, which happens to keep the order. Above 16 it switches to introsort, and operations of the same type come out in an arbitrary order: rank 0 sends to 2, 1, 15, 14, …, 3.
- A control trace with 8 sends and 8 receives (16 operations) gives the same result with both sorts. On macOS (libc++), the same trace can give yet another result.
- The deadlock: in Schedgen's `allreduce_ring` and `allreduce_recdoub`, every receive is ready at the start, all with the same source and tag. Posted in scrambled order, an early message matches a late receive, whose dependent send has to wait for earlier rounds, and the ring stops. We first took these as broken workloads; the cause is the simulator. Ring already deadlocks at 16 ranks.

**45. Fix 1: `std::stable_sort`.**
- Both places: `:227` (the roots at startup) and `:525` (each batch released during the run). Operations of the same type then keep the order they became ready in, which for roots is the order in the file.
- This one is measured: a build of master with only this change completes every Schedgen size we tried (table).
- Results change only for traces where more than 16 operations become ready at once, and those were arbitrary before. Not merged yet.

**46. Bug 2: a dependent on another CPU starts too early.**
- A calc is marked done when it starts (`:286–287`), and so is an eager send when it is issued (`:333`). Its dependents are then scheduled at their own CPU's clock (`:541–549`).
- On the same CPU, that clock is already past the end of the prerequisite, which hides the problem. On another CPU, the clock can still be at 0: `b` runs from 0 to 100 while `a` runs until 5,000.
- Second example: a receive on CPU 0 and a 10,000 calc on CPU 1 that requires it give 10,000 instead of 15,542.
- Standard Schedgen patterns use only CPU 0 and NIC 0, so they are not affected. Any trace that uses `cpu` or `nic` is.

**47. Fix 2: a dependent starts when its prerequisite ends.**
- `check_hosts` carries, for each host, the time the operation it finished ends. Released operations start at the later of their CPU's clock and that time. The slide shows the calc case; sends and receives pass their own end times.
- Expected after the fix: 5,100 and 15,542.
- Not applied, because it changes the model: results change for every trace with several CPUs. The team, and ideally Timo, should agree first.
- If asked about `irequires`: those dependents are released when an operation starts, so they should keep using the start time, not the end.

**48. Bug 3: rendezvous frees the sender on the wrong CPU.**
- 100,000 B is above S, so this is a rendezvous message: the send is only complete when the receiver posts its receive.
- The message reaches rank 1 at 4,000, while it computes, and waits in the unexpected queue. At 50,000 rank 1 posts the receive and matches it.
- The code then frees the sender and raises its clocks to 50,000 (`:389–390`), but indexes them with `elem.proc`, the receiver's CPU, which is 0. Rank 0's `l2` runs on CPU 1, whose clock is at 1,500, so it runs from 1,500 to 1,510.
- Rank 0 is reported at 50,000 only because CPU 0 was raised. Correct: `l2` runs 50,000–50,010.
- Upstream knew this part was fragile: the comment at `:379–388` calls it "ugly" and warns against changing it without thinking.

**49. Fix 3: remember the sender's CPU with the queued message.**
- `ruqelem_t` gets `proc` and `nic`. A message stores the sender's values when it goes into the unexpected queue; the match then raises the right clocks. Expected: 50,010.
- The other path, where the receive is posted first (`:465`), already uses the sender's index, because there `elem` is still the message.
- Still open, and a model change: an arriving message is charged to the receiver at once (`:427`, `:431`), on the sender's CPU index, before any receive is posted. In this trace rank 1 pays for the 100,000 B from 4,000 to 605,494 on CPU 1, although a rendezvous only moves the data after 50,000. Decide it together with fix 2.

**50. Bug 4: operations in a cycle never run, silently.**
- `a` and `b` each wait for the other, so their counters never reach 0. `c` runs, and the run ends when the event queue is empty.
- The final check (`:579–600`) only looks for leftover messages in the queues. Operations that never became ready are not noticed, and their time is simply missing.
- Output: `Host 0: 5000`, no warning. With `a requires a` and a 10 ns calc, rank 0 is reported at 10.
- In practice this means a mistake in a generated or hand-written trace gives a runtime that looks plausible.

**51. Fix 4: check that every operation ran.**
- Count in `RankSchedule::MarkNodeAsDone` and compare with `GetNumNodes()` at the end, like the queue check. On a mismatch, report it and don't print the times.
- The count is exact because each operation is marked done exactly once: a calc at `:287`, an eager send at `:333`, a rendezvous send at `:376` or `:453`, a receive at `:398` or `:474`.
- A nicer version names the operations that never ran.

**52. Bug 5: times wrap around.**
- Sizes and times are `uint64_t`. For a 0-byte message, `size - 1` wraps to 2^64 − 1, and multiplied by G = 6 that is −6 modulo 2^64.
- The message arrives at 4,000 (o + L), and the receiver is charged o plus the bytes after the first: 4,000 + 1,500 − 6 = 5,494. A 1-byte message gives 5,500.
- Schedgen writes 0-byte messages when `--datasize` is not given, so it is small per message but systematic.
- Second trace: 18,446,744,073,709,551,000 is 616 below 2^64. Adding 1,000 wraps around to 384.

**53. Fix 5: charge no bytes for an empty message, reject overflow.**
- `rest = max(size, 1) − 1` at the four places that charge bytes (`:309–310`, `:431–432`). The timeline output at `:471–472` has the same expression, but it only affects the visualization.
- Overflow: reject a calc whose end does not fit, here or already in the converter. A trace that large is a mistake, so an error is better than a result.
- Smaller things the audit found, if asked: tag 4,294,967,295 on a send equals the any-tag wildcard; a receive smaller than its message is accepted without a warning.

**Questions about the audit.** Prepare for:
- Do these bugs change our benchmark numbers? (No. Every build has the same simulator logic, so the original and ours give the same, equally wrong, times. The speedups compare like with like.)
- Why not just fix them? (Fixes 1, 4 and 5 are small and local. Fixes 2 and 3 change what the model predicts, so the team, and ideally the original authors, should agree first. Only fix 1 is measured so far.)
- How sure are the "correct" values? (Worked out by hand under the LogGOPS model for each small trace. Only fix 1 has been run.)

## Benchmarking study (Joshua)

Slide numbers in this section and below match the PDF (slide 54 is the "Benchmarking study" title). About 10–11 minutes in total. If time is short, skip 59 (workloads), 60 (first conversion result) and 65 (reading on the GPU), and go from 64 to the summary cards on 66.

Two studies: slides 55–60 compare the original with the new format and lazy decoding; slides 61–65 compare the new converter (step 3) with the one before it, and look at the GPU.

**54. Title slide.** Every branch measured on one harness, against the unmodified original.

**55. How we measured.**
- Five builds straight from their branches: the original (last upstream commit), master with the new format and all decoders, the lazy-decoding branch and the parallel-conversion branch. Same compiler and flags; the harness checks that the flags are identical.
- Seven generated workloads that look like real HPC and ML traffic. Sizes go up to 10^8 nodes (a 4.6 GB legacy file).
- Method follows Hoefler & Belli (SC'15): report medians with confidence intervals, repeat until the 95% CI is within ±5%, interleave configurations randomly so drift hits all of them equally.
- Every configuration is first checked against the original: same simulated times and the same per-operation timeline (`-V`). No speedup is counted for a wrong result.

**56. 10^8 nodes: up to 1.36× faster.**
- Read the table top to bottom: new format with the interpreter barely differs from the original; the compiled decoders give about 10%.
- The big jumps come from the restructured reader on the legacy file (1.22×) and lazy decoding (1.36×), not from the format.
- Grey numbers are within 5%. Why 5%: the same source built with and without our timing hooks differs by 5% with non-overlapping CIs. That is code layout (Mytkowicz et al., ASPLOS'09), so we don't claim gaps that small. Switching the timing on and off in the same binary changes only 0.2–0.7%.
- The jit with an empty cache is as fast as the cached one here: the 241 ms compile is 0.5% of a 48 s run.

**57. Lazy decoding: memory.**
- "Non-reclaimable" means anonymous memory: the kernel can't drop it, only swap it. Clean file pages can simply be dropped and re-read.
- The original decrements counters inside the private mapping, so every touched page of the 4.6 GB file becomes a private copy: 3.7 GB. The new format copies less because the file is 3× smaller. Lazy never writes the file; what remains is the counter array (4 B per node = 0.4 GB).
- Right table: 8 simulations of the same trace at once. The file pages are shared, so lazy needs 0.31 GB in total against 3 GB for the original, and it has the highest throughput.
- If asked why lazy's total RSS (1.9 GB) is higher than the new format's (1.5 GB): RSS also counts the clean, shared file pages, and lazy keeps the counters separately instead of inside the file pages.
- `--save-mem` gets the original to zero anonymous memory, but it writes into the trace (the file can't be reused) and takes 950k major page faults.

**58. When does compiling the decoder pay off?**
- Right table: decoding alone. The jit is 1.7× faster than the interpreter, but still slower than reading legacy records (57 vs 41 ns). These numbers include both dependency lists and a trace far larger than the cache, so they are higher than the 12–18 ns on the JIT slide (21).
- The compile with an empty cache costs 241 ms. Divide by the per-node saving over the interpreter: the jit pays off after 6.4M nodes (7.8M in dependency order).
- The left plot measures it end to end: the jit with an empty cache overtakes the interpreter at 8.0M nodes. Model and measurement agree.
- Practical rule: small traces use `plan` (or a cached jit); large ones the jit.

**59. Workloads and scale.**
- Left: the gains depend on how much time goes into decoding. Allreduce and pipeline gain 10–22% with the jit; where message matching dominates (alltoall, MoE, data-parallel), everything is within noise.
- Right: with 8 ranks the new format is 11% slower with the interpreter; from 512 ranks on it is 7–17% faster. We haven't profiled the cause of the 8-rank case yet.

**60. First result: conversion had become the slowest step.**
- Complete `txt2bin` runs (both passes) on a 1.35 GB GOAL file.
- One thread: the new format takes 2.5× as long as the original (two passes plus packing).
- 16 threads: legacy output is 3.3× faster than the original, but the new format only gains 1.65× because pass 2 is still sequential (Amdahl). This was the state before step 3; the next slides measure what step 3 changed.
- The parallel branch maps the whole input: 0.8–1.3 GB peak memory instead of 45 MB.

**61. The new converter is 6× faster.**
- Before = master, which parses one rank per thread in both passes. New = the scan from step 3, the converter's default now.
- Read the chart from the top: vLLM has 2 ranks, so before, only 2 of 8 threads had work. The scan doesn't care about ranks: 11.9× faster. With 64 ranks (stencil) it is still 7.2×.
- The table covers 20 traces, 13 of them recorded by ATLAHS (Llama, Grok, MoE, vLLM, MILC, LULESH, ICON, …). Smallest gain: 1.9× on a trace of 17,000 nodes that takes 20 ms anyway.
- Not only the scan helps: parsing once into a temporary file is already 3.1× faster than before.
- Checked: all ways of reading write the same bytes, and simulations match the original on 27 traces, up to 1M nodes including the per-operation timeline.

**62. Worst-case memory of the converter.**
- This was Timo's question: which dimension makes memory grow? We varied one at a time: nodes, ranks, dependencies, value ranges, custom fields, rank sizes.
- Before: only the largest ranks matter. With 32,768 small ranks it needs 1 MB, with 2 large ones 0.5 GB for 2.3M nodes.
- New, in memory: only the total size matters, plus 8 B per node for every custom field.
- The default limit is a quarter of the RAM. The 5·10^7 trace crosses it here, so the default already scans to disk and needs less memory than before.
- If asked why the 256 MB limit is faster there (14.8 vs 16.9 s): with less memory the converter drops two dictionaries of 781,000 values each. They saved nothing, because the record is padded to whole bytes anyway.
- What stays unbounded when scanning to disk: the labels of the rank being read, so one huge rank still costs memory.

**63. The same recording in other trace formats.**
- Same Llama 7B run, published by ATLAHS as both Chakra and GOAL. We measured one GPU's Chakra file (290,224 nodes) and multiplied by 16.
- Say it fairly: the two store different things. Chakra keeps "allreduce" as one node with all PyTorch metadata; GOAL holds the sends and receives NCCL used. Each is right for its simulator.
- The fair size comparison is the last bullet: our converter writes the same GOAL schedule as Chakra, with only what GOAL holds. It also can't express GOAL's start-to-start dependencies (`irequires`).
- After xz all formats are similar (0.2–4.3 B per node). Our advantage is that node i can be read directly, without unpacking the file first.

**64. Every conversion pass on the GPU.**
- Timo asked whether the file can be created on the GPU. Yes, completely, and with the same bytes.
- Walk the bars: `scan-gpu` (Mykhaylo's, in the converter) makes the scan fast, but it has to start CUDA, copy the columns back, and passes 1–3 still run on the CPU.
- Bottom bar: the columns stay on the GPU. It computes the statistics, builds the dictionaries and dependency lists, and packs the records. CPU threads no longer matter: 1 and 8 threads give the same time.
- Still on the CPU: finding each line's rank (step 5, serial), writing the header and the file. The bars leave out the last 50 ms (exit).
- Biggest part now: 0.42 s to start CUDA, 31–47% of the conversion. We expect less on bare Linux; the cluster runs will show it.
- In one piece, text and columns must fit into GPU memory: about 6·10^7 nodes in 8 GB. Larger traces go through in batches of whole ranks, which works because a label only names nodes of its own rank. Columns wait in temporary files until the statistics of all batches are known.
- Numbers for that (3D stencil, 8 GB GPU, 16 GB of RAM, 8 threads, medians of 3 runs): 8.1 GB of text in 12 s against 38 s for the scan to disk, or 24 against 42 s when the text isn't in the page cache; 16.2 GB in 58 against 95 s. The single largest rank must still fit into the GPU's memory.
- Checks: 193 for the conversion in one piece, 300 including the batches; file and report are identical in all of them.

**65. Reading the trace on the GPU: the smaller file wins.**
- A separate benchmark: it copies a whole trace to the GPU and decodes every node. LogGOPSim doesn't use it, because its event loop needs one node at a time.
- The point is the swap between the columns: the CPU is limited by instructions, so the fixed 39-byte record wins; the GPU is limited by the copy over PCIe, so the packed record wins.
- Shows that a second reader can use the header: the GPU code generates its decoder from it, without knowing LogGOPSim.

**66. What the study shows.** Read the four cards. Next: the same measurements on the ETH student cluster (bare Linux, x86 and aarch64 GB10), where we can evict the page cache and enforce memory limits. Prediction to state: the copy decides, so the RTX 5060 Ti (8 PCIe lanes) could lose to older cards with 16 lanes, and the GB10, which shares memory with its CPU, should gain most. Under WSL the memory-limit runs completed even with a limit below the original's footprint, so the limit evidently wasn't enforced; we don't report them.

## Outlook

**67. Outlook.**
- Next: automatic decoder choice, the benchmark study on the ETH student cluster, and simulating a trace larger than main memory. Conversion is tested beyond RAM: 16.2 GB of text on a PC with 16 GB, with the scan to disk and on the GPU. For the simulation, lazy decoding keeps the trace pages droppable, but we haven't run it beyond RAM.
- Memory limit: the converter takes a quarter of the machine's RAM by default. A cluster job often gets less than that, so the job could be killed; it should read the job's limit instead.
- GPU: the prototype works on one machine. Open: other GPU generations, the 0.4 s to start CUDA, and merging it into the converter.

**68. Who did what.** Read it briefly.
- Joshua, in one sentence: built the benchmarking suite that all measurements come from, ran both studies, profiled the simulator, the converter and the GPU scan, and wrote the CUDA programs.

**69. Questions.** Prepare for:
- Why isn't lazy decoding the default? (It could be. It's opt-in so that default behaviour doesn't change.)
- Which decoder should be the default? (Short runs: interpreter or templated; long runs: `jit` or `orc`.)
- What if the counter array doesn't fit? (4 B/node. A trace that large is already tens of GB on disk. It fails at startup, not mid-run: `bad_alloc`, or the OOM killer on Linux.)
- Why not keep all ranks in memory instead of parsing twice? (Large schedules don't fit. A temporary binary file is a prototyped alternative.)
- Why WSL and not bare metal for the study? (It was the machine available before today. The harness records the environment and flags runs with background load; the cluster runs repeat everything on bare Linux.)
- Are the synthetic workloads representative? (They follow the communication patterns of real HPC and ML jobs, but they are generated. The second study adds 13 recorded ATLAHS traces, and they confirm the results.)
- Does bug 4 (cycles) happen in practice? (Yes: two of the 13 published ATLAHS traces, MMaDA and vLLM, contain dependency cycles inside a rank, so they can't finish in any simulator. We only use them for conversion.)
- Why isn't the GPU conversion the default? (It needs a CUDA GPU, and it is a prototype on a copy of the converter. Below about 1.5M nodes, starting CUDA alone takes longer than the whole conversion on 8 CPU threads.)
- What is the latency sweep on the "Who did what" slide? (One simulation is recorded and replayed on the GPU for 1,024 network latencies, in 6–760 ms for 12 of 14 traces. It is exact at the recorded setting, but up to 35% off on recorded traces at 40 times that latency, because messages would then arrive in another order. Three ordinary simulations with straight lines between them are more accurate on almost every recording, so we recommend those.)
- Why does the new format lose at 8 ranks? (Not profiled yet. The legacy file through our reader is faster at every rank count, so the cost is in decoding the packed records, not in the restructured simulator.)
