# Correctness report

Created 2026-12-13T12:08:59Z on DESKTOP-FIJTQDO; overall: **pass**.

## Simulator results vs BASE

| trace | config | status | detail |
|---|---|---|---|
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | BASE | pass | reference |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | DSC-interp | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | DSC-legacyfile | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | DSC-mainfile-interp | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | DSC-offset-interp | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | DSC-spec-warm | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | MAIN-interp | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | MAIN-legacyfile | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | MAIN-spec-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-custom | BASE | pass | reference |
| stencil3d-p16-n1e4-custom | DSC-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-custom | DSC-legacyfile | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-custom | DSC-mainfile-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-custom | DSC-offset-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-custom | DSC-spec-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-custom | MAIN-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-custom | MAIN-legacyfile | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-custom | MAIN-spec-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-inferred | BASE | pass | reference |
| stencil3d-p16-n1e4-inferred | DSC-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-inferred | DSC-legacyfile | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-inferred | DSC-mainfile-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-inferred | DSC-offset-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-inferred | DSC-spec-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-inferred | MAIN-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-inferred | MAIN-legacyfile | pass | identical to BASE incl. -V timeline |
| stencil3d-p16-n1e4-inferred | MAIN-spec-warm | pass | identical to BASE incl. -V timeline |

## Byte identity of legacy/self-describing files written by NEW/omp vs BASE/master

| trace | writer | identical to |
|---|---|---|
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-parse-each-pass-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-parse-once-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-scan-cpu-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-scan-disk-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-scan-gpu-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | main-sd-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.sd.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | master-legacy | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.legacy.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | omp-legacy-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.legacy.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | omp-sd-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.sd.bin: yes |
| stencil3d-p16-n1e4-custom | dsc-parse-each-pass-t4 | stencil3d-p16-n1e4-custom.dsc.bin: yes |
| stencil3d-p16-n1e4-custom | dsc-parse-once-t4 | stencil3d-p16-n1e4-custom.dsc.bin: yes |
| stencil3d-p16-n1e4-custom | dsc-scan-cpu-t4 | stencil3d-p16-n1e4-custom.dsc.bin: yes |
| stencil3d-p16-n1e4-custom | dsc-scan-disk-t4 | stencil3d-p16-n1e4-custom.dsc.bin: yes |
| stencil3d-p16-n1e4-custom | dsc-scan-gpu-t4 | stencil3d-p16-n1e4-custom.dsc.bin: yes |
| stencil3d-p16-n1e4-custom | main-sd-t4 | stencil3d-p16-n1e4-custom.sd.bin: yes |
| stencil3d-p16-n1e4-custom | master-legacy | stencil3d-p16-n1e4-custom.legacy.bin: yes |
| stencil3d-p16-n1e4-custom | omp-legacy-t4 | stencil3d-p16-n1e4-custom.legacy.bin: yes |
| stencil3d-p16-n1e4-custom | omp-sd-t4 | stencil3d-p16-n1e4-custom.sd.bin: yes |
| stencil3d-p16-n1e4-inferred | dsc-parse-each-pass-t4 | stencil3d-p16-n1e4-inferred.dsc.bin: yes |
| stencil3d-p16-n1e4-inferred | dsc-parse-once-t4 | stencil3d-p16-n1e4-inferred.dsc.bin: yes |
| stencil3d-p16-n1e4-inferred | dsc-scan-cpu-t4 | stencil3d-p16-n1e4-inferred.dsc.bin: yes |
| stencil3d-p16-n1e4-inferred | dsc-scan-disk-t4 | stencil3d-p16-n1e4-inferred.dsc.bin: yes |
| stencil3d-p16-n1e4-inferred | dsc-scan-gpu-t4 | stencil3d-p16-n1e4-inferred.dsc.bin: yes |
| stencil3d-p16-n1e4-inferred | main-sd-t4 | stencil3d-p16-n1e4-inferred.sd.bin: yes |
| stencil3d-p16-n1e4-inferred | master-legacy | stencil3d-p16-n1e4-inferred.legacy.bin: yes |
| stencil3d-p16-n1e4-inferred | omp-legacy-t4 | stencil3d-p16-n1e4-inferred.legacy.bin: yes |
| stencil3d-p16-n1e4-inferred | omp-sd-t4 | stencil3d-p16-n1e4-inferred.sd.bin: yes |

## Validation-failure tests

| test | expected | exit | result | output |
|---|---|---|---|---|
| missing required custom field gpu_id is rejected at load time | failure | 3 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/home/joshua/lgs-bench/traces/stencil3d-p16-n1e4-inferred.sd.bin","field":"gpu_id","accepted":false,"erro` |
| legacy trace has no custom fields: gpu_id rejected | failure | 3 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/home/joshua/lgs-bench/traces/stencil3d-p16-n1e4-inferred.legacy.bin","field":"gpu_id","accepted":false,"` |
| present custom field gpu_id is accepted | success | 0 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/home/joshua/lgs-bench/traces/stencil3d-p16-n1e4-custom.sd.bin","field":"gpu_id","accepted":true,"error":` |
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
| BASE --save-mem run on a copy succeeds | success | 0 | pass | `The schedule will be invalid after this simulation! LogGP network backend; size: 16 (1 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=16, S=65535 PERFORMANCE` |
| BASE: a trace consumed by --save-mem is rejected afterwards | failure | 1 | pass | `This is serialized goal schedule was invalidated by a prior simulation run!` |
| NEW --save-mem run on a copy succeeds | success | 0 | pass | `The schedule will be invalid after this simulation! LogGP network backend; size: 16 (1 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=16, S=65535 PERFORMANCE` |
| NEW: a trace consumed by --save-mem is rejected afterwards | failure | 1 | pass | `LogGOPSim: Schedule was invalidated by a prior simulation run` |
