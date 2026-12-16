# GPU comparison

Medians, warm page cache. Written by bench/gpu/compare_gpus.py.

## Machines

| GPU | sm | CPU | CPUs available | link (nvidia-smi) | copy to GPU GB/s | driver | identical files | results |
|---|---|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | 61 | Intel(R) Xeon(R) CPU E5-2630 v4 @ 2.20GHz | 2 | gen 3 x16 | 9.0 | 580.196.11 | 12/12 | 1080ti-15791 |
| NVIDIA GeForce RTX 2080 | 75 | Intel(R) Core(TM) i9-9900K CPU @ 3.60GHz | 16 | gen 3 x16 | 9.4 | 581.57 | 12/12 | 2080-local |
| NVIDIA GeForce RTX 2080 Ti | 75 | Intel(R) Xeon(R) Gold 6240 CPU @ 2.60GHz | 4 | gen 3 x16 | – | 620.70.10 | 12/12 | 2080ti-15790 |
| NVIDIA GeForce RTX 5060 Ti | 120 | Intel(R) Xeon(R) CPU E5-2680 v4 @ 2.40GHz | 3 | gen 3 x16 | – | 620.70.10 | 12/12 | 5060ti-15789 |
| NVIDIA GB10 | 121 | Cortex-X925 + Cortex-A725 | 20 | gen 1 x16 | 60.2 | 580.196.11 | 12/12 | gb10-15822 |

## Whole conversions (GOAL text to the branch's format)

**llama7b_16_rt**, wall seconds:

| GPU | threads | main | branch, CPU scan | branch, GPU scan | all on the GPU | CPU scan / all on GPU |
|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | 2 | 22.65 | 5.49 | 3.28 | 1.19 | 4.63× |
| NVIDIA GeForce RTX 2080 | 8 | 12.32 | 1.23 | 1.45 | 0.88 | 1.40× |
| NVIDIA GeForce RTX 2080 Ti | 4 | 13.35 | 2.25 | 2.15 | 0.90 | 2.51× |
| NVIDIA GeForce RTX 5060 Ti | 3 | 16.24 | 3.27 | 2.75 | 0.93 | 3.52× |
| NVIDIA GB10 | 20 | 6.56 | 0.50 | 1.97 | 1.93 | 0.26× |

**moe8x8b_64_rt**, wall seconds:

| GPU | threads | main | branch, CPU scan | branch, GPU scan | all on the GPU | CPU scan / all on GPU |
|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | 2 | 40.22 | 10.05 | 7.28 | 1.81 | 5.54× |
| NVIDIA GeForce RTX 2080 | 8 | 23.23 | 2.67 | 2.61 | 1.32 | 2.02× |
| NVIDIA GeForce RTX 2080 Ti | 4 | 24.41 | 5.24 | 4.02 | 1.37 | 3.81× |
| NVIDIA GeForce RTX 5060 Ti | 3 | 30.57 | 6.78 | 4.94 | 1.45 | 4.69× |
| NVIDIA GB10 | 20 | 10.92 | 0.97 | 3.94 | 3.82 | 0.26× |

**stencil3d-p64-n1e7**, wall seconds:

| GPU | threads | main | branch, CPU scan | branch, GPU scan | all on the GPU | CPU scan / all on GPU |
|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | 2 | 33.87 | 10.53 | 8.81 | 1.51 | 6.96× |
| NVIDIA GeForce RTX 2080 | 8 | 17.64 | 2.55 | 2.67 | 1.14 | 2.24× |
| NVIDIA GeForce RTX 2080 Ti | 4 | 19.89 | 4.65 | 4.25 | 1.15 | 4.06× |
| NVIDIA GeForce RTX 5060 Ti | 3 | 26.07 | 6.65 | 5.27 | 1.20 | 5.55× |
| NVIDIA GB10 | 20 | 8.62 | 1.05 | 3.99 | 3.56 | 0.30× |

## Where an all-GPU conversion's time goes

| GPU | trace | wall ms | start CUDA | copy text in | scan (kernels, other copies, host steps) | passes 1–3 on the GPU | write the file | exit | CUDA share |
|---|---|---|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | llama7b_16_rt | 945 | 194 | 47 | 402 | 177 | 82 | 43 | 21% |
| NVIDIA GeForce GTX 1080 Ti | moe8x8b_64_rt | 1,637 | 219 | 112 | 799 | 290 | 141 | 76 | 13% |
| NVIDIA GeForce GTX 1080 Ti | stencil3d-p64-n1e7 | 1,359 | 225 | 98 | 730 | 178 | 67 | 60 | 17% |
| NVIDIA GeForce RTX 2080 | llama7b_16_rt | 884 | 401 | 52 | 244 | 96 | 50 | 42 | 45% |
| NVIDIA GeForce RTX 2080 | moe8x8b_64_rt | 1,282 | 397 | 118 | 463 | 150 | 110 | 44 | 31% |
| NVIDIA GeForce RTX 2080 | stencil3d-p64-n1e7 | 1,086 | 392 | 111 | 376 | 107 | 55 | 45 | 36% |
| NVIDIA GeForce RTX 2080 Ti | llama7b_16_rt | 883 | 170 | 82 | 310 | 136 | 74 | 112 | 19% |
| NVIDIA GeForce RTX 2080 Ti | moe8x8b_64_rt | 1,361 | 140 | 177 | 594 | 216 | 119 | 114 | 10% |
| NVIDIA GeForce RTX 2080 Ti | stencil3d-p64-n1e7 | 1,183 | 154 | 167 | 578 | 128 | 55 | 101 | 13% |
| NVIDIA GeForce RTX 5060 Ti | llama7b_16_rt | 965 | 260 | 59 | 321 | 159 | 84 | 82 | 27% |
| NVIDIA GeForce RTX 5060 Ti | moe8x8b_64_rt | 1,479 | 251 | 126 | 621 | 254 | 144 | 82 | 17% |
| NVIDIA GeForce RTX 5060 Ti | stencil3d-p64-n1e7 | 1,226 | 231 | 118 | 584 | 143 | 69 | 81 | 19% |
| NVIDIA GB10 | llama7b_16_rt | 1,891 | 252 | 1,167 | 197 | 89 | 46 | 141 | 13% |
| NVIDIA GB10 | moe8x8b_64_rt | 3,866 | 249 | 2,832 | 413 | 162 | 71 | 138 | 6% |
| NVIDIA GB10 | stencil3d-p64-n1e7 | 3,537 | 253 | 2,623 | 368 | 120 | 26 | 148 | 7% |

## Reading and packing the binary file on the GPU

Total of one pass over the file: transfer, specialised decode kernel, dependency check. direct needs a GPU that can read pageable host memory (GB10). pinned and mapped leave out locking the pages once.

| GPU | trace | copy ms | pinned ms | mapped ms | direct ms | kernel ns/record, specialised | generic | pack on GPU ns/record |
|---|---|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | llama7b_16_rt | 14.5 | 11.5 | 15.7 | – | 0.402 | 0.485 | 0.85 |
| NVIDIA GeForce GTX 1080 Ti | moe8x8b_64_rt | 34.6 | 27.6 | 38.7 | – | 0.592 | 0.603 | 0.89 |
| NVIDIA GeForce GTX 1080 Ti | stencil3d-p64-n1e7 | 18.5 | 14.6 | 24.4 | – | 0.185 | 0.284 | 0.65 |
| NVIDIA GeForce RTX 2080 | llama7b_16_rt | 13.1 | 10.3 | 15.6 | – | 0.193 | 0.207 | 0.54 |
| NVIDIA GeForce RTX 2080 | moe8x8b_64_rt | 30.5 | 23.3 | 34.2 | – | 0.221 | 0.270 | 0.50 |
| NVIDIA GeForce RTX 2080 | stencil3d-p64-n1e7 | 18.3 | 13.5 | 18.4 | – | 0.088 | 0.131 | 0.43 |
| NVIDIA GB10 | llama7b_16_rt | 2.7 | 2.7 | 0.9 | 0.9 | 0.134 | 0.205 | 0.68 |
| NVIDIA GB10 | moe8x8b_64_rt | 6.8 | 6.9 | 2.8 | 2.8 | 0.211 | 0.292 | 0.71 |
| NVIDIA GB10 | stencil3d-p64-n1e7 | 3.4 | 3.4 | 1.3 | 1.2 | 0.068 | 0.111 | 0.54 |
