# GPU comparison

Medians, warm page cache. Written by bench/gpu/compare_gpus.py.

## Machines

| GPU | sm | CPU | CPUs available | link (nvidia-smi) | copy to GPU GB/s | driver | identical files | results |
|---|---|---|---|---|---|---|---|---|
| NVIDIA GeForce RTX 2080 | 75 | Intel(R) Core(TM) i9-9900K CPU @ 3.60GHz | 16 | gen 3 x16 | 9.4 | 581.57 | 12/12 | 2080-local |

## Whole conversions (GOAL text to the branch's format)

**llama7b_16_rt**, wall seconds:

| GPU | threads | main | branch, CPU scan | branch, GPU scan | all on the GPU | CPU scan / all on GPU |
|---|---|---|---|---|---|---|
| NVIDIA GeForce RTX 2080 | 8 | 12.32 | 1.23 | 1.45 | 0.88 | 1.40× |

**moe8x8b_64_rt**, wall seconds:

| GPU | threads | main | branch, CPU scan | branch, GPU scan | all on the GPU | CPU scan / all on GPU |
|---|---|---|---|---|---|---|
| NVIDIA GeForce RTX 2080 | 8 | 23.23 | 2.67 | 2.61 | 1.32 | 2.02× |

**stencil3d-p64-n1e7**, wall seconds:

| GPU | threads | main | branch, CPU scan | branch, GPU scan | all on the GPU | CPU scan / all on GPU |
|---|---|---|---|---|---|---|
| NVIDIA GeForce RTX 2080 | 8 | 17.64 | 2.55 | 2.67 | 1.14 | 2.24× |

## Where an all-GPU conversion's time goes

| GPU | trace | wall ms | start CUDA | copy text in | scan (kernels, other copies, host steps) | passes 1–3 on the GPU | write the file | exit | CUDA share |
|---|---|---|---|---|---|---|---|---|---|
| NVIDIA GeForce RTX 2080 | llama7b_16_rt | 884 | 401 | 52 | 244 | 96 | 50 | 42 | 45% |
| NVIDIA GeForce RTX 2080 | moe8x8b_64_rt | 1,282 | 397 | 118 | 463 | 150 | 110 | 44 | 31% |
| NVIDIA GeForce RTX 2080 | stencil3d-p64-n1e7 | 1,086 | 392 | 111 | 376 | 107 | 55 | 45 | 36% |

## Reading and packing the binary file on the GPU

Total of one pass over the file: transfer, specialised decode kernel, dependency check. direct needs a GPU that can read pageable host memory (GB10). pinned and mapped leave out locking the pages once.

| GPU | trace | copy ms | pinned ms | mapped ms | direct ms | kernel ns/record, specialised | generic | pack on GPU ns/record |
|---|---|---|---|---|---|---|---|---|
| NVIDIA GeForce RTX 2080 | llama7b_16_rt | 13.1 | 10.3 | 15.6 | – | 0.193 | 0.207 | 0.54 |
| NVIDIA GeForce RTX 2080 | moe8x8b_64_rt | 30.5 | 23.3 | 34.2 | – | 0.221 | 0.270 | 0.50 |
| NVIDIA GeForce RTX 2080 | stencil3d-p64-n1e7 | 18.3 | 13.5 | 18.4 | – | 0.088 | 0.131 | 0.43 |
