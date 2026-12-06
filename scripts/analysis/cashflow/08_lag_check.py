"""Recovery-lag check: (1) fit of cumulative net liquidation proceeds to rho x cumulative gross charge-offs lagged L months
(all 25 deals, L = 0..6; rho by least squares through origin; error = RMSE / mean cumulative proceeds); (2) sensitivity of the
base outlook to the lag (0, 1, 3 months). ESTIMATES.
Usage: .venv/bin/python scripts/analysis/cashflow/08_lag_check.py --period 2026-11"""
import proj
from proj import *

period = args_period()
X = load_ctx(period)
dm = X["dm"]
rows = []
for deal, g in dm.groupby("deal"):
    g = g.sort_values("distribution_date")
    if len(g) < 18:
        continue
    cg, cn = g.cum_gross_chargeoffs.values, (g.cum_gross_chargeoffs - g.cum_net_losses).values  # cum net recoveries = cum GCO - cum net loss
    for L in range(0, 7):
        x = np.r_[np.zeros(L), cg[: len(cg) - L]] if L else cg
        sel = np.arange(len(cg)) >= 12
        rho = (x[sel] @ cn[sel]) / (x[sel] @ x[sel])
        rmse = np.sqrt(np.mean((cn[sel] - rho * x[sel]) ** 2))
        rows.append(dict(deal=deal, lag=L, rho=rho, rel_rmse=rmse / cn[sel].mean(), portfolio=deal in X["live"]))
F = pd.DataFrame(rows)
save(F, period, "lag_fit_by_deal.csv")
S = F.groupby("lag").agg(mean_rel_rmse_all=("rel_rmse", "mean"), mean_rel_rmse_portfolio=("rel_rmse", lambda s: s[F.loc[s.index, "portfolio"]].mean())).reset_index()
S["best_lag_count_all_deals"] = S.lag.map(F.loc[F.groupby("deal").rel_rmse.idxmin()].lag.value_counts()).fillna(0).astype(int)
save(S, period, "lag_fit_summary.csv")
print(S.round(4).to_string())
out = []
for lag in (0, 1, 3):
    proj.LAG = lag
    for deal in X["live"]:
        pc, P, st = calibrate(deal, dm, X["dt"], X["dc"])
        for s in ("base", "base_nocall"):
            df = project(pc, P, st, X["curve"]["median"], proj.BASE_METHOD, **SCEN[s])
            out.append(dict(lag=lag, deal=deal, scenario=s, rho=pc["rho"], net_losses_next6=df.head(6).net_loss.sum(), lifetime_cnl=df.cnl.iloc[-1],
                            residual_cash_remaining=df.residual.sum(), residual_cash_next6=df.head(6).residual.sum()))
O = pd.DataFrame(out)
save(O, period, "lag_sensitivity.csv")
print(O[O.scenario == "base"].round(4).to_string())

# explicit change in residual remaining cash, lag 1 vs lag 3 (and lag 0 not run: pipeline needs lag >= 1)
w = O[O.scenario == "base"].pivot(index="deal", columns="lag", values="residual_cash_remaining")
D = pd.DataFrame({"residual_cash_remaining_lag1": w[1], "residual_cash_remaining_lag3": w[3]})
D["change_lag1_vs_lag3"] = D.residual_cash_remaining_lag1 - D.residual_cash_remaining_lag3
D["change_pct"] = D.change_lag1_vs_lag3 / D.residual_cash_remaining_lag3
D = D.reset_index().assign(base_method=proj.BASE_METHOD)
save(D, period, "lag_residual_delta.csv")
print(D.round(4).to_string())
