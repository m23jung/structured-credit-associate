"""Near-term hindcast of the base model for the residual deals: at each past origin month (data up to the origin only), project residual cash,
net losses and OC gap for the next 1, 3 and 6 months and compare with what was reported. Tests the splice of the projection onto the latest actuals.
The calibrated rows use the base calibration (proj.calkw; written by 07_hindcast.py, run it first).
Usage: .venv/bin/python scripts/analysis/cashflow/10_near_term_check.py --period 2026-11"""
from proj import *

period = args_period()
X = load_ctx(period)
dm = X["dm"]
rows = []
for d in sorted(X["pos"][X["pos"].cls == "Residual"].deal.unique()):
    g = dm[dm.deal == d].sort_values("distribution_date").reset_index(drop=True)
    for i in range(len(g) - 13, len(g) - 1):  # origins in the last 12 months
        o = g.iloc[i]
        cut = dm[(dm.deal != d) | (dm.distribution_date <= o.distribution_date)]
        pc, P, st = calibrate(d, cut, X["dt"], X["dc"])
        for meth in ("runrate", "curve", "runrate_cal"):  # runrate_cal = calibrated base (factor fitted on 2022-23 deals: out-of-sample for these deals)
            df = project(pc, P, st, X["curve"]["median"], "runrate" if meth == "runrate_cal" else meth, call=True, max_m=8, **(calkw() if meth == "runrate_cal" else {}))
            for h in (1, 3, 6):
                if i + h >= len(g):
                    continue
                act = g.iloc[i + 1: i + 1 + h]
                pr = df.head(h)
                rows.append(dict(deal=d, method=meth, origin=o.distribution_date.date(), horizon_months=h,
                                 residual_pred=pr.residual.sum(), residual_actual=act.residual_cash.sum(),
                                 net_loss_pred=pr.net_loss.sum(), net_loss_actual=act.net_losses.sum(),
                                 oc_gap_pred_end=float(pr.oc.iloc[-1] - pr.oc_target.iloc[-1]), oc_gap_actual_end=float(act.oc_amount.iloc[-1] - act.oc_target.iloc[-1])))
H = pd.DataFrame(rows)
H["residual_err"] = H.residual_pred - H.residual_actual
H["net_loss_err"] = H.net_loss_pred - H.net_loss_actual
save(H, period, "near_term_check.csv")
S = H.groupby(["deal", "method", "horizon_months"]).agg(n=("residual_err", "size"), mean_residual_err=("residual_err", "mean"), mean_residual_actual=("residual_actual", "mean"),
                                                          mean_net_loss_err=("net_loss_err", "mean"), mean_net_loss_actual=("net_loss_actual", "mean")).reset_index()
S["residual_err_pct_of_actual"] = S.mean_residual_err / S.mean_residual_actual
S["net_loss_err_pct_of_actual"] = S.mean_net_loss_err / S.mean_net_loss_actual
save(S, period, "near_term_check_summary.csv")
pd.set_option("display.width", 250)
print(S.round(3).to_string())
