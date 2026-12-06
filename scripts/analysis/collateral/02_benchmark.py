"""Seasoning-adjusted benchmark: portfolio deals' CNL and 60+ DQ at current age vs Annex A (CNL only) and peers.
Percentile = share of comparison observations strictly below the deal's value (+0.5 ties). Higher = worse.
Annex A has no delinquency series, so DQ is benchmarked vs peers only."""
from common import *

period = args()
dm, deals = load(period)
sp = pd.read_csv(P("data/processed/static_pool.csv"))
sp = sp[sp.is_latest & (sp.metric == "cnl") & ~sp.securitization.str.endswith("*")].copy()
sp["vintage_year"] = sp.securitization.str[:4].astype(int)
# Annex A history = vintages <= 2024 (full curves); portfolio deals excluded from own comparison set.
hist = sp[sp.vintage_year <= 2024]
peers = dm[~dm.deal.isin(deals)]


def pct(v, ref):
    ref = np.asarray(ref, float)
    return np.nan if len(ref) == 0 else ((ref < v).sum() + 0.5 * (ref == v).sum()) / len(ref)


hrows, prows, curve = [], [], []
for d in deals:
    g = dm[dm.deal == d].sort_values("distribution_date")
    for tag, idx in (("now", -1), ("6m_ago", -7)):
        r = g.iloc[idx]; age = int(r.months_seasoned)
        h = hist[(hist.months_seasoned == age) & (hist.securitization != d)]
        hrows.append(dict(deal=d, asof=tag, months_seasoned=age, deal_cnl=r.cnl_ratio, n_hist=len(h),
                          hist_pctile=pct(r.cnl_ratio, h.value), hist_median=h.value.median(), hist_min=h.value.min(), hist_max=h.value.max()))
        for vy, hv in h.groupby("vintage_year"):
            hrows.append(dict(deal=d, asof=tag, months_seasoned=age, deal_cnl=r.cnl_ratio, n_hist=len(hv), vintage_year=vy,
                              hist_median=hv.value.median(), hist_min=hv.value.min(), hist_max=hv.value.max()))
        pr = peers[peers.months_seasoned == age]
        for m in ("cnl_ratio", "dq_60_plus_pct", "extension_rate", "stress", "annualized_net_loss_rate"):
            prows.append(dict(deal=d, asof=tag, months_seasoned=age, metric=m, deal_value=r[m], n_peers=len(pr), peer_pctile=pct(r[m], pr[m]),
                              peer_median=pr[m].median(), peer_p10=pr[m].quantile(.1), peer_p90=pr[m].quantile(.9)))
    # curve: deal + peer bands by age
    for _, r in g.iterrows():
        a = int(r.months_seasoned); pr = peers[peers.months_seasoned == a]; h = hist[(hist.months_seasoned == a) & (hist.securitization != d)]
        curve.append(dict(deal=d, months_seasoned=a, deal_cnl=r.cnl_ratio, deal_dq60=r.dq_60_plus_pct, peer_cnl_p10=pr.cnl_ratio.quantile(.1), peer_cnl_median=pr.cnl_ratio.median(),
                          peer_cnl_p90=pr.cnl_ratio.quantile(.9), peer_dq60_p10=pr.dq_60_plus_pct.quantile(.1), peer_dq60_median=pr.dq_60_plus_pct.median(), peer_dq60_p90=pr.dq_60_plus_pct.quantile(.9),
                          annexa_cnl_median=h.value.median(), annexa_cnl_min=h.value.min(), annexa_cnl_max=h.value.max(), annexa_cnl_p10=h.value.quantile(.1), annexa_cnl_p90=h.value.quantile(.9), n_peers=len(pr)))
H = pd.DataFrame(hrows); Pr = pd.DataFrame(prows)
save(H, period, "cnl_vs_history.csv")
save(Pr, period, "cnl_dq_vs_peers.csv")
# rank move summary
s = Pr.pivot_table(index=["deal", "metric"], columns="asof", values="peer_pctile").reset_index()
s["pctile_change"] = s["now"] - s["6m_ago"]
hn = H[H.vintage_year.isna()].pivot_table(index="deal", columns="asof", values="hist_pctile").reset_index().rename(columns={"now": "hist_pctile_now", "6m_ago": "hist_pctile_6m_ago"})
save(s.merge(hn, on="deal"), period, "rank_move_summary.csv")
save(pd.DataFrame(curve), period, "curve_cnl_by_age.csv")
