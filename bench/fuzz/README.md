# Random tests against upstream

They found or confirmed bugs 2 and 6 in [`bench/lgs_bugs/README.md`](../lgs_bugs/README.md). Not part of `ctest`: they run as long
as they are told to, and need upstream's build. Each case is given by its seed, so a finding can be repeated.

```sh
bash bench/build.sh --builds base                          # upstream
python3 bench/fuzz/valid.py   60 1 BUILD_DIR               # 60 s from seed 1; JOBS=12 processes
python3 bench/fuzz/damaged.py 60 1 BUILD_DIR text          # damaged GOAL files
python3 bench/fuzz/damaged.py 60 1 BUILD_DIR binary        # damaged traces: use a build with sanitizers
python3 bench/fuzz/options.py BUILD_DIR                    # -v, -V, --qstat, --batchmode, --progress
```

Build with sanitizers: `-DCMAKE_CXX_FLAGS="-fsanitize=address,undefined -fno-sanitize-recover=undefined -D_GLIBCXX_ASSERTIONS"`.
A last argument with a `txt2bin` built for CUDA adds `--read scan-gpu` to `valid.py` and `damaged.py text`.
Offending inputs are kept in `/dev/shm/fuzz-*`.

Expected output that is not a bug of ours:
* `UPSTREAM CRASH`: upstream reads outside an array for ranks without operations. Our own run on the legacy file is the reference then.
* `options.py`, `timeline DIFFERENT`: the size column of the timeline file. Upstream prints sizes of 2 GiB and more as negative
  numbers, and when wildcards match a message with a receive of another size, it writes the receive's size; we write the message's.
* `damaged.py binary`, `timeout` or `out of memory`: a damaged version-4 header that claims a huge number of empty ranks.
