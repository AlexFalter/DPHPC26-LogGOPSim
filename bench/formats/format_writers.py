"""Writes one legacy trace as Arrow IPC, HDF5 and Parquet files with the same content, and reads every file
back and compares it with the legacy file. Used by formats_access.py; needs numpy, pyarrow and h5py.

Content, the same in every format (one row per operation, all ranks in one table, rank after rank):
  depcnt, type, peer, size, tag, cpu, nic    the legacy record's values (peer and tag as signed 32 bit,
                                             so that the wildcard is -1)
  requires, irequires                        the two lists of the legacy file: the operations that wait
                                             for this one to finish / to start, each as its distance
                                             (their index in the rank minus this operation's)
  rank_first, root_first, roots              first row of each rank; its roots

Every column has the narrowest integer type that holds its values.

Arrow IPC file (arrow.ipc.new_file): a column is dictionary encoded where indices plus dictionary are
smaller than the plain values; the two lists are list<> columns (32-bit offsets); rank_first, root_first
and roots are binary values of the schema metadata. Without compression one record batch holds the whole
trace; with zstd level 3 record batches of 1,024 or 65,536 operations, the unit that is decompressed.
HDF5: one chunked dataset per field, list offsets as their own datasets (N+1 entries) and the lists'
values concatenated; chunks of 1,024 or 65,536 entries; with and without gzip level 4 (with the shuffle
filter). Parquet: the Arrow columns without Arrow's dictionaries (Parquet makes its own), list values
delta encoded, row groups of 1,024 or 65,536 operations, zstd level 3 or nothing.
"""
import h5py
import numpy as np
import pyarrow as pa
import pyarrow.ipc
import pyarrow.parquet as pq

import size_breakdown as sb

SCALARS = ("depcnt", "type", "peer", "size", "tag", "cpu", "nic")
LISTS = ("requires", "irequires")
BLOCKS = {"1k": 1024, "64k": 65536}
ARROW = ("arrow", "arrow-zstd-1k", "arrow-zstd-64k")
HDF5 = ("hdf5-1k", "hdf5-64k", "hdf5-gzip-1k", "hdf5-gzip-64k")
PARQUET = ("parquet-64k", "parquet-zstd-1k", "parquet-zstd-64k")


def narrowest(low, high):
    for dtype in (np.uint8, np.uint16, np.uint32, np.uint64) if low >= 0 else (np.int8, np.int16, np.int32, np.int64):
        if np.iinfo(dtype).min <= low and high <= np.iinfo(dtype).max:
            return dtype
    raise SystemExit(f"values from {low} to {high} do not fit 64 bits")


def narrow(values):
    low, high = (int(values.min()), int(values.max())) if len(values) else (0, 0)
    return values.astype(narrowest(low, high))


def read_trace(legacy):
    """The legacy file as the columns above."""
    counts, records_at = sb.read_legacy(legacy)
    data = np.memmap(legacy, dtype=np.uint8, mode="r")
    scalars = {name: [] for name in SCALARS}
    lengths, values = {n: [] for n in LISTS}, {n: [] for n in LISTS}
    roots = []
    for (nodes, edges, nroots), at in zip(counts, records_at):
        records = data[at:at + 39 * nodes].view(sb.LEGACY_RECORD)
        appendix = data[at + 39 * nodes:at + 39 * nodes + 4 * edges].view("<u4").astype(np.int64)
        roots.append(data[at - 4 * nroots:at].view("<u4").copy())
        for name in SCALARS:
            column = records[name]
            if name in ("peer", "tag"):
                column = column.astype(np.int32)
            elif name == "size" and nodes and int(column.max()) >= 1 << 63:
                raise SystemExit(f"{legacy}: a size of 2^63 or more")
            scalars[name].append(column.astype(np.int64))
        for name, count_field, start_field in (("requires", "nDep", "depIx"), ("irequires", "nSDep", "sDepIx")):
            count = records[count_field].astype(np.int64)
            total = int(count.sum())
            # Entry k of operation i is appendix[start[i] + k].
            index = np.repeat(records[start_field].astype(np.int64) - (np.cumsum(count) - count), count) \
                + np.arange(total)
            lengths[name].append(count)
            values[name].append(appendix[index] - np.repeat(np.arange(nodes), count))
    t = {name: narrow(np.concatenate(scalars[name])) for name in SCALARS}
    for name in LISTS:
        offsets = np.concatenate([[0], np.cumsum(np.concatenate(lengths[name]))])
        if offsets[-1] >= 1 << 31:
            raise SystemExit(f"{legacy}: more list entries than 32-bit offsets count")
        t[name + "_offsets"], t[name] = narrow(offsets), narrow(np.concatenate(values[name]))
    t["rank_first"] = np.concatenate([[0], np.cumsum([c[0] for c in counts])]).astype(np.int64)
    t["root_first"] = np.concatenate([[0], np.cumsum([c[2] for c in counts])]).astype(np.int64)
    t["roots"] = narrow(np.concatenate(roots).astype(np.int64))
    return t


def same(what, got, expected):
    got = np.asarray(got)
    if got.shape != expected.shape or not np.array_equal(got.astype(np.int64), expected.astype(np.int64)):
        raise SystemExit(f"{what}: reads back differently from the legacy file")


# ------------------------------------------------------------------ Arrow and Parquet

def arrow_lists(t, name):
    return pa.ListArray.from_arrays(pa.array(t[name + "_offsets"].astype(np.int32)), pa.array(t[name]))


def arrow_column(values):
    unique, inverse = np.unique(values, return_inverse=True)
    index = narrowest(0, len(unique) - 1)
    if len(values) * index().itemsize + len(unique) * values.itemsize < len(values) * values.itemsize:
        return pa.DictionaryArray.from_arrays(pa.array(inverse.astype(index)), pa.array(unique))
    return pa.array(values)


def metadata(t, **more):
    return {"rank_first": t["rank_first"].tobytes(), "root_first": t["root_first"].tobytes(),
            "roots": t["roots"].astype(np.uint32).tobytes(), **more}


def check_arrow(what, table, meta, t):
    for name in SCALARS:
        column = table.column(name)
        if pa.types.is_dictionary(column.type):
            column = column.cast(column.type.value_type)
        same(f"{what} {name}", column.to_numpy(), t[name])
    for name in LISTS:
        lists = table.column(name).combine_chunks()
        lengths = lists.value_lengths().to_numpy()
        same(f"{what} {name} lengths", lengths, np.diff(t[name + "_offsets"].astype(np.int64)))
        same(f"{what} {name}", lists.flatten().to_numpy(), t[name])
    for name, dtype in (("rank_first", np.int64), ("root_first", np.int64), ("roots", np.uint32)):
        same(f"{what} {name}", np.frombuffer(meta[name.encode()], dtype), t[name])


def write_arrow(path, t, variant):
    columns = {name: arrow_column(t[name]) for name in SCALARS}
    columns.update({name: arrow_lists(t, name) for name in LISTS})
    table = pa.table(columns)
    compressed = variant != "arrow"
    rows = BLOCKS[variant.rsplit("-", 1)[1]] if compressed else table.num_rows
    schema = table.schema.with_metadata(metadata(t, compressed=str(int(compressed)), block_rows=str(rows)))
    options = pa.ipc.IpcWriteOptions(compression=pa.Codec("zstd", compression_level=3) if compressed else None)
    with pa.OSFile(str(path), "wb") as sink, pa.ipc.new_file(sink, schema, options=options) as writer:
        writer.write_table(table.replace_schema_metadata(schema.metadata), max_chunksize=rows)
    with pa.memory_map(str(path)) as source:
        reader = pa.ipc.open_file(source)
        check_arrow(path.name, reader.read_all(), reader.schema.metadata, t)


def write_parquet(path, t, variant):
    columns = {name: pa.array(t[name]) for name in SCALARS}
    columns.update({name: arrow_lists(t, name) for name in LISTS})
    table = pa.table(columns).replace_schema_metadata(metadata(t))
    pq.write_table(table, path, row_group_size=BLOCKS[variant.rsplit("-", 1)[1]],
                   compression="zstd" if "zstd" in variant else "none",
                   compression_level=3 if "zstd" in variant else None, use_dictionary=list(SCALARS),
                   column_encoding={f"{n}.list.element": "DELTA_BINARY_PACKED" for n in LISTS},
                   store_schema=True)
    back = pq.read_table(path)
    check_arrow(path.name, back, pq.read_metadata(path).metadata, t)


# ------------------------------------------------------------------ HDF5

def write_hdf5(path, t, variant):
    chunk = BLOCKS[variant.rsplit("-", 1)[1]]
    filters = {"compression": "gzip", "compression_opts": 4, "shuffle": True} if "gzip" in variant else {}
    with h5py.File(path, "x") as f:
        for name, values in t.items():
            f.create_dataset(name, data=values, chunks=(chunk,), maxshape=(None,), **filters)
    with h5py.File(path, "r") as f:
        if set(f) != set(t):
            raise SystemExit(f"{path.name}: datasets {sorted(f)}")
        for name, values in t.items():
            same(f"{path.name} {name}", f[name][:], values)


def write(directory, t, variant):
    """Writes and verifies one variant; returns the file."""
    kind = variant.split("-")[0]
    path = directory / f"{variant}.{dict(arrow='arrow', hdf5='h5', parquet='parquet')[kind]}"
    dict(arrow=write_arrow, hdf5=write_hdf5, parquet=write_parquet)[kind](path, t, variant)
    return path


# ------------------------------------------------------------------ Chakra

def check_chakra(prefix, t):
    """Parses the Chakra files of goal_to_chakra.py and compares them with the legacy file. Chakra lists the
    operations one waits for; these are the legacy file's lists seen from the other end."""
    def varint(data, at):
        value = shift = 0
        while True:
            byte = data[at]
            at += 1
            value |= (byte & 0x7F) << shift
            shift += 7
            if not byte & 0x80:
                return value, at

    def message(data, begin, end):
        at = begin
        while at < end:
            key, at = varint(data, at)
            if key & 7 == 0:
                value, at = varint(data, at)
                yield key >> 3, value
            elif key & 7 == 2:
                size, at = varint(data, at)
                yield key >> 3, (at, at + size)
                at += size
            else:
                raise SystemExit(f"{prefix}: wire type {key & 7}")

    kinds = {5: 1, 6: 2, 4: 3}  # Chakra node type -> legacy operation type
    first = t["rank_first"]
    columns = {name: np.zeros(int(first[-1]), dtype=np.int64) for name in ("type", "peer", "size", "tag", "cpu", "nic")}
    pairs = {name: [] for name in LISTS}  # (row waited for, row waiting)
    for rank in range(len(first) - 1):
        data = open(f"{prefix}.{rank}.et", "rb").read()
        size, at = varint(data, 0)
        at += size
        row = int(first[rank])
        while at < len(data):
            size, at = varint(data, at)
            node_id = 0
            for field, value in message(data, at, at + size):
                if field == 1:
                    node_id = value
                elif field == 3:
                    columns["type"][row] = kinds[value]
                elif field == 7:
                    columns["size"][row] = value
                elif field in (4, 5):
                    name = "irequires" if field == 4 else "requires"
                    p, stop = value
                    while p < stop:
                        d, p = varint(data, p)
                        pairs[name].append((int(first[rank]) + d, row))
                elif field == 10:
                    attribute = dict(message(data, *value))
                    name = data[slice(*attribute[1])].decode()
                    number = attribute.get(7, attribute.get(9))
                    number = number - (1 << 64) if number >= 1 << 63 else number
                    column = {"comm_dst": "peer", "comm_src": "peer", "comm_size": "size", "comm_tag": "tag",
                              "cpu": "cpu", "nic": "nic"}[name]
                    columns[column][row] = number
                else:
                    raise SystemExit(f"{prefix}: node field {field}")
            if node_id != row - int(first[rank]):
                raise SystemExit(f"{prefix}: node id {node_id} at position {row - int(first[rank])}")
            row += 1
            at += size
        if row != int(first[rank + 1]):
            raise SystemExit(f"{prefix}: rank {rank} has {row - int(first[rank])} nodes")
    message_row = columns["type"] != 3
    for name, values in columns.items():
        expected = t[name].astype(np.int64)
        if name in ("peer", "tag", "nic"):  # a calc has none
            values, expected = values[message_row], expected[message_row]
        same(f"Chakra {name}", values, expected)
    for name in LISTS:
        rows = np.arange(int(first[-1]))
        source = np.repeat(rows, np.diff(t[name + "_offsets"].astype(np.int64)))
        legacy = np.stack([source, source + t[name].astype(np.int64)], axis=1)
        chakra = np.array(pairs[name], dtype=np.int64).reshape(-1, 2)
        order = lambda a: a[np.lexsort((a[:, 1], a[:, 0]))]
        same(f"Chakra {name}", order(chakra), order(legacy))
