"""For cashflow: recovery lag (proxy), ABS-convention speed (estimate), and comparable Annex A loss curves.
Recovery lag = k (0-6 months) maximizing correlation of net_liquidation_proceeds with gross_chargeoffs lagged k, per deal (proxy).
ABS speed (estimate) = SMM_proxy / (1 + (age-1)*SMM_proxy)... uses the standard ABS definition SMM_t = ABS/(1-ABS*(t-1)) => ABS = SMM/(1+SMM*(t-1)).
Comparables = Annex A vintages (<=2024, non-*) ranked by distance in CNL at the deal's age six months ago (shape match) among those with a full curve."""
from common import *

period = args()
dm, deals = load(period)
sp = pd.read_csv(P("data/processed/static_pool.csv"))
sp = sp[sp.is_latest & (sp.metric == "cnl") & ~sp.securitization.str.endswith("*")]
sp = sp[sp.securitization.str[:4].astype(int) <= 2024]
lag, comp, spd = [], [], []
for d in deals:
    g = dm[dm.deal == d].sort_values("distribution_date").reset_index(drop=True)
    best = max(range(0, 7), key=lambda k: g.net_liquidation_proceeds.corr(g.gross_chargeoffs.shift(k)))
    lag.append(dict(deal=d, best_lag_months=best, corr_at_best=g.net_liquidation_proceeds.corr(g.gross_chargeoffs.shift(best)),
                    corr_at_0=g.net_liquidation_proceeds.corr(g.gross_chargeoffs), nature="proxy"))
    w = g.tail(6); abs_ = w.smm_proxy / (1 + w.smm_proxy * (w.months_seasoned - 1))
    spd.append(dict(deal=d, abs_speed_est_last6=abs_.mean(), cpr_proxy_last6=w.cpr_proxy.mean(), nature="estimate"))
    a = int(g.months_seasoned.iloc[-1]); piv = sp.pivot(index="securitization", columns="months_seasoned", values="value")
    piv = piv[piv[a].notna() & piv[a - 6].notna()] if a in piv.columns else piv.iloc[0:0]
    cur = g.set_index("months_seasoned").cnl_ratio
    dist = ((piv[a] - cur[a]).abs() + (piv[a - 6] - cur[a - 6]).abs()).sort_values()
    for rk, (s, v) in enumerate(dist.head(5).items(), 1):
        comp.append(dict(deal=d, rank=rk, annexa_vintage=s, distance=v, annexa_cnl_at_age=piv.loc[s, a], deal_cnl_at_age=cur[a], age=a))
save(pd.DataFrame(lag), period, "recovery_lag.csv")
save(pd.DataFrame(spd), period, "abs_speed_estimate.csv")
save(pd.DataFrame(comp), period, "annexa_comparables.csv")
