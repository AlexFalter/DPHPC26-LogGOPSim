#!/usr/bin/env python3
"""Bits that format version 4 gives each field against the empirical entropy of the field's values.

usage: entropy.py [TRACE_ID ...] [--config bench/configs/dsc.json] [--files NAME=LEGACY,V4[,GOAL]]
                  [--max-legacy-bytes N] [--build final] [--scratch DIR] [--out DIR]

Inputs as size_breakdown.py. For every trace and record field: the bits of the field per record, and
H0 = -sum p(v) log2 p(v) in bits, p(v) the share of all operations of the trace (all ranks together,
one distribution per trace) whose field holds v. The values are those stored: a calculation has no peer
or tag and stores the value of code 0, and an ANY wildcard is a value of its own. The rows
"(dependency index)" and "(root index)" do the same for the node indices of the dependency appendix and
of the root list, per index; their bits are the average width over all indices of the trace.

H0 is the mean number of bits per value of the best code that codes each value of the field
independently of all others with one fixed distribution for the whole trace, not counting the cost of
describing that distribution. It is NOT a lower limit for compressors that use repetition, context,
several fields together or a distribution per rank; on traces they often go far below the sum of H0.
The sum over fields also ignores how the fields depend on each other.

Every value decoded from the version-4 file is compared with the legacy file (peer and tag only for
sends and receives), and so is every dependency and root index; any difference stops the script. Custom
fields have nothing to be compared with. Writes entropy.csv and entropy.md into a new campaign
directory under --out. Needs numpy.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import size_breakdown as sb  # noqa: E402
from size_breakdown import bl  # noqa: E402

CHUNK = 1 << 20  # operations or indices decoded at a time
CALCULATION = 3  # OperationType::Calculation in src/format/FieldIdentity.hpp


class Histogram:
    """Counts of the distinct values seen; its memory follows their number, not the number of values."""

    def __init__(self):
        self.values, self.counts, self.pending, self.size = np.empty(0, np.uint64), np.empty(0, np.int64), [], 0

    def add(self, values):
        if not values.size:
            return
        part = np.unique(values, return_counts=True)
        self.pending.append(part)
        self.size += part[0].size
        if self.size > max(CHUNK, self.values.size):
            self.merge()

    def merge(self):
        values = np.concatenate([self.values] + [v for v, _ in self.pending])
        counts = np.concatenate([self.counts] + [c for _, c in self.pending])
        self.values, where = np.unique(values, return_inverse=True)
        self.counts = np.zeros(self.values.size, np.int64)
        np.add.at(self.counts, where, counts)
        self.pending, self.size = [], 0

    def entropy(self):
        """(H0 in bits per value, distinct values, values)"""
        self.merge()
        total = int(self.counts.sum())
        if not total:
            return 0.0, 0, 0
        p = self.counts / total
        return max(0.0, float(-(p * np.log2(p)).sum())), self.values.size, total


def extract(data, positions, width):
    """The unsigned integers of width bits at the bit positions of data, packed as src/format/BinaryIO.hpp
    does it: bit 0 is the lowest bit of byte 0. data is padded with at least 9 bytes."""
    if width == 0:
        return np.zeros(positions.size, np.uint64)
    first, shift = positions >> 3, (positions & 7).astype(np.uint64)
    low = np.zeros(positions.size, np.uint64)
    for i in range(min(8, (width + 14) // 8)):
        low |= data[first + i].astype(np.uint64) << np.uint64(8 * i)
    low >>= shift
    if width + 7 > 64:  # a ninth byte may hold the top bits
        high = data[first + 8].astype(np.uint64)
        low |= np.where(shift > 0, high << ((np.uint64(64) - shift) & np.uint64(63)), np.uint64(0))
    return low & np.uint64((1 << width) - 1)


def dictionaries(info, path):
    """Per field the dictionary's values as 64-bit patterns, or None for offset encoding."""
    header, pos, out = info["header"], 57, []
    for field in info["fields"]:
        name_bytes = int.from_bytes(header[pos + 28:pos + 32], "little") if header[pos] == 1 else 0
        pos += 33 + name_bytes
        if field["encoding"] == "dictionary":
            width, entries = header[pos], field["maximum_code"] + 1
            packed = np.frombuffer(header[pos + 1:pos + field["dictionary_bytes"]] + bytes(9), np.uint8)
            out.append(extract(packed, np.arange(entries, dtype=np.int64) * width, width)
                       + np.uint64(field["base"]))
        else:
            out.append(None)
        pos += field["dictionary_bytes"]
    if pos != len(header):
        raise SystemExit(f"{path}: field descriptors end at {pos}, not {len(header)}")
    return out


def decode(field, dictionary, codes, path):
    """(values as 64-bit patterns, which of them are ANY)."""
    wildcard = codes == np.uint64(field["maximum_code"] + 1) if field["wildcard"] else np.zeros(codes.size, bool)
    if np.any((codes > np.uint64(field["maximum_code"])) & ~wildcard):
        raise SystemExit(f"{path}: field {field['name']}: code over the maximum")
    if dictionary is None:
        return codes + np.uint64(field["base"]), wildcard
    return dictionary[np.where(wildcard, 0, codes).astype(np.int64)], wildcard


def analyse(name, legacy_path, v4_path):
    counts, nodes_at = sb.read_legacy(legacy_path)
    info = sb.read_version4(v4_path)
    if counts != info["ranks"]:
        raise SystemExit(f"{name}: the two files do not hold the same operations, dependencies and roots per rank")
    fields, tables = info["fields"], dictionaries(info, v4_path)
    record_bytes = info["record_bits"] // 8
    legacy = np.memmap(legacy_path, dtype=np.uint8, mode="r")
    ours = np.memmap(v4_path, dtype=np.uint8, mode="r")
    histograms = [Histogram() for _ in fields]
    indices = {"(dependency index)": Histogram(), "(root index)": Histogram()}
    index_bits = dict.fromkeys(indices, 0)
    buffer, buffered = [], 0

    def flush():
        """Codes of the buffered records of several ranks at once (many ranks have few operations)."""
        nonlocal buffered
        if not buffered:
            return
        data = np.concatenate([b for b, _ in buffer] + [np.zeros(9, np.uint8)])
        old = np.concatenate([o for _, o in buffer])
        start = np.arange(buffered, dtype=np.int64) * info["record_bits"]
        for field, table, histogram in zip(fields, tables, histograms):
            codes = extract(data, start + field["bit_offset"], field["bits"])
            histogram.add(codes)
            if field["name"] not in old.dtype.names:
                continue
            values, wildcard = decode(field, table, codes, v4_path)
            expected = old[field["name"]].astype(np.uint64)
            # Legacy stores ANY as all ones in the field's 32 bits.
            values = np.where(wildcard, np.uint64(0xFFFFFFFF), values)
            compared = np.ones(buffered, bool)
            if field["name"] in ("peer", "tag"):
                compared = old["type"] != CALCULATION
                values = values & np.uint64(0xFFFFFFFF)  # a signed -1 is 0xFFFFFFFF in legacy
            if field["name"] != "depcnt" and np.any(values[compared] != expected[compared]):
                raise SystemExit(f"{name}: field {field['name']} differs between the legacy and the v4 file")
            if field["name"] == "depcnt" and np.any(values != expected):
                raise SystemExit(f"{name}: dependency counts differ between the legacy and the v4 file")
        buffer.clear()
        buffered = 0

    offset = info["header_bytes"]
    for (n, e, r), width, first in zip(info["ranks"], info["index_bits"], nodes_at):
        records = legacy[first:first + 39 * n].view(sb.LEGACY_RECORD)
        for at in range(0, n, CHUNK):
            part = min(CHUNK, n - at)
            buffer.append((ours[offset + at * record_bytes:offset + (at + part) * record_bytes],
                           records[at:at + part]))
            buffered += part
            if buffered >= CHUNK:
                flush()
        offset += n * record_bytes
        old_indices = {"(dependency index)": (first + 39 * n, e), "(root index)": (first - 4 * r, r)}
        for label, (old_at, count) in old_indices.items():
            size = (count * width + 7) // 8
            data = np.concatenate([ours[offset:offset + size], np.zeros(9, np.uint8)])
            values = extract(data, np.arange(count, dtype=np.int64) * width, width)
            if np.any(values != legacy[old_at:old_at + 4 * count].view("<u4")):
                raise SystemExit(f"{name}: {label} differs between the legacy and the v4 file")
            indices[label].add(values)
            index_bits[label] += count * width
            offset += size
    flush()

    N = sum(r[0] for r in info["ranks"])
    rows = []

    def row(field, unit, bits, histogram):
        h0, distinct, values = histogram.entropy()
        rows.append({"trace": name, "field": field, "per": unit, "values": values, "distinct": distinct,
                     "bits": bits, "H0_bits": h0})

    for field, histogram in zip(fields, histograms):
        row(field["name"], "record", field["bits"], histogram)
    used = sum(f["bits"] for f in fields)
    h0_sum = sum(r["H0_bits"] for r in rows)
    for label, bits, h0 in (("(sum of fields)", used, h0_sum), ("(padding)", info["record_bits"] - used, 0.0),
                            ("(record)", info["record_bits"], h0_sum)):
        rows.append({"trace": name, "field": label, "per": "record", "values": N, "distinct": "", "bits": bits,
                     "H0_bits": h0})
    for label, histogram in indices.items():
        total = histogram.entropy()[2]
        row(label, "index", index_bits[label] / total if total else 0.0, histogram)
    return rows


def markdown(rows, excluded):
    lines = ["# Bits per field against the empirical entropy H0 (format version 4)\n",
             "Generated by bench/formats/entropy.py. H0: one distribution per field over the whole trace, each "
             "value coded independently; not a limit for compressors that use repetition.\n"]
    if excluded:
        lines += ["Left out: " + "; ".join(f"{n} ({why})" for n, why in excluded) + ".\n"]
    lines += ["| trace | field | per | values | distinct | bits | H0 bits |", "|---|---|---|---:|---:|---:|---:|"]
    for r in rows:
        distinct = f"{r['distinct']:,}" if r["distinct"] != "" else ""
        lines.append(f"| {r['trace']} | {r['field']} | {r['per']} | {r['values']:,} | {distinct} | "
                     f"{r['bits']:.4g} | {r['H0_bits']:.4f} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sb.add_input_arguments(ap)
    a = ap.parse_args()
    inputs, excluded = sb.select_inputs(a)
    rows = []
    for item in inputs:
        with sb.version4(item, a) as (path, origin):
            rows += analyse(item["name"], item["legacy"], path)
        record = next(r for r in reversed(rows) if r["field"] == "(record)")
        print(f"{item['name']}: record {record['bits']} bits, sum of H0 {record['H0_bits']:.3f}; every value "
              f"equals the legacy file ({origin})", flush=True)
    out = bl.new_campaign_dir(a.out or bl.results_dir(), "entropy")
    sb.write_csv(out / "entropy.csv", rows)
    (out / "entropy.md").write_text(markdown(rows, excluded))
    (out / "inputs.json").write_text(json.dumps({"argv": sys.argv, "excluded": excluded}, indent=2) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
