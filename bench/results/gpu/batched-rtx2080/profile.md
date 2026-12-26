| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-cpu | 8 | 2689 | 0 | 0 | 0 | 1037 | 252 | 195 | 186 | 964 | 55 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gb | 8 | 1259 | 400 | 117 | 276 | 0 | 233 | 15 | 11 | 164 | 44 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gb128 | 8 | 1955 | 469 | 398 | 327 | 0 | 265 | 80 | 56 | 263 | 97 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gb512 | 8 | 1684 | 405 | 391 | 278 | 0 | 235 | 26 | 18 | 236 | 96 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu+gr | 8 | 1293 | 391 | 217 | 217 | 0 | 233 | 15 | 11 | 164 | 46 |
| stencil3d-p64-n1e7 | scan-cpu | 8 | 2558 | 0 | 0 | 0 | 879 | 239 | 209 | 416 | 828 | -15 |
| stencil3d-p64-n1e7 | scan-gpu+gb | 8 | 1093 | 409 | 111 | 224 | 0 | 208 | 2 | 5 | 96 | 37 |
| stencil3d-p64-n1e7 | scan-gpu+gb128 | 8 | 1601 | 422 | 376 | 251 | 0 | 225 | 10 | 30 | 203 | 84 |
| stencil3d-p64-n1e7 | scan-gpu+gb512 | 8 | 1500 | 408 | 361 | 235 | 0 | 211 | 3 | 11 | 175 | 96 |
| stencil3d-p64-n1e7 | scan-gpu+gr | 8 | 1126 | 393 | 206 | 177 | 0 | 197 | 2 | 5 | 97 | 49 |

### stencil3d-p64-n1e7-inferred.goal --read scan-cpu --threads 8

wall 2558 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 36.8 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 62.9 | 2% |
| steps 3-4: record line ends, classify | compute | 200.3 | 8% |
| step 5: find ranks (serial) | host | 119.4 | 5% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 622.5 | 24% |
| dependency lists (counting sort) | host | 80.7 | 3% |
| statistics pass (+ freeing the scan device) | pass | 209.0 | 8% |
| dictionary pass | pass | 416.5 | 16% |
| write pass | pass | 828.2 | 32% |
| report, free, unmap, exit | exit | 3.4 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 0.0 |
| compute | 885.7 |
| host | 237.1 |
| pass | 1453.7 |
| exit | 3.4 |

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gr --threads 8

wall 1126 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 231.6 | 21% |
| estimate line count (first 64 MiB) | host | 36.4 | 3% |
| CUDA context | setup | 161.9 | 14% |
| copy text to GPU | copy | 110.2 | 10% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 38.6 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 61.4 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 40.7 | 4% |
| step 5: find ranks (serial) | host | 116.4 | 10% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 34.7 | 3% |
| steps 6-8: kernels | kernel | 43.3 | 4% |
| steps 6-8: copy columns back | copy | 3.5 | 0% |
| dependency lists (counting sort) | host | 45.5 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 15.3 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 34.1 | 3% |
| statistics pass: observe the distinct values | pass | 1.6 | 0% |
| dictionary pass | pass | 5.3 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 43.4 | 4% |
| write pass: write the packed ranks to the file | pass | 53.6 | 5% |
| report, free, unmap, exit | exit | 45.1 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 393.5 |
| copy | 204.9 |
| kernel | 177.4 |
| host | 198.4 |
| pass | 104.0 |
| exit | 45.1 |

GPU write pass (median): upload_ms 0.4, distinct_ms 34.1, kernels_ms 11.3, download_ms 12.4, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gb --threads 8

wall 1093 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| create scan device, map input, plan the batches | setup | 409.4 | 37% |
| CUDA context | setup | 0.0 | 0% |
| copy text to GPU | copy | 111.0 | 10% |
| steps 1-2: count line ends (kernel) | kernel | 39.0 | 4% |
| steps 3-4: copy line starts in, kernels | kernel | 61.3 | 6% |
| kinds back, step 5 (find ranks), copy line index in | host | 192.9 | 18% |
| steps 6-8: kernels | kernel | 42.6 | 4% |
| dependency lists (kernels, sort) | kernel | 47.6 | 4% |
| distinct values of every field (kernels, sorts, values back) | kernel | 34.6 | 3% |
| round 1 done (one batch: the columns stay on the GPU) | host | 15.0 | 1% |
| statistics pass: observe the distinct values | pass | 1.6 | 0% |
| dictionary pass | pass | 5.2 | 0% |
| write pass: pack on the GPU (copies, kernels) | pass | 42.8 | 4% |
| write pass: write the packed ranks to the file | pass | 53.3 | 5% |
| report, free, unmap, exit | exit | 45.9 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 409.5 |
| copy | 111.0 |
| kernel | 225.2 |
| host | 208.0 |
| pass | 102.9 |
| exit | 45.9 |

GPU write pass (median): upload_ms 0.2, distinct_ms 34.6, kernels_ms 11.5, download_ms 12.1, batches 1.0; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gb512 --threads 8

wall 1500 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| create scan device, map input, plan the batches | setup | 238.9 | 16% |
| CUDA context | setup | 162.7 | 11% |
| copy text to GPU | copy | 79.5 | 5% |
| steps 1-2: count line ends (kernel) | kernel | 26.4 | 2% |
| steps 3-4: copy line starts in, kernels | kernel | 43.5 | 3% |
| kinds back, step 5 (find ranks), copy line index in | host | 138.4 | 9% |
| steps 6-8: kernels | kernel | 31.0 | 2% |
| dependency lists (kernels, sort) | kernel | 36.3 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 27.1 | 2% |
| copy columns back, to temporary files | copy | 176.5 | 12% |
| next batch | setup | 6.3 | 0% |
| copy text to GPU | copy | 35.4 | 2% |
| steps 1-2: count line ends (kernel) | kernel | 9.5 | 1% |
| steps 3-4: copy line starts in, kernels | kernel | 17.5 | 1% |
| kinds back, step 5 (find ranks), copy line index in | host | 54.0 | 4% |
| steps 6-8: kernels | kernel | 14.6 | 1% |
| dependency lists (kernels, sort) | kernel | 15.6 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 13.6 | 1% |
| copy columns back, to temporary files | copy | 70.3 | 5% |
| round 1 done, free the scan's buffers | host | 20.3 | 1% |
| statistics pass: observe the distinct values | pass | 3.3 | 0% |
| dictionary pass | pass | 10.6 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 84.5 | 6% |
| write pass: write the packed batch to the file | pass | 37.4 | 2% |
| write pass: next batch: columns to the GPU, pack | pass | 34.6 | 2% |
| write pass: write the packed batch to the file | pass | 15.6 | 1% |
| write pass: finish the file | pass | 0.2 | 0% |
| report, free, unmap, exit | exit | 90.0 | 6% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 407.9 |
| copy | 361.7 |
| kernel | 235.1 |
| host | 212.7 |
| pass | 186.2 |
| exit | 90.0 |

GPU write pass (median): upload_ms 71.3, distinct_ms 0.0, kernels_ms 13.7, download_ms 12.9, batches 2.0; packed 111.5 MB

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu+gb128 --threads 8

wall 1601 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| create scan device, map input, plan the batches | setup | 233.5 | 15% |
| CUDA context | setup | 162.4 | 10% |
| copy text to GPU | copy | 23.2 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 8.1 | 1% |
| steps 3-4: copy line starts in, kernels | kernel | 9.5 | 1% |
| kinds back, step 5 (find ranks), copy line index in | host | 35.0 | 2% |
| steps 6-8: kernels | kernel | 9.2 | 1% |
| dependency lists (kernels, sort) | kernel | 13.4 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 10.8 | 1% |
| copy columns back, to temporary files | copy | 45.2 | 3% |
| next batch | setup | 4.9 | 0% |
| copy text to GPU | copy | 19.8 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 2.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 9.8 | 1% |
| kinds back, step 5 (find ranks), copy line index in | host | 34.2 | 2% |
| steps 6-8: kernels | kernel | 8.6 | 1% |
| dependency lists (kernels, sort) | kernel | 10.4 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 9.0 | 1% |
| copy columns back, to temporary files | copy | 41.3 | 3% |
| next batch | setup | 5.2 | 0% |
| copy text to GPU | copy | 20.6 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 2.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 9.7 | 1% |
| kinds back, step 5 (find ranks), copy line index in | host | 33.7 | 2% |
| steps 6-8: kernels | kernel | 8.8 | 1% |
| dependency lists (kernels, sort) | kernel | 12.0 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 10.3 | 1% |
| copy columns back, to temporary files | copy | 41.5 | 3% |
| next batch | setup | 5.1 | 0% |
| copy text to GPU | copy | 22.4 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 2.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 9.8 | 1% |
| kinds back, step 5 (find ranks), copy line index in | host | 33.2 | 2% |
| steps 6-8: kernels | kernel | 8.6 | 1% |
| dependency lists (kernels, sort) | kernel | 10.4 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 10.9 | 1% |
| copy columns back, to temporary files | copy | 42.4 | 3% |
| next batch | setup | 5.0 | 0% |
| copy text to GPU | copy | 21.2 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 2.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 9.8 | 1% |
| kinds back, step 5 (find ranks), copy line index in | host | 34.0 | 2% |
| steps 6-8: kernels | kernel | 8.8 | 1% |
| dependency lists (kernels, sort) | kernel | 10.8 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 10.0 | 1% |
| copy columns back, to temporary files | copy | 41.0 | 3% |
| next batch | setup | 4.0 | 0% |
| copy text to GPU | copy | 16.8 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 1.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 7.4 | 0% |
| kinds back, step 5 (find ranks), copy line index in | host | 29.7 | 2% |
| steps 6-8: kernels | kernel | 8.2 | 1% |
| dependency lists (kernels, sort) | kernel | 8.7 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 9.3 | 1% |
| copy columns back, to temporary files | copy | 33.9 | 2% |
| round 1 done, free the scan's buffers | host | 18.9 | 1% |
| statistics pass: observe the distinct values | pass | 9.8 | 1% |
| dictionary pass | pass | 30.5 | 2% |
| write pass: pack on the GPU (copies, kernels) | pass | 33.9 | 2% |
| write pass: write the packed batch to the file | pass | 9.3 | 1% |
| write pass: next batch: columns to the GPU, pack | pass | 23.1 | 1% |
| write pass: write the packed batch to the file | pass | 9.0 | 1% |
| write pass: next batch: columns to the GPU, pack | pass | 23.5 | 1% |
| write pass: write the packed batch to the file | pass | 9.0 | 1% |
| write pass: next batch: columns to the GPU, pack | pass | 24.4 | 2% |
| write pass: write the packed batch to the file | pass | 9.1 | 1% |
| write pass: next batch: columns to the GPU, pack | pass | 23.4 | 1% |
| write pass: write the packed batch to the file | pass | 9.0 | 1% |
| write pass: next batch: columns to the GPU, pack | pass | 19.9 | 1% |
| write pass: write the packed batch to the file | pass | 7.5 | 0% |
| write pass: finish the file | pass | 0.1 | 0% |
| report, free, unmap, exit | exit | 90.1 | 6% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 420.2 |
| copy | 369.3 |
| kernel | 251.7 |
| host | 218.7 |
| pass | 241.4 |
| exit | 90.1 |

GPU write pass (median): upload_ms 84.2, distinct_ms 0.0, kernels_ms 23.1, download_ms 13.3, batches 6.0; packed 111.5 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-cpu --threads 8

wall 2689 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 34.6 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 63.1 | 2% |
| steps 3-4: record line ends, classify | compute | 209.9 | 8% |
| step 5: find ranks (serial) | host | 134.5 | 5% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 770.4 | 29% |
| dependency lists (counting sort) | host | 83.7 | 3% |
| statistics pass (+ freeing the scan device) | pass | 195.4 | 7% |
| dictionary pass | pass | 185.9 | 7% |
| write pass | pass | 963.5 | 36% |
| report, free, unmap, exit | exit | 2.7 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 0.0 |
| compute | 1043.4 |
| host | 253.1 |
| pass | 1344.9 |
| exit | 2.7 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gr --threads 8

wall 1293 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 234.9 | 18% |
| estimate line count (first 64 MiB) | host | 34.5 | 3% |
| CUDA context | setup | 156.2 | 12% |
| copy text to GPU | copy | 117.4 | 9% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 44.4 | 3% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 66.8 | 5% |
| steps 3-4: copy line ends and kinds back | copy | 43.0 | 3% |
| step 5: find ranks (serial) | host | 145.2 | 11% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.6 | 3% |
| steps 6-8: kernels | kernel | 61.5 | 5% |
| steps 6-8: copy columns back | copy | 3.8 | 0% |
| dependency lists (counting sort) | host | 53.6 | 4% |
| free the scan device, columns to the GPU (+ CUDA context after scan-cpu) | copy | 13.6 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 43.6 | 3% |
| statistics pass: observe the distinct values | pass | 15.2 | 1% |
| dictionary pass | pass | 10.7 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 54.1 | 4% |
| write pass: write the packed ranks to the file | pass | 109.5 | 8% |
| report, free, unmap, exit | exit | 44.8 | 3% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 391.1 |
| copy | 213.9 |
| kernel | 216.3 |
| host | 233.4 |
| pass | 189.4 |
| exit | 44.8 |

GPU write pass (median): upload_ms 0.4, distinct_ms 43.6, kernels_ms 13.0, download_ms 22.2, batches 1.0; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gb --threads 8

wall 1259 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| create scan device, map input, plan the batches | setup | 400.2 | 32% |
| CUDA context | setup | 0.0 | 0% |
| copy text to GPU | copy | 116.6 | 9% |
| steps 1-2: count line ends (kernel) | kernel | 44.2 | 4% |
| steps 3-4: copy line starts in, kernels | kernel | 68.7 | 5% |
| kinds back, step 5 (find ranks), copy line index in | host | 219.6 | 17% |
| steps 6-8: kernels | kernel | 62.0 | 5% |
| dependency lists (kernels, sort) | kernel | 57.4 | 5% |
| distinct values of every field (kernels, sorts, values back) | kernel | 43.7 | 3% |
| round 1 done (one batch: the columns stay on the GPU) | host | 13.2 | 1% |
| statistics pass: observe the distinct values | pass | 15.1 | 1% |
| dictionary pass | pass | 10.7 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 54.3 | 4% |
| write pass: write the packed ranks to the file | pass | 108.7 | 9% |
| report, free, unmap, exit | exit | 45.7 | 4% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 400.3 |
| copy | 116.6 |
| kernel | 276.0 |
| host | 232.9 |
| pass | 188.9 |
| exit | 45.7 |

GPU write pass (median): upload_ms 0.2, distinct_ms 43.6, kernels_ms 13.5, download_ms 22.5, batches 1.0; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gb512 --threads 8

wall 1684 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| create scan device, map input, plan the batches | setup | 234.1 | 14% |
| CUDA context | setup | 163.9 | 10% |
| copy text to GPU | copy | 73.1 | 4% |
| steps 1-2: count line ends (kernel) | kernel | 25.4 | 2% |
| steps 3-4: copy line starts in, kernels | kernel | 43.2 | 3% |
| kinds back, step 5 (find ranks), copy line index in | host | 140.0 | 8% |
| steps 6-8: kernels | kernel | 41.5 | 2% |
| dependency lists (kernels, sort) | kernel | 36.7 | 2% |
| distinct values of every field (kernels, sorts, values back) | kernel | 31.2 | 2% |
| copy columns back, to temporary files | copy | 179.1 | 11% |
| next batch | setup | 6.3 | 0% |
| copy text to GPU | copy | 42.4 | 3% |
| steps 1-2: count line ends (kernel) | kernel | 9.3 | 1% |
| steps 3-4: copy line starts in, kernels | kernel | 24.9 | 1% |
| kinds back, step 5 (find ranks), copy line index in | host | 75.6 | 4% |
| steps 6-8: kernels | kernel | 23.1 | 1% |
| dependency lists (kernels, sort) | kernel | 20.8 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 20.3 | 1% |
| copy columns back, to temporary files | copy | 96.7 | 6% |
| round 1 done, free the scan's buffers | host | 19.0 | 1% |
| statistics pass: observe the distinct values | pass | 25.7 | 2% |
| dictionary pass | pass | 18.0 | 1% |
| write pass: pack on the GPU (copies, kernels) | pass | 81.7 | 5% |
| write pass: write the packed batch to the file | pass | 67.8 | 4% |
| write pass: next batch: columns to the GPU, pack | pass | 44.2 | 3% |
| write pass: write the packed batch to the file | pass | 38.2 | 2% |
| write pass: finish the file | pass | 0.3 | 0% |
| report, free, unmap, exit | exit | 96.2 | 6% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 404.4 |
| copy | 391.3 |
| kernel | 276.3 |
| host | 234.5 |
| pass | 275.9 |
| exit | 96.2 |

GPU write pass (median): upload_ms 70.5, distinct_ms 0.0, kernels_ms 14.7, download_ms 22.1, batches 2.0; packed 207.9 MB

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu+gb128 --threads 8

wall 1955 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| create scan device, map input, plan the batches | setup | 234.7 | 12% |
| CUDA context | setup | 171.9 | 9% |
| copy text to GPU | copy | 18.3 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 6.0 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 7.2 | 0% |
| kinds back, step 5 (find ranks), copy line index in | host | 37.5 | 2% |
| steps 6-8: kernels | kernel | 10.6 | 1% |
| dependency lists (kernels, sort) | kernel | 11.6 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 13.2 | 1% |
| copy columns back, to temporary files | copy | 40.1 | 2% |
| next batch | setup | 9.1 | 0% |
| copy text to GPU | copy | 14.0 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 1.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 6.6 | 0% |
| kinds back, step 5 (find ranks), copy line index in | host | 31.1 | 2% |
| steps 6-8: kernels | kernel | 9.1 | 0% |
| dependency lists (kernels, sort) | kernel | 9.6 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 11.1 | 1% |
| copy columns back, to temporary files | copy | 33.0 | 2% |
| next batch | setup | 9.3 | 0% |
| copy text to GPU | copy | 17.4 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 1.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 6.8 | 0% |
| kinds back, step 5 (find ranks), copy line index in | host | 29.7 | 2% |
| steps 6-8: kernels | kernel | 9.8 | 1% |
| dependency lists (kernels, sort) | kernel | 10.2 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 11.4 | 1% |
| copy columns back, to temporary files | copy | 33.7 | 2% |
| next batch | setup | 8.4 | 0% |
| copy text to GPU | copy | 15.1 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 1.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 7.3 | 0% |
| kinds back, step 5 (find ranks), copy line index in | host | 32.6 | 2% |
| steps 6-8: kernels | kernel | 10.2 | 1% |
| dependency lists (kernels, sort) | kernel | 10.3 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 12.9 | 1% |
| copy columns back, to temporary files | copy | 36.4 | 2% |
| next batch | setup | 9.2 | 0% |
| copy text to GPU | copy | 14.2 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 1.0 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 6.6 | 0% |
| kinds back, step 5 (find ranks), copy line index in | host | 30.0 | 2% |
| steps 6-8: kernels | kernel | 9.5 | 0% |
| dependency lists (kernels, sort) | kernel | 9.7 | 0% |
| distinct values of every field (kernels, sorts, values back) | kernel | 11.8 | 1% |
| copy columns back, to temporary files | copy | 33.8 | 2% |
| next batch | setup | 8.8 | 0% |
| copy text to GPU | copy | 13.7 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 1.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 6.7 | 0% |
| kinds back, step 5 (find ranks), copy line index in | host | 29.6 | 2% |
| steps 6-8: kernels | kernel | 9.4 | 0% |
| dependency lists (kernels, sort) | kernel | 10.6 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 11.5 | 1% |
| copy columns back, to temporary files | copy | 33.2 | 2% |
| next batch | setup | 9.3 | 0% |
| copy text to GPU | copy | 13.9 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 1.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 6.7 | 0% |
| kinds back, step 5 (find ranks), copy line index in | host | 29.7 | 2% |
| steps 6-8: kernels | kernel | 9.5 | 0% |
| dependency lists (kernels, sort) | kernel | 10.3 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 11.5 | 1% |
| copy columns back, to temporary files | copy | 33.3 | 2% |
| next batch | setup | 3.2 | 0% |
| copy text to GPU | copy | 14.1 | 1% |
| steps 1-2: count line ends (kernel) | kernel | 1.0 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 6.6 | 0% |
| kinds back, step 5 (find ranks), copy line index in | host | 29.6 | 2% |
| steps 6-8: kernels | kernel | 9.6 | 0% |
| dependency lists (kernels, sort) | kernel | 9.9 | 1% |
| distinct values of every field (kernels, sorts, values back) | kernel | 10.7 | 1% |
| copy columns back, to temporary files | copy | 34.0 | 2% |
| round 1 done, free the scan's buffers | host | 17.3 | 1% |
| statistics pass: observe the distinct values | pass | 80.4 | 4% |
| dictionary pass | pass | 56.0 | 3% |
| write pass: pack on the GPU (copies, kernels) | pass | 22.6 | 1% |
| write pass: write the packed batch to the file | pass | 16.8 | 1% |
| write pass: next batch: columns to the GPU, pack | pass | 18.5 | 1% |
| write pass: write the packed batch to the file | pass | 12.9 | 1% |
| write pass: next batch: columns to the GPU, pack | pass | 18.5 | 1% |
| write pass: write the packed batch to the file | pass | 12.8 | 1% |
| write pass: next batch: columns to the GPU, pack | pass | 19.9 | 1% |
| write pass: write the packed batch to the file | pass | 14.4 | 1% |
| write pass: next batch: columns to the GPU, pack | pass | 19.2 | 1% |
| write pass: write the packed batch to the file | pass | 12.7 | 1% |
| write pass: next batch: columns to the GPU, pack | pass | 19.2 | 1% |
| write pass: write the packed batch to the file | pass | 12.7 | 1% |
| write pass: next batch: columns to the GPU, pack | pass | 18.7 | 1% |
| write pass: write the packed batch to the file | pass | 12.7 | 1% |
| write pass: next batch: columns to the GPU, pack | pass | 19.1 | 1% |
| write pass: write the packed batch to the file | pass | 12.7 | 1% |
| write pass: finish the file | pass | 0.1 | 0% |
| report, free, unmap, exit | exit | 95.3 | 5% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 463.9 |
| copy | 398.2 |
| kernel | 322.1 |
| host | 267.1 |
| pass | 400.0 |
| exit | 95.3 |

GPU write pass (median): upload_ms 91.8, distinct_ms 0.0, kernels_ms 18.7, download_ms 23.0, batches 8.0; packed 207.9 MB

