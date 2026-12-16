# Runs under an enforced memory limit

cgroup_limit_gb: the limit found in the cgroup of the measured process.

| host | experiment | trace | config | cache | limit_gb | runs | completed | oom_killed | median_ms | peak_anon_mb | majflt | method | cgroup_limit_gb |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| studgpu-node13.inf.ethz.ch | convert_memory_limit | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | dsc-auto-t2 | cold | 1 | 3 | 3 | 0 | 4,664 | 480 | 696 | srun | 1 |
| studgpu-node13.inf.ethz.ch | convert_memory_limit | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | dsc-auto-t2 | cold | 2 | 3 | 3 | 0 | 4,961 | 480 | 725 | srun | 2 |
| studgpu-node13.inf.ethz.ch | convert_memory_limit | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | dsc-auto-t2 | cold | 4 | 3 | 3 | 0 | 4,327 | 479 | 708 | srun | 4 |
| studgpu-node13.inf.ethz.ch | convert_memory_limit | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | dsc-auto-t2-m256M | cold | 1 | 3 | 3 | 0 | 5,760 | 199 | 861 | srun | 1 |
| studgpu-node13.inf.ethz.ch | convert_memory_limit | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | dsc-auto-t2-m256M | cold | 2 | 3 | 3 | 0 | 5,559 | 199 | 880 | srun | 2 |
| studgpu-node13.inf.ethz.ch | convert_memory_limit | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | dsc-auto-t2-m256M | cold | 4 | 3 | 3 | 0 | 5,957 | 191 | 876 | srun | 4 |
| studgpu-node13.inf.ethz.ch | convert_memory_limit | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | main-sd-t2 | cold | 1 | 3 | 3 | 0 | 15,455 | 608 | 1 | srun | 1 |
| studgpu-node13.inf.ethz.ch | convert_memory_limit | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | main-sd-t2 | cold | 2 | 3 | 3 | 0 | 15,338 | 608 | 1 | srun | 2 |
| studgpu-node13.inf.ethz.ch | convert_memory_limit | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | main-sd-t2 | cold | 4 | 3 | 3 | 0 | 15,488 | 608 | 1 | srun | 4 |
