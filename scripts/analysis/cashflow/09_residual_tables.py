"""Residual diagnostics: OC gap path (reported history + projection), last-6 vs next-6 residual cash, and illustrative PV of remaining
residual cash at stated hurdle rates (NOT a price; hurdles are illustrative inputs to be set by the PM). ESTIMATES.
Usage: .venv/bin/python scripts/analysis/cashflow/09_residual_tables.py --period 2026-11"""
from proj import *

period = args_period()
T = out_dir(period)
X = load_ctx(period)
dm, pos = X["dm"], X["pos"]
HURDLES = [0.10, 0.15, 0.20]
SCS = ["base", "downside", "severe", "alt_method", "base_nocall", "base_uncalibrated"]
mon = {s: pd.read_csv(T / f"proj_monthly_{s}.csv", dtype={"deal": str}) for s in SCS}
gap, l6, pv = [], [], []
for _, r in pos[pos.cls == "Residual"].iterrows():
    d = r.deal
    h = dm[dm.deal == d].sort_values("distribution_date").tail(7)
    for x in h.itertuples():
        gap.append(dict(deal=d, scenario="reported", distribution_date=x.distribution_date.date(), t=0, oc=x.oc_amount, oc_target=x.oc_target,
                        oc_gap=x.oc_amount - x.oc_target, residual_cash=x.residual_cash, excess_spread_annualized=x.excess_spread_annualized,
                        net_losses=x.net_losses))
    for s in SCS:
        p = mon[s][mon[s].deal == d].head(12)
        for x in p.itertuples():
            gap.append(dict(deal=d, scenario=s, distribution_date=x.distribution_date, t=x.t, oc=x.oc, oc_target=x.oc_target, oc_gap=x.oc - x.oc_target,
                            residual_cash=x.residual, excess_spread_annualized=np.nan, net_losses=x.net_loss))
        full = mon[s][mon[s].deal == d]
        l6.append(dict(deal=d, position=r.position, scenario=s, residual_cash_last6_reported=float(h.tail(6).residual_cash.sum()),
                       residual_cash_last1_reported=float(h.residual_cash.iloc[-1]), residual_cash_next6=float(full.head(6).residual.sum()),
                       residual_cash_remaining=float(full.residual.sum())))
        for hr in HURDLES:
            disc = (full.residual * (1 + hr) ** (-full.t / 12.0)).sum()
            pv.append(dict(deal=d, position=r.position, scenario=s, hurdle_rate=hr, undiscounted_remaining=float(full.residual.sum()), pv_remaining=float(disc),
                           note="estimate: PV of projected residual cash at the stated hurdle; no market price implied"))
save(pd.DataFrame(gap), period, "residual_gap_path.csv")
save(pd.DataFrame(l6), period, "residual_last6_vs_next6.csv")
save(pd.DataFrame(pv), period, "residual_pv_illustrative.csv")
pd.set_option("display.width", 250)
print(pd.DataFrame(l6).round(0).to_string())
print(pd.DataFrame(gap)[lambda x: (x.deal == "2024-1") & x.scenario.isin(["reported", "base"])].round(0).to_string())

# run-rate window sensitivity: trailing 1 / 3 / 6 month gross charge-off rate (base = 6; calibrated base)
ws = []
for d in sorted(pos[pos.cls == "Residual"].deal.unique()):
    pc, P, st = calibrate(d, dm, X["dt"], X["dc"])
    g_ = dm[dm.deal == d].sort_values("distribution_date")
    for k in (1, 3, 6):
        pk = dict(pc)
        pk["gco_rate_6m"] = float(g_.tail(k).gross_chargeoffs.sum() / g_.tail(k).pool_beg.sum())
        for s in ("base", "downside"):
            df = project(pk, P, st, X["curve"]["median"], "runrate", **SCEN[s])
            r_ = df.residual > 1
            ws.append(dict(deal=d, trailing_window_months=k, scenario=s, monthly_gross_co_rate=pk["gco_rate_6m"], net_losses_next6=df.head(6).net_loss.sum(),
                           months_until_residual_cash=(int(df.t[r_].iloc[0]) if r_.any() else np.nan), residual_cash_remaining=df.residual.sum()))
save(pd.DataFrame(ws), period, "residual_runrate_window.csv")
# PV rows for the trailing-3M-window base (sensitivity: a shorter window picks up the latest, higher loss rate)
for _, r in pos[pos.cls == "Residual"].iterrows():
    pc, P, st = calibrate(r.deal, dm, X["dt"], X["dc"])
    g_ = dm[dm.deal == r.deal].sort_values("distribution_date")
    pk = dict(pc)
    pk["gco_rate_6m"] = float(g_.tail(3).gross_chargeoffs.sum() / g_.tail(3).pool_beg.sum())
    full = project(pk, P, st, X["curve"]["median"], "runrate", **SCEN["base"])
    for hr in HURDLES:
        pv.append(dict(deal=r.deal, position=r.position, scenario="base_3m_window", hurdle_rate=hr, undiscounted_remaining=float(full.residual.sum()),
                       pv_remaining=float((full.residual * (1 + hr) ** (-full.t / 12.0)).sum()),
                       note="estimate: PV of projected residual cash at the stated hurdle; no market price implied"))
save(pd.DataFrame(pv), period, "residual_pv_illustrative.csv")
print(pd.DataFrame(ws).round(3).to_string())

# (a) last 6 actual vs next 6 projected, monthly, one table; (b) Nov actual -> Dec projected bridge
mm = []
for _, r in pos[pos.cls == "Residual"].iterrows():
    d = r.deal
    h = dm[dm.deal == d].sort_values("distribution_date").tail(6)
    for k, x in enumerate(h.itertuples(), start=-5):
        mm.append(dict(deal=d, kind="reported", scenario="actual", month_offset=k, distribution_date=x.distribution_date.date(), residual_cash=x.residual_cash,
                       net_losses=x.net_losses, gross_chargeoffs=x.gross_chargeoffs, oc_gap=x.oc_amount - x.oc_target, pool_end=x.pool_end))
    for s in ("base", "downside", "alt_method"):
        p = mon[s][mon[s].deal == d].head(6)
        for x in p.itertuples():
            mm.append(dict(deal=d, kind="estimate", scenario=s, month_offset=x.t, distribution_date=x.distribution_date, residual_cash=x.residual,
                           net_losses=x.net_loss, gross_chargeoffs=x.gross_co, oc_gap=x.oc - x.oc_target, pool_end=x.pool_end))
save(pd.DataFrame(mm), period, "residual_monthly_6_vs_6.csv")
br = []
for _, r in pos[pos.cls == "Residual"].iterrows():
    d = r.deal
    a = dm[dm.deal == d].sort_values("distribution_date").iloc[-1]
    p = mon["base"][mon["base"].deal == d].iloc[0]
    prev = dm[dm.deal == d].sort_values("distribution_date").tail(6).net_losses.mean()
    items = [("available funds", a.available_funds, p.cash_in), ("fees (servicing, recovery, trustee)", a.available_funds - a.note_interest - a.principal_payment - a.residual_cash - (a.reserve_deposit if a.reserve_deposit == a.reserve_deposit else 0), p.fees),
             ("note interest", a.note_interest, p.note_interest), ("principal paid to notes", a.principal_payment, p.principal_paid), ("residual cash", a.residual_cash, p.residual),
             ("gross charge-offs", a.gross_chargeoffs, p.gross_co), ("net losses", a.net_losses, p.net_loss), ("net losses, trailing-6 average (actual)", prev, p.net_loss)]
    for nm, av, pv_ in items:
        br.append(dict(deal=d, item=nm, last_actual=av, first_projected_base=pv_, change=pv_ - av))
save(pd.DataFrame(br), period, "residual_bridge_last_to_next.csv")
print(pd.DataFrame(br).round(0).to_string())
