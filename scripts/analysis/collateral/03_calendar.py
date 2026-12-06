"""Calendar view: all EART deals over the same calendar months; common shock vs deal-specific.
Common shock = cross-deal median of each deal's month-over-month change (deals aged >= 6m), seasonal index = median of that by calendar month-of-year.
Deal-specific = deal's change minus the common median. YoY change is the seasonality-neutral comparison."""
from common import *

period = args()
dm, deals = load(period)
dm = dm[dm.months_seasoned >= 6].copy()
m = ["dq_60_plus_pct", "extension_rate", "stress", "annualized_net_loss_rate", "cpr_proxy"]
dm["ym"] = dm.ym.astype(str)
for c in m:
    dm[c + "_mom"] = dm.groupby("deal")[c].diff()
    dm[c + "_yoy"] = dm.groupby("deal")[c].diff(12)
dm["portfolio"] = dm.deal.isin(deals)
cal = dm[["deal", "portfolio", "ym", "months_seasoned"] + m + [c + s for c in m for s in ("_mom", "_yoy")]]
save(cal, period, "calendar_all_deals.csv")

dm["cal_month"] = pd.to_datetime(dm.ym).dt.month
g = dm.groupby("ym")
cs = g[[c + "_mom" for c in m]].median().add_suffix("_median").join(g.deal.count().rename("n_deals")).reset_index()
cs["cal_month"] = pd.to_datetime(cs.ym).dt.month
cs = cs.merge(g[[c + "_yoy" for c in m]].median().add_suffix("_median").reset_index(), on="ym")
save(cs, period, "common_shock.csv")

seas = dm.groupby("cal_month")[[c + "_mom" for c in m]].median().add_suffix("_median").join(dm.groupby("cal_month").size().rename("n_obs")).reset_index()
save(seas, period, "seasonality_index.csv")

dm = dm.merge(cs[["ym"] + [c + "_mom_median" for c in m]].rename(columns={c + "_mom_median": c + "_common" for c in m}), on="ym")
for c in m:
    dm[c + "_idio"] = dm[c + "_mom"] - dm[c + "_common"]
last6 = sorted(dm.ym.unique())[-6:]
ds = dm[dm.portfolio & dm.ym.isin(last6)][["deal", "ym"] + [c + s for c in m for s in ("_mom", "_common", "_idio")]]
save(ds, period, "deal_specific_vs_common_last6.csv")
