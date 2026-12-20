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

`src/` follows the pipeline, from generating a schedule to simulating it:

| Directory | Responsibility |
|---|---|
| `generation/` | Produce GOAL schedules: Schedgen and Schedgen2, and the liballprof MPI tracers. |
| `conversion/` | `txt2bin`: its passes, configuration, the rank interface they share (`RankView`), the trace statistics and the encoding choice. |
| `conversion/goal_parsing/` | Parse GOAL rank graphs, sequentially or in parallel. |
| `conversion/goal_scan/` | Scan GOAL text into columns, on CPU threads or the GPU, in memory or to disk. |
| `conversion/writing/` | Pack individual records and rank graphs, and write the binary trace. |
| `format/` | Shared types, layouts, binary metadata, and bit/byte helpers, used by both the converter and the readers. |
| `format/encodings/` | The field encodings (offset, dictionary) and the type that chooses between them; add new encodings here. |
| `reading/` | Access mapped binary traces and decode fields for consumers; `reading/decoding/runners/` holds the plan runners. |
| `simulators/` | Simulator adapters and simulator-specific execution code (LogGOPSim, ATLAHS). |
| `visualization/` | Drawviz, which draws simulation timelines. |

`conversion/txt2bin.cpp` coordinates GOAL parsing, layout construction, and binary writing.
Its passes see each rank through `conversion/RankView.hpp`, whether parsed from the text
or read back from the temporary file; simulator adapters use the binary reader. Both sides
use the definitions in `format/`.

Each simulator runs as its own program. `simulators/loggopsim/LogGOPSim.cpp`
contains LogGOPSim's `main`, command-line setup and event loop; its adapter
declares how binary fields map to `LogGOPSimNode`. ATLAHS keeps its own htsim
executable and calls the same binary reader through `AtlahsAdapter`. Generate
and convert the GOAL workload first, then invoke the desired simulator on the
binary file. Node decoding takes place inside that simulator process.

Inspecting a proposed schema for legacy output
==============================================

```sh
./txt2bin -i example.goal -o example.bin --format legacy --report-schema
```

This writes the legacy binary. After conversion, it prints observed field
ranges, wildcard presence, value bases, suggested widths/bit offsets, and the
proposed padded node record size. Numeric values are proposed as unsigned offsets
from each field’s minimum; a field with the same value on every node uses no bits. Statistics are gathered in the normal pass, keeping one rank's graph
per thread in memory. The proposed size excludes headers and dependency-index arrays.
Values exceeding legacy storage widths produce errors instead of truncating.
A failed conversion may leave a partial output file; do not use it.

Writing the self-describing format
=================================

```sh
./txt2bin -i example.goal -o example.sd.bin --report-schema
```

This takes two passes over the input (three when `auto` may pick a dictionary, see below):
first to infer field ranges and widths, then to write the header, packed records,
dependencies, roots and rank table. Only the first pass parses the GOAL text; it keeps the
parsed ranks in a temporary file, which the later passes read (see [Reading the input](#reading-the-input)).

`config/txt2bin.toml` configures the conversion (`--config <file>` reads another file; without
the default file, all defaults apply and no custom fields are declared). Its `[[custom]]`
entries declare custom fields by name and type; every GOAL operation then supplies their
values, from which their ranges are inferred. Its `[standard]` table chooses encodings for
standard fields by name, and a custom field's `encoding` property chooses its own; fields
without one use `--encoding` (default `auto`). The file documents each choice:

- `offset` stores value − minimum.
- `dictionary` stores the value's index among the field's distinct values, which the header
  lists bit-packed relative to the smallest one.
- `renumber` stores the same index but the header lists no values, so readers get the index
  itself (0, 1, 2, …). Only custom fields and `tag` can use it, since only equality and order
  survive.
- `auto-renumber` picks offset or renumber per field, for the same fields as `renumber`: it
  renumbers whenever the index needs fewer bits than the offset, as no values are stored.
- A `dictionary` or `renumber` field whose values do not fit its share of `--memory-limit` uses
  offset encoding instead, which keeps every value; the schema report names it.
- `auto` picks offset or dictionary per field: a dictionary when the bits it saves over all
  nodes exceed its header entries. The first pass estimates each field's number of distinct
  values in constant memory (HyperLogLog, 4 KiB per field). Fields that may gain even for a
  count three standard errors below the estimate collect their values in another pass, and
  the exact count then decides. Collecting stops for a field whose values exceed its share of
  `--memory-limit` (split among threads and the fields collecting values, 16 bytes per value);
  that field uses offset encoding, and the schema report names it. Table lookups cost no
  measurable decode time (see `prefers_indices` in `conversion/TraceAnalysis.cpp`), so they
  carry no penalty.

`depcnt` and `type` cannot use a dictionary or renumbered codes.

The simulator detects both formats automatically:

```sh
./LogGOPSim -f example.sd.bin
```

`--lazy-decoding` keeps ready nodes as indices and dependency counts in memory instead of
in the mapped schedule: each node is decoded once, when it is executed, and the file is never
written. It produces the same simulation and cannot be combined with `--save-mem`.

### Reading the input

The configuration file says what the output holds (encodings and custom fields); command-line
options say how a run executes, which never changes the output bytes. Self-describing output
takes two or three passes over the input, and `--read` chooses how they read it:

| `--read` | What happens | Costs |
|---|---|---|
| `auto` (default) | `scan-cpu`, or `parse-once` if the scan cannot read the input. | Those of the mode it picks. |
| `parse-once` | The first pass parses the text and keeps each parsed rank in a temporary file, offset-encoded with that rank's own value ranges; the later passes read it. | Disk about the size of an offset-encoded output; one rank per thread in memory. Works for pipes. |
| `parse-each-pass` | Every pass parses the text. | No file, but two or three parses; needs a regular file. |
| `scan-cpu` | The first pass scans the text on all CPU threads into columns of the whole trace; every pass reads the ranks from them. If the columns could exceed the memory limit, it scans in windows instead, stores the columns in temporary files, and resolves the labels of each rank in a table until the rank ends. | In memory, the columns (about 0.9 GB for a 1 GB trace); the fastest way for traces with few, large ranks. On disk, memory for a window and the labels of the largest rank, and disk for the columns, about two thirds of the input. |
| `scan-gpu` | The same scan on the GPU (Metal or CUDA); the scan to disk still runs on the CPU. | As `scan-cpu`, plus a GPU. |

Parsing runs one rank per thread, so a trace with fewer ranks than cores leaves cores idle; the
scan splits the work by line instead. The scan reads the common forms of GOAL lines; for any
other input, including invalid input and pipes, `txt2bin` parses once instead (with a warning
when a scan was explicitly requested). `--memory-limit` sets the budget for scanning to disk
instead of memory, disk scan windows, parser concurrency, and dictionary collection. It defaults to a
quarter of physical memory and accepts byte counts or suffixes `K`, `M`, and `G` in powers of
1,024. Parsing still needs room for at least one rank, and the final pass buffers packed rank
data. Use the same budget when comparing output bytes because the dictionary budget can affect
encoding.

Temporary files go next to the output unless `--temporary-directory` selects another directory.
Use a disk-backed directory for large traces. The files are unlinked when created and released
when the process exits. If the disk scan cannot write its files, the converter tries parsing
once. If that temporary file also fails, `txt2bin` warns and parses again in the later passes.
Piped input can be read only once and fails if it cannot be spooled. `--report-schema` states
how the input was read. Legacy output parses in a single pass.

The GPU scan runs on Metal (macOS) or CUDA, chosen at build time by `LOGGOPSIM_GPU_SCAN`
(`AUTO`, `METAL`, `CUDA` or `OFF`; `AUTO` takes Metal on macOS, else CUDA if `nvcc` is found).
The kernels are in `conversion/goal_scan/ScanKernels.h`, shared by the CPU and both GPU APIs.

#### Testing the GPU scan on a CUDA machine

The CUDA backend is built when CMake finds `nvcc`; `-DLOGGOPSIM_GPU_SCAN=CUDA` makes a missing
`nvcc` an error instead of a silent build without the scan. It compiles for the GPU of the
build machine (CMake 3.24+, otherwise for compute capabilities 7.0,
8.0 and 9.0; set `CMAKE_CUDA_ARCHITECTURES` to change that).

```bash
cmake -S src -B build -DLOGGOPSIM_GPU_SCAN=CUDA        # prints "txt2bin GPU scan: CUDA"
cmake --build build --target txt2bin schedgen test_rank_source test_converter_config -j
# Unit tests (scanned ranks equal parsed ones) and the integration test (output equal to
# parsing, and the input really was scanned on CPU threads and the GPU):
ctest --test-dir build -R "Scan|ScannedLines|RankSource|ConverterConfig" --output-on-failure
ctest --test-dir build -L gpu --output-on-failure
# Per-pass times of each way to read the input (--read), on a generated or a recorded trace:
build/schedgen --ptrn binomialtreebcast --commsize 65536 -o /tmp/bcast_64k.goal
python3 bench/traces/vary_fields.py sparse /tmp/bcast_64k.goal /tmp/sparse_64k.goal
python3 bench/conversion/conversion_passes.py /tmp/sparse_64k.goal --threads 1,8
python3 bench/conversion/conversion_passes.py InterNode_MicroEvents_Dependency.goal \
    --config tests/data/atlahs_fields.toml --threads 1,8
```

On the student cluster, `cluster/run.sh [GOAL]` does all of this from your machine. It needs an
SSH host alias `student-cluster` for `student-cluster.inf.ethz.ch`. It copies the checkout to
`~/LogGOPSim` there and, once, installs the tools the cluster lacks (gengetopt, re2c, Graphviz
and pytest) into a conda-forge environment, `~/loggopsim-env` (`cluster/setup.sh`). Then it
runs `cluster/job.sh` on an RTX 5060 Ti node (Slurm account `dphpc`), which builds with CUDA,
runs the tests above, times the passes on sparse_64k and, if given, on GOAL, a trace on the
cluster such as the Llama recording, and prints the results.

A unit test that prints `[  SKIPPED ]` with "no GPU scan" means the build or the machine has
no usable GPU; the integration test and the benchmark fail in that case instead of passing
silently. If txt2bin warns that the GPU scan failed, the warning says why (e.g. no CUDA GPU,
or a CUDA error).

Every pass runs on several OpenMP threads, one rank at a time per thread. The input is
memory-mapped and split after each rank block's closing brace; each thread parses whole
ranks and keeps its own statistics, which are merged at the end. The writing pass packs
ranks in parallel and writes them in rank order, as does the legacy writer. Output bytes,
reports and error messages are identical to a sequential pass; when several ranks are
invalid, the error of the lowest rank is reported. Use `--threads N` (or `OMP_NUM_THREADS`)
to choose the thread count; inputs that cannot be mapped, such as pipes, are parsed
sequentially. Each thread holds one rank at a time. Unlike the sequential reader, the
parallel one rejects a second `num_ranks` declaration with a different value. Ranks are the
unit of work, so a trace uses at most as many threads as it has ranks.

The build requires OpenMP unless configured with `-DLOGGOPSIM_OPENMP=OFF`, which builds a
serial `txt2bin`. Apple's compilers ship without it: install `libomp` with Homebrew, which
CMake then finds by itself, or point `OpenMP_ROOT` at another installation.

`first_pass_bench GOAL_FILE THREADS REPETITIONS` times this pass alone; `THREADS=0`
selects the sequential reader for comparison.

Use `--format legacy` to write the original output format instead. Legacy output omits custom
values and prints a warning when they are declared. Keep the input unchanged
between passes, and use a different output file. A failure while writing may
leave partial output.

Tests
=====

From the build directory, `ctest` runs all tests, `ctest -L unit` only the fast
unit tests and `ctest -L integration` the end-to-end conversion and simulation
checks. The optional ATLAHS integration defaults to `OFF`. Enable it with
`-DBUILD_ATLAHS=ON`; the normal build then includes its backend and tests; see `src/simulators/atlahs/README.md`.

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

**Final report (work on this one):** [`report/final-report/course_report.tex`](report/final-report/course_report.tex),
the 8-page report in the course template, with its figures (`fig-*.tex`) and
bibliography in the same folder. Read the [PDF](report/final-report/course_report.pdf);
rebuild with `make` in `report/final-report/` (pdfLaTeX, BibTeX, TikZ, pgfplots).

**Old material (reference only):** `report/old-report/` holds the long
project report ([PDF](report/old-report/project_report.pdf)), both presentations
with their notes, and the diagrams they share. Rebuild the long report with
`./report/old-report/build.sh`; its auxiliaries stay in `report/old-report/build/`.

Further documentation
=====================

* `doc/binary_header.md`: the self-describing binary format.
* `src/simulators/README.md`: connecting a simulator to the binary reader.
* `src/simulators/atlahs/README.md`: the ATLAHS integration.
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
