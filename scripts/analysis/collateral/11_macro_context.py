"""Macro context (PROXY): shelf-wide recoveries vs used-car CPI, DQ/loss vs unemployment, calendar time.
Recovery rate = pooled net_liquidation_proceeds / gross_chargeoffs (3-month rolling, all deals). Changes are year over year so
age-mix effects partly cancel; the test is small-sample and descriptive. Windows are by collection month."""
from common import *

period = args()
dm, deals = load(period)
dm["cm"] = pd.to_datetime(dm.collection_period_end).dt.to_period("M")
ext = lambda n: pd.read_csv(P("data/external", n + ".csv"), parse_dates=["date"]).assign(cm=lambda x: x.date.dt.to_period("M")).set_index("cm").value
cpi, ur = ext("CUSR0000SETA02"), ext("UNRATE")

g = dm.groupby("cm").agg(gross=("gross_chargeoffs", "sum"), nlp=("net_liquidation_proceeds", "sum"), nl=("net_losses", "sum"),
                         beg=("pool_beg", "sum"), n_deals=("deal", "nunique"))
r3 = g[["gross", "nlp", "nl", "beg"]].rolling(3).sum()
g["recovery_rate_3m"] = r3.nlp / r3.gross
g["net_loss_ann_3m"] = r3.nl / r3.beg * 12
g["recovery_yoy_chg"] = g.recovery_rate_3m - g.recovery_rate_3m.shift(12)
g["net_loss_yoy_chg"] = g.net_loss_ann_3m - g.net_loss_ann_3m.shift(12)
g["used_cpi"] = cpi.reindex(g.index)
g["used_cpi_yoy"] = g.used_cpi / cpi.shift(12).reindex(g.index) - 1
g["used_cpi_yoy_lag3"] = g.used_cpi_yoy.shift(3)  # cars sold ~3 months after charge-off
g["unrate"] = ur.reindex(g.index)
g["unrate_yoy_chg"] = g.unrate - ur.shift(12).reindex(g.index)
a = pd.read_csv(P("findings", period, "collateral", "tables", "age_adjusted_common_shock.csv"))
a = a[a.metric == "dq_60_plus_pct"].copy()
a["cm"] = pd.PeriodIndex(a.ym, freq="M") - 1  # distribution month ym reports prior-month collections
g["dq60_raw_yoy_median"] = a.set_index("cm").raw_median_yoy.reindex(g.index)
g["dq60_calendar_effect_yoy"] = a.set_index("cm").calendar_shock_yoy.reindex(g.index)
g["dq60_n_deals"] = a.set_index("cm").n_deals.reindex(g.index)
g = g.reset_index().rename(columns={"cm": "collection_month"})
g["collection_month"] = g.collection_month.astype(str)
save(g, period, "macro_monthly.csv")

last = pd.to_datetime(dm.collection_period_end).max().to_period("M")
h = g.set_index(pd.PeriodIndex(g.collection_month, freq="M"))
pairs = [("recovery_yoy_chg", "used_cpi_yoy", "recovery change vs used-car CPI YoY, same month"),
         ("recovery_yoy_chg", "used_cpi_yoy_lag3", "recovery change vs used-car CPI YoY, 3 months earlier"),
         ("net_loss_yoy_chg", "unrate_yoy_chg", "net loss rate change vs unemployment change"),
         ("dq60_raw_yoy_median", "unrate_yoy_chg", "60+ DQ YoY (median, raw) vs unemployment change"),
         ("dq60_calendar_effect_yoy", "unrate_yoy_chg", "60+ DQ calendar effect (age removed) vs unemployment change")]
out = []
for win, n in (("last12", 12), ("full_overlap", None)):
    sub = h[h.index <= last]
    sub = sub.tail(n) if n else sub[sub.n_deals >= 5]  # full: months with >= 5 deals
    for y, x, lab in pairs:
        d = sub[[y, x]].dropna()
        out.append(dict(window=win, relation=lab, y=y, x=x, n=len(d), first=str(d.index.min()) if len(d) else "", last=str(d.index.max()) if len(d) else "",
                        pearson_r=d[y].corr(d[x]) if len(d) > 3 else np.nan, spearman_r=d[y].rank().corr(d[x].rank()) if len(d) > 3 else np.nan,
                        nature="proxy"))
# last 6 months: descriptive start/end only
s6 = h[h.index <= last].tail(6)
for c in ["recovery_rate_3m", "recovery_yoy_chg", "used_cpi", "used_cpi_yoy", "net_loss_ann_3m", "unrate", "unrate_yoy_chg", "dq60_calendar_effect_yoy"]:
    out.append(dict(window="last6_descriptive", relation=c, y=c, x="", n=int(s6[c].notna().sum()), first=str(s6.index.min()), last=str(s6.index.max()),
                    pearson_r=np.nan, spearman_r=np.nan, start_value=s6[c].dropna().iloc[0] if s6[c].notna().any() else np.nan,
                    end_value=s6[c].dropna().iloc[-1] if s6[c].notna().any() else np.nan, nature="proxy"))
save(pd.DataFrame(out), period, "macro_relations.csv")
