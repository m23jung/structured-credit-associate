"""Per-age series for the 4 portfolio deals + one shared same-age peer band (p10/median/p90) for the Performance page.
Peers = non-portfolio EART deals (same set as 02_benchmark). Band blank where n_peers < 5. Percentile = same function as 02_benchmark.
net_loss_t3 / margin_t3 = trailing 3-month means (same as 10_margin_seasonality). Also registers the 3 workpaper exhibits."""
import json
from common import *

period = args()
dm, deals = load(period)
dm["margin"] = dm.excess_spread_annualized - dm.annualized_net_loss_rate
dm["net_loss_t3"] = dm.groupby("deal").annualized_net_loss_rate.transform(lambda s: s.rolling(3).mean())
dm["margin_t3"] = dm.groupby("deal").margin.transform(lambda s: s.rolling(3).mean())
M = ["cnl_ratio", "dq_60_plus_pct", "extension_rate", "net_loss_t3", "margin_t3"]


def pct(v, ref):  # identical to 02_benchmark.pct
    ref = np.asarray(ref, float)
    return np.nan if len(ref) == 0 else ((ref < v).sum() + 0.5 * (ref == v).sum()) / len(ref)


port, peers = dm[dm.deal.isin(deals)], dm[~dm.deal.isin(deals)]
L = port.melt(id_vars=["deal", "months_seasoned", "distribution_date"], value_vars=M, var_name="metric", value_name="value").dropna(subset=["value"])
L["distribution_date"] = L.distribution_date.dt.date
NAT = lambda d: d.assign(nature=np.where(d.metric == "margin_t3", "estimate", "reported"))  # margin_t3 is an estimate (excess spread approx.), as in the margin exhibits
save(NAT(L[["deal", "months_seasoned", "distribution_date", "metric", "value"]].sort_values(["metric", "deal", "months_seasoned"])), period, "deal_metrics_by_age.csv")

B = []
for m in M:
    for a, g in peers.dropna(subset=[m]).groupby("months_seasoned"):
        n = len(g); ok = n >= 5
        B.append(dict(metric=m, months_seasoned=a, n_peers=n, peer_p10=g[m].quantile(.1) if ok else np.nan,
                      peer_p25=g[m].quantile(.25) if ok else np.nan, peer_median=g[m].median() if ok else np.nan, peer_p90=g[m].quantile(.9) if ok else np.nan))
# Annex A band for CNL (same filters as 02_benchmark; 4 portfolio deals excluded so one band serves all deals)
sp = pd.read_csv(P("data/processed/static_pool.csv"))
sp = sp[sp.is_latest & (sp.metric == "cnl") & ~sp.securitization.str.endswith("*") & ~sp.securitization.isin(deals)]
sp = sp[sp.securitization.str[:4].astype(int) <= 2024]
for a, g in sp.groupby("months_seasoned"):
    n = len(g); ok = n >= 5
    B.append(dict(metric="cnl_annexa", months_seasoned=a, n_peers=n, peer_p10=g.value.quantile(.1) if ok else np.nan,
                  peer_p25=g.value.quantile(.25) if ok else np.nan, peer_median=g.value.median() if ok else np.nan, peer_p90=g.value.quantile(.9) if ok else np.nan))
B = pd.DataFrame(B)[["metric", "months_seasoned", "n_peers", "peer_p10", "peer_p25", "peer_median", "peer_p90"]]; save(NAT(B), period, "peer_bands_by_age.csv")

S = []
for d in deals:
    g = dm[dm.deal == d].sort_values("distribution_date")
    for tag, i in (("now", -1), ("6m_ago", -7)):
        r = g.iloc[i]; age = int(r.months_seasoned)
        for m in M:
            ref = peers[peers.months_seasoned == age][m].dropna()
            S.append(dict(deal=d, metric=m, asof=tag, months_seasoned=age, deal_value=r[m], n_peers=len(ref), peer_pctile=pct(r[m], ref)))
S = pd.DataFrame(S); save(NAT(S), period, "peer_status.csv")

# ---- asserts against existing tables (CSV stored at 6 sig. figs)
T = lambda n: pd.read_csv(os.path.join(outdir(period), n))
close = lambda a, b: np.allclose(a, b, rtol=1e-4, atol=1e-8, equal_nan=True)
mp = T("margin_portfolio_last12.csv"); mp["ym"] = mp.distribution_date
x = L[L.metric == "margin_t3"].assign(distribution_date=lambda d: d.distribution_date.astype(str)).merge(mp, on=["deal", "distribution_date"])
assert len(x) > 0 and close(x.value, x.margin_t3), "margin_t3 mismatch vs margin_portfolio_last12"
c = T("curve_cnl_by_age.csv").drop_duplicates("months_seasoned").set_index("months_seasoned")
for m, pre in (("cnl_ratio", "peer_cnl"), ("dq_60_plus_pct", "peer_dq60")):
    b = B[B.metric == m].set_index("months_seasoned").reindex(c.index)
    ok = b.n_peers >= 5
    for s, k in (("p10", "peer_p10"), ("median", "peer_median"), ("p90", "peer_p90")):
        assert close(b.loc[ok, k], c.loc[ok, f"{pre}_{s}"]), f"{m} {s} band mismatch vs curve_cnl_by_age"
aa = B[(B.metric == "cnl_annexa") & (B.n_peers >= 5)].set_index("months_seasoned")
gaps = []
for s_, k in (("p10", "peer_p10"), ("median", "peer_median"), ("p90", "peer_p90")):
    cc = T("curve_cnl_by_age.csv"); cc = cc[cc.months_seasoned.isin(aa.index)]
    gaps.append((cc[f"annexa_cnl_{s_}"] - cc.months_seasoned.map(aa[k])).abs().max())
assert max(gaps) < 0.01, gaps
print("annexa band vs curve_cnl_by_age (per-deal exclusion): largest abs gap p10/median/p90 = %.6f / %.6f / %.6f" % tuple(gaps))
v = T("cnl_dq_vs_peers.csv"); v = v[v.metric.isin(M)]
y = S.merge(v, on=["deal", "metric", "asof"], suffixes=("", "_o"))
assert len(y) > 0 and close(y.peer_pctile, y.peer_pctile_o) and (y.n_peers == y.n_peers_o).all() and close(y.deal_value, y.deal_value_o), "peer_status mismatch vs cnl_dq_vs_peers"
print("asserts passed: margin_t3 (%d rows), band vs curve (%d ages), status vs cnl_dq_vs_peers (%d rows)" % (len(x), len(c), len(y)))

# ---- exhibits (idempotent: keyed by id)
f = P("findings", period, "collateral", "exhibits.json"); ex = {e["id"]: e for e in json.load(open(f))}
Sx = "scripts/analysis/collateral/14_peer_bands.py"
for id_, t, tb, ch, tk, fmt in (
    ("deal_metrics_by_age", "Portfolio deals by months seasoned: five metrics", "tables/deal_metrics_by_age.csv", "line x=months_seasoned y=value series=deal facet=metric",
     "Each deal's own history on one age axis, ready to overlay on the peer band.", {"value": "pct"}),
    ("peer_bands_by_age", "Same-age peer band (p10, median, p90) per metric", "tables/peer_bands_by_age.csv", "band x=months_seasoned y=peer_median band=peer_p10,peer_p90 facet=metric",
     "One shared non-portfolio peer band per metric, blank where fewer than five peers are at that age.", {"peer_p10": "pct", "peer_p25": "pct", "peer_median": "pct", "peer_p90": "pct", "n_peers": "int"}),
    ("peer_status", "Percentile vs same-age peers, now and 6 months ago", "tables/peer_status.csv", "table x=metric y=peer_pctile series=asof",
     "Where each deal ranks against peers at its own age today and six months earlier.", {"deal_value": "pct", "peer_pctile": "pct", "n_peers": "int"})):
    ex[id_] = dict(id=id_, title=t, table=tb, script=Sx, nature="reported", column_nature={"margin_t3": "estimate"} if id_ != "peer_status" else {},
                   scope="portfolio", chart=ch, section="workpaper", deck=False, takeaway=tk, format=fmt)
    ex[id_].pop("column_nature") if not ex[id_]["column_nature"] else None
json.dump(list(ex.values()), open(f, "w"), indent=1)
print("updated", os.path.relpath(f, ROOT))
