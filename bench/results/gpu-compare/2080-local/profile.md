| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| llama7b_16_rt | scan-cpu | 1 | 5177 | 0 | 0 | 0 | 2704 | 123 | 490 | 537 | 1316 | 7 |
| llama7b_16_rt | scan-cpu | 8 | 1260 | 0 | 0 | 0 | 487 | 122 | 84 | 88 | 467 | 12 |
| llama7b_16_rt | scan-gpu | 1 | 3244 | 413 | 213 | 95 | 0 | 127 | 496 | 535 | 1311 | 55 |
| llama7b_16_rt | scan-gpu | 8 | 1493 | 401 | 205 | 92 | 0 | 126 | 90 | 84 | 443 | 53 |
| llama7b_16_rt | scan-gpu+gr | 1 | 871 | 396 | 109 | 106 | 0 | 105 | 18 | 12 | 76 | 47 |
| llama7b_16_rt | scan-gpu+gr | 8 | 884 | 401 | 106 | 107 | 0 | 99 | 19 | 12 | 76 | 64 |
| moe8x8b_64_rt | scan-cpu | 1 | 11300 | 0 | 0 | 0 | 5987 | 260 | 1052 | 1148 | 2827 | 27 |
| moe8x8b_64_rt | scan-cpu | 8 | 2708 | 0 | 0 | 0 | 1093 | 239 | 186 | 183 | 979 | 29 |
| moe8x8b_64_rt | scan-gpu | 1 | 6396 | 413 | 465 | 208 | 0 | 229 | 1083 | 1132 | 2826 | 39 |
| moe8x8b_64_rt | scan-gpu | 8 | 2694 | 396 | 453 | 210 | 0 | 226 | 193 | 181 | 959 | 77 |
| moe8x8b_64_rt | scan-gpu+gr | 1 | 1282 | 397 | 227 | 228 | 0 | 196 | 15 | 10 | 166 | 44 |
| moe8x8b_64_rt | scan-gpu+gr | 8 | 1282 | 397 | 229 | 229 | 0 | 194 | 15 | 10 | 166 | 42 |
| stencil3d-p64-n1e7 | scan-cpu | 1 | 10850 | 0 | 0 | 0 | 4970 | 237 | 1132 | 1427 | 3079 | 4 |
| stencil3d-p64-n1e7 | scan-cpu | 8 | 2472 | 0 | 0 | 0 | 875 | 211 | 193 | 421 | 753 | 20 |
| stencil3d-p64-n1e7 | scan-gpu | 1 | 6918 | 421 | 449 | 177 | 0 | 203 | 1155 | 1418 | 3055 | 39 |
| stencil3d-p64-n1e7 | scan-gpu | 8 | 2746 | 412 | 456 | 176 | 0 | 205 | 201 | 419 | 849 | 28 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 1 | 1109 | 394 | 221 | 177 | 0 | 152 | 2 | 5 | 95 | 62 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 8 | 1086 | 392 | 215 | 175 | 0 | 152 | 2 | 6 | 96 | 48 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 1

wall 10850 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 36.1 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 263.9 | 2% |
| steps 3-4: record line ends, classify | compute | 1203.3 | 11% |
| step 5: find ranks (serial) | host | 117.8 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 3499.5 | 32% |
| dependency lists (counting sort) | host | 82.6 | 1% |
| statistics pass (+ freeing the scan device) | pass | 1132.1 | 10% |
| dictionary pass | pass | 1427.0 | 13% |
| write pass | pass | 3079.3 | 28% |
| report, free, unmap, exit | exit | 1.9 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.4 |
| setup | 0.0 |
| compute | 4966.6 |
| host | 236.6 |
| pass | 5638.4 |
| exit | 1.9 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 8

wall 2472 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 37.0 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 57.4 | 2% |
| steps 3-4: record line ends, classify | compute | 197.8 | 8% |
| step 5: find ranks (serial) | host | 88.0 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 610.2 | 25% |
| dependency lists (counting sort) | host | 83.5 | 3% |
| statistics pass (+ freeing the scan device) | pass | 192.7 | 8% |
| dictionary pass | pass | 421.3 | 17% |
| write pass | pass | 752.7 | 30% |
| report, free, unmap, exit | exit | 3.4 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 865.4 |
| host | 208.8 |
| pass | 1366.8 |
| exit | 3.4 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 1

wall 6918 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 241.7 | 3% |
| estimate line count (first 64 MiB) | host | 36.0 | 1% |
| CUDA context | setup | 177.4 | 3% |
| copy text to GPU | copy | 119.1 | 2% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 41.0 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 92.1 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 192.4 | 3% |
| step 5: find ranks (serial) | host | 77.6 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.5 | 1% |
| steps 6-8: kernels | kernel | 46.1 | 1% |
| steps 6-8: copy columns back | copy | 101.9 | 1% |
| dependency lists (counting sort) | host | 89.0 | 1% |
| statistics pass (+ freeing the scan device) | pass | 1155.2 | 17% |
| dictionary pass | pass | 1418.5 | 21% |
| write pass | pass | 3054.9 | 44% |
| report, free, unmap, exit | exit | 40.8 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 419.1 |
| copy | 449.4 |
| kernel | 179.2 |
| host | 202.8 |
| pass | 5628.5 |
| exit | 40.8 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 8

wall 2746 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 241.3 | 9% |
| estimate line count (first 64 MiB) | host | 36.2 | 1% |
| CUDA context | setup | 169.8 | 6% |
| copy text to GPU | copy | 124.7 | 5% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 41.2 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 89.2 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 192.9 | 7% |
| step 5: find ranks (serial) | host | 77.6 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.1 | 1% |
| steps 6-8: kernels | kernel | 45.8 | 2% |
| steps 6-8: copy columns back | copy | 102.0 | 4% |
| dependency lists (counting sort) | host | 88.8 | 3% |
| statistics pass (+ freeing the scan device) | pass | 201.2 | 7% |
| dictionary pass | pass | 418.9 | 15% |
| write pass | pass | 848.7 | 31% |
| report, free, unmap, exit | exit | 40.1 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 411.0 |
| copy | 455.2 |
| kernel | 176.2 |
| host | 202.9 |
| pass | 1468.8 |
| exit | 40.1 |

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 1

wall 1109 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 236.0 | 21% |
| estimate line count (first 64 MiB) | host | 35.8 | 3% |
| CUDA context | setup | 160.8 | 15% |
| copy text to GPU | copy | 113.8 | 10% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 37.8 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 61.8 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 39.0 | 4% |
| step 5: find ranks (serial) | host | 78.5 | 7% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 33.4 | 3% |
| steps 6-8: kernels | kernel | 42.0 | 4% |
| steps 6-8: copy columns back | copy | 3.8 | 0% |
| dependency lists (counting sort) | host | 37.8 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 24.6 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 33.9 | 3% |
| statistics pass: observe the distinct values | pass | 1.6 | 0% |
| dictionary pass | pass | 5.5 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 40.0 | 4% |
| write pass: write the packed ranks to the file | pass | 55.2 | 5% |
| report, free, unmap, exit | exit | 42.3 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 396.7 |
| copy | 215.1 |
| kernel | 175.5 |
| host | 152.3 |
| pass | 102.3 |
| exit | 42.3 |

GPU write pass (median): upload_ms 0.3, distinct_ms 33.9, kernels_ms 11.2, download_ms 12.1; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 8

wall 1086 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 237.5 | 22% |
| estimate line count (first 64 MiB) | host | 35.6 | 3% |
| CUDA context | setup | 154.8 | 14% |
| copy text to GPU | copy | 111.0 | 10% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 37.0 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 60.1 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 40.3 | 4% |
| step 5: find ranks (serial) | host | 77.5 | 7% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 33.7 | 3% |
| steps 6-8: kernels | kernel | 42.3 | 4% |
| steps 6-8: copy columns back | copy | 4.1 | 0% |
| dependency lists (counting sort) | host | 37.7 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 24.3 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 33.6 | 3% |
| statistics pass: observe the distinct values | pass | 1.6 | 0% |
| dictionary pass | pass | 5.5 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 40.7 | 4% |
| write pass: write the packed ranks to the file | pass | 55.0 | 5% |
| report, free, unmap, exit | exit | 44.6 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 392.3 |
| copy | 213.8 |
| kernel | 173.0 |
| host | 150.9 |
| pass | 102.8 |
| exit | 44.6 |

GPU write pass (median): upload_ms 0.3, distinct_ms 33.6, kernels_ms 11.3, download_ms 12.6; packed 111.5 MB

### llama7b_16_rt.goal --read scan-cpu --threads 1

wall 5177 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 33.6 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 124.1 | 2% |
| steps 3-4: record line ends, classify | compute | 583.4 | 11% |
| step 5: find ranks (serial) | host | 44.8 | 1% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2006.9 | 39% |
| dependency lists (counting sort) | host | 43.1 | 1% |
| statistics pass (+ freeing the scan device) | pass | 489.7 | 9% |
| dictionary pass | pass | 537.0 | 10% |
| write pass | pass | 1316.1 | 25% |
| report, free, unmap, exit | exit | 1.6 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 2714.4 |
| host | 121.6 |
| pass | 2342.9 |
| exit | 1.6 |

### llama7b_16_rt.goal --read scan-cpu --threads 8

wall 1260 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 33.8 | 3% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 25.0 | 2% |
| steps 3-4: record line ends, classify | compute | 106.6 | 8% |
| step 5: find ranks (serial) | host | 38.8 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 362.7 | 29% |
| dependency lists (counting sort) | host | 43.8 | 3% |
| statistics pass (+ freeing the scan device) | pass | 84.4 | 7% |
| dictionary pass | pass | 88.0 | 7% |
| write pass | pass | 466.9 | 37% |
| report, free, unmap, exit | exit | 2.0 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 494.3 |
| host | 116.6 |
| pass | 639.2 |
| exit | 2.0 |

### llama7b_16_rt.goal --read scan-gpu --threads 1

wall 3244 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 240.3 | 7% |
| estimate line count (first 64 MiB) | host | 33.7 | 1% |
| CUDA context | setup | 169.3 | 5% |
| copy text to GPU | copy | 56.2 | 2% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 20.8 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 43.6 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 95.5 | 3% |
| step 5: find ranks (serial) | host | 44.5 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 19.5 | 1% |
| steps 6-8: kernels | kernel | 29.2 | 1% |
| steps 6-8: copy columns back | copy | 41.4 | 1% |
| dependency lists (counting sort) | host | 48.0 | 1% |
| statistics pass (+ freeing the scan device) | pass | 495.8 | 15% |
| dictionary pass | pass | 534.8 | 16% |
| write pass | pass | 1310.8 | 40% |
| report, free, unmap, exit | exit | 39.5 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.4 |
| setup | 409.7 |
| copy | 213.1 |
| kernel | 93.6 |
| host | 126.4 |
| pass | 2341.4 |
| exit | 39.5 |

### llama7b_16_rt.goal --read scan-gpu --threads 8

wall 1493 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 231.5 | 16% |
| estimate line count (first 64 MiB) | host | 33.5 | 2% |
| CUDA context | setup | 168.1 | 11% |
| copy text to GPU | copy | 53.1 | 4% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 21.5 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 41.7 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 93.9 | 6% |
| step 5: find ranks (serial) | host | 45.6 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.9 | 1% |
| steps 6-8: kernels | kernel | 29.3 | 2% |
| steps 6-8: copy columns back | copy | 35.7 | 2% |
| dependency lists (counting sort) | host | 47.8 | 3% |
| statistics pass (+ freeing the scan device) | pass | 90.3 | 6% |
| dictionary pass | pass | 83.8 | 6% |
| write pass | pass | 442.5 | 30% |
| report, free, unmap, exit | exit | 38.3 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 399.5 |
| copy | 201.1 |
| kernel | 92.5 |
| host | 127.2 |
| pass | 616.7 |
| exit | 38.3 |

### llama7b_16_rt.goal --read scan-gpu+gr --threads 1

wall 871 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 233.4 | 27% |
| estimate line count (first 64 MiB) | host | 33.5 | 4% |
| CUDA context | setup | 166.9 | 19% |
| copy text to GPU | copy | 54.0 | 6% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 20.0 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 30.1 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 22.3 | 3% |
| step 5: find ranks (serial) | host | 45.0 | 5% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.1 | 2% |
| steps 6-8: kernels | kernel | 28.7 | 3% |
| steps 6-8: copy columns back | copy | 2.0 | 0% |
| dependency lists (counting sort) | host | 21.2 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 11.0 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 26.5 | 3% |
| statistics pass: observe the distinct values | pass | 18.5 | 2% |
| dictionary pass | pass | 12.3 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 26.0 | 3% |
| write pass: write the packed ranks to the file | pass | 50.6 | 6% |
| report, free, unmap, exit | exit | 41.1 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 400.3 |
| copy | 106.7 |
| kernel | 105.3 |
| host | 99.9 |
| pass | 107.4 |
| exit | 41.1 |

GPU write pass (median): upload_ms 0.2, distinct_ms 26.5, kernels_ms 6.5, download_ms 10.2; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr --threads 8

wall 884 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 236.0 | 27% |
| estimate line count (first 64 MiB) | host | 33.6 | 4% |
| CUDA context | setup | 162.9 | 18% |
| copy text to GPU | copy | 51.6 | 6% |
| copy custom field names to GPU | copy | 0.6 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 19.3 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 30.9 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 21.6 | 2% |
| step 5: find ranks (serial) | host | 46.0 | 5% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.0 | 2% |
| steps 6-8: kernels | kernel | 28.9 | 3% |
| steps 6-8: copy columns back | copy | 2.0 | 0% |
| dependency lists (counting sort) | host | 19.6 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 11.1 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 27.1 | 3% |
| statistics pass: observe the distinct values | pass | 18.6 | 2% |
| dictionary pass | pass | 12.4 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 26.0 | 3% |
| write pass: write the packed ranks to the file | pass | 50.1 | 6% |
| report, free, unmap, exit | exit | 42.0 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.4 |
| setup | 399.0 |
| copy | 104.8 |
| kernel | 106.2 |
| host | 99.4 |
| pass | 107.1 |
| exit | 42.0 |

GPU write pass (median): upload_ms 0.3, distinct_ms 27.0, kernels_ms 6.5, download_ms 10.9; packed 91.7 MB

### moe8x8b_64_rt.goal --read scan-cpu --threads 1

wall 11300 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 33.7 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 273.7 | 2% |
| steps 3-4: record line ends, classify | compute | 1260.5 | 11% |
| step 5: find ranks (serial) | host | 141.5 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 4469.7 | 40% |
| dependency lists (counting sort) | host | 85.5 | 1% |
| statistics pass (+ freeing the scan device) | pass | 1051.7 | 9% |
| dictionary pass | pass | 1147.7 | 10% |
| write pass | pass | 2826.7 | 25% |
| report, free, unmap, exit | exit | 2.1 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.4 |
| setup | 0.0 |
| compute | 6003.9 |
| host | 260.9 |
| pass | 5026.1 |
| exit | 2.1 |

### moe8x8b_64_rt.goal --read scan-cpu --threads 8

wall 2708 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 33.6 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 57.8 | 2% |
| steps 3-4: record line ends, classify | compute | 223.3 | 8% |
| step 5: find ranks (serial) | host | 111.0 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 803.0 | 30% |
| dependency lists (counting sort) | host | 91.7 | 3% |
| statistics pass (+ freeing the scan device) | pass | 186.2 | 7% |
| dictionary pass | pass | 182.7 | 7% |
| write pass | pass | 978.8 | 36% |
| report, free, unmap, exit | exit | 2.8 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.4 |
| setup | 0.0 |
| compute | 1084.1 |
| host | 236.6 |
| pass | 1347.7 |
| exit | 2.8 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 1

wall 6396 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 235.9 | 4% |
| estimate line count (first 64 MiB) | host | 33.7 | 1% |
| CUDA context | setup | 181.0 | 3% |
| copy text to GPU | copy | 123.0 | 2% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 44.1 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 98.0 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 206.6 | 3% |
| step 5: find ranks (serial) | host | 98.5 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.9 | 1% |
| steps 6-8: kernels | kernel | 65.8 | 1% |
| steps 6-8: copy columns back | copy | 103.1 | 2% |
| dependency lists (counting sort) | host | 97.0 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1083.3 | 17% |
| dictionary pass | pass | 1131.8 | 18% |
| write pass | pass | 2826.2 | 44% |
| report, free, unmap, exit | exit | 39.4 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 416.9 |
| copy | 469.0 |
| kernel | 208.0 |
| host | 229.5 |
| pass | 5041.3 |
| exit | 39.4 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 8

wall 2694 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 236.5 | 9% |
| estimate line count (first 64 MiB) | host | 34.4 | 1% |
| CUDA context | setup | 163.7 | 6% |
| copy text to GPU | copy | 123.9 | 5% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 42.9 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 97.0 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 205.4 | 8% |
| step 5: find ranks (serial) | host | 97.7 | 4% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.6 | 1% |
| steps 6-8: kernels | kernel | 66.2 | 2% |
| steps 6-8: copy columns back | copy | 88.3 | 3% |
| dependency lists (counting sort) | host | 94.5 | 4% |
| statistics pass (+ freeing the scan device) | pass | 193.1 | 7% |
| dictionary pass | pass | 180.7 | 7% |
| write pass | pass | 959.4 | 36% |
| report, free, unmap, exit | exit | 37.8 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 400.2 |
| copy | 454.7 |
| kernel | 206.1 |
| host | 226.9 |
| pass | 1333.2 |
| exit | 37.8 |

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 1

wall 1282 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 237.7 | 19% |
| estimate line count (first 64 MiB) | host | 33.8 | 3% |
| CUDA context | setup | 162.2 | 13% |
| copy text to GPU | copy | 119.3 | 9% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 43.8 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 72.2 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 45.0 | 4% |
| step 5: find ranks (serial) | host | 117.1 | 9% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 37.6 | 3% |
| steps 6-8: kernels | kernel | 65.7 | 5% |
| steps 6-8: copy columns back | copy | 3.4 | 0% |
| dependency lists (counting sort) | host | 44.5 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 22.5 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 46.0 | 4% |
| statistics pass: observe the distinct values | pass | 14.9 | 1% |
| dictionary pass | pass | 10.2 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 57.2 | 4% |
| write pass: write the packed ranks to the file | pass | 110.7 | 9% |
| report, free, unmap, exit | exit | 43.5 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 399.8 |
| copy | 228.1 |
| kernel | 227.7 |
| host | 195.6 |
| pass | 193.0 |
| exit | 43.5 |

GPU write pass (median): upload_ms 0.2, distinct_ms 46.0, kernels_ms 14.5, download_ms 23.5; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 8

wall 1282 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 235.8 | 18% |
| estimate line count (first 64 MiB) | host | 33.8 | 3% |
| CUDA context | setup | 160.7 | 13% |
| copy text to GPU | copy | 118.4 | 9% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 43.0 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 72.7 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 45.2 | 4% |
| step 5: find ranks (serial) | host | 116.9 | 9% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 37.8 | 3% |
| steps 6-8: kernels | kernel | 66.1 | 5% |
| steps 6-8: copy columns back | copy | 3.5 | 0% |
| dependency lists (counting sort) | host | 44.6 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 22.0 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 46.3 | 4% |
| statistics pass: observe the distinct values | pass | 15.2 | 1% |
| dictionary pass | pass | 10.0 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 56.2 | 4% |
| write pass: write the packed ranks to the file | pass | 109.8 | 9% |
| report, free, unmap, exit | exit | 43.5 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 396.5 |
| copy | 227.5 |
| kernel | 228.1 |
| host | 195.5 |
| pass | 191.2 |
| exit | 43.5 |

GPU write pass (median): upload_ms 0.3, distinct_ms 46.3, kernels_ms 14.5, download_ms 23.5; packed 207.9 MB

