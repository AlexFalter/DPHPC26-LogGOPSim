| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| llama7b_16_rt | scan-cpu | 1 | 6079 | 0 | 0 | 0 | 3296 | 229 | 548 | 600 | 1384 | 22 |
| llama7b_16_rt | scan-cpu | 4 | 2359 | 0 | 0 | 0 | 911 | 232 | 155 | 166 | 880 | 15 |
| llama7b_16_rt | scan-gpu | 1 | 3534 | 180 | 314 | 79 | 0 | 241 | 578 | 609 | 1408 | 123 |
| llama7b_16_rt | scan-gpu | 4 | 1976 | 159 | 305 | 80 | 0 | 224 | 159 | 159 | 772 | 119 |
| llama7b_16_rt | scan-gpu+gr | 1 | 875 | 164 | 187 | 78 | 0 | 149 | 21 | 15 | 140 | 121 |
| llama7b_16_rt | scan-gpu+gr | 4 | 873 | 162 | 187 | 78 | 0 | 149 | 21 | 15 | 140 | 120 |
| llama7b_16_rt | scan-gpu+gr+t | 1 | 877 | 161 | 191 | 76 | 0 | 148 | 21 | 15 | 140 | 123 |
| llama7b_16_rt | scan-gpu+gr+t | 4 | 923 | 177 | 205 | 77 | 0 | 166 | 21 | 15 | 140 | 122 |
| moe8x8b_64_rt | scan-cpu | 1 | 13146 | 0 | 0 | 0 | 7291 | 447 | 1180 | 1253 | 2940 | 35 |
| moe8x8b_64_rt | scan-cpu | 4 | 5212 | 0 | 0 | 0 | 1997 | 446 | 334 | 335 | 2056 | 44 |
| moe8x8b_64_rt | scan-gpu | 1 | 7051 | 163 | 650 | 179 | 0 | 448 | 1205 | 1272 | 2996 | 138 |
| moe8x8b_64_rt | scan-gpu | 4 | 4081 | 163 | 650 | 179 | 0 | 428 | 331 | 333 | 1868 | 130 |
| moe8x8b_64_rt | scan-gpu+gr | 1 | 1419 | 159 | 411 | 145 | 0 | 288 | 18 | 12 | 268 | 118 |
| moe8x8b_64_rt | scan-gpu+gr | 4 | 1379 | 149 | 403 | 143 | 0 | 278 | 17 | 13 | 265 | 112 |
| moe8x8b_64_rt | scan-gpu+gr+t | 1 | 1444 | 159 | 438 | 143 | 0 | 291 | 17 | 12 | 266 | 118 |
| moe8x8b_64_rt | scan-gpu+gr+t | 4 | 1413 | 154 | 407 | 142 | 0 | 293 | 17 | 12 | 265 | 122 |
| stencil3d-p64-n1e7 | scan-cpu | 1 | 12209 | 0 | 0 | 0 | 5724 | 422 | 1194 | 1518 | 3313 | 38 |
| stencil3d-p64-n1e7 | scan-cpu | 4 | 4408 | 0 | 0 | 0 | 1578 | 419 | 326 | 594 | 1439 | 52 |
| stencil3d-p64-n1e7 | scan-gpu | 1 | 7606 | 164 | 606 | 155 | 0 | 410 | 1221 | 1539 | 3377 | 134 |
| stencil3d-p64-n1e7 | scan-gpu | 4 | 4167 | 159 | 606 | 154 | 0 | 406 | 336 | 592 | 1800 | 115 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 1 | 1169 | 141 | 374 | 109 | 0 | 260 | 2 | 6 | 163 | 113 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 4 | 1199 | 153 | 374 | 108 | 0 | 266 | 2 | 6 | 160 | 129 |
| stencil3d-p64-n1e7 | scan-gpu+gr+t | 1 | 1179 | 147 | 381 | 109 | 0 | 260 | 2 | 6 | 172 | 102 |
| stencil3d-p64-n1e7 | scan-gpu+gr+t | 4 | 1230 | 158 | 406 | 108 | 0 | 267 | 2 | 6 | 160 | 124 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 1

wall 12209 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 46.9 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 286.8 | 2% |
| steps 3-4: record line ends, classify | compute | 1165.3 | 10% |
| step 5: find ranks (serial) | host | 177.5 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 4267.8 | 35% |
| dependency lists (counting sort) | host | 195.3 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1193.7 | 10% |
| dictionary pass | pass | 1518.5 | 12% |
| write pass | pass | 3312.9 | 27% |
| report, free, unmap, exit | exit | 31.8 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.2 |
| setup | 0.0 |
| compute | 5719.9 |
| host | 419.8 |
| pass | 6025.1 |
| exit | 31.8 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 4

wall 4408 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 43.5 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 83.4 | 2% |
| steps 3-4: record line ends, classify | compute | 311.6 | 7% |
| step 5: find ranks (serial) | host | 177.1 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1182.2 | 27% |
| dependency lists (counting sort) | host | 198.1 | 4% |
| statistics pass (+ freeing the scan device) | pass | 326.3 | 7% |
| dictionary pass | pass | 593.8 | 13% |
| write pass | pass | 1438.7 | 33% |
| report, free, unmap, exit | exit | 31.9 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.6 |
| setup | 0.0 |
| compute | 1577.2 |
| host | 418.8 |
| pass | 2358.8 |
| exit | 31.9 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 1

wall 7606 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.7 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 43.3 | 1% |
| estimate line count (first 64 MiB) | host | 36.8 | 0% |
| CUDA context | setup | 120.9 | 2% |
| copy text to GPU | copy | 163.9 | 2% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 23.6 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 107.0 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 164.7 | 2% |
| step 5: find ranks (serial) | host | 175.7 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 46.9 | 1% |
| steps 6-8: kernels | kernel | 24.9 | 0% |
| steps 6-8: copy columns back | copy | 227.1 | 3% |
| dependency lists (counting sort) | host | 191.9 | 3% |
| statistics pass (+ freeing the scan device) | pass | 1220.5 | 16% |
| dictionary pass | pass | 1538.6 | 20% |
| write pass | pass | 3376.9 | 44% |
| report, free, unmap, exit | exit | 130.4 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.7 |
| setup | 164.3 |
| copy | 602.8 |
| kernel | 155.6 |
| host | 404.6 |
| pass | 6136.0 |
| exit | 130.4 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 4

wall 4167 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 42.8 | 1% |
| estimate line count (first 64 MiB) | host | 36.6 | 1% |
| CUDA context | setup | 115.8 | 3% |
| copy text to GPU | copy | 164.3 | 4% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 23.1 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 106.2 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 165.9 | 4% |
| step 5: find ranks (serial) | host | 176.8 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 47.4 | 1% |
| steps 6-8: kernels | kernel | 24.8 | 1% |
| steps 6-8: copy columns back | copy | 226.1 | 5% |
| dependency lists (counting sort) | host | 191.4 | 5% |
| statistics pass (+ freeing the scan device) | pass | 336.0 | 8% |
| dictionary pass | pass | 591.6 | 14% |
| write pass | pass | 1800.2 | 43% |
| report, free, unmap, exit | exit | 118.0 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.9 |
| setup | 158.6 |
| copy | 603.8 |
| kernel | 154.2 |
| host | 405.1 |
| pass | 2727.8 |
| exit | 118.0 |

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 1

wall 1169 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 36.1 | 3% |
| estimate line count (first 64 MiB) | host | 37.4 | 3% |
| CUDA context | setup | 105.0 | 9% |
| copy text to GPU | copy | 164.3 | 14% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 23.2 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 40.9 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 153.0 | 13% |
| step 5: find ranks (serial) | host | 177.7 | 15% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 47.2 | 4% |
| steps 6-8: kernels | kernel | 23.5 | 2% |
| steps 6-8: copy columns back | copy | 5.6 | 0% |
| dependency lists (counting sort) | host | 44.1 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.5 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 21.0 | 2% |
| statistics pass: observe the distinct values | pass | 1.8 | 0% |
| dictionary pass | pass | 6.3 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 92.8 | 8% |
| write pass: write the packed ranks to the file | pass | 69.3 | 6% |
| report, free, unmap, exit | exit | 113.4 | 10% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.9 |
| setup | 141.2 |
| copy | 373.7 |
| kernel | 108.6 |
| host | 259.4 |
| pass | 170.3 |
| exit | 113.4 |

GPU write pass (median): upload_ms 0.0, distinct_ms 21.0, kernels_ms 6.0, download_ms 22.1, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 4

wall 1199 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 37.1 | 3% |
| estimate line count (first 64 MiB) | host | 53.6 | 4% |
| CUDA context | setup | 116.1 | 10% |
| copy text to GPU | copy | 163.7 | 14% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 23.1 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 40.7 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 154.0 | 13% |
| step 5: find ranks (serial) | host | 175.9 | 15% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 47.0 | 4% |
| steps 6-8: kernels | kernel | 23.6 | 2% |
| steps 6-8: copy columns back | copy | 5.6 | 0% |
| dependency lists (counting sort) | host | 42.1 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.5 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 21.0 | 2% |
| statistics pass: observe the distinct values | pass | 1.8 | 0% |
| dictionary pass | pass | 6.3 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 105.6 | 9% |
| write pass: write the packed ranks to the file | pass | 51.8 | 4% |
| report, free, unmap, exit | exit | 106.3 | 9% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.9 |
| setup | 153.2 |
| copy | 374.0 |
| kernel | 108.4 |
| host | 271.7 |
| pass | 165.5 |
| exit | 106.3 |

GPU write pass (median): upload_ms 0.0, distinct_ms 21.0, kernels_ms 6.1, download_ms 34.8, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr+t --threads 1

wall 1179 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 36.2 | 3% |
| estimate line count (first 64 MiB) | host | 37.4 | 3% |
| CUDA context | setup | 110.6 | 9% |
| map the text's pages on the CPU | copy | 16.2 | 1% |
| copy text to GPU | copy | 155.7 | 13% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 23.1 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 40.9 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 153.0 | 13% |
| step 5: find ranks (serial) | host | 177.8 | 15% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 47.3 | 4% |
| steps 6-8: kernels | kernel | 23.6 | 2% |
| steps 6-8: copy columns back | copy | 5.6 | 0% |
| dependency lists (counting sort) | host | 44.8 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.5 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 21.0 | 2% |
| statistics pass: observe the distinct values | pass | 1.8 | 0% |
| dictionary pass | pass | 6.3 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 93.0 | 8% |
| write pass: write the packed ranks to the file | pass | 75.8 | 6% |
| report, free, unmap, exit | exit | 108.9 | 9% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.9 |
| setup | 146.7 |
| copy | 381.4 |
| kernel | 108.5 |
| host | 260.2 |
| pass | 177.0 |
| exit | 108.9 |

GPU write pass (median): upload_ms 0.0, distinct_ms 21.0, kernels_ms 6.1, download_ms 22.0, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr+t --threads 4

wall 1230 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 37.1 | 3% |
| estimate line count (first 64 MiB) | host | 53.6 | 4% |
| CUDA context | setup | 120.8 | 10% |
| map the text's pages on the CPU | copy | 23.9 | 2% |
| copy text to GPU | copy | 174.4 | 14% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 22.5 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 41.1 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 153.8 | 12% |
| step 5: find ranks (serial) | host | 177.9 | 14% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 47.2 | 4% |
| steps 6-8: kernels | kernel | 23.6 | 2% |
| steps 6-8: copy columns back | copy | 5.6 | 0% |
| dependency lists (counting sort) | host | 43.3 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 21.0 | 2% |
| statistics pass: observe the distinct values | pass | 1.8 | 0% |
| dictionary pass | pass | 6.4 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 105.2 | 9% |
| write pass: write the packed ranks to the file | pass | 51.5 | 4% |
| report, free, unmap, exit | exit | 110.1 | 9% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.9 |
| setup | 157.9 |
| copy | 408.5 |
| kernel | 108.1 |
| host | 275.0 |
| pass | 164.8 |
| exit | 110.1 |

GPU write pass (median): upload_ms 0.0, distinct_ms 21.0, kernels_ms 6.1, download_ms 34.3, batches 1.0; packed 111.5 MB

### llama7b_16_rt.goal --read scan-cpu --threads 1

wall 6079 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 43.3 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 141.7 | 2% |
| steps 3-4: record line ends, classify | compute | 624.8 | 10% |
| step 5: find ranks (serial) | host | 84.3 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2529.8 | 42% |
| dependency lists (counting sort) | host | 101.1 | 2% |
| statistics pass (+ freeing the scan device) | pass | 548.3 | 9% |
| dictionary pass | pass | 600.3 | 10% |
| write pass | pass | 1383.7 | 23% |
| report, free, unmap, exit | exit | 19.5 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 0.0 |
| compute | 3296.3 |
| host | 228.8 |
| pass | 2532.3 |
| exit | 19.5 |

### llama7b_16_rt.goal --read scan-cpu --threads 4

wall 2359 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 43.3 | 2% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 44.9 | 2% |
| steps 3-4: record line ends, classify | compute | 167.2 | 7% |
| step 5: find ranks (serial) | host | 86.7 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 699.2 | 30% |
| dependency lists (counting sort) | host | 102.4 | 4% |
| statistics pass (+ freeing the scan device) | pass | 154.6 | 7% |
| dictionary pass | pass | 165.9 | 7% |
| write pass | pass | 879.9 | 37% |
| report, free, unmap, exit | exit | 18.6 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.2 |
| setup | 0.0 |
| compute | 911.4 |
| host | 232.6 |
| pass | 1200.4 |
| exit | 18.6 |

### llama7b_16_rt.goal --read scan-gpu --threads 1

wall 3534 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.8 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 43.7 | 1% |
| estimate line count (first 64 MiB) | host | 53.5 | 2% |
| CUDA context | setup | 135.0 | 4% |
| copy text to GPU | copy | 88.9 | 3% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 10.1 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 51.0 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 81.6 | 2% |
| step 5: find ranks (serial) | host | 84.1 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 23.5 | 1% |
| steps 6-8: kernels | kernel | 18.2 | 1% |
| steps 6-8: copy columns back | copy | 119.7 | 3% |
| dependency lists (counting sort) | host | 103.9 | 3% |
| statistics pass (+ freeing the scan device) | pass | 577.9 | 16% |
| dictionary pass | pass | 609.4 | 17% |
| write pass | pass | 1407.6 | 40% |
| report, free, unmap, exit | exit | 122.0 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.8 |
| setup | 178.6 |
| copy | 313.8 |
| kernel | 79.3 |
| host | 241.7 |
| pass | 2594.9 |
| exit | 122.0 |

### llama7b_16_rt.goal --read scan-gpu --threads 4

wall 1976 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 42.6 | 2% |
| estimate line count (first 64 MiB) | host | 36.6 | 2% |
| CUDA context | setup | 115.7 | 6% |
| copy text to GPU | copy | 81.2 | 4% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 10.2 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 50.9 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 80.8 | 4% |
| step 5: find ranks (serial) | host | 84.1 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 23.4 | 1% |
| steps 6-8: kernels | kernel | 18.2 | 1% |
| steps 6-8: copy columns back | copy | 118.7 | 6% |
| dependency lists (counting sort) | host | 103.1 | 5% |
| statistics pass (+ freeing the scan device) | pass | 158.8 | 8% |
| dictionary pass | pass | 159.1 | 8% |
| write pass | pass | 771.9 | 39% |
| report, free, unmap, exit | exit | 105.3 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.9 |
| setup | 158.3 |
| copy | 304.3 |
| kernel | 79.3 |
| host | 224.0 |
| pass | 1089.7 |
| exit | 105.3 |

### llama7b_16_rt.goal --read scan-gpu+gr --threads 1

wall 875 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 43.1 | 5% |
| estimate line count (first 64 MiB) | host | 36.9 | 4% |
| CUDA context | setup | 120.6 | 14% |
| copy text to GPU | copy | 81.1 | 9% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 10.3 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 19.4 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 75.4 | 9% |
| step 5: find ranks (serial) | host | 85.2 | 10% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 23.8 | 3% |
| steps 6-8: kernels | kernel | 18.2 | 2% |
| steps 6-8: copy columns back | copy | 5.1 | 1% |
| dependency lists (counting sort) | host | 26.9 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 1.8 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 29.9 | 3% |
| statistics pass: observe the distinct values | pass | 20.9 | 2% |
| dictionary pass | pass | 15.4 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 67.4 | 8% |
| write pass: write the packed ranks to the file | pass | 72.7 | 8% |
| report, free, unmap, exit | exit | 119.1 | 14% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.0 |
| setup | 163.7 |
| copy | 187.3 |
| kernel | 77.8 |
| host | 149.0 |
| pass | 176.4 |
| exit | 119.1 |

GPU write pass (median): upload_ms 0.0, distinct_ms 29.9, kernels_ms 2.7, download_ms 18.0, batches 1.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr --threads 4

wall 873 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 43.1 | 5% |
| estimate line count (first 64 MiB) | host | 36.7 | 4% |
| CUDA context | setup | 118.6 | 14% |
| copy text to GPU | copy | 81.0 | 9% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 10.8 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 19.6 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 75.7 | 9% |
| step 5: find ranks (serial) | host | 85.3 | 10% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 23.5 | 3% |
| steps 6-8: kernels | kernel | 18.2 | 2% |
| steps 6-8: copy columns back | copy | 5.1 | 1% |
| dependency lists (counting sort) | host | 26.8 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 1.8 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 29.7 | 3% |
| statistics pass: observe the distinct values | pass | 21.0 | 2% |
| dictionary pass | pass | 15.4 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 67.4 | 8% |
| write pass: write the packed ranks to the file | pass | 72.7 | 8% |
| report, free, unmap, exit | exit | 112.2 | 13% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.1 |
| setup | 161.7 |
| copy | 187.2 |
| kernel | 78.3 |
| host | 148.9 |
| pass | 176.5 |
| exit | 112.2 |

GPU write pass (median): upload_ms 0.0, distinct_ms 29.6, kernels_ms 2.7, download_ms 18.1, batches 1.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr+t --threads 1

wall 877 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 42.3 | 5% |
| estimate line count (first 64 MiB) | host | 36.3 | 4% |
| CUDA context | setup | 118.7 | 14% |
| map the text's pages on the CPU | copy | 7.9 | 1% |
| copy text to GPU | copy | 77.4 | 9% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 9.0 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 19.4 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 75.8 | 9% |
| step 5: find ranks (serial) | host | 85.1 | 10% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 23.4 | 3% |
| steps 6-8: kernels | kernel | 18.2 | 2% |
| steps 6-8: copy columns back | copy | 5.1 | 1% |
| dependency lists (counting sort) | host | 26.7 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 1.7 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 29.6 | 3% |
| statistics pass: observe the distinct values | pass | 21.0 | 2% |
| dictionary pass | pass | 15.4 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 67.2 | 8% |
| write pass: write the packed ranks to the file | pass | 72.5 | 8% |
| report, free, unmap, exit | exit | 120.2 | 14% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.3 |
| setup | 161.0 |
| copy | 191.5 |
| kernel | 76.2 |
| host | 148.2 |
| pass | 176.2 |
| exit | 120.2 |

GPU write pass (median): upload_ms 0.0, distinct_ms 29.6, kernels_ms 2.7, download_ms 17.9, batches 1.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr+t --threads 4

wall 923 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 43.5 | 5% |
| estimate line count (first 64 MiB) | host | 53.5 | 6% |
| CUDA context | setup | 133.7 | 14% |
| map the text's pages on the CPU | copy | 11.4 | 1% |
| copy text to GPU | copy | 84.4 | 9% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 9.1 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 19.4 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 76.6 | 8% |
| step 5: find ranks (serial) | host | 85.5 | 9% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 23.4 | 3% |
| steps 6-8: kernels | kernel | 18.2 | 2% |
| steps 6-8: copy columns back | copy | 5.1 | 1% |
| dependency lists (counting sort) | host | 26.5 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 1.8 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 29.8 | 3% |
| statistics pass: observe the distinct values | pass | 20.9 | 2% |
| dictionary pass | pass | 15.4 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 67.5 | 7% |
| write pass: write the packed ranks to the file | pass | 72.7 | 8% |
| report, free, unmap, exit | exit | 117.7 | 13% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.0 |
| setup | 177.2 |
| copy | 203.0 |
| kernel | 76.5 |
| host | 165.6 |
| pass | 176.5 |
| exit | 117.7 |

GPU write pass (median): upload_ms 0.0, distinct_ms 29.8, kernels_ms 2.7, download_ms 18.2, batches 1.0; packed 91.7 MB

### moe8x8b_64_rt.goal --read scan-cpu --threads 1

wall 13146 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 45.9 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 306.7 | 2% |
| steps 3-4: record line ends, classify | compute | 1342.2 | 10% |
| step 5: find ranks (serial) | host | 188.6 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 5642.9 | 43% |
| dependency lists (counting sort) | host | 212.6 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1180.3 | 9% |
| dictionary pass | pass | 1252.7 | 10% |
| write pass | pass | 2940.4 | 22% |
| report, free, unmap, exit | exit | 35.3 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.1 |
| setup | 0.0 |
| compute | 7291.9 |
| host | 447.2 |
| pass | 5373.4 |
| exit | 35.3 |

### moe8x8b_64_rt.goal --read scan-cpu --threads 4

wall 5212 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 43.3 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 88.6 | 2% |
| steps 3-4: record line ends, classify | compute | 358.5 | 7% |
| step 5: find ranks (serial) | host | 191.0 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1550.6 | 30% |
| dependency lists (counting sort) | host | 212.0 | 4% |
| statistics pass (+ freeing the scan device) | pass | 333.6 | 6% |
| dictionary pass | pass | 335.2 | 6% |
| write pass | pass | 2055.9 | 39% |
| report, free, unmap, exit | exit | 38.7 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 0.0 |
| compute | 1997.7 |
| host | 446.4 |
| pass | 2724.7 |
| exit | 38.7 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 1

wall 7051 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 43.5 | 1% |
| estimate line count (first 64 MiB) | host | 53.5 | 1% |
| CUDA context | setup | 121.1 | 2% |
| copy text to GPU | copy | 174.0 | 2% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 25.4 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 116.0 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 175.2 | 2% |
| step 5: find ranks (serial) | host | 188.1 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 49.9 | 1% |
| steps 6-8: kernels | kernel | 36.8 | 1% |
| steps 6-8: copy columns back | copy | 245.9 | 3% |
| dependency lists (counting sort) | host | 206.8 | 3% |
| statistics pass (+ freeing the scan device) | pass | 1205.3 | 17% |
| dictionary pass | pass | 1271.7 | 18% |
| write pass | pass | 2996.2 | 42% |
| report, free, unmap, exit | exit | 135.6 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.0 |
| setup | 164.5 |
| copy | 645.2 |
| kernel | 178.1 |
| host | 448.6 |
| pass | 5473.2 |
| exit | 135.6 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 4

wall 4081 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.8 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 42.6 | 1% |
| estimate line count (first 64 MiB) | host | 36.0 | 1% |
| CUDA context | setup | 120.4 | 3% |
| copy text to GPU | copy | 175.1 | 4% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 26.4 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 114.8 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 178.1 | 4% |
| step 5: find ranks (serial) | host | 186.1 | 5% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 50.1 | 1% |
| steps 6-8: kernels | kernel | 37.4 | 1% |
| steps 6-8: copy columns back | copy | 249.0 | 6% |
| dependency lists (counting sort) | host | 205.7 | 5% |
| statistics pass (+ freeing the scan device) | pass | 331.0 | 8% |
| dictionary pass | pass | 332.7 | 8% |
| write pass | pass | 1868.5 | 46% |
| report, free, unmap, exit | exit | 126.0 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.8 |
| setup | 162.9 |
| copy | 652.5 |
| kernel | 178.6 |
| host | 428.1 |
| pass | 2532.1 |
| exit | 126.0 |

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 1

wall 1419 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 36.8 | 3% |
| estimate line count (first 64 MiB) | host | 53.5 | 4% |
| CUDA context | setup | 121.8 | 9% |
| copy text to GPU | copy | 191.3 | 13% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 26.2 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 45.5 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 162.3 | 11% |
| step 5: find ranks (serial) | host | 187.6 | 13% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 50.3 | 4% |
| steps 6-8: kernels | kernel | 36.2 | 3% |
| steps 6-8: copy columns back | copy | 5.6 | 0% |
| dependency lists (counting sort) | host | 48.0 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.7 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 37.5 | 3% |
| statistics pass: observe the distinct values | pass | 17.5 | 1% |
| dictionary pass | pass | 12.4 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 149.4 | 11% |
| write pass: write the packed ranks to the file | pass | 117.3 | 8% |
| report, free, unmap, exit | exit | 111.1 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.9 |
| setup | 158.6 |
| copy | 413.4 |
| kernel | 145.4 |
| host | 289.3 |
| pass | 296.7 |
| exit | 111.1 |

GPU write pass (median): upload_ms 0.0, distinct_ms 37.5, kernels_ms 5.3, download_ms 41.8, batches 1.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 4

wall 1379 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 36.4 | 3% |
| estimate line count (first 64 MiB) | host | 37.5 | 3% |
| CUDA context | setup | 112.1 | 8% |
| copy text to GPU | copy | 178.4 | 13% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 25.0 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 45.4 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 164.8 | 12% |
| step 5: find ranks (serial) | host | 188.2 | 14% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 50.2 | 4% |
| steps 6-8: kernels | kernel | 36.2 | 3% |
| steps 6-8: copy columns back | copy | 5.6 | 0% |
| dependency lists (counting sort) | host | 51.4 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.7 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 35.8 | 3% |
| statistics pass: observe the distinct values | pass | 16.8 | 1% |
| dictionary pass | pass | 12.5 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 147.3 | 11% |
| write pass: write the packed ranks to the file | pass | 118.2 | 9% |
| report, free, unmap, exit | exit | 119.1 | 9% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.9 |
| setup | 148.6 |
| copy | 402.8 |
| kernel | 142.5 |
| host | 277.3 |
| pass | 294.8 |
| exit | 119.1 |

GPU write pass (median): upload_ms 0.0, distinct_ms 35.8, kernels_ms 5.3, download_ms 41.6, batches 1.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr+t --threads 1

wall 1444 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 37.0 | 3% |
| estimate line count (first 64 MiB) | host | 53.5 | 4% |
| CUDA context | setup | 121.6 | 8% |
| map the text's pages on the CPU | copy | 25.4 | 2% |
| copy text to GPU | copy | 186.4 | 13% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 27.0 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 44.9 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 165.9 | 11% |
| step 5: find ranks (serial) | host | 187.2 | 13% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 50.3 | 3% |
| steps 6-8: kernels | kernel | 36.2 | 3% |
| steps 6-8: copy columns back | copy | 5.6 | 0% |
| dependency lists (counting sort) | host | 51.0 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.7 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 35.5 | 2% |
| statistics pass: observe the distinct values | pass | 16.9 | 1% |
| dictionary pass | pass | 12.4 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 146.8 | 10% |
| write pass: write the packed ranks to the file | pass | 118.0 | 8% |
| report, free, unmap, exit | exit | 113.2 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.0 |
| setup | 158.6 |
| copy | 437.4 |
| kernel | 143.7 |
| host | 291.9 |
| pass | 294.1 |
| exit | 113.2 |

GPU write pass (median): upload_ms 0.0, distinct_ms 35.5, kernels_ms 5.3, download_ms 41.7, batches 1.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr+t --threads 4

wall 1413 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 37.0 | 3% |
| estimate line count (first 64 MiB) | host | 53.5 | 4% |
| CUDA context | setup | 117.4 | 8% |
| map the text's pages on the CPU | copy | 17.3 | 1% |
| copy text to GPU | copy | 166.7 | 12% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 25.1 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 45.5 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 163.6 | 12% |
| step 5: find ranks (serial) | host | 188.5 | 13% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 50.3 | 4% |
| steps 6-8: kernels | kernel | 36.2 | 3% |
| steps 6-8: copy columns back | copy | 5.6 | 0% |
| dependency lists (counting sort) | host | 51.1 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.7 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 35.6 | 3% |
| statistics pass: observe the distinct values | pass | 17.4 | 1% |
| dictionary pass | pass | 12.5 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 146.7 | 10% |
| write pass: write the packed ranks to the file | pass | 118.2 | 8% |
| report, free, unmap, exit | exit | 112.9 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.9 |
| setup | 154.4 |
| copy | 407.3 |
| kernel | 142.5 |
| host | 293.3 |
| pass | 294.8 |
| exit | 112.9 |

GPU write pass (median): upload_ms 0.0, distinct_ms 35.6, kernels_ms 5.3, download_ms 41.8, batches 1.0; packed 207.9 MB

