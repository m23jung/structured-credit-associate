"""Explain-page tables: compact 'why the deals differ' (deals x drivers at the same age) and the 12-month margin view for portfolio deals.
Reads this role's saved tables (05, 04, 10 must have run)."""
from common import *

period = args()
T = lambda n: pd.read_csv(P("findings", period, "collateral", "tables", n))
c = T("deal_compare_same_age.csv")
lab = {"cnl_ratio": "CNL", "cum_gross_ratio": "Cumulative gross loss", "cum_recovery_rate": "Cumulative recovery rate",
       "annualized_net_loss_rate": "Annualized net loss", "dq_60_plus_pct": "60+ day DQ", "extension_rate": "Extension rate",
       "stress": "60+ DQ plus extended (stress)", "cpr_proxy": "Prepayment speed (CPR, estimate)", "excess_spread_annualized": "Excess spread (approx.)",
       "cutoff_proprietary_score": "Proprietary score at cutoff", "cutoff_bureau_score": "Bureau score at cutoff", "cutoff_wa_apr": "WA APR at cutoff",
       "cutoff_new_pct": "New vehicles at cutoff", "cutoff_term_73plus_pct": "Term 73+ months at cutoff", "cutoff_bureau_lt540_pct": "Bureau score < 540 at cutoff",
       "cutoff_wa_ltv": "WA LTV at cutoff"}
order = list(lab)
c = c[c.metric.isin(order)]
w = c.pivot(index="metric", columns="deal", values="value").reindex(order)
w.insert(0, "driver", [lab[m] for m in w.index])
w.insert(1, "group", ["Outcome"] * 9 + ["Pool at cutoff"] * 7)
w["nature"] = ["estimate" if m in ("cpr_proxy", "excess_spread_annualized") else "proxy" if m == "stress" else "reported" for m in w.index]
w["months_seasoned"] = c.months_seasoned.iloc[0]
w["unit"] = ["int" if "score" in m else "pct" for m in w.index]  # all other rows are fractions
w = w.reset_index().rename(columns={"metric": "metric_key"})
save(w, period, "why_deals_differ_full.csv")
story = ["cnl_ratio", "cum_gross_ratio", "cum_recovery_rate", "cutoff_proprietary_score", "cutoff_new_pct", "cutoff_term_73plus_pct"]
save(w[w.metric_key.isin(story)], period, "why_deals_differ_table.csv")
pg = T("pair_gap_attribution.csv")
held = pg[(pg.basis == "same_age") & pg.pair.isin(["2024-1 vs 2025-1", "2024-5 vs 2025-1"])]
save(held, period, "pair_gap_held.csv")

m = T("margin_monthly_last12.csv")
save(m[m.portfolio.astype(str) == "True"], period, "margin_portfolio_last12.csv")

g = c.pivot(index="deal", columns="metric", values="value")[["cum_gross_ratio", "cnl_ratio", "cum_recovery_rate"]].reset_index()
g["months_seasoned"] = c.months_seasoned.iloc[0]
save(g, period, "why_deals_differ_chart.csv")
