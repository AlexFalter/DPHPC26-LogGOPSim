#!/usr/bin/env python3
"""Statistics of a Chakra ET file (one rank), read at the protobuf wire level, no Chakra install.

Usage: python3 -I chakra_stats.py FILE.et [...]

A Chakra ET file is a sequence of varint-length-prefixed messages: GlobalMetadata, then one Node
per message. For every Node this counts its bytes by top-level field number, the node types
(field 3), dependency counts (fields 4 and 5: ctrl_deps, data_deps; packed or not) and attributes
(field 10, AttributeProto: field 1 = name). Prints JSON. Field numbers follow et_def.proto
(mlcommons/chakra); unknown fields are counted, not interpreted.
"""
import collections
import json
import sys

COMM_TYPES = {5: "COMM_SEND", 6: "COMM_RECV", 7: "COMM_COLL"}
TYPE_NAMES = {0: "INVALID", 1: "METADATA", 2: "MEM_LOAD", 3: "MEM_STORE", 4: "COMP", **COMM_TYPES}


def varint(buf, i):
    shift = value = 0
    while True:
        b = buf[i]
        i += 1
        value |= (b & 0x7F) << shift
        if b < 0x80:
            return value, i
        shift += 7


def fields(buf, start, end):
    """Yields (field number, wire type, value or (start, end) of a length-delimited payload)."""
    i = start
    while i < end:
        key, i = varint(buf, i)
        number, wire = key >> 3, key & 7
        if wire == 0:
            value, i = varint(buf, i)
            yield number, wire, value, i
        elif wire == 1:
            i += 8
            yield number, wire, None, i
        elif wire == 2:
            length, i = varint(buf, i)
            yield number, wire, (i, i + length), i + length
            i += length
        elif wire == 5:
            i += 4
            yield number, wire, None, i
        else:
            raise ValueError(f"wire type {wire} at byte {i}")


def count_packed(buf, span):
    n, i = 0, span[0]
    while i < span[1]:
        _, i = varint(buf, i)
        n += 1
    return n


def stats(path):
    buf = open(path, "rb").read()
    i = 0
    messages = []
    while i < len(buf):
        length, j = varint(buf, i)
        messages.append((j, j + length))
        i = j + length
    meta, nodes = messages[0], messages[1:]
    field_bytes = collections.Counter()
    types = collections.Counter()
    attr_names = collections.Counter()
    deps = collections.Counter()
    name_bytes = 0
    for start, end in nodes:
        prev = start
        for number, wire, value, after in fields(buf, start, end):
            field_bytes[number] += after - prev
            prev = after
            if number == 3 and wire == 0:
                types[TYPE_NAMES.get(value, str(value))] += 1
            elif number == 2 and wire == 2:
                name_bytes += value[1] - value[0]
            elif number in (4, 5):
                deps[number] += count_packed(buf, value) if wire == 2 else 1
            elif number == 10 and wire == 2:
                for n2, w2, v2, _ in fields(buf, *value):
                    if n2 == 1 and w2 == 2:
                        attr_names[buf[v2[0]:v2[1]].decode("utf-8", "replace")] += 1
    n = len(nodes)
    comm = sum(types[t] for t in COMM_TYPES.values())
    return {
        "file": path, "bytes": len(buf), "metadata_bytes": meta[1] - meta[0], "nodes": n,
        "bytes_per_node": round(len(buf) / n, 1) if n else None,
        "node_types": dict(types), "communication_nodes": comm,
        "ctrl_deps": deps[4], "data_deps": deps[5],
        "bytes_by_field": {str(k): v for k, v in sorted(field_bytes.items())},
        "name_bytes": name_bytes,
        "attributes_per_node": round(sum(attr_names.values()) / n, 2) if n else None,
        "attribute_names": dict(attr_names.most_common(40)),
    }


if __name__ == "__main__":
    print(json.dumps([stats(p) for p in sys.argv[1:]], indent=1))
