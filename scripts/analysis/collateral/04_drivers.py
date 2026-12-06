"""Driver tests: seasoning, recovery/severity, extensions vs DQ, prepayment, pool mix (peer cross-section, proxy)."""
from common import *


def lin(x, y):
    r = np.corrcoef(x, y)[0, 1]; n = len(x)
    return np.polyfit(x, y, 1)[0], r, r * np.sqrt((n - 2) / (1 - r * r))  # slope, r, t-stat


def partial(x, y, v):
    """Spearman partial correlation of x,y controlling for v (rank-residual method)."""
    rx, ry, rv = (pd.Series(a).rank().values for a in (x, y, v))
    res = lambda a: a - np.polyval(np.polyfit(rv, a, 1), rv)
    return np.corrcoef(res(rx), res(ry))[0, 1]


def spear(x, y):
    return pd.Series(x).rank().corr(pd.Series(y).rank())

period = args()
dm, deals = load(period)
sp = pd.read_csv(P("data/processed/static_pool.csv"))
sp = sp[sp.is_latest & ~sp.securitization.str.endswith("*")].copy()
sp["vy"] = sp.securitization.str[:4].astype(int)
cn = sp[(sp.metric == "cnl") & (sp.vy <= 2024)]
sp_speed = sp[(sp.metric == "abs_speed") & (sp.vy <= 2024)]
peers = dm[~dm.deal.isin(deals)]

# 1. seasoning: position on loss curve; CNL pts added in last 6m vs Annex A median pts added over same age span
r = []
for d in deals:
    g = dm[dm.deal == d].sort_values("distribution_date"); a = int(g.months_seasoned.iloc[-1]); a0 = a - 6
    h = cn[cn.securitization != d]
    m_now, m_then = h[h.months_seasoned == a].value.median(), h[h.months_seasoned == a0].value.median()
    # same-sample median (securitizations observed at both ages)
    pv = h[h.months_seasoned.isin([a0, a])].pivot(index="securitization", columns="months_seasoned", values="value").dropna()
    inc = (pv[a] - pv[a0]).median()
    r.append(dict(deal=d, months_seasoned=a, cnl_now=g.cnl_ratio.iloc[-1], cnl_6m_ago=g.cnl_ratio.iloc[-7], cnl_pts_added_6m=g.cnl_ratio.iloc[-1] - g.cnl_ratio.iloc[-7],
                  annexa_median_now=m_now, cnl_vs_annexa_median_ratio=g.cnl_ratio.iloc[-1] / m_now, annexa_median_pts_added_same_span=inc, n_annexa_pairs=len(pv),
                  excess_pts_vs_annexa=(g.cnl_ratio.iloc[-1] - g.cnl_ratio.iloc[-7]) - inc))
save(pd.DataFrame(r), period, "driver_seasoning.csv")

# 2. recoveries & severity: gross vs net, period recovery rate, cum recovery rate vs peers at same age
r = []
for d in deals:
    g = dm[dm.deal == d].sort_values("distribution_date")
    for tag, w in (("last6", g.tail(6)), ("prior6", g.iloc[-12:-6])):
        a = int(w.months_seasoned.iloc[-1]); pr = peers[peers.months_seasoned == a]
        r.append(dict(deal=d, window=tag, months_seasoned=a, gross_co_ann=w.gross_chargeoffs.sum() / w.pool_beg.sum() * 12, net_loss_ann=w.net_losses.sum() / w.pool_beg.sum() * 12,
                      recovery_rate_period=w.net_liquidation_proceeds.sum() / w.gross_chargeoffs.sum(), cum_recovery_rate=w.cum_recovery_rate.iloc[-1],
                      peer_median_cum_recovery=pr.cum_recovery_rate.median(), n_peers=len(pr),
                      net_loss_share_of_gross=w.net_losses.sum() / w.gross_chargeoffs.sum()))
R = pd.DataFrame(r)
save(R, period, "driver_recovery_severity.csv")

# 3. extensions vs DQ. (a) per deal levels, (b) pooled within-deal test: does a rise in extension rate coincide with lower 60+ DQ?
x = dm[dm.months_seasoned >= 6].copy()
for c in ("dq_60_plus_pct", "extension_rate", "stress"):
    x[c + "_d"] = x.groupby("deal")[c].diff()
x = x.dropna(subset=["dq_60_plus_pct_d", "extension_rate_d"])
sl = lin(x.extension_rate_d.values, x.dq_60_plus_pct_d.values)
rows = [dict(deal="ALL_deals_pooled", n=len(x), slope_dq60_on_ext=sl[0], r=sl[1], t_stat=sl[2], corr_spearman=spear(x.extension_rate_d.values, x.dq_60_plus_pct_d.values))]
for d in deals:
    z = x[x.deal == d]; s2 = lin(z.extension_rate_d.values, z.dq_60_plus_pct_d.values)
    rows.append(dict(deal=d, n=len(z), slope_dq60_on_ext=s2[0], r=s2[1], t_stat=s2[2], corr_spearman=spear(z.extension_rate_d.values, z.dq_60_plus_pct_d.values)))
save(pd.DataFrame(rows), period, "driver_extensions_test.csv")
r = []
for d in deals:
    g = dm[dm.deal == d].sort_values("distribution_date"); a = int(g.months_seasoned.iloc[-1]); pr = peers[peers.months_seasoned == a]
    for tag, w in (("last6", g.tail(6)), ("prior6", g.iloc[-12:-6]), ("yoy6", windows(g)["yoy6"])):
        r.append(dict(deal=d, window=tag, dq_60_plus_pct=w.dq_60_plus_pct.mean(), extension_rate=w.extension_rate.mean(), stress_60dq_plus_ext=w.stress.mean(),
                      peer_median_stress_same_age=pr.stress.median(), peer_median_ext_same_age=pr.extension_rate.median()))
save(pd.DataFrame(r), period, "driver_extensions.csv")

# 4. prepayment: cpr proxy vs peers at same age; Annex A abs_speed at same age for context
r = []
for d in deals:
    g = dm[dm.deal == d].sort_values("distribution_date"); a = int(g.months_seasoned.iloc[-1]); pr = peers[(peers.months_seasoned == a)]
    w = g.tail(6); p6 = g.iloc[-12:-6]
    pw = peers[peers.months_seasoned.between(a - 5, a)]
    r.append(dict(deal=d, months_seasoned=a, cpr_proxy_last6=w.cpr_proxy.mean(), cpr_proxy_prior6=p6.cpr_proxy.mean(), peer_median_cpr_same_age_6m_span=pw.cpr_proxy.median(), n_peer_obs=len(pw),
                  annexa_abs_speed_median_at_age=sp_speed[(sp_speed.months_seasoned == a) & (sp_speed.securitization != d)].value.median(),
                  pool_factor=g.pool_factor.iloc[-1], annexa_pool_factor_median_at_age=sp[(sp.metric == "pool_factor") & (sp.vy <= 2024) & (sp.months_seasoned == a) & (sp.securitization != d)].value.median(),
                  prin_coll_rate_ann_last6=w.principal_collections.sum() / w.pool_beg.sum() * 12))
save(pd.DataFrame(r), period, "driver_prepay.csv")

# 5. pool mix at cutoff, all deals + peer cross-section correlation with outcomes at a fixed age (proxy, small n)
f = mix_features().drop(columns=["top_state_pct"])
f["vintage_idx"] = f.deal.map(lambda d: int(d[:4]) * 10 + int(d[5:]))
save(f, period, "driver_mix.csv")
rows = []
for age in (12, 18, 24):
    o = dm[dm.months_seasoned == age].set_index("deal")[["cnl_ratio", "dq_60_plus_pct", "stress", "extension_rate"]]
    j = f.set_index("deal").join(o, how="inner")
    for ft in [c for c in f.columns if c != "deal"]:  # includes vintage_idx as the benchmark confounder
        for out in o.columns:
            z = j[[ft, out]].dropna()
            if len(z) >= 8 and z[ft].nunique() > 1:
                pr_ = np.corrcoef(z[ft], z[out])[0, 1]
                rows.append(dict(age=age, feature=ft, outcome=out, n=len(z),
                                 spearman_with_vintage=spear(j.loc[z.index, ft].values, j.loc[z.index, "vintage_idx"].values),
                                 partial_spearman_ctrl_vintage=partial(z[ft].values, z[out].values, j.loc[z.index, "vintage_idx"].values) if ft != "vintage_idx" else np.nan, spearman=spear(z[ft].values, z[out].values), pearson_r=pr_, r2=pr_ ** 2,
                                 t_stat=pr_ * np.sqrt((len(z) - 2) / (1 - pr_ ** 2)), nature="proxy"))
save(pd.DataFrame(rows), period, "driver_regression.csv")
