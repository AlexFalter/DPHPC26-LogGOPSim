#!/usr/bin/env python3
"""Writes a GOAL trace as MLCommons Chakra execution traces (one .et file per rank), to compare
sizes with GOAL text, the legacy binary and the self-describing format (supervisor note e).

usage: goal_to_chakra.py INPUT.goal OUTPUT_PREFIX [--names]

Output: OUTPUT_PREFIX.<rank>.et, each a GlobalMetadata message followed by one Node message per
operation, every message prefixed by its varint length (the framing of Chakra's protolib
encodeMessage). Protobuf wire format is written by hand (no protobuf dependency), following
schema/protobuf/et_def.proto of github.com/mlcommons/chakra (package ChakraProtoMsg, proto3):

  Node: id=1 uint64, name=2 string, type=3 NodeType, ctrl_deps=4 repeated uint64 (packed),
        data_deps=5 repeated uint64 (packed), duration_micros=7 uint64, attr=10 repeated AttributeProto
  AttributeProto: name=1 string, int32_val=7, int64_val=9 (one of a typed oneof)
  NodeType: COMP_NODE=4, COMM_SEND_NODE=5, COMM_RECV_NODE=6
  GlobalMetadata: version=1 string

Mapping (chosen to be as compact as Chakra allows, i.e. favourable to Chakra):
  send S to P tag T  -> COMM_SEND_NODE, attrs comm_dst=P (int32), comm_size=S (int64), comm_tag=T (int64)
  recv S from P tag T-> COMM_RECV_NODE, attrs comm_src=P, comm_size=S, comm_tag=T
  calc C             -> COMP_NODE, duration_micros=C (GOAL's time unit kept, no conversion loss)
  cpu N / nic N      -> attrs cpu / nic (int32), only when not 0
  a requires b       -> a.data_deps += id(b)    (b must finish before a starts)
  a irequires b      -> a.ctrl_deps += id(b)    (GOAL: b must have *started*; Chakra has no
                                                 start-to-start dependency, so this loses meaning)
  node ids: the operation's index in its rank (0, 1, ...); names omitted unless --names (label).
Chakra stores the attribute *names* in every node (self-describing per record), GOAL's
self-describing format describes the layout once in the header.
"""
import argparse
import re
import sys

COMP, SEND, RECV = 4, 5, 6


def varint(n: int) -> bytes:
    if n < 0:
        n += 1 << 64
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def key(field: int, wire: int) -> bytes:
    return varint(field << 3 | wire)


def length_delimited(field: int, payload: bytes) -> bytes:
    return key(field, 2) + varint(len(payload)) + payload


def attr(name: str, field: int, value: int) -> bytes:  # field 7 int32_val, 9 int64_val
    return length_delimited(10, length_delimited(1, name.encode()) + key(field, 0) + varint(value))


def node(index, kind, values, finish_deps, start_deps, label, names):
    out = bytearray()
    if index:
        out += key(1, 0) + varint(index)
    if names:
        out += length_delimited(2, label.encode())
    out += key(3, 0) + varint(kind)
    if start_deps:
        out += length_delimited(4, b"".join(varint(d) for d in start_deps))
    if finish_deps:
        out += length_delimited(5, b"".join(varint(d) for d in finish_deps))
    if kind == COMP:
        if values["size"]:
            out += key(7, 0) + varint(values["size"])
    else:
        out += attr("comm_dst" if kind == SEND else "comm_src", 7, values["peer"])
        out += attr("comm_size", 9, values["size"])
        out += attr("comm_tag", 9, values["tag"])
    for name in ("cpu", "nic"):
        if values.get(name):
            out += attr(name, 7, values[name])
    return bytes(out)


OP = re.compile(r"^\s*(\S+):\s*(send|recv|calc)\s+(\d+)b?\s*(.*)$")
DEP = re.compile(r"^\s*(\S+)\s+(requires|irequires)\s+(\S+)\s*$")
TOKEN = re.compile(r"[A-Za-z_]+|-?\d+")


def read_goal(path):
    """Yields (rank, operations, finish_deps, start_deps) per rank. An operation is (label, kind, values);
    the dependencies of operation i are the indices finish_deps[i] (requires) and start_deps[i] (irequires)."""
    rank = None
    ops, deps = [], []
    with open(path) as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("num_ranks"):
                continue
            if s.startswith("rank "):
                rank, ops, deps = int(s.split()[1]), [], []
                continue
            if s == "}":
                index = {label: i for i, (label, _, _) in enumerate(ops)}
                finish = [[] for _ in ops]
                start = [[] for _ in ops]
                for a_label, kind, b_label in deps:
                    (finish if kind == "requires" else start)[index[a_label]].append(index[b_label])
                yield rank, ops, finish, start
                continue
            m = OP.match(s)
            if m:
                label, verb, number, rest = m.groups()
                # GOAL's lexer needs no space between a number and the next keyword: ATLAHS writes
                # "cpu 3nic 0", so split into words and numbers instead of on whitespace.
                tokens = TOKEN.findall(rest)
                values = {"size": int(number), "peer": 0, "tag": 0, "cpu": 0, "nic": 0}
                for i in range(0, len(tokens) - 1, 2):
                    k, v = tokens[i], tokens[i + 1]
                    if k in ("to", "from"):
                        values["peer"] = int(v)
                    elif k in ("tag", "cpu", "nic"):
                        values[k] = int(v)
                ops.append((label, {"send": SEND, "recv": RECV, "calc": COMP}[verb], values))
                continue
            m = DEP.match(s)
            if m:
                deps.append((m.group(1), m.group(2), m.group(3)))
                continue
            raise SystemExit(f"cannot parse: {line!r}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("prefix")
    ap.add_argument("--names", action="store_true", help="store the GOAL label as the node name")
    a = ap.parse_args()
    metadata = length_delimited(1, b"0.0.4")
    total_bytes = total_nodes = ranks = 0
    for rank, ops, finish, start in read_goal(a.input):
        ranks += 1
        with open(f"{a.prefix}.{rank}.et", "wb") as out:
            out.write(varint(len(metadata)) + metadata)
            for i, (label, kind, values) in enumerate(ops):
                message = node(i, kind, values, finish[i], start[i], label, a.names)
                out.write(varint(len(message)) + message)
            total_bytes += out.tell()
        total_nodes += len(ops)
    print(f"{ranks} ranks, {total_nodes} nodes, {total_bytes} bytes ({total_bytes / max(1, total_nodes):.1f} B/node)",
          file=sys.stderr)


if __name__ == "__main__":
    main()
