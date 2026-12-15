# Presenter notes: `final-presentation.tex`

The final talk about the whole project: **30 minutes**, slides 1–45. Slides 46–55 are backup for questions. Slide numbers match `final-presentation.pdf`.

**The thread through the talk:** LogGOPSim's trace format was closed and wasteful. We made it describe itself, and then made sure that nothing got slower: converting, reading and simulating all got faster. Along the way, explicit fields and our tests turned up eight bugs.

## Timing

| Part | Slides | Time | Ends at | Suggested speaker |
|---|---|---|---|---|
| Title, motivation | 1–6 | 4:00 | 4:00 | Mykhaylo |
| Format & decoding | 7–20 | 9:25 | 13:25 | Mykhaylo (7–10, 14–20), Samuel (11–13) |
| Simulator changes | 21–25 | 3:20 | 16:45 | Mykhaylo (21–24), Alexander (25) |
| Benchmarks | 26–34 | 5:50 | 22:35 | Joshua |
| Bug reports | 35–41 | 4:40 | 27:15 | Alexander |
| Conclusion, outlook, team | 42–45 | 1:40 | 28:55 | anyone |

About one minute of buffer. The speaker column follows "Who did what" (slide 44); change it as you like.

**If you run long**, skip in this order (each saves 40–50 s):
1. Slide 16 (why we can't cut inside a rank): say the one-line conclusion on slide 15 instead.
2. Slide 19 (steps 7–8): say "the remaining steps classify lines, find their rank, and turn labels into node indices with a lock-free hash table".
3. Slide 33 (file size): give the one number, "2.6× smaller than the original binary with eight more fields", on slide 10.
4. Slide 41 (bugs 7–8): name them from the overview table on slide 36.

Times below are targets, not limits. Numbers are in ns of simulated time unless said otherwise; default LogGOPS parameters: L = 2,500, o = 1,500, g = 1,000, G = 6, O = 0, S = 65,535.

---

## Part 1: Motivation (4:00)

**1. Title (0:20).** Names, supervisor. One sentence: "We made LogGOPSim's trace format describe itself, and then made every stage that touches it faster."

**2. Part 1 title (0:10).** Point at the roadmap: five parts, this is the order of the talk.

**3. LogGOPSim in one slide (1:00).**
- LogGOPSim predicts how long an MPI program runs. Input: a GOAL schedule, per rank a dependency graph of sends, receives and computations. Output: the finishing time of every rank; the maximum is the predicted runtime.
- Walk the diagram: `txt2bin` parses the text and writes the binary in one pass, one rank at a time. Every simulation then maps that binary and reads it.
- The reader lives inside the simulator (`Parser.hpp`) and hard-codes the byte offsets.
- Other tools consume the same files: ATLAHS generates GOAL from recorded AI training runs and replays it in htsim. That's where the format hurts most (slide 5).

**4. The problem: a fixed 39-byte record (1:00).**
- Every node takes 39 bytes, whatever the values. Most traces need 2–4.
- Closed: there's no place for extra information, such as which GPU a message belongs to.
- Hard-wired: every simulator needs its own copy of the byte offsets.

**5. In practice: information hidden in other fields (0:45).**
- ATLAHS needs to know, per message, five IDs (communicator, channel, chunk, sequence, kind). It glues them into the tag as decimal digits.
- Stream and GPU go into `cpu` and `nic`, which ATLAHS doesn't otherwise use.
- Nothing in the file says so. The simulator has to know the convention, and a wrong guess gives wrong results without an error. We'll come back to this in the bug part: it did go wrong (bugs 1 and 2).

**6. Project goals (0:45).**
- Read the four goals from the project description and the right column: where each one is answered in the talk.
- "Beyond the brief": conversion on all cores and on the GPU, lazy decoding, and the audit. They follow from the description's wish that the format should "ideally improve rather than degrade performance", and goal 4 lists memory as a dimension.
- The highlight is the thread of the talk: the new format must not cost anything.

## Part 2: Format & decoding (9:25)

**7. Part 2 title (0:10).** Two halves: what the file looks like, and how it is written and read fast.

**8. The header describes every field (0:50).**
- Walk the field descriptor: kind (standard or custom), value type, width in bits, wildcard, position, base, maximum offset, field ID, encoding, and the dictionary if there is one.
- Records still have a fixed size within one file, so node *i* is at a known offset: no scanning, the same property the legacy format had.
- A new magic number distinguishes the formats. Legacy files go through the same reader (slide 22), so nothing old breaks.

**9. Each field gets only the bits it needs (0:50).**
- Offset (left): the header stores the smallest value, the base; each record stores value − base. All values equal means offset 0 always, so the field takes 0 bits.
- Dictionary (right): for few values far apart, e.g. sizes 1 and 1,000,000. Offset would need 20 bits; a dictionary of two entries needs 1.
- `auto` decides per field. It estimates the number of distinct values with HyperLogLog (4 KiB per field, sketches of different threads merge exactly), and picks a dictionary only if the bits it saves on the records exceed its size in the header.
- Result: records of 2–15 bytes instead of 39 on all our traces. 15 bytes is a trace with random 64-bit sizes and tags.

**10. Custom fields, declared in one file (0:40).**
- This is goal 1's "extensible": a name and a type in `txt2bin.toml`. No code change in the converter or the reader.
- The converter infers range, bit width and encoding exactly as for standard fields.
- Before/after: the same ATLAHS send. The tag no longer encodes anything; each ID is its own field.
- Renumbering: fields that are only compared for equality (the five message IDs) can be replaced by 0, 1, 2, … The converter never chooses this itself, because only the simulator knows whether equality is all it needs; the configuration file can.
- Even with all eight extra fields, the recorded Llama trace is 63% smaller than the legacy file (240.6 → 89.7 MiB).

**11. Flexibility has a cost at read time (0:40).** *(Samuel)*
- With the first, generic decoder, decoding was 40–47% of the whole simulation time on broadcast and dissemination.
- Why: bit positions are only known when the file is opened. For every field of every node, the decoder looked up the field's metadata, passed the value through a `std::variant`, and called an assignment function.
- alltoall shows 2% because message matching dominates there.
- That's goal 3: specialize the decoder at run time.

**12. Build the decoder once, run it for every node (0:40).**
- Once per file: the header plus the simulator's bindings (which fields go into which struct members) become a decode plan, one step per field the simulator needs. Fields the simulator doesn't bind are never touched.
- Per node: a runner applies the plan. Runners differ only in how: interpreted, templated, or compiled.
- A differential test checks every runner against the exact decoder on 300 random layouts with 2,000 records each.

**13. Compiled runners hard-code the layout (0:50).**
- Left: generated C for one trace. Every position and mask is a literal, so the compiler emits a few shifts and masks per field.
- `plan` is the interpreter: the default and the fallback when no compiler is available.
- `jit` compiles with the system `cc` and caches the library by layout. First run 240–340 ms (machine-dependent), then cached.
- `orc` compiles in memory with LLVM in about 2.5 ms, but loading LLVM delays every start by about 9 ms.
- Safety: only numbers from the header go into the generated code, never strings, so a malicious trace can't inject code.
- Decoding alone, `jit` is about 2× faster than `plan` and within 6% of code compiled ahead of time. Slide 30 shows when that pays off in a complete run.

**14. Converting: the layout must be known before writing (0:40).**
- Records already written can't be widened: if the first ranks have tags 0–7 (3 bits) and a later rank uses tag 1000, everything would have to be rewritten. So the layout comes first.
- Pass 1 collects statistics (min, max, distinct-value sketches), pass 2 collects dictionary values if any field needs them, pass 3 packs and writes.
- Our first converter, which parsed the text in every pass, was 2.5× slower than the original on one thread. Each pass is a loop over independent ranks, so: parallelize it.

**15. One rank per thread leaves cores idle (0:30).**
- GOAL ranks are independent blocks, so the first parallel version (OpenMP, Alexander) gave each thread a rank, and merged the per-thread statistics at the end. Min, max and counts merge in any order, so the result doesn't depend on the thread count.
- That works for many small ranks. Recorded AI traces have few, huge ranks: Llama has 4, so 4 of 12 cores work, pass after pass.

**16. Why we can't simply cut inside a rank (0:45).**
- Say we want a second thread to start at node 3 of rank 0. Three things are missing in the text:
  - The node count, to plan the cuts: only known at the rank's closing brace.
  - Where node 3 starts: lines differ in length, so everything before must be read.
  - Which node `l3` is: the dependency names a label defined before the cut.
- So the text must first become a structure we can index. That's what the scan builds.
- (Backup slide 47: an intermediate approach parsed every rank once into a temporary binary file; it is still the fallback.)

**17. Scanning the text into columns, in parallel (0:40).**
- The idea: split the work by line, not by rank. Then the number of ranks doesn't matter.
- Eight steps; the green ones run one thread per item, on CPU threads (`scan-cpu`) or on the GPU (`scan-gpu`). Two small steps are serial (the prefix sum and finding each line's rank).
- The result: one column per field, plus dependencies as node indices. Every pass can now cut ranks into tasks of similar size.

**18. Steps 1–3: find where each line ends (0:45).**
- The text is cut into chunks, one per thread.
- Step 1 only counts the line ends of each chunk: a chunk doesn't know yet where its line ends belong in the array.
- Step 2: a prefix sum over the counts gives each chunk its first line number.
- Step 3: each chunk reads its bytes again and writes the byte offset of every line end into one shared array, from its first line on. No two threads write the same entry, so no locks.
- From now on every line's start and end are known, and each line can be handled on its own. Steps 4–6 (backup slide 48): classify each line, find its rank, parse each operation into the columns.

**19. Steps 7–8: labels become node indices (0:45).**
- Dependencies name labels, and labels repeat across ranks (every rank has an `l1`). So a hash table maps (rank, label) to the operation.
- Threads insert in parallel and claim slots with compare-and-swap. On a collision (right), the losing thread takes the next slot. The key isn't stored: a lookup reads the slot's operation, compares its rank and label, and moves on if it doesn't match.
- Step 8: one thread per dependency looks up both labels. Operations are numbered across the whole trace, but the file stores a node's position within its rank, so subtract the index of the rank's first operation.
- An undefined or duplicate label makes the scan give up, and the input is parsed instead; the parser reports the exact error.

**20. When the columns don't fit: scan to disk (0:40).**
- In memory, the columns plus the line ends and the label table take about the size of the text (0.86 GB for Llama).
- Above `--memory-limit` (default: a quarter of the RAM), the scan works on one 16 MiB window at a time and appends its columns to temporary files; the passes read them back. Only the current window and the labels of ranks still open stay in memory, since a label only names an operation of its own rank.
- `--read auto` picks the fastest mode that works and falls back only when it must. All modes write byte-identical files (checked in about 2,900 conversions in the audit).

## Part 3: Simulator changes (3:20)

**21. Part 3 title (0:10).** The reading side: one reader for every simulator, and less work per node.

**22. One reader for every simulator (0:45).**
- This answers "hard-wired" from slide 4.
- Each simulator declares its node struct and an adapter with bindings: which field goes into which member. LogGOPSim binds six standard fields; ATLAHS binds more of the same file, including its eight custom fields.
- Both adapters share one `TraceReader`, which detects the format by its magic number. Neither simulator's scheduler contains any format code. Legacy files go through the same bindings.
- The scheduler asks for nodes by (rank, index); there is no sequential "next node" call.

**23. Validation before the first node (0:45).** *(Goal 2)*
- When the adapter is created, the reader checks its bindings against the header: missing fields, incompatible types, values that don't fit the member, unsupported wildcards. All are errors before the first node is read.
- Example on the slide: a 2-bit field with base 1000 holds 1000–1003. The stored bits fit into a `uint8_t`, the values don't. Copying would silently give 234 for 1002, so the check uses the decoded range.
- Bottom: ATLAHS on a trace without `gpu_id` refuses to start, instead of guessing. One trace can be read by several simulators, even concurrently, each reading only its own fields.

**24. LogGOPSim, restructured as the first adapter (0:50).**
- Walk the table:
  - The original decoded a full node, including copying both dependency lists into `std::vector`s, three times: when the node became ready, when it started and when it finished.
  - Ours decodes a node once. Starting and finishing read only the one list they need, as a view into the mapped file: no copy, no allocation.
  - Ready-node buffers keep their capacity instead of being reallocated for every batch.
- Result, on the very same legacy file: 1.22× faster at 10^8 nodes, identical output. The gain comes from the simulator, not from the format, which is why it also helps people who never convert their traces.
- Honesty note if asked how sure we are which change gives how much: the attribution is from reading the code and incremental replay benchmarks, not from a full profile.

**25. Lazy decoding: never write the trace (0:50).** *(Alexander)*
- Top row (before): dependency counters are decremented inside the memory-mapped file. The mapping is private, so the file on disk stays unchanged, but every page written gets copied: a long run copies most of the file.
- Bottom row (lazy): counters live in a separate array (4 B per node), ready nodes are 4-byte indices, and each node is decoded once, when it runs.
- The trick: the counter stores "remaining + 1", so 0 means "not read from the file yet". The array starts zero-filled, and no startup pass over the file is needed. (Code: backup slide 52.)
- Opt-in flag, works for both formats and every decoder, and the full `-v` event log is identical. Memory results on slide 29.
- If asked why it is not in the brief: it isn't one of the four goals; it serves "improve rather than degrade" and the memory dimension of goal 4, and it was about 170 lines.

## Part 4: Benchmarks (5:50) *(Joshua)*

**26. Part 4 title (0:10).** One question: does the new format cost anything?

**27. How we measured (0:40).**
- Every build straight from its branch, same compiler and flags; the original (last upstream commit, 76451de) is never modified.
- Seven generated workloads that look like HPC and ML traffic, plus 13 traces recorded and published by ATLAHS. Up to 10^8 nodes (a 4.6 GB legacy file).
- Method after Hoefler & Belli (SC'15): medians with confidence intervals, repeat until the 95% CI is within ±5%, configurations interleaved randomly so drift hits all of them equally.
- No speedup counts unless the result is identical to the original, including the per-operation timeline.

**28. Simulation: up to 1.36× faster (1:00).**
- Read top to bottom: the new format with the interpreter is level with the original (grey). Compiled decoders give 10–11%.
- The biggest steps come from the restructured simulator (1.22× on the legacy file, slide 24) and lazy decoding (1.36×).
- Grey means within 5%: the same source with and without our timing hooks differs by 5% with non-overlapping CIs. That's code layout (Mytkowicz et al., ASPLOS'09), so we don't claim smaller gaps.
- The jit with an empty cache is as fast as the cached one here: 241 ms of compilation is 0.5% of a 48 s run.

**29. Lazy decoding: 10× less non-reclaimable memory (0:45).**
- "Non-reclaimable" = anonymous memory. The kernel can't drop it, only swap it. Clean file pages can be dropped and re-read.
- Original: 3.7 GB of copied pages from the 4.6 GB file. New format: less, because the file is 3× smaller. Lazy: only the counter array, 0.38 GB.
- Right: 8 simulations of the same trace at once. The file pages are shared, so lazy needs 0.31 GB in total against 3 GB, and has the highest throughput.
- If asked: `--save-mem` gets the original to zero anonymous memory, but writes into the trace (it can't be reused) and costs 950,000 major page faults.

**30. When does compiling the decoder pay off? (0:45).**
- Right: decoding alone. jit 57 ns/node vs plan 94 ns; the legacy record is still fastest at 41 ns because it needs no bit unpacking.
- Compilation costs 241 ms. Divided by the per-node saving: break-even after 6.4–7.8M nodes. Measured end to end (left): 8.0M. Model and measurement agree.
- Rule of thumb: small traces use `plan` or a cached `jit`; large traces the `jit`.

**31. Conversion: the scan is 6× faster (0:50).**
- Before = parsing one rank per thread in every pass, which was the state after the first parallel converter. New = the scan from slides 17–19, now the default.
- Read the chart bottom up: vLLM has 2 ranks, so before only 2 of 8 threads had work; the scan doesn't care, 11.9× faster. Even with 64 ranks (stencil): 7×.
- Table: 20 traces, 13 of them recorded by ATLAHS. 2.5× on one thread, 6.1× on eight.
- Dictionaries make files 22% smaller, and simulating them takes the same time. Scanning to disk kept the converter at or below 0.43 GB on every trace (backup slide 49).
- If asked about the original converter: on the 10^7-node stencil it took 12.4 s single-threaded for the legacy format; the scan writes the new format in 2.5 s on 8 threads. Different sessions on the same machine, so treat it as indicative.

**32. Every conversion pass on the GPU (0:40).**
- Timo asked whether the file can be created on the GPU. Yes, completely, with byte-identical output in all 193 checks.
- Bars: `scan-gpu` alone doesn't beat 8 CPU threads, because it has to start CUDA, copy the columns back, and passes 1–3 still run on the CPU. With everything on the GPU: 1.15 s.
- Table: 1.25–2.3× faster than 8 threads, 6–10× faster than one. Starting CUDA is now the largest part (31–47%).
- It's a prototype on a copy of the converter, not merged.

**33. File size: the same recording in other formats (0:40).**
- Same Llama 7B run, published by ATLAHS both as Chakra and as GOAL.
- Ours: 92 MB with dictionaries, 2.6× smaller than the original binary, while carrying eight more fields per node.
- Say it fairly: Chakra stores something else. Each collective is one node, and the simulator picks the algorithm; 91% of its bytes are tensor shapes and operator attributes a network simulator doesn't use.
- Fair comparison (last bullet): the same GOAL schedule written as Chakra is still 1.7–4.4× larger, and its node *i* can't be read without parsing everything before it.

**34. What the benchmarks show (0:20).** Read the four cards. Highlight: where message matching dominates, there's little reading left to save, and every version is within 5%.

## Part 5: Bug reports (4:40) *(Alexander)*

**35. Part 5 title (0:10).** Explicit fields made two htsim bugs visible; comparing our simulator with the original, and then an audit, found six in LogGOPSim.

**36. Eight bugs, all inherited from upstream (0:40).**
- Walk the table quickly; details on the next slides.
- Status: 1–3 fixed in our fork. 4: fix measured. 5–8: fixes written down, not applied.
- Key message: none comes from our changes. Upstream, our master and the converter branch give the same numbers, so the benchmark speedups compare like with like.
- The audit is a script (`audit/run_all.sh` on branch `audit/simulator-converter`). It records today's outputs, so a fix shows up as a reviewed diff in the expected results.

**37. Bugs 1–2: htsim (0:40).**
- Tag collision (left): message A has sequence 12345, message B has chunk 10. Glued together as digits, both give the same tag. htsim matched on that one number, so it could pair a receive with the wrong send, without an error. Now the five fields are compared separately, and a message that never matches stops the run.
- Wrong GPU (right): upstream used the sender's GPU index at both ends, so the wrong network endpoints were simulated. The new `peer_gpu_id` field had no place in the old record.
- Point: these were invisible as long as the information was hidden in other fields.

**38. Bug 3: the protocol is chosen by the wrong size (0:50).**
- Eager vs rendezvous: below S (64 KiB) the sender pushes the data and is done at once; above, it waits until the receiver posts its receive.
- Walk the trace: rank 0 sends 8 B, eager, done at once. Rank 1 computes for 100,000 and only then posts a 100,000 B receive; the message is already waiting.
- On that path the original checks the size of the *receive* (`elem` is the receive there), takes the rendezvous branch, completes rank 0's send a second time and moves rank 0's clock to 100,000. Correct: 1,700. The dependency counter underflows without a check.
- The original contradicts itself: the sender and the receive-first path both decide by the message size.
- Fix: one word, `matched_elem`. Regression test in `tests/integration/test_simulation_equivalence.py`.
- Does it happen? Generated collectives have matching sizes. But Schedgen gives a recorded receive the size of the posted buffer, and MPI allows it to be larger than the message.

**39. Bug 4: the order of ready operations is left to chance (0:50).**
- Rank 0 has 15 sends and 15 receives, all ready at time 0. They are sorted by type only, with `std::sort`, which is not stable.
- libstdc++ uses insertion sort up to 16 elements, which keeps the order by accident. Above that it switches to introsort: the sends leave to ranks 2, 1, 15, 14, …, 3. Rank 0 ends at 103,350 instead of 99,654. On macOS (libc++) yet another result.
- The table is the striking part: Schedgen's ring and recursive-doubling allreduce deadlock, because receives with the same source and tag are posted out of order and match the wrong round. We first thought these workloads were broken.
- `std::stable_sort` (two lines, `LogGOPSim.cpp:227` and `:525`): every size completes. This fix is measured. Results change only where more than 16 operations become ready together, and those were arbitrary before.

**40. Bugs 5–6: several CPUs per rank (0:50).**
- Bug 5 (left): a released operation starts at its own CPU's clock. On the same CPU that clock is already past the prerequisite's end, which hides the bug. On another CPU it can still be at 0: `b` runs 0–100 while `a` runs until 5,000. Reported 5,000, correct 5,100.
- Bug 6 (right): 100,000 B is a rendezvous message. When rank 1 posts its receive at 50,000, the simulator frees the sender and raises its clock, but at the receiver's CPU index (0), not the sender's (1). So `l2` runs at 1,500 instead of after 50,000; rank 0 is reported at 50,000 only because CPU 0 was raised. Correct: 50,010. Upstream's own comment calls this code "ugly".
- Schedgen patterns use only CPU 0 and NIC 0, so they're unaffected; any trace using `cpu` or `nic` is (ATLAHS uses them for streams and GPUs in legacy files).
- Both fixes change what the model predicts for every multi-CPU trace, so we propose them rather than apply them. Code: backup slides 53–54.

**41. Bugs 7–8: silent cycles and wraparound (0:40).**
- Bug 7: `a` and `b` wait for each other, so neither ever runs. The final check only looks at the message queues, so the run prints `Host 0: 5000` as if complete. Two of the 13 published ATLAHS traces (MMaDA, vLLM) contain such cycles; we use them only for conversion. Fix: count finished operations and compare with the node count.
- Bug 8: sizes and clocks are unsigned. For a 0-byte message, (size − 1) · G wraps around to −G, so it is received at 5,494, before a 1-byte message (5,500). Schedgen writes 0-byte messages unless given `--datasize`. Fix: charge max(size, 1) − 1 bytes, and reject clocks that would overflow (a calc of 2^64 − 616 followed by 1,000 currently ends at 384).

## Wrap-up (1:40)

**42. Conclusion (0:50).** Go through the four goals, one sentence each, then the highlight: the format became flexible, and nothing got slower.

**43. Outlook (0:30).**
- The cluster runs are prepared (scripts on `cuda-experiments`): bare Linux, cold page caches, enforced memory limits, which WSL couldn't give us.
- GPU: prediction to state, the copy over PCIe decides, not the GPU's speed; the GB10, which shares memory with its CPU, should gain most.
- Simulator fixes 4–8: agree with the team and ideally the original authors, then upstream.

**44. Who did what (0:20).** Don't read it; point at it.

**45. Questions.** Likely questions:
- *Why is the new format slower than the legacy file when only decoding?* Bit unpacking costs instructions; the legacy record is a plain struct copy. In complete runs that's hidden by the simulator work, and on the GPU the smaller file wins because the copy dominates (backup slide 51).
- *Why does the new format lose at 8 ranks (backup slide 50)?* Not profiled yet. The legacy file through our reader is faster at every rank count, so the cost is in decoding packed records, not in the restructured simulator.
- *Which decoder should be the default?* Short runs `plan` or a cached `jit`; long runs `jit`. Choosing automatically from the trace size is in the outlook.
- *Why isn't lazy decoding the default?* It could be; it's opt-in so that default behaviour doesn't change.
- *What if the counter array doesn't fit?* 4 B per node; a trace that large is already tens of GB on disk. It fails at startup, not mid-run.
- *Do the bugs change your benchmark numbers?* No: all builds share the same simulator logic, so the original and ours give the same, equally wrong, times.
- *Why not just fix bugs 5–8?* 7 and 8 are small and local; 5 and 6 change the model's predictions, which the team and ideally the original authors should agree on. Only fix 4 has been run.
- *Why WSL and not bare metal?* It was the machine available; the harness records the environment, and the cluster runs repeat everything on bare Linux.
- *Are the synthetic workloads representative?* They follow real communication patterns but are generated; the 13 recorded ATLAHS traces confirm the results.
- *Why isn't the GPU conversion the default?* It needs a CUDA GPU and the trace must fit into GPU memory (about 6·10^7 nodes in 8 GB). Below about 1.5M nodes, starting CUDA alone takes longer than converting on 8 CPU threads.

## Backup (slides 46–55)

46 title · 47 parsing once into a temporary file · 48 scan steps 4–6 · 49 converter memory · 50 workloads and scale · 51 reading the trace on the GPU · 52 lazy decoding code · 53 fix for bug 5 · 54 fix for bug 6 · 55 fixes for bugs 7 and 8.

## Building the PDF

From `report/`:

```sh
mkdir -p build
pdflatex -interaction=nonstopmode -output-directory=build final-presentation.tex
pdflatex -interaction=nonstopmode -output-directory=build final-presentation.tex
cp build/final-presentation.pdf final-presentation.pdf
```

The slides use the same diagrams (`diagrams/*.tex`) and style as `presentation.tex`.
