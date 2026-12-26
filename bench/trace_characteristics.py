#!/usr/bin/env python3
"""What each benchmark trace stresses (supervisor note a): one row per trace of a campaign config.

usage: trace_characteristics.py --config bench/configs/dsc.json [--out bench/results/dsc/traces.md]
                                [--op-mix]

From the trace manifest and the two converters' --report-schema outputs (<id>.schema.txt from
main/master, <id>.dsc.schema.txt from feature/disk-scan-conversion, <id>.final.schema.txt from the final
build, format version 4): ranks, operations, dependency
entries per operation, rank skew (largest rank / mean rank), record bits (legacy 312, main's offset
encoding, the branch's auto encoding), the fields that dominate the record and the fields the branch
stores as dictionaries (with their number of distinct values). --op-mix also counts send/recv/calc
in the GOAL text (when kept), which takes a pass over every GOAL file.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
import benchlib as bl  # noqa: E402
import grid  # noqa: E402

FIELD = re.compile(r"^(\w+)\s+(\S+)\s+(yes|no)\s+(.+?)\s+(\d+)\s+(\d+)\s*$")


def parse_report(path: Path):
    if not path.exists():
        return None
    info = {"fields": {}}
    for line in path.read_text().splitlines():
        m = re.match(r"Ranks: (\d+); nodes: (\d+); dependency edges: (\d+)", line)
        if m:
            info["ranks"], info["nodes"], info["edges"] = map(int, m.groups())
        m = re.match(r"Node record: (\d+) bits", line)
        if m:
            info["record_bits"] = int(m.group(1))
        m = re.match(r"Largest rank: nodes=(\d+)", line)
        if m:
            info["largest_rank"] = int(m.group(1))
        # Versions 2 and 3 have one index width; version 4 has one per rank and prints the largest.
        m = re.match(r"Root/dependency node indices: (\d+) bits", line) or re.match(
            r"Root/dependency node indices: per rank, .*; (\d+) bits in the largest rank", line)
        if m:
            info["index_bits"] = int(m.group(1))
        m = FIELD.match(line)
        if m and m.group(1) != "Field":
            name, rng, wild, enc, bits, _ = m.groups()
            d = re.search(r"dictionary \((\d+) values\)", enc)
            info["fields"][name] = {"range": rng, "wildcard": wild == "yes", "bits": int(bits),
                                    "encoding": "dictionary" if d else ("renumber" if "renumber" in enc else "offset"),
                                    "distinct": int(d.group(1)) if d else None}
        if line.startswith("Input "):
            info["read"] = line.strip()
    return info


def op_mix(goal: Path):
    counts = {"send": 0, "recv": 0, "calc": 0}
    with open(goal, "rb") as f:
        for line in f:
            i = line.find(b":")
            if i > 0 and line.lstrip().startswith(b"l"):
                verb = line[i + 1:i + 7].strip()[:4]
                if verb in (b"send", b"recv", b"calc"):
                    counts[verb.decode()] += 1
    return counts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", type=Path, default=bl.BENCH / "results" / "dsc" / "traces.md")
    ap.add_argument("--op-mix", action="store_true")
    a = ap.parse_args()
    cfg = bl.load_config(a.config)
    tdir = bl.traces_dir()
    manifest = json.loads((tdir / "manifest.json").read_text())
    traces = grid.all_traces(cfg)
    rows, data = [], {}
    for tid in sorted(traces, key=lambda t: (t.startswith("atlahs"), traces[t]["records"])):
        e = manifest["traces"].get(tid)
        if not e or e.get("status") != "ok":
            continue
        main_r = parse_report(tdir / f"{tid}.schema.txt") or {}
        dsc_r = parse_report(tdir / f"{tid}.dsc.schema.txt") or {}
        final_r = parse_report(tdir / f"{tid}.final.schema.txt") or {}
        counts = main_r or final_r  # ranks, operations, ...: the same whichever converter counted them
        n = counts.get("nodes") or e["spec"]["records"]
        ranks = counts.get("ranks") or e["spec"]["ranks"]
        edges = counts.get("edges") or e.get("generation", {}).get("edges") or 0
        skew = counts.get("largest_rank", 0) / (n / ranks) if n else None
        fields = main_r.get("fields", {})
        top = sorted(fields.items(), key=lambda kv: -kv[1]["bits"])[:3]
        dicts = [f"{k}({v['distinct']})" for k, v in dsc_r.get("fields", {}).items() if v["encoding"] == "dictionary"]
        mix = None
        if a.op_mix and "goal" in e.get("files", {}):
            c = op_mix(tdir / e["files"]["goal"]["name"])
            total = sum(c.values()) or 1
            mix = f"{100 * c['send'] / total:.0f}/{100 * c['recv'] / total:.0f}/{100 * c['calc'] / total:.0f}"
        data[tid] = {"ranks": ranks, "ops": n, "edges_per_op": edges / n if n else None, "rank_skew": skew,
                     "largest_rank": counts.get("largest_rank"), "index_bits": main_r.get("index_bits"),
                     "bits_main": main_r.get("record_bits"), "bits_dsc": dsc_r.get("record_bits"),
                     "fields_main": fields, "fields_dsc": dsc_r.get("fields"), "op_mix_send_recv_calc": mix,
                     "experiments": traces[tid]["experiments"]}
        if final_r:
            data[tid].update(bits_final=final_r.get("record_bits"), fields_final=final_r.get("fields"),
                             index_bits_final_largest_rank=final_r.get("index_bits"))
        rows.append([tid.replace("-inferred", ""), f"{ranks:,}", f"{n:,}", f"{edges / n:.2f}" if n else "–",
                     f"{skew:.1f}" if skew else "–", str(main_r.get("index_bits", "–")),
                     f"{main_r.get('record_bits', '–')} → {dsc_r.get('record_bits', '–')}",
                     ", ".join(f"{k} {v['bits']}" for k, v in top), ", ".join(dicts) or "–", mix or "–"])
    hdr = ["trace", "ranks", "ops", "deps/op", "rank skew", "index bits", "record bits main → dsc",
           "widest fields (main, bits)", "dictionaries (dsc, distinct values)", "send/recv/calc %"]
    if any("bits_final" in d for d in data.values()):  # one more column, only for campaigns with the final build
        hdr += ["final (v4): record bits", "final (v4): widest fields (bits)",
                "final (v4): index bits (largest rank)"]
        for row, d in zip(rows, data.values()):
            top = sorted((d.get("fields_final") or {}).items(), key=lambda kv: -kv[1]["bits"])[:3]
            row += [str(d.get("bits_final", "–")), ", ".join(f"{k} {v['bits']}" for k, v in top) or "–",
                    str(d.get("index_bits_final_largest_rank", "–"))]
    lines = ["# Benchmark traces: what each one stresses\n",
             "Generated by bench/trace_characteristics.py from the converters' schema reports. rank skew = largest "
             "rank / mean rank (1 = balanced). – = no report of that converter. Legacy records are always 312 bits (39 bytes).\n",
             "| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out, data_file = bl.new_path(a.out), bl.new_path(a.out.with_suffix(".json"))
    a.out.write_text("\n".join(lines) + "\n")
    data_file.write_text(json.dumps(data, indent=2) + "\n")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
