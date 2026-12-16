# Measurement environment

| campaign | host | cpu | mem_gb | kernel | wsl | root | governors | no_turbo | thp | compiler | flags_identical | runs | noisy_runs | cold_eviction | cold_resident_max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261216-140240-studgpu-node13-cluster-limits | studgpu-node13.inf.ethz.ch | Intel(R) Xeon(R) Gold 6240 CPU @ 2.60GHz | 376 | 7.0.0-44-generic | False | False | schedutil | 0 | always [madvise] never | g++ (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0 | True | 352 | 0 | posix_fadvise_dontneed | 0 |
