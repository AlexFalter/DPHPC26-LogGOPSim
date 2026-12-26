"""Apply notes of METHOD_NOTES.md to a copy of the report. Never writes the report itself or an existing file.

A note's LaTeX blocks come in pairs: old text, new text. Every old text must occur exactly once in the report."""
import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE.parents[1] / "report" / "final-report"


def notes():
    text = (HERE / "METHOD_NOTES.md").read_text(encoding="utf-8")
    out = {}
    for part in re.split(r"^## (?=N\d\d:)", text, flags=re.M)[1:]:
        part = re.split(r"^## ", part, flags=re.M)[0]
        blocks = [b.rstrip("\n") for b in re.findall(r"^```latex\n(.*?)^```$", part, flags=re.M | re.S)]
        if len(blocks) % 2:
            sys.exit(f"{part[:3]}: odd number of LaTeX blocks")
        out[part[:3]] = list(zip(blocks[::2], blocks[1::2]))
    bib = re.search(r"^```bibtex\n(.*?)^```$", text, flags=re.M | re.S).group(1)
    return out, bib


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--notes", help="comma-separated, e.g. N01,N03 (default: all)")
    ap.add_argument("--out", type=Path, required=True, help="new .tex file; the bibliography goes next to it")
    a = ap.parse_args()
    all_notes, bib = notes()
    tex = (REPORT / "course_report.tex").read_text(encoding="utf-8")
    before = len(tex)
    for name in a.notes.split(",") if a.notes else all_notes:
        for old, new in all_notes[name]:
            if tex.count(old) != 1:
                sys.exit(f"{name}: old text found {tex.count(old)} times: {old[:80]}")
            tex = tex.replace(old, new)
        print(f"{name}: {len(all_notes[name])} replacement(s), "
              f"{sum(len(n) - len(o) for o, n in all_notes[name]):+d} characters")
    for path, content in ((a.out, tex),
                          (a.out.with_suffix(".bib"), (REPORT / "course_report.bib").read_text(encoding="utf-8") + "\n" + bib)):
        with open(path, "x", encoding="utf-8", newline="\n") as f:  # x: never overwrite
            f.write(content)
    print(f"total {len(tex) - before:+d} characters -> {a.out}")


if __name__ == "__main__":
    main()
