| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| llama7b_16_rt | scan-cpu | 1 | 3274 | 0 | 0 | 0 | 2074 | 140 | 224 | 277 | 527 | 32 |
| llama7b_16_rt | scan-cpu | 20 | 519 | 0 | 0 | 0 | 229 | 147 | 22 | 21 | 76 | 24 |
| llama7b_16_rt | scan-gpu | 1 | 2850 | 250 | 1230 | 66 | 0 | 129 | 226 | 273 | 524 | 152 |
| llama7b_16_rt | scan-gpu | 20 | 1958 | 251 | 1233 | 67 | 0 | 134 | 29 | 21 | 77 | 146 |
| llama7b_16_rt | scan-gpu+gr | 1 | 1901 | 252 | 1230 | 79 | 0 | 112 | 8 | 7 | 77 | 136 |
| llama7b_16_rt | scan-gpu+gr | 20 | 1891 | 252 | 1216 | 78 | 0 | 111 | 8 | 7 | 77 | 141 |
| moe8x8b_64_rt | scan-cpu | 1 | 6996 | 0 | 0 | 0 | 4553 | 261 | 478 | 564 | 1097 | 43 |
| moe8x8b_64_rt | scan-cpu | 20 | 987 | 0 | 0 | 0 | 443 | 264 | 44 | 38 | 156 | 43 |
| moe8x8b_64_rt | scan-gpu | 1 | 5902 | 251 | 2949 | 142 | 0 | 244 | 507 | 570 | 1099 | 140 |
| moe8x8b_64_rt | scan-gpu | 20 | 4033 | 246 | 2984 | 138 | 0 | 250 | 55 | 38 | 150 | 172 |
| moe8x8b_64_rt | scan-gpu+gr | 1 | 3851 | 252 | 2923 | 159 | 0 | 222 | 7 | 6 | 139 | 143 |
| moe8x8b_64_rt | scan-gpu+gr | 20 | 3866 | 249 | 2920 | 157 | 0 | 221 | 7 | 7 | 139 | 165 |
| stencil3d-p64-n1e7 | scan-cpu | 1 | 6398 | 0 | 0 | 0 | 3509 | 255 | 495 | 730 | 1368 | 42 |
| stencil3d-p64-n1e7 | scan-cpu | 20 | 1101 | 0 | 0 | 0 | 374 | 267 | 46 | 231 | 151 | 33 |
| stencil3d-p64-n1e7 | scan-gpu | 1 | 6131 | 249 | 2743 | 126 | 0 | 239 | 499 | 718 | 1381 | 175 |
| stencil3d-p64-n1e7 | scan-gpu | 20 | 3876 | 247 | 2681 | 124 | 0 | 242 | 56 | 222 | 149 | 155 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 1 | 3540 | 250 | 2730 | 134 | 0 | 206 | 1 | 4 | 70 | 145 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 20 | 3537 | 253 | 2716 | 134 | 0 | 205 | 1 | 3 | 71 | 153 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 1

wall 6398 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 32.5 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 67.6 | 1% |
| steps 3-4: record line ends, classify | compute | 505.4 | 8% |
| step 5: find ranks (serial) | host | 104.3 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2929.7 | 46% |
| dependency lists (counting sort) | host | 119.4 | 2% |
| statistics pass (+ freeing the scan device) | pass | 494.7 | 8% |
| dictionary pass | pass | 729.5 | 11% |
| write pass | pass | 1367.5 | 21% |
| report, free, unmap, exit | exit | 36.8 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 0.0 |
| compute | 3502.7 |
| host | 256.2 |
| pass | 2591.7 |
| exit | 36.8 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 20

wall 1101 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.3 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 32.7 | 3% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 9.7 | 1% |
| steps 3-4: record line ends, classify | compute | 54.1 | 5% |
| step 5: find ranks (serial) | host | 104.7 | 10% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 310.5 | 28% |
| dependency lists (counting sort) | host | 125.3 | 11% |
| statistics pass (+ freeing the scan device) | pass | 46.0 | 4% |
| dictionary pass | pass | 230.9 | 21% |
| write pass | pass | 150.8 | 14% |
| report, free, unmap, exit | exit | 39.6 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.9 |
| setup | 0.0 |
| compute | 374.2 |
| host | 263.1 |
| pass | 427.7 |
| exit | 39.6 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 1

wall 6131 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 85.1 | 1% |
| estimate line count (first 64 MiB) | host | 20.0 | 0% |
| CUDA context | setup | 165.5 | 3% |
| copy text to GPU | copy | 2641.8 | 43% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 7.8 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 73.0 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 10.0 | 0% |
| step 5: find ranks (serial) | host | 103.5 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.1 | 0% |
| steps 6-8: kernels | kernel | 45.1 | 1% |
| steps 6-8: copy columns back | copy | 80.0 | 1% |
| dependency lists (counting sort) | host | 116.5 | 2% |
| statistics pass (+ freeing the scan device) | pass | 499.5 | 8% |
| dictionary pass | pass | 718.1 | 12% |
| write pass | pass | 1380.8 | 23% |
| report, free, unmap, exit | exit | 160.4 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 250.5 |
| copy | 2749.2 |
| kernel | 125.8 |
| host | 240.3 |
| pass | 2598.4 |
| exit | 160.4 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 20

wall 3876 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 84.5 | 2% |
| estimate line count (first 64 MiB) | host | 20.0 | 1% |
| CUDA context | setup | 162.8 | 4% |
| copy text to GPU | copy | 2579.6 | 67% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 7.7 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 71.1 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 10.0 | 0% |
| step 5: find ranks (serial) | host | 108.3 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 16.9 | 0% |
| steps 6-8: kernels | kernel | 44.8 | 1% |
| steps 6-8: copy columns back | copy | 77.8 | 2% |
| dependency lists (counting sort) | host | 115.5 | 3% |
| statistics pass (+ freeing the scan device) | pass | 55.9 | 1% |
| dictionary pass | pass | 221.5 | 6% |
| write pass | pass | 148.7 | 4% |
| report, free, unmap, exit | exit | 163.6 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.6 |
| setup | 247.2 |
| copy | 2684.4 |
| kernel | 123.5 |
| host | 244.3 |
| pass | 426.1 |
| exit | 163.6 |

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 1

wall 3540 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 84.2 | 2% |
| estimate line count (first 64 MiB) | host | 20.1 | 1% |
| CUDA context | setup | 166.1 | 5% |
| copy text to GPU | copy | 2640.8 | 75% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 7.8 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 25.8 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 50.4 | 1% |
| step 5: find ranks (serial) | host | 107.0 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 16.9 | 0% |
| steps 6-8: kernels | kernel | 44.5 | 1% |
| steps 6-8: copy columns back | copy | 4.5 | 0% |
| dependency lists (counting sort) | host | 79.4 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 14.7 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 54.3 | 2% |
| statistics pass: observe the distinct values | pass | 0.7 | 0% |
| dictionary pass | pass | 3.5 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 44.1 | 1% |
| write pass: write the packed ranks to the file | pass | 26.0 | 1% |
| report, free, unmap, exit | exit | 130.9 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 250.3 |
| copy | 2727.5 |
| kernel | 132.4 |
| host | 206.8 |
| pass | 74.3 |
| exit | 130.9 |

GPU write pass (median): upload_ms 0.0, distinct_ms 54.3, kernels_ms 11.8, download_ms 1.9; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 20

wall 3537 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 84.5 | 2% |
| estimate line count (first 64 MiB) | host | 20.1 | 1% |
| CUDA context | setup | 168.1 | 5% |
| copy text to GPU | copy | 2622.5 | 74% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 7.9 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 26.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 55.9 | 2% |
| step 5: find ranks (serial) | host | 105.0 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.1 | 1% |
| steps 6-8: kernels | kernel | 44.9 | 1% |
| steps 6-8: copy columns back | copy | 4.5 | 0% |
| dependency lists (counting sort) | host | 80.2 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 15.2 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 54.9 | 2% |
| statistics pass: observe the distinct values | pass | 0.7 | 0% |
| dictionary pass | pass | 3.5 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 45.2 | 1% |
| write pass: write the packed ranks to the file | pass | 25.6 | 1% |
| report, free, unmap, exit | exit | 147.8 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 252.6 |
| copy | 2716.4 |
| kernel | 134.1 |
| host | 205.5 |
| pass | 75.0 |
| exit | 147.8 |

GPU write pass (median): upload_ms 0.0, distinct_ms 54.9, kernels_ms 12.4, download_ms 1.9; packed 111.5 MB

### llama7b_16_rt.goal --read scan-cpu --threads 1

wall 3274 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 32.0 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 33.1 | 1% |
| steps 3-4: record line ends, classify | compute | 271.7 | 8% |
| step 5: find ranks (serial) | host | 51.2 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1771.3 | 54% |
| dependency lists (counting sort) | host | 56.5 | 2% |
| statistics pass (+ freeing the scan device) | pass | 223.9 | 7% |
| dictionary pass | pass | 276.6 | 8% |
| write pass | pass | 527.3 | 16% |
| report, free, unmap, exit | exit | 19.6 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 0.0 |
| compute | 2076.1 |
| host | 139.8 |
| pass | 1027.8 |
| exit | 19.6 |

### llama7b_16_rt.goal --read scan-cpu --threads 20

wall 519 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.3 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 32.1 | 6% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 5.4 | 1% |
| steps 3-4: record line ends, classify | compute | 29.8 | 6% |
| step 5: find ranks (serial) | host | 54.8 | 11% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 194.0 | 37% |
| dependency lists (counting sort) | host | 60.0 | 12% |
| statistics pass (+ freeing the scan device) | pass | 21.9 | 4% |
| dictionary pass | pass | 21.0 | 4% |
| write pass | pass | 76.1 | 15% |
| report, free, unmap, exit | exit | 22.1 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 0.0 |
| compute | 229.2 |
| host | 147.2 |
| pass | 119.0 |
| exit | 22.1 |

### llama7b_16_rt.goal --read scan-gpu --threads 1

wall 2850 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 84.1 | 3% |
| estimate line count (first 64 MiB) | host | 20.0 | 1% |
| CUDA context | setup | 166.4 | 6% |
| copy text to GPU | copy | 1174.8 | 41% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 4.0 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 34.5 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 4.9 | 0% |
| step 5: find ranks (serial) | host | 53.8 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 9.1 | 0% |
| steps 6-8: kernels | kernel | 26.6 | 1% |
| steps 6-8: copy columns back | copy | 40.2 | 1% |
| dependency lists (counting sort) | host | 55.6 | 2% |
| statistics pass (+ freeing the scan device) | pass | 225.5 | 8% |
| dictionary pass | pass | 273.3 | 10% |
| write pass | pass | 524.3 | 18% |
| report, free, unmap, exit | exit | 149.0 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 250.5 |
| copy | 1229.2 |
| kernel | 65.1 |
| host | 129.5 |
| pass | 1023.2 |
| exit | 149.0 |

### llama7b_16_rt.goal --read scan-gpu --threads 20

wall 1958 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.3 | 0% |
| create scan device, map input | setup | 84.5 | 4% |
| estimate line count (first 64 MiB) | host | 20.0 | 1% |
| CUDA context | setup | 166.8 | 9% |
| copy text to GPU | copy | 1177.1 | 60% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 4.0 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 36.0 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 5.1 | 0% |
| step 5: find ranks (serial) | host | 54.7 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 9.2 | 0% |
| steps 6-8: kernels | kernel | 27.2 | 1% |
| steps 6-8: copy columns back | copy | 40.7 | 2% |
| dependency lists (counting sort) | host | 58.9 | 3% |
| statistics pass (+ freeing the scan device) | pass | 28.7 | 1% |
| dictionary pass | pass | 20.6 | 1% |
| write pass | pass | 77.0 | 4% |
| report, free, unmap, exit | exit | 145.2 | 7% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 251.3 |
| copy | 1232.3 |
| kernel | 67.2 |
| host | 134.0 |
| pass | 126.3 |
| exit | 145.2 |

### llama7b_16_rt.goal --read scan-gpu+gr --threads 1

wall 1901 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 85.1 | 4% |
| estimate line count (first 64 MiB) | host | 20.0 | 1% |
| CUDA context | setup | 167.7 | 9% |
| copy text to GPU | copy | 1181.1 | 62% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 4.0 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 12.8 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 27.6 | 1% |
| step 5: find ranks (serial) | host | 51.6 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 9.4 | 0% |
| steps 6-8: kernels | kernel | 27.1 | 1% |
| steps 6-8: copy columns back | copy | 2.5 | 0% |
| dependency lists (counting sort) | host | 40.4 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 8.1 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 34.6 | 2% |
| statistics pass: observe the distinct values | pass | 8.2 | 0% |
| dictionary pass | pass | 7.0 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 32.0 | 2% |
| write pass: write the packed ranks to the file | pass | 45.0 | 2% |
| report, free, unmap, exit | exit | 139.5 | 7% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.6 |
| setup | 252.8 |
| copy | 1228.9 |
| kernel | 78.5 |
| host | 112.1 |
| pass | 92.3 |
| exit | 139.5 |

GPU write pass (median): upload_ms 0.0, distinct_ms 34.6, kernels_ms 8.8, download_ms 1.5; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr --threads 20

wall 1891 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 84.3 | 4% |
| estimate line count (first 64 MiB) | host | 20.0 | 1% |
| CUDA context | setup | 168.2 | 9% |
| copy text to GPU | copy | 1166.6 | 62% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 4.1 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 12.7 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 28.6 | 2% |
| step 5: find ranks (serial) | host | 51.0 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 9.3 | 0% |
| steps 6-8: kernels | kernel | 27.1 | 1% |
| steps 6-8: copy columns back | copy | 2.5 | 0% |
| dependency lists (counting sort) | host | 39.3 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 7.7 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 34.1 | 2% |
| statistics pass: observe the distinct values | pass | 8.2 | 0% |
| dictionary pass | pass | 7.2 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 31.8 | 2% |
| write pass: write the packed ranks to the file | pass | 45.5 | 2% |
| report, free, unmap, exit | exit | 140.6 | 7% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.6 |
| setup | 252.5 |
| copy | 1214.9 |
| kernel | 78.1 |
| host | 110.5 |
| pass | 92.7 |
| exit | 140.6 |

GPU write pass (median): upload_ms 0.0, distinct_ms 34.1, kernels_ms 8.9, download_ms 1.5; packed 91.7 MB

### moe8x8b_64_rt.goal --read scan-cpu --threads 1

wall 6996 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 32.1 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 73.2 | 1% |
| steps 3-4: record line ends, classify | compute | 572.2 | 8% |
| step 5: find ranks (serial) | host | 112.2 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 3909.8 | 56% |
| dependency lists (counting sort) | host | 114.9 | 2% |
| statistics pass (+ freeing the scan device) | pass | 478.3 | 7% |
| dictionary pass | pass | 564.1 | 8% |
| write pass | pass | 1097.2 | 16% |
| report, free, unmap, exit | exit | 34.6 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 0.0 |
| compute | 4555.3 |
| host | 259.2 |
| pass | 2139.6 |
| exit | 34.6 |

### moe8x8b_64_rt.goal --read scan-cpu --threads 20

wall 987 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 31.9 | 3% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 10.4 | 1% |
| steps 3-4: record line ends, classify | compute | 57.5 | 6% |
| step 5: find ranks (serial) | host | 111.3 | 11% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 374.2 | 38% |
| dependency lists (counting sort) | host | 118.1 | 12% |
| statistics pass (+ freeing the scan device) | pass | 43.5 | 4% |
| dictionary pass | pass | 38.2 | 4% |
| write pass | pass | 155.5 | 16% |
| report, free, unmap, exit | exit | 46.9 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 0.0 |
| compute | 442.0 |
| host | 261.7 |
| pass | 237.2 |
| exit | 46.9 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 1

wall 5902 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 84.8 | 1% |
| estimate line count (first 64 MiB) | host | 20.0 | 0% |
| CUDA context | setup | 166.4 | 3% |
| copy text to GPU | copy | 2844.2 | 48% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.6 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 76.8 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 10.6 | 0% |
| step 5: find ranks (serial) | host | 111.9 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.7 | 0% |
| steps 6-8: kernels | kernel | 57.3 | 1% |
| steps 6-8: copy columns back | copy | 82.4 | 1% |
| dependency lists (counting sort) | host | 113.0 | 2% |
| statistics pass (+ freeing the scan device) | pass | 507.0 | 9% |
| dictionary pass | pass | 570.5 | 10% |
| write pass | pass | 1098.7 | 19% |
| report, free, unmap, exit | exit | 157.7 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 251.2 |
| copy | 2955.1 |
| kernel | 142.8 |
| host | 245.2 |
| pass | 2176.2 |
| exit | 157.7 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 20

wall 4033 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.7 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 81.7 | 2% |
| estimate line count (first 64 MiB) | host | 20.0 | 0% |
| CUDA context | setup | 162.3 | 4% |
| copy text to GPU | copy | 2872.1 | 71% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.4 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 73.2 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 10.6 | 0% |
| step 5: find ranks (serial) | host | 114.9 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.7 | 0% |
| steps 6-8: kernels | kernel | 57.4 | 1% |
| steps 6-8: copy columns back | copy | 76.7 | 2% |
| dependency lists (counting sort) | host | 114.4 | 3% |
| statistics pass (+ freeing the scan device) | pass | 55.0 | 1% |
| dictionary pass | pass | 38.0 | 1% |
| write pass | pass | 150.1 | 4% |
| report, free, unmap, exit | exit | 167.5 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.7 |
| setup | 243.9 |
| copy | 2977.3 |
| kernel | 139.0 |
| host | 249.8 |
| pass | 243.1 |
| exit | 167.5 |

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 1

wall 3851 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 84.7 | 2% |
| estimate line count (first 64 MiB) | host | 20.0 | 1% |
| CUDA context | setup | 165.6 | 4% |
| copy text to GPU | copy | 2828.9 | 73% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 27.6 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 57.1 | 1% |
| step 5: find ranks (serial) | host | 111.1 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.7 | 0% |
| steps 6-8: kernels | kernel | 57.7 | 1% |
| steps 6-8: copy columns back | copy | 4.6 | 0% |
| dependency lists (counting sort) | host | 89.8 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 15.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 65.0 | 2% |
| statistics pass: observe the distinct values | pass | 6.6 | 0% |
| dictionary pass | pass | 5.7 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 68.0 | 2% |
| write pass: write the packed ranks to the file | pass | 70.9 | 2% |
| report, free, unmap, exit | exit | 145.5 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 250.4 |
| copy | 2924.0 |
| kernel | 158.8 |
| host | 221.2 |
| pass | 151.3 |
| exit | 145.5 |

GPU write pass (median): upload_ms 0.0, distinct_ms 65.0, kernels_ms 18.5, download_ms 3.5; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 20

wall 3866 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 82.5 | 2% |
| estimate line count (first 64 MiB) | host | 20.0 | 1% |
| CUDA context | setup | 168.4 | 4% |
| copy text to GPU | copy | 2831.8 | 73% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 27.8 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 60.4 | 2% |
| step 5: find ranks (serial) | host | 109.8 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.8 | 0% |
| steps 6-8: kernels | kernel | 57.4 | 1% |
| steps 6-8: copy columns back | copy | 4.5 | 0% |
| dependency lists (counting sort) | host | 90.6 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 16.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 63.7 | 2% |
| statistics pass: observe the distinct values | pass | 6.6 | 0% |
| dictionary pass | pass | 7.2 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 67.5 | 2% |
| write pass: write the packed ranks to the file | pass | 71.3 | 2% |
| report, free, unmap, exit | exit | 138.1 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.2 |
| setup | 250.9 |
| copy | 2931.4 |
| kernel | 157.4 |
| host | 220.6 |
| pass | 152.7 |
| exit | 138.1 |

GPU write pass (median): upload_ms 0.0, distinct_ms 63.7, kernels_ms 18.1, download_ms 3.5; packed 207.9 MB

