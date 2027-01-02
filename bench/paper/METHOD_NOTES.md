# Proposed corrections to the introduction, method and related work

For Mykhaylo, Alexander, Samuel and Joshua. File: `report/final-report/course_report.tex` at 294e689. **N01 to N13 are applied** (26 Dec, approved by
Joshua; `method_notes.diff`). **N14 to N16 are applied** too (27 Dec, approved by Joshua; `method_notes_2.diff`): they shorten two paragraphs and add one, because the evaluation needs the space and
the course template asks for a short overview of related work in the introduction. Each note
gives the reason, the old text and the new text, ready to paste. The reasons come from the first review round (numbers such as M06 refer to
`REVIEW.md`) and from the audit of all numbers (G16 and so on, `GAPS.md`).

**N17 to N19 are applied** (27 Dec, approved by Joshua; `method_notes_3.diff`): shorter versions of three passages of the method, for space.

**N20 to N29 are applied** (31 Dec, approved by Joshua; `method_notes_4.diff`): the second review round, at the end of this file.

| Note | What | Kind |
|---|---|---|
| N01 | "One file serves LogGOPSim and htsim" is not true for files with ATLAHS message identities | wrong |
| N02 | "Can no longer disagree silently" promises more than the reader checks | overclaim |
| N03 | Protocol Buffers readers don't have to be rebuilt | wrong |
| N04 | The closest prior work, Native Data Representation (PBIO), is missing | related work |
| N05 | Frame-of-reference encoding has no source, and Data Blocks argue against bit-packing | related work |
| N06 | A dictionary can make a file larger | wrong |
| N07 | The adaptive execution paper is about HyPer, not Umbra | wrong |
| N08 | Several operations of a retry group can be in the queue | wrong |
| N09 | The two ATLAHS cases: one error that happened, one that could happen | overclaim |
| N10 | The figure of the header isn't in file order, and the fields aren't all from GOAL | unclear |
| N11 | "Reads the text once", "chunks of nodes" and "one thread per line" don't hold for every reader | unclear |
| N12 | Terms without explanation | unclear |
| N13 | Three statements without data | no data |
| N14 | Shorten "New kinds of operations" in the limitations | space |
| N15 | Shorten "Not changed: decoded widths" in the method | space |
| N16 | Add a short overview of related work to the introduction | course template |
| N17 | Shorten "How the scan works" and the fallbacks | space |
| N18 | Shorten what carries over to htsim | space |
| N19 | Shorten the caption of the retry figure | space |

## N01: files with ATLAHS message identities (M06)

`LogGOPSimAdapter.cpp` throws "LogGOPSim's tag matcher cannot consume explicit ATLAHS message identities" for such a file, and
`src/simulators/atlahs/README.md` says that LogGOPSim rejects these traces. They are the files the paper advertises.

```latex
Fields the simulator does not bind are skipped, so one file serves LogGOPSim and htsim without conversion.
```
```latex
Fields the simulator does not bind are skipped, so one file can serve several simulators. The exception is a trace that carries ATLAHS's message identities in custom fields instead of the tag: LogGOPSim matches messages by tag only, so its adapter rejects such a trace.
```

## N02: what the reader checks (M07)

The reader checks that a field exists, its type and its range. It doesn't check what the field means, and it says nothing about fields that nobody binds.

```latex
is rejected before the first node is read, so a producer and a simulator can no longer disagree silently.
```
```latex
is rejected before the first node is read. What a field means remains a convention, but one tied to its name instead of to a field meant for something else.
```

## N03: Protocol Buffers (M10)

Its documentation says the opposite: old readers skip new fields (protobuf.dev, "Encoding" and "Overview").

```latex
rather than Protocol Buffers~\cite{protobuf}, whose readers are compiled against the schema and must be rebuilt when it changes;
```
```latex
rather than Protocol Buffers~\cite{protobuf}, whose data carries only field numbers and wire types, so names and declared types come from a separate schema;
```

## N04: Native Data Representation (M20)

Eisenhauer, Bustamante and Schwan, IEEE TPDS 13(12), 2002 (opened; Sections 1 and 3). Their PBIO library describes records by the name, type, size and
position of each field, matches the fields by name in the receiver, and creates a "specialized native subroutine" for each incoming format, which it
caches. That is our adapter and our `jit` decoder, 24 years earlier. A reviewer from HPC will know it, so the paper has to say what is new here:
the converter chooses a compact layout from the data, and records stay addressable in a file.

```latex
a field's meaning, given by its name, is independent of its storage type.
```
```latex
a field's meaning, given by its name, is independent of its storage type. Native Data Representation~\cite{ndr} already describes the fields of binary messages by name, type, size and position, matches them by name in the receiver, and converts them with code generated at run time; it sends the sender's memory layout, whereas our converter derives a compact layout from the data.
```

## N05: frame of reference and bit-packing (M20, M28)

- Goldstein, Ramakrishnan and Shaft, ICDE 1998, introduced the frame of reference, with bit-packed tuples whose single fields can be read on their own. Opened: the
  technical report 1366 of 1997 with the same title and authors, not the ICDE version.
- Lang et al., "Data Blocks", SIGMOD 2016 (opened; Sections 2, 3.3 and 5.4), also choose an encoding per attribute and keep access by position. They *reject*
  bit-packing, because unpacking makes reading single tuples more expensive. The paper should name this trade-off itself; our decoding table shows the same cost.

```latex
\emph{Frame-of-reference} (FOR) encoding stores $v - m$,
```
```latex
\emph{Frame-of-reference} (FOR) encoding~\cite{for} stores $v - m$,
```

```latex
Unlike Parquet~\cite{parquet}, whose bit packing and dictionaries these are, every record keeps the same width, so that any node can be read by its index;
```
```latex
Unlike in Parquet~\cite{parquet}, which uses the same bit packing and dictionaries, every record keeps the same width, so that any node can be read by its index. Data Blocks~\cite{datablocks} keep such access too, but only with byte-aligned codes, as unpacking bits makes reading single records more expensive; Section~\ref{sec:exp} measures this cost for our traces.
```

## N06: dictionaries and padding (M09, G21)

`TraceAnalysis.cpp` compares bits, and `RecordLayout.cpp` then pads the record to whole bytes. If the saved bits only become padding, the dictionary is added
for nothing. This happened in our December campaign: the stencil with 5·10^7 operations takes 634.9 MB with `auto` and 630.8 MB without the two useless dictionaries
(build 8173cac; to be repeated with the final build). The converter doesn't have to change for the paper, but Mykhaylo should know.

```latex
so a dictionary never makes a file larger.
```
```latex
which can enlarge a file only slightly: records are padded to whole bytes, so if the bits saved all become padding, the entries are added in vain.
```

## N07: HyPer, not Umbra (M11)

Kohn, Leis and Neumann write "This paper is based on HyPer"; Umbra does not occur in it. The long report has the same mistake.

```latex
decides while running, as Umbra does for queries~\cite{umbra-adaptive}.
```
```latex
decides while running, as HyPer does for queries~\cite{umbra-adaptive}.
```

## N08: grouped retries (M12)

`WaitingOperations.hpp`: a group is one host, operation type, CPU and NIC, and "only some members, the active ones, are in the active queue". What the proof needs is that
some active member comes before all parked ones, not that there is only one.

```latex
Waiting operations that need the same resources now form a group with a \emph{floor}, the time the resources are next free; only one member is in the queue, and the others wait at $\max(\mathit{time}, \mathit{floor})$ with their original stamps.
```
```latex
Waiting operations of a rank with the same type, CPU and NIC now form a group with a \emph{floor}, the time these resources are next free; only some members are in the queue, and the others are parked at $\max(\mathit{time}, \mathit{floor})$ with their original stamps.
```

```latex
and the member in the queue always comes before the parked ones, so both versions
```
```latex
and some member in the queue always comes before all parked ones, so both versions
```

## N09: the two ATLAHS cases (M08)

The wrong GPU did occur on a recorded trace. For the tags, no colliding pair is known from a recording; the paper shows a constructed one. The README has stronger evidence that the paper leaves
out: in the Llama recording, 825,184 sends and receives have tags above 32 bits, which upstream's converter truncates silently. It also says that this caused no mismatch there.

```latex
silently gives wrong results; we found two such cases in ATLAHS (Section~\ref{sec:atlahs}).
```
```latex
silently gives wrong results, as we found in ATLAHS (Section~\ref{sec:atlahs}).
```

```latex
This removed two silent errors of the overloaded encoding: upstream delivered every message to the \emph{sender's} GPU index on the receiving host, and the concatenated decimal tag has no fixed width per component, so different messages could get the same tag (chunk 1, channel 2, sequence 12345 and chunk 10, channel 21, sequence 2345 both give \tw{10212345001}).
```
```latex
This removed an error and a hazard of the overloaded encoding. Upstream delivered every message to the \emph{sender's} GPU index on the receiving host. And the decimal tag has no fixed width per component, so different messages can get the same one: chunk, channel, sequence, kind and communicator \tw{1|02|12345|0|01} and \tw{10|21|2345|0|01} both give \tw{10212345001}. In a recorded Llama trace, 825,184 tags also exceed 32 bits, which upstream's converter truncates silently; neither caused a wrong match there.
```

## N10: fields and header (M16)

GOAL has no dependency counts or list positions, so the eleven fields are those of the legacy record. The new format stores ten of them, which the paper doesn't say. The figure shows encoding and ID
in other places than the file (`doc/binary_header.md`: kind, type, width, wildcard, position, base, maximum code, ID, encoding). We name the eleven fields in the background section.

```latex
Besides the eleven \emph{standard fields} GOAL defines, a producer
```
```latex
Besides the \emph{standard fields} of the legacy record, of which one is no longer stored because it follows from two others, a producer
```

```latex
\caption{The header, with one field descriptor enlarged; the values are an example.
```
```latex
\caption{The header, with one field descriptor enlarged; the values are an example, and the descriptor's parts are not in file order.
```

## N11: what runs once and what runs in parallel (M26)

`txt2bin --help`: "parsing takes one rank at a time". Chunks of nodes are used only after the text has been scanned or parsed, and a CPU thread handles many lines.

```latex
\tw{txt2bin} reads the GOAL text once, infers a layout
```
```latex
\tw{txt2bin} reads the GOAL text (by default once), infers a layout
```

```latex
The work is split into chunks of nodes rather than whole ranks, so traces
```
```latex
Once the text is scanned or parsed, this work is split into chunks of nodes rather than whole ranks, so traces
```

```latex
One thread per line then classifies it by its first words:
```
```latex
Each line is then classified, independently of the others, by its first words:
```

```latex
One thread per operation then reads its line into the columns.
```
```latex
The lines of the operations are then read into the columns, again independently.
```

## N12: terms (M27)

```latex
Processing an operation charges its CPU and NIC with the LogGOPS costs ($L$, $o$, $O$, $g$, $G$, and rendezvous above $S$ bytes);
```
```latex
Processing an operation charges its CPU and NIC with the LogGOPS costs: latency $L$, CPU overhead $o$ per message and $O$ per byte, and gap $g$ between messages and $G$ per byte; messages above $S$ bytes first wait for the receiver (rendezvous), smaller ones do not (eager);
```

```latex
bits, with $a=1$ if ANY occurs and is stored as the largest code;
```
```latex
bits, where $\operatorname{bitlen}(x)$ is the number of binary digits of $x$ (0 for $x=0$) and $a=1$ if ANY occurs, which is stored as the largest code;
```

```latex
Keys (time, insertion stamp) arrive nearly in order,
```
```latex
Keys (time, then a \emph{stamp} that counts insertions) arrive nearly in order,
```

```latex
ATLAHS's NCCL generator now writes
```
```latex
ATLAHS's generator for NCCL, NVIDIA's library for communication between GPUs, now writes
```

```latex
We also fixed an out-of-bounds read in htsim's NDP receiver,
```
```latex
We also fixed an out-of-bounds read in htsim's receiver for the NDP transport protocol,
```

## N13: statements without data (G22, G23, G24, G55)

No script, log or number for these is in the repository. With data from Mykhaylo they can stay, with the number.

Delta encoding of the dependency lists:

```latex
 Parquet's delta encoding, tried for the dependency lists, needed as many bits as the indices it replaced.
```
```latex
```

`auto` on short runs. The code supports this weaker sentence; E6 will measure the rest:

```latex
A short run thus pays nothing for compiling, and the switch
```
```latex
A very short run thus never starts a compiler, and the switch
```

Radix heap and retries on legacy files. That they *apply* is certain, that they help "just as much" is what the ablation (E3b) measures:

```latex
They help legacy files just as much, so they are not an effect of the format, and neither alters a simulated event.
```
```latex
They apply to legacy files as well, so they are not an effect of the format, and neither alters a simulated event.
```

htsim's event tree:

```latex
A radix heap in place of the tree, which would also have to support cancelling events, gained little more in a prototype, so we kept the tree.
```
```latex
We kept the tree, as a radix heap would also have to support cancelling events.
```

## N14: new kinds of operations (space)

The paragraph is the longest of the limitations, on a feature that neither the format nor a simulator has. The short version keeps the point, both references and
the proposal, and drops the details of the extension.

```latex
\mypar{New kinds of operations} The format carries any new field, but not a new kind of operation. In-network collectives move the reduction or replication of a collective into the NICs or switches~\cite{inc-survey}: each rank hands its data to the network once and receives the result once, so the operation has no decomposition into sends and receives. An extension of ATLAHS that simulates them in htsim~\cite{atlahs-inc} adds such a collective to the legacy record by overloading fields again: the peer holds the group in 16 bits and the root above them, the tag holds a trace-wide collective ID, and group membership lives in a separate file. This is the convention problem our ATLAHS fields removed. In our format, the header could list the operation kinds a file uses, so simulators reject unknown kinds at load time; kind, root, reduction operator and data type become fields; the collective ID becomes the communicator and sequence fields that already identify messages; and a header section lists each communicator's members.
```
```latex
\mypar{New kinds of operations} The format carries any new field, but not a new kind of operation. In-network collectives~\cite{inc-survey}, which NICs or switches reduce or replicate on the way, cannot be written as sends and receives. An extension of ATLAHS that simulates them~\cite{atlahs-inc} overloads the peer and tag fields again and keeps the members of each group in a separate file. Our header could list the kinds of operations a file uses, so that simulators reject unknown ones, and the members of each communicator; everything else would be named fields.
```

## N15: decoded widths (space)

```latex
\emph{Not changed: decoded widths.} The node structures keep fixed C++ widths however narrow a field is in the file. Narrowing them too would mean compiling the scheduler at run time, like the decoder, as the event loop, queue and matching code read the structures directly. We considered it and found it not worth it: only 19 of a queued operation's 64 bytes come from the trace, and the rest, such as times and stamps, must stay 64-bit.
```
```latex
\emph{Not changed: decoded widths.} Decoded nodes keep fixed C++ widths: narrowing them would mean compiling the scheduler at run time, and only 19 of a queued operation's 64 bytes come from the trace.
```

## N16: related work in the introduction (course template)

The template asks for "a brief overview of related work" in the introduction; ours is spread over Section 3. The paragraph goes between the motivation and Figure 1.

```latex
\begin{figure*}[t]
\centering
\resizebox{0.85\textwidth}
```
```latex
\mypar{Related work} Chakra~\cite{chakra} and OTF2~\cite{otf2} let producers add typed attributes, but their records vary in size, so an index does not say where a record lies. Parquet~\cite{parquet} packs values into bits, but decodes whole pages; Arrow~\cite{arrow} reads single values in place, but at standard integer widths. We combine bit-packed values, access to any record by its index, and a description from which each reader derives its decoder (details in Section~\ref{sec:method}).

\begin{figure*}[t]
\centering
\resizebox{0.85\textwidth}
```

## N17: how the scan works (space)

With the measured figures and tables in place of the empty boxes, the paper is about one column too long (layout test with rehearsal figures, 27 Dec). These two paragraphs hold the
most detail that no result depends on. The short version keeps every step, what is serial and why, the fallbacks and the bound on memory; it drops how chunks and windows are cut.

```latex
Each reader falls back to the next when it cannot work: input the scan cannot read, such as two statements on one line or block comments, is parsed once, and if the temporary file cannot be written, every pass parses. The scan never guesses: one unreadable line sends the whole trace to the parser, which reads all of GOAL and reports real errors, and the writer rejects any value outside the inferred layout, so a fallback can cost time but never give a wrong file.
```
```latex
Each reader falls back to the next when it cannot work, as the scan does on two statements in one line or on block comments. One unreadable line sends the whole trace to the parser, and the writer rejects any value outside the inferred layout, so a fallback can cost time but never give a wrong file.
```

```latex
The scan runs as a sequence of data-parallel steps, the same kernels on CPU threads and the GPU. Threads count the line ends in chunks of the text, a prefix sum over the counts gives each chunk the index of its first line, and the chunks record the line ends. Each line is then classified, independently of the others, by its first words: rank header, closing brace, operation or dependency. Only assigning lines to ranks and checking that rank blocks are well formed needs the lines in order; it runs serially but reads one byte per line. The lines of the operations are then read into the columns, again independently. Dependencies name operations by label, which every rank reuses, so a hash table keyed by rank and label maps them to node indices, and a counting sort builds each rank's lists of released nodes, the same lists the parser builds.
```
```latex
The scan is a sequence of data-parallel steps, the same kernels on CPU threads and the GPU. It finds the line ends in chunks of the text and numbers the lines with a prefix sum over the chunks' counts. It then classifies each line by its first words and reads the lines of the operations into the columns, each independently of the others. Only assigning lines to ranks needs their order; this step is serial but reads one byte per line. A hash table keyed by rank and label turns the labels that dependencies name into node indices, and a counting sort builds each rank's lists of released nodes.
```

```latex
The columns take a small multiple of the text, too much for large traces, so \emph{scanning to disk} reads the text in windows of a fraction of the limit, cut at line ends, and appends each window's columns to temporary files. A label names only an operation defined earlier in the same rank, so only the labels of ranks still open are kept; when a rank closes, its lists are written and its labels dropped. Memory thus follows the window and the largest rank, not the trace.
```
```latex
The columns take a small multiple of the text, so for large traces, \emph{scanning to disk} reads the text in windows and appends each window's columns to temporary files. Labels are valid only within their rank and are dropped when it closes, so memory follows the window and the largest rank, not the trace.
```

## N18: what carries over to htsim (space)

```latex
With ties ordered, the radix heap replaces its scheduler's queue, with fewer allocations. Most of ATLAHS's time, however, goes to htsim's own packet events, which it keeps in a balanced search tree with one allocation per event; the tree now takes its nodes from a pool. We kept the tree, as a radix heap would also have to support cancelling events. Prefetching and lazy decoding do not carry over, as htsim keeps decoded operations in its queue, and grouped retries would change its output, where a failed attempt has visible effects.
```
```latex
With ties ordered, the radix heap replaces its scheduler's queue. Most of ATLAHS's time, however, goes to htsim's own packet events, kept in a balanced search tree, which now takes its nodes from a pool instead of allocating each one. Prefetching, lazy decoding and grouped retries do not carry over: htsim keeps decoded operations in its queue, and a failed attempt has visible effects.
```

## N19: caption of the retry figure (space)

The caption repeats what the text next to it says.

```latex
\caption{Five operations of a rank wait for one CPU. Each time the CPU becomes free, one succeeds (filled); in the original, all others fail (crosses) and are retried, $k^2/2$ attempts in total. With the floor, an operation that fails joins its group and is parked until the CPU's next free time, so it fails at most once: $2k-1$ attempts.}
```
```latex
\caption{Five operations wait for one CPU. Each time it is free, one succeeds (filled). Originally, all others fail (crosses): about $k^2/2$ attempts. With the floor, each fails at most once: $2k-1$ attempts.}
```

## New references

Checked with Crossref on 26 December. `ndr` and `datablocks` were opened; of `for`, the technical report.

```bibtex
@article{ndr,
  author  = {Greg Eisenhauer and Fabi{\'a}n E. Bustamante and Karsten Schwan},
  title   = {Native Data Representation: An Efficient Wire Format for High-Performance Distributed Computing},
  journal = {IEEE Transactions on Parallel and Distributed Systems},
  volume  = {13},
  number  = {12},
  pages   = {1234--1246},
  year    = {2002}
}

@inproceedings{for,
  author    = {Jonathan Goldstein and Raghu Ramakrishnan and Uri Shaft},
  title     = {Compressing Relations and Indexes},
  booktitle = {Proc.\ 14th International Conference on Data Engineering (ICDE)},
  pages     = {370--379},
  year      = {1998}
}

@inproceedings{datablocks,
  author    = {Harald Lang and Tobias M{\"u}hlbauer and Florian Funke and Peter A. Boncz and Thomas Neumann and Alfons Kemper},
  title     = {Data Blocks: Hybrid {OLTP} and {OLAP} on Compressed Storage using both Vectorization and Compilation},
  booktitle = {Proc.\ International Conference on Management of Data (SIGMOD)},
  pages     = {311--326},
  year      = {2016}
}
```

## Open, without a proposed text

- **Motivation in numbers (M22).** The introduction says that traces grow, but gives no size or time. We propose one sentence with the largest recorded trace (size, conversion time, memory and
  simulation time with upstream) once E1 and E3 to E5 are measured.
- **GPU in the contributions (M21).** The GPU scan is slower than the CPU scan on 8 threads in all old data, and the all-GPU converter is a prototype. Decide after E5 whether it stays in the list.
- **Prior work on files that carry their decoder (M20).** AnyBlox (PVLDB 18(11), 2025, opened) bundles WebAssembly decoders with the data; F3 (Proc. ACM Manag. Data 3(4), 2025) does the same, but only its abstract was read.
  One sentence if there is space.
- **Reference [16] (M28).** "Costantino" or "Cristian" Fraschetti? The paper isn't online. Timo is a co-author and can say.

---

# Second round: N20 to N29

**Applied on 31 December.** The reasons come from the second review round (31 Dec; ids such as F1, R8, H5 refer to `reviews/2-*.md` and to the round 2 tables in `REVIEW.md`). File: `course_report.tex` at 9224765.
Everything was checked in the frozen code (52351b2) or in the cited document.

| Note | What | Kind |
|---|---|---|
| N20 | Abstract and motivation: what the old file hides, what the header says, why MoE 8x8B takes 7.1 minutes | overclaim, unclear |
| N21 | Renumbering is never chosen automatically; the GPU leaves the contributions | wrong |
| N22 | Grouped retries: which operations are in the queue, and when "at most once" holds | wrong |
| N23 | Name the eleven fields and say where every byte of the format is specified | cannot be rebuilt |
| N24 | ATLAHS: name the five parts of a message's identity, cut statements without a measurement | unclear, no data |
| N25 | Lazy decoding is an option; shorter paragraph on prefetching | unclear, space |
| N26 | Limits of the rejection and of "byte-identical" | overclaim |
| N27 | Related work: Common Trace Format, ScalaTrace, RAW; title of the Arrow reference | related work |
| N28 | One-line openings of Sections 2 and 5, shorter one for Section 3 | course template |
| N29 | Shorten "Building the ATLAHS integration" (added on 30 Dec), "Choosing a reader", "Traces the scan cannot read" | space |

## N20: abstract and motivation (F3, F15, H16, F2)

A field's meaning stays a convention in our format, too, so the abstract must not suggest otherwise. "Every field takes only the bits its values need" is wrong for MoE 8x8B, where a few large values
set the width for all. The GPU error was not a wrong use of a field but a missing one: the record has no place for the receiver's GPU.

```latex
hide it in fields meant for something else, and the file cannot say what its values mean. We replace it with a self-describing format: the header names every field and gives its type, encoding and bit width, producers add fields without changing the format, and a simulator rejects a file that lacks a field it needs. Every field takes only the bits its values need, yet any operation
```
```latex
hide it in fields meant for something else, and nothing in the file says so. We replace it with a self-describing format: the header lists every field with its type, encoding and bit width, producers add fields by name without changing the format, and a simulator rejects a file that lacks a field it needs. Each field is only as wide as its values require, yet any operation
```

```latex
Nothing in the file records such conventions, so a mismatch between producer and simulator silently gives wrong results, as we found in ATLAHS (Section~\ref{sec:atlahs}).
```
```latex
Nothing in the file records such conventions or what is missing: as the record has no field for the receiver's GPU, ATLAHS silently used the sender's index (Section~\ref{sec:atlahs}).
```

```latex
and upstream needs 7.1 minutes to simulate it once.
```
```latex
and the original simulator (\emph{upstream}) needs 7.1 minutes to simulate it once, mostly retrying waiting operations.
```

## N21: encodings and GPU in the contributions (H3, R13, R14, F12)

`auto` never picks renumbering (`TraceAnalysis.cpp`, `config/txt2bin.toml`: "Auto never picks renumber; auto-renumber does"). The GPU scan is slower than eight CPU threads (22.3 against 15.6 s).
The shorter first sentence makes room for N27 on page 1.

```latex
The tool chain has three parts: generators write GOAL text, \tw{txt2bin} converts it once into a binary trace, and every simulation run reads that trace (Figure~\ref{fig:arch} shows our version of the last two). We change all three while keeping GOAL's operations and dependencies:
```
```latex
We change the converter \tw{txt2bin}, the trace and the simulator (Figure~\ref{fig:arch}), and keep GOAL's operations and dependencies:
```

```latex
\item \emph{per-field encodings} (frame of reference, dictionary, renumbering) chosen automatically, with a layout that keeps every record readable by its index;
\item a \emph{parallel converter} that infers the layout in passes and scans the text on all CPU cores or the GPU;
```
```latex
\item \emph{per-field encodings} (frame of reference or dictionary) chosen automatically, with a layout that keeps every record readable by its index;
\item a \emph{parallel converter} that infers the layout in passes and scans the text on all CPU cores;
```

```latex
\item explicit ATLAHS metadata as custom fields, read by its htsim simulator through the same reader, which also fixes its GPU routing and message matching;
```
```latex
\item \emph{ATLAHS metadata as custom fields}, which also fixes its GPU routing and message matching;
```

```latex
\emph{Renumbering} stores the same index without the list, so it is allowed only for fields
```
```latex
\emph{Renumbering}, available on request, stores the same index without the list, so it is allowed only for fields
```

## N22: grouped retries (H5, R20)

`WaitingOperations.hpp`: a group is one host, kind of operation, CPU and NIC. It can have several members in the queue, because an operation that joins with an earlier key goes straight back into the
queue. Sends, receives and calculations form different groups that share a CPU, so a member can lose the CPU to another group and fail again. The sentence about other simulators has no source.

```latex
Discrete-event simulators usually avoid such polling by letting operations wait at the busy resource; we do the same while keeping upstream's order of attempts exactly. We group a rank's operations that wait for the same resources and give each group
```
```latex
An alternative is to let operations wait at the busy resource; we do this while keeping upstream's order of attempts exactly. We group a rank's operations of one kind that wait for the same resources and give each group
```

```latex
Only the group's earliest member, by time and sequence number, is in the queue; the others are held back in the group and not tried. Whenever that member is taken from the queue, the next one takes its place. Each then fails at most once, so $2k-1$ attempts remain.
```
```latex
Only the group's earliest member, by time and sequence number, and any that was earliest when it joined are in the queue; the others are held back in the group and not tried. Once no member in the queue is earlier than the first one held back, that one enters. Unless other groups take the same resource, each then fails at most once, so $2k-1$ attempts remain.
```

## N23: the eleven fields (H2)

The paper never names them, and a reader cannot rebuild the format without `doc/binary_header.md`. In the descriptor of a custom field, the four bytes of the ID hold the length of its name.

```latex
Every record holds the same eleven fields at full width, whatever values occur, and has no place for further information.
```
```latex
Every record holds the same eleven fields at full width, whatever values occur: type, peer, size, tag, CPU, NIC, the number of prerequisites, and the length and start of its two dependency lists. It has no place for further information.
```

```latex
the values are an example, and the descriptor's parts are not in file order. Dashed parts are present only for custom or dictionary-encoded fields.}
```
```latex
the values are an example, and the descriptor's parts are not in file order. Dashed parts are present only for custom or dictionary-encoded fields; a custom field's ID is the length of its name. Our repository specifies every byte (\tw{doc/binary\_header.md}).}
```

## N24: ATLAHS (H12, H16, F22, R11)

The five parts are never named; the order is the one of upstream's generator (`in_gpu_dependency.py`: chunk, channel, sequence number, kind, communicator, padded to a smallest width but without a
largest one). "Neither" referred to the wrong pair. No run time of htsim is measured anywhere, so statements about its performance have no support in the paper.

```latex
\mypar{ATLAHS}\label{sec:atlahs} ATLAHS's generator for NCCL now writes the local and peer GPU, the stream and the five message-identity components as eight custom fields. htsim reads them by name through the shared reader. This removed two problems of the overloaded encoding. First, upstream delivered every message on the receiving host to the GPU with the \emph{sender's} index instead of the receiver's. Second, the tag joins the five components as decimal digits
```
```latex
\mypar{ATLAHS}\label{sec:atlahs} ATLAHS's generator for NCCL, NVIDIA's communication library, now writes eight custom fields: the local and the peer GPU, the stream and the five parts of a message's identity (chunk, channel, sequence number, kind and communicator). ATLAHS's packet-level simulator, htsim, reads them by name through the shared reader. This removed two problems of the old encoding. First, a record has no field for the receiver's GPU, so upstream delivered every message to the GPU with the \emph{sender's} index. Second, the tag joins the five parts as decimal digits
```

```latex
many tags also exceed 32 bits, which upstream's converter truncates silently; neither caused a wrong match there.
```
```latex
many tags also exceed 32 bits, which upstream's converter truncates silently. Neither equal nor truncated tags caused a wrong match there.
```

```latex
With ties ordered, the radix heap replaces its scheduler's queue. Most of ATLAHS's time, however, goes to htsim's own packet events, kept in a balanced search tree, which now takes its nodes from a pool instead of allocating each one. Prefetching, lazy decoding and grouped retries do not carry over: htsim keeps decoded operations in its queue, and a failed attempt has visible effects.
```
```latex
The other simulator changes do not carry over: htsim keeps decoded operations in its queue, and a failed attempt has visible effects.
```

## N25: lazy decoding is an option; prefetching (H14, F5, R1)

The counters array, the read-only mapping and the ready list exist only with `--lazy-decoding`; by default, our simulator still counts inside its private mapping, as upstream does. Prefetching saves nothing
measurable with the legacy file (E3b), so it gets less space.

```latex
\emph{Lazy decoding.} LogGOPSim decremented the dependency counters inside its private mapping of the file, so the operating system copied every page written. Counters now live in one array
```
```latex
\emph{Lazy decoding.} LogGOPSim decrements the dependency counters inside its private mapping of the file, so the operating system copies every page written. With the option \tw{-{}-lazy-decoding}, they live in one array
```

```latex
so a round touches no state of ranks without work.
```
```latex
so ranks without work are not touched.
```

```latex
\emph{Prefetching.} With many ranks, consecutive operations lie far apart in the file. After taking an operation, the simulator asks the processor to load the next one's record, so the load overlaps with the current event. A message waits in its receiver's queue but is a node of its sender's schedule, so its sender's record is the one to load.
```
```latex
\emph{Prefetching.} With many ranks, consecutive operations lie far apart in the file. After taking an operation, the simulator asks the processor to load the next one's record, so the load overlaps with the current event.
```

## N26: what is rejected, and "byte-identical" (R9, F3, H18)

LogGOPSim rejects traces with ATLAHS's message fields ("LogGOPSim's tag matcher cannot consume explicit ATLAHS message identities"), but only because its adapter knows their names. The memory for exact
dictionary values is divided by the number of threads (`limit_collection`), so near the limit the choice of encoding, and thus the file, depends on it.

```latex
thus still carry a tag of 0 that LogGOPSim would match on; its adapter recognizes such traces only by convention, by their field names and that tag. If the converter left out standard fields that no statement gives, a simulator could reject such a file at startup, as it does any file that lacks a field it binds.
```
```latex
thus still carry a tag of 0 that LogGOPSim would match on. Its adapter rejects such traces, but recognizes them only by convention, by their field names and that tag. A flag for fields that every reader must understand would solve this in general, as would leaving out standard fields that no statement gives.
```

```latex
but write byte-identical files, for any thread count.
```
```latex
but write byte-identical files, for any thread count, unless a dictionary exceeds the memory limit.
```

## N27: related work (R8, F13, R19, H19)

The Common Trace Format already declares fields of any bit width in the file, ScalaTrace compresses MPI traces by storing loops, and RAW generates code that reads raw files. All three documents were opened: the CTF
specification 1.8.3, the first pages of RAW, and the open version of the ScalaTrace paper (LLNL-JRNL-403992, Sections 1 and 2).

```latex
Chakra~\cite{chakra} and OTF2~\cite{otf2} let producers add typed attributes, but their records vary in size, so an index does not say where a record lies.
```
```latex
In Chakra~\cite{chakra}, OTF2~\cite{otf2} and the Common Trace Format~\cite{ctf}, producers can add typed fields, in the last even of any bit width, but records vary in size, so an index does not say where one lies. ScalaTrace~\cite{scalatrace} stores repeated communication as loops, for replay in order.
```

```latex
and a description from which each reader derives its decoder (details in Section~\ref{sec:method}).
```
```latex
and a description from which each reader derives its decoder.
```

```latex
as query compilers such as HyPer~\cite{hyper} do for query plans; \tw{orc}
```
```latex
as HyPer~\cite{hyper} does for query plans and RAW~\cite{raw} for reading raw data files; \tw{orc}
```

In `course_report.bib`, the title of `arrow` becomes "Apache {Arrow} Columnar Format": extension types have nothing to do with the sentences that cite it. The three SC papers get the short names "Proc. SC" and
"Proc. SC Workshops", so that the references end on page 9.

## N28: openings of Sections 2, 3 and 5 (F21)

The course template asks for a very short summary at the start of every section.

```latex
\section{Background}\label{sec:background}

```
```latex
\section{Background}\label{sec:background}

We introduce GOAL schedules, their simulation and traces.

```

```latex
We first describe the file, then how it is written and read (Figure~\ref{fig:arch}), then the simulator changes, and the ATLAHS integration.
```
```latex
We describe the file, how it is written and read (Figure~\ref{fig:arch}), the simulator changes, and the ATLAHS integration.
```

```latex
\section{Limitations and future work}\label{sec:limitations}

```
```latex
\section{Limitations and future work}\label{sec:limitations}

We list what our tool chain cannot do yet, and why.

```

## N29: three shorter passages (space)

The other notes need about ten lines. The points stay; what goes is the detail of the two builds and what is said twice (when the scan falls back).

```latex
htsim includes our reader and the ATLAHS adapter from LogGOPSim's source tree, and LogGOPSim's build compiles and tests htsim, so neither repository builds the integration alone. The reader should become an installed library that ATLAHS uses at a fixed version, with the adapter in ATLAHS's repository.
```
```latex
LogGOPSim and htsim need each other's sources, so neither repository builds the integration alone. The reader should become an installed library that ATLAHS uses at a fixed version.
```

```latex
By default, \tw{txt2bin} chooses the reader itself. It starts with the scan, and each reader falls back to the next when it cannot work: the scan on two statements in one line or on block comments, and parsing once when its temporary file cannot be created or written, for example on a full disk.
```
```latex
By default, \tw{txt2bin} starts with the scan, and each reader falls back to the next when it cannot work: the scan on two statements in one line or on block comments, and parsing once when it cannot write to disk.
```

```latex
The scan expects one statement per line and no block comments. Other valid GOAL text falls back to the parser, which reads each rank sequentially, so a trace with a few large ranks converts on few cores. A scan that understood more of GOAL's syntax would avoid this fallback.
```
```latex
Valid GOAL text with block comments or two statements in one line falls back to the parser, which reads each rank sequentially, so a trace with a few large ranks converts on few cores.
```

## New references for N27

CTF: the specification names version 1.8.3 and its author. RAW: PVLDB's page and the first pages of the PDF. ScalaTrace: Crossref and the open version.

```bibtex
@misc{ctf,
  author       = {Mathieu Desnoyers},
  title        = {Common Trace Format ({CTF}) Specification, v1.8.3},
  howpublished = {\url{https://github.com/efficios/ctf}}
}

@article{scalatrace,
  author  = {Michael Noeth and Prasun Ratn and Frank Mueller and Martin Schulz and Bronis R. de Supinski},
  title   = {{ScalaTrace}: Scalable compression and replay of communication traces for high-performance computing},
  journal = {Journal of Parallel and Distributed Computing},
  volume  = {69},
  number  = {8},
  pages   = {696--710},
  year    = {2009}
}

@article{raw,
  author  = {Manos Karpathiotakis and Miguel Branco and Ioannis Alagiannis and Anastasia Ailamaki},
  title   = {Adaptive Query Processing on {RAW} Data},
  journal = {Proceedings of the VLDB Endowment},
  volume  = {7},
  number  = {12},
  pages   = {1119--1130},
  year    = {2014}
}
```

# Third round: N30 and N31 (applied 31 Dec, approved by Joshua; `method_notes_5.diff`)

## N30: Section 4 does not measure what the method section says (round 3, m2)

Section 4 compares the format with the legacy record; it does not isolate the cost of unpacking bits against byte-aligned codes.

```latex
as unpacking bits makes each read more expensive; Section~\ref{sec:exp} measures this cost.
```
```latex
as unpacking bits makes each read more expensive; Section~\ref{sec:exp} measures what our format costs in total.
```

## N31: whose adapter rejects the traces (round 3)

"Its adapter" reads as ATLAHS's; it is LogGOPSim's (`LogGOPSimAdapter.cpp`).

```latex
Its adapter rejects such traces, but recognizes them only by convention,
```
```latex
LogGOPSim rejects such traces, but recognizes them only by convention,
```

# Fourth round: N32 to N42 (applied 31 Dec, approved by Joshua; `method_notes_6.diff`)

Source: `reviews/4-*.md`. Each point was checked in the code of 52351b2 or in the data.

## N32: introduction, operations per process and the simulator's own limit

Table 1 gives at most 1.3 million operations per rank, not "millions". The 7.1 minutes come from retries, so they are no limit of the trace, as the paragraph says.

```latex
training runs record millions of operations per process, yet
```
```latex
our recorded AI runs have up to 1.3 million operations per process, yet
```
```latex
has 11.5 million operations and takes 523\,MB, and the original simulator (\emph{upstream}) needs 7.1 minutes to simulate it once, mostly retrying waiting operations.
```
```latex
has 11.5 million operations and takes 523\,MB. The original simulator (\emph{upstream}) has its own limit: a run takes 7.1 minutes, mostly for retries.
```

## N33: contributions, ATLAHS

GPU routing and matching with the new fields were tested on small schedules only (Section 4 says that no measured trace carries them). The evaluation's findings about ATLAHS are missing from the list.

```latex
\item \emph{ATLAHS metadata as custom fields}, which also fixes its GPU routing and message matching;
\item an \emph{evaluation} on 29 traces that separates the effects of format and simulator, also against other formats.
```
```latex
\item \emph{ATLAHS metadata as custom fields}, read by name for GPU routing and message matching;
\item an \emph{evaluation} on 29 traces that separates format and simulator, compares formats and tests ATLAHS.
```

## N34: related work, garbled half-sentence

```latex
In Chakra~\cite{chakra}, OTF2~\cite{otf2} and the Common Trace Format~\cite{ctf}, producers can add typed fields, in the last even of any bit width, but
```
```latex
In Chakra~\cite{chakra}, OTF2~\cite{otf2} and the Common Trace Format (CTF)~\cite{ctf}, producers can add typed fields, in CTF even of any bit width, but
```

## N35: every operation must give every custom field

`GoalReader.re` rejects an operation without a declared field ("Missing custom field"), also a `calc`.

```latex
and append them to operations as \tw{name value} pairs
```
```latex
and append them to every operation, \tw{calc} included, as \tw{name value} pairs
```

## N36: what happens beyond the memory budget

```latex
then collect their exact values, within a memory budget.
```
```latex
then collect their exact values, within a memory budget; beyond it, a field stays FOR-encoded.
```

## N37: when `auto` compiles

`AdaptiveRunner.hpp`: at least 2^16 records for ORC, 2^20 for the C compiler.

```latex
It compiles only if the header's operation counts promise a run long enough to pay off, so a short run never starts a compiler. The bar is lower for \tw{orc}, which compiles faster but cannot be stopped; the C compiler's process is killed if the run ends first.
```
```latex
It compiles only from $2^{16}$ operations with \tw{orc} and $2^{20}$ with the C compiler, so a short run never starts one. \tw{orc} cannot be stopped; the C compiler's process is killed if the run ends first.
```

## N38: the radix heap's buckets

A bucket is a digit's position and its value, not the position alone.

```latex
an operation sits in the bucket of the highest 8-bit digit in which its key differs from the last key taken, and moves only towards lower buckets in sequential passes;
```
```latex
an operation's bucket is given by the highest 8-bit digit in which its key differs from the last key taken, and that digit's value; it moves only towards lower buckets, in sequential passes;
```

## N39: how upstream's htsim matches

As shipped, upstream looks up tag and source in a hash map; it scans a list only when built with `LIST_MATCH`.

```latex
Matching now compares the full identity tuple through an index per rank instead of scanning all posted receives.
```
```latex
Matching now compares the full identity tuple through an index per rank; upstream looks up only tag and source.
```

## N40: four upstream bugs were kept, not two

`bench/lgs_bugs/README.md`, bugs 1 to 4.

```latex
Two upstream behaviours are likely bugs, but we kept them so that our results stay identical to upstream's: a newly ready operation is dated by when its CPU is next free, not by when its prerequisite finished, so on a rank with several CPUs it can start before that prerequisite ends; and a message's cost is computed as
```
```latex
Four upstream behaviours are likely bugs, but we kept them so that our results stay identical to upstream's: a newly ready operation is dated by when its CPU is next free, not by when its prerequisite finished, so on a rank with several CPUs it can start before that prerequisite ends; some costs are charged to the other side's CPU and NIC numbers; and a message's cost is computed as
```

## N41: Figure 2, the prefix holds where the rank table is, not the table

In `fig-header.tex`: `counts, rank table: 57\,B` becomes `counts, table offset: 57\,B`.

## N42: five lines shorter, to make room for N32 to N41

Nothing is lost; each of these paragraphs ended with a line of one or two words.

```latex
so it chooses the reader itself. It starts with the scan, and each reader falls back to the next when it cannot work.
```
```latex
so it chooses one itself. It starts with the scan, and each falls back to the next when it cannot work.
```
```latex
Section~\ref{sec:exp} measures what our format costs in total.
```
```latex
Section~\ref{sec:exp} measures the total cost.
```
```latex
The switch cannot change the simulation.
```
```latex
The switch cannot change results.
```
```latex
After taking an operation, the simulator asks the processor to load the next one's record, so the load overlaps with the current event.
```
```latex
After taking an operation, it asks the processor to load the next one's record, so the load overlaps with the current event.
```
```latex
These changes work with legacy files as well, so they are not an effect of the format, and none alters a simulated event.
```
```latex
They work with legacy files as well, so they are not an effect of the format, and none alters a simulated event.
```

# Fifth round: N43 to N45 (proposed and applied 31 Dec, approved by Joshua; `method_notes_7.diff`)

Source: `reviews/5-panel-reviewer.md` (F08, F16). The sources were opened: Zukowski et al. at CWI (https://ir.cwi.nl/pub/15564), the record of [21] at Crossref (doi 10.1109/MC.2025.3616048).

## N43: related work, CTF records need not differ in size

A stream with one kind of event and fixed-width fields has records of equal size.

```latex
but records vary in size, so an index does not say where one lies.
```
```latex
but records may differ in size, so an index does not say where one lies.
```

## N44: limitations, a known remedy for the few unusual values

PFOR stores outliers apart as exceptions, exactly for the case in which a few values widen a whole field.

```latex
widths per rank would save more at the cost of a lookup.
```
```latex
widths per rank or exceptions as in PFOR~\cite{pfor} would save more, but cost a lookup.
```

New reference:

```bibtex
@inproceedings{pfor,
  author    = {Marcin Zukowski and S{\'a}ndor H{\'e}man and Niels Nes and Peter Boncz},
  title     = {Super-Scalar {RAM-CPU} Cache Compression},
  booktitle = {Proc.\ ICDE},
  year      = {2006}
}
```

## N45: reference [21] has appeared

In `course_report.bib`, entry `inc-survey`: `@misc` with `howpublished = {arXiv:2601.19132}` becomes

```bibtex
@article{inc-survey,
  author  = {Torsten Hoefler and Mikhail Khalilov and others},
  title   = {In-Network Collective Operations: Game Changer or Challenge for {AI} Workloads?},
  journal = {Computer},
  volume  = {59},
  number  = {1},
  year    = {2026}
}
```

# After the sixth review round (31 December, applied)

## N46: introduction, the second limit: memory is a cost too, and why the original simulator retries

The introduction promises less than the paper delivers: every run also copies the records' pages, which is what the format saves (5.3x). It also says "retries" before the term is explained.

```latex
Nothing in the file records such conventions or what is missing: as the record
```
```latex
Nothing in the file reveals this or what is missing: as the record
```

```latex
yet the original converter is single-threaded and every value occupies its full width. A recorded run of an 8x8B mixture-of-experts model (MoE 8x8B) has 11.5 million operations and takes 523\,MB. The original simulator (\emph{upstream}) has its own limit: a run takes 7.1 minutes, mostly for retries.
```
```latex
yet the original converter is single-threaded and every value takes its full width, on disk and in memory. A recorded 8x8B mixture-of-experts run (MoE 8x8B) has 11.5 million operations and takes 523\,MB. The original simulator (\emph{upstream}) needs 7.1 minutes for it, mostly to retry operations whose CPU or NIC is busy.
```

## N47: limitations, no count of the kept behaviours

The text announces four behaviours, but a reader counts three, because "some costs are charged to the other side's CPU and NIC numbers" merges two bugs (2 and 3 in bench/lgs_bugs/README.md).

```latex
Four upstream behaviours are likely bugs, but
```
```latex
Some upstream behaviours are likely bugs, but
```

## N48: method, grouped retries: a retried operation keeps its sequence number

The argument for exactness needs it, and the paper does not say it (WaitingOperations.hpp: "a retry keeps the stamp").

```latex
Only the group's earliest member, by time and sequence number, and any
```
```latex
Only the group's earliest member, by time and sequence number (kept by retries), and any
```

## N49: method, field encodings: what the 8 in Equation (1) is

The equation adds 8 bits without a word (doc/binary_header.md: one byte for the dictionary's entry width).

```latex
}_{\text{added to the header}} .
```
```latex
}_{\text{header: entries, 8-bit width}} .
```

# After the seventh review round (31 December, applied)

## N50: contributions, runtime-specialized decoding, one line shorter

Makes room on page 1, which has to hold the abstract and the whole introduction.

```latex
\item \emph{runtime-specialized decoding}, which starts in an interpreter and switches to code compiled for the opened file;
```
```latex
\item \emph{runtime-specialized decoding}: an interpreter at first, then code compiled for the opened file;
```

## N51: method, field encodings: which cost the evaluation measures

Data Blocks argues against byte-aligned codes, but the evaluation compares with legacy files, not with a byte-aligned version of our format.

```latex
Section~\ref{sec:exp} measures the total cost.
```
```latex
Section~\ref{sec:exp} measures the cost against legacy files.
```

## N52: method, lazy decoding: legacy files always get 4-byte counters

A legacy file does not say its largest dependency count, so the narrow counters are an effect of the new header (narrowest_lazy_counters, SimulationSchedule.hpp). They explain most of the difference between the two formats with lazy decoding.

```latex
as narrow (1, 2 or 4 bytes) as the header's largest dependency count allows, and the mapping
```
```latex
as narrow (1, 2 or 4 bytes) as the header's largest dependency count allows (legacy files, which lack it: 4), and the mapping
```

## N53: method, ATLAHS: the generator can write the fields

The recorded traces we measure do not carry the eight fields; the text sounded as if they did.

```latex
communication library, now writes eight custom fields:
```
```latex
communication library, can now write eight custom fields:
```

## N54: limitations, the paragraph on traces the scan cannot read is gone

It repeats the paragraphs Scanning and Parsing of the method, almost word for word; the space goes to results.

```latex
\mypar{Traces the scan cannot read} Valid GOAL text with block comments or two statements in one line falls back to the parser, which reads each rank sequentially, so a trace with a few large ranks converts on few cores.
```
```latex
(removed)
```

## N55: references, venues abbreviated alike

Some entries said "Proc. SC" or "Proc. ICDE", others spelled the venue out. Now all proceedings use the short name (ICPP, HPDC, ICDE, SIGMOD, VLDB Endowment), which also keeps the references on page 9. Old and new entries: part 2 of the diff.

# After the eighth review round (1 January)

**N56, introduction, Motivation (applied 1 January).** The second limit (slow converter, retries) is not one of the trace but of the tool chain.
- Old: "ATLAHS~\cite{atlahs} builds on this tool chain to simulate AI, HPC and storage workloads, which exposes two limits of the binary trace."
- New: "ATLAHS~\cite{atlahs} builds on this tool chain to simulate AI, HPC and storage workloads, which exposes two of its limits."

# After the ninth review round (1 January, N57 and N58 applied)

**N57, Section 3, Parsing.** Table 9 shows that parsing in every pass needs 1,575 MB on 8 threads, so "needs neither memory" misleads.
- Old: "which needs neither memory for columns nor disk, but parses the text two or three times."
- New: "which needs no disk, but parses the text two or three times."

**N58, Section 3, Grouped retries.** A reader needed the code comment to understand the second half of the first clause.
- Old: "Only the group's earliest member, by time and sequence number (kept by retries), and any that was earliest when it joined are in the queue; the others are held back in the group and not tried."
- New: "In the queue are only the group's earliest member, by time and sequence number (kept by retries), and members that were the earliest when they joined; the others are held back in the group and not tried."

**Applied (d4e7aff), last contribution bullet of the introduction**, so that abstract and introduction stay on page 1.
- Old: "an evaluation on 29 traces that separates format and simulator, compares formats and tests ATLAHS."
- New: "an evaluation that separates format and simulator."

# After the tenth review round (2 January, N59 to N63, all applied)

**N59, limitations, upstream behaviours we kept: what the underflow does.** A reader could not tell why size 0 matters.
- Old: "which underflows for a message of size~0."
- New: "which underflows for a message of size~0 and can then lower a floor."

**N60, limitations, new kinds of operations: shorter.** Only to save a line.
- Old: "everything else would be named fields."
- New: "all else would be named fields."

**N61, limitations, the paragraph on traces the scan cannot read moved to Appendix E.** The space goes to results; the text is unchanged.
- Old: "\mypar{Traces the scan cannot read} Valid GOAL text with block comments or two statements in one line falls back to the parser, which reads each rank sequentially, so a trace with a few large ranks converts on few cores."
- New: "(now in Appendix E)"

**N62, limitations, the paragraph on building the ATLAHS integration removed.** It is about the build, not about the format or a result; the space goes to results.
- Old: "\mypar{Building the ATLAHS integration} LogGOPSim and htsim need each other's sources, so neither repository builds the integration alone. The reader should become an installed library that ATLAHS uses at a fixed version."
- New: "(removed)"

**N63, conclusions, one sentence more.** Two of the contributions, parallel conversion and the compiled decoder, had no result there. Also, "one byte per operation" now names its source, "of a Llama run", as in the abstract.
- Old: "(nothing)"
- New: "Conversion is 4.1$\times$ faster on eight threads; compiling the decoder saves only 4\%."
