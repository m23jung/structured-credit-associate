"""Calls re-derived under cashflow's recovery-stress SENSITIVITY (not adopted). Current calls are untouched.
Re-scored triggers: break-even multiple line (downside CNL / base, near band to severe CNL / base) and value (break-even under downside-type recoveries) for notes;
residual downside cash as % of base. Not available under the sensitivity and held at current: remaining-loss multiple, residual half-cash multiple, CE proxy, margin, OC months.
Same rule as 06_watchlist.py (Warning gate for notes, 0.02x tolerance on multiples)."""
import pandas as pd
from _common import setup, save

period, out = setup()
cf = out.parents[1] / "cashflow" / "tables"
w = pd.read_csv(out / "watchlist.csv"); cur = pd.read_csv(out / "position_calls.csv")
cov = pd.read_csv(out / "coverage_multiples.csv").set_index("position"); res = pd.read_csv(out / "residual_sensitivity.csv").set_index("position")
rs = pd.read_csv(cf / "recovery_sensitivity_summary.csv")
deal_rs = rs[rs.level == "deal"].set_index(["entity", "metric", "scenario"]).sensitivity_value
pos_rs = rs[rs.level == "position"].copy(); pos_rs["entity"] = pos_rs.entity.astype(int)
pos_rs = pos_rs.set_index(["entity", "metric", "scenario"]).sensitivity_value
ce = pd.read_csv(cf / "calibration_effect_position.csv")
TOL = 0.02
def status(v, thr, band, tol=0.0):
    if pd.isna(v): return "n/a"
    return "breached" if v < thr - tol else ("near" if v < thr + band else "ok")
w = w.copy(); w["status_sens"] = w.status; w["current_sens"] = w.current; w["threshold_sens"] = w.threshold
for i, r in w.iterrows():
    pos, deal = r.position, r.deal
    if r.trigger == "breakeven_multiple":
        base = cov.loc[pos].base_lifetime_cnl
        thr = deal_rs[(deal, "lifetime_cnl_nocall", "downside")] / base; sev = deal_rs[(deal, "lifetime_cnl_nocall", "severe")] / base
        v = pos_rs.get((pos, "breakeven_principal_loss_multiple", "watch_downside"), float("nan"))
        if pd.isna(v): v = r.current  # class C: no break-even within tested range; lower bound kept
        w.loc[i, ["current_sens", "threshold_sens", "status_sens"]] = [v, thr, status(v, thr, sev - thr, TOL)]
    elif r.trigger == "residual_downside_pct_of_base":
        v = pos_rs[(pos, "total_cash_to_end", "downside")] / res.loc[pos].projected_remaining_base
        w.loc[i, ["current_sens", "status_sens"]] = [v, status(v, r.threshold, r.near_band)]
loss_bd = set(ce[(ce.scenario.isin(["base", "downside"])) & (ce.principal_loss_after > 0)].position) | \
    {p for p in (2, 4, 6) if pos_rs.get((p, "principal_loss", "downside"), 0) > 0}
rows = []
for _, c in cur.iterrows():
    pos = c.position
    if c.call == "closed": rows.append(dict(position=pos, deal=c.deal, cls=c.cls, call_current=c.call, call_recsens=c.call, changed=False, breached=0, near=0, note="repaid")); continue
    g = w[w.position == pos]
    nb, nn = (g.status_sens == "breached").sum(), (g.status_sens == "near").sum()
    call = "reduce candidate" if nb >= 2 or (nb >= 1 and nn >= 2) else ("watch" if nb + nn else "hold")
    be = ((g.trigger == "breakeven_multiple") & (g.status_sens == "breached")).any()
    if call == "reduce candidate" and pos in (2, 4, 6) and not (pos in loss_bd or be): call = "watch"
    ch = g[g.status != g.status_sens]
    rows.append(dict(position=pos, deal=c.deal, cls=c.cls, call_current=c.call, call_recsens=call, changed=call != c.call, breached=nb, near=nn,
                     note="; ".join(f"{r.trigger}: {r.status} -> {r.status_sens}" for r in ch.itertuples()) or "no trigger status changes"))
save(pd.DataFrame(rows), out, "position_calls_recsens.csv")
save(w[w.trigger.isin(["breakeven_multiple", "residual_downside_pct_of_base"])][["position", "deal", "cls", "trigger", "current", "threshold", "status", "current_sens", "threshold_sens", "status_sens"]],
     out, "watchlist_recsens.csv")
