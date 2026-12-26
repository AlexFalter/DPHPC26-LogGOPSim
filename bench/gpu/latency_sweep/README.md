# One simulation, replayed for many networks (GPU experiment, 2026-12-15)

**Question:** LogGOPSim answers one question per run: how long does this schedule take on this
network? Can a GPU answer it for a thousand latencies at once?

**Answer:** yes, in 6–760 ms for most traces, but it is not the best way to get a latency curve.
Three ordinary simulations with straight lines between them are more accurate on almost every
recording and need no GPU (`adaptive_sweep.py`). The replay is kept as an experiment that shows what the simulation's
event loop allows on a GPU and where it stops.

## What it does

1. `apply_recorder.py` adds a recorder to a copy of LogGOPSim. One run then writes down which events
   it executed, in order (40 bytes each, 1.2–1.4× the run time).
2. `latency_sweep` turns the recording into a program of `max` and `+` per host. The order in which
   each CPU and NIC handles its events is fixed from here on; only the times are recomputed.
3. The program runs for all network settings together. On the GPU, one warp is one host for 32
   settings, and hosts wait for each other's messages in memory, without barriers (the idea of
   synchronisation-free triangular solvers: Liu et al., Euro-Par 2016). On the CPU, AVX2 and
   OpenMP do the same for 16–64 settings per batch.

Fixing the order is necessary. The longest path through the dependencies alone, without busy CPUs
and NICs, was 9–93% too low on 4 of 6 traces. (LLAMP, arXiv 2404.14193, answers the latency
question with linear programs over such a graph.)

## Results (RTX 2080, i9-9900K with 16 threads; [tables](../../results/gpu/latency-sweep-rtx2080/tables.md))

**Correct:** at the recorded setting, the replay equals LogGOPSim to the nanosecond in 28 of 28
cases, and GPU and CPU agree for every setting of every trace.

**Fast:** 1,024 latencies take 6–760 ms on the GPU for 12 of 14 traces, against 1–83 minutes for as
many LogGOPSim runs on one core. Most of that comes from the replay, not from the GPU: the same
replay on 16 CPU threads is at most 5.7× slower on those traces, and faster on Llama 7B. Starting
CUDA costs 0.4 s, so counting the whole process, the CPU finishes first on 11 of the 14 traces.

**Where the GPU loses:** data-parallel training (`dp_nccl`), 9.5 s against 2.8 s on the CPU. Its
ring allreduce passes messages from host to host, so almost every warp waits. A GPU needs many
hosts with work at the same time.

**Where the replay is wrong:** away from the recorded setting, other messages would go first. At
40 times the recorded latency, the error is below 2.5% for 6 of the 10 recordings, but +9% (ICON),
+26% (HPCG), +28% (LULESH), +35% (MILC), and +270% for a generated all-to-all. The replay gives no
warning.

## Replay or interpolation? ([all numbers](../../results/gpu/latency-sweep-rtx2080/methods.md))

The run time is close to piecewise linear in the latency: between two changes of the longest path,
it grows by the number of messages on that path. So the simplest method is to simulate both ends
and the middle, and to repeat on both halves where the straight line misses the middle by more than
1%. `compare_methods.py` checks it against LogGOPSim at 40 random latencies from 0 to 100 µs:

| trace | replay: worst error | interpolation: worst error | LogGOPSim runs for the interpolation |
|---|---|---|---|
| Llama 7B, DLRM, LAMMPS | 0.6% | 0.6% | 3 |
| CloverLeaf, OpenMX | 2.3% | 0.1% | 3 |
| Grok | 0.6% | 0.5% | 12 |
| ICON | 9.1% | 0.2% | 3 |
| HPCG | 25.5% | 0.3% | 3 |
| LULESH | 28.4% | 1.5% | 3 |
| MILC | 34.8% | 0.7% | 3 |
| all-to-all (generated) | 270% | 22% | 41 |

**For a latency curve, simulate a few points and interpolate.** Three runs of the unchanged simulator
are as good as the replay or much better on every recording except Grok, which needs 12. On the
all-to-all, the run time itself jumps when messages change places; `adaptive_sweep.py` reports such
places instead of hiding them.

The table in `methods.md` also varies L, o, g and G together. There a single replay is off by at most
0.7–25% on the recordings, and 16 simulations at the corners with interpolation between them by at most
0.2–2.8%.

## Use

```sh
# The recommended way to a latency curve: a few simulations, any LogGOPSim
python3 bench/gpu/latency_sweep/adaptive_sweep.py --simulator build/LogGOPSim trace.sd.bin --csv curve.csv

# The replay
bash bench/gpu/latency_sweep/build.sh OUT --recorder SOURCE_ROOT          # a checkout of the simulator; copied, not changed
LOGGOPSIM_RECORD_EVENTS=run.rec OUT/LogGOPSim-record -f trace.sd.bin -b
OUT/latency_sweep --recording run.rec --L 0:100000:1024 --device both --csv curve.csv

python3 bench/gpu/latency_sweep/evaluate.py --bin OUT --simulator LOGGOPSIM --out DIR TRACE.sd.bin ...         # speed and error
python3 bench/gpu/latency_sweep/compare_methods.py --bin OUT --simulator LOGGOPSIM --out DIR TRACE.sd.bin ...  # against interpolation
```

`latency_sweep --help` lists the options. `--o`, `--g`, `--G` and `--O` take the same ranges as
`--L`, and all combinations are replayed. S (the rendezvous threshold) is fixed by the recording.

If a launch on the GPU gets no further (a wrong value in a message slot, as on a faulty GPU), the replay stops with
"the GPU replay is stuck" instead of waiting forever. `evaluate.py` writes such a failure down in its tables,
continues with the other measurements and exits with status 1.

## When a replay could still pay

Interpolation needs more simulations with every parameter: a grid of 3 values for 4 parameters is
already 81. With hundreds of parameters it is out of reach, e.g. a latency of its own for every pair
of hosts, or random noise on every operation. A replay needs one run for either, and a GPU could
try thousands of samples at once. Not built.
