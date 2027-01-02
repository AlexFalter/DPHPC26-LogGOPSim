# Windowed text upload (TXT2BIN_GPU_WINDOW), RTX 2080 (PCIe 3.0) + i9-9900K, WSL2, 2026-12-14

bench/gpu/profile_scan.py, 8 threads, 10 runs per cell after one warm-up, medians in ms; all 120 outputs
byte-identical to the campaign's .dsc.bin. +wN = TXT2BIN_GPU_WINDOW=N MiB: the text is copied in N MiB
windows on one stream while the line ends of the previous window are counted on another, so
"copy text to GPU" includes the count kernel.

| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+gr | 8 | 936 | 432 | 113 | 120 | 0 | 107 | 20 | 13 | 81 | 52 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+gr+w16 | 8 | 906 | 423 | 117 | 98 | 0 | 110 | 19 | 13 | 82 | 44 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+gr+w256 | 8 | 941 | 433 | 126 | 98 | 0 | 108 | 19 | 13 | 80 | 63 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu+gr+w64 | 8 | 941 | 438 | 119 | 100 | 0 | 111 | 20 | 13 | 82 | 58 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gr | 8 | 1335 | 414 | 232 | 232 | 0 | 219 | 15 | 10 | 172 | 41 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gr+w16 | 8 | 1399 | 427 | 272 | 196 | 0 | 223 | 16 | 10 | 171 | 84 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gr+w256 | 8 | 1339 | 404 | 266 | 200 | 0 | 219 | 16 | 10 | 172 | 51 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gr+w64 | 8 | 1345 | 433 | 240 | 198 | 0 | 212 | 16 | 11 | 178 | 57 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 8 | 1197 | 430 | 244 | 194 | 0 | 182 | 2 | 6 | 103 | 36 |
| stencil3d-p64-n1e7 | scan-gpu+gr+w16 | 8 | 1210 | 437 | 247 | 161 | 0 | 186 | 2 | 6 | 105 | 67 |
| stencil3d-p64-n1e7 | scan-gpu+gr+w256 | 8 | 1174 | 436 | 245 | 161 | 0 | 177 | 2 | 6 | 102 | 45 |
| stencil3d-p64-n1e7 | scan-gpu+gr+w64 | 8 | 1166 | 433 | 241 | 160 | 0 | 172 | 2 | 6 | 103 | 49 |

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gr --threads 8

wall 1197 ms (median of 10), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 244.9 | 20% |
| estimate line count (first 64 MiB) | host | 36.1 | 3% |
| CUDA context | setup | 185.3 | 15% |
| copy text to GPU | copy | 115.5 | 10% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 37.6 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 69.3 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 63.9 | 5% |
| step 5: find ranks (serial) | host | 107.9 | 9% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.9 | 3% |
| steps 6-8: kernels | kernel | 48.8 | 4% |
| steps 6-8: copy columns back | copy | 3.9 | 0% |
| dependency lists (counting sort) | host | 41.5 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 22.5 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 38.2 | 3% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.8 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 44.0 | 4% |
| write pass: write the packed ranks to the file | pass | 59.2 | 5% |
| report, free, unmap, exit | exit | 48.0 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 430.2 |
| copy | 242.2 |
| kernel | 193.9 |
| host | 185.6 |
| pass | 110.7 |
| exit | 48.0 |

GPU write pass (median): upload_ms 0.3, distinct_ms 38.2, kernels_ms 12.7, download_ms 13.3; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gr+w16 --threads 8

wall 1210 ms (median of 10), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 245.7 | 20% |
| estimate line count (first 64 MiB) | host | 35.8 | 3% |
| CUDA context | setup | 186.2 | 15% |
| copy text to GPU | copy | 118.6 | 10% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 3.0 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 69.4 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 49.2 | 4% |
| step 5: find ranks (serial) | host | 113.8 | 9% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.8 | 3% |
| steps 6-8: kernels | kernel | 49.0 | 4% |
| steps 6-8: copy columns back | copy | 3.9 | 0% |
| dependency lists (counting sort) | host | 39.2 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 22.8 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 38.8 | 3% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.8 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 44.7 | 4% |
| write pass: write the packed ranks to the file | pass | 59.9 | 5% |
| report, free, unmap, exit | exit | 47.4 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 431.9 |
| copy | 231.4 |
| kernel | 160.2 |
| host | 189.0 |
| pass | 112.1 |
| exit | 47.4 |

GPU write pass (median): upload_ms 0.3, distinct_ms 38.8, kernels_ms 13.0, download_ms 13.1; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gr+w64 --threads 8

wall 1166 ms (median of 10), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 244.6 | 21% |
| estimate line count (first 64 MiB) | host | 35.8 | 3% |
| CUDA context | setup | 185.6 | 16% |
| copy text to GPU | copy | 117.2 | 10% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 2.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 69.0 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 62.8 | 5% |
| step 5: find ranks (serial) | host | 98.1 | 8% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.7 | 3% |
| steps 6-8: kernels | kernel | 49.0 | 4% |
| steps 6-8: copy columns back | copy | 3.8 | 0% |
| dependency lists (counting sort) | host | 38.8 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 22.4 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 38.4 | 3% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.8 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 43.6 | 4% |
| write pass: write the packed ranks to the file | pass | 58.9 | 5% |
| report, free, unmap, exit | exit | 47.4 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 430.2 |
| copy | 242.0 |
| kernel | 158.9 |
| host | 172.9 |
| pass | 109.9 |
| exit | 47.4 |

GPU write pass (median): upload_ms 0.3, distinct_ms 38.4, kernels_ms 12.5, download_ms 13.2; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gr+w256 --threads 8

wall 1174 ms (median of 10), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 247.9 | 21% |
| estimate line count (first 64 MiB) | host | 35.7 | 3% |
| CUDA context | setup | 186.0 | 16% |
| copy text to GPU | copy | 130.7 | 11% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 3.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 68.9 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 45.5 | 4% |
| step 5: find ranks (serial) | host | 102.5 | 9% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.4 | 3% |
| steps 6-8: kernels | kernel | 49.4 | 4% |
| steps 6-8: copy columns back | copy | 4.0 | 0% |
| dependency lists (counting sort) | host | 39.0 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 22.6 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 38.7 | 3% |
| statistics pass: observe the distinct values | pass | 1.7 | 0% |
| dictionary pass | pass | 5.8 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 43.9 | 4% |
| write pass: write the packed ranks to the file | pass | 58.5 | 5% |
| report, free, unmap, exit | exit | 48.4 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 433.9 |
| copy | 239.2 |
| kernel | 160.5 |
| host | 177.4 |
| pass | 109.8 |
| exit | 48.4 |

GPU write pass (median): upload_ms 0.3, distinct_ms 38.7, kernels_ms 12.7, download_ms 13.1; packed 111.5 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+gr --threads 8

wall 936 ms (median of 10), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 245.5 | 26% |
| estimate line count (first 64 MiB) | host | 35.7 | 4% |
| CUDA context | setup | 184.8 | 20% |
| copy text to GPU | copy | 56.2 | 6% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 21.8 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 34.4 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 22.0 | 2% |
| step 5: find ranks (serial) | host | 49.0 | 5% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.2 | 2% |
| steps 6-8: kernels | kernel | 33.7 | 4% |
| steps 6-8: copy columns back | copy | 2.2 | 0% |
| dependency lists (counting sort) | host | 21.5 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 11.7 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 28.7 | 3% |
| statistics pass: observe the distinct values | pass | 19.5 | 2% |
| dictionary pass | pass | 13.0 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 28.3 | 3% |
| write pass: write the packed ranks to the file | pass | 52.9 | 6% |
| report, free, unmap, exit | exit | 45.3 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 430.3 |
| copy | 110.9 |
| kernel | 118.7 |
| host | 106.3 |
| pass | 113.7 |
| exit | 45.3 |

GPU write pass (median): upload_ms 0.4, distinct_ms 28.7, kernels_ms 7.9, download_ms 10.6; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+gr+w16 --threads 8

wall 906 ms (median of 10), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 241.9 | 27% |
| estimate line count (first 64 MiB) | host | 35.1 | 4% |
| CUDA context | setup | 181.7 | 20% |
| copy text to GPU | copy | 59.2 | 7% |
| copy custom field names to GPU | copy | 0.0 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 2.6 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 33.9 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 22.8 | 3% |
| step 5: find ranks (serial) | host | 52.9 | 6% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.4 | 2% |
| steps 6-8: kernels | kernel | 33.1 | 4% |
| steps 6-8: copy columns back | copy | 2.1 | 0% |
| dependency lists (counting sort) | host | 19.4 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 11.6 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 28.6 | 3% |
| statistics pass: observe the distinct values | pass | 19.3 | 2% |
| dictionary pass | pass | 12.8 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 27.8 | 3% |
| write pass: write the packed ranks to the file | pass | 52.9 | 6% |
| report, free, unmap, exit | exit | 45.6 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 423.6 |
| copy | 114.1 |
| kernel | 98.2 |
| host | 107.5 |
| pass | 112.9 |
| exit | 45.6 |

GPU write pass (median): upload_ms 0.4, distinct_ms 28.5, kernels_ms 7.4, download_ms 10.6; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+gr+w64 --threads 8

wall 941 ms (median of 10), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 247.2 | 26% |
| estimate line count (first 64 MiB) | host | 35.6 | 4% |
| CUDA context | setup | 188.5 | 20% |
| copy text to GPU | copy | 60.3 | 6% |
| copy custom field names to GPU | copy | 0.0 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 2.9 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 34.7 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 22.4 | 2% |
| step 5: find ranks (serial) | host | 56.3 | 6% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.3 | 2% |
| steps 6-8: kernels | kernel | 33.6 | 4% |
| steps 6-8: copy columns back | copy | 2.4 | 0% |
| dependency lists (counting sort) | host | 19.9 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 11.7 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 28.5 | 3% |
| statistics pass: observe the distinct values | pass | 19.6 | 2% |
| dictionary pass | pass | 13.1 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 27.7 | 3% |
| write pass: write the packed ranks to the file | pass | 53.8 | 6% |
| report, free, unmap, exit | exit | 46.9 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 435.7 |
| copy | 115.1 |
| kernel | 99.6 |
| host | 112.1 |
| pass | 114.1 |
| exit | 46.9 |

GPU write pass (median): upload_ms 0.3, distinct_ms 28.4, kernels_ms 7.2, download_ms 11.0; packed 91.7 MB

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu+gr+w256 --threads 8

wall 941 ms (median of 10), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.7 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 249.0 | 26% |
| estimate line count (first 64 MiB) | host | 35.1 | 4% |
| CUDA context | setup | 183.4 | 19% |
| copy text to GPU | copy | 61.6 | 7% |
| copy custom field names to GPU | copy | 0.0 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 2.8 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 34.6 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 30.8 | 3% |
| step 5: find ranks (serial) | host | 53.5 | 6% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.6 | 2% |
| steps 6-8: kernels | kernel | 32.8 | 3% |
| steps 6-8: copy columns back | copy | 1.9 | 0% |
| dependency lists (counting sort) | host | 19.4 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 11.3 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 27.7 | 3% |
| statistics pass: observe the distinct values | pass | 19.5 | 2% |
| dictionary pass | pass | 13.0 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 27.2 | 3% |
| write pass: write the packed ranks to the file | pass | 52.3 | 6% |
| report, free, unmap, exit | exit | 45.3 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.7 |
| setup | 432.4 |
| copy | 124.2 |
| kernel | 97.9 |
| host | 108.2 |
| pass | 112.0 |
| exit | 45.3 |

GPU write pass (median): upload_ms 0.3, distinct_ms 27.6, kernels_ms 7.2, download_ms 10.8; packed 91.7 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gr --threads 8

wall 1335 ms (median of 10), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 227.6 | 17% |
| estimate line count (first 64 MiB) | host | 35.0 | 3% |
| CUDA context | setup | 184.6 | 14% |
| copy text to GPU | copy | 118.8 | 9% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 40.8 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 74.1 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 45.2 | 3% |
| step 5: find ranks (serial) | host | 136.4 | 10% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 37.3 | 3% |
| steps 6-8: kernels | kernel | 69.0 | 5% |
| steps 6-8: copy columns back | copy | 4.1 | 0% |
| dependency lists (counting sort) | host | 45.9 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 23.8 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 47.7 | 4% |
| statistics pass: observe the distinct values | pass | 15.4 | 1% |
| dictionary pass | pass | 10.3 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 58.3 | 4% |
| write pass: write the packed ranks to the file | pass | 112.8 | 8% |
| report, free, unmap, exit | exit | 48.2 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 412.2 |
| copy | 229.5 |
| kernel | 231.7 |
| host | 217.6 |
| pass | 196.9 |
| exit | 48.2 |

GPU write pass (median): upload_ms 0.3, distinct_ms 47.7, kernels_ms 14.3, download_ms 24.2; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gr+w16 --threads 8

wall 1399 ms (median of 10), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 234.7 | 17% |
| estimate line count (first 64 MiB) | host | 34.9 | 2% |
| CUDA context | setup | 185.7 | 13% |
| copy text to GPU | copy | 130.4 | 9% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 2.6 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 75.5 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 76.9 | 6% |
| step 5: find ranks (serial) | host | 141.5 | 10% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 38.4 | 3% |
| steps 6-8: kernels | kernel | 69.2 | 5% |
| steps 6-8: copy columns back | copy | 4.2 | 0% |
| dependency lists (counting sort) | host | 44.7 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 24.1 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 47.8 | 3% |
| statistics pass: observe the distinct values | pass | 15.6 | 1% |
| dictionary pass | pass | 10.4 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 57.6 | 4% |
| write pass: write the packed ranks to the file | pass | 113.2 | 8% |
| report, free, unmap, exit | exit | 50.3 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 420.3 |
| copy | 274.1 |
| kernel | 195.1 |
| host | 221.3 |
| pass | 196.7 |
| exit | 50.3 |

GPU write pass (median): upload_ms 0.3, distinct_ms 47.8, kernels_ms 14.6, download_ms 23.2; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gr+w64 --threads 8

wall 1345 ms (median of 10), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 245.9 | 18% |
| estimate line count (first 64 MiB) | host | 34.9 | 3% |
| CUDA context | setup | 185.8 | 14% |
| copy text to GPU | copy | 124.6 | 9% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 2.6 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 75.1 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 46.7 | 3% |
| step 5: find ranks (serial) | host | 133.4 | 10% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 39.2 | 3% |
| steps 6-8: kernels | kernel | 69.5 | 5% |
| steps 6-8: copy columns back | copy | 4.2 | 0% |
| dependency lists (counting sort) | host | 44.9 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 24.2 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 49.1 | 4% |
| statistics pass: observe the distinct values | pass | 15.7 | 1% |
| dictionary pass | pass | 10.5 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 61.0 | 5% |
| write pass: write the packed ranks to the file | pass | 115.1 | 9% |
| report, free, unmap, exit | exit | 47.5 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 431.7 |
| copy | 238.8 |
| kernel | 196.2 |
| host | 213.4 |
| pass | 202.4 |
| exit | 47.5 |

GPU write pass (median): upload_ms 0.3, distinct_ms 49.0, kernels_ms 14.6, download_ms 25.3; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gr+w256 --threads 8

wall 1339 ms (median of 10), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 224.3 | 17% |
| estimate line count (first 64 MiB) | host | 35.3 | 3% |
| CUDA context | setup | 179.7 | 13% |
| copy text to GPU | copy | 135.3 | 10% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 3.3 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 76.9 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 52.0 | 4% |
| step 5: find ranks (serial) | host | 137.6 | 10% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 37.7 | 3% |
| steps 6-8: kernels | kernel | 70.7 | 5% |
| steps 6-8: copy columns back | copy | 3.6 | 0% |
| dependency lists (counting sort) | host | 44.7 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 24.1 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 48.4 | 4% |
| statistics pass: observe the distinct values | pass | 15.8 | 1% |
| dictionary pass | pass | 10.5 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 58.9 | 4% |
| write pass: write the packed ranks to the file | pass | 112.9 | 8% |
| report, free, unmap, exit | exit | 46.1 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 404.0 |
| copy | 252.7 |
| kernel | 199.3 |
| host | 217.8 |
| pass | 198.1 |
| exit | 46.1 |

GPU write pass (median): upload_ms 0.3, distinct_ms 48.4, kernels_ms 14.4, download_ms 24.1; packed 207.9 MB

