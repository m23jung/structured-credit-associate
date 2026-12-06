"""Provenance check: every number in a markdown file must appear in a file its [src: ...] tag points to.

Usage: .venv/bin/python scripts/check_provenance.py FILE.md [FILE.md ...]
For each tag, the numbers checked are those written since the previous tag in the same paragraph (or the
table rows above a table-level tag). A number resolves if some cell in a tagged CSV, shown at the number's
written precision as a fraction x100, $m, or raw value, equals it (sign ignored). Short tags ("01_x.py → t.csv")
resolve against findings/<period>/<role>/tables of the memo's folder. data/processed tags (`file.csv: col`) work too.
Exit code 1 if anything is unresolved. Heuristic: deal ids, dates, class names and list markers are skipped.
"""
import re
import sys
from functools import lru_cache
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAG = re.compile(r"\[src:([^\]]+)\]")
NUM = re.compile(r"(?<![\w.-])[-+−]?\$?\d[\d,]*(?:\.\d+)?(?:%|x|m|bn|k| points| pts| months|st|nd|rd|th)?(?![\w-])")
SKIP = re.compile(r"\b(?:19|20)\d\d-\d\d?(?:-\d\d)?\b|\b(?:19|20)\d\d\b|[A-E]-?\d\b|\b\d\d?\+|\b[A-Z][a-z]{2}-\d\d\b|(?<![$\d.])\+?\d{1,2}[mM]\b|\b(?:[Ff]inding|[Ss]lide|[Ss]ection|[Ss]tep|#)s? ?\d+")


def tag_files(tag, md):
    """Return CSV paths named in a tag (everything after the arrow, or a bare csv path)."""
    out = []
    for part in re.split(r"[;]", tag):
        target = part.split("→")[-1].split("->")[-1]
        for name in re.findall(r"[\w./-]+\.csv", target):
            for cand in (ROOT / name, md.parent / name, md.parent / "tables" / name):
                if cand.exists():
                    out.append(cand)
                    break
            else:
                out.append(Path("MISSING:" + name))
    return out


@lru_cache(maxsize=None)
def values(path):
    df = pd.read_csv(path)
    vals = {float(len(df))}  # row counts ("25 deals")
    cells = df.stack()
    nums = list(pd.to_numeric(cells, errors="coerce").dropna())
    for t in cells[pd.to_numeric(cells, errors="coerce").isna()].map(str):  # numbers inside text cells ("1.25x")
        nums += [float(x) for x in re.findall(r"\d+(?:\.\d+)?", t)]
    for v in nums:
        a = abs(float(v))
        for x in (a, a * 100, a / 1e6, a / 1e3, a / 1e9):
            x += 1e-9  # half-up rounding (0.0325 -> 3.3)
            for nd in (0, 1, 2, 3):
                vals.add(round(x, nd))
    return vals


def parse(tok):
    t = tok.replace("−", "-").replace("$", "").replace(",", "")
    num = re.match(r"[-+]?\d+(?:\.\d+)?", t).group()
    return abs(float(num)), len(num.split(".")[1]) if "." in num else 0


def check(md):
    text = md.read_text()
    bad, n_ok = [], 0
    # A tag covers the lines since the previous tag in the same blank-line block (so a tag line under a
    # table or a bullet list covers all of it). Headings are not checked.
    blocks = []
    for b in re.split(r"\n\s*\n", text):
        group = []
        lines = b.split("\n")
        for i, line in enumerate(lines):
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if line.lstrip().startswith("#") or re.fullmatch(r"\s*\|[-|: ]+\|\s*", nxt):
                continue  # headings and table header rows are labels, not figures
            group.append(line)
            if TAG.search(line):
                blocks.append("\n".join(group))
                group = []
        blocks.append("\n".join(group))
    for para in blocks:
        pos = 0
        for m in TAG.finditer(para):
            chunk = SKIP.sub(" ", para[pos:m.start()])
            chunk = re.sub(r"^\s*(?:\d+\.|[-*|#]+)\s", " ", chunk, flags=re.M)  # list markers
            files = tag_files(m.group(1), md)
            missing = [f for f in files if str(f).startswith("MISSING")]
            if missing or not files:
                bad.append((m.group(0), "tag file missing", [str(f) for f in missing]))
            pool = set().union(*(values(f) for f in files if f.exists())) if files else set()
            for tok in NUM.findall(chunk):
                v, nd = parse(tok)
                if v in pool or round(v, nd) in pool:
                    n_ok += 1
                else:
                    bad.append((tok.strip(), "not found in", [f.name for f in files]))
            pos = m.end()
        tail = SKIP.sub(" ", para[pos:])
        tail = re.sub(r"^\s*(?:\d+\.|[-*|#]+)\s", " ", tail, flags=re.M)
        if pos and NUM.search(tail):
            for tok in NUM.findall(tail):
                bad.append((tok.strip(), "after last tag (untagged)", []))
    return n_ok, bad


def main():
    failed = False
    for f in sys.argv[1:]:
        n_ok, bad = check(Path(f).resolve())
        print(f"{f}: {n_ok} numbers resolved, {len(bad)} unresolved")
        for b in bad:
            print("   ", *b)
        failed |= bool(bad)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
