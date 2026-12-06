"""Seasoning-adjusted common shock and excess-spread margin.
Panel (all EART deal-months, age>=3): metric = f(age dummies) + c(calendar month dummies) + e, OLS. c_t is the common calendar shock net of age
(identified because deals of different ages overlap in time). Age-adjusted YoY shock = c_t - c_{t-12}. Age effect over 12 months = mean over deals of f(a)-f(a-12).
Raw median YoY change is decomposed accordingly. Proxy: vintage differences sit in the residual; collinear age/calendar within a deal is only identified cross-sectionally."""
from common import *

period = args()
dm, deals = load(period)
d = dm[dm.months_seasoned >= 3].copy()
d["ym"] = d.ym.astype(str)
mets = ["dq_60_plus_pct", "extension_rate", "stress", "annualized_net_loss_rate"]
cal = sorted(d.ym.unique()); ages = sorted(d.months_seasoned.unique())
A = pd.get_dummies(d.months_seasoned.astype(int)).reindex(columns=[int(a) for a in ages], fill_value=0).astype(float)
C = pd.get_dummies(d.ym).reindex(columns=cal, fill_value=0).astype(float).iloc[:, 1:]  # first month = reference
X = np.hstack([A.values, C.values])
rows, devs = [], []
for m in mets:
    b, *_ = np.linalg.lstsq(X, d[m].values, rcond=None)
    f = pd.Series(b[:len(ages)], index=[int(a) for a in ages]); c = pd.Series(np.r_[0, b[len(ages):]], index=cal)
    d[m + "_resid"] = d[m].values - X @ b
    # level shift of calendar effect vs 12 months earlier
    for i, t in enumerate(cal):
        t0 = str(pd.Period(t, "M") - 12)
        if t0 not in c.index: continue
        sub = d[(d.ym == t)]
        yo = d[(d.ym == t0)].set_index("deal")[m]
        j = sub.set_index("deal")[m].to_frame("now").join(yo.rename("then"), how="inner")
        j = j.join(sub.set_index("deal").months_seasoned.rename("age"))
        j["age_effect"] = [f.get(int(a), np.nan) - f.get(int(a) - 12, np.nan) for a in j.age]
        rows.append(dict(ym=t, metric=m, n_deals=len(j), raw_median_yoy=(j.now - j.then).median(), mean_age_effect_yoy=j.age_effect.mean(),
                         calendar_shock_yoy=c[t] - c[t0], raw_mean_yoy=(j.now - j.then).mean()))
save(pd.DataFrame(rows), period, "age_adjusted_common_shock.csv")
last6 = cal[-6:]
r = d[d.deal.isin(deals) & d.ym.isin(last6)].groupby("deal")[[m + "_resid" for m in mets]].mean().reset_index()
save(r, period, "deal_residual_net_of_age_and_calendar_last6.csv")

# excess spread vs net loss, last 6 months, per deal and month
x = dm[dm.deal.isin(deals)].sort_values("distribution_date").groupby("deal").tail(6).copy()
x["excess_spread_minus_net_loss"] = x.excess_spread_annualized - x.annualized_net_loss_rate
x["oc_gap_to_target"] = x.oc_amount - x.oc_target
x["distribution_date"] = x.distribution_date.dt.date
save(x[["deal", "distribution_date", "collection_period_end", "months_seasoned", "excess_spread_annualized", "annualized_net_loss_rate", "annualized_gross_co_rate",
        "excess_spread_minus_net_loss", "oc_amount", "oc_target", "oc_gap_to_target", "oc_pct", "residual_cash"]], period, "excess_spread_vs_net_loss_last6.csv")
