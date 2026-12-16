| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| llama7b_16_rt | scan-cpu | 1 | 7535 | 0 | 0 | 0 | 3752 | 290 | 742 | 785 | 1896 | 70 |
| llama7b_16_rt | scan-cpu | 2 | 4671 | 0 | 0 | 0 | 2124 | 299 | 427 | 420 | 1266 | 135 |
| llama7b_16_rt | scan-gpu | 1 | 4708 | 225 | 318 | 144 | 0 | 310 | 806 | 794 | 1993 | 118 |
| llama7b_16_rt | scan-gpu | 2 | 3350 | 197 | 293 | 134 | 0 | 281 | 397 | 392 | 1599 | 57 |
| llama7b_16_rt | scan-gpu+gr | 1 | 972 | 217 | 161 | 145 | 0 | 192 | 30 | 19 | 158 | 50 |
| llama7b_16_rt | scan-gpu+gr | 2 | 945 | 194 | 162 | 145 | 0 | 176 | 30 | 19 | 159 | 61 |
| moe8x8b_64_rt | scan-cpu | 1 | 15565 | 0 | 0 | 0 | 8001 | 554 | 1550 | 1586 | 3819 | 54 |
| moe8x8b_64_rt | scan-cpu | 2 | 9744 | 0 | 0 | 0 | 4237 | 581 | 800 | 808 | 3263 | 55 |
| moe8x8b_64_rt | scan-gpu | 1 | 8991 | 216 | 703 | 290 | 0 | 571 | 1593 | 1606 | 3897 | 114 |
| moe8x8b_64_rt | scan-gpu | 2 | 7374 | 199 | 651 | 291 | 0 | 547 | 829 | 826 | 3967 | 64 |
| moe8x8b_64_rt | scan-gpu+gr | 1 | 1635 | 219 | 350 | 285 | 0 | 352 | 24 | 15 | 313 | 76 |
| moe8x8b_64_rt | scan-gpu+gr | 2 | 1637 | 219 | 354 | 283 | 0 | 352 | 24 | 15 | 313 | 76 |
| stencil3d-p64-n1e7 | scan-cpu | 1 | 16916 | 0 | 0 | 0 | 7351 | 583 | 1845 | 2274 | 4822 | 41 |
| stencil3d-p64-n1e7 | scan-cpu | 2 | 9071 | 0 | 0 | 0 | 3405 | 518 | 859 | 1293 | 2911 | 86 |
| stencil3d-p64-n1e7 | scan-gpu | 1 | 9477 | 223 | 604 | 259 | 0 | 525 | 1607 | 1975 | 4184 | 100 |
| stencil3d-p64-n1e7 | scan-gpu | 2 | 6741 | 197 | 587 | 258 | 0 | 507 | 827 | 1285 | 2976 | 105 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 1 | 1363 | 222 | 323 | 236 | 0 | 332 | 3 | 8 | 176 | 64 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 2 | 1359 | 225 | 325 | 237 | 0 | 336 | 3 | 8 | 178 | 47 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 1

wall 16916 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 53.7 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 530.5 | 3% |
| steps 3-4: record line ends, classify | compute | 1661.0 | 10% |
| step 5: find ranks (serial) | host | 240.4 | 1% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 5158.8 | 30% |
| dependency lists (counting sort) | host | 289.2 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1845.0 | 11% |
| dictionary pass | pass | 2274.4 | 13% |
| write pass | pass | 4822.1 | 29% |
| report, free, unmap, exit | exit | 42.7 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.4 |
| setup | 0.0 |
| compute | 7350.3 |
| host | 583.4 |
| pass | 8941.5 |
| exit | 42.7 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 2

wall 9071 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.0 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 46.8 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 232.1 | 3% |
| steps 3-4: record line ends, classify | compute | 726.9 | 8% |
| step 5: find ranks (serial) | host | 212.0 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2445.8 | 27% |
| dependency lists (counting sort) | host | 258.4 | 3% |
| statistics pass (+ freeing the scan device) | pass | 859.3 | 9% |
| dictionary pass | pass | 1292.8 | 14% |
| write pass | pass | 2910.6 | 32% |
| report, free, unmap, exit | exit | 40.6 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.0 |
| setup | 0.0 |
| compute | 3404.8 |
| host | 517.3 |
| pass | 5062.7 |
| exit | 40.6 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 1

wall 9477 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.9 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 23.8 | 0% |
| estimate line count (first 64 MiB) | host | 61.6 | 1% |
| CUDA context | setup | 198.6 | 2% |
| copy text to GPU | copy | 101.1 | 1% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 34.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 151.5 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 195.5 | 2% |
| step 5: find ranks (serial) | host | 212.3 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 38.8 | 0% |
| steps 6-8: kernels | kernel | 72.4 | 1% |
| steps 6-8: copy columns back | copy | 267.2 | 3% |
| dependency lists (counting sort) | host | 250.7 | 3% |
| statistics pass (+ freeing the scan device) | pass | 1606.7 | 17% |
| dictionary pass | pass | 1975.0 | 21% |
| write pass | pass | 4183.8 | 44% |
| report, free, unmap, exit | exit | 101.4 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.9 |
| setup | 222.4 |
| copy | 603.0 |
| kernel | 258.3 |
| host | 524.8 |
| pass | 7765.5 |
| exit | 101.4 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 2

wall 6741 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 21.8 | 0% |
| estimate line count (first 64 MiB) | host | 44.3 | 1% |
| CUDA context | setup | 177.0 | 3% |
| copy text to GPU | copy | 95.6 | 1% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 34.3 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 151.3 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 195.8 | 3% |
| step 5: find ranks (serial) | host | 211.7 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 27.7 | 0% |
| steps 6-8: kernels | kernel | 72.3 | 1% |
| steps 6-8: copy columns back | copy | 266.3 | 4% |
| dependency lists (counting sort) | host | 250.8 | 4% |
| statistics pass (+ freeing the scan device) | pass | 826.8 | 12% |
| dictionary pass | pass | 1285.1 | 19% |
| write pass | pass | 2976.5 | 44% |
| report, free, unmap, exit | exit | 79.3 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.6 |
| setup | 198.8 |
| copy | 585.7 |
| kernel | 258.0 |
| host | 507.0 |
| pass | 5088.4 |
| exit | 79.3 |

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 1

wall 1363 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 22.5 | 2% |
| estimate line count (first 64 MiB) | host | 61.6 | 5% |
| CUDA context | setup | 200.5 | 15% |
| copy text to GPU | copy | 98.9 | 7% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 33.8 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 82.5 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 175.4 | 13% |
| step 5: find ranks (serial) | host | 211.5 | 16% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 27.7 | 2% |
| steps 6-8: kernels | kernel | 72.4 | 5% |
| steps 6-8: copy columns back | copy | 10.1 | 1% |
| dependency lists (counting sort) | host | 59.8 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 10.1 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 47.5 | 3% |
| statistics pass: observe the distinct values | pass | 2.6 | 0% |
| dictionary pass | pass | 8.2 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 108.7 | 8% |
| write pass: write the packed ranks to the file | pass | 67.5 | 5% |
| report, free, unmap, exit | exit | 58.9 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.3 |
| setup | 223.1 |
| copy | 322.5 |
| kernel | 236.2 |
| host | 333.0 |
| pass | 186.9 |
| exit | 58.9 |

GPU write pass (median): upload_ms 0.0, distinct_ms 47.5, kernels_ms 16.3, download_ms 9.4; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 2

wall 1359 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 23.3 | 2% |
| estimate line count (first 64 MiB) | host | 61.6 | 5% |
| CUDA context | setup | 201.0 | 15% |
| copy text to GPU | copy | 97.9 | 7% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 35.0 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 82.7 | 6% |
| steps 3-4: copy line ends and kinds back | copy | 175.6 | 13% |
| step 5: find ranks (serial) | host | 211.2 | 16% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 29.7 | 2% |
| steps 6-8: kernels | kernel | 72.3 | 5% |
| steps 6-8: copy columns back | copy | 11.6 | 1% |
| dependency lists (counting sort) | host | 63.5 | 5% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 10.4 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 47.1 | 3% |
| statistics pass: observe the distinct values | pass | 2.6 | 0% |
| dictionary pass | pass | 8.2 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 110.6 | 8% |
| write pass: write the packed ranks to the file | pass | 67.4 | 5% |
| report, free, unmap, exit | exit | 59.8 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.4 |
| setup | 224.2 |
| copy | 325.5 |
| kernel | 237.2 |
| host | 336.4 |
| pass | 188.8 |
| exit | 59.8 |

GPU write pass (median): upload_ms 0.0, distinct_ms 47.1, kernels_ms 16.3, download_ms 9.4; packed 111.5 MB

### llama7b_16_rt.goal --read scan-cpu --threads 1

wall 7535 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 48.5 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 231.4 | 3% |
| steps 3-4: record line ends, classify | compute | 772.9 | 10% |
| step 5: find ranks (serial) | host | 105.1 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2749.6 | 36% |
| dependency lists (counting sort) | host | 136.7 | 2% |
| statistics pass (+ freeing the scan device) | pass | 741.8 | 10% |
| dictionary pass | pass | 784.7 | 10% |
| write pass | pass | 1896.2 | 25% |
| report, free, unmap, exit | exit | 23.9 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.4 |
| setup | 0.0 |
| compute | 3753.9 |
| host | 290.3 |
| pass | 3422.7 |
| exit | 23.9 |

### llama7b_16_rt.goal --read scan-cpu --threads 2

wall 4671 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 48.7 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 124.6 | 3% |
| steps 3-4: record line ends, classify | compute | 422.1 | 9% |
| step 5: find ranks (serial) | host | 106.5 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1591.5 | 34% |
| dependency lists (counting sort) | host | 138.5 | 3% |
| statistics pass (+ freeing the scan device) | pass | 426.5 | 9% |
| dictionary pass | pass | 420.4 | 9% |
| write pass | pass | 1265.9 | 27% |
| report, free, unmap, exit | exit | 23.4 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.2 |
| setup | 0.0 |
| compute | 2138.2 |
| host | 294.0 |
| pass | 2112.9 |
| exit | 23.4 |

### llama7b_16_rt.goal --read scan-gpu --threads 1

wall 4708 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.7 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 23.5 | 0% |
| estimate line count (first 64 MiB) | host | 61.6 | 1% |
| CUDA context | setup | 201.7 | 4% |
| copy text to GPU | copy | 51.1 | 1% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 15.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 82.5 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 102.6 | 2% |
| step 5: find ranks (serial) | host | 108.1 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 15.9 | 0% |
| steps 6-8: kernels | kernel | 46.7 | 1% |
| steps 6-8: copy columns back | copy | 144.9 | 3% |
| dependency lists (counting sort) | host | 141.2 | 3% |
| statistics pass (+ freeing the scan device) | pass | 806.1 | 17% |
| dictionary pass | pass | 793.7 | 17% |
| write pass | pass | 1992.5 | 42% |
| report, free, unmap, exit | exit | 84.2 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.7 |
| setup | 225.2 |
| copy | 314.8 |
| kernel | 144.7 |
| host | 311.2 |
| pass | 3592.3 |
| exit | 84.2 |

### llama7b_16_rt.goal --read scan-gpu --threads 2

wall 3350 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 21.4 | 1% |
| estimate line count (first 64 MiB) | host | 44.3 | 1% |
| CUDA context | setup | 175.3 | 5% |
| copy text to GPU | copy | 47.1 | 1% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 15.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 75.1 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 96.3 | 3% |
| step 5: find ranks (serial) | host | 101.8 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 14.2 | 0% |
| steps 6-8: kernels | kernel | 42.7 | 1% |
| steps 6-8: copy columns back | copy | 134.8 | 4% |
| dependency lists (counting sort) | host | 134.0 | 4% |
| statistics pass (+ freeing the scan device) | pass | 396.7 | 12% |
| dictionary pass | pass | 392.3 | 12% |
| write pass | pass | 1599.3 | 48% |
| report, free, unmap, exit | exit | 53.4 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.1 |
| setup | 196.7 |
| copy | 292.8 |
| kernel | 133.3 |
| host | 280.3 |
| pass | 2388.2 |
| exit | 53.4 |

### llama7b_16_rt.goal --read scan-gpu+gr --threads 1

wall 972 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 21.4 | 2% |
| estimate line count (first 64 MiB) | host | 61.6 | 6% |
| CUDA context | setup | 195.6 | 20% |
| copy text to GPU | copy | 47.3 | 5% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 15.7 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 41.4 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 86.2 | 9% |
| step 5: find ranks (serial) | host | 101.5 | 10% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 15.1 | 2% |
| steps 6-8: kernels | kernel | 42.7 | 4% |
| steps 6-8: copy columns back | copy | 5.1 | 1% |
| dependency lists (counting sort) | host | 29.1 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 5.8 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 45.2 | 5% |
| statistics pass: observe the distinct values | pass | 29.9 | 3% |
| dictionary pass | pass | 18.7 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 76.5 | 8% |
| write pass: write the packed ranks to the file | pass | 81.6 | 8% |
| report, free, unmap, exit | exit | 45.0 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.1 |
| setup | 217.0 |
| copy | 159.8 |
| kernel | 145.1 |
| host | 192.3 |
| pass | 206.7 |
| exit | 45.0 |

GPU write pass (median): upload_ms 0.0, distinct_ms 45.2, kernels_ms 7.9, download_ms 8.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr --threads 2

wall 945 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 19.5 | 2% |
| estimate line count (first 64 MiB) | host | 44.5 | 5% |
| CUDA context | setup | 175.0 | 19% |
| copy text to GPU | copy | 47.4 | 5% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 15.2 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 41.6 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 86.4 | 9% |
| step 5: find ranks (serial) | host | 101.5 | 11% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 16.0 | 2% |
| steps 6-8: kernels | kernel | 42.8 | 5% |
| steps 6-8: copy columns back | copy | 5.1 | 1% |
| dependency lists (counting sort) | host | 29.1 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 6.0 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 45.2 | 5% |
| statistics pass: observe the distinct values | pass | 29.8 | 3% |
| dictionary pass | pass | 18.8 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 77.0 | 8% |
| write pass: write the packed ranks to the file | pass | 81.7 | 9% |
| report, free, unmap, exit | exit | 42.9 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.2 |
| setup | 194.5 |
| copy | 161.3 |
| kernel | 144.7 |
| host | 175.2 |
| pass | 207.4 |
| exit | 42.9 |

GPU write pass (median): upload_ms 0.0, distinct_ms 45.2, kernels_ms 7.9, download_ms 7.9; packed 91.7 MB

### moe8x8b_64_rt.goal --read scan-cpu --threads 1

wall 15565 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 46.7 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 485.9 | 3% |
| steps 3-4: record line ends, classify | compute | 1605.5 | 10% |
| step 5: find ranks (serial) | host | 227.5 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 5906.7 | 38% |
| dependency lists (counting sort) | host | 279.9 | 2% |
| statistics pass (+ freeing the scan device) | pass | 1550.4 | 10% |
| dictionary pass | pass | 1586.2 | 10% |
| write pass | pass | 3818.8 | 25% |
| report, free, unmap, exit | exit | 45.1 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.1 |
| setup | 0.0 |
| compute | 7998.1 |
| host | 554.3 |
| pass | 6955.4 |
| exit | 45.1 |

### moe8x8b_64_rt.goal --read scan-cpu --threads 2

wall 9744 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 46.9 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 249.7 | 3% |
| steps 3-4: record line ends, classify | compute | 836.9 | 9% |
| step 5: find ranks (serial) | host | 234.9 | 2% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 3151.6 | 32% |
| dependency lists (counting sort) | host | 299.3 | 3% |
| statistics pass (+ freeing the scan device) | pass | 799.9 | 8% |
| dictionary pass | pass | 808.2 | 8% |
| write pass | pass | 3262.6 | 33% |
| report, free, unmap, exit | exit | 46.4 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.2 |
| setup | 0.0 |
| compute | 4238.2 |
| host | 581.2 |
| pass | 4870.8 |
| exit | 46.4 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 1

wall 8991 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 21.5 | 0% |
| estimate line count (first 64 MiB) | host | 61.6 | 1% |
| CUDA context | setup | 194.4 | 2% |
| copy text to GPU | copy | 108.4 | 1% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 35.4 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 163.0 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 209.2 | 2% |
| step 5: find ranks (serial) | host | 234.2 | 3% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 95.4 | 1% |
| steps 6-8: kernels | kernel | 91.8 | 1% |
| steps 6-8: copy columns back | copy | 290.9 | 3% |
| dependency lists (counting sort) | host | 275.5 | 3% |
| statistics pass (+ freeing the scan device) | pass | 1592.7 | 18% |
| dictionary pass | pass | 1605.8 | 18% |
| write pass | pass | 3897.4 | 43% |
| report, free, unmap, exit | exit | 105.2 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.4 |
| setup | 215.9 |
| copy | 704.3 |
| kernel | 290.2 |
| host | 571.6 |
| pass | 7095.9 |
| exit | 105.2 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 2

wall 7374 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 21.9 | 0% |
| estimate line count (first 64 MiB) | host | 44.5 | 1% |
| CUDA context | setup | 178.3 | 2% |
| copy text to GPU | copy | 106.3 | 1% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 35.8 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 162.9 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 210.0 | 3% |
| step 5: find ranks (serial) | host | 228.3 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 42.6 | 1% |
| steps 6-8: kernels | kernel | 91.8 | 1% |
| steps 6-8: copy columns back | copy | 289.2 | 4% |
| dependency lists (counting sort) | host | 274.6 | 4% |
| statistics pass (+ freeing the scan device) | pass | 829.4 | 11% |
| dictionary pass | pass | 825.6 | 11% |
| write pass | pass | 3966.7 | 54% |
| report, free, unmap, exit | exit | 93.9 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.3 |
| setup | 200.2 |
| copy | 648.5 |
| kernel | 290.5 |
| host | 547.7 |
| pass | 5621.7 |
| exit | 93.9 |

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 1

wall 1635 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 22.9 | 1% |
| estimate line count (first 64 MiB) | host | 61.6 | 4% |
| CUDA context | setup | 195.7 | 12% |
| copy text to GPU | copy | 110.9 | 7% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 36.6 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 89.6 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 188.7 | 12% |
| step 5: find ranks (serial) | host | 227.6 | 14% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 29.5 | 2% |
| steps 6-8: kernels | kernel | 91.8 | 6% |
| steps 6-8: copy columns back | copy | 10.1 | 1% |
| dependency lists (counting sort) | host | 63.4 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 9.6 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 66.5 | 4% |
| statistics pass: observe the distinct values | pass | 24.0 | 1% |
| dictionary pass | pass | 15.2 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 172.2 | 11% |
| write pass: write the packed ranks to the file | pass | 140.8 | 9% |
| report, free, unmap, exit | exit | 72.5 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.3 |
| setup | 218.6 |
| copy | 349.2 |
| kernel | 284.5 |
| host | 352.9 |
| pass | 352.3 |
| exit | 72.5 |

GPU write pass (median): upload_ms 0.0, distinct_ms 66.5, kernels_ms 17.8, download_ms 17.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 2

wall 1637 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 3.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 21.5 | 1% |
| estimate line count (first 64 MiB) | host | 61.7 | 4% |
| CUDA context | setup | 195.4 | 12% |
| copy text to GPU | copy | 112.2 | 7% |
| copy custom field names to GPU | copy | 0.3 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 35.4 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 89.2 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 188.4 | 12% |
| step 5: find ranks (serial) | host | 226.9 | 14% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: copy line index in, clear table | copy | 29.6 | 2% |
| steps 6-8: kernels | kernel | 91.9 | 6% |
| steps 6-8: copy columns back | copy | 10.0 | 1% |
| dependency lists (counting sort) | host | 63.8 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 12.4 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 66.0 | 4% |
| statistics pass: observe the distinct values | pass | 24.1 | 1% |
| dictionary pass | pass | 15.2 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 172.1 | 11% |
| write pass: write the packed ranks to the file | pass | 140.8 | 9% |
| report, free, unmap, exit | exit | 76.0 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 3.6 |
| setup | 216.9 |
| copy | 353.0 |
| kernel | 282.5 |
| host | 352.5 |
| pass | 352.2 |
| exit | 76.0 |

GPU write pass (median): upload_ms 0.0, distinct_ms 66.0, kernels_ms 17.8, download_ms 16.9; packed 207.9 MB

