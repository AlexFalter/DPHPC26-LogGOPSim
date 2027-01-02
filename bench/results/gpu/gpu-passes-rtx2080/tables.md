# GPU passes in the branch's converter, RTX 2080 (PCIe 3.0) + i9-9900K, WSL2, 2026-12-14

bench/gpu/profile_scan.py on a copy of feature/disk-scan-conversion patched by bench/gpu/gpu_write/apply.py
(timing marks + GPU passes); 5 runs per cell after one warm-up, medians in ms; all 270 outputs byte-identical
to the campaign's .dsc.bin. Read modes: +gw = TXT2BIN_GPU_WRITE=1 (write pass on the GPU), +ga =
TXT2BIN_GPU_WRITE=all (statistics, dictionary and write passes on the GPU, columns uploaded from the host),
+gr = TXT2BIN_GPU_WRITE=resident (as +ga; with scan-gpu the scan's columns stay on the GPU and the GPU builds
the dependency lists). For +ga/+gr, "copies" includes the upload/hand-over of the columns, "kernels" the
distinct-value step, and statistics/dictionary are the host feeding the distinct values to TraceAnalysis.

| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-cpu | 1 | 5390 | 0 | 0 | 0 | 2846 | 128 | 517 | 562 | 1375 | -38 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-cpu | 4 | 1852 | 0 | 0 | 0 | 797 | 127 | 142 | 150 | 629 | 6 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-cpu | 8 | 1173 | 0 | 0 | 0 | 508 | 125 | 88 | 87 | 351 | 15 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-cpu+ga | 1 | 3635 | 0 | 485 | 37 | 2836 | 131 | 19 | 13 | 81 | 33 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-cpu+ga | 4 | 1596 | 0 | 461 | 35 | 766 | 122 | 20 | 13 | 84 | 95 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-cpu+ga | 8 | 1322 | 0 | 475 | 37 | 510 | 122 | 20 | 13 | 83 | 61 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu | 1 | 3392 | 436 | 220 | 99 | 0 | 134 | 524 | 562 | 1376 | 42 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu | 4 | 1806 | 420 | 211 | 101 | 0 | 136 | 153 | 149 | 585 | 51 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu | 8 | 1646 | 431 | 225 | 97 | 0 | 134 | 95 | 87 | 499 | 77 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+ga | 1 | 1098 | 420 | 253 | 127 | 0 | 134 | 20 | 13 | 80 | 51 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+ga | 4 | 1121 | 430 | 264 | 126 | 0 | 132 | 19 | 13 | 80 | 57 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+ga | 8 | 1132 | 434 | 256 | 128 | 0 | 132 | 19 | 13 | 80 | 69 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+gr | 1 | 916 | 431 | 107 | 109 | 0 | 106 | 18 | 12 | 74 | 60 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+gr | 4 | 929 | 435 | 110 | 109 | 0 | 114 | 20 | 13 | 80 | 49 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+gr | 8 | 938 | 440 | 126 | 111 | 0 | 105 | 19 | 13 | 79 | 46 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+gw | 1 | 2109 | 434 | 207 | 102 | 0 | 130 | 523 | 560 | 115 | 39 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+gw | 4 | 1334 | 434 | 207 | 96 | 0 | 131 | 155 | 147 | 119 | 45 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+gw | 8 | 1259 | 429 | 214 | 97 | 0 | 132 | 92 | 91 | 117 | 84 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-cpu | 1 | 11399 | 0 | 0 | 0 | 6028 | 222 | 1101 | 1172 | 2902 | -26 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-cpu | 4 | 4083 | 0 | 0 | 0 | 1765 | 239 | 311 | 312 | 1468 | -12 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-cpu | 8 | 2695 | 0 | 0 | 0 | 1089 | 224 | 186 | 181 | 1002 | 12 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-cpu+ga | 1 | 7207 | 0 | 561 | 59 | 6090 | 226 | 16 | 10 | 176 | 68 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-cpu+ga | 4 | 2785 | 0 | 527 | 57 | 1729 | 231 | 16 | 11 | 173 | 41 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-cpu+ga | 8 | 2139 | 0 | 523 | 59 | 1103 | 220 | 16 | 11 | 175 | 33 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu | 1 | 6530 | 493 | 478 | 206 | 0 | 233 | 1119 | 1146 | 2902 | -48 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu | 4 | 3628 | 435 | 505 | 197 | 0 | 264 | 321 | 314 | 1461 | 132 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu | 8 | 2758 | 426 | 469 | 210 | 0 | 230 | 196 | 179 | 968 | 79 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+ga | 1 | 1923 | 417 | 590 | 255 | 0 | 265 | 16 | 10 | 176 | 194 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+ga | 4 | 1800 | 431 | 595 | 254 | 0 | 237 | 16 | 11 | 178 | 78 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+ga | 8 | 2020 | 433 | 788 | 262 | 0 | 258 | 16 | 10 | 226 | 28 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gr | 1 | 1353 | 431 | 233 | 228 | 0 | 222 | 16 | 10 | 170 | 43 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gr | 4 | 1380 | 436 | 237 | 225 | 0 | 226 | 16 | 11 | 169 | 59 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gr | 8 | 1366 | 418 | 257 | 227 | 0 | 230 | 16 | 10 | 175 | 32 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gw | 1 | 3894 | 437 | 441 | 204 | 0 | 232 | 1120 | 1156 | 271 | 33 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gw | 4 | 2270 | 420 | 443 | 201 | 0 | 233 | 323 | 314 | 263 | 74 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gw | 8 | 2017 | 429 | 447 | 205 | 0 | 239 | 200 | 175 | 234 | 87 |
| stencil3d-p64-n1e7 | scan-cpu | 1 | 11008 | 0 | 0 | 0 | 4971 | 202 | 1177 | 1494 | 3193 | -28 |
| stencil3d-p64-n1e7 | scan-cpu | 4 | 3759 | 0 | 0 | 0 | 1389 | 211 | 311 | 579 | 1275 | -6 |
| stencil3d-p64-n1e7 | scan-cpu | 8 | 2627 | 0 | 0 | 0 | 898 | 210 | 196 | 426 | 875 | 22 |
| stencil3d-p64-n1e7 | scan-cpu+ga | 1 | 5950 | 0 | 541 | 48 | 4976 | 196 | 2 | 6 | 103 | 79 |
| stencil3d-p64-n1e7 | scan-cpu+ga | 4 | 2385 | 0 | 500 | 43 | 1425 | 204 | 2 | 6 | 102 | 104 |
| stencil3d-p64-n1e7 | scan-cpu+ga | 8 | 1847 | 0 | 503 | 44 | 905 | 209 | 2 | 6 | 105 | 73 |
| stencil3d-p64-n1e7 | scan-gpu | 1 | 7250 | 480 | 476 | 187 | 0 | 212 | 1207 | 1438 | 3189 | 61 |
| stencil3d-p64-n1e7 | scan-gpu | 4 | 3627 | 449 | 475 | 172 | 0 | 216 | 333 | 558 | 1376 | 46 |
| stencil3d-p64-n1e7 | scan-gpu | 8 | 2772 | 435 | 466 | 174 | 0 | 211 | 193 | 388 | 812 | 92 |
| stencil3d-p64-n1e7 | scan-gpu+ga | 1 | 1582 | 428 | 569 | 211 | 0 | 209 | 2 | 6 | 101 | 56 |
| stencil3d-p64-n1e7 | scan-gpu+ga | 4 | 1597 | 440 | 562 | 211 | 0 | 214 | 2 | 6 | 100 | 62 |
| stencil3d-p64-n1e7 | scan-gpu+ga | 8 | 1511 | 419 | 533 | 209 | 0 | 212 | 2 | 6 | 99 | 33 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 1 | 1142 | 420 | 228 | 185 | 0 | 162 | 2 | 6 | 102 | 36 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 4 | 1169 | 427 | 228 | 184 | 0 | 160 | 2 | 6 | 101 | 61 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 8 | 1146 | 419 | 218 | 180 | 0 | 166 | 2 | 6 | 101 | 56 |
| stencil3d-p64-n1e7 | scan-gpu+gw | 1 | 4175 | 419 | 460 | 162 | 0 | 225 | 1199 | 1475 | 190 | 46 |
| stencil3d-p64-n1e7 | scan-gpu+gw | 4 | 2366 | 427 | 434 | 173 | 0 | 211 | 333 | 557 | 171 | 61 |
| stencil3d-p64-n1e7 | scan-gpu+gw | 8 | 2059 | 428 | 437 | 172 | 0 | 212 | 200 | 401 | 165 | 44 |

### stencil3d-p64-n1e7-inferred.goal --read scan-cpu --threads 1

wall 11008 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.5 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 266.0 | 2% |
| steps 3-4: record line ends, classify | compute | 1223.3 | 11% |
| step 5: find ranks (serial) | host | 82.5 | 1% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 3581.4 | 33% |
| dependency lists (counting sort) | host | 84.7 | 1% |
| statistics pass (+ freeing the scan device) | pass | 1176.6 | 11% |
| dictionary pass | pass | 1493.8 | 14% |
| write pass | pass | 3192.6 | 29% |
| report, free, unmap, exit | exit | 1.9 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 5070.8 |
| host | 202.9 |
| pass | 5862.9 |
| exit | 1.9 |

### stencil3d-p64-n1e7-inferred.goal --read scan-cpu --threads 4

wall 3759 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.3 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 82.6 | 2% |
| steps 3-4: record line ends, classify | compute | 341.2 | 9% |
| step 5: find ranks (serial) | host | 81.4 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 980.9 | 26% |
| dependency lists (counting sort) | host | 86.4 | 2% |
| statistics pass (+ freeing the scan device) | pass | 311.3 | 8% |
| dictionary pass | pass | 579.1 | 15% |
| write pass | pass | 1275.4 | 34% |
| report, free, unmap, exit | exit | 2.7 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 1404.7 |
| host | 203.3 |
| pass | 2165.8 |
| exit | 2.7 |

### stencil3d-p64-n1e7-inferred.goal --read scan-cpu --threads 8

wall 2627 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.7 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 57.7 | 2% |
| steps 3-4: record line ends, classify | compute | 218.5 | 8% |
| step 5: find ranks (serial) | host | 84.8 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 612.6 | 23% |
| dependency lists (counting sort) | host | 88.9 | 3% |
| statistics pass (+ freeing the scan device) | pass | 196.5 | 7% |
| dictionary pass | pass | 426.5 | 16% |
| write pass | pass | 875.3 | 33% |
| report, free, unmap, exit | exit | 3.3 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 0.0 |
| compute | 888.8 |
| host | 209.6 |
| pass | 1498.2 |
| exit | 3.3 |

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu --threads 1

wall 7250 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 257.6 | 4% |
| estimate line count (first 64 MiB) | host | 35.5 | 0% |
| CUDA context | setup | 213.5 | 3% |
| copy text to GPU | copy | 118.1 | 2% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 39.5 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 97.7 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 200.7 | 3% |
| step 5: find ranks (serial) | host | 82.1 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.9 | 1% |
| steps 6-8: kernels | kernel | 49.9 | 1% |
| steps 6-8: copy columns back | copy | 110.7 | 2% |
| dependency lists (counting sort) | host | 94.0 | 1% |
| statistics pass (+ freeing the scan device) | pass | 1207.3 | 17% |
| dictionary pass | pass | 1437.8 | 20% |
| write pass | pass | 3188.6 | 44% |
| report, free, unmap, exit | exit | 42.9 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 471.0 |
| copy | 466.8 |
| kernel | 187.1 |
| host | 211.8 |
| pass | 5833.7 |
| exit | 42.9 |

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu --threads 4

wall 3627 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 255.1 | 7% |
| estimate line count (first 64 MiB) | host | 36.5 | 1% |
| CUDA context | setup | 184.5 | 5% |
| copy text to GPU | copy | 122.2 | 3% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 37.6 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 90.0 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 200.0 | 6% |
| step 5: find ranks (serial) | host | 83.8 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 34.2 | 1% |
| steps 6-8: kernels | kernel | 44.0 | 1% |
| steps 6-8: copy columns back | copy | 111.3 | 3% |
| dependency lists (counting sort) | host | 92.4 | 3% |
| statistics pass (+ freeing the scan device) | pass | 333.4 | 9% |
| dictionary pass | pass | 558.4 | 15% |
| write pass | pass | 1376.2 | 38% |
| report, free, unmap, exit | exit | 43.1 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 439.7 |
| copy | 468.2 |
| kernel | 171.5 |
| host | 212.9 |
| pass | 2268.0 |
| exit | 43.1 |

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu --threads 8

wall 2772 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 244.4 | 9% |
| estimate line count (first 64 MiB) | host | 35.3 | 1% |
| CUDA context | setup | 183.8 | 7% |
| copy text to GPU | copy | 115.4 | 4% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 38.7 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 90.5 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 202.8 | 7% |
| step 5: find ranks (serial) | host | 81.4 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 34.3 | 1% |
| steps 6-8: kernels | kernel | 44.7 | 2% |
| steps 6-8: copy columns back | copy | 110.7 | 4% |
| dependency lists (counting sort) | host | 96.1 | 3% |
| statistics pass (+ freeing the scan device) | pass | 193.1 | 7% |
| dictionary pass | pass | 387.7 | 14% |
| write pass | pass | 812.4 | 29% |
| report, free, unmap, exit | exit | 41.8 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 428.2 |
| copy | 463.7 |
| kernel | 173.9 |
| host | 213.2 |
| pass | 1393.2 |
| exit | 41.8 |

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gw --threads 1

wall 4175 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 234.5 | 6% |
| estimate line count (first 64 MiB) | host | 33.1 | 1% |
| CUDA context | setup | 184.2 | 4% |
| copy text to GPU | copy | 114.6 | 3% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 37.3 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 86.5 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 198.7 | 5% |
| step 5: find ranks (serial) | host | 99.5 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 34.1 | 1% |
| steps 6-8: kernels | kernel | 42.0 | 1% |
| steps 6-8: copy columns back | copy | 119.8 | 3% |
| dependency lists (counting sort) | host | 92.5 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1198.6 | 29% |
| dictionary pass | pass | 1475.4 | 35% |
| write pass: pack on the GPU (copies, kernels) | pass | 128.6 | 3% |
| write pass: write the packed ranks to the file | pass | 58.9 | 1% |
| report, free, unmap, exit | exit | 45.6 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.4 |
| setup | 418.8 |
| copy | 467.5 |
| kernel | 165.8 |
| host | 225.3 |
| pass | 2861.5 |
| exit | 45.6 |

GPU write pass (median): upload_ms 65.8, distinct_ms 0.0, kernels_ms 16.9, download_ms 13.6; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gw --threads 4

wall 2366 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 247.2 | 10% |
| estimate line count (first 64 MiB) | host | 35.3 | 1% |
| CUDA context | setup | 181.4 | 8% |
| copy text to GPU | copy | 113.0 | 5% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 38.8 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 88.7 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 199.5 | 8% |
| step 5: find ranks (serial) | host | 82.5 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.8 | 2% |
| steps 6-8: kernels | kernel | 44.5 | 2% |
| steps 6-8: copy columns back | copy | 84.7 | 4% |
| dependency lists (counting sort) | host | 92.2 | 4% |
| statistics pass (+ freeing the scan device) | pass | 333.0 | 14% |
| dictionary pass | pass | 556.6 | 24% |
| write pass: pack on the GPU (copies, kernels) | pass | 115.9 | 5% |
| write pass: write the packed ranks to the file | pass | 57.9 | 2% |
| report, free, unmap, exit | exit | 48.4 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 428.6 |
| copy | 434.5 |
| kernel | 172.1 |
| host | 210.4 |
| pass | 1063.5 |
| exit | 48.4 |

GPU write pass (median): upload_ms 60.7, distinct_ms 0.0, kernels_ms 14.5, download_ms 12.3; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gw --threads 8

wall 2059 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 251.2 | 12% |
| estimate line count (first 64 MiB) | host | 35.3 | 2% |
| CUDA context | setup | 183.1 | 9% |
| copy text to GPU | copy | 110.8 | 5% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 38.6 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 87.5 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 201.0 | 10% |
| step 5: find ranks (serial) | host | 82.7 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.7 | 2% |
| steps 6-8: kernels | kernel | 44.7 | 2% |
| steps 6-8: copy columns back | copy | 90.2 | 4% |
| dependency lists (counting sort) | host | 93.4 | 5% |
| statistics pass (+ freeing the scan device) | pass | 199.8 | 10% |
| dictionary pass | pass | 400.9 | 19% |
| write pass: pack on the GPU (copies, kernels) | pass | 102.9 | 5% |
| write pass: write the packed ranks to the file | pass | 57.8 | 3% |
| report, free, unmap, exit | exit | 49.0 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 434.3 |
| copy | 438.2 |
| kernel | 170.8 |
| host | 211.7 |
| pass | 761.4 |
| exit | 49.0 |

GPU write pass (median): upload_ms 60.5, distinct_ms 0.0, kernels_ms 15.1, download_ms 13.0; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+ga --threads 1

wall 1582 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 245.0 | 15% |
| estimate line count (first 64 MiB) | host | 35.3 | 2% |
| CUDA context | setup | 178.4 | 11% |
| copy text to GPU | copy | 108.3 | 7% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 38.7 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 88.8 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 216.9 | 14% |
| step 5: find ranks (serial) | host | 80.9 | 5% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.1 | 2% |
| steps 6-8: kernels | kernel | 44.6 | 3% |
| steps 6-8: copy columns back | copy | 121.5 | 8% |
| dependency lists (counting sort) | host | 94.1 | 6% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 88.3 | 6% |
| distinct values of every field (kernels, sorts, values back) | kernel | 38.8 | 2% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.8 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 42.9 | 3% |
| write pass: write the packed ranks to the file | pass | 58.0 | 4% |
| report, free, unmap, exit | exit | 46.9 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 423.4 |
| copy | 570.5 |
| kernel | 210.9 |
| host | 210.5 |
| pass | 108.4 |
| exit | 46.9 |

GPU write pass (median): upload_ms 65.1, distinct_ms 38.8, kernels_ms 11.7, download_ms 13.8; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+ga --threads 4

wall 1597 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 246.4 | 15% |
| estimate line count (first 64 MiB) | host | 35.2 | 2% |
| CUDA context | setup | 192.2 | 12% |
| copy text to GPU | copy | 109.7 | 7% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 39.9 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 87.0 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 217.6 | 14% |
| step 5: find ranks (serial) | host | 83.7 | 5% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 34.0 | 2% |
| steps 6-8: kernels | kernel | 44.9 | 3% |
| steps 6-8: copy columns back | copy | 109.9 | 7% |
| dependency lists (counting sort) | host | 93.8 | 6% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 88.7 | 6% |
| distinct values of every field (kernels, sorts, values back) | kernel | 40.1 | 3% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.8 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 42.3 | 3% |
| write pass: write the packed ranks to the file | pass | 58.0 | 4% |
| report, free, unmap, exit | exit | 48.6 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 438.6 |
| copy | 560.4 |
| kernel | 211.9 |
| host | 212.9 |
| pass | 107.7 |
| exit | 48.6 |

GPU write pass (median): upload_ms 66.0, distinct_ms 40.1, kernels_ms 12.1, download_ms 12.5; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+ga --threads 8

wall 1511 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 246.8 | 16% |
| estimate line count (first 64 MiB) | host | 35.2 | 2% |
| CUDA context | setup | 173.7 | 11% |
| copy text to GPU | copy | 109.9 | 7% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 36.7 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 87.5 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 200.4 | 13% |
| step 5: find ranks (serial) | host | 82.0 | 5% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 34.1 | 2% |
| steps 6-8: kernels | kernel | 44.8 | 3% |
| steps 6-8: copy columns back | copy | 119.5 | 8% |
| dependency lists (counting sort) | host | 94.1 | 6% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 84.5 | 6% |
| distinct values of every field (kernels, sorts, values back) | kernel | 38.8 | 3% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.8 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 41.6 | 3% |
| write pass: write the packed ranks to the file | pass | 57.2 | 4% |
| report, free, unmap, exit | exit | 46.8 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 420.5 |
| copy | 548.8 |
| kernel | 207.8 |
| host | 211.5 |
| pass | 106.4 |
| exit | 46.8 |

GPU write pass (median): upload_ms 60.7, distinct_ms 38.8, kernels_ms 11.7, download_ms 12.6; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gr --threads 1

wall 1142 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 240.7 | 21% |
| estimate line count (first 64 MiB) | host | 35.3 | 3% |
| CUDA context | setup | 177.7 | 16% |
| copy text to GPU | copy | 114.1 | 10% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 37.7 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 64.9 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 43.1 | 4% |
| step 5: find ranks (serial) | host | 82.7 | 7% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.2 | 3% |
| steps 6-8: kernels | kernel | 44.4 | 4% |
| steps 6-8: copy columns back | copy | 4.0 | 0% |
| dependency lists (counting sort) | host | 39.4 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 21.8 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 35.6 | 3% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.7 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 41.9 | 4% |
| write pass: write the packed ranks to the file | pass | 58.6 | 5% |
| report, free, unmap, exit | exit | 44.0 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 418.4 |
| copy | 218.7 |
| kernel | 182.6 |
| host | 157.7 |
| pass | 107.9 |
| exit | 44.0 |

GPU write pass (median): upload_ms 0.3, distinct_ms 35.6, kernels_ms 11.5, download_ms 13.1; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gr --threads 4

wall 1169 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 246.9 | 21% |
| estimate line count (first 64 MiB) | host | 35.2 | 3% |
| CUDA context | setup | 180.0 | 15% |
| copy text to GPU | copy | 112.7 | 10% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 38.0 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 64.5 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 43.9 | 4% |
| step 5: find ranks (serial) | host | 83.6 | 7% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.6 | 3% |
| steps 6-8: kernels | kernel | 45.5 | 4% |
| steps 6-8: copy columns back | copy | 4.0 | 0% |
| dependency lists (counting sort) | host | 40.2 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 22.6 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 37.2 | 3% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.9 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 42.9 | 4% |
| write pass: write the packed ranks to the file | pass | 58.8 | 5% |
| report, free, unmap, exit | exit | 46.0 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 426.9 |
| copy | 219.1 |
| kernel | 185.2 |
| host | 159.3 |
| pass | 109.4 |
| exit | 46.0 |

GPU write pass (median): upload_ms 0.4, distinct_ms 37.2, kernels_ms 11.8, download_ms 13.2; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gr --threads 8

wall 1146 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 244.1 | 21% |
| estimate line count (first 64 MiB) | host | 35.3 | 3% |
| CUDA context | setup | 178.9 | 16% |
| copy text to GPU | copy | 109.6 | 10% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 37.9 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 63.4 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 43.6 | 4% |
| step 5: find ranks (serial) | host | 89.8 | 8% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.6 | 3% |
| steps 6-8: kernels | kernel | 45.3 | 4% |
| steps 6-8: copy columns back | copy | 3.6 | 0% |
| dependency lists (counting sort) | host | 39.5 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 22.2 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 35.1 | 3% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.7 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 41.9 | 4% |
| write pass: write the packed ranks to the file | pass | 58.0 | 5% |
| report, free, unmap, exit | exit | 46.5 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 423.0 |
| copy | 215.1 |
| kernel | 181.7 |
| host | 164.8 |
| pass | 107.3 |
| exit | 46.5 |

GPU write pass (median): upload_ms 0.2, distinct_ms 35.1, kernels_ms 12.0, download_ms 12.9; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-cpu+ga --threads 1

wall 5950 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.2 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 265.9 | 4% |
| steps 3-4: record line ends, classify | compute | 1261.8 | 21% |
| step 5: find ranks (serial) | host | 81.3 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 3476.4 | 58% |
| dependency lists (counting sort) | host | 82.2 | 1% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 540.7 | 9% |
| distinct values of every field (kernels, sorts, values back) | kernel | 48.3 | 1% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.8 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 44.4 | 1% |
| write pass: write the packed ranks to the file | pass | 58.2 | 1% |
| report, free, unmap, exit | exit | 51.1 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 0.0 |
| copy | 540.7 |
| kernel | 48.3 |
| compute | 5004.0 |
| host | 198.9 |
| pass | 110.1 |
| exit | 51.1 |

GPU write pass (median): upload_ms 528.3, distinct_ms 48.3, kernels_ms 15.2, download_ms 12.4; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-cpu+ga --threads 4

wall 2385 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.3 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 75.0 | 3% |
| steps 3-4: record line ends, classify | compute | 343.8 | 14% |
| step 5: find ranks (serial) | host | 82.8 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1031.0 | 43% |
| dependency lists (counting sort) | host | 86.6 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 499.6 | 21% |
| distinct values of every field (kernels, sorts, values back) | kernel | 43.5 | 2% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.7 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 44.6 | 2% |
| write pass: write the packed ranks to the file | pass | 57.5 | 2% |
| report, free, unmap, exit | exit | 46.2 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| copy | 499.6 |
| kernel | 43.5 |
| compute | 1449.9 |
| host | 204.9 |
| pass | 109.5 |
| exit | 46.2 |

GPU write pass (median): upload_ms 487.1, distinct_ms 43.4, kernels_ms 14.0, download_ms 12.5; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-cpu+ga --threads 8

wall 1847 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.3 | 2% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 53.9 | 3% |
| steps 3-4: record line ends, classify | compute | 214.4 | 12% |
| step 5: find ranks (serial) | host | 86.4 | 5% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 626.3 | 34% |
| dependency lists (counting sort) | host | 88.5 | 5% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 503.1 | 27% |
| distinct values of every field (kernels, sorts, values back) | kernel | 44.1 | 2% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.8 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 45.3 | 2% |
| write pass: write the packed ranks to the file | pass | 58.8 | 3% |
| report, free, unmap, exit | exit | 50.5 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| copy | 503.1 |
| kernel | 44.1 |
| compute | 894.6 |
| host | 210.3 |
| pass | 111.5 |
| exit | 50.5 |

GPU write pass (median): upload_ms 490.6, distinct_ms 44.1, kernels_ms 12.9, download_ms 13.2; packed 111.5 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-cpu --threads 1

wall 5390 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.3 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 130.5 | 2% |
| steps 3-4: record line ends, classify | compute | 623.3 | 12% |
| step 5: find ranks (serial) | host | 47.3 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2099.5 | 39% |
| dependency lists (counting sort) | host | 45.1 | 1% |
| statistics pass (+ freeing the scan device) | pass | 517.2 | 10% |
| dictionary pass | pass | 562.4 | 10% |
| write pass | pass | 1374.6 | 26% |
| report, free, unmap, exit | exit | 1.5 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 0.0 |
| compute | 2853.3 |
| host | 127.8 |
| pass | 2454.2 |
| exit | 1.5 |

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-cpu --threads 4

wall 1852 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.3 | 2% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 35.6 | 2% |
| steps 3-4: record line ends, classify | compute | 173.3 | 9% |
| step 5: find ranks (serial) | host | 47.0 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 575.0 | 31% |
| dependency lists (counting sort) | host | 47.8 | 3% |
| statistics pass (+ freeing the scan device) | pass | 142.2 | 8% |
| dictionary pass | pass | 149.8 | 8% |
| write pass | pass | 629.3 | 34% |
| report, free, unmap, exit | exit | 1.7 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 784.0 |
| host | 130.3 |
| pass | 921.2 |
| exit | 1.7 |

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-cpu --threads 8

wall 1173 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.2 | 3% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 31.2 | 3% |
| steps 3-4: record line ends, classify | compute | 110.4 | 9% |
| step 5: find ranks (serial) | host | 42.4 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 365.7 | 31% |
| dependency lists (counting sort) | host | 46.7 | 4% |
| statistics pass (+ freeing the scan device) | pass | 87.7 | 7% |
| dictionary pass | pass | 86.5 | 7% |
| write pass | pass | 351.5 | 30% |
| report, free, unmap, exit | exit | 1.8 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 507.3 |
| host | 124.6 |
| pass | 525.7 |
| exit | 1.8 |

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu --threads 1

wall 3392 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 251.8 | 7% |
| estimate line count (first 64 MiB) | host | 35.6 | 1% |
| CUDA context | setup | 184.0 | 5% |
| copy text to GPU | copy | 57.0 | 2% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 20.6 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 46.1 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 96.3 | 3% |
| step 5: find ranks (serial) | host | 47.2 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.3 | 1% |
| steps 6-8: kernels | kernel | 32.3 | 1% |
| steps 6-8: copy columns back | copy | 47.2 | 1% |
| dependency lists (counting sort) | host | 49.1 | 1% |
| statistics pass (+ freeing the scan device) | pass | 523.7 | 15% |
| dictionary pass | pass | 562.0 | 17% |
| write pass | pass | 1376.1 | 41% |
| report, free, unmap, exit | exit | 43.0 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 435.8 |
| copy | 219.2 |
| kernel | 99.0 |
| host | 132.1 |
| pass | 2461.9 |
| exit | 43.0 |

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu --threads 4

wall 1806 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 247.3 | 14% |
| estimate line count (first 64 MiB) | host | 35.3 | 2% |
| CUDA context | setup | 172.8 | 10% |
| copy text to GPU | copy | 56.5 | 3% |
| copy custom field names to GPU | copy | 0.6 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 20.0 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 44.8 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 97.0 | 5% |
| step 5: find ranks (serial) | host | 47.8 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 20.1 | 1% |
| steps 6-8: kernels | kernel | 30.7 | 2% |
| steps 6-8: copy columns back | copy | 37.5 | 2% |
| dependency lists (counting sort) | host | 50.6 | 3% |
| statistics pass (+ freeing the scan device) | pass | 152.9 | 8% |
| dictionary pass | pass | 149.4 | 8% |
| write pass | pass | 585.2 | 32% |
| report, free, unmap, exit | exit | 40.6 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 420.1 |
| copy | 211.6 |
| kernel | 95.5 |
| host | 134.0 |
| pass | 887.5 |
| exit | 40.6 |

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu --threads 8

wall 1646 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 248.1 | 15% |
| estimate line count (first 64 MiB) | host | 35.3 | 2% |
| CUDA context | setup | 183.4 | 11% |
| copy text to GPU | copy | 55.5 | 3% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 21.7 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 44.4 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 99.5 | 6% |
| step 5: find ranks (serial) | host | 47.5 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.0 | 1% |
| steps 6-8: kernels | kernel | 31.0 | 2% |
| steps 6-8: copy columns back | copy | 40.5 | 2% |
| dependency lists (counting sort) | host | 49.4 | 3% |
| statistics pass (+ freeing the scan device) | pass | 95.2 | 6% |
| dictionary pass | pass | 87.2 | 5% |
| write pass | pass | 499.3 | 30% |
| report, free, unmap, exit | exit | 39.0 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 431.5 |
| copy | 214.0 |
| kernel | 97.1 |
| host | 132.5 |
| pass | 681.7 |
| exit | 39.0 |

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+gw --threads 1

wall 2109 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 247.1 | 12% |
| estimate line count (first 64 MiB) | host | 35.3 | 2% |
| CUDA context | setup | 185.8 | 9% |
| copy text to GPU | copy | 56.8 | 3% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 21.7 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 46.1 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 95.6 | 5% |
| step 5: find ranks (serial) | host | 45.1 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.2 | 1% |
| steps 6-8: kernels | kernel | 33.2 | 2% |
| steps 6-8: copy columns back | copy | 34.7 | 2% |
| dependency lists (counting sort) | host | 49.3 | 2% |
| statistics pass (+ freeing the scan device) | pass | 523.0 | 25% |
| dictionary pass | pass | 559.6 | 27% |
| write pass: pack on the GPU (copies, kernels) | pass | 62.9 | 3% |
| write pass: write the packed ranks to the file | pass | 51.7 | 2% |
| report, free, unmap, exit | exit | 44.1 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 432.9 |
| copy | 205.9 |
| kernel | 101.0 |
| host | 129.9 |
| pass | 1197.1 |
| exit | 44.1 |

GPU write pass (median): upload_ms 32.8, distinct_ms 0.0, kernels_ms 11.1, download_ms 10.0; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+gw --threads 4

wall 1334 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 251.7 | 19% |
| estimate line count (first 64 MiB) | host | 35.5 | 3% |
| CUDA context | setup | 178.9 | 13% |
| copy text to GPU | copy | 55.8 | 4% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 20.2 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 44.3 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 95.9 | 7% |
| step 5: find ranks (serial) | host | 47.2 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 19.8 | 1% |
| steps 6-8: kernels | kernel | 31.3 | 2% |
| steps 6-8: copy columns back | copy | 33.5 | 3% |
| dependency lists (counting sort) | host | 49.6 | 4% |
| statistics pass (+ freeing the scan device) | pass | 154.5 | 12% |
| dictionary pass | pass | 147.0 | 11% |
| write pass: pack on the GPU (copies, kernels) | pass | 63.8 | 5% |
| write pass: write the packed ranks to the file | pass | 51.5 | 4% |
| report, free, unmap, exit | exit | 43.4 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 430.6 |
| copy | 205.4 |
| kernel | 95.8 |
| host | 132.6 |
| pass | 417.0 |
| exit | 43.4 |

GPU write pass (median): upload_ms 30.8, distinct_ms 0.0, kernels_ms 10.2, download_ms 9.9; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+gw --threads 8

wall 1259 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 252.5 | 20% |
| estimate line count (first 64 MiB) | host | 35.9 | 3% |
| CUDA context | setup | 176.9 | 14% |
| copy text to GPU | copy | 56.3 | 4% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 22.5 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 44.6 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 98.0 | 8% |
| step 5: find ranks (serial) | host | 46.9 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.6 | 1% |
| steps 6-8: kernels | kernel | 30.9 | 2% |
| steps 6-8: copy columns back | copy | 35.1 | 3% |
| dependency lists (counting sort) | host | 49.8 | 4% |
| statistics pass (+ freeing the scan device) | pass | 91.9 | 7% |
| dictionary pass | pass | 91.5 | 7% |
| write pass: pack on the GPU (copies, kernels) | pass | 61.8 | 5% |
| write pass: write the packed ranks to the file | pass | 55.7 | 4% |
| report, free, unmap, exit | exit | 44.0 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 429.4 |
| copy | 208.5 |
| kernel | 98.0 |
| host | 132.9 |
| pass | 300.9 |
| exit | 44.0 |

GPU write pass (median): upload_ms 32.0, distinct_ms 0.0, kernels_ms 9.7, download_ms 11.3; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+ga --threads 1

wall 1098 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 236.6 | 22% |
| estimate line count (first 64 MiB) | host | 35.4 | 3% |
| CUDA context | setup | 181.7 | 17% |
| copy text to GPU | copy | 57.0 | 5% |
| copy custom field names to GPU | copy | 0.6 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 20.1 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 44.8 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 95.7 | 9% |
| step 5: find ranks (serial) | host | 48.5 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.0 | 2% |
| steps 6-8: kernels | kernel | 30.4 | 3% |
| steps 6-8: copy columns back | copy | 34.3 | 3% |
| dependency lists (counting sort) | host | 50.3 | 5% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 46.7 | 4% |
| distinct values of every field (kernels, sorts, values back) | kernel | 30.9 | 3% |
| statistics pass: observe the distinct values | pass | 19.5 | 2% |
| dictionary pass | pass | 12.9 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 27.6 | 3% |
| write pass: write the packed ranks to the file | pass | 52.4 | 5% |
| report, free, unmap, exit | exit | 44.4 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 418.3 |
| copy | 252.2 |
| kernel | 126.1 |
| host | 134.3 |
| pass | 112.4 |
| exit | 44.4 |

GPU write pass (median): upload_ms 34.5, distinct_ms 30.9, kernels_ms 7.1, download_ms 10.5; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+ga --threads 4

wall 1121 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 247.3 | 22% |
| estimate line count (first 64 MiB) | host | 35.4 | 3% |
| CUDA context | setup | 182.8 | 16% |
| copy text to GPU | copy | 64.7 | 6% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 22.2 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 46.2 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 95.6 | 9% |
| step 5: find ranks (serial) | host | 46.6 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.1 | 2% |
| steps 6-8: kernels | kernel | 30.4 | 3% |
| steps 6-8: copy columns back | copy | 39.9 | 4% |
| dependency lists (counting sort) | host | 50.1 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 45.3 | 4% |
| distinct values of every field (kernels, sorts, values back) | kernel | 29.8 | 3% |
| statistics pass: observe the distinct values | pass | 19.5 | 2% |
| dictionary pass | pass | 12.9 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 27.9 | 2% |
| write pass: write the packed ranks to the file | pass | 52.1 | 5% |
| report, free, unmap, exit | exit | 45.5 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 430.0 |
| copy | 264.1 |
| kernel | 128.6 |
| host | 132.3 |
| pass | 112.4 |
| exit | 45.5 |

GPU write pass (median): upload_ms 33.2, distinct_ms 29.7, kernels_ms 7.2, download_ms 10.5; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+ga --threads 8

wall 1132 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 241.4 | 21% |
| estimate line count (first 64 MiB) | host | 35.2 | 3% |
| CUDA context | setup | 190.0 | 17% |
| copy text to GPU | copy | 56.0 | 5% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 21.5 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 45.7 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 94.0 | 8% |
| step 5: find ranks (serial) | host | 46.9 | 4% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.0 | 2% |
| steps 6-8: kernels | kernel | 30.7 | 3% |
| steps 6-8: copy columns back | copy | 39.0 | 3% |
| dependency lists (counting sort) | host | 50.0 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 44.8 | 4% |
| distinct values of every field (kernels, sorts, values back) | kernel | 28.6 | 3% |
| statistics pass: observe the distinct values | pass | 19.5 | 2% |
| dictionary pass | pass | 12.9 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 28.1 | 2% |
| write pass: write the packed ranks to the file | pass | 52.2 | 5% |
| report, free, unmap, exit | exit | 43.9 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 431.4 |
| copy | 252.3 |
| kernel | 126.5 |
| host | 132.2 |
| pass | 112.7 |
| exit | 43.9 |

GPU write pass (median): upload_ms 33.0, distinct_ms 28.6, kernels_ms 7.1, download_ms 10.0; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+gr --threads 1

wall 916 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 243.6 | 27% |
| estimate line count (first 64 MiB) | host | 35.2 | 4% |
| CUDA context | setup | 187.0 | 20% |
| copy text to GPU | copy | 53.4 | 6% |
| copy custom field names to GPU | copy | 0.6 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 21.5 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 31.7 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 21.8 | 2% |
| step 5: find ranks (serial) | host | 48.6 | 5% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.5 | 2% |
| steps 6-8: kernels | kernel | 28.4 | 3% |
| steps 6-8: copy columns back | copy | 2.0 | 0% |
| dependency lists (counting sort) | host | 19.2 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 10.6 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 25.3 | 3% |
| statistics pass: observe the distinct values | pass | 18.1 | 2% |
| dictionary pass | pass | 12.0 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 25.6 | 3% |
| write pass: write the packed ranks to the file | pass | 48.6 | 5% |
| report, free, unmap, exit | exit | 41.5 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 430.5 |
| copy | 105.9 |
| kernel | 106.9 |
| host | 103.2 |
| pass | 104.2 |
| exit | 41.5 |

GPU write pass (median): upload_ms 0.2, distinct_ms 25.3, kernels_ms 6.6, download_ms 10.3; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+gr --threads 4

wall 929 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 245.3 | 26% |
| estimate line count (first 64 MiB) | host | 36.2 | 4% |
| CUDA context | setup | 189.1 | 20% |
| copy text to GPU | copy | 54.8 | 6% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 20.6 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 31.1 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 21.5 | 2% |
| step 5: find ranks (serial) | host | 60.6 | 7% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 19.1 | 2% |
| steps 6-8: kernels | kernel | 30.7 | 3% |
| steps 6-8: copy columns back | copy | 1.8 | 0% |
| dependency lists (counting sort) | host | 19.9 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 11.2 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 26.2 | 3% |
| statistics pass: observe the distinct values | pass | 19.5 | 2% |
| dictionary pass | pass | 12.9 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 27.2 | 3% |
| write pass: write the packed ranks to the file | pass | 52.2 | 6% |
| report, free, unmap, exit | exit | 44.1 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 434.4 |
| copy | 108.8 |
| kernel | 108.5 |
| host | 116.9 |
| pass | 111.8 |
| exit | 44.1 |

GPU write pass (median): upload_ms 0.2, distinct_ms 26.1, kernels_ms 7.0, download_ms 10.6; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+gr --threads 8

wall 938 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 254.1 | 27% |
| estimate line count (first 64 MiB) | host | 35.2 | 4% |
| CUDA context | setup | 185.7 | 20% |
| copy text to GPU | copy | 58.0 | 6% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 19.6 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 32.0 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 22.4 | 2% |
| step 5: find ranks (serial) | host | 48.7 | 5% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.0 | 2% |
| steps 6-8: kernels | kernel | 30.2 | 3% |
| steps 6-8: copy columns back | copy | 2.2 | 0% |
| dependency lists (counting sort) | host | 20.8 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 10.9 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 25.8 | 3% |
| statistics pass: observe the distinct values | pass | 19.5 | 2% |
| dictionary pass | pass | 12.9 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 27.0 | 3% |
| write pass: write the packed ranks to the file | pass | 51.9 | 6% |
| report, free, unmap, exit | exit | 44.8 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 439.8 |
| copy | 112.0 |
| kernel | 107.6 |
| host | 104.8 |
| pass | 111.2 |
| exit | 44.8 |

GPU write pass (median): upload_ms 0.2, distinct_ms 25.8, kernels_ms 7.1, download_ms 10.7; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-cpu+ga --threads 1

wall 3635 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.2 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 130.5 | 4% |
| steps 3-4: record line ends, classify | compute | 621.5 | 17% |
| step 5: find ranks (serial) | host | 48.5 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2093.9 | 58% |
| dependency lists (counting sort) | host | 43.4 | 1% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 484.6 | 13% |
| distinct values of every field (kernels, sorts, values back) | kernel | 36.6 | 1% |
| statistics pass: observe the distinct values | pass | 19.5 | 1% |
| dictionary pass | pass | 12.9 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 28.6 | 1% |
| write pass: write the packed ranks to the file | pass | 51.8 | 1% |
| report, free, unmap, exit | exit | 45.3 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| copy | 484.6 |
| kernel | 36.6 |
| compute | 2845.8 |
| host | 127.2 |
| pass | 112.7 |
| exit | 45.3 |

GPU write pass (median): upload_ms 478.4, distinct_ms 36.6, kernels_ms 8.4, download_ms 10.6; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-cpu+ga --threads 4

wall 1596 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.4 | 2% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 34.6 | 2% |
| steps 3-4: record line ends, classify | compute | 170.4 | 11% |
| step 5: find ranks (serial) | host | 44.4 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 563.4 | 35% |
| dependency lists (counting sort) | host | 45.4 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 460.8 | 29% |
| distinct values of every field (kernels, sorts, values back) | kernel | 35.1 | 2% |
| statistics pass: observe the distinct values | pass | 19.6 | 1% |
| dictionary pass | pass | 13.0 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 29.8 | 2% |
| write pass: write the packed ranks to the file | pass | 53.0 | 3% |
| report, free, unmap, exit | exit | 44.8 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| copy | 460.8 |
| kernel | 35.1 |
| compute | 768.3 |
| host | 125.3 |
| pass | 115.4 |
| exit | 44.8 |

GPU write pass (median): upload_ms 454.6, distinct_ms 35.1, kernels_ms 8.6, download_ms 11.2; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-cpu+ga --threads 8

wall 1322 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.3 | 3% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 28.4 | 2% |
| steps 3-4: record line ends, classify | compute | 113.1 | 9% |
| step 5: find ranks (serial) | host | 42.2 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 365.7 | 28% |
| dependency lists (counting sort) | host | 46.1 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 475.0 | 36% |
| distinct values of every field (kernels, sorts, values back) | kernel | 37.4 | 3% |
| statistics pass: observe the distinct values | pass | 19.6 | 1% |
| dictionary pass | pass | 12.9 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 29.7 | 2% |
| write pass: write the packed ranks to the file | pass | 53.4 | 4% |
| report, free, unmap, exit | exit | 47.5 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 0.0 |
| copy | 475.0 |
| kernel | 37.4 |
| compute | 507.1 |
| host | 123.7 |
| pass | 115.6 |
| exit | 47.5 |

GPU write pass (median): upload_ms 468.8, distinct_ms 37.4, kernels_ms 8.7, download_ms 10.8; packed 91.7 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-cpu --threads 1

wall 11399 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.2 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 284.3 | 2% |
| steps 3-4: record line ends, classify | compute | 1299.1 | 11% |
| step 5: find ranks (serial) | host | 99.6 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 4444.6 | 39% |
| dependency lists (counting sort) | host | 87.7 | 1% |
| statistics pass (+ freeing the scan device) | pass | 1101.0 | 10% |
| dictionary pass | pass | 1172.3 | 10% |
| write pass | pass | 2902.3 | 25% |
| report, free, unmap, exit | exit | 1.9 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 6027.9 |
| host | 222.6 |
| pass | 5175.6 |
| exit | 1.9 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-cpu --threads 4

wall 4083 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.4 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 98.2 | 2% |
| steps 3-4: record line ends, classify | compute | 360.8 | 9% |
| step 5: find ranks (serial) | host | 113.9 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1308.7 | 32% |
| dependency lists (counting sort) | host | 89.2 | 2% |
| statistics pass (+ freeing the scan device) | pass | 311.3 | 8% |
| dictionary pass | pass | 311.9 | 8% |
| write pass | pass | 1467.6 | 36% |
| report, free, unmap, exit | exit | 2.5 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 1767.7 |
| host | 238.6 |
| pass | 2090.7 |
| exit | 2.5 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-cpu --threads 8

wall 2695 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.5 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 65.1 | 2% |
| steps 3-4: record line ends, classify | compute | 233.0 | 9% |
| step 5: find ranks (serial) | host | 99.0 | 4% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 807.7 | 30% |
| dependency lists (counting sort) | host | 89.8 | 3% |
| statistics pass (+ freeing the scan device) | pass | 186.3 | 7% |
| dictionary pass | pass | 180.5 | 7% |
| write pass | pass | 1002.5 | 37% |
| report, free, unmap, exit | exit | 2.8 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 0.0 |
| compute | 1105.8 |
| host | 224.5 |
| pass | 1369.3 |
| exit | 2.8 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu --threads 1

wall 6530 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 257.5 | 4% |
| estimate line count (first 64 MiB) | host | 36.0 | 1% |
| CUDA context | setup | 199.8 | 3% |
| copy text to GPU | copy | 126.0 | 2% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 43.6 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 99.2 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 213.1 | 3% |
| step 5: find ranks (serial) | host | 99.3 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 37.8 | 1% |
| steps 6-8: kernels | kernel | 63.3 | 1% |
| steps 6-8: copy columns back | copy | 103.9 | 2% |
| dependency lists (counting sort) | host | 97.6 | 1% |
| statistics pass (+ freeing the scan device) | pass | 1119.2 | 17% |
| dictionary pass | pass | 1146.0 | 18% |
| write pass | pass | 2901.9 | 44% |
| report, free, unmap, exit | exit | 41.9 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 457.3 |
| copy | 481.2 |
| kernel | 206.2 |
| host | 233.2 |
| pass | 5167.0 |
| exit | 41.9 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu --threads 4

wall 3628 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 246.5 | 7% |
| estimate line count (first 64 MiB) | host | 35.2 | 1% |
| CUDA context | setup | 189.0 | 5% |
| copy text to GPU | copy | 136.1 | 4% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 42.6 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 92.2 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 209.5 | 6% |
| step 5: find ranks (serial) | host | 140.7 | 4% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 37.5 | 1% |
| steps 6-8: kernels | kernel | 64.4 | 2% |
| steps 6-8: copy columns back | copy | 121.9 | 3% |
| dependency lists (counting sort) | host | 97.7 | 3% |
| statistics pass (+ freeing the scan device) | pass | 320.6 | 9% |
| dictionary pass | pass | 314.2 | 9% |
| write pass | pass | 1460.7 | 40% |
| report, free, unmap, exit | exit | 42.0 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 435.5 |
| copy | 505.5 |
| kernel | 199.2 |
| host | 273.9 |
| pass | 2095.5 |
| exit | 42.0 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu --threads 8

wall 2758 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 242.1 | 9% |
| estimate line count (first 64 MiB) | host | 35.3 | 1% |
| CUDA context | setup | 180.9 | 7% |
| copy text to GPU | copy | 123.6 | 4% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 44.6 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 99.7 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 214.9 | 8% |
| step 5: find ranks (serial) | host | 97.1 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.3 | 1% |
| steps 6-8: kernels | kernel | 65.9 | 2% |
| steps 6-8: copy columns back | copy | 90.2 | 3% |
| dependency lists (counting sort) | host | 96.3 | 3% |
| statistics pass (+ freeing the scan device) | pass | 196.0 | 7% |
| dictionary pass | pass | 179.0 | 6% |
| write pass | pass | 968.4 | 35% |
| report, free, unmap, exit | exit | 41.6 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 423.0 |
| copy | 465.5 |
| kernel | 210.2 |
| host | 229.1 |
| pass | 1343.4 |
| exit | 41.6 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gw --threads 1

wall 3894 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 239.3 | 6% |
| estimate line count (first 64 MiB) | host | 35.1 | 1% |
| CUDA context | setup | 190.3 | 5% |
| copy text to GPU | copy | 122.0 | 3% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 43.0 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 96.3 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 211.2 | 5% |
| step 5: find ranks (serial) | host | 100.2 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.9 | 1% |
| steps 6-8: kernels | kernel | 63.3 | 2% |
| steps 6-8: copy columns back | copy | 70.6 | 2% |
| dependency lists (counting sort) | host | 95.7 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1120.0 | 29% |
| dictionary pass | pass | 1156.0 | 30% |
| write pass: pack on the GPU (copies, kernels) | pass | 158.6 | 4% |
| write pass: write the packed ranks to the file | pass | 112.3 | 3% |
| report, free, unmap, exit | exit | 47.6 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 429.5 |
| copy | 440.2 |
| kernel | 202.7 |
| host | 231.2 |
| pass | 2546.8 |
| exit | 47.6 |

GPU write pass (median): upload_ms 63.4, distinct_ms 0.0, kernels_ms 19.4, download_ms 22.8; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gw --threads 4

wall 2270 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 237.9 | 10% |
| estimate line count (first 64 MiB) | host | 35.4 | 2% |
| CUDA context | setup | 175.8 | 8% |
| copy text to GPU | copy | 117.7 | 5% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 42.7 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 94.3 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 215.6 | 9% |
| step 5: find ranks (serial) | host | 99.7 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.4 | 2% |
| steps 6-8: kernels | kernel | 63.6 | 3% |
| steps 6-8: copy columns back | copy | 73.0 | 3% |
| dependency lists (counting sort) | host | 97.8 | 4% |
| statistics pass (+ freeing the scan device) | pass | 323.3 | 14% |
| dictionary pass | pass | 313.6 | 14% |
| write pass: pack on the GPU (copies, kernels) | pass | 149.5 | 7% |
| write pass: write the packed ranks to the file | pass | 114.6 | 5% |
| report, free, unmap, exit | exit | 47.8 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 413.7 |
| copy | 443.2 |
| kernel | 200.6 |
| host | 233.1 |
| pass | 901.0 |
| exit | 47.8 |

GPU write pass (median): upload_ms 63.6, distinct_ms 0.0, kernels_ms 16.3, download_ms 23.0; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gw --threads 8

wall 2017 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 247.1 | 12% |
| estimate line count (first 64 MiB) | host | 35.2 | 2% |
| CUDA context | setup | 181.8 | 9% |
| copy text to GPU | copy | 122.7 | 6% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 44.3 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 97.2 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 215.9 | 11% |
| step 5: find ranks (serial) | host | 109.6 | 5% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 37.0 | 2% |
| steps 6-8: kernels | kernel | 63.9 | 3% |
| steps 6-8: copy columns back | copy | 71.5 | 4% |
| dependency lists (counting sort) | host | 97.9 | 5% |
| statistics pass (+ freeing the scan device) | pass | 200.3 | 10% |
| dictionary pass | pass | 174.9 | 9% |
| write pass: pack on the GPU (copies, kernels) | pass | 118.8 | 6% |
| write pass: write the packed ranks to the file | pass | 115.7 | 6% |
| report, free, unmap, exit | exit | 48.9 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 428.9 |
| copy | 447.6 |
| kernel | 205.4 |
| host | 243.0 |
| pass | 609.7 |
| exit | 48.9 |

GPU write pass (median): upload_ms 60.7, distinct_ms 0.0, kernels_ms 17.3, download_ms 23.7; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+ga --threads 1

wall 1923 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 244.6 | 13% |
| estimate line count (first 64 MiB) | host | 36.4 | 2% |
| CUDA context | setup | 174.1 | 9% |
| copy text to GPU | copy | 120.2 | 6% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 44.7 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 95.5 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 210.5 | 11% |
| step 5: find ranks (serial) | host | 129.1 | 7% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 40.3 | 2% |
| steps 6-8: kernels | kernel | 64.7 | 3% |
| steps 6-8: copy columns back | copy | 126.7 | 7% |
| dependency lists (counting sort) | host | 99.7 | 5% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 96.2 | 5% |
| distinct values of every field (kernels, sorts, values back) | kernel | 49.3 | 3% |
| statistics pass: observe the distinct values | pass | 15.7 | 1% |
| dictionary pass | pass | 10.4 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 60.5 | 3% |
| write pass: write the packed ranks to the file | pass | 115.6 | 6% |
| report, free, unmap, exit | exit | 47.6 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 418.7 |
| copy | 594.4 |
| kernel | 254.3 |
| host | 265.5 |
| pass | 202.3 |
| exit | 47.6 |

GPU write pass (median): upload_ms 72.4, distinct_ms 49.3, kernels_ms 13.6, download_ms 23.9; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+ga --threads 4

wall 1800 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 244.3 | 14% |
| estimate line count (first 64 MiB) | host | 35.3 | 2% |
| CUDA context | setup | 176.9 | 10% |
| copy text to GPU | copy | 116.7 | 6% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 42.3 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 95.4 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 207.9 | 12% |
| step 5: find ranks (serial) | host | 105.4 | 6% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.7 | 2% |
| steps 6-8: kernels | kernel | 63.2 | 4% |
| steps 6-8: copy columns back | copy | 124.9 | 7% |
| dependency lists (counting sort) | host | 96.1 | 5% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 93.3 | 5% |
| distinct values of every field (kernels, sorts, values back) | kernel | 49.3 | 3% |
| statistics pass: observe the distinct values | pass | 15.8 | 1% |
| dictionary pass | pass | 10.5 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 62.1 | 3% |
| write pass: write the packed ranks to the file | pass | 115.4 | 6% |
| report, free, unmap, exit | exit | 48.6 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 421.2 |
| copy | 579.0 |
| kernel | 250.1 |
| host | 237.0 |
| pass | 203.7 |
| exit | 48.6 |

GPU write pass (median): upload_ms 68.0, distinct_ms 49.2, kernels_ms 13.4, download_ms 24.6; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+ga --threads 8

wall 2020 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 252.8 | 13% |
| estimate line count (first 64 MiB) | host | 35.6 | 2% |
| CUDA context | setup | 180.6 | 9% |
| copy text to GPU | copy | 117.6 | 6% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 43.8 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 103.8 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 210.3 | 10% |
| step 5: find ranks (serial) | host | 118.6 | 6% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 38.9 | 2% |
| steps 6-8: kernels | kernel | 64.1 | 3% |
| steps 6-8: copy columns back | copy | 327.2 | 16% |
| dependency lists (counting sort) | host | 101.2 | 5% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 94.2 | 5% |
| distinct values of every field (kernels, sorts, values back) | kernel | 48.7 | 2% |
| statistics pass: observe the distinct values | pass | 15.8 | 1% |
| dictionary pass | pass | 10.5 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 97.4 | 5% |
| write pass: write the packed ranks to the file | pass | 131.9 | 7% |
| report, free, unmap, exit | exit | 48.8 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 433.4 |
| copy | 788.7 |
| kernel | 260.4 |
| host | 255.6 |
| pass | 255.7 |
| exit | 48.8 |

GPU write pass (median): upload_ms 70.6, distinct_ms 48.6, kernels_ms 13.5, download_ms 24.6; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gr --threads 1

wall 1353 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 249.2 | 18% |
| estimate line count (first 64 MiB) | host | 35.6 | 3% |
| CUDA context | setup | 177.4 | 13% |
| copy text to GPU | copy | 118.9 | 9% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 43.5 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 73.0 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 48.3 | 4% |
| step 5: find ranks (serial) | host | 143.4 | 11% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.1 | 3% |
| steps 6-8: kernels | kernel | 64.3 | 5% |
| steps 6-8: copy columns back | copy | 3.8 | 0% |
| dependency lists (counting sort) | host | 45.8 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 23.2 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 45.5 | 3% |
| statistics pass: observe the distinct values | pass | 15.8 | 1% |
| dictionary pass | pass | 10.5 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 56.6 | 4% |
| write pass: write the packed ranks to the file | pass | 113.3 | 8% |
| report, free, unmap, exit | exit | 45.6 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 426.6 |
| copy | 230.8 |
| kernel | 226.3 |
| host | 225.0 |
| pass | 196.2 |
| exit | 45.6 |

GPU write pass (median): upload_ms 0.3, distinct_ms 45.5, kernels_ms 13.3, download_ms 23.7; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gr --threads 4

wall 1380 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 246.4 | 18% |
| estimate line count (first 64 MiB) | host | 35.5 | 3% |
| CUDA context | setup | 189.3 | 14% |
| copy text to GPU | copy | 123.6 | 9% |
| copy custom field names to GPU | copy | 0.6 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 44.4 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 70.6 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 46.1 | 3% |
| step 5: find ranks (serial) | host | 136.5 | 10% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 38.5 | 3% |
| steps 6-8: kernels | kernel | 65.1 | 5% |
| steps 6-8: copy columns back | copy | 3.7 | 0% |
| dependency lists (counting sort) | host | 44.9 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 23.7 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 45.1 | 3% |
| statistics pass: observe the distinct values | pass | 15.8 | 1% |
| dictionary pass | pass | 10.5 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 58.3 | 4% |
| write pass: write the packed ranks to the file | pass | 112.3 | 8% |
| report, free, unmap, exit | exit | 46.5 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 435.7 |
| copy | 236.2 |
| kernel | 225.2 |
| host | 217.2 |
| pass | 197.0 |
| exit | 46.5 |

GPU write pass (median): upload_ms 0.3, distinct_ms 45.1, kernels_ms 13.6, download_ms 25.2; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gr --threads 8

wall 1366 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 242.9 | 18% |
| estimate line count (first 64 MiB) | host | 35.5 | 3% |
| CUDA context | setup | 181.9 | 13% |
| copy text to GPU | copy | 117.0 | 9% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 45.4 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 70.7 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 49.4 | 4% |
| step 5: find ranks (serial) | host | 140.4 | 10% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.6 | 3% |
| steps 6-8: kernels | kernel | 64.4 | 5% |
| steps 6-8: copy columns back | copy | 4.0 | 0% |
| dependency lists (counting sort) | host | 45.7 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 23.6 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 44.5 | 3% |
| statistics pass: observe the distinct values | pass | 15.7 | 1% |
| dictionary pass | pass | 10.5 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 57.8 | 4% |
| write pass: write the packed ranks to the file | pass | 114.3 | 8% |
| report, free, unmap, exit | exit | 45.7 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 424.8 |
| copy | 231.1 |
| kernel | 225.1 |
| host | 221.9 |
| pass | 198.3 |
| exit | 45.7 |

GPU write pass (median): upload_ms 0.2, distinct_ms 44.5, kernels_ms 13.7, download_ms 23.3; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-cpu+ga --threads 1

wall 7207 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.4 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 283.6 | 4% |
| steps 3-4: record line ends, classify | compute | 1302.8 | 18% |
| step 5: find ranks (serial) | host | 99.0 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 4597.0 | 64% |
| dependency lists (counting sort) | host | 91.8 | 1% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 560.7 | 8% |
| distinct values of every field (kernels, sorts, values back) | kernel | 59.3 | 1% |
| statistics pass: observe the distinct values | pass | 16.0 | 0% |
| dictionary pass | pass | 10.5 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 62.1 | 1% |
| write pass: write the packed ranks to the file | pass | 114.2 | 2% |
| report, free, unmap, exit | exit | 50.0 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 0.0 |
| copy | 560.7 |
| kernel | 59.3 |
| compute | 6183.4 |
| host | 226.4 |
| pass | 202.7 |
| exit | 50.0 |

GPU write pass (median): upload_ms 547.5, distinct_ms 59.3, kernels_ms 18.0, download_ms 24.0; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-cpu+ga --threads 4

wall 2785 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.4 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 86.7 | 3% |
| steps 3-4: record line ends, classify | compute | 367.8 | 13% |
| step 5: find ranks (serial) | host | 104.6 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1277.8 | 46% |
| dependency lists (counting sort) | host | 92.3 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 527.0 | 19% |
| distinct values of every field (kernels, sorts, values back) | kernel | 57.0 | 2% |
| statistics pass: observe the distinct values | pass | 15.7 | 1% |
| dictionary pass | pass | 10.5 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 60.5 | 2% |
| write pass: write the packed ranks to the file | pass | 114.0 | 4% |
| report, free, unmap, exit | exit | 47.4 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| copy | 527.0 |
| kernel | 57.0 |
| compute | 1732.3 |
| host | 232.4 |
| pass | 200.8 |
| exit | 47.4 |

GPU write pass (median): upload_ms 514.9, distinct_ms 56.9, kernels_ms 16.3, download_ms 22.9; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-cpu+ga --threads 8

wall 2139 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 35.3 | 2% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 60.8 | 3% |
| steps 3-4: record line ends, classify | compute | 236.5 | 11% |
| step 5: find ranks (serial) | host | 92.7 | 4% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 804.7 | 38% |
| dependency lists (counting sort) | host | 91.2 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 522.7 | 24% |
| distinct values of every field (kernels, sorts, values back) | kernel | 58.9 | 3% |
| statistics pass: observe the distinct values | pass | 15.8 | 1% |
| dictionary pass | pass | 10.6 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 60.3 | 3% |
| write pass: write the packed ranks to the file | pass | 115.4 | 5% |
| report, free, unmap, exit | exit | 49.9 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| copy | 522.7 |
| kernel | 58.9 |
| compute | 1102.0 |
| host | 219.4 |
| pass | 202.1 |
| exit | 49.9 |

GPU write pass (median): upload_ms 509.5, distinct_ms 58.8, kernels_ms 16.9, download_ms 24.0; packed 207.9 MB

