"""Before/after of the 2026-12-06 base-case calibration, per deal and per position. 'Before' = previous base (raw trailing-6M run-rate, no bias factor, no
seasonal level), reproduced by the *_uncalibrated scenarios; 'after' = calibrated expected base. ESTIMATES.
Usage: .venv/bin/python scripts/analysis/cashflow/12_calibration_effect.py --period 2026-11"""
from proj import *

period = args_period()
T = out_dir(period)
rd = lambda n: pd.read_csv(T / n, dtype={"deal": str})
ro, rn = rd("remaining_losses_uncalibrated.csv"), rd("remaining_losses.csv")
dl, po, be, bu, rr = rd("deal_outlook.csv"), rd("position_outlook.csv"), rd("breakeven.csv"), rd("breakeven_uncalibrated.csv"), rd("residual_oc_release.csv")
d = []
for deal in sorted(rn.deal.unique()):
    for s in ("base", "downside", "severe"):
        a = rn[(rn.deal == deal) & (rn.scenario == s)].iloc[0]
        b = ro[(ro.deal == deal) & (ro.scenario == s)].iloc[0]
        sa = dl[(dl.deal == deal) & (dl.scenario == s)].iloc[0]
        sb = dl[(dl.deal == deal) & (dl.scenario == s + "_uncalibrated")].iloc[0]
        d.append(dict(deal=deal, scenario=s, lifetime_cnl_before=b.lifetime_cnl, lifetime_cnl_after=a.lifetime_cnl, lifetime_cnl_change_pts=a.lifetime_cnl - b.lifetime_cnl,
                      remaining_net_losses_before=b.remaining_net_losses, remaining_net_losses_after=a.remaining_net_losses,
                      net_losses_next6_before=sb.net_losses_next6, net_losses_next6_after=sa.net_losses_next6,
                      residual_cash_next6_before=sb.residual_cash_next6, residual_cash_next6_after=sa.residual_cash_next6,
                      residual_cash_total_before=sb.residual_cash_total, residual_cash_total_after=sa.residual_cash_total))
save(pd.DataFrame(d), period, "calibration_effect_deal.csv")
p = []
for _, r in po[po.scenario == "base"].iterrows():
    pos_ = r.position
    for s in ("base", "downside", "severe"):
        a = po[(po.position == pos_) & (po.scenario == s)].iloc[0]
        b = po[(po.position == pos_) & (po.scenario == s + "_uncalibrated")].iloc[0]
        p.append(dict(position=pos_, deal=r.deal, cls=r.cls, scenario=s, total_cash_next6_before=b.total_cash_next6, total_cash_next6_after=a.total_cash_next6,
                      total_cash_to_end_before=b.total_cash_to_end, total_cash_to_end_after=a.total_cash_to_end,
                      principal_loss_before=b.principal_loss, principal_loss_after=a.principal_loss))
P_ = pd.DataFrame(p)
metric = lambda c: "principal_loss" if c != "Residual" else "residual_zero_call"
bm = []
for pos_, g in P_.groupby("position"):
    c = g.cls.iloc[0]
    e1 = be[(be.held_position == pos_) & (be.variant == "base_rec") & (be.metric == metric(c))].iloc[0]
    e0 = bu[(bu.held_position == pos_) & (bu.variant == "base_rec") & (bu.metric == metric(c))].iloc[0]
    bm.append(dict(position=pos_, breakeven_metric=metric(c), breakeven_cnl_before=e0.breakeven_cnl, breakeven_cnl_after=e1.breakeven_cnl,
                   base_lifetime_cnl_before=e0.base_lifetime_cnl, base_lifetime_cnl_after=e1.base_lifetime_cnl,
                   breakeven_multiple_before=e0.breakeven_multiple, breakeven_multiple_after=e1.breakeven_multiple))
P_ = P_.merge(pd.DataFrame(bm), on="position")
save(P_, period, "calibration_effect_position.csv")
pd.set_option("display.width", 250, "display.max_columns", 40)
print(pd.DataFrame(d).round(4).to_string())
print(P_.round(3).to_string())
