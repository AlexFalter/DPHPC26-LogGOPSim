# txt2bin conversion

| host | trace | tool | cache | build | format | threads | n | median_ms | ci_lo_ms | ci_hi_ms | speedup_vs_base_txt2bin | input_mb_per_s | peak_rss_mb | peak_anon_mb | output_bytes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| studgpu-node13.inf.ethz.ch | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | base-legacy | cold | base | legacy | 1 | 6 | 7,093 | 7,059 | 7,433 | 1 | 53.4 | 345 | 284 | 241872936 |
| studgpu-node13.inf.ethz.ch | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | base-legacy | warm | base | legacy | 1 | 6 | 6,961 | 6,915 | 7,149 | 1 | 54.4 | 344 | 284 | 241872936 |
| studgpu-node13.inf.ethz.ch | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | dsc-auto-t2 | cold | dsc | self-describing | 2 | 10 | 4,346 | 4,291 | 5,237 | 1.63 | 87.1 | 845 | 479 | 91688842 |
| studgpu-node13.inf.ethz.ch | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | dsc-auto-t2 | warm | dsc | self-describing | 2 | 10 | 4,182 | 3,279 | 4,478 | 1.66 | 90.6 | 845 | 479 | 91688842 |
| studgpu-node13.inf.ethz.ch | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | dsc-scan-disk-t2 | cold | dsc | self-describing | 2 | 9 | 5,662 | 5,504 | 5,937 | 1.25 | 66.9 | 496 | 191 | 91688842 |
| studgpu-node13.inf.ethz.ch | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | dsc-scan-disk-t2 | warm | dsc | self-describing | 2 | 10 | 4,695 | 3,823 | 4,878 | 1.48 | 80.7 | 498 | 199 | 91688842 |
| studgpu-node13.inf.ethz.ch | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | main-sd-t2 | cold | main | self-describing | 2 | 6 | 15,363 | 15,221 | 15,480 | 0.462 | 24.7 | 973 | 608 | 107650189 |
| studgpu-node13.inf.ethz.ch | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | main-sd-t2 | warm | main | self-describing | 2 | 6 | 14,428 | 14,371 | 14,489 | 0.483 | 26.3 | 973 | 608 | 107650189 |
| studgpu-node13.inf.ethz.ch | stencil3d-p64-n1e7-inferred | base-legacy | cold | base | legacy | 1 | 6 | 12,125 | 12,078 | 12,408 | 1 | 63 | 44.7 | 34.7 | 463835982 |
| studgpu-node13.inf.ethz.ch | stencil3d-p64-n1e7-inferred | base-legacy | warm | base | legacy | 1 | 6 | 11,818 | 11,625 | 11,935 | 1 | 64.6 | 44.7 | 34.7 | 463835982 |
| studgpu-node13.inf.ethz.ch | stencil3d-p64-n1e7-inferred | dsc-auto-t1 | warm | dsc | self-describing | 1 | 6 | 12,208 | 12,198 | 12,214 | 0.968 | 62.6 | 1,700 | 967 | 112278607 |
| studgpu-node13.inf.ethz.ch | stencil3d-p64-n1e7-inferred | dsc-auto-t2 | cold | dsc | self-describing | 2 | 10 | 8,736 | 8,652 | 9,685 | 1.39 | 87.4 | 1,700 | 966 | 112278607 |
| studgpu-node13.inf.ethz.ch | stencil3d-p64-n1e7-inferred | dsc-auto-t2 | warm | dsc | self-describing | 2 | 20 | 6,718 | 6,708 | 7,661 | 1.76 | 114 | 1,700 | 966 | 112278607 |
| studgpu-node13.inf.ethz.ch | stencil3d-p64-n1e7-inferred | dsc-auto-t4 | warm | dsc | self-describing | 4 | 6 | 4,495 | 4,356 | 4,684 | 2.63 | 170 | 1,700 | 967 | 112278607 |
| studgpu-node13.inf.ethz.ch | stencil3d-p64-n1e7-inferred | dsc-scan-disk-t2 | cold | dsc | self-describing | 2 | 6 | 9,222 | 9,146 | 9,275 | 1.31 | 82.8 | 791 | 89.5 | 112278607 |
| studgpu-node13.inf.ethz.ch | stencil3d-p64-n1e7-inferred | dsc-scan-disk-t2 | warm | dsc | self-describing | 2 | 10 | 7,094 | 7,065 | 8,157 | 1.67 | 108 | 791 | 89.5 | 112278607 |
| studgpu-node13.inf.ethz.ch | stencil3d-p64-n1e7-inferred | main-sd-t1 | warm | main | self-describing | 1 | 6 | 27,627 | 27,595 | 27,695 | 0.428 | 27.6 | 769 | 39.2 | 141535883 |
| studgpu-node13.inf.ethz.ch | stencil3d-p64-n1e7-inferred | main-sd-t2 | cold | main | self-describing | 2 | 6 | 23,939 | 23,716 | 24,011 | 0.506 | 31.9 | 805 | 75.3 | 141535883 |
| studgpu-node13.inf.ethz.ch | stencil3d-p64-n1e7-inferred | main-sd-t2 | warm | main | self-describing | 2 | 12 | 21,951 | 21,896 | 22,063 | 0.538 | 34.8 | 805 | 75.3 | 141535883 |
| studgpu-node13.inf.ethz.ch | stencil3d-p64-n1e7-inferred | main-sd-t4 | warm | main | self-describing | 4 | 6 | 18,789 | 18,737 | 18,818 | 0.629 | 40.6 | 877 | 147 | 141535883 |
