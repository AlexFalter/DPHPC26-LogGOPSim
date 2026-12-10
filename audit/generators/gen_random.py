#!/usr/bin/env python3
"""Random GOAL traces for differential testing of the converters and the simulator.

Every trace is valid GOAL. Messages are generated in pairs (a send and a matching receive), so
most traces complete; wildcards may make some of them leave messages behind, which is fine: the
test compares the versions with each other, not with an expected result.

Syntax is varied on purpose (blank runs, tabs, "8 b", unlabeled operations, comment lines,
comments after braces, CRLF, labels that shadow keywords, long labels), since Mischa's scan is a
second parser that must agree with the re2c one.
"""
import random
import sys


def make(seed, out_dir):
    rng = random.Random(seed)
    ranks = rng.randint(2, 10)
    use_cpus = rng.random() < 0.4
    use_nics = rng.random() < 0.3
    custom = rng.random() < 0.3
    long_labels = rng.random() < 0.2
    crlf = rng.random() < 0.15
    wild = rng.random() < 0.3

    def ws():
        return rng.choice([" ", " ", " ", "  ", "\t", " \t "])

    def size():
        r = rng.random()
        if r < 0.15:
            return rng.randint(1, 8)
        if r < 0.75:
            return 2 ** rng.randint(0, 16)
        if r < 0.9:
            return rng.randint(65536, 300000)  # rendezvous
        return rng.choice([65535, 65536, 1])  # protocol boundary

    def extra(is_calc):
        parts = []
        if use_cpus and rng.random() < 0.7:
            parts.append(("cpu", str(rng.randint(0, 2))))
        if use_nics and rng.random() < 0.7:
            parts.append(("nic", str(rng.randint(0, 1))))
        if custom:
            parts.append(("gpu_id", str(rng.choice([0, 1, 7, 2**64 - 1, 2**40]))))
            parts.append(("priority", str(rng.choice([-2**63, -5, 0, 3, 2**63 - 1]))))
        rng.shuffle(parts)
        return parts

    # Per rank: list of (label, text) operations, and dependencies
    ops = {r: [] for r in range(ranks)}
    counter = {r: 0 for r in range(ranks)}
    used = {r: set() for r in range(ranks)}

    def label(r):
        counter[r] += 1
        n = counter[r]
        if long_labels and rng.random() < 0.3:
            return f"operation_with_a_long_name_{n}"  # > 21 characters
        keywords = ["requires", "irequires", "to", "from", "tag", "cpu", "nic", "b", "num", "sendx", "calc_"]
        if rng.random() < 0.08:
            word = rng.choice(keywords)
            if word not in used[r]:
                used[r].add(word)
                return word  # a label that looks like a keyword
            return f"{word}{n}"
        return f"l{n}"

    messages = rng.randint(ranks, ranks * 15)
    for _ in range(messages):
        src, dst = rng.randrange(ranks), rng.randrange(ranks)
        s = size()
        tag = rng.choice([0, 1, 2, 3, 42, 65535, 4000000000]) if rng.random() < 0.8 else rng.randint(0, 100)
        rs = s if rng.random() < 0.9 else s + rng.randint(0, 100000)
        rsrc = "-1" if wild and rng.random() < 0.15 else str(src)
        rtag = "-1" if wild and rng.random() < 0.15 else str(tag)
        ops[src].append(("send", s, dst, str(tag)))
        ops[dst].append(("recv", rs, rsrc, rtag))
    for r in range(ranks):
        for _ in range(rng.randint(0, 20)):
            ops[r].append(("calc", rng.choice([0, 1, 100, 5000, 2**20, rng.randint(0, 10**7)]), None, None))
        rng.shuffle(ops[r])

    lines = [f"num_ranks{ws()}{ranks}"]
    if rng.random() < 0.3:
        lines.insert(0, "// generated trace " + str(seed))
    for r in range(ranks):
        head = f"rank{ws()}{r}{ws() if rng.random() < 0.5 else ''}{{"
        if rng.random() < 0.2:
            head += " // rank " + str(r)
        lines.append(head)
        labels = []
        for kind, s, peer, tag in ops[r]:
            lab = label(r) if rng.random() < 0.9 else None
            attrs = extra(kind == "calc")
            if kind != "calc":
                b = rng.choice(["b", " b"])
                word = "to" if kind == "send" else "from"
                text = f"{kind}{ws()}{s}{b}{ws()}{word}{ws()}{peer}"
                if tag != "0" or rng.random() < 0.5:
                    attrs.append(("tag", tag))
                    rng.shuffle(attrs)
            else:
                text = f"calc{ws()}{s}"
            for name, value in attrs:
                text += f"{ws()}{name}{ws()}{value}"
            if rng.random() < 0.1:
                text += rng.choice([" ", "\t"])  # trailing blanks
            lines.append((f"{lab}:{ws() if rng.random() < 0.8 else ''}" if lab else "") + text)
            if rng.random() < 0.05:
                lines.append("// a comment line")
            if rng.random() < 0.05:
                lines.append("")
            # dependencies on earlier labelled operations of this rank (a DAG)
            if lab:
                for _ in range(rng.choice([0, 0, 1, 1, 2, 3])):
                    if labels:
                        pre = rng.choice(labels)
                        dep = "irequires" if rng.random() < 0.2 else "requires"
                        lines.append(f"{lab}{ws()}{dep}{ws()}{pre}")
                labels.append(lab)
        lines.append("}" + (" // end" if rng.random() < 0.2 else ""))
        if rng.random() < 0.2:
            lines.append("")
    eol = "\r\n" if crlf else "\n"
    text = eol.join(lines) + (eol if rng.random() < 0.9 else "")
    name = f"rand_{seed:03d}"
    with open(f"{out_dir}/{name}.goal", "w", newline="") as f:
        f.write(text)
    return name, custom


if __name__ == "__main__":
    out = sys.argv[1]
    count = int(sys.argv[2])
    for seed in range(count):
        name, custom = make(seed, out)
        if custom:
            open(f"{out}/{name}.custom", "w").close()  # marker: needs the custom field config
