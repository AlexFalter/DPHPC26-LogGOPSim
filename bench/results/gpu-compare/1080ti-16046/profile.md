| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| llama7b_16_rt | scan-cpu | 1 | 8784 | 0 | 0 | 0 | 4522 | 346 | 841 | 901 | 2117 | 56 |
| llama7b_16_rt | scan-cpu | 2 | 5729 | 0 | 0 | 0 | 2308 | 335 | 464 | 461 | 2064 | 97 |
| llama7b_16_rt | scan-gpu | 1 | 5074 | 262 | 359 | 149 | 0 | 368 | 854 | 874 | 2079 | 129 |
| llama7b_16_rt | scan-gpu | 2 | 3575 | 250 | 334 | 141 | 0 | 338 | 447 | 437 | 1540 | 88 |
| llama7b_16_rt | scan-gpu+gr | 1 | 1148 | 266 | 185 | 143 | 0 | 221 | 34 | 21 | 208 | 70 |
| llama7b_16_rt | scan-gpu+gr | 2 | 1112 | 255 | 185 | 145 | 0 | 211 | 34 | 21 | 190 | 72 |
| llama7b_16_rt | scan-gpu+gr+t | 1 | 1078 | 250 | 182 | 142 | 0 | 207 | 33 | 21 | 187 | 55 |
| llama7b_16_rt | scan-gpu+gr+t | 2 | 1098 | 253 | 185 | 142 | 0 | 208 | 34 | 21 | 189 | 67 |
| moe8x8b_64_rt | scan-cpu | 1 | 17843 | 0 | 0 | 0 | 9274 | 626 | 1753 | 1785 | 4345 | 61 |
| moe8x8b_64_rt | scan-cpu | 2 | 10702 | 0 | 0 | 0 | 4814 | 646 | 910 | 914 | 3329 | 88 |
| moe8x8b_64_rt | scan-gpu | 1 | 10391 | 265 | 767 | 310 | 0 | 648 | 1854 | 1839 | 4574 | 134 |
| moe8x8b_64_rt | scan-gpu | 2 | 8370 | 262 | 770 | 307 | 0 | 639 | 979 | 948 | 4328 | 136 |
| moe8x8b_64_rt | scan-gpu+gr | 1 | 1886 | 258 | 467 | 273 | 0 | 422 | 28 | 18 | 352 | 68 |
| moe8x8b_64_rt | scan-gpu+gr | 2 | 1922 | 267 | 465 | 274 | 0 | 423 | 28 | 18 | 353 | 93 |
| moe8x8b_64_rt | scan-gpu+gr+t | 1 | 1935 | 277 | 479 | 273 | 0 | 419 | 28 | 18 | 357 | 84 |
| moe8x8b_64_rt | scan-gpu+gr+t | 2 | 1933 | 272 | 476 | 272 | 0 | 424 | 28 | 18 | 361 | 83 |
| stencil3d-p64-n1e7 | scan-cpu | 1 | 16782 | 0 | 0 | 0 | 7393 | 570 | 1779 | 2231 | 4702 | 107 |
| stencil3d-p64-n1e7 | scan-cpu | 2 | 10367 | 0 | 0 | 0 | 3966 | 609 | 932 | 1486 | 3332 | 42 |
| stencil3d-p64-n1e7 | scan-gpu | 1 | 10977 | 269 | 727 | 274 | 0 | 599 | 1831 | 2278 | 4868 | 131 |
| stencil3d-p64-n1e7 | scan-gpu | 2 | 7136 | 263 | 727 | 274 | 0 | 582 | 963 | 1491 | 2717 | 119 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 1 | 1488 | 255 | 362 | 225 | 0 | 373 | 3 | 9 | 197 | 65 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 2 | 1492 | 255 | 366 | 224 | 0 | 373 | 3 | 9 | 198 | 63 |
| stencil3d-p64-n1e7 | scan-gpu+gr+t | 1 | 1557 | 254 | 411 | 226 | 0 | 378 | 3 | 9 | 199 | 77 |
| stencil3d-p64-n1e7 | scan-gpu+gr+t | 2 | 1632 | 259 | 464 | 225 | 0 | 390 | 3 | 10 | 198 | 83 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 1

wall 16782 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 51.8 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 509.0 | 3% |
| steps 3-4: record line ends, classify | compute | 1613.7 | 10% |
| step 5: find ranks (serial) | host | 234.7 | 1% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 5289.0 | 32% |
| dependency lists (counting sort) | host | 283.8 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1779.5 | 11% |
| dictionary pass | pass | 2231.0 | 13% |
| write pass | pass | 4701.6 | 28% |
| report, free, unmap, exit | exit | 45.2 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.5 |
| setup | 0.0 |
| compute | 7411.8 |
| host | 570.4 |
| pass | 8712.1 |
| exit | 45.2 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 2

wall 10367 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 51.7 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 265.8 | 3% |
| steps 3-4: record line ends, classify | compute | 847.5 | 8% |
| step 5: find ranks (serial) | host | 244.8 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2852.4 | 28% |
| dependency lists (counting sort) | host | 311.4 | 3% |
| statistics pass (+ freeing the scan device) | pass | 932.0 | 9% |
| dictionary pass | pass | 1485.9 | 14% |
| write pass | pass | 3332.2 | 32% |
| report, free, unmap, exit | exit | 48.6 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.6 |
| setup | 0.0 |
| compute | 3965.7 |
| host | 608.2 |
| pass | 5750.2 |
| exit | 48.6 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 1

wall 10977 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 29.5 | 0% |
| estimate line count (first 64 MiB) | host | 62.6 | 1% |
| CUDA context | setup | 239.0 | 2% |
| copy text to GPU | copy | 115.9 | 1% |
| copy custom field names to GPU | copy | 2.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 34.6 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 163.7 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 232.1 | 2% |
| step 5: find ranks (serial) | host | 247.3 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 70.8 | 1% |
| steps 6-8: kernels | kernel | 74.2 | 1% |
| steps 6-8: copy columns back | copy | 309.6 | 3% |
| dependency lists (counting sort) | host | 291.5 | 3% |
| statistics pass (+ freeing the scan device) | pass | 1830.8 | 17% |
| dictionary pass | pass | 2277.9 | 21% |
| write pass | pass | 4868.4 | 44% |
| report, free, unmap, exit | exit | 112.1 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.3 |
| setup | 268.5 |
| copy | 730.7 |
| kernel | 272.5 |
| host | 601.8 |
| pass | 8977.1 |
| exit | 112.1 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 2

wall 7136 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 26.3 | 0% |
| estimate line count (first 64 MiB) | host | 50.5 | 1% |
| CUDA context | setup | 236.9 | 3% |
| copy text to GPU | copy | 115.3 | 2% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 34.0 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 165.1 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 230.9 | 3% |
| step 5: find ranks (serial) | host | 245.2 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 82.3 | 1% |
| steps 6-8: kernels | kernel | 74.0 | 1% |
| steps 6-8: copy columns back | copy | 302.0 | 4% |
| dependency lists (counting sort) | host | 284.5 | 4% |
| statistics pass (+ freeing the scan device) | pass | 963.4 | 14% |
| dictionary pass | pass | 1491.1 | 21% |
| write pass | pass | 2717.2 | 38% |
| report, free, unmap, exit | exit | 101.5 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.9 |
| setup | 263.2 |
| copy | 730.7 |
| kernel | 273.2 |
| host | 580.6 |
| pass | 5171.7 |
| exit | 101.5 |

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 1

wall 1488 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 26.5 | 2% |
| estimate line count (first 64 MiB) | host | 50.1 | 3% |
| CUDA context | setup | 228.1 | 15% |
| copy text to GPU | copy | 111.5 | 7% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 34.6 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 85.3 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 201.5 | 14% |
| step 5: find ranks (serial) | host | 234.3 | 16% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 33.0 | 2% |
| steps 6-8: kernels | kernel | 73.7 | 5% |
| steps 6-8: copy columns back | copy | 10.5 | 1% |
| dependency lists (counting sort) | host | 89.9 | 6% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 5.7 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 31.2 | 2% |
| statistics pass: observe the distinct values | pass | 2.9 | 0% |
| dictionary pass | pass | 9.3 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 131.3 | 9% |
| write pass: write the packed ranks to the file | pass | 67.0 | 5% |
| report, free, unmap, exit | exit | 62.8 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.0 |
| setup | 254.7 |
| copy | 362.7 |
| kernel | 224.8 |
| host | 374.5 |
| pass | 210.5 |
| exit | 62.8 |

GPU write pass (median): upload_ms 0.1, distinct_ms 31.2, kernels_ms 16.7, download_ms 16.8, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 2

wall 1492 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.8 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 26.3 | 2% |
| estimate line count (first 64 MiB) | host | 50.0 | 3% |
| CUDA context | setup | 228.1 | 15% |
| copy text to GPU | copy | 113.6 | 8% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 34.5 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 84.2 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 198.3 | 13% |
| step 5: find ranks (serial) | host | 235.4 | 16% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 32.8 | 2% |
| steps 6-8: kernels | kernel | 73.8 | 5% |
| steps 6-8: copy columns back | copy | 12.6 | 1% |
| dependency lists (counting sort) | host | 87.7 | 6% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 5.8 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 30.9 | 2% |
| statistics pass: observe the distinct values | pass | 3.0 | 0% |
| dictionary pass | pass | 9.4 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 130.7 | 9% |
| write pass: write the packed ranks to the file | pass | 66.6 | 4% |
| report, free, unmap, exit | exit | 59.7 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.8 |
| setup | 254.3 |
| copy | 363.4 |
| kernel | 223.4 |
| host | 373.5 |
| pass | 209.6 |
| exit | 59.7 |

GPU write pass (median): upload_ms 0.1, distinct_ms 30.9, kernels_ms 16.7, download_ms 17.2, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr+t --threads 1

wall 1557 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 25.5 | 2% |
| estimate line count (first 64 MiB) | host | 50.9 | 3% |
| CUDA context | setup | 228.1 | 15% |
| map the text's pages on the CPU | copy | 24.3 | 2% |
| copy text to GPU | copy | 101.3 | 7% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 36.0 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 84.2 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 199.3 | 13% |
| step 5: find ranks (serial) | host | 237.0 | 15% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 64.9 | 4% |
| steps 6-8: kernels | kernel | 73.7 | 5% |
| steps 6-8: copy columns back | copy | 11.6 | 1% |
| dependency lists (counting sort) | host | 88.5 | 6% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 5.7 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 31.0 | 2% |
| statistics pass: observe the distinct values | pass | 2.9 | 0% |
| dictionary pass | pass | 9.3 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 128.3 | 8% |
| write pass: write the packed ranks to the file | pass | 68.0 | 4% |
| report, free, unmap, exit | exit | 62.8 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.9 |
| setup | 253.6 |
| copy | 407.4 |
| kernel | 224.9 |
| host | 376.7 |
| pass | 208.5 |
| exit | 62.8 |

GPU write pass (median): upload_ms 0.1, distinct_ms 30.9, kernels_ms 16.7, download_ms 17.3, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr+t --threads 2

wall 1632 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 25.4 | 2% |
| estimate line count (first 64 MiB) | host | 62.8 | 4% |
| CUDA context | setup | 232.3 | 14% |
| map the text's pages on the CPU | copy | 24.8 | 2% |
| copy text to GPU | copy | 98.5 | 6% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 35.6 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 84.2 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 202.4 | 12% |
| step 5: find ranks (serial) | host | 238.2 | 15% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 107.8 | 7% |
| steps 6-8: kernels | kernel | 73.7 | 5% |
| steps 6-8: copy columns back | copy | 11.3 | 1% |
| dependency lists (counting sort) | host | 92.3 | 6% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 5.7 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 31.0 | 2% |
| statistics pass: observe the distinct values | pass | 3.0 | 0% |
| dictionary pass | pass | 9.6 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 129.4 | 8% |
| write pass: write the packed ranks to the file | pass | 68.6 | 4% |
| report, free, unmap, exit | exit | 74.8 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.4 |
| setup | 257.8 |
| copy | 451.0 |
| kernel | 224.5 |
| host | 393.7 |
| pass | 210.6 |
| exit | 74.8 |

GPU write pass (median): upload_ms 0.1, distinct_ms 31.0, kernels_ms 16.7, download_ms 17.1, batches 1.0; packed 111.5 MB

### llama7b_16_rt.goal --read scan-cpu --threads 1

wall 8784 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.8 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 52.2 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 266.1 | 3% |
| steps 3-4: record line ends, classify | compute | 876.7 | 10% |
| step 5: find ranks (serial) | host | 116.7 | 1% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 3324.2 | 38% |
| dependency lists (counting sort) | host | 161.3 | 2% |
| statistics pass (+ freeing the scan device) | pass | 840.7 | 10% |
| dictionary pass | pass | 901.0 | 10% |
| write pass | pass | 2117.2 | 24% |
| report, free, unmap, exit | exit | 27.0 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.8 |
| setup | 0.0 |
| compute | 4467.0 |
| host | 330.3 |
| pass | 3858.9 |
| exit | 27.0 |

### llama7b_16_rt.goal --read scan-cpu --threads 2

wall 5729 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 52.7 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 137.3 | 2% |
| steps 3-4: record line ends, classify | compute | 460.9 | 8% |
| step 5: find ranks (serial) | host | 115.5 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1712.6 | 30% |
| dependency lists (counting sort) | host | 164.6 | 3% |
| statistics pass (+ freeing the scan device) | pass | 464.1 | 8% |
| dictionary pass | pass | 461.2 | 8% |
| write pass | pass | 2063.6 | 36% |
| report, free, unmap, exit | exit | 26.6 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.4 |
| setup | 0.0 |
| compute | 2310.8 |
| host | 333.0 |
| pass | 2988.9 |
| exit | 26.6 |

### llama7b_16_rt.goal --read scan-gpu --threads 1

wall 5074 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 28.6 | 1% |
| estimate line count (first 64 MiB) | host | 62.3 | 1% |
| CUDA context | setup | 235.1 | 5% |
| copy text to GPU | copy | 59.0 | 1% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 15.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 88.3 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 120.6 | 2% |
| step 5: find ranks (serial) | host | 114.8 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.3 | 0% |
| steps 6-8: kernels | kernel | 45.7 | 1% |
| steps 6-8: copy columns back | copy | 156.1 | 3% |
| dependency lists (counting sort) | host | 189.8 | 4% |
| statistics pass (+ freeing the scan device) | pass | 853.8 | 17% |
| dictionary pass | pass | 874.1 | 17% |
| write pass | pass | 2079.1 | 41% |
| report, free, unmap, exit | exit | 99.2 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.0 |
| setup | 263.6 |
| copy | 354.3 |
| kernel | 149.4 |
| host | 367.1 |
| pass | 3807.0 |
| exit | 99.2 |

### llama7b_16_rt.goal --read scan-gpu --threads 2

wall 3575 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 27.3 | 1% |
| estimate line count (first 64 MiB) | host | 49.9 | 1% |
| CUDA context | setup | 225.3 | 6% |
| copy text to GPU | copy | 54.2 | 2% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 15.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 81.8 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 109.1 | 3% |
| step 5: find ranks (serial) | host | 111.6 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 16.0 | 0% |
| steps 6-8: kernels | kernel | 43.6 | 1% |
| steps 6-8: copy columns back | copy | 153.6 | 4% |
| dependency lists (counting sort) | host | 175.3 | 5% |
| statistics pass (+ freeing the scan device) | pass | 447.0 | 13% |
| dictionary pass | pass | 437.2 | 12% |
| write pass | pass | 1539.6 | 43% |
| report, free, unmap, exit | exit | 62.1 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.9 |
| setup | 252.5 |
| copy | 333.3 |
| kernel | 141.0 |
| host | 337.1 |
| pass | 2423.8 |
| exit | 62.1 |

### llama7b_16_rt.goal --read scan-gpu+gr --threads 1

wall 1148 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 27.0 | 2% |
| estimate line count (first 64 MiB) | host | 62.7 | 5% |
| CUDA context | setup | 239.4 | 21% |
| copy text to GPU | copy | 55.0 | 5% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 15.1 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 42.4 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 99.8 | 9% |
| step 5: find ranks (serial) | host | 114.2 | 10% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.1 | 1% |
| steps 6-8: kernels | kernel | 43.6 | 4% |
| steps 6-8: copy columns back | copy | 6.0 | 1% |
| dependency lists (counting sort) | host | 45.0 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 2.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 40.3 | 4% |
| statistics pass: observe the distinct values | pass | 33.8 | 3% |
| dictionary pass | pass | 21.1 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 91.1 | 8% |
| write pass: write the packed ranks to the file | pass | 115.9 | 10% |
| report, free, unmap, exit | exit | 63.1 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.1 |
| setup | 266.4 |
| copy | 180.9 |
| kernel | 141.5 |
| host | 222.1 |
| pass | 261.9 |
| exit | 63.1 |

GPU write pass (median): upload_ms 0.1, distinct_ms 40.3, kernels_ms 8.2, download_ms 14.5, batches 1.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr --threads 2

wall 1112 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.8 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 26.3 | 2% |
| estimate line count (first 64 MiB) | host | 49.8 | 4% |
| CUDA context | setup | 231.5 | 21% |
| copy text to GPU | copy | 54.9 | 5% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 15.6 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 42.5 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 100.7 | 9% |
| step 5: find ranks (serial) | host | 114.9 | 10% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 19.1 | 2% |
| steps 6-8: kernels | kernel | 45.3 | 4% |
| steps 6-8: copy columns back | copy | 5.6 | 1% |
| dependency lists (counting sort) | host | 46.0 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 2.7 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 41.1 | 4% |
| statistics pass: observe the distinct values | pass | 33.6 | 3% |
| dictionary pass | pass | 21.2 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 93.5 | 8% |
| write pass: write the packed ranks to the file | pass | 96.0 | 9% |
| report, free, unmap, exit | exit | 56.7 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.8 |
| setup | 257.8 |
| copy | 183.3 |
| kernel | 144.4 |
| host | 210.9 |
| pass | 244.3 |
| exit | 56.7 |

GPU write pass (median): upload_ms 0.1, distinct_ms 41.0, kernels_ms 8.2, download_ms 14.9, batches 1.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr+t --threads 1

wall 1078 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.7 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 24.2 | 2% |
| estimate line count (first 64 MiB) | host | 49.7 | 5% |
| CUDA context | setup | 223.6 | 21% |
| map the text's pages on the CPU | copy | 11.1 | 1% |
| copy text to GPU | copy | 48.8 | 5% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 15.7 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 42.4 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 97.8 | 9% |
| step 5: find ranks (serial) | host | 112.9 | 10% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 16.1 | 1% |
| steps 6-8: kernels | kernel | 43.7 | 4% |
| steps 6-8: copy columns back | copy | 5.5 | 1% |
| dependency lists (counting sort) | host | 43.6 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 2.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 40.2 | 4% |
| statistics pass: observe the distinct values | pass | 33.5 | 3% |
| dictionary pass | pass | 21.0 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 92.0 | 9% |
| write pass: write the packed ranks to the file | pass | 94.2 | 9% |
| report, free, unmap, exit | exit | 55.5 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.7 |
| setup | 247.8 |
| copy | 182.3 |
| kernel | 142.0 |
| host | 206.4 |
| pass | 240.7 |
| exit | 55.5 |

GPU write pass (median): upload_ms 0.1, distinct_ms 40.2, kernels_ms 8.2, download_ms 14.1, batches 1.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr+t --threads 2

wall 1098 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.7 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 26.9 | 2% |
| estimate line count (first 64 MiB) | host | 50.0 | 5% |
| CUDA context | setup | 224.6 | 20% |
| map the text's pages on the CPU | copy | 11.1 | 1% |
| copy text to GPU | copy | 51.0 | 5% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 15.1 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 42.4 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 98.6 | 9% |
| step 5: find ranks (serial) | host | 113.0 | 10% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 16.4 | 1% |
| steps 6-8: kernels | kernel | 43.7 | 4% |
| steps 6-8: copy columns back | copy | 5.6 | 1% |
| dependency lists (counting sort) | host | 43.6 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 2.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 40.4 | 4% |
| statistics pass: observe the distinct values | pass | 33.7 | 3% |
| dictionary pass | pass | 21.2 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 94.5 | 9% |
| write pass: write the packed ranks to the file | pass | 93.7 | 9% |
| report, free, unmap, exit | exit | 53.4 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.7 |
| setup | 251.5 |
| copy | 185.7 |
| kernel | 141.6 |
| host | 206.9 |
| pass | 243.2 |
| exit | 53.4 |

GPU write pass (median): upload_ms 0.1, distinct_ms 40.4, kernels_ms 8.2, download_ms 14.2, batches 1.0; packed 91.7 MB

### moe8x8b_64_rt.goal --read scan-cpu --threads 1

wall 17843 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 51.6 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 544.6 | 3% |
| steps 3-4: record line ends, classify | compute | 1802.4 | 10% |
| step 5: find ranks (serial) | host | 252.0 | 1% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 6915.2 | 39% |
| dependency lists (counting sort) | host | 321.3 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1753.4 | 10% |
| dictionary pass | pass | 1784.7 | 10% |
| write pass | pass | 4344.8 | 24% |
| report, free, unmap, exit | exit | 51.7 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.6 |
| setup | 0.0 |
| compute | 9262.1 |
| host | 625.1 |
| pass | 7882.8 |
| exit | 51.7 |

### moe8x8b_64_rt.goal --read scan-cpu --threads 2

wall 10702 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.7 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 51.1 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 282.2 | 3% |
| steps 3-4: record line ends, classify | compute | 954.5 | 9% |
| step 5: find ranks (serial) | host | 260.7 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 3588.4 | 34% |
| dependency lists (counting sort) | host | 335.0 | 3% |
| statistics pass (+ freeing the scan device) | pass | 909.7 | 9% |
| dictionary pass | pass | 914.3 | 9% |
| write pass | pass | 3329.4 | 31% |
| report, free, unmap, exit | exit | 52.2 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.7 |
| setup | 0.0 |
| compute | 4825.0 |
| host | 647.0 |
| pass | 5153.5 |
| exit | 52.2 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 1

wall 10391 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 26.7 | 0% |
| estimate line count (first 64 MiB) | host | 62.5 | 1% |
| CUDA context | setup | 238.1 | 2% |
| copy text to GPU | copy | 130.1 | 1% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 36.0 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 180.2 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 247.8 | 2% |
| step 5: find ranks (serial) | host | 263.6 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 53.3 | 1% |
| steps 6-8: kernels | kernel | 93.5 | 1% |
| steps 6-8: copy columns back | copy | 338.5 | 3% |
| dependency lists (counting sort) | host | 326.7 | 3% |
| statistics pass (+ freeing the scan device) | pass | 1853.8 | 18% |
| dictionary pass | pass | 1838.6 | 18% |
| write pass | pass | 4574.5 | 44% |
| report, free, unmap, exit | exit | 118.7 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.0 |
| setup | 264.8 |
| copy | 770.0 |
| kernel | 309.7 |
| host | 653.2 |
| pass | 8266.8 |
| exit | 118.7 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 2

wall 8370 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 24.1 | 0% |
| estimate line count (first 64 MiB) | host | 51.4 | 1% |
| CUDA context | setup | 236.4 | 3% |
| copy text to GPU | copy | 125.6 | 2% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 35.6 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 178.5 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 245.7 | 3% |
| step 5: find ranks (serial) | host | 262.6 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 64.4 | 1% |
| steps 6-8: kernels | kernel | 93.5 | 1% |
| steps 6-8: copy columns back | copy | 331.9 | 4% |
| dependency lists (counting sort) | host | 325.5 | 4% |
| statistics pass (+ freeing the scan device) | pass | 979.4 | 12% |
| dictionary pass | pass | 947.5 | 11% |
| write pass | pass | 4328.3 | 52% |
| report, free, unmap, exit | exit | 122.0 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.1 |
| setup | 260.5 |
| copy | 767.9 |
| kernel | 307.6 |
| host | 639.9 |
| pass | 6255.2 |
| exit | 122.0 |

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 1

wall 1886 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 27.9 | 1% |
| estimate line count (first 64 MiB) | host | 62.7 | 3% |
| CUDA context | setup | 230.1 | 12% |
| copy text to GPU | copy | 127.4 | 7% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 36.2 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 90.8 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 216.4 | 11% |
| step 5: find ranks (serial) | host | 262.9 | 14% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 106.5 | 6% |
| steps 6-8: kernels | kernel | 93.3 | 5% |
| steps 6-8: copy columns back | copy | 10.6 | 1% |
| dependency lists (counting sort) | host | 95.4 | 5% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 5.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 53.0 | 3% |
| statistics pass: observe the distinct values | pass | 27.9 | 1% |
| dictionary pass | pass | 17.6 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 201.5 | 11% |
| write pass: write the packed ranks to the file | pass | 150.5 | 8% |
| report, free, unmap, exit | exit | 66.2 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.1 |
| setup | 257.9 |
| copy | 466.7 |
| kernel | 273.4 |
| host | 421.2 |
| pass | 397.5 |
| exit | 66.2 |

GPU write pass (median): upload_ms 0.1, distinct_ms 53.0, kernels_ms 18.3, download_ms 32.6, batches 1.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 2

wall 1922 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 25.2 | 1% |
| estimate line count (first 64 MiB) | host | 62.8 | 3% |
| CUDA context | setup | 241.2 | 13% |
| copy text to GPU | copy | 123.2 | 6% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 36.2 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 90.8 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 217.4 | 11% |
| step 5: find ranks (serial) | host | 263.3 | 14% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 99.3 | 5% |
| steps 6-8: kernels | kernel | 93.4 | 5% |
| steps 6-8: copy columns back | copy | 10.7 | 1% |
| dependency lists (counting sort) | host | 99.8 | 5% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 5.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 52.5 | 3% |
| statistics pass: observe the distinct values | pass | 28.3 | 1% |
| dictionary pass | pass | 18.3 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 202.6 | 11% |
| write pass: write the packed ranks to the file | pass | 152.3 | 8% |
| report, free, unmap, exit | exit | 72.0 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.3 |
| setup | 266.5 |
| copy | 456.5 |
| kernel | 272.8 |
| host | 426.2 |
| pass | 401.5 |
| exit | 72.0 |

GPU write pass (median): upload_ms 0.1, distinct_ms 52.4, kernels_ms 18.3, download_ms 32.5, batches 1.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr+t --threads 1

wall 1935 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.7 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 28.6 | 1% |
| estimate line count (first 64 MiB) | host | 62.1 | 3% |
| CUDA context | setup | 249.0 | 13% |
| map the text's pages on the CPU | copy | 25.7 | 1% |
| copy text to GPU | copy | 115.6 | 6% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 35.7 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 90.8 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 215.7 | 11% |
| step 5: find ranks (serial) | host | 261.6 | 14% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 98.2 | 5% |
| steps 6-8: kernels | kernel | 93.3 | 5% |
| steps 6-8: copy columns back | copy | 10.5 | 1% |
| dependency lists (counting sort) | host | 96.8 | 5% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 5.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 51.8 | 3% |
| statistics pass: observe the distinct values | pass | 28.1 | 1% |
| dictionary pass | pass | 17.7 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 206.1 | 11% |
| write pass: write the packed ranks to the file | pass | 153.5 | 8% |
| report, free, unmap, exit | exit | 69.3 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.7 |
| setup | 277.6 |
| copy | 471.6 |
| kernel | 271.6 |
| host | 420.8 |
| pass | 405.3 |
| exit | 69.3 |

GPU write pass (median): upload_ms 0.1, distinct_ms 51.8, kernels_ms 18.3, download_ms 32.9, batches 1.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr+t --threads 2

wall 1933 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 31.0 | 2% |
| estimate line count (first 64 MiB) | host | 62.6 | 3% |
| CUDA context | setup | 243.9 | 13% |
| map the text's pages on the CPU | copy | 25.9 | 1% |
| copy text to GPU | copy | 114.2 | 6% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 35.7 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 90.8 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 217.3 | 11% |
| step 5: find ranks (serial) | host | 266.9 | 14% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 91.9 | 5% |
| steps 6-8: kernels | kernel | 93.3 | 5% |
| steps 6-8: copy columns back | copy | 11.8 | 1% |
| dependency lists (counting sort) | host | 96.7 | 5% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 5.5 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 51.9 | 3% |
| statistics pass: observe the distinct values | pass | 27.8 | 1% |
| dictionary pass | pass | 17.7 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 205.3 | 11% |
| write pass: write the packed ranks to the file | pass | 153.6 | 8% |
| report, free, unmap, exit | exit | 82.9 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.0 |
| setup | 274.9 |
| copy | 467.0 |
| kernel | 271.7 |
| host | 426.6 |
| pass | 404.4 |
| exit | 82.9 |

GPU write pass (median): upload_ms 0.1, distinct_ms 51.8, kernels_ms 18.4, download_ms 33.7, batches 1.0; packed 207.9 MB

