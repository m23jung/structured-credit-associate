"""Excess spread minus annualized net loss ('margin'), seasonality check. Observed history only.
margin_m = excess_spread_annualized - annualized_net_loss_rate; margin_t3 = trailing 3-month average.
Tables: (1) monthly margin for all deals over the last 12 distributions, (2) change from the Jun distribution to the Nov distribution (same span as period vs period-5) now and a year earlier, all deals,
(3) change over the same AGE span as the 2025-1 move (ages 17 -> 22), for every deal that has reached 22."""
from common import *

period = args()
dm, deals = load(period)
dm["margin"] = dm.excess_spread_annualized - dm.annualized_net_loss_rate
dm["margin_t3"] = dm.groupby("deal").margin.transform(lambda s: s.rolling(3).mean())
per = pd.Period(period, "M")
dm["ym_s"] = dm.ym.astype(str)
m = dm[dm.ym >= per - 11][["deal", "ym_s", "distribution_date", "months_seasoned", "excess_spread_annualized", "annualized_net_loss_rate", "margin", "margin_t3"]]
m = m.assign(portfolio=m.deal.isin(deals), distribution_date=m.distribution_date.dt.date)
save(m, period, "margin_monthly_last12.csv")

rows = []
for d, g in dm.groupby("deal"):
    g = g.set_index("ym")
    for tag, k in (("now", 0), ("year_earlier", 12)):
        a, b = per - 5 - k, per - k
        if a in g.index and b in g.index:
            rows.append(dict(deal=d, window=tag, start=str(a), end=str(b), age_start=int(g.loc[a, "months_seasoned"]), age_end=int(g.loc[b, "months_seasoned"]),
                             margin_start=g.loc[a, "margin"], margin_end=g.loc[b, "margin"], margin_change=g.loc[b, "margin"] - g.loc[a, "margin"],
                             margin_t3_start=g.loc[a, "margin_t3"], margin_t3_end=g.loc[b, "margin_t3"], margin_t3_change=g.loc[b, "margin_t3"] - g.loc[a, "margin_t3"],
                             portfolio=d in deals))
save(pd.DataFrame(rows), period, "margin_change_same_calendar_span.csv")

a0, a1 = 17, 22
r = []
for d, g in dm.groupby("deal"):
    g = g.set_index("months_seasoned")
    if a0 in g.index and a1 in g.index:
        r.append(dict(deal=d, age_start=a0, age_end=a1, margin_start=g.loc[a0, "margin"], margin_end=g.loc[a1, "margin"], margin_change=g.loc[a1, "margin"] - g.loc[a0, "margin"],
                      margin_t3_change=g.loc[a1, "margin_t3"] - g.loc[a0, "margin_t3"], end_date=str(g.loc[a1, "ym"]), portfolio=d in deals))
save(pd.DataFrame(r), period, "margin_change_same_age_span.csv")
