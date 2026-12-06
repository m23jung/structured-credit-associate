"""Parse the final prospectus (424B5) of each deal into tidy tables.

Usage:  .venv/bin/python scripts/parse_prospectus.py
Output (data/processed/):
  prospectus_tables_long.csv  every table cell, tagged with the nearest heading above its table (lossless)
  deal_terms.csv              one row per deal: structural terms + pool summary at cutoff
  deal_classes.csv            one row per deal x note class: size, coupon, accrual, final date, price, CUSIP
  pool_strats.csv             pool composition at cutoff (FICO, APR, LTV, state, term, ...), long format
  static_pool.csv             Annex A: prior EART deals' monthly CNL / gross loss / pool factor / ABS speed curves
  static_pool_deals.csv       Annex A: prior EART deals' characteristics at cutoff
"""
import csv
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
BLOCK = {"p", "div", "td", "th", "tr", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6"}


class Doc(HTMLParser):
    """Walk the document; collect tables (rows of cell texts) and the heading text just before each."""
    def __init__(self):
        super().__init__()
        self.tables, self.depth, self.text, self.recent = [], 0, [], []
        self.row = self.cell = None

    def flush_text(self):
        t = " ".join("".join(self.text).split())
        self.text = []
        if t and not re.fullmatch(r"[\d\s]+|\(\d+\)", t):  # skip page numbers / footnote markers
            self.recent = (self.recent + [t])[-5:]

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            if self.depth == 0:
                self.flush_text()
                self.tables.append({"heading": self.heading(), "context": " | ".join(self.recent), "rows": []})
            self.depth += 1
        elif self.depth and tag == "tr":
            self.row = []
        elif self.depth and tag in ("td", "th") and self.row is not None:
            self.cell = []
        elif not self.depth and tag in BLOCK:
            self.flush_text()

    def handle_endtag(self, tag):
        if tag == "table" and self.depth:
            self.depth -= 1
            if self.depth == 0:
                self.recent = []
        elif self.depth and tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif self.depth and tag == "tr" and self.row is not None:
            if any(self.row):
                self.tables[-1]["rows"].append(merge_symbols([c for c in self.row if c]))
            self.row = None
        elif not self.depth and tag in BLOCK:
            self.flush_text()

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)
        elif not self.depth:
            self.text.append(data)

    def heading(self):
        # nearest short text block above the table; long paragraphs are body text, not headings
        return next((t for t in reversed(self.recent) if len(t) < 200), "")


def merge_symbols(cells):
    """Some filings put '$' and '%' in their own cells: ['$', '1,802.83', '0.26', '%(2)'] -> ['$1,802.83', '0.26%(2)']."""
    out = []
    for c in cells:
        if out and re.fullmatch(r"%(\(\d\))?", c):
            out[-1] += c
        elif out and out[-1] == "$":
            out[-1] += c
        else:
            out.append(c)
    return out


def num(raw):
    """'$1,234' -> 1234.0; '12.5%' -> 0.125; '(1.0%)' -> -0.01; anything else -> None."""
    s = re.sub(r"\(\d\)$", "", raw.replace(",", "").replace("$", "").replace(" ", ""))  # drop footnote marker
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    pct = s.endswith("%")
    try:
        v = float(s.rstrip("%"))
    except ValueError:
        return None
    v = v / 100 if pct else v
    return -v if neg else v


def one(text, pattern, deal, name, cast=num):
    vals = {m if isinstance(m, str) else m[0] for m in re.findall(pattern, text)}
    if len(vals) != 1:
        sys.exit(f"{deal}: {name}: expected 1 distinct match for {pattern!r}, got {vals}")
    v = vals.pop()
    return cast(v) if cast else v


def iso(date_text):
    from datetime import datetime
    return datetime.strptime(date_text.replace(",", ""), "%B %d %Y").date().isoformat()


def deal_terms(deal, text):
    t = {"deal": deal}
    t["cutoff_date"] = iso(one(text, r"cutoff date, which is (\w+ \d+, \d{4})", deal, "cutoff", None))
    t["first_distribution_date"] = iso(one(text, r"beginning on (\w+ \d+, \d{4})\s*;", deal, "first dist", None))
    t["original_pool_balance"] = one(text, r"aggregate Principal Balance of (\$[\d,.]+)\s*;", deal, "pool")
    t["initial_oc_pct"] = one(text, r"initial amount of overcollateralization (?:with respect to the publicly offered notes and the Class E notes )?will be approximately ([\d.]+%)", deal, "init OC")
    t["oc_target_pct"] = one(text, r"Target Overcollateralization Amount (?:with respect to the publicly offered notes and the Class E Notes )?will equal the greater of \(i\) ([\d.]+%)", deal, "OC target")
    t["oc_floor_pct_of_cutoff_pool"] = one(text, r"Target Overcollateralization Amount (?:with respect to the publicly offered notes and the Class E Notes )?will equal the greater of \(i\) [\d.]+% of the Pool Balance as of the end of the related collection period and \(ii\) ([\d.]+%)", deal, "OC floor")
    t["reserve_initial"] = one(text, r"(?:At least |Approximately )?(\$[\d,]+) will be deposited into the reserve account", deal, "reserve $")
    t["reserve_pct_of_cutoff_pool"] = one(text, r"deposited into the reserve account on the closing date, which is (?:at least |approximately )([\d.]+%)", deal, "reserve %")
    t["clean_up_call_pct"] = one(text, r"declines to ([\d.]+%) or less of the Pool Balance as of the cutoff date", deal, "call")
    t["servicing_fee_pct"] = one(text, r"servicing fee, equal to ([\d.]+%)", deal, "servicing fee")
    t["wa_apr"] = one(text, r"weighted average annual percentage rate of approximately ([\d.]+%)", deal, "APR")
    t["wa_original_term_months"] = one(text, r"weighted average original term to maturity of approximately (\d+) months", deal, "orig term")
    t["wa_remaining_term_months"] = one(text, r"weighted average remaining term to maturity of approximately (\d+) months", deal, "rem term")
    t["wa_proprietary_score"] = one(text, r"weighted average proprietary credit score of (\d+)", deal, "prop score")
    t["wa_bureau_score"] = one(text, r"weighted average (?:non-zero )?credit bureau score (?:\(for automobile loan contracts for which a credit bureau score is available\) )?of (\d+)", deal, "bureau")
    t["wa_post_funding_score"] = one(text, r"weighted average post-funding score of (\d+)", deal, "post-funding")
    t["has_class_n"] = "Class N Notes" in text
    t["risk_retention"] = "eligible vertical interest" if "eligible vertical interest" in text else "other"
    return t


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    long_rows, terms, classes, strats, static, static_deals = [], [], [], [], [], []
    for path in sorted(RAW.glob("EART_*/*_424B5_*/*424b5.htm")):
        deal = path.parts[-3].removeprefix("EART_")
        src = str(path.relative_to(ROOT))
        html = path.read_text(encoding="utf-8", errors="replace")
        doc = Doc()
        doc.feed(html)
        text = " ".join(re.sub(r"<[^>]+>", " ", html).replace("&nbsp;", " ").replace("&#160;", " ").split())
        text = re.sub(r"&#8217;|&rsquo;", "'", text)
        text = re.sub(r"\$\s+(?=\d)", "$", text)  # some filings wrap the number in a <font> tag after the $
        text = re.sub(r"(?<=\d)\s+(?=[%;])", "", text)

        terms.append({**deal_terms(deal, text), "source": src})

        # cover table: Class X Notes | amount | rate | accrual | final date; then price table; then CUSIPs
        cls = {}
        for tb in doc.tables:
            for r in tb["rows"]:
                m = re.match(r"^(Class [A-EN](?:-\d)?) Notes", r[0])
                if not m:
                    continue
                c = cls.setdefault(m[1], {"deal": deal, "class": m[1]})
                if len(r) == 5 and r[1].startswith("$") and "initial_balance" not in c:
                    c.update(initial_balance=num(r[1]), coupon=num(r[2]), accrual=r[3], final_scheduled_date=iso(r[4]))
                elif len(r) == 4 and r[1].endswith("%") and "price_to_public" not in c:
                    c.update(price_to_public=num(r[1]), underwriting_discount=num(r[2]))
        # CUSIPs are a table in some filings and plain text in others, so read them from the text
        for c_name, cusip in re.findall(r"(Class [A-EN](?:-\d)?) Notes:\s*([0-9]{5}[0-9A-Z]{4})", text):
            cls[c_name]["cusip"] = cusip
        # keep only classes found on the cover table (drops stray "Class A Notes ..." text rows)
        classes += [{**c, "offered": "price_to_public" in c, "source": src}  # only offered classes have a public price
                    for c in cls.values() if "initial_balance" in c]

        for ti, tb in enumerate(doc.tables):
            h = tb["heading"]
            for ri, r in enumerate(tb["rows"]):
                for ci, cell in enumerate(r):
                    long_rows.append({"deal": deal, "table": ti, "heading": h, "row": ri, "col": ci,
                                      "raw": cell, "value": num(cell), "source": src})

            # pool composition tables
            if m := re.match(r"(?:Distribution|Composition) of the Automobile Loan Contracts(?: by)? ?(.*?)(?:\(\d\))? as of the Cutoff Date", h):
                dim = m[1].replace("®", "").strip() or "Composition"
                header = [re.sub(r"\(\d\)$", "", h) for h in tb["rows"][0]]  # drop footnote markers
                for r in tb["rows"][1:]:
                    if r[0].startswith("(") and r[0].endswith(")"):
                        continue  # footnote row
                    cols = header[-(len(r) - 1):] if len(header) >= len(r) - 1 else [f"col{k}" for k in range(1, len(r))]
                    for col, cell in zip(cols, r[1:]):
                        strats.append({"deal": deal, "dimension": dim, "bucket": r[0], "column": col,
                                       "raw": cell, "value": num(cell), "source": src})

            # Annex A: prior deal characteristics
            if h.startswith("Static Pool Information as of the Relevant Cutoff Date"):
                header = tb["rows"][0]
                for r in tb["rows"][1:]:
                    if r[0].startswith("EART"):
                        static_deals.append({"prospectus_deal": deal, "securitization": r[0].removeprefix("EART "),
                                             **{col: cell for col, cell in zip(header[1:], r[1:])}, "source": src})

            # Annex A: monthly curves. Header row "Months Seasoned | EART yyyy-n | ..."
            if m := re.match(r"(Monthly Cumulative Net Loss Rates|Monthly Cumulative Gross Loss Rates|Pool Factors|Prepayment \(ABS\) Speed) by Securitization.*?Through (\w+ \d+, \d{4})", h):
                metric = {"Monthly Cumulative Net Loss Rates": "cnl", "Monthly Cumulative Gross Loss Rates": "cumulative_gross_loss",
                          "Pool Factors": "pool_factor", "Prepayment (ABS) Speed": "abs_speed"}[m[1]]
                header = next((r for r in tb["rows"] if r[0] == "Months Seasoned"), None)
                if header is None:
                    sys.exit(f"{deal} table {ti}: no 'Months Seasoned' header under {h!r}")
                for r in tb["rows"]:
                    if re.fullmatch(r"\d+", r[0]):
                        for sec, cell in zip(header[1:], r[1:]):
                            static.append({"prospectus_deal": deal, "data_through": iso(m[2]), "metric": metric,
                                           "securitization": sec.removeprefix("EART "), "months_seasoned": int(r[0]),
                                           "value": num(cell), "source": src})

    # the same prior deal appears in several prospectuses; flag the most recent observation of each point
    latest = {}
    for r in static:
        k = (r["metric"], r["securitization"], r["months_seasoned"])
        latest[k] = max(latest.get(k, ""), r["data_through"])
    for r in static:
        r["is_latest"] = r["data_through"] == latest[(r["metric"], r["securitization"], r["months_seasoned"])]

    for name, rows in [("prospectus_tables_long", long_rows), ("deal_terms", terms), ("deal_classes", classes),
                       ("pool_strats", strats), ("static_pool", static), ("static_pool_deals", static_deals)]:
        if not rows:
            sys.exit(f"no rows for {name}")
        fields = list(dict.fromkeys(k for r in rows for k in r))
        with open(OUT / f"{name}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fields)
            w.writeheader()
            w.writerows(rows)
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
