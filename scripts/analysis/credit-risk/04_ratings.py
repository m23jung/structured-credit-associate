"""Ratings at issuance for held classes + CE built-up vs closing + judgement benchmark multiples by rating."""
import pandas as pd
from _common import setup, load, positions, save

period, out = setup()
pos = positions(); r = load("ratings_at_issuance.csv"); dc = load("deal_classes.csv").set_index(["deal", "class"])
ce = pd.read_csv(out / "ce_history.csv")
# JUDGEMENT: typical loss-coverage multiples (CE / expected CNL) by rating bucket in subprime auto ABS.
BENCH = {"AAA": 4.0, "AA": 3.0, "A": 2.25, "BBB": 1.5, "BB": 1.0}
def bucket(x):
    x = x.replace("(sf)", "").replace("sf", "").strip().upper()
    if x.startswith("AAA"): return "AAA"
    if x.startswith("AA"): return "AA"
    if x.startswith("BAA") or x.startswith("BBB"): return "BBB"
    if x.startswith("A"): return "A"
    return None
rows = []
for _, p in pos[pos["class"].str.startswith("Class")].iterrows():
    k = p["class"].replace("Class ", "")
    rr = r[(r.deal == p.deal) & (r["class"] == k)]
    mo = rr[rr.agency == "Moody's"]; fi = rr[rr.agency == "Fitch"]
    c = ce[(ce.deal == p.deal) & (ce["class"] == p["class"])].sort_values("distribution_date")
    repaid = c.iloc[-1].end_balance == 0
    b = bucket(fi.rating.iloc[0]) if len(fi) else None
    rows.append(dict(
        position=p.position, deal=p.deal, cls=p["class"],
        offered_publicly=bool(dc.loc[(p.deal, p["class"]), "offered"]),  # source: deal_classes.csv offered (E is a private 144A placement)
        moodys=mo.rating.iloc[0] if len(mo) else "no rating in data (144A, not offered)",
        fitch=fi.rating.iloc[0] if len(fi) else "no rating in data (144A, not offered)",
        moodys_conditional_note=mo.conditional_note.iloc[0] if len(mo) else None,
        ce_closing=c.iloc[0].credit_enhancement,
        ce_now=None if repaid else c.iloc[-1].credit_enhancement,
        ce_build_x_closing=None if repaid else c.iloc[-1].credit_enhancement / c.iloc[0].credit_enhancement,
        repaid=repaid, fitch_bucket=b,
        judgement_typical_multiple=BENCH.get(b),
        post_issuance_actions="not in data (no rating-action source)", nature=("inference (no rating row; offered = False)" if not len(fi) else "reported") + "; typical multiple = judgement"))
save(pd.DataFrame(rows), out, "ratings_at_issuance.csv")
