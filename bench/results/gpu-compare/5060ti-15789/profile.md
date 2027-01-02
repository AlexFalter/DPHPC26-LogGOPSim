| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| llama7b_16_rt | scan-cpu | 1 | 7313 | 0 | 0 | 0 | 3730 | 287 | 730 | 773 | 1815 | -22 |
| llama7b_16_rt | scan-cpu | 3 | 3362 | 0 | 0 | 0 | 1352 | 306 | 271 | 270 | 1164 | -1 |
| llama7b_16_rt | scan-gpu | 1 | 4389 | 243 | 307 | 58 | 0 | 287 | 731 | 802 | 1858 | 103 |
| llama7b_16_rt | scan-gpu | 3 | 2881 | 255 | 309 | 58 | 0 | 292 | 264 | 270 | 1345 | 88 |
| llama7b_16_rt | scan-gpu+gr | 1 | 953 | 251 | 172 | 58 | 0 | 179 | 31 | 19 | 158 | 85 |
| llama7b_16_rt | scan-gpu+gr | 3 | 965 | 260 | 172 | 58 | 0 | 182 | 30 | 19 | 157 | 86 |
| moe8x8b_64_rt | scan-cpu | 1 | 15684 | 0 | 0 | 0 | 8061 | 562 | 1567 | 1601 | 3839 | 55 |
| moe8x8b_64_rt | scan-cpu | 3 | 7238 | 0 | 0 | 0 | 2927 | 569 | 583 | 570 | 2542 | 47 |
| moe8x8b_64_rt | scan-gpu | 1 | 8792 | 236 | 657 | 123 | 0 | 555 | 1600 | 1663 | 3837 | 120 |
| moe8x8b_64_rt | scan-gpu | 3 | 5100 | 253 | 665 | 124 | 0 | 553 | 576 | 572 | 2237 | 120 |
| moe8x8b_64_rt | scan-gpu+gr | 1 | 1470 | 248 | 367 | 92 | 0 | 329 | 24 | 15 | 307 | 87 |
| moe8x8b_64_rt | scan-gpu+gr | 3 | 1479 | 251 | 366 | 92 | 0 | 334 | 24 | 15 | 308 | 88 |
| stencil3d-p64-n1e7 | scan-cpu | 1 | 14390 | 0 | 0 | 0 | 6391 | 515 | 1541 | 1898 | 4007 | 38 |
| stencil3d-p64-n1e7 | scan-cpu | 3 | 6264 | 0 | 0 | 0 | 2339 | 520 | 578 | 948 | 1858 | 21 |
| stencil3d-p64-n1e7 | scan-gpu | 1 | 9113 | 228 | 603 | 108 | 0 | 498 | 1542 | 1944 | 4071 | 119 |
| stencil3d-p64-n1e7 | scan-gpu | 3 | 5090 | 228 | 600 | 108 | 0 | 492 | 561 | 944 | 2038 | 120 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 1 | 1241 | 243 | 347 | 67 | 0 | 321 | 3 | 9 | 167 | 84 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 3 | 1226 | 231 | 350 | 67 | 0 | 312 | 3 | 9 | 167 | 88 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 1

wall 14390 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 47.2 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 444.4 | 3% |
| steps 3-4: record line ends, classify | compute | 1388.5 | 10% |
| step 5: find ranks (serial) | host | 212.9 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 4560.9 | 32% |
| dependency lists (counting sort) | host | 253.9 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1540.8 | 11% |
| dictionary pass | pass | 1898.3 | 13% |
| write pass | pass | 4006.5 | 28% |
| report, free, unmap, exit | exit | 36.0 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.1 |
| setup | 0.0 |
| compute | 6393.9 |
| host | 514.2 |
| pass | 7445.6 |
| exit | 36.0 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 3

wall 6264 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 45.5 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 162.4 | 3% |
| steps 3-4: record line ends, classify | compute | 497.2 | 8% |
| step 5: find ranks (serial) | host | 206.7 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1682.3 | 27% |
| dependency lists (counting sort) | host | 265.9 | 4% |
| statistics pass (+ freeing the scan device) | pass | 578.0 | 9% |
| dictionary pass | pass | 948.2 | 15% |
| write pass | pass | 1857.8 | 30% |
| report, free, unmap, exit | exit | 38.1 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.1 |
| setup | 0.0 |
| compute | 2342.0 |
| host | 518.3 |
| pass | 3384.0 |
| exit | 38.1 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 1

wall 9113 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 76.5 | 1% |
| estimate line count (first 64 MiB) | host | 42.3 | 0% |
| CUDA context | setup | 151.8 | 2% |
| copy text to GPU | copy | 118.0 | 1% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.3 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 80.0 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 202.0 | 2% |
| step 5: find ranks (serial) | host | 203.9 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.5 | 0% |
| steps 6-8: kernels | kernel | 19.9 | 0% |
| steps 6-8: copy columns back | copy | 246.5 | 3% |
| dependency lists (counting sort) | host | 246.4 | 3% |
| statistics pass (+ freeing the scan device) | pass | 1541.9 | 17% |
| dictionary pass | pass | 1944.1 | 21% |
| write pass | pass | 4071.1 | 45% |
| report, free, unmap, exit | exit | 110.6 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.0 |
| setup | 228.3 |
| copy | 603.4 |
| kernel | 108.1 |
| host | 492.9 |
| pass | 7557.1 |
| exit | 110.6 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 3

wall 5090 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.8 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 75.5 | 1% |
| estimate line count (first 64 MiB) | host | 42.3 | 1% |
| CUDA context | setup | 152.6 | 3% |
| copy text to GPU | copy | 118.0 | 2% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.2 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 80.3 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 200.2 | 4% |
| step 5: find ranks (serial) | host | 205.4 | 4% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.5 | 1% |
| steps 6-8: kernels | kernel | 19.8 | 0% |
| steps 6-8: copy columns back | copy | 244.7 | 5% |
| dependency lists (counting sort) | host | 243.4 | 5% |
| statistics pass (+ freeing the scan device) | pass | 560.5 | 11% |
| dictionary pass | pass | 943.6 | 19% |
| write pass | pass | 2038.3 | 40% |
| report, free, unmap, exit | exit | 103.0 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.8 |
| setup | 228.1 |
| copy | 599.7 |
| kernel | 108.3 |
| host | 491.5 |
| pass | 3542.3 |
| exit | 103.0 |

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 1

wall 1241 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 73.9 | 6% |
| estimate line count (first 64 MiB) | host | 57.2 | 5% |
| CUDA context | setup | 169.9 | 14% |
| copy text to GPU | copy | 118.6 | 10% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.4 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 12.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 184.0 | 15% |
| step 5: find ranks (serial) | host | 217.6 | 18% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.6 | 3% |
| steps 6-8: kernels | kernel | 19.9 | 2% |
| steps 6-8: copy columns back | copy | 1.7 | 0% |
| dependency lists (counting sort) | host | 45.8 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 6.0 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 26.0 | 2% |
| statistics pass: observe the distinct values | pass | 2.7 | 0% |
| dictionary pass | pass | 8.6 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 98.6 | 8% |
| write pass: write the packed ranks to the file | pass | 68.9 | 6% |
| report, free, unmap, exit | exit | 84.2 | 7% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.3 |
| setup | 243.8 |
| copy | 347.3 |
| kernel | 66.7 |
| host | 320.9 |
| pass | 178.8 |
| exit | 84.2 |

GPU write pass (median): upload_ms 0.1, distinct_ms 26.0, kernels_ms 5.1, download_ms 15.9; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 3

wall 1226 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 72.9 | 6% |
| estimate line count (first 64 MiB) | host | 46.0 | 4% |
| CUDA context | setup | 157.7 | 13% |
| copy text to GPU | copy | 118.4 | 10% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.3 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 12.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 186.4 | 15% |
| step 5: find ranks (serial) | host | 215.6 | 18% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.6 | 3% |
| steps 6-8: kernels | kernel | 19.9 | 2% |
| steps 6-8: copy columns back | copy | 1.7 | 0% |
| dependency lists (counting sort) | host | 46.5 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 6.0 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 26.1 | 2% |
| statistics pass: observe the distinct values | pass | 2.7 | 0% |
| dictionary pass | pass | 8.7 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 99.2 | 8% |
| write pass: write the packed ranks to the file | pass | 69.1 | 6% |
| report, free, unmap, exit | exit | 80.9 | 7% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.5 |
| setup | 230.6 |
| copy | 349.4 |
| kernel | 66.7 |
| host | 308.3 |
| pass | 179.7 |
| exit | 80.9 |

GPU write pass (median): upload_ms 0.1, distinct_ms 26.1, kernels_ms 5.1, download_ms 15.9; packed 111.5 MB

### llama7b_16_rt.goal --read scan-cpu --threads 1

wall 7313 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 47.7 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 228.1 | 3% |
| steps 3-4: record line ends, classify | compute | 758.0 | 10% |
| step 5: find ranks (serial) | host | 104.3 | 1% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2720.5 | 37% |
| dependency lists (counting sort) | host | 132.7 | 2% |
| statistics pass (+ freeing the scan device) | pass | 730.5 | 10% |
| dictionary pass | pass | 772.7 | 11% |
| write pass | pass | 1815.2 | 25% |
| report, free, unmap, exit | exit | 22.4 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.0 |
| setup | 0.0 |
| compute | 3706.6 |
| host | 284.9 |
| pass | 3318.4 |
| exit | 22.4 |

### llama7b_16_rt.goal --read scan-cpu --threads 3

wall 3362 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 48.2 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 82.3 | 2% |
| steps 3-4: record line ends, classify | compute | 266.7 | 8% |
| step 5: find ranks (serial) | host | 105.6 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1003.5 | 30% |
| dependency lists (counting sort) | host | 152.8 | 5% |
| statistics pass (+ freeing the scan device) | pass | 271.2 | 8% |
| dictionary pass | pass | 269.6 | 8% |
| write pass | pass | 1164.0 | 35% |
| report, free, unmap, exit | exit | 23.2 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.0 |
| setup | 0.0 |
| compute | 1352.5 |
| host | 306.8 |
| pass | 1704.8 |
| exit | 23.2 |

### llama7b_16_rt.goal --read scan-gpu --threads 1

wall 4389 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 76.4 | 2% |
| estimate line count (first 64 MiB) | host | 44.8 | 1% |
| CUDA context | setup | 166.8 | 4% |
| copy text to GPU | copy | 58.7 | 1% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 5.0 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 41.0 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 100.6 | 2% |
| step 5: find ranks (serial) | host | 102.5 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.3 | 0% |
| steps 6-8: kernels | kernel | 12.0 | 0% |
| steps 6-8: copy columns back | copy | 129.9 | 3% |
| dependency lists (counting sort) | host | 136.8 | 3% |
| statistics pass (+ freeing the scan device) | pass | 731.2 | 17% |
| dictionary pass | pass | 801.7 | 18% |
| write pass | pass | 1857.5 | 42% |
| report, free, unmap, exit | exit | 96.0 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.2 |
| setup | 243.3 |
| copy | 307.9 |
| kernel | 57.9 |
| host | 284.3 |
| pass | 3390.3 |
| exit | 96.0 |

### llama7b_16_rt.goal --read scan-gpu --threads 3

wall 2881 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 78.3 | 3% |
| estimate line count (first 64 MiB) | host | 44.9 | 2% |
| CUDA context | setup | 176.8 | 6% |
| copy text to GPU | copy | 58.7 | 2% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 5.1 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 41.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 102.9 | 4% |
| step 5: find ranks (serial) | host | 104.5 | 4% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.6 | 1% |
| steps 6-8: kernels | kernel | 11.9 | 0% |
| steps 6-8: copy columns back | copy | 131.4 | 5% |
| dependency lists (counting sort) | host | 142.7 | 5% |
| statistics pass (+ freeing the scan device) | pass | 263.6 | 9% |
| dictionary pass | pass | 269.5 | 9% |
| write pass | pass | 1344.7 | 47% |
| report, free, unmap, exit | exit | 87.3 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.1 |
| setup | 255.1 |
| copy | 311.9 |
| kernel | 58.4 |
| host | 292.4 |
| pass | 1877.8 |
| exit | 87.3 |

### llama7b_16_rt.goal --read scan-gpu+gr --threads 1

wall 953 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 74.2 | 8% |
| estimate line count (first 64 MiB) | host | 46.3 | 5% |
| CUDA context | setup | 178.4 | 19% |
| copy text to GPU | copy | 58.7 | 6% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 5.1 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 6.3 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 90.0 | 9% |
| step 5: find ranks (serial) | host | 103.6 | 11% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.6 | 2% |
| steps 6-8: kernels | kernel | 12.0 | 1% |
| steps 6-8: copy columns back | copy | 1.1 | 0% |
| dependency lists (counting sort) | host | 26.1 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.3 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 35.1 | 4% |
| statistics pass: observe the distinct values | pass | 30.5 | 3% |
| dictionary pass | pass | 19.2 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 73.9 | 8% |
| write pass: write the packed ranks to the file | pass | 84.4 | 9% |
| report, free, unmap, exit | exit | 82.6 | 9% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.3 |
| setup | 252.6 |
| copy | 172.1 |
| kernel | 58.5 |
| host | 176.2 |
| pass | 208.1 |
| exit | 82.6 |

GPU write pass (median): upload_ms 0.1, distinct_ms 35.1, kernels_ms 2.9, download_ms 12.9; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr --threads 3

wall 965 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 75.1 | 8% |
| estimate line count (first 64 MiB) | host | 57.0 | 6% |
| CUDA context | setup | 185.3 | 19% |
| copy text to GPU | copy | 58.9 | 6% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 5.5 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 6.3 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 89.7 | 9% |
| step 5: find ranks (serial) | host | 103.7 | 11% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.6 | 2% |
| steps 6-8: kernels | kernel | 12.0 | 1% |
| steps 6-8: copy columns back | copy | 1.2 | 0% |
| dependency lists (counting sort) | host | 24.9 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.3 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 34.5 | 4% |
| statistics pass: observe the distinct values | pass | 30.1 | 3% |
| dictionary pass | pass | 19.0 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 73.0 | 8% |
| write pass: write the packed ranks to the file | pass | 84.1 | 9% |
| report, free, unmap, exit | exit | 81.7 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.3 |
| setup | 260.3 |
| copy | 172.0 |
| kernel | 58.3 |
| host | 185.8 |
| pass | 206.2 |
| exit | 81.7 |

GPU write pass (median): upload_ms 0.1, distinct_ms 34.5, kernels_ms 2.9, download_ms 12.9; packed 91.7 MB

### moe8x8b_64_rt.goal --read scan-cpu --threads 1

wall 15684 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 47.5 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 490.3 | 3% |
| steps 3-4: record line ends, classify | compute | 1620.9 | 10% |
| step 5: find ranks (serial) | host | 231.6 | 1% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 5950.7 | 38% |
| dependency lists (counting sort) | host | 280.8 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1566.9 | 10% |
| dictionary pass | pass | 1601.1 | 10% |
| write pass | pass | 3838.6 | 24% |
| report, free, unmap, exit | exit | 38.9 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.5 |
| setup | 0.0 |
| compute | 8061.9 |
| host | 560.1 |
| pass | 7006.6 |
| exit | 38.9 |

### moe8x8b_64_rt.goal --read scan-cpu --threads 3

wall 7238 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 47.6 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 174.6 | 2% |
| steps 3-4: record line ends, classify | compute | 571.1 | 8% |
| step 5: find ranks (serial) | host | 229.5 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2175.9 | 30% |
| dependency lists (counting sort) | host | 289.5 | 4% |
| statistics pass (+ freeing the scan device) | pass | 583.1 | 8% |
| dictionary pass | pass | 569.6 | 8% |
| write pass | pass | 2542.4 | 35% |
| report, free, unmap, exit | exit | 42.6 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.1 |
| setup | 0.0 |
| compute | 2921.7 |
| host | 566.8 |
| pass | 3695.1 |
| exit | 42.6 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 1

wall 8792 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 77.2 | 1% |
| estimate line count (first 64 MiB) | host | 45.6 | 1% |
| CUDA context | setup | 159.9 | 2% |
| copy text to GPU | copy | 126.3 | 1% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.7 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 88.9 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 217.5 | 2% |
| step 5: find ranks (serial) | host | 227.7 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 39.0 | 0% |
| steps 6-8: kernels | kernel | 25.3 | 0% |
| steps 6-8: copy columns back | copy | 275.8 | 3% |
| dependency lists (counting sort) | host | 276.2 | 3% |
| statistics pass (+ freeing the scan device) | pass | 1600.2 | 18% |
| dictionary pass | pass | 1663.4 | 19% |
| write pass | pass | 3837.3 | 44% |
| report, free, unmap, exit | exit | 118.6 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.1 |
| setup | 237.1 |
| copy | 658.9 |
| kernel | 122.9 |
| host | 549.8 |
| pass | 7100.9 |
| exit | 118.6 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 3

wall 5100 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 76.7 | 2% |
| estimate line count (first 64 MiB) | host | 44.8 | 1% |
| CUDA context | setup | 176.7 | 3% |
| copy text to GPU | copy | 126.4 | 2% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.8 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 89.8 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 222.1 | 4% |
| step 5: find ranks (serial) | host | 227.6 | 4% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 39.1 | 1% |
| steps 6-8: kernels | kernel | 25.3 | 0% |
| steps 6-8: copy columns back | copy | 276.9 | 5% |
| dependency lists (counting sort) | host | 281.0 | 6% |
| statistics pass (+ freeing the scan device) | pass | 576.4 | 11% |
| dictionary pass | pass | 571.8 | 11% |
| write pass | pass | 2237.0 | 44% |
| report, free, unmap, exit | exit | 112.4 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.2 |
| setup | 253.4 |
| copy | 664.8 |
| kernel | 123.9 |
| host | 553.8 |
| pass | 3385.1 |
| exit | 112.4 |

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 1

wall 1470 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 73.6 | 5% |
| estimate line count (first 64 MiB) | host | 45.5 | 3% |
| CUDA context | setup | 174.2 | 12% |
| copy text to GPU | copy | 126.5 | 9% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.8 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 13.5 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 193.0 | 13% |
| step 5: find ranks (serial) | host | 228.3 | 16% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 39.0 | 3% |
| steps 6-8: kernels | kernel | 25.3 | 2% |
| steps 6-8: copy columns back | copy | 1.8 | 0% |
| dependency lists (counting sort) | host | 50.0 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 6.5 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 44.9 | 3% |
| statistics pass: observe the distinct values | pass | 24.3 | 2% |
| dictionary pass | pass | 15.4 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 163.0 | 11% |
| write pass: write the packed ranks to the file | pass | 142.5 | 10% |
| report, free, unmap, exit | exit | 86.7 | 6% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.4 |
| setup | 247.9 |
| copy | 367.2 |
| kernel | 92.5 |
| host | 324.0 |
| pass | 345.3 |
| exit | 86.7 |

GPU write pass (median): upload_ms 0.1, distinct_ms 44.9, kernels_ms 6.0, download_ms 29.2; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 3

wall 1479 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 73.5 | 5% |
| estimate line count (first 64 MiB) | host | 56.7 | 4% |
| CUDA context | setup | 177.6 | 12% |
| copy text to GPU | copy | 126.3 | 9% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.8 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 13.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 192.1 | 13% |
| step 5: find ranks (serial) | host | 229.7 | 16% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 39.0 | 3% |
| steps 6-8: kernels | kernel | 25.3 | 2% |
| steps 6-8: copy columns back | copy | 1.9 | 0% |
| dependency lists (counting sort) | host | 52.7 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 6.5 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 44.9 | 3% |
| statistics pass: observe the distinct values | pass | 24.3 | 2% |
| dictionary pass | pass | 15.5 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 163.3 | 11% |
| write pass: write the packed ranks to the file | pass | 144.0 | 10% |
| report, free, unmap, exit | exit | 82.1 | 6% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.2 |
| setup | 251.1 |
| copy | 366.1 |
| kernel | 92.3 |
| host | 339.3 |
| pass | 347.0 |
| exit | 82.1 |

GPU write pass (median): upload_ms 0.1, distinct_ms 44.8, kernels_ms 5.9, download_ms 29.2; packed 207.9 MB

