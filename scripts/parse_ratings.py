"""Parse initial ratings from the ratings FWPs (data/raw/EART_<deal>/*_FWP_*/*ratingsfwp.htm).

Writes data/processed/ratings_at_issuance.csv: deal, class, agency, rating, conditional_note, source.
Ratings are conditions to issuance (initial ratings only; no post-issuance actions in the data).
Class E (144A) and Class N are not rated in the FWP and are absent.
A footnoted rating that depends on deal size is resolved against deal_classes.csv (sum of initial balances).
"""
import glob
import html
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/processed/ratings_at_issuance.csv"
ROW = re.compile(r"Class (A-1|A-2|A-3|B|C|D|E) Notes\s+(\S+(?: \(sf\))?|\(\d\))\s+(\S+)")


def text(path):
    t = re.sub(r"<[^>]+>", " ", open(path, encoding="utf-8", errors="ignore").read())
    return html.unescape(re.sub(r"\s+", " ", t)).replace("\xa0", " ")


def resolve_footnote(t, num, total_notes):
    # e.g. "(2) If the aggregate initial principal amount of the notes is $1,052,600,000, Baa1 (sf). If ... $1,355,650,000, Baa2 (sf)."
    m = re.search(rf"\({num}\) (If the aggregate.*?)(?= \(\d\) | A security rating)", t)
    note = m.group(1).strip() if m else ""
    for amt, rating in re.findall(r"is \$([\d,]+), (\S+ \(sf\))", note):
        if int(amt.replace(",", "")) == total_notes:
            return rating, note
    raise ValueError(f"cannot resolve footnote ({num}) for total {total_notes}: {note!r}")


def main():
    classes = pd.read_csv(ROOT / "data/processed/deal_classes.csv")
    rows = []
    for f in sorted(glob.glob(str(ROOT / "data/raw/EART_*/*_FWP_*/*ratingsfwp.htm"))):
        deal = re.search(r"EART_(\d{4}-\d)", f).group(1)
        t = text(f)
        block = t[t.find("listed below"): t.find("A security rating is not")]
        total = int(classes.loc[(classes.deal == deal) & (classes["class"] != "Class N"), "initial_balance"].sum())
        for cls, moodys, fitch in ROW.findall(block):
            for agency, r in (("Moody's", moodys), ("Fitch", fitch)):
                note = ""
                if re.fullmatch(r"\(\d\)", r):
                    r, note = resolve_footnote(t, r.strip("()"), total)
                rows.append(dict(deal=deal, **{"class": cls}, agency=agency, rating=r,
                                 conditional_note=note, source=str(Path(f).relative_to(ROOT))))
    df = pd.DataFrame(rows)
    assert not df.empty and df.groupby("deal").size().ge(12).all(), "expected A-1..D x 2 agencies per deal"
    df.to_csv(OUT, index=False)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(df)} rows, {df.deal.nunique()} deals)")


if __name__ == "__main__":
    main()
