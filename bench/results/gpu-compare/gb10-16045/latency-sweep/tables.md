# One recorded run, replayed for many network settings

Written by bench/gpu/latency_sweep/evaluate.py. Default setting: L=2500 ns, o=1500 ns, g=1000 ns, G=6 ns/byte, O=0, S=65535.

## Speed

1024 latencies from 0 to 100 us. Replay: median of 5, without reading the recording; whole process: with it, and with starting CUDA. LogGOPSim: median time of one run (one core), and that times the number of settings.

| trace | hosts | events | LogGOPSim, one run | all settings, one core | CPU replay | GPU replay | CPU / GPU | CPU, whole process | GPU, whole process | CPU / GPU for 16,384 settings |
|---|---|---|---|---|---|---|---|---|---|---|
| stencil3d-p64-n1e7 | 64 | 19,230,400 | 2.72 s | 46 min | 975 ms | 529 ms | 1.8× | 1,665 ms | 1,843 ms | 11.75 s / 7.96 s = 1.5× |
| llama7b_16_rt | 4 | 6,215,710 | 1.60 s | 27 min | 115 ms | 407 ms | 0.3× | 267 ms | 1,025 ms | 1.29 s / 1.95 s = 0.7× |

## Error of the replay against LogGOPSim, sweeping L

(replayed - simulated) / simulated; the other parameters at their defaults. L in ns. First line of a trace: recorded at L = 2.5 us, second: at L = 100 us.

| trace | 0 | 500 | 1,000 | 2,500 | 5,000 | 10,000 | 25,000 | 50,000 | 100,000 | 250,000 | 1,000,000 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| stencil3d-p64-n1e7 | — | — | — | 0 | — | — | — | — | 0 | — | +145.32% |
|  | — | — | — | 0 | — | — | — | — | 0 | — | +145.32% |
| llama7b_16_rt | — | — | — | 0 | — | — | — | — | +0.10% | — | +1.39% |
|  | — | — | — | -0.07% | — | — | — | — | 0 | — | +0.73% |

## Error of the replay against LogGOPSim, sweeping G

(replayed - simulated) / simulated; the other parameters at their defaults. G in ns/byte. First line of a trace: recorded at L = 2.5 us.

| trace | 0 | 1 | 3 | 6 | 12 | 25 | 50 |
|---|---|---|---|---|---|---|---|
| stencil3d-p64-n1e7 | — | — | — | 0 | — | 0 | — |
| llama7b_16_rt | — | — | — | 0 | — | -0.03% | — |

## Error of the replay against LogGOPSim, sweeping o

(replayed - simulated) / simulated; the other parameters at their defaults. o in ns. First line of a trace: recorded at L = 2.5 us.

| trace | 0 | 500 | 1,500 | 3,000 | 10,000 |
|---|---|---|---|---|---|
| stencil3d-p64-n1e7 | — | — | 0 | — | 0 |
| llama7b_16_rt | — | — | 0 | — | +0.49% |

## Recording

| trace | LogGOPSim | recording run | file | latency for +1% run time | for +5% |
|---|---|---|---|---|---|
| stencil3d-p64-n1e7 | 2.72 s | 3.26 s | 769 MB | 6.6 us | 23.0 us |
| llama7b_16_rt | 1.60 s | 1.83 s | 249 MB | > 100 us | > 100 us |

At the recorded setting, the replay equals LogGOPSim to the nanosecond in 4 of 4 cases.
