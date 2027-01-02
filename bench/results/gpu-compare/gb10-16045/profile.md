| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| llama7b_16_rt | scan-cpu | 1 | 3200 | 0 | 0 | 0 | 2066 | 132 | 203 | 249 | 528 | 21 |
| llama7b_16_rt | scan-cpu | 20 | 517 | 0 | 0 | 0 | 232 | 131 | 22 | 19 | 81 | 34 |
| llama7b_16_rt | scan-gpu | 1 | 2822 | 251 | 1223 | 68 | 0 | 130 | 206 | 250 | 529 | 165 |
| llama7b_16_rt | scan-gpu | 20 | 1955 | 250 | 1229 | 68 | 0 | 132 | 28 | 19 | 79 | 150 |
| llama7b_16_rt | scan-gpu+gr | 1 | 1908 | 254 | 1218 | 82 | 0 | 122 | 8 | 13 | 75 | 136 |
| llama7b_16_rt | scan-gpu+gr | 20 | 1913 | 252 | 1222 | 82 | 0 | 119 | 8 | 13 | 76 | 140 |
| llama7b_16_rt | scan-gpu+gr+t | 1 | 766 | 252 | 66 | 80 | 0 | 120 | 8 | 13 | 75 | 150 |
| llama7b_16_rt | scan-gpu+gr+t | 20 | 760 | 253 | 66 | 81 | 0 | 122 | 8 | 13 | 75 | 141 |
| moe8x8b_64_rt | scan-cpu | 1 | 6994 | 0 | 0 | 0 | 4687 | 251 | 439 | 514 | 1095 | 9 |
| moe8x8b_64_rt | scan-cpu | 20 | 1013 | 0 | 0 | 0 | 466 | 257 | 43 | 35 | 156 | 55 |
| moe8x8b_64_rt | scan-gpu | 1 | 5809 | 248 | 2945 | 145 | 0 | 245 | 443 | 516 | 1089 | 179 |
| moe8x8b_64_rt | scan-gpu | 20 | 4007 | 251 | 2940 | 141 | 0 | 248 | 55 | 36 | 167 | 170 |
| moe8x8b_64_rt | scan-gpu+gr | 1 | 3873 | 251 | 2915 | 160 | 0 | 241 | 7 | 6 | 140 | 154 |
| moe8x8b_64_rt | scan-gpu+gr | 20 | 3885 | 254 | 2929 | 162 | 0 | 241 | 7 | 6 | 151 | 135 |
| moe8x8b_64_rt | scan-gpu+gr+t | 1 | 1078 | 251 | 128 | 161 | 0 | 238 | 7 | 6 | 141 | 147 |
| moe8x8b_64_rt | scan-gpu+gr+t | 20 | 1070 | 251 | 133 | 159 | 0 | 233 | 7 | 6 | 136 | 145 |
| stencil3d-p64-n1e7 | scan-cpu | 1 | 6220 | 0 | 0 | 0 | 3428 | 248 | 450 | 687 | 1392 | 15 |
| stencil3d-p64-n1e7 | scan-cpu | 20 | 1095 | 0 | 0 | 0 | 375 | 250 | 44 | 223 | 152 | 51 |
| stencil3d-p64-n1e7 | scan-gpu | 1 | 6087 | 250 | 2730 | 131 | 0 | 235 | 463 | 691 | 1393 | 194 |
| stencil3d-p64-n1e7 | scan-gpu | 20 | 3929 | 250 | 2739 | 124 | 0 | 238 | 54 | 217 | 148 | 160 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 1 | 3530 | 254 | 2703 | 135 | 0 | 222 | 1 | 4 | 70 | 141 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 20 | 3531 | 248 | 2728 | 134 | 0 | 223 | 1 | 4 | 71 | 122 |
| stencil3d-p64-n1e7 | scan-gpu+gr+t | 1 | 956 | 250 | 123 | 135 | 0 | 226 | 1 | 4 | 68 | 150 |
| stencil3d-p64-n1e7 | scan-gpu+gr+t | 20 | 955 | 252 | 124 | 133 | 0 | 221 | 1 | 4 | 69 | 151 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 1

wall 6220 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 27.5 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 67.1 | 1% |
| steps 3-4: record line ends, classify | compute | 497.8 | 8% |
| step 5: find ranks (serial) | host | 103.3 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2859.7 | 46% |
| dependency lists (counting sort) | host | 117.5 | 2% |
| statistics pass (+ freeing the scan device) | pass | 450.0 | 7% |
| dictionary pass | pass | 686.7 | 11% |
| write pass | pass | 1392.2 | 22% |
| report, free, unmap, exit | exit | 34.2 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.6 |
| setup | 0.0 |
| compute | 3424.6 |
| host | 248.4 |
| pass | 2528.8 |
| exit | 34.2 |

### stencil3d-p64-n1e7.goal --read scan-cpu --threads 20

wall 1095 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.3 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 27.4 | 3% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 9.6 | 1% |
| steps 3-4: record line ends, classify | compute | 62.8 | 6% |
| step 5: find ranks (serial) | host | 105.8 | 10% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 302.6 | 28% |
| dependency lists (counting sort) | host | 121.4 | 11% |
| statistics pass (+ freeing the scan device) | pass | 43.7 | 4% |
| dictionary pass | pass | 222.9 | 20% |
| write pass | pass | 152.1 | 14% |
| report, free, unmap, exit | exit | 35.9 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 0.0 |
| compute | 375.0 |
| host | 254.9 |
| pass | 418.7 |
| exit | 35.9 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 1

wall 6087 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 85.7 | 1% |
| estimate line count (first 64 MiB) | host | 21.9 | 0% |
| CUDA context | setup | 166.5 | 3% |
| copy text to GPU | copy | 2631.2 | 43% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.9 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 77.0 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 9.8 | 0% |
| step 5: find ranks (serial) | host | 100.1 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.8 | 0% |
| steps 6-8: kernels | kernel | 45.2 | 1% |
| steps 6-8: copy columns back | copy | 67.6 | 1% |
| dependency lists (counting sort) | host | 113.0 | 2% |
| statistics pass (+ freeing the scan device) | pass | 462.9 | 8% |
| dictionary pass | pass | 691.4 | 11% |
| write pass | pass | 1393.5 | 23% |
| report, free, unmap, exit | exit | 163.5 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 252.3 |
| copy | 2726.6 |
| kernel | 131.1 |
| host | 235.2 |
| pass | 2547.8 |
| exit | 163.5 |

### stencil3d-p64-n1e7.goal --read scan-gpu --threads 20

wall 3929 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 84.9 | 2% |
| estimate line count (first 64 MiB) | host | 21.8 | 1% |
| CUDA context | setup | 164.9 | 4% |
| copy text to GPU | copy | 2629.6 | 67% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.8 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 70.8 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 9.7 | 0% |
| step 5: find ranks (serial) | host | 105.1 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 16.8 | 0% |
| steps 6-8: kernels | kernel | 44.6 | 1% |
| steps 6-8: copy columns back | copy | 72.2 | 2% |
| dependency lists (counting sort) | host | 110.3 | 3% |
| statistics pass (+ freeing the scan device) | pass | 53.7 | 1% |
| dictionary pass | pass | 216.6 | 6% |
| write pass | pass | 148.2 | 4% |
| report, free, unmap, exit | exit | 161.4 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 249.8 |
| copy | 2728.5 |
| kernel | 124.2 |
| host | 237.7 |
| pass | 418.5 |
| exit | 161.4 |

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 1

wall 3530 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 87.1 | 2% |
| estimate line count (first 64 MiB) | host | 21.9 | 1% |
| CUDA context | setup | 167.1 | 5% |
| copy text to GPU | copy | 2623.7 | 74% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.9 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 28.6 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 49.5 | 1% |
| step 5: find ranks (serial) | host | 106.1 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.8 | 1% |
| steps 6-8: kernels | kernel | 45.1 | 1% |
| steps 6-8: copy columns back | copy | 4.5 | 0% |
| dependency lists (counting sort) | host | 93.9 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.4 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 52.8 | 1% |
| statistics pass: observe the distinct values | pass | 0.7 | 0% |
| dictionary pass | pass | 4.1 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 45.4 | 1% |
| write pass: write the packed ranks to the file | pass | 24.5 | 1% |
| report, free, unmap, exit | exit | 142.7 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 254.2 |
| copy | 2699.1 |
| kernel | 135.4 |
| host | 222.2 |
| pass | 74.8 |
| exit | 142.7 |

GPU write pass (median): upload_ms 0.0, distinct_ms 52.8, kernels_ms 12.0, download_ms 1.9, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr --threads 20

wall 3531 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 84.4 | 2% |
| estimate line count (first 64 MiB) | host | 21.8 | 1% |
| CUDA context | setup | 165.8 | 5% |
| copy text to GPU | copy | 2649.9 | 75% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.9 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 28.0 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 52.9 | 1% |
| step 5: find ranks (serial) | host | 102.9 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 16.9 | 0% |
| steps 6-8: kernels | kernel | 44.3 | 1% |
| steps 6-8: copy columns back | copy | 4.5 | 0% |
| dependency lists (counting sort) | host | 97.2 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.4 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 52.9 | 1% |
| statistics pass: observe the distinct values | pass | 0.7 | 0% |
| dictionary pass | pass | 4.2 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 45.2 | 1% |
| write pass: write the packed ranks to the file | pass | 25.1 | 1% |
| report, free, unmap, exit | exit | 137.0 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 250.3 |
| copy | 2727.9 |
| kernel | 134.2 |
| host | 222.2 |
| pass | 75.1 |
| exit | 137.0 |

GPU write pass (median): upload_ms 0.0, distinct_ms 52.9, kernels_ms 11.5, download_ms 1.9, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr+t --threads 1

wall 956 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 85.0 | 9% |
| estimate line count (first 64 MiB) | host | 21.9 | 2% |
| CUDA context | setup | 166.4 | 17% |
| map the text's pages on the CPU | copy | 7.6 | 1% |
| copy text to GPU | copy | 38.5 | 4% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 8.8 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 27.9 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 50.1 | 5% |
| step 5: find ranks (serial) | host | 105.9 | 11% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.1 | 2% |
| steps 6-8: kernels | kernel | 44.8 | 5% |
| steps 6-8: copy columns back | copy | 4.5 | 0% |
| dependency lists (counting sort) | host | 96.6 | 10% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.4 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 52.8 | 6% |
| statistics pass: observe the distinct values | pass | 0.7 | 0% |
| dictionary pass | pass | 4.1 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 44.6 | 5% |
| write pass: write the packed ranks to the file | pass | 23.6 | 2% |
| report, free, unmap, exit | exit | 147.1 | 15% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.3 |
| setup | 251.4 |
| copy | 121.3 |
| kernel | 134.3 |
| host | 224.6 |
| pass | 73.0 |
| exit | 147.1 |

GPU write pass (median): upload_ms 0.0, distinct_ms 52.8, kernels_ms 11.5, download_ms 1.9, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7.goal --read scan-gpu+gr+t --threads 20

wall 955 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 86.4 | 9% |
| estimate line count (first 64 MiB) | host | 21.9 | 2% |
| CUDA context | setup | 165.1 | 17% |
| map the text's pages on the CPU | copy | 7.6 | 1% |
| copy text to GPU | copy | 38.6 | 4% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 9.0 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 27.9 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 51.4 | 5% |
| step 5: find ranks (serial) | host | 103.2 | 11% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 16.9 | 2% |
| steps 6-8: kernels | kernel | 44.7 | 5% |
| steps 6-8: copy columns back | copy | 4.5 | 0% |
| dependency lists (counting sort) | host | 95.5 | 10% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.4 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 52.1 | 5% |
| statistics pass: observe the distinct values | pass | 0.7 | 0% |
| dictionary pass | pass | 3.5 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 45.1 | 5% |
| write pass: write the packed ranks to the file | pass | 24.1 | 3% |
| report, free, unmap, exit | exit | 139.3 | 15% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 251.4 |
| copy | 122.6 |
| kernel | 133.7 |
| host | 220.9 |
| pass | 73.4 |
| exit | 139.3 |

GPU write pass (median): upload_ms 0.0, distinct_ms 52.1, kernels_ms 11.5, download_ms 1.9, batches 1.0; packed 111.5 MB

### llama7b_16_rt.goal --read scan-cpu --threads 1

wall 3200 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 27.1 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 33.5 | 1% |
| steps 3-4: record line ends, classify | compute | 268.8 | 8% |
| step 5: find ranks (serial) | host | 50.4 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1767.4 | 55% |
| dependency lists (counting sort) | host | 57.3 | 2% |
| statistics pass (+ freeing the scan device) | pass | 203.4 | 6% |
| dictionary pass | pass | 248.8 | 8% |
| write pass | pass | 528.0 | 17% |
| report, free, unmap, exit | exit | 18.8 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 0.0 |
| compute | 2069.6 |
| host | 134.9 |
| pass | 980.2 |
| exit | 18.8 |

### llama7b_16_rt.goal --read scan-cpu --threads 20

wall 517 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.3 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 21.8 | 4% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 5.4 | 1% |
| steps 3-4: record line ends, classify | compute | 35.4 | 7% |
| step 5: find ranks (serial) | host | 52.6 | 10% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 191.9 | 37% |
| dependency lists (counting sort) | host | 55.9 | 11% |
| statistics pass (+ freeing the scan device) | pass | 21.8 | 4% |
| dictionary pass | pass | 19.0 | 4% |
| write pass | pass | 80.7 | 16% |
| report, free, unmap, exit | exit | 23.6 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.3 |
| setup | 0.0 |
| compute | 232.7 |
| host | 130.5 |
| pass | 121.5 |
| exit | 23.6 |

### llama7b_16_rt.goal --read scan-gpu --threads 1

wall 2822 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 85.0 | 3% |
| estimate line count (first 64 MiB) | host | 21.8 | 1% |
| CUDA context | setup | 167.0 | 6% |
| copy text to GPU | copy | 1166.7 | 41% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 5.0 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 35.4 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 4.9 | 0% |
| step 5: find ranks (serial) | host | 51.4 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 9.4 | 0% |
| steps 6-8: kernels | kernel | 27.8 | 1% |
| steps 6-8: copy columns back | copy | 41.4 | 1% |
| dependency lists (counting sort) | host | 56.7 | 2% |
| statistics pass (+ freeing the scan device) | pass | 206.4 | 7% |
| dictionary pass | pass | 250.5 | 9% |
| write pass | pass | 528.6 | 19% |
| report, free, unmap, exit | exit | 147.7 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 252.1 |
| copy | 1222.6 |
| kernel | 68.2 |
| host | 130.2 |
| pass | 985.4 |
| exit | 147.7 |

### llama7b_16_rt.goal --read scan-gpu --threads 20

wall 1955 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 85.8 | 4% |
| estimate line count (first 64 MiB) | host | 21.9 | 1% |
| CUDA context | setup | 165.2 | 8% |
| copy text to GPU | copy | 1174.4 | 60% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 4.9 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 35.0 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 4.9 | 0% |
| step 5: find ranks (serial) | host | 50.5 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 8.8 | 0% |
| steps 6-8: kernels | kernel | 27.4 | 1% |
| steps 6-8: copy columns back | copy | 39.5 | 2% |
| dependency lists (counting sort) | host | 57.3 | 3% |
| statistics pass (+ freeing the scan device) | pass | 27.6 | 1% |
| dictionary pass | pass | 18.9 | 1% |
| write pass | pass | 78.8 | 4% |
| report, free, unmap, exit | exit | 143.5 | 7% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 251.0 |
| copy | 1227.7 |
| kernel | 67.3 |
| host | 130.1 |
| pass | 125.3 |
| exit | 143.5 |

### llama7b_16_rt.goal --read scan-gpu+gr --threads 1

wall 1908 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 85.6 | 4% |
| estimate line count (first 64 MiB) | host | 21.8 | 1% |
| CUDA context | setup | 167.6 | 9% |
| copy text to GPU | copy | 1178.8 | 62% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 4.8 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 13.8 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 28.0 | 1% |
| step 5: find ranks (serial) | host | 52.8 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 9.3 | 0% |
| steps 6-8: kernels | kernel | 27.9 | 1% |
| steps 6-8: copy columns back | copy | 2.5 | 0% |
| dependency lists (counting sort) | host | 47.6 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 1.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 35.0 | 2% |
| statistics pass: observe the distinct values | pass | 8.2 | 0% |
| dictionary pass | pass | 13.3 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 31.3 | 2% |
| write pass: write the packed ranks to the file | pass | 43.6 | 2% |
| report, free, unmap, exit | exit | 145.3 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 253.2 |
| copy | 1220.3 |
| kernel | 81.6 |
| host | 122.4 |
| pass | 96.5 |
| exit | 145.3 |

GPU write pass (median): upload_ms 0.0, distinct_ms 35.0, kernels_ms 8.7, download_ms 1.5, batches 1.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr --threads 20

wall 1913 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 85.2 | 4% |
| estimate line count (first 64 MiB) | host | 21.8 | 1% |
| CUDA context | setup | 167.3 | 9% |
| copy text to GPU | copy | 1181.2 | 62% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 4.9 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 13.9 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 27.8 | 1% |
| step 5: find ranks (serial) | host | 50.7 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 9.3 | 0% |
| steps 6-8: kernels | kernel | 27.9 | 1% |
| steps 6-8: copy columns back | copy | 2.5 | 0% |
| dependency lists (counting sort) | host | 46.7 | 2% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 1.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 35.1 | 2% |
| statistics pass: observe the distinct values | pass | 8.2 | 0% |
| dictionary pass | pass | 13.3 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 31.3 | 2% |
| write pass: write the packed ranks to the file | pass | 44.3 | 2% |
| report, free, unmap, exit | exit | 144.8 | 8% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 252.5 |
| copy | 1222.6 |
| kernel | 81.7 |
| host | 119.4 |
| pass | 97.1 |
| exit | 144.8 |

GPU write pass (median): upload_ms 0.0, distinct_ms 35.1, kernels_ms 8.8, download_ms 1.5, batches 1.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr+t --threads 1

wall 766 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 84.9 | 11% |
| estimate line count (first 64 MiB) | host | 21.8 | 3% |
| CUDA context | setup | 166.6 | 22% |
| map the text's pages on the CPU | copy | 3.5 | 0% |
| copy text to GPU | copy | 21.4 | 3% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 4.8 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 14.0 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 28.0 | 4% |
| step 5: find ranks (serial) | host | 51.2 | 7% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 9.4 | 1% |
| steps 6-8: kernels | kernel | 27.9 | 4% |
| steps 6-8: copy columns back | copy | 2.5 | 0% |
| dependency lists (counting sort) | host | 47.4 | 6% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 1.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 33.8 | 4% |
| statistics pass: observe the distinct values | pass | 8.2 | 1% |
| dictionary pass | pass | 13.3 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 31.4 | 4% |
| write pass: write the packed ranks to the file | pass | 43.8 | 6% |
| report, free, unmap, exit | exit | 144.0 | 19% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 251.5 |
| copy | 66.5 |
| kernel | 80.5 |
| host | 120.6 |
| pass | 96.7 |
| exit | 144.0 |

GPU write pass (median): upload_ms 0.0, distinct_ms 33.8, kernels_ms 8.7, download_ms 1.5, batches 1.0; packed 91.7 MB

### llama7b_16_rt.goal --read scan-gpu+gr+t --threads 20

wall 760 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.4 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 86.1 | 11% |
| estimate line count (first 64 MiB) | host | 21.8 | 3% |
| CUDA context | setup | 168.1 | 22% |
| map the text's pages on the CPU | copy | 3.5 | 0% |
| copy text to GPU | copy | 21.3 | 3% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 4.5 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 13.9 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 27.9 | 4% |
| step 5: find ranks (serial) | host | 51.4 | 7% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 9.3 | 1% |
| steps 6-8: kernels | kernel | 27.9 | 4% |
| steps 6-8: copy columns back | copy | 2.5 | 0% |
| dependency lists (counting sort) | host | 48.4 | 6% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 1.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 34.2 | 5% |
| statistics pass: observe the distinct values | pass | 8.2 | 1% |
| dictionary pass | pass | 13.3 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 31.3 | 4% |
| write pass: write the packed ranks to the file | pass | 44.0 | 6% |
| report, free, unmap, exit | exit | 145.9 | 19% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.4 |
| setup | 254.1 |
| copy | 66.4 |
| kernel | 80.5 |
| host | 121.7 |
| pass | 96.8 |
| exit | 145.9 |

GPU write pass (median): upload_ms 0.0, distinct_ms 34.2, kernels_ms 8.7, download_ms 1.5, batches 1.0; packed 91.7 MB

### moe8x8b_64_rt.goal --read scan-cpu --threads 1

wall 6994 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 27.1 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 71.9 | 1% |
| steps 3-4: record line ends, classify | compute | 575.6 | 8% |
| step 5: find ranks (serial) | host | 109.4 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 4038.8 | 58% |
| dependency lists (counting sort) | host | 116.1 | 2% |
| statistics pass (+ freeing the scan device) | pass | 438.5 | 6% |
| dictionary pass | pass | 514.2 | 7% |
| write pass | pass | 1094.9 | 16% |
| report, free, unmap, exit | exit | 34.2 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 0.0 |
| compute | 4686.4 |
| host | 252.7 |
| pass | 2047.5 |
| exit | 34.2 |

### moe8x8b_64_rt.goal --read scan-cpu --threads 20

wall 1013 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 27.3 | 3% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 10.4 | 1% |
| steps 3-4: record line ends, classify | compute | 68.9 | 7% |
| step 5: find ranks (serial) | host | 113.4 | 11% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 387.5 | 38% |
| dependency lists (counting sort) | host | 119.2 | 12% |
| statistics pass (+ freeing the scan device) | pass | 43.3 | 4% |
| dictionary pass | pass | 35.5 | 4% |
| write pass | pass | 156.1 | 15% |
| report, free, unmap, exit | exit | 43.8 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 0.0 |
| compute | 466.8 |
| host | 260.2 |
| pass | 234.9 |
| exit | 43.8 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 1

wall 5809 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 85.8 | 1% |
| estimate line count (first 64 MiB) | host | 21.8 | 0% |
| CUDA context | setup | 164.5 | 3% |
| copy text to GPU | copy | 2841.1 | 49% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 9.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 78.2 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 10.2 | 0% |
| step 5: find ranks (serial) | host | 109.0 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.6 | 0% |
| steps 6-8: kernels | kernel | 57.0 | 1% |
| steps 6-8: copy columns back | copy | 76.0 | 1% |
| dependency lists (counting sort) | host | 113.8 | 2% |
| statistics pass (+ freeing the scan device) | pass | 443.1 | 8% |
| dictionary pass | pass | 515.6 | 9% |
| write pass | pass | 1089.0 | 19% |
| report, free, unmap, exit | exit | 160.6 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 250.4 |
| copy | 2945.1 |
| kernel | 144.7 |
| host | 245.0 |
| pass | 2047.7 |
| exit | 160.6 |

### moe8x8b_64_rt.goal --read scan-gpu --threads 20

wall 4007 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 85.7 | 2% |
| estimate line count (first 64 MiB) | host | 21.8 | 1% |
| CUDA context | setup | 165.2 | 4% |
| copy text to GPU | copy | 2829.3 | 71% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 9.4 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 75.1 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 10.3 | 0% |
| step 5: find ranks (serial) | host | 113.9 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.8 | 0% |
| steps 6-8: kernels | kernel | 56.9 | 1% |
| steps 6-8: copy columns back | copy | 81.3 | 2% |
| dependency lists (counting sort) | host | 111.8 | 3% |
| statistics pass (+ freeing the scan device) | pass | 54.8 | 1% |
| dictionary pass | pass | 35.7 | 1% |
| write pass | pass | 166.5 | 4% |
| report, free, unmap, exit | exit | 168.3 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 251.0 |
| copy | 2938.9 |
| kernel | 141.5 |
| host | 248.1 |
| pass | 257.0 |
| exit | 168.3 |

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 1

wall 3873 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 83.7 | 2% |
| estimate line count (first 64 MiB) | host | 21.8 | 1% |
| CUDA context | setup | 167.2 | 4% |
| copy text to GPU | copy | 2832.8 | 73% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 9.5 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 29.8 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 56.6 | 1% |
| step 5: find ranks (serial) | host | 109.5 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.9 | 0% |
| steps 6-8: kernels | kernel | 57.6 | 1% |
| steps 6-8: copy columns back | copy | 4.5 | 0% |
| dependency lists (counting sort) | host | 106.3 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.3 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 61.5 | 2% |
| statistics pass: observe the distinct values | pass | 6.6 | 0% |
| dictionary pass | pass | 5.7 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 65.5 | 2% |
| write pass: write the packed ranks to the file | pass | 74.2 | 2% |
| report, free, unmap, exit | exit | 140.4 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 250.9 |
| copy | 2915.3 |
| kernel | 158.2 |
| host | 237.9 |
| pass | 152.0 |
| exit | 140.4 |

GPU write pass (median): upload_ms 0.0, distinct_ms 61.5, kernels_ms 17.7, download_ms 3.5, batches 1.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr --threads 20

wall 3885 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 85.3 | 2% |
| estimate line count (first 64 MiB) | host | 21.8 | 1% |
| CUDA context | setup | 168.3 | 4% |
| copy text to GPU | copy | 2847.0 | 73% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 9.8 | 0% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 30.6 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 59.0 | 2% |
| step 5: find ranks (serial) | host | 112.5 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.9 | 0% |
| steps 6-8: kernels | kernel | 58.4 | 2% |
| steps 6-8: copy columns back | copy | 4.6 | 0% |
| dependency lists (counting sort) | host | 106.9 | 3% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.3 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 63.2 | 2% |
| statistics pass: observe the distinct values | pass | 6.6 | 0% |
| dictionary pass | pass | 5.7 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 67.8 | 2% |
| write pass: write the packed ranks to the file | pass | 83.2 | 2% |
| report, free, unmap, exit | exit | 141.8 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.5 |
| setup | 253.7 |
| copy | 2932.9 |
| kernel | 162.0 |
| host | 241.5 |
| pass | 163.3 |
| exit | 141.8 |

GPU write pass (median): upload_ms 0.0, distinct_ms 63.2, kernels_ms 18.6, download_ms 3.5, batches 1.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr+t --threads 1

wall 1078 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.2 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 85.9 | 8% |
| estimate line count (first 64 MiB) | host | 21.8 | 2% |
| CUDA context | setup | 166.4 | 15% |
| map the text's pages on the CPU | copy | 7.7 | 1% |
| copy text to GPU | copy | 41.5 | 4% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 9.7 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 29.9 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 53.3 | 5% |
| step 5: find ranks (serial) | host | 109.7 | 10% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.8 | 2% |
| steps 6-8: kernels | kernel | 58.1 | 5% |
| steps 6-8: copy columns back | copy | 4.5 | 0% |
| dependency lists (counting sort) | host | 106.4 | 10% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.3 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 62.4 | 6% |
| statistics pass: observe the distinct values | pass | 6.6 | 1% |
| dictionary pass | pass | 5.7 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 66.5 | 6% |
| write pass: write the packed ranks to the file | pass | 74.9 | 7% |
| report, free, unmap, exit | exit | 137.4 | 13% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.2 |
| setup | 252.2 |
| copy | 128.1 |
| kernel | 160.1 |
| host | 238.3 |
| pass | 153.7 |
| exit | 137.4 |

GPU write pass (median): upload_ms 0.0, distinct_ms 62.4, kernels_ms 17.8, download_ms 3.5, batches 1.0; packed 207.9 MB

### moe8x8b_64_rt.goal --read scan-gpu+gr+t --threads 20

wall 1070 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 2.1 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 85.4 | 8% |
| estimate line count (first 64 MiB) | host | 21.8 | 2% |
| CUDA context | setup | 168.7 | 16% |
| map the text's pages on the CPU | copy | 7.7 | 1% |
| copy text to GPU | copy | 41.5 | 4% |
| copy custom field names to GPU | copy | 0.2 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 9.5 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 29.9 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 58.3 | 5% |
| step 5: find ranks (serial) | host | 107.3 | 10% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 17.7 | 2% |
| steps 6-8: kernels | kernel | 57.8 | 5% |
| steps 6-8: copy columns back | copy | 4.5 | 0% |
| dependency lists (counting sort) | host | 103.2 | 10% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 3.3 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 62.4 | 6% |
| statistics pass: observe the distinct values | pass | 6.6 | 1% |
| dictionary pass | pass | 5.7 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 66.2 | 6% |
| write pass: write the packed ranks to the file | pass | 70.3 | 7% |
| report, free, unmap, exit | exit | 142.1 | 13% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 2.1 |
| setup | 254.1 |
| copy | 133.1 |
| kernel | 159.7 |
| host | 232.6 |
| pass | 148.8 |
| exit | 142.1 |

GPU write pass (median): upload_ms 0.0, distinct_ms 62.4, kernels_ms 17.8, download_ms 3.5, batches 1.0; packed 207.9 MB

