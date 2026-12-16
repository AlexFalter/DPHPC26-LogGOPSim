# GPU comparison

Medians, warm page cache. Written by bench/gpu/compare_gpus.py.

## Machines

| GPU | sm | CPU | CPUs available | link (nvidia-smi) | copy to GPU GB/s | driver | identical files | results |
|---|---|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | 61 | Intel(R) Xeon(R) CPU E5-2630 v4 @ 2.20GHz | 2 | gen 3 x16 | 7.5 | 580.196.11 | 18/18 | 1080ti-16046 |
| NVIDIA GeForce RTX 2080 | 75 | Intel(R) Core(TM) i9-9900K CPU @ 3.60GHz | 16 | gen 3 x16 | 9.4 | 581.57 | 12/12 | 2080-local |
| NVIDIA GeForce RTX 2080 Ti | 75 | Intel(R) Xeon(R) Gold 6240 CPU @ 2.60GHz | 4 | gen 3 x16 | 4.9 | 620.70.10 | 18/18 | 2080ti-15965 |
| NVIDIA GeForce RTX 5060 Ti | 120 | Intel(R) Xeon(R) CPU E5-2680 v4 @ 2.40GHz | 3 | gen 3 x16 | 6.5 | 620.70.10 | 18/18 | 5060ti-15966 |
| NVIDIA GB10 | 121 | Cortex-X925 + Cortex-A725 | 20 | gen 1 x16 | 60.9 | 580.196.11 | 18/18 | gb10-16045 |

## Whole conversions (GOAL text to the branch's format)

**llama7b_16_rt**, wall seconds:

| GPU | threads | main | branch, CPU scan | branch, GPU scan | all on the GPU | CPU scan / all on GPU |
|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | 2 | 21.63 | 5.28 | 3.24 | 1.16 | 4.57× |
| NVIDIA GeForce RTX 2080 | 8 | 12.32 | 1.23 | 1.45 | 0.88 | 1.40× |
| NVIDIA GeForce RTX 2080 Ti | 4 | 13.06 | 2.18 | 1.93 | 0.88 | 2.47× |
| NVIDIA GeForce RTX 5060 Ti | 3 | 15.99 | 3.17 | 2.78 | 0.93 | 3.42× |
| NVIDIA GB10 | 20 | 6.56 | 0.49 | 1.94 | 1.87 | 0.26× |

**moe8x8b_64_rt**, wall seconds:

| GPU | threads | main | branch, CPU scan | branch, GPU scan | all on the GPU | CPU scan / all on GPU |
|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | 2 | 39.75 | 9.93 | 7.61 | 1.93 | 5.16× |
| NVIDIA GeForce RTX 2080 | 8 | 23.23 | 2.67 | 2.61 | 1.32 | 2.02× |
| NVIDIA GeForce RTX 2080 Ti | 4 | 23.46 | 5.05 | 3.89 | 1.37 | 3.69× |
| NVIDIA GeForce RTX 5060 Ti | 3 | 29.87 | 6.67 | 5.16 | 1.45 | 4.60× |
| NVIDIA GB10 | 20 | 10.69 | 0.95 | 3.90 | 3.79 | 0.25× |

**stencil3d-p64-n1e7**, wall seconds:

| GPU | threads | main | branch, CPU scan | branch, GPU scan | all on the GPU | CPU scan / all on GPU |
|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | 2 | 31.51 | 9.90 | 6.68 | 1.59 | 6.24× |
| NVIDIA GeForce RTX 2080 | 8 | 17.64 | 2.55 | 2.67 | 1.14 | 2.24× |
| NVIDIA GeForce RTX 2080 Ti | 4 | 18.80 | 4.55 | 4.26 | 1.17 | 3.89× |
| NVIDIA GeForce RTX 5060 Ti | 3 | 25.59 | 6.32 | 5.02 | 1.22 | 5.16× |
| NVIDIA GB10 | 20 | 9.09 | 1.04 | 3.87 | 3.47 | 0.30× |

## Where an all-GPU conversion's time goes

| GPU | trace | wall ms | start CUDA | copy text in | scan (kernels, other copies, host steps) | passes 1–3 on the GPU | write the file | exit | CUDA share |
|---|---|---|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | llama7b_16_rt | 1,112 | 255 | 55 | 456 | 193 | 96 | 57 | 23% |
| NVIDIA GeForce GTX 1080 Ti | llama7b_16_rt, pages mapped first | 1,098 | 253 | 62 | 444 | 192 | 94 | 53 | 23% |
| NVIDIA GeForce GTX 1080 Ti | moe8x8b_64_rt | 1,922 | 267 | 123 | 999 | 309 | 152 | 72 | 14% |
| NVIDIA GeForce GTX 1080 Ti | moe8x8b_64_rt, pages mapped first | 1,933 | 272 | 140 | 977 | 308 | 154 | 83 | 14% |
| NVIDIA GeForce GTX 1080 Ti | stencil3d-p64-n1e7 | 1,492 | 255 | 114 | 817 | 180 | 67 | 60 | 17% |
| NVIDIA GeForce GTX 1080 Ti | stencil3d-p64-n1e7, pages mapped first | 1,632 | 259 | 125 | 926 | 179 | 69 | 75 | 16% |
| NVIDIA GeForce RTX 2080 | llama7b_16_rt | 884 | 401 | 52 | 244 | 96 | 50 | 42 | 45% |
| NVIDIA GeForce RTX 2080 | moe8x8b_64_rt | 1,282 | 397 | 118 | 463 | 150 | 110 | 44 | 31% |
| NVIDIA GeForce RTX 2080 | stencil3d-p64-n1e7 | 1,086 | 392 | 111 | 376 | 107 | 55 | 45 | 36% |
| NVIDIA GeForce RTX 2080 Ti | llama7b_16_rt | 873 | 162 | 81 | 310 | 135 | 73 | 112 | 19% |
| NVIDIA GeForce RTX 2080 Ti | llama7b_16_rt, pages mapped first | 923 | 177 | 96 | 324 | 135 | 73 | 118 | 19% |
| NVIDIA GeForce RTX 2080 Ti | moe8x8b_64_rt | 1,379 | 149 | 178 | 597 | 217 | 118 | 119 | 11% |
| NVIDIA GeForce RTX 2080 Ti | moe8x8b_64_rt, pages mapped first | 1,413 | 154 | 184 | 626 | 217 | 118 | 113 | 11% |
| NVIDIA GeForce RTX 2080 Ti | stencil3d-p64-n1e7 | 1,199 | 153 | 164 | 586 | 138 | 52 | 106 | 13% |
| NVIDIA GeForce RTX 2080 Ti | stencil3d-p64-n1e7, pages mapped first | 1,230 | 158 | 198 | 575 | 138 | 52 | 110 | 13% |
| NVIDIA GeForce RTX 5060 Ti | llama7b_16_rt | 927 | 223 | 59 | 314 | 153 | 79 | 100 | 24% |
| NVIDIA GeForce RTX 5060 Ti | llama7b_16_rt, pages mapped first | 932 | 222 | 68 | 306 | 152 | 79 | 104 | 24% |
| NVIDIA GeForce RTX 5060 Ti | moe8x8b_64_rt | 1,433 | 220 | 126 | 600 | 243 | 137 | 106 | 15% |
| NVIDIA GeForce RTX 5060 Ti | moe8x8b_64_rt, pages mapped first | 1,445 | 222 | 148 | 597 | 242 | 136 | 100 | 15% |
| NVIDIA GeForce RTX 5060 Ti | stencil3d-p64-n1e7 | 1,218 | 232 | 118 | 570 | 136 | 62 | 100 | 19% |
| NVIDIA GeForce RTX 5060 Ti | stencil3d-p64-n1e7, pages mapped first | 1,248 | 232 | 144 | 573 | 136 | 62 | 101 | 19% |
| NVIDIA GB10 | llama7b_16_rt | 1,913 | 252 | 1,181 | 205 | 86 | 44 | 145 | 13% |
| NVIDIA GB10 | llama7b_16_rt, pages mapped first | 760 | 253 | 25 | 206 | 86 | 44 | 146 | 33% |
| NVIDIA GB10 | moe8x8b_64_rt | 3,885 | 254 | 2,847 | 410 | 149 | 83 | 142 | 7% |
| NVIDIA GB10 | moe8x8b_64_rt, pages mapped first | 1,070 | 251 | 49 | 413 | 145 | 70 | 142 | 23% |
| NVIDIA GB10 | stencil3d-p64-n1e7 | 3,531 | 248 | 2,650 | 366 | 105 | 25 | 137 | 7% |
| NVIDIA GB10 | stencil3d-p64-n1e7, pages mapped first | 955 | 252 | 46 | 388 | 105 | 24 | 139 | 26% |

## Reading and packing the binary file on the GPU

Total of one pass over the file: transfer, specialised decode kernel, dependency check. direct needs a GPU that can read pageable host memory (GB10). pinned and mapped leave out locking the pages once.

| GPU | trace | copy ms | pinned ms | mapped ms | direct ms | kernel ns/record, specialised | generic | pack on GPU ns/record |
|---|---|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | llama7b_16_rt | 17.7 | 11.9 | 17.7 | – | 0.458 | 0.495 | 0.87 |
| NVIDIA GeForce GTX 1080 Ti | moe8x8b_64_rt | 37.3 | 28.1 | 41.2 | – | 0.577 | 0.621 | 0.91 |
| NVIDIA GeForce GTX 1080 Ti | stencil3d-p64-n1e7 | 21.6 | 15.2 | 26.2 | – | 0.189 | 0.290 | 0.66 |
| NVIDIA GeForce RTX 2080 | llama7b_16_rt | 13.1 | 10.3 | 15.6 | – | 0.193 | 0.207 | 0.54 |
| NVIDIA GeForce RTX 2080 | moe8x8b_64_rt | 30.5 | 23.3 | 34.2 | – | 0.221 | 0.270 | 0.50 |
| NVIDIA GeForce RTX 2080 | stencil3d-p64-n1e7 | 18.3 | 13.5 | 18.4 | – | 0.088 | 0.131 | 0.43 |
| NVIDIA GeForce RTX 2080 Ti | llama7b_16_rt | 22.9 | 9.5 | 11.4 | 11.4 | 0.124 | 0.148 | 0.37 |
| NVIDIA GeForce RTX 2080 Ti | moe8x8b_64_rt | 51.9 | 22.1 | 26.4 | 26.4 | 0.171 | 0.220 | 0.39 |
| NVIDIA GeForce RTX 2080 Ti | stencil3d-p64-n1e7 | 30.0 | 12.6 | 16.4 | 16.3 | 0.071 | 0.092 | 0.34 |
| NVIDIA GeForce RTX 5060 Ti | llama7b_16_rt | 17.8 | 17.7 | 50.0 | 50.1 | 0.159 | 0.203 | 0.48 |
| NVIDIA GeForce RTX 5060 Ti | moe8x8b_64_rt | 40.3 | 40.2 | 104.6 | 104.9 | 0.207 | 0.268 | 0.51 |
| NVIDIA GeForce RTX 5060 Ti | stencil3d-p64-n1e7 | 23.2 | 23.1 | 90.6 | 91.1 | 0.081 | 0.121 | 0.34 |
| NVIDIA GB10 | llama7b_16_rt | 2.6 | 2.7 | 0.9 | 0.9 | 0.132 | 0.204 | 0.67 |
| NVIDIA GB10 | moe8x8b_64_rt | 6.7 | 6.7 | 2.8 | 2.8 | 0.205 | 0.293 | 0.71 |
| NVIDIA GB10 | stencil3d-p64-n1e7 | 3.4 | 3.4 | 1.3 | 1.2 | 0.067 | 0.110 | 0.52 |

## One simulation replayed for many latencies (bench/gpu/latency_sweep)

| GPU | trace | LogGOPSim, one run s | 1,024 latencies, GPU ms | CPU ms | CPU threads | CPU / GPU | 16,384 latencies, GPU s |
|---|---|---|---|---|---|---|---|
| NVIDIA GeForce GTX 1080 Ti | llama7b_16_rt | 4.29 | 658 | 1,771 | 2 | 2.7× | 3.33 |
| NVIDIA GeForce GTX 1080 Ti | stencil3d-p64-n1e7 | 7.54 | 686 | 15,215 | 2 | 22.2× | 9.38 |
| NVIDIA GeForce RTX 2080 Ti | llama7b_16_rt | 3.14 | 433 | 640 | 4 | 1.5× | 1.73 |
| NVIDIA GeForce RTX 2080 Ti | stencil3d-p64-n1e7 | 5.81 | 434 | 5,644 | 4 | 13.0× | 6.81 |
| NVIDIA GeForce RTX 5060 Ti | llama7b_16_rt | 3.70 | 343 | 1,168 | 3 | 3.4× | 1.79 |
| NVIDIA GeForce RTX 5060 Ti | stencil3d-p64-n1e7 | 6.58 | 512 | 10,321 | 3 | 20.2× | 7.27 |
| NVIDIA GB10 | llama7b_16_rt | 1.60 | 407 | 115 | 20 | 0.3× | 1.95 |
| NVIDIA GB10 | stencil3d-p64-n1e7 | 2.72 | 529 | 975 | 20 | 1.8× | 7.96 |
