| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| llama7b_16_rt | scan-cpu | 1 | 6853 | 0 | 0 | 0 | 3436 | 273 | 681 | 721 | 1719 | 22 |
| llama7b_16_rt | scan-cpu | 3 | 3384 | 0 | 0 | 0 | 1277 | 287 | 264 | 263 | 1269 | 23 |
| llama7b_16_rt | scan-gpu | 1 | 4205 | 239 | 301 | 67 | 0 | 284 | 683 | 746 | 1765 | 121 |
| llama7b_16_rt | scan-gpu | 3 | 2524 | 221 | 300 | 56 | 0 | 276 | 258 | 264 | 1020 | 129 |
| llama7b_16_rt | scan-gpu+gr | 1 | 916 | 217 | 166 | 55 | 0 | 172 | 28 | 18 | 150 | 109 |
| llama7b_16_rt | scan-gpu+gr | 3 | 927 | 223 | 166 | 56 | 0 | 173 | 28 | 18 | 150 | 112 |
| llama7b_16_rt | scan-gpu+gr+t | 1 | 955 | 233 | 180 | 56 | 0 | 186 | 28 | 18 | 150 | 103 |
| llama7b_16_rt | scan-gpu+gr+t | 3 | 932 | 222 | 176 | 56 | 0 | 171 | 28 | 18 | 150 | 110 |
| moe8x8b_64_rt | scan-cpu | 1 | 15585 | 0 | 0 | 0 | 7736 | 578 | 1621 | 1622 | 3951 | 77 |
| moe8x8b_64_rt | scan-cpu | 3 | 7355 | 0 | 0 | 0 | 2959 | 574 | 569 | 564 | 2819 | -130 |
| moe8x8b_64_rt | scan-gpu | 1 | 8508 | 236 | 645 | 120 | 0 | 549 | 1510 | 1573 | 3725 | 149 |
| moe8x8b_64_rt | scan-gpu | 3 | 4914 | 221 | 644 | 119 | 0 | 532 | 567 | 562 | 2151 | 119 |
| moe8x8b_64_rt | scan-gpu+gr | 1 | 1431 | 221 | 356 | 89 | 0 | 326 | 23 | 15 | 295 | 105 |
| moe8x8b_64_rt | scan-gpu+gr | 3 | 1433 | 220 | 356 | 89 | 0 | 324 | 23 | 15 | 295 | 110 |
| moe8x8b_64_rt | scan-gpu+gr+t | 1 | 1487 | 236 | 385 | 89 | 0 | 335 | 23 | 15 | 295 | 110 |
| moe8x8b_64_rt | scan-gpu+gr+t | 3 | 1445 | 222 | 377 | 89 | 0 | 321 | 23 | 15 | 294 | 104 |
| stencil3d-p64-n1e7 | scan-cpu | 1 | 13797 | 0 | 0 | 0 | 6063 | 501 | 1486 | 1830 | 3871 | 45 |
| stencil3d-p64-n1e7 | scan-cpu | 3 | 6228 | 0 | 0 | 0 | 2276 | 518 | 571 | 919 | 1903 | 41 |
| stencil3d-p64-n1e7 | scan-gpu | 1 | 8997 | 235 | 594 | 108 | 0 | 499 | 1516 | 1898 | 4015 | 131 |
| stencil3d-p64-n1e7 | scan-gpu | 3 | 5502 | 221 | 602 | 108 | 0 | 501 | 565 | 929 | 2454 | 122 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 1 | 1216 | 233 | 337 | 65 | 0 | 312 | 2 | 8 | 159 | 99 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 3 | 1218 | 232 | 335 | 65 | 0 | 312 | 2 | 8 | 159 | 104 |
| stencil3d-p64-n1e7 | scan-gpu+gr+t | 1 | 1226 | 222 | 356 | 65 | 0 | 315 | 2 | 8 | 160 | 98 |
| stencil3d-p64-n1e7 | scan-gpu+gr+t | 3 | 1248 | 232 | 360 | 65 | 0 | 315 | 2 | 8 | 159 | 105 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 1

wall 13797 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 45.0 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 426.9 | 3% |
| steps 3-4: record line ends, classify | compute | 1249.5 | 9% |
| step 5: find ranks (serial) | host | 210.7 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 4382.1 | 32% |
| dependency lists (counting sort) | host | 242.5 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1486.2 | 11% |
| dictionary pass | pass | 1830.5 | 13% |
| write pass | pass | 3871.4 | 28% |
| report, free, unmap, exit | exit | 36.3 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.1 |
| setup | 0.0 |
| compute | 6058.5 |
| host | 498.3 |
| pass | 7188.1 |
| exit | 36.3 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 3

wall 6228 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 44.7 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 160.4 | 3% |
| steps 3-4: record line ends, classify | compute | 460.6 | 7% |
| step 5: find ranks (serial) | host | 210.3 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1656.2 | 27% |
| dependency lists (counting sort) | host | 263.4 | 4% |
| statistics pass (+ freeing the scan device) | pass | 571.1 | 9% |
| dictionary pass | pass | 918.8 | 15% |
| write pass | pass | 1903.3 | 31% |
| report, free, unmap, exit | exit | 36.8 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.1 |
| setup | 0.0 |
| compute | 2277.2 |
| host | 518.7 |
| pass | 3393.2 |
| exit | 36.8 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 1

wall 8997 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 75.3 | 1% |
| estimate line count (first 64 MiB) | host | 56.7 | 1% |
| CUDA context | setup | 160.0 | 2% |
| copy text to GPU | copy | 118.0 | 1% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.2 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 79.9 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 196.0 | 2% |
| step 5: find ranks (serial) | host | 208.8 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.4 | 0% |
| steps 6-8: kernels | kernel | 20.0 | 0% |
| steps 6-8: copy columns back | copy | 243.3 | 3% |
| dependency lists (counting sort) | host | 235.4 | 3% |
| statistics pass (+ freeing the scan device) | pass | 1516.1 | 17% |
| dictionary pass | pass | 1898.2 | 21% |
| write pass | pass | 4015.0 | 45% |
| report, free, unmap, exit | exit | 121.4 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.2 |
| setup | 235.3 |
| copy | 594.0 |
| kernel | 108.0 |
| host | 501.2 |
| pass | 7429.4 |
| exit | 121.4 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 3

wall 5502 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 74.4 | 1% |
| estimate line count (first 64 MiB) | host | 42.0 | 1% |
| CUDA context | setup | 147.0 | 3% |
| copy text to GPU | copy | 118.0 | 2% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.2 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 79.9 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 199.1 | 4% |
| step 5: find ranks (serial) | host | 211.3 | 4% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.5 | 1% |
| steps 6-8: kernels | kernel | 20.0 | 0% |
| steps 6-8: copy columns back | copy | 248.0 | 5% |
| dependency lists (counting sort) | host | 246.0 | 4% |
| statistics pass (+ freeing the scan device) | pass | 565.5 | 10% |
| dictionary pass | pass | 928.9 | 17% |
| write pass | pass | 2454.0 | 45% |
| report, free, unmap, exit | exit | 125.2 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.3 |
| setup | 221.4 |
| copy | 601.9 |
| kernel | 108.1 |
| host | 499.6 |
| pass | 3948.4 |
| exit | 125.2 |

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 1

wall 1216 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 72.8 | 6% |
| estimate line count (first 64 MiB) | host | 56.6 | 5% |
| CUDA context | setup | 160.2 | 13% |
| copy text to GPU | copy | 118.1 | 10% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.2 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 12.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 176.3 | 14% |
| step 5: find ranks (serial) | host | 212.0 | 17% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.5 | 3% |
| steps 6-8: kernels | kernel | 20.0 | 2% |
| steps 6-8: copy columns back | copy | 1.6 | 0% |
| dependency lists (counting sort) | host | 48.4 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 4.1 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 24.3 | 2% |
| statistics pass: observe the distinct values | pass | 2.5 | 0% |
| dictionary pass | pass | 8.0 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 97.1 | 8% |
| write pass: write the packed ranks to the file | pass | 62.1 | 5% |
| report, free, unmap, exit | exit | 94.6 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.0 |
| setup | 233.0 |
| copy | 337.0 |
| kernel | 64.9 |
| host | 317.2 |
| pass | 169.6 |
| exit | 94.6 |

GPU write pass (median): upload_ms 0.0, distinct_ms 24.3, kernels_ms 5.1, download_ms 15.7, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 3

wall 1218 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 73.1 | 6% |
| estimate line count (first 64 MiB) | host | 56.7 | 5% |
| CUDA context | setup | 159.1 | 13% |
| copy text to GPU | copy | 118.0 | 10% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.2 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 12.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 174.5 | 14% |
| step 5: find ranks (serial) | host | 211.1 | 17% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.5 | 3% |
| steps 6-8: kernels | kernel | 20.0 | 2% |
| steps 6-8: copy columns back | copy | 1.6 | 0% |
| dependency lists (counting sort) | host | 46.2 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 4.1 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 24.3 | 2% |
| statistics pass: observe the distinct values | pass | 2.4 | 0% |
| dictionary pass | pass | 7.9 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 97.0 | 8% |
| write pass: write the packed ranks to the file | pass | 62.0 | 5% |
| report, free, unmap, exit | exit | 99.7 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.1 |
| setup | 232.2 |
| copy | 335.1 |
| kernel | 64.9 |
| host | 314.3 |
| pass | 169.4 |
| exit | 99.7 |

GPU write pass (median): upload_ms 0.0, distinct_ms 24.3, kernels_ms 5.1, download_ms 15.8, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr+t --threads 1

wall 1226 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 73.2 | 6% |
| estimate line count (first 64 MiB) | host | 56.7 | 5% |
| CUDA context | setup | 147.8 | 12% |
| map the text's pages on the CPU | copy | 19.9 | 2% |
| copy text to GPU | copy | 118.0 | 10% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.2 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 12.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 175.4 | 14% |
| step 5: find ranks (serial) | host | 211.1 | 17% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.5 | 3% |
| steps 6-8: kernels | kernel | 20.0 | 2% |
| steps 6-8: copy columns back | copy | 1.6 | 0% |
| dependency lists (counting sort) | host | 47.9 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 4.1 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 24.3 | 2% |
| statistics pass: observe the distinct values | pass | 2.5 | 0% |
| dictionary pass | pass | 8.1 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 97.3 | 8% |
| write pass: write the packed ranks to the file | pass | 62.2 | 5% |
| report, free, unmap, exit | exit | 94.2 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.6 |
| setup | 220.9 |
| copy | 355.9 |
| kernel | 64.8 |
| host | 315.9 |
| pass | 170.1 |
| exit | 94.2 |

GPU write pass (median): upload_ms 0.0, distinct_ms 24.2, kernels_ms 5.1, download_ms 15.7, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr+t --threads 3

wall 1248 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 73.5 | 6% |
| estimate line count (first 64 MiB) | host | 56.6 | 5% |
| CUDA context | setup | 158.8 | 13% |
| map the text's pages on the CPU | copy | 25.8 | 2% |
| copy text to GPU | copy | 118.1 | 9% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.2 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 12.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 175.0 | 14% |
| step 5: find ranks (serial) | host | 211.2 | 17% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.5 | 3% |
| steps 6-8: kernels | kernel | 20.0 | 2% |
| steps 6-8: copy columns back | copy | 1.6 | 0% |
| dependency lists (counting sort) | host | 47.2 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 4.1 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 24.2 | 2% |
| statistics pass: observe the distinct values | pass | 2.5 | 0% |
| dictionary pass | pass | 7.9 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 97.2 | 8% |
| write pass: write the packed ranks to the file | pass | 62.3 | 5% |
| report, free, unmap, exit | exit | 100.6 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.1 |
| setup | 232.4 |
| copy | 361.4 |
| kernel | 64.8 |
| host | 315.3 |
| pass | 169.9 |
| exit | 100.6 |

GPU write pass (median): upload_ms 0.0, distinct_ms 24.2, kernels_ms 5.1, download_ms 15.7, batches 1.0; packed 111.5 MB

### llama7b_16_rt.goal --read scan-cpu --threads 1

wall 6853 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 44.6 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 211.1 | 3% |
| steps 3-4: record line ends, classify | compute | 662.5 | 10% |
| step 5: find ranks (serial) | host | 102.1 | 1% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2558.6 | 37% |
| dependency lists (counting sort) | host | 125.5 | 2% |
| statistics pass (+ freeing the scan device) | pass | 681.5 | 10% |
| dictionary pass | pass | 721.5 | 11% |
| write pass | pass | 1719.0 | 25% |
| report, free, unmap, exit | exit | 20.9 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.2 |
| setup | 0.0 |
| compute | 3432.3 |
| host | 272.4 |
| pass | 3122.0 |
| exit | 20.9 |

### llama7b_16_rt.goal --read scan-cpu --threads 3

wall 3384 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.7 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 44.8 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 82.1 | 2% |
| steps 3-4: record line ends, classify | compute | 244.2 | 7% |
| step 5: find ranks (serial) | host | 102.6 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 950.6 | 28% |
| dependency lists (counting sort) | host | 139.1 | 4% |
| statistics pass (+ freeing the scan device) | pass | 264.1 | 8% |
| dictionary pass | pass | 263.2 | 8% |
| write pass | pass | 1269.1 | 38% |
| report, free, unmap, exit | exit | 21.1 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.7 |
| setup | 0.0 |
| compute | 1276.9 |
| host | 286.8 |
| pass | 1796.5 |
| exit | 21.1 |

### llama7b_16_rt.goal --read scan-gpu --threads 1

wall 4205 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 75.8 | 2% |
| estimate line count (first 64 MiB) | host | 56.7 | 1% |
| CUDA context | setup | 163.6 | 4% |
| copy text to GPU | copy | 58.7 | 1% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 5.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 49.3 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 99.8 | 2% |
| step 5: find ranks (serial) | host | 102.0 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.3 | 0% |
| steps 6-8: kernels | kernel | 12.0 | 0% |
| steps 6-8: copy columns back | copy | 123.6 | 3% |
| dependency lists (counting sort) | host | 124.8 | 3% |
| statistics pass (+ freeing the scan device) | pass | 682.9 | 16% |
| dictionary pass | pass | 745.5 | 18% |
| write pass | pass | 1765.2 | 42% |
| report, free, unmap, exit | exit | 113.9 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.2 |
| setup | 239.5 |
| copy | 300.8 |
| kernel | 66.8 |
| host | 283.7 |
| pass | 3193.6 |
| exit | 113.9 |

### llama7b_16_rt.goal --read scan-gpu --threads 3

wall 2524 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.8 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 73.9 | 3% |
| estimate line count (first 64 MiB) | host | 42.1 | 2% |
| CUDA context | setup | 147.1 | 6% |
| copy text to GPU | copy | 58.6 | 2% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 4.9 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 39.2 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 97.0 | 4% |
| step 5: find ranks (serial) | host | 102.8 | 4% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.3 | 1% |
| steps 6-8: kernels | kernel | 12.0 | 0% |
| steps 6-8: copy columns back | copy | 125.6 | 5% |
| dependency lists (counting sort) | host | 131.1 | 5% |
| statistics pass (+ freeing the scan device) | pass | 257.9 | 10% |
| dictionary pass | pass | 264.2 | 10% |
| write pass | pass | 1020.3 | 40% |
| report, free, unmap, exit | exit | 99.6 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.8 |
| setup | 221.1 |
| copy | 299.8 |
| kernel | 56.1 |
| host | 276.4 |
| pass | 1542.4 |
| exit | 99.6 |

### llama7b_16_rt.goal --read scan-gpu+gr --threads 1

wall 916 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 72.3 | 8% |
| estimate line count (first 64 MiB) | host | 42.1 | 5% |
| CUDA context | setup | 145.4 | 16% |
| copy text to GPU | copy | 58.6 | 6% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 4.9 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 6.3 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 85.5 | 9% |
| step 5: find ranks (serial) | host | 103.4 | 11% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.2 | 2% |
| steps 6-8: kernels | kernel | 12.0 | 1% |
| steps 6-8: copy columns back | copy | 1.0 | 0% |
| dependency lists (counting sort) | host | 26.5 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 2.1 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 32.4 | 4% |
| statistics pass: observe the distinct values | pass | 28.3 | 3% |
| dictionary pass | pass | 18.3 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 71.0 | 8% |
| write pass: write the packed ranks to the file | pass | 78.7 | 9% |
| report, free, unmap, exit | exit | 101.8 | 11% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.9 |
| setup | 217.7 |
| copy | 165.7 |
| kernel | 55.5 |
| host | 172.1 |
| pass | 196.4 |
| exit | 101.8 |

GPU write pass (median): upload_ms 0.0, distinct_ms 32.4, kernels_ms 3.0, download_ms 13.0, batches 1.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr --threads 3

wall 927 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 74.9 | 8% |
| estimate line count (first 64 MiB) | host | 42.2 | 5% |
| CUDA context | setup | 148.6 | 16% |
| copy text to GPU | copy | 58.7 | 6% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 4.9 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 6.3 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 85.8 | 9% |
| step 5: find ranks (serial) | host | 103.7 | 11% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.2 | 2% |
| steps 6-8: kernels | kernel | 12.0 | 1% |
| steps 6-8: copy columns back | copy | 1.0 | 0% |
| dependency lists (counting sort) | host | 26.6 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 2.1 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 32.4 | 3% |
| statistics pass: observe the distinct values | pass | 28.4 | 3% |
| dictionary pass | pass | 18.4 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 71.4 | 8% |
| write pass: write the packed ranks to the file | pass | 79.0 | 9% |
| report, free, unmap, exit | exit | 99.5 | 11% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.2 |
| setup | 223.5 |
| copy | 166.1 |
| kernel | 55.6 |
| host | 172.7 |
| pass | 197.2 |
| exit | 99.5 |

GPU write pass (median): upload_ms 0.0, distinct_ms 32.4, kernels_ms 3.0, download_ms 13.0, batches 1.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr+t --threads 1

wall 955 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 73.3 | 8% |
| estimate line count (first 64 MiB) | host | 56.6 | 6% |
| CUDA context | setup | 159.7 | 17% |
| map the text's pages on the CPU | copy | 12.6 | 1% |
| copy text to GPU | copy | 58.6 | 6% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 5.0 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 6.3 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 86.7 | 9% |
| step 5: find ranks (serial) | host | 103.5 | 11% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.2 | 2% |
| steps 6-8: kernels | kernel | 12.0 | 1% |
| steps 6-8: copy columns back | copy | 1.0 | 0% |
| dependency lists (counting sort) | host | 26.4 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 2.1 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 32.5 | 3% |
| statistics pass: observe the distinct values | pass | 28.2 | 3% |
| dictionary pass | pass | 18.4 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 71.2 | 7% |
| write pass: write the packed ranks to the file | pass | 78.8 | 8% |
| report, free, unmap, exit | exit | 98.0 | 10% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.1 |
| setup | 233.1 |
| copy | 179.6 |
| kernel | 55.8 |
| host | 186.7 |
| pass | 196.7 |
| exit | 98.0 |

GPU write pass (median): upload_ms 0.0, distinct_ms 32.5, kernels_ms 3.0, download_ms 13.0, batches 1.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr+t --threads 3

wall 932 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 73.8 | 8% |
| estimate line count (first 64 MiB) | host | 42.0 | 5% |
| CUDA context | setup | 148.5 | 16% |
| map the text's pages on the CPU | copy | 9.6 | 1% |
| copy text to GPU | copy | 58.6 | 6% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 5.0 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 6.3 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 85.8 | 9% |
| step 5: find ranks (serial) | host | 103.0 | 11% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.2 | 2% |
| steps 6-8: kernels | kernel | 12.0 | 1% |
| steps 6-8: copy columns back | copy | 1.0 | 0% |
| dependency lists (counting sort) | host | 26.1 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 2.1 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 32.4 | 3% |
| statistics pass: observe the distinct values | pass | 28.1 | 3% |
| dictionary pass | pass | 18.4 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 71.1 | 8% |
| write pass: write the packed ranks to the file | pass | 78.6 | 8% |
| report, free, unmap, exit | exit | 104.1 | 11% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.1 |
| setup | 222.4 |
| copy | 175.6 |
| kernel | 55.7 |
| host | 171.3 |
| pass | 196.2 |
| exit | 104.1 |

GPU write pass (median): upload_ms 0.0, distinct_ms 32.4, kernels_ms 3.0, download_ms 13.0, batches 1.0; packed 91.7 MB

### moe8x8b_64_rt.goal --read scan-cpu --threads 1

wall 15585 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 46.0 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 467.6 | 3% |
| steps 3-4: record line ends, classify | compute | 1432.2 | 9% |
| step 5: find ranks (serial) | host | 231.3 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 5845.8 | 38% |
| dependency lists (counting sort) | host | 283.9 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1620.5 | 10% |
| dictionary pass | pass | 1621.5 | 10% |
| write pass | pass | 3951.4 | 25% |
| report, free, unmap, exit | exit | 42.6 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.3 |
| setup | 0.0 |
| compute | 7745.6 |
| host | 561.3 |
| pass | 7193.4 |
| exit | 42.6 |

### moe8x8b_64_rt.goal --read scan-cpu --threads 3

wall 7355 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.7 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 47.2 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 179.5 | 2% |
| steps 3-4: record line ends, classify | compute | 554.2 | 8% |
| step 5: find ranks (serial) | host | 244.4 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2224.9 | 30% |
| dependency lists (counting sort) | host | 277.2 | 4% |
| statistics pass (+ freeing the scan device) | pass | 569.0 | 8% |
| dictionary pass | pass | 564.0 | 8% |
| write pass | pass | 2819.3 | 38% |
| report, free, unmap, exit | exit | 44.6 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.7 |
| setup | 0.0 |
| compute | 2958.6 |
| host | 569.0 |
| pass | 3952.3 |
| exit | 44.6 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 1

wall 8508 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.8 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 75.7 | 1% |
| estimate line count (first 64 MiB) | host | 56.8 | 1% |
| CUDA context | setup | 160.9 | 2% |
| copy text to GPU | copy | 126.3 | 1% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.6 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 85.6 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 212.5 | 2% |
| step 5: find ranks (serial) | host | 228.8 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 38.7 | 0% |
| steps 6-8: kernels | kernel | 25.4 | 0% |
| steps 6-8: copy columns back | copy | 268.4 | 3% |
| dependency lists (counting sort) | host | 263.8 | 3% |
| statistics pass (+ freeing the scan device) | pass | 1510.5 | 18% |
| dictionary pass | pass | 1573.1 | 18% |
| write pass | pass | 3725.5 | 44% |
| report, free, unmap, exit | exit | 137.8 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.8 |
| setup | 236.7 |
| copy | 646.2 |
| kernel | 119.5 |
| host | 549.6 |
| pass | 6809.1 |
| exit | 137.8 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 3

wall 4914 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 73.9 | 2% |
| estimate line count (first 64 MiB) | host | 42.1 | 1% |
| CUDA context | setup | 146.8 | 3% |
| copy text to GPU | copy | 126.3 | 3% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.6 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 85.3 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 210.1 | 4% |
| step 5: find ranks (serial) | host | 227.6 | 5% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 38.7 | 1% |
| steps 6-8: kernels | kernel | 25.4 | 1% |
| steps 6-8: copy columns back | copy | 267.2 | 5% |
| dependency lists (counting sort) | host | 261.8 | 5% |
| statistics pass (+ freeing the scan device) | pass | 567.2 | 12% |
| dictionary pass | pass | 561.5 | 11% |
| write pass | pass | 2150.8 | 44% |
| report, free, unmap, exit | exit | 138.4 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.9 |
| setup | 220.7 |
| copy | 642.5 |
| kernel | 119.3 |
| host | 531.8 |
| pass | 3279.5 |
| exit | 138.4 |

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 1

wall 1431 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 72.3 | 5% |
| estimate line count (first 64 MiB) | host | 42.1 | 3% |
| CUDA context | setup | 148.8 | 10% |
| copy text to GPU | copy | 126.2 | 9% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.6 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 13.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 184.5 | 13% |
| step 5: find ranks (serial) | host | 227.4 | 16% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 38.7 | 3% |
| steps 6-8: kernels | kernel | 25.4 | 2% |
| steps 6-8: copy columns back | copy | 1.7 | 0% |
| dependency lists (counting sort) | host | 53.5 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 4.9 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 42.1 | 3% |
| statistics pass: observe the distinct values | pass | 22.7 | 2% |
| dictionary pass | pass | 14.9 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 158.0 | 11% |
| write pass: write the packed ranks to the file | pass | 136.3 | 10% |
| report, free, unmap, exit | exit | 98.7 | 7% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.0 |
| setup | 221.0 |
| copy | 356.3 |
| kernel | 89.5 |
| host | 323.2 |
| pass | 332.0 |
| exit | 98.7 |

GPU write pass (median): upload_ms 0.0, distinct_ms 42.0, kernels_ms 6.1, download_ms 29.2, batches 1.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 3

wall 1433 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 71.7 | 5% |
| estimate line count (first 64 MiB) | host | 41.9 | 3% |
| CUDA context | setup | 148.7 | 10% |
| copy text to GPU | copy | 126.3 | 9% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.6 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 13.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 184.4 | 13% |
| step 5: find ranks (serial) | host | 227.7 | 16% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 38.7 | 3% |
| steps 6-8: kernels | kernel | 25.3 | 2% |
| steps 6-8: copy columns back | copy | 1.7 | 0% |
| dependency lists (counting sort) | host | 54.0 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 4.9 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 42.0 | 3% |
| statistics pass: observe the distinct values | pass | 22.6 | 2% |
| dictionary pass | pass | 14.9 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 158.8 | 11% |
| write pass: write the packed ranks to the file | pass | 136.9 | 10% |
| report, free, unmap, exit | exit | 106.1 | 7% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.1 |
| setup | 220.4 |
| copy | 356.3 |
| kernel | 89.4 |
| host | 324.0 |
| pass | 333.2 |
| exit | 106.1 |

GPU write pass (median): upload_ms 0.0, distinct_ms 42.0, kernels_ms 6.1, download_ms 29.2, batches 1.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr+t --threads 1

wall 1487 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 73.2 | 5% |
| estimate line count (first 64 MiB) | host | 56.6 | 4% |
| CUDA context | setup | 162.7 | 11% |
| map the text's pages on the CPU | copy | 28.6 | 2% |
| copy text to GPU | copy | 126.3 | 8% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.6 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 13.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 184.1 | 12% |
| step 5: find ranks (serial) | host | 226.0 | 15% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 38.7 | 3% |
| steps 6-8: kernels | kernel | 25.4 | 2% |
| steps 6-8: copy columns back | copy | 1.7 | 0% |
| dependency lists (counting sort) | host | 52.8 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 5.0 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 42.0 | 3% |
| statistics pass: observe the distinct values | pass | 22.7 | 2% |
| dictionary pass | pass | 14.8 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 158.0 | 11% |
| write pass: write the packed ranks to the file | pass | 136.7 | 9% |
| report, free, unmap, exit | exit | 100.9 | 7% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.1 |
| setup | 236.0 |
| copy | 384.7 |
| kernel | 89.4 |
| host | 335.6 |
| pass | 332.1 |
| exit | 100.9 |

GPU write pass (median): upload_ms 0.0, distinct_ms 42.0, kernels_ms 6.1, download_ms 29.2, batches 1.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr+t --threads 3

wall 1445 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 4.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 72.3 | 5% |
| estimate line count (first 64 MiB) | host | 42.1 | 3% |
| CUDA context | setup | 149.3 | 10% |
| map the text's pages on the CPU | copy | 21.6 | 1% |
| copy text to GPU | copy | 126.3 | 9% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.6 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 13.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 183.3 | 13% |
| step 5: find ranks (serial) | host | 225.4 | 16% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 38.8 | 3% |
| steps 6-8: kernels | kernel | 25.3 | 2% |
| steps 6-8: copy columns back | copy | 1.7 | 0% |
| dependency lists (counting sort) | host | 52.5 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 5.0 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 42.1 | 3% |
| statistics pass: observe the distinct values | pass | 22.8 | 2% |
| dictionary pass | pass | 14.8 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 157.7 | 11% |
| write pass: write the packed ranks to the file | pass | 136.0 | 9% |
| report, free, unmap, exit | exit | 100.0 | 7% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 4.4 |
| setup | 221.6 |
| copy | 376.8 |
| kernel | 89.4 |
| host | 320.2 |
| pass | 331.3 |
| exit | 100.0 |

GPU write pass (median): upload_ms 0.0, distinct_ms 42.1, kernels_ms 6.1, download_ms 29.2, batches 1.0; packed 207.9 MB

