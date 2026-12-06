"""Base / downside / severe projections per live deal, position cash flows, residual OC-release timing. ESTIMATES.
Refuses to run if the back-test failed for any live portfolio deal. Closed positions are reported as closed (cash received).
Run 10_near_term_check.py first (03 reads its summary).
Usage: .venv/bin/python scripts/analysis/cashflow/03_projections.py --period 2026-11"""
import sys
from proj import *

period = args_period()
bt = pd.read_csv(out_dir(period) / "backtest_summary.csv", dtype={"deal": str}).set_index("deal")
X = load_ctx(period)
failed = [d for d in X["live"] if not bt.loc[d, "PASS"]]
if failed:
    sys.exit(f"BACK-TEST FAILED for {failed}: projections not published")
cv, pos = X["curve"], X["pos"]
SC = ["base", "downside", "severe", "base_nocall", "downside_nocall", "base_uncalibrated", "downside_uncalibrated", "severe_uncalibrated"]
mon, pcf, deal_rows, pos_rows, res_rows = {s: [] for s in SC + ["alt_method"]}, [], [], [], []
runs = {}
for deal in X["live"]:
    pc, P, st = calibrate(deal, X["dm"], X["dt"], X["dc"])
    cases = {s: project(pc, P, st, cv["median"], BASE_METHOD, **SCEN[s]) for s in SC}
    cases["alt_method"] = project(pc, P, st, cv["median"], ALT_METHOD, **SCEN["base"])
    for s, df in cases.items():
        mon[s].append(df.assign(deal=deal, scenario=s))
        runs[(deal, s)] = df
        o = pc["pool"]
        d6 = df.head(6)
        deal_rows.append(dict(deal=deal, scenario=s, as_of=pc["last_date"].date(), pool_now=o, pool_after_6m=d6.pool_end.iloc[-1],
                              net_losses_next6=d6.net_loss.sum(), gross_co_next6=d6.gross_co.sum(),
                              cnl_to_date=pc["cnl_td"], cnl_after_6m=d6.cnl.iloc[-1], lifetime_cnl=df.cnl.iloc[-1],
                              oc_after_6m=d6.oc.iloc[-1], oc_target_after_6m=d6.oc_target.iloc[-1],
                              notes_after_6m=d6.notes_end.iloc[-1], residual_cash_next6=d6.residual.sum(),
                              residual_cash_total=df.residual.sum(), months_to_end=len(df),
                              end_date=df.distribution_date.iloc[-1], called=bool(df.called.iloc[-1])))
        for _, p in pos[(pos.deal == deal) & (~pos.closed)].iterrows():
            k, sh = p.cls, p.share
            if k == "Residual":
                cash = df.residual * sh
                bal = pd.Series(0.0, index=df.index)
                intr = pd.Series(0.0, index=df.index)
                prin = pd.Series(0.0, index=df.index)
            else:
                intr, prin = df["int_" + k] * sh, df["prin_" + k] * sh
                cash = intr + prin
                bal = df["bal_" + k] * sh
            t = pd.DataFrame(dict(position=p.position, deal=deal, cls=k, scenario=s, t=df.t, distribution_date=df.distribution_date,
                                  interest=intr, principal=prin, residual_cash=df.residual * sh if k == "Residual" else 0.0,
                                  total_cash=cash, balance_end=bal))
            pcf.append(t)
            loss = float(bal.iloc[-1]) if (k != "Residual" and not df.called.iloc[-1]) else 0.0
            if k != "Residual":
                pr = prin[prin > 0.5]
                wal = float((df.t[prin.index] * prin).sum() / max(prin.sum(), 1.0) / 12)
                payoff = df.distribution_date[pr.index[-1]] if len(pr) else None
                held = p.face_held_usd
            else:
                wal, payoff, held = np.nan, df.distribution_date.iloc[-1], np.nan
            c6 = t.head(6)
            pos_rows.append(dict(position=p.position, deal=deal, cls=k, scenario=s, face_held=held, balance_now=(p.end_balance * sh if k != "Residual" else np.nan),
                                 interest_next6=c6.interest.sum(), principal_next6=c6.principal.sum(), residual_cash_next6=c6.residual_cash.sum(),
                                 total_cash_next6=c6.total_cash.sum(), total_cash_to_end=t.total_cash.sum(),
                                 balance_after_6m=c6.balance_end.iloc[-1], wal_years=wal, expected_payoff_date=payoff,
                                 principal_loss=loss, principal_loss_pct_face=(loss / held if k != "Residual" else np.nan),
                                 max_interest_carryover=(float(df["carry_" + k].max() * sh) if k != "Residual" else np.nan)))
        if deal in set(pos[pos.cls == "Residual"].deal):
            r = df.residual > 1.0
            ok = df.oc >= df.oc_target - 1.0
            res_rows.append(dict(deal=deal, scenario=s, oc_now=float(X["dm"][(X["dm"].deal == deal)].sort_values("distribution_date").oc_amount.iloc[-1]),
                                 oc_target_now=float(X["dm"][(X["dm"].deal == deal)].sort_values("distribution_date").oc_target.iloc[-1]),
                                 months_until_residual_cash=(int(df.t[r].iloc[0]) if r.any() else np.nan),
                                 first_release_date=(df.distribution_date[r].iloc[0] if r.any() else None),
                                 months_until_oc_at_target=(int(df.t[ok].iloc[0]) if ok.any() else np.nan),
                                 residual_cash_next6=df.head(6).residual.sum(), residual_cash_remaining=df.residual.sum(),
                                 call_date=(df.distribution_date.iloc[-1] if df.called.iloc[-1] else None)))
for s, parts in mon.items():
    if parts:
        save(pd.concat(parts), period, f"proj_monthly_{s}.csv")
save(pd.DataFrame(deal_rows), period, "deal_outlook.csv")
save(pd.concat(pcf), period, "position_cashflows.csv")
po = pd.DataFrame(pos_rows)
save(po, period, "position_outlook.csv")
rr_ = pd.DataFrame(res_rows)
nt_ = pd.read_csv(out_dir(period) / "near_term_check_summary.csv", dtype={"deal": str})  # run 10_near_term_check.py first
nt6 = nt_[nt_.horizon_months == 6]
rr_["near_term_check_overstatement_pct_6m"] = rr_.deal.map(nt6[nt6.method == "runrate_cal"].set_index("deal").residual_err_pct_of_actual)
rr_["near_term_check_overstatement_pct_6m_uncalibrated"] = rr_.deal.map(nt6[nt6.method == "runrate"].set_index("deal").residual_err_pct_of_actual)
rr_["note"] = "Base = calibrated expected case. near_term_check_overstatement_pct_6m = mean (projected - actual) / actual 6-month residual cash when the calibrated base is run from each of the last origin months (positive = over-stated); _uncalibrated = same for the previous base; see near_term_check_summary.csv"
save(rr_, period, "residual_oc_release.csv")
# closed positions: cash received to date
pm = pd.read_csv(PROC / "position_monthly.csv", dtype={"deal": str})
cl = []
for _, p in pos[pos.closed].iterrows():
    g = pm[pm.position == p.position].sort_values("distribution_date")
    paid = g[g.end_balance_held < 1.0]
    cl.append(dict(position=p.position, deal=p.deal, cls=p.cls, status="closed", face_held=p.face_held_usd,
                   repaid_date=paid.distribution_date.iloc[0] if len(paid) else None, cum_cash_received=g.cum_cash_received.iloc[-1],
                   principal_received=g.principal_received.sum(), interest_received=g.interest_received.sum()))
save(pd.DataFrame(cl), period, "closed_positions.csv")
pd.set_option("display.width", 250, "display.max_columns", 40)
print(pd.DataFrame(deal_rows)[["deal", "scenario", "pool_after_6m", "net_losses_next6", "lifetime_cnl", "residual_cash_next6", "residual_cash_total", "months_to_end", "end_date", "called"]].round(4).to_string())
print(po[po.scenario.isin(["base", "downside", "severe"])][["position", "deal", "cls", "scenario", "total_cash_next6", "total_cash_to_end", "wal_years", "expected_payoff_date", "principal_loss"]].round(2).to_string())
print(pd.DataFrame(res_rows).to_string())
