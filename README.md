The LogGOPSim Toolchain
=======================

The tools in this repository are centered around LogGOPSim, a network simulator
based on the LogGP model.

For a full explanation of this model, please see the referenced publications. But in
short this model (as implemented in LogGOPSim) provides the following:
  
  * Matching semantics similar to MPI, i.e., a send matches a specific receive, thus both sender and receiver can influence matching, and dependencies between recv and send operations can be expressed, thus real-world applications can be simulated (unlike other simulators which rely on predefined traffic patterns).
  * Nessages take a uniform amount of time between any pair of hosts, regardless of other traffic (there are extensions of LogGOPSim which change that), thus large-scale simulations can be performed relatively fast, compared to packet-based simulators.
  
Parts of the toolchain
======================

 * LogGOPSim: The simulator itself. It consumes a GOAL binary file, which specifies the actions (send and receive) of each host in the simulated network and produces a timing report, i.e., the time at which each host finishes its execution (among other data).
 * Schedgen:  While it is possible to write a GOAL file for LogGOPSim by hand, this is not advised. Instead, the Schedgen tool can be used to create such files. Schedgen can produce GOAL files for single MPI collective operations, but also allows to produce GOAL files which mimic the communication patterns observed in ML training workloads. It can also convert traces of MPI applications into the GOAL format. In case Schedgen does not offer the communication pattern you want to simulate, it can be extended using a C++ or Python API.
 * Schedgen2: An experimental re-implementation of Schedgen in Python - while this offers features that Schedgen lacks it misses many things stil.
 * Txt2bin: The output of Schedgen is produced in a human-readable text format, which makes it easy to debug schedules, however, for large scale simulations the limiting resource is memory/cache, thus we convert the GOAL file into a space-efficient binary format before feeding it into LogGOPSim. The txt2bin tool performs this conversion. When invoking LogGOPSim, the user has the option of allowing "destructive reading" of the binary schedule, i.e., the input file is memory mapped and modified during the execution to limit further reduce the amount of memory required during large simulations.
 * liballprof: A wrapper library around MPI which records all MPI calls, including their non-data arguments, the MPI traces produced can be converted into the GOAL format by Schedgen.


Building the toolchain
======================

Requires CMake 3.20 or newer and a C++23 compiler/standard library.

On a recent Debian-based distro such as Ubuntu you can install the build dependencies with something like
```
sudo apt-get install cmake gengetopt re2c libgraphviz-dev python3 libclang-15-dev llvm-15-dev python3-clang-15 openmpi-bin openmpi-common libopenmpi-dev libunwind-dev
```
YMMV, but this is what we use in our CI pipeline.


This project uses cmake as its build tool:
```
 git clone [This repo]
 cd LogGOPSim
 mkdir build
 cd build
 cmake ../src/CMakeLists.txt
 make
```

Source organization
===================

The trace pipeline lives under `src/LogGOPSim/`:

| Directory | Responsibility |
|---|---|
| `goal_parsing/` | Parse GOAL rank graphs and TOML field declarations; collect trace statistics. |
| `binary_writing/` | Pack individual records and rank graphs, and write the binary trace. |
| `binary_reading/` | Access mapped binary traces and decode fields for consumers. |
| `trace_format/` | Shared types, layouts, encodings, binary metadata, and bit/byte helpers. |
| `simulators/` | Simulator adapters and simulator-specific execution code. |

`txt2bin.cpp` coordinates GOAL parsing, layout construction, and binary writing.
The two parsing passes use the same `GoalReader`; simulator adapters use the
binary reader. Both sides use the definitions in `trace_format/`.

Each simulator runs as its own program. `simulators/loggopsim/LogGOPSim.cpp`
contains LogGOPSim's `main`, command-line setup and event loop; its adapter
declares how binary fields map to `LogGOPSimNode`. ATLAHS keeps its own htsim
executable and calls the same binary reader through `AtlahsAdapter`. Generate
and convert the GOAL workload first, then invoke the desired simulator on the
binary file. Node decoding takes place inside that simulator process.

Inspecting a proposed schema
============================

```sh
./txt2bin -i example.goal -o example.bin --report-schema
```

This still writes the legacy binary. After conversion, it prints observed field
ranges, wildcard presence, value bases, suggested widths/bit offsets, and the
proposed padded node record size. Numeric values are proposed as unsigned offsets
from each field’s minimum; a field with the same value on every node uses no bits. Statistics are gathered in the normal pass, keeping one rank's graph
per thread in memory. The proposed size excludes headers and dependency-index arrays.
Values exceeding legacy storage widths produce errors instead of truncating.
A failed conversion may leave a partial output file; do not use it.

Writing the self-describing format
=================================

```sh
./txt2bin -i example.goal -o example.sd.bin --format self-describing --report-schema
```

This reads the input twice: first to infer field ranges and widths, then to write
the header, rank table, packed records, dependencies and roots. Both passes run on
several threads (see below). Custom fields are loaded automatically from
`config/custom_fields.toml`; declare their names/types there and supply their
values on each GOAL operation. Their ranges are inferred from those values.
Use `--custom-fields <file>` to read the declarations from another file. If the
default file does not exist, no custom fields are declared.

The simulator detects both formats automatically:

```sh
./LogGOPSim -f example.sd.bin
```

`--lazy-decoding` keeps ready nodes as indices and dependency counts in memory instead of
in the mapped schedule: each node is decoded once, when it is executed, and the file is never
written. It produces the same simulation and cannot be combined with `--save-mem`.

### Parallel first pass

The first pass (parsing and field statistics, plus writing for legacy output) runs on
several OpenMP threads. The input is memory-mapped and split after each rank block's
closing brace; each thread parses whole ranks and keeps its own statistics, which are
merged at the end. Legacy ranks are still written in rank order. Output bytes, reports
and error messages are identical to a sequential pass; when several ranks are invalid,
the error of the lowest rank is reported. Use `--threads N` (or `OMP_NUM_THREADS`) to
choose the thread count; inputs that cannot be mapped, such as pipes, are read
sequentially. Where ranks are written in rank order, parsing runs at most four ranks per
thread ahead of the writer, which bounds the graphs held in memory. Unlike the sequential reader,
the parallel one rejects a second `num_ranks` declaration with a different value.

`first_pass_bench GOAL_FILE THREADS REPETITIONS` times this pass alone; `THREADS=0`
selects the sequential reader for comparison.

### Parallel second pass

Self-describing output reuses the same mapping and rank blocks for its second pass. Each
thread parses a rank again and packs its records with its own copy of the packer; only
appending the packed bytes runs in rank order. The rank table is kept in memory and
written once at the end. Packed ranks wait for their turn in a window of four ranks per
thread; no thread waits for its predecessor, only when it is a full window ahead. Pipes
use the streamed reader for both passes.

Omit `--format` or use `--format legacy` to retain the original output format. Legacy output omits custom
values and prints a warning when they are declared. Keep the input unchanged
between passes, and use a different output file. A failure while writing may
leave partial output.

Tests
=====

From the build directory, `ctest` runs all tests, `ctest -L unit` only the fast
unit tests and `ctest -L integration` the end-to-end conversion and simulation
checks. The optional ATLAHS integration defaults to `OFF`. Enable it with
`-DBUILD_ATLAHS=ON`; the normal build then includes its backend and tests; see `src/LogGOPSim/simulators/atlahs/README.md`.

- `tests/unit/`: GoogleTest tests of the C++ code, which CMake fetches unless version 1.15
  or newer is installed. `ctest` lists each test case, so `ctest -R 'TraceReaderTest\.'`
  runs one suite; each program also runs on its own, for example
  `./test_decode_plan --gtest_filter='*orc*'`. Shared helpers are in `TestHelpers.hpp`.
- `tests/integration/`: pytest tests that run the built programs (converter, LogGOPSim and
  ATLAHS's NDP simulator) and compare their output; `ctest` runs one test per file. They
  need pytest (`pip install -r tests/integration/requirements.txt`) in the interpreter of
  CMake's `TEST_PYTHON`; without it, CMake does not register them. From the repository
  root, `python3 -m pytest tests/integration` runs them against `build/`, and
  `-k eager` selects single cases. Fixtures and helpers are in `conftest.py` and
  `helpers.py`.
- `tests/data/`: custom-field declarations, saved reference results and the list of
  recorded ATLAHS traces, used by both.

The generator/converter/simulator smoke checks and MPI wrapper checks run in
fresh temporary directories. Missing core programs fail. ATLAHS-specific unit and integration tests are
disabled unless `BUILD_ATLAHS=ON`; direct pytest runs also honor this build
setting, even if old backend binaries remain. Enabled CTest runs require the
ATLAHS inputs and executable.
The runner correctness checks verify the selected decoder and compare complete
simulations with the legacy format. They do not measure speed; that belongs in
`bench/`. `LOGGOPSIM_TRACE_DECODER=1` prints the actual decoder to stderr.

Benchmarks
==========

`bench/` holds the decoding benchmarks (Google Benchmark), a profiling script and the
end-to-end decode-share measurement; see [`bench/README.md`](bench/README.md). In short:

```sh
cmake --build build --target bench_traces decode_bench
build/bench/decode_bench --benchmark_filter='^ReadNodes/'
```

Project report
==============

Read the [report PDF](report/project_report.pdf). Edit
[`report/project_report.tex`](report/project_report.tex) directly;
figures live in `report/diagrams/` and shared styling in `report/plan-style.sty`.
From the repository root, rebuild with:

```sh
./report/build.sh
```

Requires TeX Live or MacTeX with `latexmk`, pdfLaTeX, TikZ, Latin Modern,
`geometry`, `microtype`, `longtable`, `booktabs`, `enumitem`, `listings`,
`graphicx` and `hyperref`. Build auxiliaries stay in `report/build/`;
the script copies the finished PDF to `report/project_report.pdf`.

Further documentation
=====================

* `doc/binary_header.md`: the self-describing binary format.
* `src/LogGOPSim/simulators/README.md`: connecting a simulator to the binary reader.
* `src/LogGOPSim/simulators/atlahs/README.md`: the ATLAHS integration.
* `tests/data/reference/README.md`: the saved reference results.

Behaviour changes compared with upstream LogGOPSim
==================================================

Results are unchanged for valid schedules, with one bug fix:

* **Eager messages matched by a larger receive.** If a message of at most `S`
  bytes arrived before a receive with a larger buffer was posted, the receive
  side treated it as rendezvous and completed the sender twice, which produced
  wrong finish times. The receive side now uses the message's size, as the
  sender does.
* **Ranks without operations** are now supported; upstream crashed on them.
* **Invalid schedules are rejected during conversion**, for example peers
  outside `num_ranks` or values exceeding the legacy field widths. Upstream
  converted them and the simulator could crash or truncate values.

Simple usage example
====================

```
  # we assume we are in the build folder, i.e., completed the steps above
 ./schedgen --commsize 20 --datasize 1024 --ptrn binomialtreereduce -o example.goal  # generate a GOAL text file for a simple pattern (a reduction using a binomial tree, for 20 hosts, each host contributing 1024 bytes)
 ./txt2bin -i example.goal -o example.bin   # convert the GOAL text file into the binary format required by LogGOPSim
 ./LogGOPSim -f example.bin                 # run LogGOPSim with default parameters (see output below, try running with --help to see how to change them)                                      
  LogGP network backend; size: 8 (1 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=8, S=65535
  PERFORMANCE: Processes: 8 	 Events: 21 	 Time: 0 s 	 Speed: inf ev/s
  Times: 
  Host 0: 34914
  Host 1: 24776
  Host 2: 13138
  Host 3: 13138
  Host 4: 1500
  Host 5: 1500
  Host 6: 1500
  Host 7: 1500
```
