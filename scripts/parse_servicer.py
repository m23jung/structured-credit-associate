"""Parse every Exeter Monthly Servicer's Certificate (10-D Exhibit 99.1) into one tidy long table.

Usage:  python3 scripts/parse_servicer.py
Output: data/processed/servicer_long.csv
  One row per (deal, distribution date, line id, column). The line id is the report's own {n} number,
  so each value traces back to a line of the filing.
"""
import csv
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
LINE = re.compile(r"^\{(\d+)\}$")
SECTION = re.compile(r"^[IVX]+\.$")
FIELDS = ["deal", "distribution_date", "collection_period_end", "months_seasoned",
          "closing_date", "original_pool_balance", "section",
          "line_id", "label", "column", "raw", "value", "unit", "source"]


class Rows(HTMLParser):
    """Flatten every <tr> into a list of non-empty cell texts."""
    def __init__(self):
        super().__init__()
        self.rows, self.row, self.cell = [], None, None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if any(self.row):
                self.rows.append([c for c in self.row if c])
            self.row = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def to_number(raw):
    """'$1,234.50' -> (1234.5, '$'); '-$5.00' -> (-5.0, '$'); '12.00%' -> (0.12, '%'); '65,321' -> (65321, '#')."""
    s = raw.replace(",", "").replace(" ", "")
    neg = s.startswith("-") or (s.startswith("(") and s.endswith(")"))
    s = s.strip("-()")
    unit = "$" if s.startswith("$") else "%" if s.endswith("%") else "#"
    s = s.strip("$%")
    try:
        v = float(s)
    except ValueError:
        return "", "text"
    v = -v if neg else v
    return (v / 100 if unit == "%" else v), unit


def mmddyyyy_to_iso(s):
    m, d, y = s.split("/")
    return f"{y}-{m}-{d}"


def parse(path, deal):
    p = Rows()
    p.feed(path.read_text(encoding="utf-8", errors="replace"))
    meta, out, section, header = {}, [], "", []
    for r in p.rows:
        first = r[0]
        if first == "Distribution Date:":
            meta["distribution_date"] = mmddyyyy_to_iso(r[1])
        elif first == "Collection Period Ending:":
            meta["collection_period_end"] = mmddyyyy_to_iso(r[1])
        elif first == "Months Seasoned:":
            meta["months_seasoned"] = r[1]
        elif "Total" in r and r[-1].startswith("$") and not section:
            # header box: Total | units | cutoff date | closing date | original pool balance
            meta["closing_date"] = mmddyyyy_to_iso(r[-2])
            meta["original_pool_balance"] = to_number(r[-1])[0]
        elif SECTION.match(first):
            section, header = r[1].rstrip(":"), []
        elif m := LINE.match(first):
            # Layout A: {n} label... {n} values...   Layout B (sections III, V): {n} label values...
            j = next((i for i in range(1, len(r)) if r[i] == first), None)
            label, values = (" ".join(r[1:j]), r[j + 1:]) if j else (r[1], r[2:])
            label = re.sub(r"\{\d+\}$", "", label).strip()  # one report glues "{11}" onto the label
            if not values and j:
                values = [""]  # line printed with a blank value cell (seen in two 2022-1 reports); keep it as blank
            if len(values) == 1:
                cols = ["value"]
            elif len(header) >= len(values):
                cols = header[-len(values):]
            elif j is None and len(header) > 1:
                # some early reports carry unlabeled spreadsheet helper cells after the real columns
                n = len(header) - 1
                cols = header[1:] + [f"unlabeled_{k}" for k in range(1, len(values) - n + 1)]
            else:
                sys.exit(f"{path}: line {first} has {len(values)} values but header {header}")
            for col, raw in zip(cols, values):
                v, unit = to_number(raw) if raw else ("", "blank")
                out.append({"section": section, "line_id": int(m[1]), "label": label,
                            "column": col, "raw": raw, "value": v, "unit": unit})
        elif section and len(r) >= 3:
            header = r  # column header row(s); the last one before the data wins
    missing = set(FIELDS[1:4] + ["closing_date", "original_pool_balance"]) - set(meta)
    if missing:
        sys.exit(f"{path}: missing {missing}")
    src = str(path.relative_to(ROOT))
    return [{"deal": deal, **meta, **row, "source": src} for row in out]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, seen = [], {}
    for path in sorted(RAW.glob("EART_*/*_10-D_*/*exhibit991.htm")):
        deal = path.parts[-3].removeprefix("EART_")
        parsed = parse(path, deal)
        key = (deal, parsed[0]["distribution_date"])
        if key in seen:
            # duplicate filings for one distribution date: keep the later accession; stop if the numbers differ
            old = [(r["line_id"], r["column"], r["raw"]) for r in rows if (r["deal"], r["distribution_date"]) == key]
            new = [(r["line_id"], r["column"], r["raw"]) for r in parsed]
            if old != new:
                sys.exit(f"DUPLICATE {key} with DIFFERENT values: {seen[key]} vs {path.parent.name}; decide which is right")
            print(f"DUPLICATE {key}: {seen[key]} vs {path.parent.name} have identical values; keeping the later one")
            rows = [r for r in rows if (r["deal"], r["distribution_date"]) != key]
        seen[key] = path.parent.name
        rows += parsed
    with open(OUT / "servicer_long.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(seen)} reports, {len(rows)} values -> {OUT / 'servicer_long.csv'}")


if __name__ == "__main__":
    main()
