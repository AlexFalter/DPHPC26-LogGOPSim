#!/usr/bin/env python3
"""Does packing fields into shared bytes make our files harder to compress?

usage: aligned_records.py [TRACE_ID ...] [--config bench/configs/dsc.json] [--files NAME=LEGACY,V4[,GOAL]]
                          [--max-legacy-bytes N] [--build final] [--scratch DIR] [--out DIR]

For every trace, three byte strings go through zstd -3 and xz -6 in a pipe: the legacy file, the
version-4 file, and the version-4 file with the same codes, but each field of a record in whole bytes of
its own (little-endian; fields without bits stay out). Everything but the records is the same in the last
two. Writes aligned.csv (trace, tool, legacy, packed, aligned: compressed bytes; packed_raw, aligned_raw)
into a new campaign directory under --out. Read from a pipe, zstd does not know the size of its input: against
compressibility.py, which compresses files, results are 4 bytes smaller, and a file of under 256 KB (ours of
dlrm_4_rt) is compressed with other parameters. Inputs as size_breakdown.py. Needs numpy, zstd and xz.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import threading
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import size_breakdown as sb  # noqa: E402
from entropy import extract  # noqa: E402
from size_breakdown import bl  # noqa: E402

CHUNK = 1 << 20  # operations at a time
TOOLS = {"zstd-3": ["zstd", "-3", "-q", "-c"], "xz-6": ["xz", "-6", "-T1", "-c"]}


def aligned(records, info, count):
    """The codes of count packed records, every field in whole bytes."""
    data = np.concatenate([records, np.zeros(9, np.uint8)])
    start = np.arange(count, dtype=np.int64) * info["record_bits"]
    columns = []
    for field in info["fields"]:
        width = (field["bits"] + 7) // 8
        if width:
            codes = extract(data, start + field["bit_offset"], field["bits"]).astype("<u8")
            columns.append(codes.view(np.uint8).reshape(count, 8)[:, :width])
    return np.concatenate(columns, axis=1).tobytes()


def pieces(path, info, align):
    """The file in pieces, with the records of every rank replaced if align."""
    data = np.memmap(path, dtype=np.uint8, mode="r")
    record, at = info["record_bits"] // 8, info["header_bytes"]
    yield data[:at].tobytes()
    for (n, e, r), width in zip(info["ranks"], info["index_bits"]):
        for first in range(0, n, CHUNK):
            count = min(CHUNK, n - first)
            part = data[at + first * record:at + (first + count) * record]
            yield aligned(part, info, count) if align else part.tobytes()
        at += n * record
        lists = (e * width + 7) // 8 + (r * width + 7) // 8
        yield data[at:at + lists].tobytes()
        at += lists
    yield data[at:].tobytes()


def compressed(tool, parts):
    """(bytes in, compressed bytes)"""
    process = subprocess.Popen(TOOLS[tool], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    size = [0]

    def count():
        while block := process.stdout.read(1 << 20):
            size[0] += len(block)

    reader = threading.Thread(target=count)
    reader.start()
    raw = 0
    for part in parts:
        process.stdin.write(part)
        raw += len(part)
    process.stdin.close()
    reader.join()
    if process.wait():
        raise SystemExit(f"{tool} failed")
    return raw, size[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sb.add_input_arguments(ap)
    a = ap.parse_args()
    inputs, excluded = sb.select_inputs(a)
    rows = []
    for item in inputs:
        with sb.version4(item, a) as (path, origin):
            info = sb.read_version4(path)
            for tool in TOOLS:
                legacy = np.memmap(item["legacy"], dtype=np.uint8, mode="r")
                _, old = compressed(tool, (legacy[i:i + (1 << 24)].tobytes() for i in range(0, legacy.size, 1 << 24)))
                packed_raw, packed = compressed(tool, pieces(path, info, False))
                aligned_raw, whole = compressed(tool, pieces(path, info, True))
                if packed_raw != Path(path).stat().st_size:
                    raise SystemExit(f"{item['name']}: {packed_raw} bytes read, not the whole file")
                rows.append({"trace": item["name"], "tool": tool, "legacy": old, "packed": packed, "aligned": whole,
                             "packed_raw": packed_raw, "aligned_raw": aligned_raw, "v4_origin": origin})
                print(rows[-1], flush=True)
    out = bl.new_campaign_dir(a.out or bl.results_dir(), "aligned-records")
    sb.write_csv(out / "aligned.csv", rows)
    (out / "inputs.json").write_text(json.dumps({"argv": sys.argv, "excluded": excluded}, indent=2) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
