# Correctness report

Created 2026-12-31T11:58:41Z on studgpu-node13.inf.ethz.ch; overall: **pass**.

## Traces excluded from simulation

none

## Simulator results vs BASE

| trace | config | status | detail |
|---|---|---|---|
| alltoall-p64-n1e6-inferred | BASE | pass | reference |
| alltoall-p64-n1e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | BASE | pass | reference |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | BASE | pass | reference |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | BASE | pass | reference |
| atlahs_grok_32-p32-n4.0616e6-inferred | FINAL-legacy | pass | identical to BASE |
| atlahs_grok_32-p32-n4.0616e6-inferred | FINAL-legacy-lazy | pass | identical to BASE |
| atlahs_grok_32-p32-n4.0616e6-inferred | FINAL-new | pass | identical to BASE |
| atlahs_grok_32-p32-n4.0616e6-inferred | FINAL-new-lazy | pass | identical to BASE |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | BASE | pass | reference |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | FINAL-legacy | pass | identical to BASE |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | FINAL-legacy-lazy | pass | identical to BASE |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | FINAL-new | pass | identical to BASE |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | FINAL-new-lazy | pass | identical to BASE |
| atlahs_icon_64-p64-n3.09815e6-inferred | BASE | pass | reference |
| atlahs_icon_64-p64-n3.09815e6-inferred | FINAL-legacy | pass | identical to BASE |
| atlahs_icon_64-p64-n3.09815e6-inferred | FINAL-legacy-lazy | pass | identical to BASE |
| atlahs_icon_64-p64-n3.09815e6-inferred | FINAL-new | pass | identical to BASE |
| atlahs_icon_64-p64-n3.09815e6-inferred | FINAL-new-lazy | pass | identical to BASE |
| atlahs_lammps_64-p64-n1.01853e6-inferred | BASE | pass | reference |
| atlahs_lammps_64-p64-n1.01853e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | BASE | pass | reference |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | FINAL-legacy | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | FINAL-legacy-lazy | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | FINAL-new | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | FINAL-new-lazy | pass | identical to BASE |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | BASE | pass | reference |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | FINAL-legacy | pass | identical to BASE |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | FINAL-legacy-lazy | pass | identical to BASE |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | FINAL-new | pass | identical to BASE |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | FINAL-new-lazy | pass | identical to BASE |
| atlahs_milc_32-p32-n1.05539e7-inferred | BASE | pass | reference |
| atlahs_milc_32-p32-n1.05539e7-inferred | FINAL-legacy | pass | identical to BASE |
| atlahs_milc_32-p32-n1.05539e7-inferred | FINAL-legacy-lazy | pass | identical to BASE |
| atlahs_milc_32-p32-n1.05539e7-inferred | FINAL-new | pass | identical to BASE |
| atlahs_milc_32-p32-n1.05539e7-inferred | FINAL-new-lazy | pass | identical to BASE |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | BASE | pass | reference |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | FINAL-legacy | pass | identical to BASE |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | FINAL-new | pass | identical to BASE |
| atlahs_openmx_32-p32-n1.38822e6-inferred | BASE | pass | reference |
| atlahs_openmx_32-p32-n1.38822e6-inferred | FINAL-legacy | pass | identical to BASE |
| atlahs_openmx_32-p32-n1.38822e6-inferred | FINAL-legacy-lazy | pass | identical to BASE |
| atlahs_openmx_32-p32-n1.38822e6-inferred | FINAL-new | pass | identical to BASE |
| atlahs_openmx_32-p32-n1.38822e6-inferred | FINAL-new-lazy | pass | identical to BASE |
| dp_nccl-p64-n1e7-inferred | BASE | pass | reference |
| dp_nccl-p64-n1e7-inferred | FINAL-legacy | pass | identical to BASE |
| dp_nccl-p64-n1e7-inferred | FINAL-legacy-lazy | pass | identical to BASE |
| dp_nccl-p64-n1e7-inferred | FINAL-new | pass | identical to BASE |
| dp_nccl-p64-n1e7-inferred | FINAL-new-lazy | pass | identical to BASE |
| stencil3d-p32768-n1e7-inferred | BASE | pass | reference |
| stencil3d-p32768-n1e7-inferred | FINAL-legacy | pass | identical to BASE |
| stencil3d-p32768-n1e7-inferred | FINAL-legacy-lazy | pass | identical to BASE |
| stencil3d-p32768-n1e7-inferred | FINAL-new | pass | identical to BASE |
| stencil3d-p32768-n1e7-inferred | FINAL-new-lazy | pass | identical to BASE |
| stencil3d-p64-n1e6-custom | BASE | pass | reference |
| stencil3d-p64-n1e6-custom | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | BASE | pass | reference |
| stencil3d-p64-n1e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | BASE | pass | reference |
| stencil3d-p64-n1e6-wide | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | BASE | pass | reference |
| stencil3d-p64-n1e7-inferred | FINAL-legacy | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | FINAL-legacy-lazy | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | FINAL-new | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | FINAL-new-lazy | pass | identical to BASE |

## Byte identity of legacy/self-describing files written by NEW/omp vs BASE/master

| trace | writer | identical to |
|---|---|---|

## Validation-failure tests

| test | expected | exit | result | output |
|---|---|---|---|---|
| missing required custom field gpu_id is rejected at load time | failure | 3 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/tmp/lgs-bench-20657/work/traces/atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin","field":"gpu_id","acce` |
| legacy trace has no custom fields: gpu_id rejected | failure | 3 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/tmp/lgs-bench-20657/work/traces/atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.legacy.bin","field":"gpu_id","acc` |
| present custom field gpu_id is accepted | success | 0 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/tmp/lgs-bench-20657/work/traces/stencil3d-p64-n1e6-custom.final.bin","field":"gpu_id","accepted":true,"e` |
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
| BASE legacy: an unmatched receive prints 'queue on host' (exit status 0) | success | 0 | pass | `LogGP network backend; size: 2 (1 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=2, S=65535 PERFORMANCE: Processes: 2 	 Events: 2 	 Time: 0 s 	 Speed: inf ev` |
| NEW legacy: an unmatched receive prints 'queue on host' (exit status 1) | failure | 1 | pass | `LogGP network backend; size: 2 (1 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=2, S=65535 PERFORMANCE: Processes: 2 	 Events: 2 	 Time: 0 s 	 Speed: inf ev` |
| NEW self-describing: an unmatched receive prints 'queue on host' (exit status 1) | failure | 1 | pass | `LogGP network backend; size: 2 (1 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=2, S=65535 PERFORMANCE: Processes: 2 	 Events: 2 	 Time: 0 s 	 Speed: inf ev` |
| NEW rejects a truncated self-describing trace | failure | 1 | pass | `LogGOPSim: Truncated rank table` |
| NEW rejects an unknown format | failure | 1 | pass | `LogGOPSim: Unrecognized schedule format` |
| BASE --save-mem run on a copy succeeds | success | 0 | pass | `The schedule will be invalid after this simulation! LogGP network backend; size: 4 (18 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=4, S=65535 PERFORMANCE:` |
| BASE: a trace consumed by --save-mem is rejected afterwards | failure | 1 | pass | `This is serialized goal schedule was invalidated by a prior simulation run!` |
| NEW --save-mem run on a copy succeeds | success | 0 | pass | `The schedule will be invalid after this simulation! LogGP network backend; size: 4 (18 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=4, S=65535 PERFORMANCE:` |
| NEW: a trace consumed by --save-mem is rejected afterwards | failure | 1 | pass | `LogGOPSim: Schedule was invalidated by a prior simulation run` |
| final rejects --lazy-decoding together with --save-mem | failure | 1 | pass | `LogGOPSim: --save-mem cannot be combined with --lazy-decoding` |
