"""Cross-source validation: prospectus (424B5) vs monthly servicer reports (10-D). Exits non-zero on failure.

Usage:  .venv/bin/python scripts/validate.py
"""
import sys
from pathlib import Path

import pandas as pd

P = Path(__file__).resolve().parent.parent / "data" / "processed"
fails = []


def expect(name, bad):
    """bad = rows that violate the rule (DataFrame) or a count."""
    n = len(bad) if hasattr(bad, "__len__") else int(bad)
    print(f"  {'OK  ' if n == 0 else 'FAIL'} {name}" + (f": {n}" if n else ""))
    if n:
        fails.append(name)
        if hasattr(bad, "head"):
            print(bad.head(10).to_string())


deal = pd.read_csv(P / "deal_monthly.csv")
cls = pd.read_csv(P / "class_monthly.csv")
terms = pd.read_csv(P / "deal_terms.csv")
classes = pd.read_csv(P / "deal_classes.csv")
strats = pd.read_csv(P / "pool_strats.csv")
static = pd.read_csv(P / "static_pool.csv")

print("Coverage")
have_10d, have_424 = set(deal.deal), set(terms.deal)
print(f"  deals with 10-Ds: {len(have_10d)}, with prospectus: {len(have_424)}")
if have_10d - have_424:
    print(f"  WARN no prospectus parsed for: {sorted(have_10d - have_424)}")

print("Prospectus vs servicer reports")
pool = deal.groupby("deal").original_pool_balance.first().rename("pool_10d")
m = terms.set_index("deal").join(pool, how="inner")
expect("original pool balance matches", m[(m.original_pool_balance - m.pool_10d).abs() > 1])
first = cls.sort_values("distribution_date").groupby(["deal", "class"]).first().reset_index()
m = classes.merge(first[["deal", "class", "original_balance", "coupon"]], on=["deal", "class"], suffixes=("", "_10d"))
expect("every prospectus class found in 10-Ds", len(classes[classes.deal.isin(have_10d)]) - len(m))
expect("class initial balance matches", m[(m.initial_balance - m.original_balance).abs() > 1])
expect("class coupon matches", m[(m.coupon - m.coupon_10d).abs() > 1e-6])
spec = deal.groupby("deal").oc_target_pct_spec.agg(["min", "max"]).join(terms.set_index("deal").oc_target_pct, how="inner")
expect("OC target % in 10-D matches prospectus", spec[(spec["min"] != spec["max"]) | ((spec["min"] - spec.oc_target_pct).abs() > 1e-9)])

print("Prospectus internal")
pct = strats[strats.column.str.startswith("% of Aggregate Principal", na=False)
             & (strats.bucket != "Total") & ~strats.bucket.str.startswith("Weighted")]
sums = pct.groupby(["deal", "dimension"]).value.sum()
expect("pool composition distributions sum to 100%", sums[(sums < 0.995) | (sums > 1.005)])
w = static.pivot_table(index=["metric", "securitization", "months_seasoned"], columns="prospectus_deal", values="value")
expect("Annex A agrees across prospectuses", ((w.max(axis=1) - w.min(axis=1)) > 1e-9).sum())

print("Annex A static pool vs servicer reports (same deal, same months seasoned)")
a = static[static.is_latest & static.metric.isin(["cnl", "pool_factor"])]
a = a.pivot_table(index=["securitization", "months_seasoned"], columns="metric", values="value").reset_index()
b = deal[["deal", "months_seasoned", "cnl_ratio", "pool_factor"]].rename(columns={"deal": "securitization"})
m = a.merge(b, on=["securitization", "months_seasoned"])
print(f"  overlapping points: {len(m)} across {m.securitization.nunique()} deals")
expect("CNL matches (to 0.01%)", m[(m.cnl - m.cnl_ratio).abs() > 0.00005])
expect("pool factor matches (to 0.01%)", m[(m.pool_factor_x - m.pool_factor_y).abs() > 0.00006])

if fails:
    sys.exit(f"{len(fails)} validation failures")
print("All cross-source validations passed.")
