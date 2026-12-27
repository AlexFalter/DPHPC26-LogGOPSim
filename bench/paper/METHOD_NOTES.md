# Proposed corrections to the introduction, method and related work

For Mykhaylo, Alexander, Samuel and Joshua. File: `report/final-report/course_report.tex` at 294e689. **N01 to N13 are applied** (26 Dec, approved by
Joshua; `method_notes.diff`). **N14 to N16 are applied** too (27 Dec, approved by Joshua; `method_notes_2.diff`): they shorten two paragraphs and add one, because the evaluation needs the space and
the course template asks for a short overview of related work in the introduction. Each note
gives the reason, the old text and the new text, ready to paste. The reasons come from the first review round (numbers such as M06 refer to
`REVIEW.md`) and from the audit of all numbers (G16 and so on, `GAPS.md`).

**N17 to N19 are applied** (27 Dec, approved by Joshua; `method_notes_3.diff`): shorter versions of three passages of the method, for space.

`python bench/paper/apply_method_notes.py --notes N20 --out new.tex` would apply a further note to a copy.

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
- **README.** `src/simulators/atlahs/README.md` names the ATLAHS branch `packed-trace-integration`; the final code is on `loggopsim-trace-reader`.
