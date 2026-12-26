# Replay or interpolation?

Written by bench/gpu/latency_sweep/compare_methods.py. Error against LogGOPSim itself at 40 random settings, in percent: median / worst. In the header, LogGOPSim runs needed; for the adaptive interpolation, in brackets.

| trace | latency 0-100 us: replay (1) | interpolation | box: replay (1) | corners (16) | grid (81) |
|---|---|---|---|---|---|
| alltoall-p64-n1e6 | 166.32 / 270.5 | 0.00 / 22.0 (41) | 0.00 / 82.4 | 3.60 / 21.7 | 0.00 / 27.0 |
| cloverleaf_8-p8-n1.32846e5 | 0.75 / 2.3 | 0.07 / 0.1 (3) | 0.16 / 0.7 | 0.16 / 0.2 | 0.02 / 0.1 |
| dlrm_4_rt-p4-n1.6676e4 | 0.00 / 0.5 | 0.02 / 0.6 (3) | 0.00 / 4.0 | 0.40 / 2.7 | 0.06 / 2.6 |
| grok_32-p32-n4.0616e6 | 0.10 / 0.6 | 0.10 / 0.5 (12) | 2.93 / 24.7 | 0.41 / 1.5 | 0.30 / 1.1 |
| hpcg_32-p32-n4.09482e6 | 11.14 / 25.5 | 0.15 / 0.3 (3) | 1.59 / 3.5 | 0.28 / 1.0 | 0.14 / 0.5 |
| icon_64-p64-n3.09815e6 | 3.48 / 9.1 | 0.04 / 0.2 (3) | 4.31 / 10.0 | 0.38 / 1.2 | 0.17 / 0.6 |
| lammps_64-p64-n1.01853e6 | 0.10 / 0.5 | 0.05 / 0.3 (3) | 2.29 / 9.1 | 0.50 / 1.5 | 0.16 / 0.8 |
| llama7b_16_rt-p4-n5.32423e6 | 0.15 / 0.6 | 0.21 / 0.6 (3) | 0.36 / 1.9 | 0.28 / 0.7 | 0.16 / 0.7 |
| lulesh_27-p27-n3.88218e6 | 13.22 / 28.4 | 0.23 / 1.5 (3) | 0.65 / 4.0 | 1.11 / 2.8 | 0.42 / 1.5 |
| milc_32-p32-n1.05539e7 | 17.97 / 34.8 | 0.33 / 0.7 (3) | 0.91 / 19.8 | 0.64 / 2.6 | 0.23 / 1.4 |
| openmx_32-p32-n1.38822e6 | 0.90 / 2.0 | 0.02 / 0.1 (3) | 0.58 / 2.1 | 0.17 / 0.8 | 0.19 / 0.4 |
