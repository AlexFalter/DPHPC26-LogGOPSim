# Comparison with other trace formats (supervisor note e: "compare with other traces, ns-3, Chakra, ...")

`goal_to_chakra.py` writes a GOAL trace as MLCommons Chakra execution traces, and
`compare_formats.py` measures the same workload as GOAL text, legacy binary, the self-describing
format (main and `feature/disk-scan-conversion`) and Chakra ET, raw and with gzip/xz.

```sh
BENCH_WORK=~/lgs-bench python3 bench/formats/compare_formats.py stencil3d-p64-n1e6-inferred \
    atlahs_icon_64-p64-n3.09815e6-inferred ...   # traces whose GOAL text the manifest kept
```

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
`goal_to_chakra.py` maps only GOAL's standard fields. For the `custom` schema, the Chakra size
therefore excludes the four custom fields, and so does the legacy size, which cannot store them.
