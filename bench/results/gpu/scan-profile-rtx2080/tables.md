# Scan profile, RTX 2080 (PCIe 3.0) + i9-9900K, WSL2, 2026-12-13

bench/gpu/profile_scan.py on the dsc build marked by bench/gpu/scan_marks.py; 5 runs per cell after one warm-up, medians in ms; every output byte-identical to the campaign's .dsc.bin.

| trace | read | threads | wall | setup (device, context) | copies | kernels | scan on CPU | host scan steps | statistics | dictionary | write | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-cpu | 1 | 5365 | 0 | 0 | 0 | 2810 | 124 | 525 | 574 | 1366 | -34 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-cpu | 4 | 1862 | 0 | 0 | 0 | 784 | 126 | 160 | 154 | 628 | 10 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-cpu | 8 | 1250 | 0 | 0 | 0 | 501 | 126 | 89 | 92 | 454 | -12 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu | 1 | 3405 | 438 | 221 | 99 | 0 | 132 | 533 | 577 | 1409 | -5 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu | 4 | 1932 | 422 | 220 | 98 | 0 | 127 | 154 | 165 | 715 | 32 |
| atlahs_llama7b_16_rt-p4-n5.32423e6 | scan-gpu | 8 | 1564 | 417 | 212 | 93 | 0 | 143 | 97 | 96 | 470 | 34 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-cpu | 1 | 11473 | 0 | 0 | 0 | 6005 | 221 | 1112 | 1194 | 2915 | 27 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-cpu | 4 | 4039 | 0 | 0 | 0 | 1742 | 221 | 321 | 323 | 1281 | 151 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-cpu | 8 | 2695 | 0 | 0 | 0 | 1093 | 237 | 192 | 189 | 1017 | -33 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu | 1 | 6584 | 389 | 463 | 208 | 0 | 236 | 1158 | 1214 | 2947 | -31 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu | 4 | 3734 | 443 | 524 | 213 | 0 | 265 | 345 | 331 | 1509 | 104 |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7 | scan-gpu | 8 | 2797 | 409 | 512 | 203 | 0 | 236 | 201 | 198 | 913 | 124 |
| stencil3d-p64-n1e7 | scan-cpu | 1 | 11391 | 0 | 0 | 0 | 5001 | 203 | 1256 | 1565 | 3319 | 47 |
| stencil3d-p64-n1e7 | scan-cpu | 4 | 4059 | 0 | 0 | 0 | 1461 | 216 | 334 | 558 | 1464 | 25 |
| stencil3d-p64-n1e7 | scan-cpu | 8 | 2592 | 0 | 0 | 0 | 927 | 217 | 197 | 403 | 869 | -22 |
| stencil3d-p64-n1e7 | scan-gpu | 1 | 7545 | 463 | 474 | 178 | 0 | 208 | 1270 | 1579 | 3329 | 44 |
| stencil3d-p64-n1e7 | scan-gpu | 4 | 3777 | 432 | 471 | 176 | 0 | 208 | 358 | 579 | 1373 | 179 |
| stencil3d-p64-n1e7 | scan-gpu | 8 | 2915 | 442 | 520 | 174 | 0 | 254 | 220 | 419 | 795 | 90 |

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu --threads 1

wall 7545 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 252.8 | 3% |
| estimate line count (first 64 MiB) | host | 33.8 | 0% |
| CUDA context | setup | 203.2 | 3% |
| copy text to GPU | copy | 121.0 | 2% |
| copy custom field names to GPU | copy | 0.6 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 40.1 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 93.2 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 200.3 | 3% |
| step 5: find ranks (serial) | host | 82.2 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.4 | 0% |
| steps 6-8: kernels | kernel | 44.4 | 1% |
| steps 6-8: copy columns back | copy | 118.0 | 2% |
| dependency lists (counting sort) | host | 91.6 | 1% |
| statistics pass (+ freeing the scan device) | pass | 1270.2 | 17% |
| dictionary pass | pass | 1578.9 | 21% |
| write pass | pass | 3328.9 | 44% |
| report, free, unmap, exit | exit | 41.8 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 456.1 |
| copy | 476.4 |
| kernel | 177.7 |
| host | 207.7 |
| pass | 6178.0 |
| exit | 41.8 |

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu --threads 4

wall 3777 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 247.9 | 7% |
| estimate line count (first 64 MiB) | host | 33.7 | 1% |
| CUDA context | setup | 184.5 | 5% |
| copy text to GPU | copy | 116.7 | 3% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 38.1 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 91.1 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 201.5 | 5% |
| step 5: find ranks (serial) | host | 80.9 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 34.0 | 1% |
| steps 6-8: kernels | kernel | 44.2 | 1% |
| steps 6-8: copy columns back | copy | 110.5 | 3% |
| dependency lists (counting sort) | host | 91.2 | 2% |
| statistics pass (+ freeing the scan device) | pass | 358.2 | 9% |
| dictionary pass | pass | 579.3 | 15% |
| write pass | pass | 1373.4 | 36% |
| report, free, unmap, exit | exit | 42.1 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 432.4 |
| copy | 463.2 |
| kernel | 173.5 |
| host | 206.2 |
| pass | 2310.9 |
| exit | 42.1 |

### stencil3d-p64-n1e7-inferred.goal --read scan-gpu --threads 8

wall 2915 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 242.0 | 8% |
| estimate line count (first 64 MiB) | host | 33.8 | 1% |
| CUDA context | setup | 198.6 | 7% |
| copy text to GPU | copy | 122.2 | 4% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 38.5 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 91.3 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 229.6 | 8% |
| step 5: find ranks (serial) | host | 124.6 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 34.7 | 1% |
| steps 6-8: kernels | kernel | 44.6 | 2% |
| steps 6-8: copy columns back | copy | 129.9 | 4% |
| dependency lists (counting sort) | host | 92.9 | 3% |
| statistics pass (+ freeing the scan device) | pass | 220.2 | 8% |
| dictionary pass | pass | 418.7 | 14% |
| write pass | pass | 795.0 | 27% |
| report, free, unmap, exit | exit | 41.0 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 440.6 |
| copy | 516.8 |
| kernel | 174.4 |
| host | 251.6 |
| pass | 1433.9 |
| exit | 41.0 |

### stencil3d-p64-n1e7-inferred.goal --read scan-cpu --threads 1

wall 11391 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 34.1 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 287.7 | 3% |
| steps 3-4: record line ends, classify | compute | 1169.8 | 10% |
| step 5: find ranks (serial) | host | 87.5 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 3629.3 | 32% |
| dependency lists (counting sort) | host | 85.7 | 1% |
| statistics pass (+ freeing the scan device) | pass | 1255.6 | 11% |
| dictionary pass | pass | 1565.2 | 14% |
| write pass | pass | 3318.8 | 29% |
| report, free, unmap, exit | exit | 1.8 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 5086.7 |
| host | 207.4 |
| pass | 6139.6 |
| exit | 1.8 |

### stencil3d-p64-n1e7-inferred.goal --read scan-cpu --threads 4

wall 4059 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 33.8 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 84.9 | 2% |
| steps 3-4: record line ends, classify | compute | 321.0 | 8% |
| step 5: find ranks (serial) | host | 106.4 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1047.4 | 26% |
| dependency lists (counting sort) | host | 84.2 | 2% |
| statistics pass (+ freeing the scan device) | pass | 334.3 | 8% |
| dictionary pass | pass | 557.9 | 14% |
| write pass | pass | 1464.3 | 36% |
| report, free, unmap, exit | exit | 2.6 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 0.0 |
| compute | 1453.2 |
| host | 224.6 |
| pass | 2356.5 |
| exit | 2.6 |

### stencil3d-p64-n1e7-inferred.goal --read scan-cpu --threads 8

wall 2592 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 34.2 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 64.6 | 2% |
| steps 3-4: record line ends, classify | compute | 206.1 | 8% |
| step 5: find ranks (serial) | host | 96.5 | 4% |
| allocate columns | host | 0.1 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 647.6 | 25% |
| dependency lists (counting sort) | host | 86.5 | 3% |
| statistics pass (+ freeing the scan device) | pass | 196.9 | 8% |
| dictionary pass | pass | 402.9 | 16% |
| write pass | pass | 869.4 | 34% |
| report, free, unmap, exit | exit | 3.5 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 0.0 |
| compute | 918.4 |
| host | 217.5 |
| pass | 1469.3 |
| exit | 3.5 |

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu --threads 1

wall 3405 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 244.2 | 7% |
| estimate line count (first 64 MiB) | host | 33.8 | 1% |
| CUDA context | setup | 186.2 | 5% |
| copy text to GPU | copy | 59.7 | 2% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 22.5 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 46.3 | 1% |
| steps 3-4: copy line ends and kinds back | copy | 95.5 | 3% |
| step 5: find ranks (serial) | host | 47.3 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.4 | 1% |
| steps 6-8: kernels | kernel | 30.4 | 1% |
| steps 6-8: copy columns back | copy | 47.8 | 1% |
| dependency lists (counting sort) | host | 50.0 | 1% |
| statistics pass (+ freeing the scan device) | pass | 533.3 | 16% |
| dictionary pass | pass | 577.0 | 17% |
| write pass | pass | 1409.2 | 41% |
| report, free, unmap, exit | exit | 42.4 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 430.4 |
| copy | 222.0 |
| kernel | 99.2 |
| host | 131.4 |
| pass | 2519.5 |
| exit | 42.4 |

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu --threads 4

wall 1932 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 246.7 | 13% |
| estimate line count (first 64 MiB) | host | 33.8 | 2% |
| CUDA context | setup | 177.3 | 9% |
| copy text to GPU | copy | 57.7 | 3% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 21.0 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 46.3 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 99.5 | 5% |
| step 5: find ranks (serial) | host | 44.4 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.8 | 1% |
| steps 6-8: kernels | kernel | 30.4 | 2% |
| steps 6-8: copy columns back | copy | 43.7 | 2% |
| dependency lists (counting sort) | host | 49.4 | 3% |
| statistics pass (+ freeing the scan device) | pass | 154.0 | 8% |
| dictionary pass | pass | 164.9 | 9% |
| write pass | pass | 715.1 | 37% |
| report, free, unmap, exit | exit | 41.3 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 424.0 |
| copy | 220.2 |
| kernel | 97.7 |
| host | 127.8 |
| pass | 1034.0 |
| exit | 41.3 |

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-gpu --threads 8

wall 1564 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 244.4 | 16% |
| estimate line count (first 64 MiB) | host | 33.9 | 2% |
| CUDA context | setup | 173.1 | 11% |
| copy text to GPU | copy | 57.3 | 4% |
| copy custom field names to GPU | copy | 0.6 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 19.6 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 43.3 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 96.9 | 6% |
| step 5: find ranks (serial) | host | 48.0 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 18.2 | 1% |
| steps 6-8: kernels | kernel | 30.0 | 2% |
| steps 6-8: copy columns back | copy | 44.4 | 3% |
| dependency lists (counting sort) | host | 48.5 | 3% |
| statistics pass (+ freeing the scan device) | pass | 97.0 | 6% |
| dictionary pass | pass | 96.5 | 6% |
| write pass | pass | 470.1 | 30% |
| report, free, unmap, exit | exit | 38.3 | 2% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 417.4 |
| copy | 217.4 |
| kernel | 92.9 |
| host | 130.7 |
| pass | 663.6 |
| exit | 38.3 |

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-cpu --threads 1

wall 5365 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 33.9 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 141.2 | 3% |
| steps 3-4: record line ends, classify | compute | 560.8 | 10% |
| step 5: find ranks (serial) | host | 44.1 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 2109.1 | 39% |
| dependency lists (counting sort) | host | 44.7 | 1% |
| statistics pass (+ freeing the scan device) | pass | 524.6 | 10% |
| dictionary pass | pass | 574.4 | 11% |
| write pass | pass | 1366.1 | 25% |
| report, free, unmap, exit | exit | 1.4 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 2811.1 |
| host | 122.7 |
| pass | 2465.1 |
| exit | 1.4 |

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-cpu --threads 4

wall 1862 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 33.8 | 2% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 39.7 | 2% |
| steps 3-4: record line ends, classify | compute | 157.7 | 8% |
| step 5: find ranks (serial) | host | 46.3 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 588.3 | 32% |
| dependency lists (counting sort) | host | 45.2 | 2% |
| statistics pass (+ freeing the scan device) | pass | 159.8 | 9% |
| dictionary pass | pass | 153.8 | 8% |
| write pass | pass | 627.9 | 34% |
| report, free, unmap, exit | exit | 1.7 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 785.7 |
| host | 125.5 |
| pass | 941.5 |
| exit | 1.7 |

### atlahs_llama7b_16_rt-p4-n5.32423e6-inferred.goal --read scan-cpu --threads 8

wall 1250 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 33.8 | 3% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 26.3 | 2% |
| steps 3-4: record line ends, classify | compute | 103.4 | 8% |
| step 5: find ranks (serial) | host | 48.3 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 369.2 | 30% |
| dependency lists (counting sort) | host | 44.9 | 4% |
| statistics pass (+ freeing the scan device) | pass | 89.4 | 7% |
| dictionary pass | pass | 92.0 | 7% |
| write pass | pass | 453.9 | 36% |
| report, free, unmap, exit | exit | 1.8 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 498.8 |
| host | 127.3 |
| pass | 635.3 |
| exit | 1.8 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu --threads 1

wall 6584 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 211.4 | 3% |
| estimate line count (first 64 MiB) | host | 33.7 | 1% |
| CUDA context | setup | 175.6 | 3% |
| copy text to GPU | copy | 121.2 | 2% |
| copy custom field names to GPU | copy | 0.4 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 45.0 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.1 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 99.8 | 2% |
| steps 3-4: copy line ends and kinds back | copy | 209.0 | 3% |
| step 5: find ranks (serial) | host | 102.8 | 2% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 35.9 | 1% |
| steps 6-8: kernels | kernel | 63.5 | 1% |
| steps 6-8: copy columns back | copy | 97.9 | 1% |
| dependency lists (counting sort) | host | 96.6 | 1% |
| statistics pass (+ freeing the scan device) | pass | 1157.9 | 18% |
| dictionary pass | pass | 1213.8 | 18% |
| write pass | pass | 2947.5 | 45% |
| report, free, unmap, exit | exit | 40.8 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 387.0 |
| copy | 464.4 |
| kernel | 208.4 |
| host | 233.3 |
| pass | 5319.1 |
| exit | 40.8 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu --threads 4

wall 3734 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 256.0 | 7% |
| estimate line count (first 64 MiB) | host | 34.4 | 1% |
| CUDA context | setup | 187.1 | 5% |
| copy text to GPU | copy | 126.0 | 3% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 46.6 | 1% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 99.9 | 3% |
| steps 3-4: copy line ends and kinds back | copy | 234.9 | 6% |
| step 5: find ranks (serial) | host | 135.2 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 37.0 | 1% |
| steps 6-8: kernels | kernel | 64.9 | 2% |
| steps 6-8: copy columns back | copy | 120.5 | 3% |
| dependency lists (counting sort) | host | 101.3 | 3% |
| statistics pass (+ freeing the scan device) | pass | 345.3 | 9% |
| dictionary pass | pass | 331.4 | 9% |
| write pass | pass | 1508.7 | 40% |
| report, free, unmap, exit | exit | 43.0 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 443.1 |
| copy | 519.0 |
| kernel | 211.5 |
| host | 271.1 |
| pass | 2185.5 |
| exit | 43.0 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-gpu --threads 8

wall 2797 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 236.7 | 8% |
| estimate line count (first 64 MiB) | host | 33.4 | 1% |
| CUDA context | setup | 172.5 | 6% |
| copy text to GPU | copy | 122.6 | 4% |
| copy custom field names to GPU | copy | 0.5 | 0% |
| steps 1-2: count line ends (kernel) | kernel | 44.1 | 2% |
| steps 1-2: copy counts back, prefix sum | host | 0.2 | 0% |
| steps 3-4: copy line starts in, kernels | kernel | 100.1 | 4% |
| steps 3-4: copy line ends and kinds back | copy | 212.6 | 8% |
| step 5: find ranks (serial) | host | 107.1 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: copy line index in, clear table | copy | 36.9 | 1% |
| steps 6-8: kernels | kernel | 64.1 | 2% |
| steps 6-8: copy columns back | copy | 140.5 | 5% |
| dependency lists (counting sort) | host | 94.8 | 3% |
| statistics pass (+ freeing the scan device) | pass | 201.4 | 7% |
| dictionary pass | pass | 198.1 | 7% |
| write pass | pass | 913.4 | 33% |
| report, free, unmap, exit | exit | 40.9 | 1% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 409.2 |
| copy | 513.0 |
| kernel | 208.4 |
| host | 235.7 |
| pass | 1312.9 |
| exit | 40.9 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-cpu --threads 1

wall 11473 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.0 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 33.4 | 0% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 303.6 | 3% |
| steps 3-4: record line ends, classify | compute | 1173.3 | 10% |
| step 5: find ranks (serial) | host | 94.0 | 1% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 4492.6 | 39% |
| dependency lists (counting sort) | host | 86.0 | 1% |
| statistics pass (+ freeing the scan device) | pass | 1111.8 | 10% |
| dictionary pass | pass | 1193.8 | 10% |
| write pass | pass | 2915.3 | 25% |
| report, free, unmap, exit | exit | 1.9 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 5969.5 |
| host | 213.5 |
| pass | 5220.8 |
| exit | 1.9 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-cpu --threads 4

wall 4039 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.6 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.1 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 33.3 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 96.8 | 2% |
| steps 3-4: record line ends, classify | compute | 362.6 | 9% |
| step 5: find ranks (serial) | host | 101.5 | 3% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 1278.1 | 32% |
| dependency lists (counting sort) | host | 87.3 | 2% |
| statistics pass (+ freeing the scan device) | pass | 321.1 | 8% |
| dictionary pass | pass | 323.0 | 8% |
| write pass | pass | 1280.7 | 32% |
| report, free, unmap, exit | exit | 2.3 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.6 |
| setup | 0.0 |
| compute | 1737.6 |
| host | 222.2 |
| pass | 1924.8 |
| exit | 2.3 |

### atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred.goal --read scan-cpu --threads 8

wall 2695 ms (median of 5), output identical: True

| interval | group | median ms | share |
|---|---|---|---|
| process start, configuration | startup | 1.5 | 0% |
| rank source setup | host | 0.0 | 0% |
| first pass starts the scan | host | 0.2 | 0% |
| create scan device, map input | setup | 0.0 | 0% |
| estimate line count (first 64 MiB) | host | 34.5 | 1% |
| load (CPU: nothing to copy) | host | 0.0 | 0% |
| steps 1-2: count line ends, prefix sum | compute | 64.8 | 2% |
| steps 3-4: record line ends, classify | compute | 208.6 | 8% |
| step 5: find ranks (serial) | host | 104.7 | 4% |
| allocate columns | host | 0.0 | 0% |
| steps 6-8: read operations, labels, dependencies | compute | 824.6 | 31% |
| dependency lists (counting sort) | host | 89.5 | 3% |
| statistics pass (+ freeing the scan device) | pass | 191.6 | 7% |
| dictionary pass | pass | 189.1 | 7% |
| write pass | pass | 1016.9 | 38% |
| report, free, unmap, exit | exit | 2.7 | 0% |

| group | median ms (sum of interval medians) |
|---|---|
| startup | 1.5 |
| setup | 0.0 |
| compute | 1098.0 |
| host | 229.0 |
| pass | 1397.6 |
| exit | 2.7 |

