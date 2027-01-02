# Numbers that the report leaves out

The evaluation in `report/final-report/course_report.tex` keeps the numbers that support its answers, and the appendix
(`appendix.tex`) gives the details. These are the others from the same measurements. `check_claims.py` recomputes them from
the raw data like those of the report (`bash bench/paper/rebuild.sh OUT_DIR`); `claims.csv` names the campaign, script and
formula of each. "Ours" is commit 52351b2, MB means 10^6 bytes.

## Traces and sizes

- The 29 traces have 158 million operations.
- The recorded traces shrink from 2,201 to 610 MB, the generated ones from 5,014 to 969 MB.
- The eight new fields cost 1.000 bytes per operation on the recorded Llama 7B with 16 GPUs.

## Are the results the same?

- 316 simulations have the same start and end of every operation, 16 on the longest stencil the same finishing time.
- The 120 simulations with other parameters use 15 traces.

## Simulation time

- On the recorded traces, the three changes together save 0.1 s, with 95\% CIs within 0.2 s.
- Our reader checks every legacy record, which cost up to 1\% in a test.

## Memory

- The versions killed at 128 MiB ran 3 times.
- On the recorded traces, lazy decoding needs 6.1 times less private memory than upstream with new files and 5.7 times less with legacy files.

## Conversion and decoding

- Limited to 256 MiB, our converter needs 192 MB for the stencil with 5·10⁷ operations, upstream's 179 MB.
- Limited to 256 MiB, upstream, with `sync()`, converts the stencil with 5·10⁷ operations in 58.4 s.
- Limited to 256 MiB, our converter writes a 10\% larger file.
- Eight conversions at once each take 31 to 35\% longer than one alone.
- With threads that sleep instead of spinning, the conversion on 8 threads takes 1.00 times as long.
- `jit` compiles for 0.2 s at 10⁶ operations and for 0.5 s at 2·10⁷.
- Over 17 traces, `auto` takes 26.3 s and `plan` 27.4 s.
- With an empty cache, `orc` beats `plan` on stencils from 10⁶ operations, `jit` not even at 2·10⁷.

## Traces and GPU

- The 29 traces are 13 recorded and 16 generated ones.
- Compact files also suit GPUs, as copying takes longer than decoding: for five traces on an RTX 2080, both take 89 ms from our files (an earlier version) and 226 ms from legacy files.

## ATLAHS

- In the 25 cases with our median outside the range of upstream's seeds, it is 44\% shorter to 10\% longer than upstream's.
- In an example, upstream ATLAHS starts an operation that waits for a send to its own rank after 1,355 instead of 1,000,000 ns.
- Built as C++23, the fork takes another pull queue in htsim's NDP receiver. With the same message matching, this moves no median outside the range of upstream's seeds.
- In the recorded Llama 7B run with 4 uplinks per switch, the finishing time differs by up to 0.10\% between seeds.
