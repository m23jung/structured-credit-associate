"""Run-rates and loss-curve shape per portfolio deal, for the cashflow analyst. Self-contained.
Definitions (all annualized = monthly amount / beginning pool x 12):
 net_loss = net_losses; gross_co = gross_chargeoffs; recovery_rate_month = net_liquidation_proceeds / gross_chargeoffs;
 cum_recovery_rate = reported; cpr_proxy = estimate (level-pay sched principal from WA APR / remaining term removed from principal collections).
 Trailing windows = last 1, 3, 6 distributions. Curve: marginal CNL points added per month, trailing 6m average.
"""
from common import *

period = args()
dm, deals = load(period)
rows, curve = [], []
for d in deals:
    g = dm[dm.deal == d].sort_values("distribution_date")
    for k in (1, 3, 6):
        w = g.tail(k); b = w.pool_beg.sum()
        rows.append(dict(deal=d, trailing_months=k, as_of_dist=w.distribution_date.iloc[-1].date(), months_seasoned=w.months_seasoned.iloc[-1],
                         ann_net_loss_rate=w.net_losses.sum() / b * 12, ann_gross_co_rate=w.gross_chargeoffs.sum() / b * 12,
                         recovery_rate_period=w.net_liquidation_proceeds.sum() / w.gross_chargeoffs.sum(),
                         cum_recovery_rate=w.cum_recovery_rate.iloc[-1], cpr_proxy=w.cpr_proxy.mean(),
                         dq_60_plus_pct=w.dq_60_plus_pct.mean(), extension_rate=w.extension_rate.mean(),
                         cnl_ratio=w.cnl_ratio.iloc[-1], pool_factor=w.pool_factor.iloc[-1], pool_end=w.pool_end.iloc[-1]))
    g = g.assign(cnl_added_pts=g.cnl_ratio.diff().fillna(g.cnl_ratio), cnl_added_trailing6=lambda x: x.cnl_added_pts.rolling(6).mean())
    curve.append(g[["deal", "months_seasoned", "distribution_date", "cnl_ratio", "cnl_added_pts", "cnl_added_trailing6", "pool_factor"]])
save(pd.DataFrame(rows), period, "runrates_for_cashflow.csv")
save(pd.concat(curve), period, "loss_curve_shape.csv")
