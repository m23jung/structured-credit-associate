"""Last 6 vs prior 6 vs YoY trend table for the portfolio deals + monthly series."""
from common import *

period = args()
dm, deals = load(period)
rows = []
for d in deals:
    w = windows(dm[dm.deal == d])
    a = {k: agg(v) for k, v in w.items()}
    for k, v in a.items():
        rows.append(dict(deal=d, window=k, **v))
t = pd.DataFrame(rows)
# deltas: last6 minus prior6 and minus yoy
num = [c for c in t.columns if c not in ("deal", "window", "n_months", "first_dist", "last_dist")]
dl = []
for d, g in t.groupby("deal"):
    g = g.set_index("window")
    for ref in ("prior6", "yoy6"):
        if ref in g.index and "last6" in g.index:
            dl.append(dict(deal=d, window=f"last6_minus_{ref}", **(g.loc["last6", num].astype(float) - g.loc[ref, num].astype(float)).to_dict()))
t = pd.concat([t, pd.DataFrame(dl)], ignore_index=True)
save(t, period, "trend_6v6_by_deal.csv")

cols = ["deal", "distribution_date", "collection_period_end", "months_seasoned", "ym", "annualized_net_loss_rate", "annualized_gross_co_rate",
        "cnl_ratio", "cum_recovery_rate", "dq_31_plus_pct", "dq_60_plus_pct", "dq_91_plus_pct", "extension_rate", "stress", "cpr_proxy",
        "pool_factor", "excess_spread_annualized", "wa_apr"]
s = dm[dm.deal.isin(deals)][cols].rename(columns={"stress": "stress_60dq_plus_ext"})
s["ym"] = s.ym.astype(str)
save(s, period, "monthly_series_portfolio.csv")
