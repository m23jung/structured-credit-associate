"""Reference for cashflow (observed history, no projection): CNL points added over the six distributions that follow the period's
calendar months a year earlier (e.g. Dec-Mar... = the six distribution months after period-12 months), per deal, and what peers
added over the same AGE span (age -> age+6) from deal_monthly and Annex A. Observed values only."""
from common import *

period = args()
dm, deals = load(period)
per = pd.Period(period, "M")
cal = [per - 12 + i for i in range(1, 7)]  # same calendar months one year earlier as the next 6 distributions
sp = pd.read_csv(P("data/processed/static_pool.csv"))
sp = sp[sp.is_latest & (sp.metric == "cnl") & ~sp.securitization.str.endswith("*")]
sp = sp[sp.securitization.str[:4].astype(int) <= 2024]
rows = []
for d in deals:
    g = dm[dm.deal == d].set_index("ym"); a = int(g.months_seasoned.iloc[-1])
    base = g.loc[per - 12, "cnl_ratio"] if (per - 12) in g.index else np.nan
    end = g.loc[cal[-1], "cnl_ratio"] if cal[-1] in g.index else np.nan
    # all-deal calendar comparison: CNL points added in the same calendar months by deals aged 12-30 at that time
    piv = sp.pivot(index="securitization", columns="months_seasoned", values="value")
    ps = (piv[a + 6] - piv[a]).dropna() if (a + 6) in piv.columns else pd.Series(dtype=float)
    ps = ps.drop(d, errors="ignore")
    rows.append(dict(deal=d, age_now=a, same_deal_cnl_added_same_calendar_months_last_year=end - base if pd.notna(base) and pd.notna(end) else np.nan,
                     age_then=int(g.loc[cal[-1], "months_seasoned"]) if cal[-1] in g.index else np.nan,
                     annexa_added_age_to_age_plus6_min=ps.min(), annexa_added_median=ps.median(), annexa_added_max=ps.max(), n_annexa=len(ps),
                     annexa_added_p10=ps.quantile(.1) if len(ps) else np.nan, nature="reported (history only, not a projection)"))
save(pd.DataFrame(rows), period, "next6_reference_same_calendar_and_age.csv")
# all deals, same calendar window last year, CNL points added by age at start
r = []
for d, g in dm.groupby("deal"):
    g = g.set_index("ym")
    if (per - 12) in g.index and cal[-1] in g.index:
        r.append(dict(deal=d, age_start=int(g.loc[per - 12, "months_seasoned"]), cnl_start=g.loc[per - 12, "cnl_ratio"], cnl_added=g.loc[cal[-1], "cnl_ratio"] - g.loc[per - 12, "cnl_ratio"]))
save(pd.DataFrame(r), period, "cnl_added_same_calendar_months_last_year_all_deals.csv")
