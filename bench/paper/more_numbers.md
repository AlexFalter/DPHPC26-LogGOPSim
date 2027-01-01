# Numbers that the report leaves out

The evaluation in `report/final-report/course_report.tex` keeps the numbers that support its answers. These are the others from
the same measurements. `check_claims.py` recomputes them from the raw data like those of the report (`bash bench/paper/rebuild.sh
OUT_DIR`); `claims.csv` names the campaign, script and formula of each. "Ours" is commit 52351b2, MB means 10^6 bytes.

## Traces and sizes

- The 29 traces have 158 million operations.
- The recorded traces shrink from 2,201 to 610 MB, the generated ones from 5,014 to 969 MB.
- A record of MoE 8x8B takes 88 bits.
- Coding every value on its own at its empirical entropy would take 7.3 instead of 10.0 bytes per operation.
- Padding records to whole bytes costs 1\% of what is saved.
- Bytes per operation: ours 9.9, Parquet 4.8; compressed, Arrow 2.9, Parquet 1.0 and HDF5 0.4.
- The eight new fields cost 1.000 bytes per operation on the recorded Llama 7B with 16 GPUs.

## Are the results the same?

- 316 simulations have the same start and end of every operation, 16 on the longest stencil the same finishing time.
- The 120 simulations with other parameters use 15 traces.

## Simulation time

- On the seven HPC traces, grouped retries cost 0.8 s.
- On the recorded traces, the three changes together save 0.1 s, with 95\% CIs within 0.2 s.
- Without all three changes, MoE 8x8B takes 491 s, longer than upstream built as C++23 (425 s, 3 runs each).
- Loading an index with one memory access lowers the cost of the format on the generated traces from 2.9\% to -1.4\%.
- On the Xeon, ours with the new format is 1.00× as fast as upstream on the HPC traces; each version ran MoE 8x8B 3 times.
- With lazy decoding, the format costs 20.0\% and 6.3\% on the Xeon.
- With L = 500, o = 200, g = 50 and G = 1, the queue of MoE 8x8B hands out 3,766 million operations with upstream and 20.5 million with ours.
- Our reader checks every legacy record, which cost up to 1\% in a test.
- The stencil with 10⁶ operations takes 0.38 s with four custom fields and without them.

## Memory

- With the mapped file's pages, upstream needs 4,643 MB, ours 4,690 MB with the legacy file and 1,280 MB with the new one; with lazy decoding 5,090 and 1,378 MB.
- The 4-byte counters of lazy decoding take 400 MB of the 448 MB with the legacy file.
- MoE 8x8B needs 500 MB with upstream, 547 MB with ours and the legacy file and 235 MB with the new one.
- Over the ten recorded traces, lazy decoding with the new format needs 136 MB with `plan`, which compiles nothing.
- Eight runs of Llama 7B at once need 1,666 MB and 3.2 s with upstream, 538 MB and 2.4 s with ours and new files, 221 MB and 1.9 s with legacy files and lazy decoding.
- The versions killed at 128 MiB ran 3 times.

## Conversion and decoding

- With `sync()`, upstream's converter takes 66.8 s.
- Limited to 256 MB, our converter needs 192 MB for the stencil with 5·10⁷ operations, upstream's 179 MB.
- Limited to 256 MB, our converter writes a 10\% larger file.
- Eight conversions at once each take 31 to 35\% longer than one alone.
- `jit` compiles for 0.2 s at 10⁶ operations and for 0.5 s at 2·10⁷.
- Over 17 traces, `auto` takes 26.3 s and `plan` 27.4 s.
- With an empty cache, `orc` beats `plan` on stencils from 10⁶ operations, `jit` not even at 2·10⁷.

## ATLAHS

- In the 25 cases with our median outside the range of upstream's seeds, it is 44\% shorter to 10\% longer than upstream's.
- In an example, upstream ATLAHS starts an operation that waits for a send to its own rank after 1,355 instead of 1,000,000 ns.
- Built as C++23, the fork takes another pull queue in htsim's NDP receiver. With the same message matching, this moves no median outside the range of upstream's seeds.
