"""Writes findings/<period>/cashflow/memo.md (<= 900 words) from the saved tables; every number is read from a table.
Usage: .venv/bin/python scripts/analysis/cashflow/06_memo.py --period 2026-11"""
from proj import *

period = args_period()
T = out_dir(period)
rd = lambda n: pd.read_csv(T / n, dtype={"deal": str})
bt, dl, po, be = rd("backtest_summary.csv"), rd("deal_outlook.csv"), rd("position_outlook.csv"), rd("breakeven.csv")
life, resr, cl, rem, hs, lag = rd("lifetime_cnl_methods.csv"), rd("residual_oc_release.csv"), rd("closed_positions.csv"), rd("remaining_losses.csv"), rd("hindcast_summary.csv"), rd("lag_residual_delta.csv")
X = load_ctx(period)
pos = X["pos"].set_index("position")
m = lambda v: f"${v / 1e6:,.1f}m"
p1 = lambda v: f"{v * 100:.1f}%"
p2 = lambda v: f"{v * 100:.2f}%"
x1 = lambda v: "n/r" if pd.isna(v) else f"{v:.1f}x"
lab = lambda p: f"{pos.loc[p, 'deal']} {pos.loc[p, 'cls']}"
g = lambda d, s, c: dl[(dl.deal == d) & (dl.scenario == s)][c].iloc[0]
Pf = bt[bt.portfolio]
L = []
w = L.append
w(f"# Cash-flow outlook, {period} (Nov-26 distribution, Oct-26 collections). ESTIMATES, not reported figures")
w("")
w(f"**Back-test passed first.** Run from closing on actual pool balances and cash, the waterfall reproduces reported note balances and OC within {p2(Pf.max_abs_pct_notes_freerun.max())} of original pool in all four portfolio deals; "
  f"worst monthly residual-cash error {p2(Pf.max_abs_pct_residual_month.max())}; cumulative residual within {p2(Pf.cum_residual_err_pct.abs().max())} of reported. [src: scripts/analysis/cashflow/01_backtest.py -> findings/{period}/cashflow/tables/backtest_summary.csv]")
w("")
cf, hc, nt, ce, cp = rd("calibration_factor.csv"), rd("hindcast_credibility.csv"), rd("near_term_check_summary.csv"), rd("calibration_effect_deal.csv"), rd("calibration_effect_position.csv")
co, esp = rd("collateral_outlook.csv"), rd("deal_oc_es_path.csv")
cm_ = rd("collateral_outlook_monthly.csv")
c = lambda d, s_, col: co[(co.deal == d) & (co.scenario == s_)][col].iloc[0]
pp = lambda v: f"{v * 100:+.1f} pts"
F = cf[cf.selected == True].iloc[0]
hn = rd("hindcast.csv").deal.nunique()
hq = lambda sub, hz, meth: hc[(hc.subset == sub) & (hc.horizon_months == hz) & (hc.method == meth)].mean_added_ratio.iloc[0]
w("## Base case = calibrated expected case (change of 2026-12-06)")
w(f"The base was the raw trailing-6M run-rate and under-predicted losses in the hindcast (2022-23 deals). It now carries (1) a **bias factor of {F.factor:.3f}x** on projected gross charge-offs, fitted as sum(actual)/sum(predicted) CNL added over "
  f"{int(F.n)} hindcast origins in October-December (same season as this Nov-26 distribution), 6-month horizon, {hn} deals; and (2) a **seasonal level**: the run-rate is deseasonalized for its trailing 6-month window and each projected month takes collateral's seasonal multiplier "
  "(a level effect, not total-preserving; it halves the spread of the bias across origin months). A single portfolio-wide factor is used because per-age and per-vintage cells are too thin; the factor by subset is in calibration_factor.csv. "
  f"[src: scripts/analysis/cashflow/07_hindcast.py -> findings/{period}/cashflow/tables/calibration_factor.csv, seasonal_origin_bias.csv]")
w("")
sub = F["subset"]
w(f"**Validation (predicted/actual CNL added, target 1.0), origins Oct-Dec, 6m / 12m:** previous base {hq(sub,6,'runrate'):.2f} / {hq(sub,12,'runrate'):.2f}; calibrated, factor fitted on the same deals (in-sample) {hq(sub,6,'runrate_cal'):.2f} / {hq(sub,12,'runrate_cal'):.2f}; "
  f"leave-one-deal-out {hq(sub,6,'runrate_cal_loo'):.2f} / {hq(sub,12,'runrate_cal_loo'):.2f}; fitted on 2022 deals, tested on 2023 deals {hq(sub,6,'runrate_cal_split'):.2f} / {hq(sub,12,'runrate_cal_split'):.2f}. "
  f"Not unbiased everywhere: for all origin months the calibrated 6-month ratio is {hq('all origins, ages 16-36',6,'runrate_cal'):.2f} (it overshoots outside Oct-Dec) and at 12 months the Oct-Dec ratio is still below 1. [src: scripts/analysis/cashflow/07_hindcast.py -> findings/{period}/cashflow/tables/hindcast_credibility.csv]")
n6 = nt[nt.horizon_months == 6].set_index(["deal", "method"])
w("**Near-term back-check on the live residual deals (6-month residual cash error, previous -> calibrated; net loss error):** " +
  "; ".join(f"{d} {p1(n6.loc[(d,'runrate'),'residual_err_pct_of_actual'])} -> {p1(n6.loc[(d,'runrate_cal'),'residual_err_pct_of_actual'])} (net loss {p1(n6.loc[(d,'runrate'),'net_loss_err_pct_of_actual'])} -> {p1(n6.loc[(d,'runrate_cal'),'net_loss_err_pct_of_actual'])})" for d in ("2024-1", "2025-1")) +
  ". Residual cash is still over-stated, and 2025-1 net losses are still under-stated: the factor comes from 2022-23 deals and does not capture a deal-specific deterioration. [src: scripts/analysis/cashflow/10_near_term_check.py -> findings/%s/cashflow/tables/near_term_check_summary.csv]" % period)
w("")
w("## Step 1. What we expect for the collateral, next 6 months (Dec-26 to May-27 distributions; estimate)")
w("| Deal | Net loss last 6 (actual) | Next 6 base / downside | Annualized net loss rate: last 6 / next 6 base / downside | 60+ DQ now (Oct-26 collections) | 60+ DQ proxy after 6 months |")
w("|---|---|---|---|---|---|")
for d in X["live"]:
    w(f"| {d} | {m(c(d,'base','last6_net_loss'))} | {m(c(d,'base','next6_net_loss'))} / {m(c(d,'downside','next6_net_loss'))} | {p1(c(d,'base','last6_annualized_nl_rate'))} / {p1(c(d,'base','next6_annualized_nl_rate'))} / {p1(c(d,'downside','next6_annualized_nl_rate'))} | {p1(c(d,'base','dq60_now'))} | {p1(c(d,'base','dq60_proxy_after_6m'))} |")
w(f"[src: scripts/analysis/cashflow/11_collateral_outlook.py -> findings/{period}/cashflow/tables/collateral_outlook.csv]")
w("")
sq = cm_[(cm_.deal == X['live'][0]) & (cm_.scenario == 'base')]
w("**60+ DQ direction is a proxy, not a model output** (no delinquency module; base and downside share it). It is the current level plus the historical median monthly change by calendar month across shelf deals (collateral's seasonality_index; month = distribution month): "
  + ", ".join(f"{pd.Timestamp(r.distribution_date).strftime('%b-%y')} {pp(r.seasonal_dq60_mom_median)}" for r in sq.itertuples()) +
  ", i.e. worse into the winter, relief from March. "
  f"[src: scripts/analysis/cashflow/11_collateral_outlook.py -> findings/{period}/cashflow/tables/collateral_outlook_monthly.csv]")
w("")
w("## Step 2. What it does to each deal (estimate)")
w("| Deal | OC after 6m vs target, base | OC after 6m vs target, downside | Excess spread vs net loss rate, 6m average, base | First residual cash, base / downside |")
w("|---|---|---|---|---|")
sm = rd("deal_oc_es_summary.csv")
q = lambda d, s_: sm[(sm.deal == d) & (sm.scenario == s_)].iloc[0]
ocs = lambda d, s_: f"{m(q(d, s_).oc_after_6m)} vs {m(q(d, s_).oc_target_after_6m)}"
fr = lambda d, s_: "none in 6m" if pd.isna(q(d, s_).first_residual_month) else pd.Timestamp(q(d, s_).first_residual_month).strftime("%b-%y")
for d in X["live"]:
    w(f"| {d} | {ocs(d,'base')} | {ocs(d,'downside')} | {p1(q(d,'base').avg_excess_spread)} vs {p1(q(d,'base').avg_nl_rate)} | {fr(d,'base')} / {fr(d,'downside')} |")
w(f"[src: scripts/analysis/cashflow/11_collateral_outlook.py -> findings/{period}/cashflow/tables/deal_oc_es_summary.csv]")
w("")
w("## Next 6 months by deal: pool, loss and lifetime CNL (Dec-26 to May-27 distributions; supports steps 1 and 2)")
w("| Deal | Pool now / after 6 months | Net losses next 6 months, base / downside (last 6 actual) | CNL to date | Lifetime CNL base / downside / severe (previous base in brackets) |")
w("|---|---|---|---|---|")
for d in X["live"]:
    a6 = life[life.deal == d].net_losses_last6_actual.iloc[0]
    w(f"| {d} | {m(g(d,'base','pool_now'))} / {m(g(d,'base','pool_after_6m'))} | {m(g(d,'base','net_losses_next6'))} / {m(g(d,'downside','net_losses_next6'))} ({m(a6)}) | {p1(g(d,'base','cnl_to_date'))} | "
      f"{p1(g(d,'base_nocall','lifetime_cnl'))} / {p1(g(d,'downside_nocall','lifetime_cnl'))} / {p1(rem[(rem.deal==d)&(rem.scenario=='severe')].lifetime_cnl.iloc[0])} ({p1(ce[(ce.deal==d)&(ce.scenario=='base')].lifetime_cnl_before.iloc[0])} / {p1(ce[(ce.deal==d)&(ce.scenario=='downside')].lifetime_cnl_before.iloc[0])} / {p1(ce[(ce.deal==d)&(ce.scenario=='severe')].lifetime_cnl_before.iloc[0])}) |")
w(f"[src: scripts/analysis/cashflow/03_projections.py -> findings/{period}/cashflow/tables/deal_outlook.csv; 04_breakeven.py -> tables/remaining_losses.csv; 02_loss_curves.py -> tables/lifetime_cnl_methods.csv (net_losses_last6_actual); 12_calibration_effect.py -> tables/calibration_effect_deal.csv]")
w("")
w("## Step 3. What it means per position: 6-month cash, payoff, break-even (first $ of principal loss)")
w("| Position | Base / downside cash, 6 months | Base WAL, payoff | Principal loss (or remaining cash) base / down / severe | Break-even CNL vs base lifetime | Multiple (previous) |")
w("|---|---|---|---|---|---|")
for p in sorted(po.position.unique()):
    q = po[po.position == p].set_index("scenario")
    if pos.loc[p, "cls"] == "Residual":
        e = be[(be.held_position == p) & (be.variant == "base_rec") & (be.metric == "residual_zero_call")].iloc[0]
        e2 = be[(be.held_position == p) & (be.variant == "base_rec") & (be.metric == "residual_half_call")].iloc[0]
        bes, mult = f"cash zero {p1(e.breakeven_cnl)}; cash halves {p1(e2.breakeven_cnl)}; base {p1(e.base_lifetime_cnl)}", f"{x1(e.breakeven_multiple)} / {x1(e2.breakeven_multiple)} ({x1(cp[cp.position == p].breakeven_multiple_before.iloc[0])} zero)"
        wal = f"end {q.loc['base','expected_payoff_date']}"
        lossc = f"remaining cash {m(q.loc['base','total_cash_to_end'])} / {m(q.loc['downside','total_cash_to_end'])} / {m(q.loc['severe','total_cash_to_end'])}"
    else:
        e = be[(be.held_position == p) & (be.variant == "base_rec") & (be.metric == "principal_loss")].iloc[0]
        bes = f"{p1(e.breakeven_cnl)}; base {p1(e.base_lifetime_cnl)}" if pd.notna(e.breakeven_cnl) else f"none up to {p1(e.max_cnl_tested)}; base {p1(e.base_lifetime_cnl)}"
        mult = f"{x1(e.breakeven_multiple)} ({x1(cp[cp.position == p].breakeven_multiple_before.iloc[0])})"
        wal = f"{q.loc['base','wal_years']:.1f}y, {q.loc['base','expected_payoff_date']}"
        lossc = f"{m(q.loc['base','principal_loss'])} / {m(q.loc['downside','principal_loss'])} / {m(q.loc['severe','principal_loss'])}"
    w(f"| #{p} {lab(p)} | {m(q.loc['base','total_cash_next6'])} / {m(q.loc['downside','total_cash_next6'])} | {wal} | {lossc} | {bes} | {mult} |")
for r in cl.itertuples():
    w(f"| #{r.position} {lab(r.position)} | closed: repaid {r.repaid_date}; cash received {m(r.cum_cash_received)} | | | | |")
w(f"[src: scripts/analysis/cashflow/03_projections.py -> findings/{period}/cashflow/tables/position_outlook.csv, closed_positions.csv; 04_breakeven.py -> tables/breakeven.csv] n/r = not reached.")
w("")
w("Residual release timing and remaining cash by scenario: tables/residual_oc_release.csv, residual_gap_path.csv.")
w("")
w("## Previous base and alternative")
al_ = life.set_index("deal")
w("Lifetime CNL, calibrated base vs previous (raw run-rate) vs curve alternative (alt_method, uncalibrated): " +
  "; ".join(f"{d} {p1(al_.loc[d,'lifetime_cnl_base_calibrated'])} vs {p1(al_.loc[d,'lifetime_cnl_runrate'])} vs {p1(al_.loc[d,'lifetime_cnl_curve_base_incl_tail'])}" for d in X["live"]) +
  ". Next-six-month losses as a share of the last six months, calibrated base vs peers' range at the same age: " +
  "; ".join(f"{d} {al_.loc[d,'next6_over_last6_base_calibrated']:.2f} ({al_.loc[d,'peer_next6_over_last6_min']:.2f} to {al_.loc[d,'peer_next6_over_last6_max']:.2f})" for d in X["live"]) + ". " +
  f"Recovery lag (assumed {LAG} month, not identifiable from monthly data): moving it to 3 months changes 2024-1 residual remaining cash by {m(-lag[lag.deal=='2024-1'].change_lag1_vs_lag3.iloc[0])}.")
w(f"[src: scripts/analysis/cashflow/02_loss_curves.py -> findings/{period}/cashflow/tables/lifetime_cnl_methods.csv; 08_lag_check.py -> tables/lag_residual_delta.csv]")
w("")
rc, rs = rd("recovery_stress_calibration.csv").set_index("item").value, rd("recovery_sensitivity_summary.csv")
sv = lambda lab, sc, met, col: rs[(rs.label == lab) & (rs.scenario == sc) & (rs.metric == met)][col].iloc[0]
w("## Sensitivity (NOT adopted): recovery stress tested against Exeter history")
w(f"Recovery rate (trailing-6M proceeds / lagged gross charge-offs) relative to the cross-deal median at the same age, {int(rc['n_deal_age_observations'])} deal-ages: 25th percentile {rc['ratio_p25']:.2f}x, 5th percentile {rc['ratio_p05']:.2f}x, minimum {rc['ratio_min']:.2f}x "
  f"(one deal, 2023-1, so the 5th percentile is used for severe). The current stress is {SCEN['downside']['rec_mult']:.1f}x applied to each deal's own rate, which for the live deals equals "
  + ", ".join(f"{d} {rc[d + '_x0.8_stress_vs_median']:.2f}x" for d in X["live"]) + " of the median: for 2024-1 that is below the history's 5th percentile, for the other two it sits between the 5th and 25th percentiles. The lag (two months) is judgement and unchanged. "
  f"With data-based multipliers (downside_recsens {rc['ratio_p25']:.2f}x, severe_recsens {rc['ratio_p05']:.2f}x; loss multipliers unchanged): 2025-1 E severe principal loss {m(sv('#2 2025-1 E','severe','principal_loss','current_value'))} -> {m(sv('#2 2025-1 E','severe','principal_loss','sensitivity_value'))}; "
  f"2025-1 residual remaining cash downside {m(sv('#3 2025-1 Residual','downside','total_cash_to_end','current_value'))} -> {m(sv('#3 2025-1 Residual','downside','total_cash_to_end','sensitivity_value'))}, severe {m(sv('#3 2025-1 Residual','severe','total_cash_to_end','current_value'))} -> {m(sv('#3 2025-1 Residual','severe','total_cash_to_end','sensitivity_value'))}; "
  f"2024-1 residual stays at {m(sv('#7 2024-1 Residual','downside','total_cash_to_end','sensitivity_value'))} in the downside. Downside-recovery break-even multiples move little: "
  + "; ".join(f"{l} {x1(sv(l,'watch_downside',mt,'current_value'))} -> {x1(sv(l,'watch_downside',mt,'sensitivity_value'))}" for l, mt in [("#6 2024-1 D", "breakeven_principal_loss_multiple"), ("#7 2024-1 Residual", "breakeven_residual_zero_call_multiple"), ("#2 2025-1 E", "breakeven_principal_loss_multiple"), ("#3 2025-1 Residual", "breakeven_residual_zero_call_multiple")]) + ". "
  f"[src: scripts/analysis/cashflow/13_recovery_stress_sensitivity.py -> findings/{period}/cashflow/tables/recovery_stress_calibration.csv, recovery_sensitivity_summary.csv]")
w("")
w("## Assumptions and limitations")
w("Assumptions: see tables/assumptions_table.csv. **The clean-up call (5% of cutoff pool) is assumed exercised in the base case**, at par and only if it retires all notes. Downside: remaining losses x1.25, recoveries x0.8, one month slower; severe: x1.5 with the same recovery stress.")
bf = bt[~bt.PASS].deal.tolist()
w(f"- Estimates, not reported results. Pool modelled in aggregate (constant prepayment speed, one WA term); no roll rates or extensions.")
w(f"- **Peers failing the back-test, not used for any projection:** {', '.join(bf)}. The 2022-2023 deals miss the note/OC tolerance; 2026-1 to 2026-3 miss on residual because Class N cash is paid while OC is below target and Class N is not modelled. [src: scripts/analysis/cashflow/01_backtest.py -> findings/{period}/cashflow/tables/backtest_summary.csv]")
w("- **Residual cash is a thin margin between large flows**, so a few points of loss error move it a lot (the 2024-1 base residual cash is small and its break-even multiple sits just above the base); lead residual decisions with the downside and the run-rate-window sensitivity (residual_runrate_window.csv).")
w("- The calibration factor is fitted on 2022-23 deals and is applied flat to every projected month; later 12-month hindcast ratios stay below 1, so late-life losses may still be under-stated. Seasonal levels use all history (small look-ahead).")
w("- Interest shortfall never appears before principal loss in the model (n/r). Loss curve is a Annex A shape scaled to CNL to date; the run-rate alternative cannot see a turn in the trend.")
open(T.parent / "memo.md", "w").write("\n".join(L) + "\n")
print("wrote findings/%s/cashflow/memo.md" % period, len(" ".join(L).split()), "words")
