#!/usr/bin/env python3
"""Writes a GOAL trace as Apache Parquet files and as the plain columns goal_to_otf2.c reads.

usage: goal_to_parquet.py INPUT.goal OUTPUT_PREFIX     (needs pyarrow and numpy)

Parquet is the best known general-purpose format that describes itself and packs its values, with the
two encodings our format has as well (dictionaries and bit-packing). One row per operation, all of
GOAL's standard fields, nothing lost:

  rank, type, size, peer, tag, cpu, nic, requires list<int32>, irequires list<int32>

The encodings favour Parquet: dictionary + run-length/bit-packing for the fields, and delta encoding for the
dependency lists, stored as the distance to the operation (mostly 1), which is smaller than the
index. Pages hold 8 KB, the size the specification recommends for reading single rows, in
OUTPUT_PREFIX.small-pages.parquet, and 1 MB, pyarrow's default, in the others.

  OUTPUT_PREFIX.small-pages.parquet   no compression, 8 KB pages
  OUTPUT_PREFIX.plain.parquet         no compression
  OUTPUT_PREFIX.zstd.parquet          zstd on top
  OUTPUT_PREFIX.columns               for goal_to_otf2: per rank int64 count, then the columns kind (uint8),
                                      size (uint64), peer (int32), tag (int64)
"""
import os
import sys

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from goal_to_chakra import read_goal

FIELDS = {"size": np.uint64, "peer": np.int32, "tag": np.int64, "cpu": np.int32, "nic": np.int32}
LISTS = ("requires", "irequires")
VARIANTS = {"small-pages": dict(compression="none", data_page_size=8 << 10, write_page_index=True),
            "plain": dict(compression="none"),
            "zstd": dict(compression="zstd", compression_level=6)}


def distances(lists):
    """pyarrow list<int32> column: for operation i that depends on j, the value i - j."""
    offsets = np.cumsum([0] + [len(x) for x in lists], dtype=np.int32)
    values = np.fromiter((i - j for i, x in enumerate(lists) for j in x), dtype=np.int32, count=int(offsets[-1]))
    return pa.ListArray.from_arrays(pa.array(offsets), pa.array(values))


def table(rank, ops, finish, start):
    n = len(ops)
    columns = {"rank": np.full(n, rank, dtype=np.int32), "type": np.fromiter((k for _, k, _ in ops), np.uint8, n)}
    for name, dtype in FIELDS.items():
        columns[name] = np.fromiter((v[name] for _, _, v in ops), dtype, n)
    return columns, pa.table({**columns, "requires": distances(finish), "irequires": distances(start)})


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, prefix = sys.argv[1:]
    tables = []
    with open(prefix + ".columns", "xb") as out:
        for rank, ops, finish, start in read_goal(source):
            columns, t = table(rank, ops, finish, start)
            tables.append(t)
            out.write(np.int64(len(ops)).tobytes())
            for name in ("type", "size", "peer", "tag"):
                out.write(columns[name].tobytes())
    whole = pa.concat_tables(tables)
    lists = {f"{name}.list.element": "DELTA_BINARY_PACKED" for name in LISTS}
    for variant, options in VARIANTS.items():
        path = f"{prefix}.{variant}.parquet"
        if os.path.exists(path):
            sys.exit(f"{path} exists: not overwriting it")
        pq.write_table(whole, path, use_dictionary=["rank", "type", *FIELDS], column_encoding=lists, **options)
        assert pq.read_table(path).equals(whole), f"{path} reads back differently"


if __name__ == "__main__":
    main()
