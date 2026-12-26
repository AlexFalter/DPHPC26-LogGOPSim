# Comparison with other trace formats (supervisor note e: "compare with other traces, ns-3, Chakra, ...")

`goal_to_chakra.py` writes a GOAL trace as MLCommons Chakra execution traces, `goal_to_parquet.py` as
Apache Parquet and `goal_to_otf2.c` as an OTF2 archive. `compare_formats.py` measures the same workload
in all of them and as GOAL text, legacy binary and the self-describing format (main and
`feature/disk-scan-conversion`), raw and with gzip/xz.

```sh
BENCH_WORK=~/lgs-bench python3 bench/formats/compare_formats.py stencil3d-p64-n1e6-inferred \
    atlahs_icon_64-p64-n3.09815e6-inferred ...   # traces whose GOAL text the manifest kept
# Parquet needs pyarrow. OTF2 (Ubuntu: libopen-trace-format2-dev) needs the writer compiled:
cc -O2 bench/formats/goal_to_otf2.c -o goal_to_otf2 $(otf2-config --cflags --ldflags --libs)
python3 bench/formats/compare_formats.py ... --otf2 goal_to_otf2
```

## Which formats are worth comparing? (checked 17 Dec 2026)

| format | used for | comparable? |
|---|---|---|
| [Chakra ET](https://arxiv.org/abs/2305.14516) (MLCommons) | ASTRA-sim; recorded from PyTorch | **Yes, the closest one:** a dependency graph per rank that a simulator replays. Measured, as recorded and with GOAL's content |
| [OTF2](https://www.vi-hps.org/projects/score-p) (Score-P) | the standard event log for HPC; [TraceR](https://github.com/hpcgroup/TraceR) replays it | **For size only:** a time-ordered log of MPI calls. It has no event for a dependency, so a schedule must first be derived from it. Measured, without the dependencies |
| [Apache Parquet](https://parquet.apache.org/docs/) | tables in data analysis | **Yes, as the alternative to a format of our own:** it describes itself and packs values with dictionaries and bit-packing, like ours, but column by column. Measured with all of GOAL's content |
| DUMPI ([SST](https://github.com/sstsimulator/sst-dumpi)) | SST/macro | No: the same kind of data as OTF2, an MPI call log, tied to one simulator |
| SimGrid's time-independent traces, BigSim, PSiNS | their own simulators | No: [ATLAHS](https://arxiv.org/html/2505.08936v1) (section 2.1) describes them as tightly coupled to one simulator and made for HPC; SimGrid's are text, like GOAL's |
| [Pallas](https://per3s.github.io/slides/Catherine_guelque_2025.pdf), [Pilgrim](https://sc21.supercomputing.org/proceedings/tech_paper/tech_paper_pages/pap177.html) | compact event logs for analysis | No: they store repeated sequences once. Relevant as an idea for smaller files, not as input for a simulator |
| Kineto JSON, Nsight SQLite | raw profiles | No: ATLAHS and Chakra are made from them |
| ns-3 | | No workload trace format |

ATLAHS compares sizes with Chakra only (its Fig. 9: GOAL files are "consistently and notably smaller"). We found no published comparison of
trace formats as simulator input that includes OTF2 or Parquet. This is a short search, not a systematic review.

## What the formats are for

| | GOAL text / binary (LogGOPSim, this project) | Chakra ET (MLCommons) | ns-3 | OTF2 (Score-P) | DUMPI (SST) |
|---|---|---|---|---|---|
| Consumer | LogGOPSim; ATLAHS's three backends (LogGOPSim, htsim, ns-3) | ASTRA-sim, Chakra tools | itself: a packet-level network simulator | Vampir, Scalasca, analysis tools | SST/macro replay |
| Content | one dependency DAG per rank: send/recv/calc with size, peer, tag, cpu, nic, finish- and start-dependencies | one DAG per rank: compute/memory/communication nodes, data and control dependencies, typed attributes | no workload trace format: workloads are C++ applications or flow lists; traces are outputs (pcap, ASCII, flow monitor) | timestamped event stream per location (enter/leave, MPI send/recv, metrics) + global definitions | timestamped MPI calls per rank |
| Dependencies | explicit (requires / irequires) | explicit (data_deps, ctrl_deps); no start-to-start dependency | – | implicit in time order | implicit in time order |
| Schema | legacy: fixed 39-byte records; self-describing: layout in the header, once per file | protobuf schema; attribute names repeated in every node | – | definitions section | fixed record types |
| Encoding | text; legacy: fixed width; self-describing: bit-packed, offset (main) or dictionary (dsc) per field | protobuf varints, length-prefixed messages | – | binary, with compression options | binary |
| Random access | per rank (rank table) and per record (fixed record size) | sequential (varint-framed stream) | – | per location | per rank |

ATLAHS (Shen et al., SC'25) uses GOAL as the common input of its LogGOPSim, htsim and ns-3
backends, so "ns-3 traces" for this project are the same GOAL schedules. ns-3 itself has no
workload format to compare file sizes with. Chakra ET is the closest format to GOAL: per-rank
dependency DAGs of compute and communication operations. Its main differences:

* **Self-describing per record, not per file.** Every Chakra node repeats its attribute names
  (`comm_size`, `comm_tag`, ...) and field tags, and every value is a varint. The self-describing
  GOAL format describes the layout once in the header and stores each value in exactly the bits
  its range needs.
* **No fixed record size.** A reader must parse a rank sequentially to find node *i*. LogGOPSim's
  reader instead computes the offset of node *i* directly, which on-demand decoding relies on.
* **Richer semantics.** Chakra has tensor and memory nodes, collective nodes and timing. GOAL has
  start-to-start dependencies (`irequires`), which Chakra cannot express. The converter maps them
  to `ctrl_deps`, which changes their meaning.

## Results

See `bench/results/formats/sizes.md` (generated) and the summary in `bench/results/dsc/README.md`.
The writers map only GOAL's standard fields. For the `custom` schema, the Chakra, OTF2 and Parquet sizes
therefore exclude the four custom fields, and so does the legacy size, which cannot store them.

* **Parquet files are 2.2–7.2× smaller** than the converter branch's default (38 against 92 MB for Llama 7B, 9 MB with zstd), and
  decoding a whole file takes only 17–64 ns per operation on one thread (`plan` 94, `jit` 57). Columns explain the size: equal neighbours
  collapse into runs, while our records have a fixed size, and the Parquet writer stores a dependency as a distance.
* **But a column can only be read page by page.** The specification calls pages
  ["indivisible"](https://github.com/apache/parquet-format#configurations) and recommends 8 KB for single-row lookups (which makes our files
  at most 2% larger). LogGOPSim reads one operation when its dependencies are done, and jumps between ranks. So the file would have to be
  decoded first: 47–50 B per operation in memory that the kernel cannot reclaim, more than upstream's simulator (39 B), main (10 B) or
  lazy decoding (4 B). Parquet also has no lists of *dependents*, which the simulator needs; they would be built while loading.
* **Consequence:** for storing traces, a columnar file is the better choice; for simulating, records of a fixed size. A reader that
  decodes a window per rank, or a conversion from Parquet, would be possible; neither was tried.
* **OTF2 takes 10–13 B per operation**, about as much as our format, without any dependency. This is a lower bound: one event per message,
  without the Enter and Leave of the MPI call.

## Where the bytes go, and how compressible the files are

Three scripts over the traces of the benchmark manifest; each docstring has the definitions. They read the
legacy file and, unless the generator's `<id>.final.bin` is of the build's commit, convert the kept GOAL text
with that build's txt2bin into a temporary directory that the script removes. Results go to a new campaign
directory under `$BENCH_RESULTS` (or `--out`). MB = 10^6 bytes.

```sh
export BENCH_WORK=~/lgs-bench-verify BENCH_TRACES=~/lgs-bench/traces    # python needs numpy
python3 bench/formats/size_breakdown.py --config bench/configs/dsc.json   # bytes per part and per cause
python3 bench/formats/entropy.py        --config bench/configs/dsc.json   # bits per field against H0
python3 bench/formats/compressibility.py --config bench/configs/dsc.json --jobs 4   # lz4, zstd -3/-19, xz -6
# Speeds: a timed run, so only on a quiet machine.
python3 bench/formats/compressibility.py --throughput TRACE_ID ...
```

`--max-legacy-bytes 500e6` leaves out the traces with larger legacy files (and says so in the output);
`--files NAME=LEGACY,V4[,GOAL]` takes files made elsewhere.

* Both size formulas must give the file size to the byte, the causes must add up to legacy minus version 4,
  and `entropy.py` compares every decoded standard value and index with the legacy file.
* H0 codes each value on its own with one distribution per field and trace. It is not a lower limit for
  compressors that use repetition.
* The throughput times include process start-up, so speeds on inputs of a few MB or less mostly measure that.
