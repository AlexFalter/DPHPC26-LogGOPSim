| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| llama7b_16_rt | scan-cpu | 1 | 6322 | 0 | 0 | 0 | 3441 | 228 | 557 | 605 | 1447 | 44 |
| llama7b_16_rt | scan-cpu | 4 | 2437 | 0 | 0 | 0 | 914 | 230 | 156 | 165 | 946 | 25 |
| llama7b_16_rt | scan-gpu | 1 | 3553 | 170 | 319 | 81 | 0 | 236 | 571 | 594 | 1457 | 125 |
| llama7b_16_rt | scan-gpu | 4 | 1999 | 157 | 305 | 79 | 0 | 218 | 158 | 160 | 803 | 120 |
| llama7b_16_rt | scan-gpu+gr | 1 | 872 | 162 | 192 | 78 | 0 | 142 | 21 | 14 | 143 | 120 |
| llama7b_16_rt | scan-gpu+gr | 4 | 883 | 170 | 192 | 78 | 0 | 141 | 21 | 14 | 141 | 126 |
| moe8x8b_64_rt | scan-cpu | 1 | 13630 | 0 | 0 | 0 | 7495 | 439 | 1231 | 1281 | 3167 | 17 |
| moe8x8b_64_rt | scan-cpu | 4 | 4942 | 0 | 0 | 0 | 2005 | 444 | 337 | 331 | 1750 | 75 |
| moe8x8b_64_rt | scan-gpu | 1 | 7391 | 162 | 663 | 179 | 0 | 442 | 1232 | 1319 | 3242 | 153 |
| moe8x8b_64_rt | scan-gpu | 4 | 3917 | 164 | 661 | 180 | 0 | 428 | 335 | 332 | 1688 | 129 |
| moe8x8b_64_rt | scan-gpu+gr | 1 | 1363 | 139 | 403 | 144 | 0 | 264 | 17 | 12 | 265 | 118 |
| moe8x8b_64_rt | scan-gpu+gr | 4 | 1361 | 140 | 406 | 144 | 0 | 262 | 17 | 11 | 264 | 117 |
| stencil3d-p64-n1e7 | scan-cpu | 1 | 12462 | 0 | 0 | 0 | 5886 | 409 | 1219 | 1571 | 3412 | -35 |
| stencil3d-p64-n1e7 | scan-cpu | 4 | 4571 | 0 | 0 | 0 | 1584 | 423 | 332 | 635 | 1559 | 37 |
| stencil3d-p64-n1e7 | scan-gpu | 1 | 7923 | 164 | 617 | 156 | 0 | 405 | 1270 | 1654 | 3511 | 146 |
| stencil3d-p64-n1e7 | scan-gpu | 4 | 4475 | 164 | 611 | 156 | 0 | 393 | 338 | 643 | 2069 | 101 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 1 | 1131 | 140 | 377 | 108 | 0 | 246 | 2 | 7 | 145 | 107 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 4 | 1183 | 154 | 381 | 109 | 0 | 254 | 2 | 7 | 146 | 131 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 1

wall 12462 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 43.5 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 279.5 | 2% |
| steps 3-4: record line ends, classify | compute | 1217.5 | 10% |
| step 5: find ranks (serial) | host | 166.0 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 4389.2 | 35% |
| dependency lists (counting sort) | host | 199.5 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1219.3 | 10% |
| dictionary pass | pass | 1571.2 | 13% |
| write pass | pass | 3411.7 | 27% |
| report, free, unmap, exit | exit | 30.3 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 0.0 |
| compute | 5886.2 |
| host | 409.0 |
| pass | 6202.2 |
| exit | 30.3 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 4

wall 4571 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 43.5 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 77.5 | 2% |
| steps 3-4: record line ends, classify | compute | 317.7 | 7% |
| step 5: find ranks (serial) | host | 169.7 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1189.4 | 26% |
| dependency lists (counting sort) | host | 210.1 | 5% |
| statistics pass (+ freeing the scan device) | pass | 331.6 | 7% |
| dictionary pass | pass | 634.9 | 14% |
| write pass | pass | 1559.5 | 34% |
| report, free, unmap, exit | exit | 35.9 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.3 |
| setup | 0.0 |
| compute | 1584.6 |
| host | 423.4 |
| pass | 2526.0 |
| exit | 35.9 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 1

wall 7923 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 42.6 | 1% |
| estimate line count (first 64 MiB) | host | 38.2 | 0% |
| CUDA context | setup | 121.1 | 2% |
| copy text to GPU | copy | 165.7 | 2% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 22.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 109.2 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 172.5 | 2% |
| step 5: find ranks (serial) | host | 165.9 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 47.8 | 1% |
| steps 6-8: kernels | kernel | 24.9 | 0% |
| steps 6-8: copy columns back | copy | 230.2 | 3% |
| dependency lists (counting sort) | host | 197.9 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1270.0 | 16% |
| dictionary pass | pass | 1653.9 | 21% |
| write pass | pass | 3510.8 | 44% |
| report, free, unmap, exit | exit | 136.0 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.5 |
| setup | 163.7 |
| copy | 616.4 |
| kernel | 156.7 |
| host | 402.3 |
| pass | 6434.8 |
| exit | 136.0 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 4

wall 4475 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 42.7 | 1% |
| estimate line count (first 64 MiB) | host | 37.6 | 1% |
| CUDA context | setup | 121.5 | 3% |
| copy text to GPU | copy | 164.4 | 4% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 22.7 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 108.0 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 169.3 | 4% |
| step 5: find ranks (serial) | host | 165.4 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 47.5 | 1% |
| steps 6-8: kernels | kernel | 24.9 | 1% |
| steps 6-8: copy columns back | copy | 229.0 | 5% |
| dependency lists (counting sort) | host | 190.4 | 4% |
| statistics pass (+ freeing the scan device) | pass | 337.9 | 8% |
| dictionary pass | pass | 643.1 | 14% |
| write pass | pass | 2068.7 | 46% |
| report, free, unmap, exit | exit | 117.1 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.5 |
| setup | 164.2 |
| copy | 610.4 |
| kernel | 155.6 |
| host | 393.7 |
| pass | 3049.7 |
| exit | 117.1 |

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 1

wall 1131 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 35.4 | 3% |
| estimate line count (first 64 MiB) | host | 38.9 | 3% |
| CUDA context | setup | 104.4 | 9% |
| copy text to GPU | copy | 164.0 | 14% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 23.0 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 40.9 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 153.7 | 14% |
| step 5: find ranks (serial) | host | 167.4 | 15% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 47.0 | 4% |
| steps 6-8: kernels | kernel | 23.5 | 2% |
| steps 6-8: copy columns back | copy | 5.6 | 0% |
| dependency lists (counting sort) | host | 38.9 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 6.6 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 21.5 | 2% |
| statistics pass: observe the distinct values | pass | 2.0 | 0% |
| dictionary pass | pass | 7.1 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 90.1 | 8% |
| write pass: write the packed ranks to the file | pass | 54.6 | 5% |
| report, free, unmap, exit | exit | 95.7 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.0 |
| setup | 139.8 |
| copy | 377.2 |
| kernel | 108.9 |
| host | 245.3 |
| pass | 153.7 |
| exit | 95.7 |

GPU write pass (median): upload_ms 0.0, distinct_ms 21.5, kernels_ms 5.9, download_ms 22.1; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 4

wall 1183 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 36.1 | 3% |
| estimate line count (first 64 MiB) | host | 53.5 | 5% |
| CUDA context | setup | 118.1 | 10% |
| copy text to GPU | copy | 166.9 | 14% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 23.1 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 41.2 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 154.2 | 13% |
| step 5: find ranks (serial) | host | 167.1 | 14% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 47.6 | 4% |
| steps 6-8: kernels | kernel | 23.5 | 2% |
| steps 6-8: copy columns back | copy | 5.6 | 0% |
| dependency lists (counting sort) | host | 37.5 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 6.6 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 21.5 | 2% |
| statistics pass: observe the distinct values | pass | 2.0 | 0% |
| dictionary pass | pass | 7.1 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 91.0 | 8% |
| write pass: write the packed ranks to the file | pass | 55.1 | 5% |
| report, free, unmap, exit | exit | 101.4 | 9% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.3 |
| setup | 154.2 |
| copy | 381.2 |
| kernel | 109.3 |
| host | 258.3 |
| pass | 155.2 |
| exit | 101.4 |

GPU write pass (median): upload_ms 0.0, distinct_ms 21.5, kernels_ms 5.9, download_ms 22.5; packed 111.5 MB

### llama7b_16_rt.goal --read scan-cpu --threads 1

wall 6322 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 43.5 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 137.6 | 2% |
| steps 3-4: record line ends, classify | compute | 650.6 | 10% |
| step 5: find ranks (serial) | host | 78.2 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2653.2 | 42% |
| dependency lists (counting sort) | host | 103.3 | 2% |
| statistics pass (+ freeing the scan device) | pass | 557.3 | 9% |
| dictionary pass | pass | 605.0 | 10% |
| write pass | pass | 1446.8 | 23% |
| report, free, unmap, exit | exit | 16.8 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.9 |
| setup | 0.0 |
| compute | 3441.4 |
| host | 225.1 |
| pass | 2609.2 |
| exit | 16.8 |

### llama7b_16_rt.goal --read scan-cpu --threads 4

wall 2437 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 43.4 | 2% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 41.2 | 2% |
| steps 3-4: record line ends, classify | compute | 168.7 | 7% |
| step 5: find ranks (serial) | host | 82.5 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 704.2 | 29% |
| dependency lists (counting sort) | host | 105.0 | 4% |
| statistics pass (+ freeing the scan device) | pass | 156.2 | 6% |
| dictionary pass | pass | 165.4 | 7% |
| write pass | pass | 946.4 | 39% |
| report, free, unmap, exit | exit | 19.8 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.3 |
| setup | 0.0 |
| compute | 914.0 |
| host | 231.1 |
| pass | 1268.0 |
| exit | 19.8 |

### llama7b_16_rt.goal --read scan-gpu --threads 1

wall 3553 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 42.7 | 1% |
| estimate line count (first 64 MiB) | host | 53.4 | 2% |
| CUDA context | setup | 127.4 | 4% |
| copy text to GPU | copy | 85.3 | 2% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 10.7 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 51.9 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 84.5 | 2% |
| step 5: find ranks (serial) | host | 80.5 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 23.4 | 1% |
| steps 6-8: kernels | kernel | 18.3 | 1% |
| steps 6-8: copy columns back | copy | 120.2 | 3% |
| dependency lists (counting sort) | host | 105.4 | 3% |
| statistics pass (+ freeing the scan device) | pass | 571.3 | 16% |
| dictionary pass | pass | 593.5 | 17% |
| write pass | pass | 1457.1 | 41% |
| report, free, unmap, exit | exit | 122.1 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.2 |
| setup | 170.1 |
| copy | 313.7 |
| kernel | 80.8 |
| host | 239.5 |
| pass | 2621.9 |
| exit | 122.1 |

### llama7b_16_rt.goal --read scan-gpu --threads 4

wall 1999 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 41.7 | 2% |
| estimate line count (first 64 MiB) | host | 36.0 | 2% |
| CUDA context | setup | 115.1 | 6% |
| copy text to GPU | copy | 80.1 | 4% |
| copy custom field names to GPU | copy | 0.1 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 10.2 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 50.8 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 81.7 | 4% |
| step 5: find ranks (serial) | host | 78.1 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 23.4 | 1% |
| steps 6-8: kernels | kernel | 18.3 | 1% |
| steps 6-8: copy columns back | copy | 119.9 | 6% |
| dependency lists (counting sort) | host | 103.2 | 5% |
| statistics pass (+ freeing the scan device) | pass | 157.5 | 8% |
| dictionary pass | pass | 160.0 | 8% |
| write pass | pass | 802.7 | 40% |
| report, free, unmap, exit | exit | 112.8 | 6% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.6 |
| setup | 156.8 |
| copy | 305.2 |
| kernel | 79.3 |
| host | 217.6 |
| pass | 1120.2 |
| exit | 112.8 |

### llama7b_16_rt.goal --read scan-gpu+gr --threads 1

wall 872 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.8 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 42.7 | 5% |
| estimate line count (first 64 MiB) | host | 37.3 | 4% |
| CUDA context | setup | 119.0 | 14% |
| copy text to GPU | copy | 81.8 | 9% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 10.8 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 19.0 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 77.6 | 9% |
| step 5: find ranks (serial) | host | 79.9 | 9% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 23.8 | 3% |
| steps 6-8: kernels | kernel | 18.3 | 2% |
| steps 6-8: copy columns back | copy | 5.2 | 1% |
| dependency lists (counting sort) | host | 24.9 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.3 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 30.1 | 3% |
| statistics pass: observe the distinct values | pass | 21.3 | 2% |
| dictionary pass | pass | 14.1 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 67.7 | 8% |
| write pass: write the packed ranks to the file | pass | 74.9 | 9% |
| report, free, unmap, exit | exit | 115.2 | 13% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.8 |
| setup | 161.7 |
| copy | 192.0 |
| kernel | 78.2 |
| host | 142.3 |
| pass | 178.0 |
| exit | 115.2 |

GPU write pass (median): upload_ms 0.0, distinct_ms 30.1, kernels_ms 2.7, download_ms 18.5; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr --threads 4

wall 883 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 43.3 | 5% |
| estimate line count (first 64 MiB) | host | 38.0 | 4% |
| CUDA context | setup | 126.6 | 14% |
| copy text to GPU | copy | 82.0 | 9% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 10.4 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 19.7 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 78.4 | 9% |
| step 5: find ranks (serial) | host | 78.3 | 9% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 23.7 | 3% |
| steps 6-8: kernels | kernel | 18.3 | 2% |
| steps 6-8: copy columns back | copy | 5.2 | 1% |
| dependency lists (counting sort) | host | 24.4 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.3 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 30.0 | 3% |
| statistics pass: observe the distinct values | pass | 21.3 | 2% |
| dictionary pass | pass | 14.1 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 67.3 | 8% |
| write pass: write the packed ranks to the file | pass | 74.0 | 8% |
| report, free, unmap, exit | exit | 111.6 | 13% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.6 |
| setup | 169.8 |
| copy | 192.6 |
| kernel | 78.3 |
| host | 140.9 |
| pass | 176.7 |
| exit | 111.6 |

GPU write pass (median): upload_ms 0.0, distinct_ms 30.0, kernels_ms 2.7, download_ms 18.2; packed 91.7 MB

### moe8x8b_64_rt.goal --read scan-cpu --threads 1

wall 13630 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 43.4 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 298.1 | 2% |
| steps 3-4: record line ends, classify | compute | 1390.7 | 10% |
| step 5: find ranks (serial) | host | 180.8 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 5804.4 | 43% |
| dependency lists (counting sort) | host | 214.6 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1231.0 | 9% |
| dictionary pass | pass | 1281.0 | 9% |
| write pass | pass | 3167.4 | 23% |
| report, free, unmap, exit | exit | 30.4 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 0.0 |
| compute | 7493.2 |
| host | 438.9 |
| pass | 5679.5 |
| exit | 30.4 |

### moe8x8b_64_rt.goal --read scan-cpu --threads 4

wall 4942 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 43.3 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 82.4 | 2% |
| steps 3-4: record line ends, classify | compute | 362.4 | 7% |
| step 5: find ranks (serial) | host | 180.3 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1560.2 | 32% |
| dependency lists (counting sort) | host | 219.9 | 4% |
| statistics pass (+ freeing the scan device) | pass | 337.0 | 7% |
| dictionary pass | pass | 330.8 | 7% |
| write pass | pass | 1750.2 | 35% |
| report, free, unmap, exit | exit | 40.8 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 0.0 |
| compute | 2005.0 |
| host | 443.7 |
| pass | 2417.9 |
| exit | 40.8 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 1

wall 7391 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 43.2 | 1% |
| estimate line count (first 64 MiB) | host | 53.4 | 1% |
| CUDA context | setup | 118.5 | 2% |
| copy text to GPU | copy | 176.9 | 2% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 25.2 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 116.6 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 183.3 | 2% |
| step 5: find ranks (serial) | host | 177.1 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 50.5 | 1% |
| steps 6-8: kernels | kernel | 36.3 | 0% |
| steps 6-8: copy columns back | copy | 248.5 | 3% |
| dependency lists (counting sort) | host | 212.7 | 3% |
| statistics pass (+ freeing the scan device) | pass | 1232.1 | 17% |
| dictionary pass | pass | 1319.1 | 18% |
| write pass | pass | 3241.6 | 44% |
| report, free, unmap, exit | exit | 142.9 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.6 |
| setup | 161.7 |
| copy | 659.3 |
| kernel | 178.0 |
| host | 443.4 |
| pass | 5792.8 |
| exit | 142.9 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 4

wall 3917 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.8 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 42.2 | 1% |
| estimate line count (first 64 MiB) | host | 37.9 | 1% |
| CUDA context | setup | 122.1 | 3% |
| copy text to GPU | copy | 175.2 | 4% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 25.5 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 117.3 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 182.0 | 5% |
| step 5: find ranks (serial) | host | 178.7 | 5% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 50.3 | 1% |
| steps 6-8: kernels | kernel | 36.7 | 1% |
| steps 6-8: copy columns back | copy | 250.7 | 6% |
| dependency lists (counting sort) | host | 212.7 | 5% |
| statistics pass (+ freeing the scan device) | pass | 334.7 | 9% |
| dictionary pass | pass | 332.2 | 8% |
| write pass | pass | 1687.5 | 43% |
| report, free, unmap, exit | exit | 138.9 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.8 |
| setup | 164.3 |
| copy | 658.5 |
| kernel | 179.5 |
| host | 429.6 |
| pass | 2354.5 |
| exit | 138.9 |

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 1

wall 1363 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 35.6 | 3% |
| estimate line count (first 64 MiB) | host | 38.6 | 3% |
| CUDA context | setup | 103.6 | 8% |
| copy text to GPU | copy | 175.1 | 13% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 26.3 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 45.3 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 164.6 | 12% |
| step 5: find ranks (serial) | host | 176.2 | 13% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 50.4 | 4% |
| steps 6-8: kernels | kernel | 36.0 | 3% |
| steps 6-8: copy columns back | copy | 5.6 | 0% |
| dependency lists (counting sort) | host | 48.2 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 6.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 36.7 | 3% |
| statistics pass: observe the distinct values | pass | 17.4 | 1% |
| dictionary pass | pass | 11.6 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 144.7 | 11% |
| write pass: write the packed ranks to the file | pass | 120.0 | 9% |
| report, free, unmap, exit | exit | 114.2 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.9 |
| setup | 139.2 |
| copy | 402.5 |
| kernel | 144.3 |
| host | 263.2 |
| pass | 293.7 |
| exit | 114.2 |

GPU write pass (median): upload_ms 0.0, distinct_ms 36.7, kernels_ms 4.4, download_ms 41.8; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 4

wall 1361 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 35.6 | 3% |
| estimate line count (first 64 MiB) | host | 38.2 | 3% |
| CUDA context | setup | 104.2 | 8% |
| copy text to GPU | copy | 177.2 | 13% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 26.6 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 45.3 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 165.5 | 12% |
| step 5: find ranks (serial) | host | 176.4 | 13% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 50.6 | 4% |
| steps 6-8: kernels | kernel | 36.1 | 3% |
| steps 6-8: copy columns back | copy | 5.6 | 0% |
| dependency lists (counting sort) | host | 46.1 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 6.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 36.6 | 3% |
| statistics pass: observe the distinct values | pass | 17.3 | 1% |
| dictionary pass | pass | 11.4 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 144.1 | 11% |
| write pass: write the packed ranks to the file | pass | 119.4 | 9% |
| report, free, unmap, exit | exit | 113.8 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.3 |
| setup | 139.8 |
| copy | 405.6 |
| kernel | 144.6 |
| host | 260.9 |
| pass | 292.2 |
| exit | 113.8 |

GPU write pass (median): upload_ms 0.0, distinct_ms 36.6, kernels_ms 4.4, download_ms 42.1; packed 207.9 MB

