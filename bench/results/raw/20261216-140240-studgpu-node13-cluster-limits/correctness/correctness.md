# Correctness report

Created 2026-12-16T13:03:14Z on studgpu-node13.inf.ethz.ch; overall: **pass**.

## Simulator results vs BASE

| trace | config | status | detail |
|---|---|---|---|
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | BASE | pass | reference |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | DSC-interp | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | LAZY-interp | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | MAIN-interp | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | MAIN-spec-warm | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | BASE | pass | reference |
| stencil3d-p64-n1e7-inferred | DSC-interp | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | LAZY-interp | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | MAIN-interp | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | MAIN-spec-warm | pass | identical to BASE |
| stencil3d-p64-n5e7-inferred | – | missing_trace | |

## Byte identity of legacy/self-describing files written by NEW/omp vs BASE/master

| trace | writer | identical to |
|---|---|---|

## Validation-failure tests

| test | expected | exit | result | output |
|---|---|---|---|---|
| missing required custom field gpu_id is rejected at load time | failure | 3 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/tmp/lgs-bench-16131/work/traces/atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.sd.bin","field":"gpu_id","ac` |
| legacy trace has no custom fields: gpu_id rejected | failure | 3 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/tmp/lgs-bench-16131/work/traces/atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.legacy.bin","field":"gpu_id"` |
| txt2bin --format legacy rejects: cpu 256 exceeds the 8-bit cpu field | failure | 1 | pass | `txt2bin: Legacy cpu exceeds 255` |
| txt2bin --format self-describing rejects: cpu 256 exceeds the 8-bit cpu field | failure | 1 | pass | `txt2bin: Legacy cpu exceeds 255` |
| (upstream txt2bin, informational) cpu 256 exceeds the 8-bit cpu field | success | 0 | info | `` |
| txt2bin --format legacy rejects: tag 2^32 exceeds the 32-bit tag field | failure | 1 | pass | `txt2bin: Legacy tag exceeds uint32_t` |
| txt2bin --format self-describing rejects: tag 2^32 exceeds the 32-bit tag field | failure | 1 | pass | `txt2bin: Legacy tag exceeds uint32_t` |
| (upstream txt2bin, informational) tag 2^32 exceeds the 32-bit tag field | success | 0 | info | `` |
| txt2bin --format legacy rejects: peer outside num_ranks | failure | 1 | pass | `txt2bin: Peer is outside num_ranks` |
| txt2bin --format self-describing rejects: peer outside num_ranks | failure | 1 | pass | `txt2bin: Peer is outside num_ranks` |
| (upstream txt2bin, informational) peer outside num_ranks | success | 0 | info | `` |
| txt2bin --format self-describing rejects: custom unsigned value 2^64 exceeds uint64 | failure | 1 | pass | `txt2bin: Invalid unsigned value for 'gpu_id'` |
| txt2bin --format self-describing rejects: negative value for an unsigned custom field | failure | 1 | pass | `txt2bin: Invalid unsigned value for 'gpu_id'` |
| txt2bin --format self-describing rejects: declared custom field missing on an operation | failure | 1 | pass | `txt2bin: Missing custom field 'gpu_id' on operation 'l1'` |
| NEW rejects a truncated self-describing trace | failure | 1 | pass | `LogGOPSim: Truncated byte buffer` |
| NEW rejects an unknown format | failure | 1 | pass | `LogGOPSim: Unrecognized schedule format` |
| BASE --save-mem run on a copy succeeds | success | 0 | pass | `The schedule will be invalid after this simulation! LogGP network backend; size: 4 (41 CPUs, 4 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=4, S=65535 PERFORMANCE:` |
| BASE: a trace consumed by --save-mem is rejected afterwards | failure | 1 | pass | `This is serialized goal schedule was invalidated by a prior simulation run!` |
| NEW --save-mem run on a copy succeeds | success | 0 | pass | `The schedule will be invalid after this simulation! LogGP network backend; size: 4 (41 CPUs, 4 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=4, S=65535 PERFORMANCE:` |
| NEW: a trace consumed by --save-mem is rejected afterwards | failure | 1 | pass | `LogGOPSim: Schedule was invalidated by a prior simulation run` |
