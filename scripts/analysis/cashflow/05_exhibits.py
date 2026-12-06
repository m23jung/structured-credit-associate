"""Exhibit tables + exhibits.json for the app/deck, built from 01-04 outputs. Display tables only (no new model numbers).
Usage: .venv/bin/python scripts/analysis/cashflow/05_exhibits.py --period 2026-11"""
import json
from pathlib import Path
from proj import *

period = args_period()
T = out_dir(period)
S = "scripts/analysis/cashflow/05_exhibits.py"
rd = lambda n: pd.read_csv(T / n, dtype={"deal": str})
X = load_ctx(period)
pos = X["pos"].set_index("position")
po, be, dl, resr = rd("position_outlook.csv"), rd("breakeven.csv"), rd("deal_outlook.csv"), rd("residual_oc_release.csv")
life, calib, closed = rd("lifetime_cnl_methods.csv"), rd("calibration.csv"), rd("closed_positions.csv")
cf = rd("calibration_factor.csv")
F = cf[cf.selected == True].iloc[0]
ex = []


def add(id_, title, table, script, nature, scope, chart, takeaway, deck=False, **kw):
    ex.append(dict(id=id_, title=title, table="tables/" + table, script=script, nature=nature, scope=scope, chart=chart, deck=deck,
                   takeaway=takeaway, **kw))


label = lambda p: f"{pos.loc[p, 'deal']} {pos.loc[p, 'cls']}"
# 1. position outcome matrix (portfolio) -----------------------------------------------------------------------------------
m = po[po.scenario.isin(["base", "downside", "severe", "alt_method", "base_uncalibrated"])].copy()
m["status"] = "open"
m["label"] = m.position.map(label)
cl = closed.assign(label=closed.position.map(label), scenario="closed", status="closed", total_cash_to_end=closed.cum_cash_received,
                   principal_loss=0.0)
mm = pd.concat([m[["position", "label", "deal", "cls", "scenario", "status", "face_held", "total_cash_next6", "total_cash_to_end", "residual_cash_next6",
                    "wal_years", "expected_payoff_date", "principal_loss"]],
                cl[["position", "label", "deal", "cls", "scenario", "status", "face_held", "total_cash_to_end", "principal_loss", "repaid_date"]]
                .rename(columns={"repaid_date": "expected_payoff_date"})]).sort_values(["position", "scenario"])
mm.loc[mm.cls == "Residual", "principal_loss"] = np.nan  # residuals have no principal protection; n/a, not $0
save(mm, period, "ex_outcome_matrix.csv")
add("outlook_by_position", "Outlook by position: base, downside, severe (estimates; closed positions show cash received)", "ex_outcome_matrix.csv", S,
    "estimate", "portfolio", "table cols=label,scenario,total_cash_next6,total_cash_to_end,wal_years,expected_payoff_date,principal_loss",
    "No held note takes a principal loss in the base or downside case; the 2025-1 E takes one in the severe case, and the 2024-1 residual receives cash only late in the base case and none in the downside.", deck=True,
    column_nature={"face_held": "reported", "status": "reported"},
    format={"face_held": "usd", "total_cash_next6": "usd", "total_cash_to_end": "usd", "residual_cash_next6": "usd", "principal_loss": "usd", "wal_years": "num"})
# 2. break-even by held position (portfolio) -------------------------------------------------------------------------------
h = be[(be.variant == "base_rec") & be.held_position.notna() & be.metric.isin(["principal_loss", "residual_zero_call", "residual_half_call"])].copy()
h["position"] = h.held_position.astype(int)
h["label"] = h.position.map(label) + np.where(h.metric == "residual_half_call", " (cash halves)", np.where(h.metric == "residual_zero_call", " (cash zero)", ""))
h["status"] = np.where(h.breakeven_cnl.isna(), "no loss up to max_cnl_tested", "reached")
h["max_cnl_tested"] = h.max_cnl_tested.fillna(h.groupby("deal").max_cnl_tested.transform("max"))
h["is_lower_bound"] = h.breakeven_cnl.isna()
h["breakeven_multiple_lb"] = np.where(h.is_lower_bound, h.max_cnl_tested / h.base_lifetime_cnl, h.breakeven_multiple)
h["breakeven_cnl_lb"] = np.where(h.is_lower_bound, h.max_cnl_tested, h.breakeven_cnl)
save(h[["position", "label", "deal", "cls", "metric", "cnl_to_date", "base_lifetime_cnl", "breakeven_cnl", "breakeven_multiple", "headroom_cnl_pts",
        "loss_multiplier", "status", "max_cnl_tested", "is_lower_bound", "breakeven_multiple_lb", "breakeven_cnl_lb"]], period, "ex_breakeven_positions.csv")
add("breakeven_by_position", "Break-even lifetime CNL vs base projection, by held position (estimates)", "ex_breakeven_positions.csv", S, "estimate",
    "portfolio", "bar x=label y=breakeven_multiple_lb ref=1.0 flag=is_lower_bound",
    "The 2024-1 residual has the least room above the base lifetime CNL of any held position.", deck=True)
add("assumptions", "Scenario assumptions and calibrated parameters", "assumptions_table.csv", S, "estimate", "portfolio", "table",
    "Every projection rests on these stated assumptions; the clean-up call is assumed exercised in the base case.")
add("backtest", "Waterfall back-test: model vs reported (free-run from closing, actual collections); peers shown for context only", "backtest_summary.csv",
    "scripts/analysis/cashflow/01_backtest.py", "estimate", "portfolio",
    "bar x=deal y=max_abs_pct_notes_freerun,max_abs_pct_residual_month highlight=portfolio",
    "The four portfolio deals pass the pre-set tolerances; several 2022-2023 peers and the Class N deals (2026-1 to 2026-3) fail and are not projected.",
    column_nature={"cum_residual_reported": "reported", "cum_residual_model": "estimate", "max_abs_pct_notes_freerun": "proxy", "PASS": "proxy"})
hc_ = rd("hindcast_credibility.csv")
hc_ = hc_[hc_.subset == F["subset"]][["subset", "horizon_months", "method", "n", "mean_added_ratio", "median_added_ratio", "pooled_added_ratio", "fit_note"]]
save(hc_, period, "ex_hindcast_calibration.csv")
add("hindcast", "Hindcast on 2022-2023 deals, origins in October-December: predicted / actual CNL added, previous vs calibrated base (target 1.0)", "ex_hindcast_calibration.csv",
    "scripts/analysis/cashflow/07_hindcast.py", "estimate", "portfolio", "bar x=method y=mean_added_ratio series=horizon_months ref=1.0",
    "Every uncalibrated method under-predicted CNL added at the same ages; the calibrated run-rate is close to unbiased for October-December origins, in-sample and out-of-sample.")
# per deal -------------------------------------------------------------------------------------------------------------------
sc = ["base", "downside", "severe"]
for deal in X["live"]:
    parts = []
    for s in sc:
        d = pd.read_csv(T / f"proj_monthly_{s}.csv", dtype={"deal": str})
        parts.append(d[d.deal == deal])
    d = pd.concat(parts)
    cls_ = [c for c in d.columns if c.startswith("bal_")]
    lt = d[["scenario", "distribution_date", "months_seasoned", "pool_end", "notes_end", "oc", "oc_target", "residual", "cnl", "net_loss", "gross_co"]]
    save(lt, period, f"ex_{deal}_projection.csv")
    b = d[d.scenario == "base"][["distribution_date"] + cls_].melt("distribution_date", var_name="class", value_name="balance")
    b["class"] = b["class"].str.replace("bal_", "")
    save(b, period, f"ex_{deal}_class_balances_base.csv")
    e = be[(be.deal == deal) & (be.variant == "base_rec") & be.breakeven_cnl.notna()]
    cp = lt.pivot(index="distribution_date", columns="scenario", values="cnl").reset_index()
    cp = cp.melt("distribution_date", var_name="series", value_name="cnl")
    lines = [dict(distribution_date=cp.distribution_date.min(), series=f"break-even {r.cls} ({r.metric})", cnl=r.breakeven_cnl) for r in e.itertuples()] + \
            [dict(distribution_date=cp.distribution_date.max(), series=f"break-even {r.cls} ({r.metric})", cnl=r.breakeven_cnl) for r in e.itertuples()]
    save(pd.concat([cp, pd.DataFrame(lines)]), period, f"ex_{deal}_cnl_vs_breakeven.csv")
    lf = life[life.deal == deal].iloc[0]
    lm = pd.DataFrame([("cnl to date", lf.cnl_to_date), ("curve method, mature Annex A (to month 56)", lf.lifetime_cnl_curve_mature),
                       ("curve method, recent-regime shape (to month 56)", lf.lifetime_cnl_curve_base),
                       ("curve method, recent-regime shape incl. tail (alternative, scenario alt_method)", lf.lifetime_cnl_curve_base_incl_tail),
                       ("base: calibrated run-rate (expected case)", lf.lifetime_cnl_base_calibrated),
                       ("previous base: uncalibrated run-rate (scenario base_uncalibrated)", lf.lifetime_cnl_runrate),
                       ("downside", dl[(dl.deal == deal) & (dl.scenario == "downside_nocall")].lifetime_cnl.iloc[0]),
                       ("severe (no-call run)", dl[(dl.deal == deal) & (dl.scenario == "severe")].lifetime_cnl.iloc[0])], columns=["method", "lifetime_cnl"])
    save(lm, period, f"ex_{deal}_lifetime_cnl_methods.csv")
    sc_ = f"deal:{deal}"
    add(f"{deal}_cnl_vs_breakeven", f"{deal}: projected CNL path by scenario vs break-even lines (estimates)", f"ex_{deal}_cnl_vs_breakeven.csv", S, "estimate", sc_,
        "line x=distribution_date y=cnl series=series", "Break-even lines mark the lifetime CNL at which each class takes its first principal loss.")
    add(f"{deal}_oc_vs_target", f"{deal}: projected OC vs target, by scenario (estimates)", f"ex_{deal}_projection.csv", S, "estimate", sc_,
        "line x=distribution_date y=oc,oc_target series=scenario", "OC at or below target means residual cash is withheld and all excess cash pays down notes.")
    add(f"{deal}_class_balances", f"{deal}: projected note balances, base case (estimate)", f"ex_{deal}_class_balances_base.csv", S, "estimate", sc_,
        "area x=distribution_date y=balance series=class", "Sequential principal retires senior classes first; the junior classes stay outstanding longest.")
    add(f"{deal}_lifetime_cnl_methods", f"{deal}: lifetime CNL by method and scenario (estimates)", f"ex_{deal}_lifetime_cnl_methods.csv", S, "estimate", sc_,
        "bar x=method y=lifetime_cnl", "The base lifetime CNL is compared here with the alternative curve, run-rate and stress cases.")
    if deal in set(resr.deal):
        add(f"{deal}_residual_cash", f"{deal}: projected monthly residual cash, by scenario (estimate)", f"ex_{deal}_projection.csv", S, "estimate", sc_,
            "bar x=distribution_date y=residual series=scenario", "Residual cash resumes once OC reaches target; higher losses delay or remove it. The calibrated base still over-states residual cash in the near-term check (near_term_check_summary.csv).")
# residual OC gap (deal scope) ---
gp = rd("residual_gap_path.csv")
for d_ in sorted(gp.deal.unique()):
    save(gp[(gp.deal == d_) & gp.scenario.isin(["reported", "base", "downside", "severe", "alt_method"])][["scenario", "distribution_date", "oc_gap", "residual_cash", "oc", "oc_target"]], period, f"ex_{d_}_oc_gap.csv")
    add(f"{d_}_oc_gap", f"{d_}: OC minus target, reported history and projection by scenario (estimates; scenario 'reported' is actual)", f"ex_{d_}_oc_gap.csv", S, "estimate",
        f"deal:{d_}", "line x=distribution_date y=oc_gap series=scenario", "Residual cash resumes in the month the OC gap returns to zero; the calibrated base still over-states near-term residual cash in the back-check (near_term_check_summary.csv).",
        column_nature={"oc": "reported", "oc_target": "reported", "oc_gap": "reported", "residual_cash": "reported"})
# per position cashflows ------------------------------------------------------------------------------------------------------
pc = rd("position_cashflows.csv")
for p, g in pc.groupby("position"):
    g = g[g.scenario.isin(sc)]
    save(g[["scenario", "distribution_date", "interest", "principal", "residual_cash", "total_cash", "balance_end"]], period, f"ex_position{p}_cashflows.csv")
    add(f"position{p}_cashflows", f"{label(p)}: projected monthly cash by scenario (estimate)", f"ex_position{p}_cashflows.csv", S, "estimate", f"position:{p}",
        "bar x=distribution_date y=total_cash series=scenario", "Expected cash is shown per scenario; closed positions are reported separately as cash received.")
# per position break-even exhibits ---
for p in [2, 3, 4, 6, 7]:
    deal, k = pos.loc[p, "deal"], pos.loc[p, "cls"]
    e = be[(be.held_position == p) & (be.variant == "base_rec")]
    r0 = e.iloc[0]
    rows_ = [("CNL to date", r0.cnl_to_date), ("base lifetime CNL", r0.base_lifetime_cnl), ("downside lifetime CNL", r0.lifetime_cnl_downside), ("severe lifetime CNL", r0.lifetime_cnl_severe)]
    for r in e.itertuples():
        nm = {"principal_loss": "break-even: first $ principal loss", "residual_zero_call": "break-even: residual cash zero",
              "residual_half_call": "break-even: residual cash halves"}.get(r.metric)
        if nm and pd.notna(r.breakeven_cnl):
            rows_.append((nm, r.breakeven_cnl))
        elif nm:
            rows_.append((nm + " (not reached; max CNL tested)", r.max_cnl_tested))
    bt_ = pd.DataFrame(rows_, columns=["label", "cnl"])
    save(bt_, period, f"ex_position{p}_breakeven.csv")
    add(f"position{p}_breakeven", f"{label(p)}: break-even lifetime CNL vs base, downside and severe (estimates)", f"ex_position{p}_breakeven.csv", S, "estimate",
        f"position:{p}", "bar x=label y=cnl", "The break-even bar shows how far lifetime CNL can rise above the base before this position takes its first loss or loses its cash.")
# residual PV (illustrative) per residual position ---
pv = rd("residual_pv_illustrative.csv")
for p in [3, 7]:
    t_ = pv[(pv.position == p) & pv.scenario.isin(["base", "base_3m_window", "downside", "severe", "alt_method"])][["scenario", "hurdle_rate", "undiscounted_remaining", "pv_remaining"]]
    save(t_, period, f"ex_position{p}_pv.csv")
    add(f"position{p}_residual_pv", f"{label(p)}: remaining residual cash discounted at 10/15/20% hurdles, by scenario (illustrative estimate)", f"ex_position{p}_pv.csv", S, "estimate",
        f"position:{p}", "bar x=scenario y=pv_remaining series=hurdle_rate",
        "This is illustrative discounting of projected cash, not a price: the 3-month-window case shows how much of the value depends on the loss-rate window, and the hurdle rate is the PM's choice.",
        format={"hurdle_rate": "pct", "undiscounted_remaining": "usd", "pv_remaining": "usd"})
# residual run-rate window sensitivity per residual position ---
rw = rd("residual_runrate_window.csv")
for p in [3, 7]:
    t_ = rw[rw.deal == pos.loc[p, "deal"]][["trailing_window_months", "scenario", "monthly_gross_co_rate", "net_losses_next6", "months_until_residual_cash", "residual_cash_remaining"]]
    save(t_, period, f"ex_position{p}_runrate_window.csv")
    add(f"position{p}_runrate_window", f"{label(p)}: residual cash if the base loss rate uses the trailing 6, 3 or 1 month window (estimates)", f"ex_position{p}_runrate_window.csv", S, "estimate",
        f"position:{p}", "bar x=trailing_window_months y=residual_cash_remaining series=scenario",
        "A shorter loss-rate window raises projected losses, delays the first residual cash and lowers remaining cash; the 6-month window used in the base is the most favourable of the three for the residuals.",
        format={"monthly_gross_co_rate": "pct", "net_losses_next6": "usd", "months_until_residual_cash": "int", "residual_cash_remaining": "usd"})
# assumptions table -----------------------------------------------------------------------------------------------------------
a = [("remaining net losses (multiplier)", "1.00x calibrated run-rate (BASE = central expected case)", "1.25x of base", "1.50x of base"),
     ("loss level calibration (bias factor)", f"x{F.factor:.3f} on projected gross charge-offs in every month. Basis: hindcast on 2022-23 deals, {F['subset']}, {int(F.horizon_months)}-month horizon, n={int(F.n)}: sum(actual CNL added) / sum(predicted CNL added) of the deseasonalized run-rate (calibration_factor.csv)", "same factor, then x1.25", "same factor, then x1.5"),
     ("seasonal shape of projected losses", "Calendar-month level from collateral's seasonality_index.csv (median month-on-month change in annualized net loss rate, de-trended and cumulated). The trailing-6M run-rate is divided by its window's seasonal multiplier and each projected month takes its own (a level and timing effect, not total-preserving; justified by seasonal_origin_bias.csv)", "same", "same"),
     ("recovery rate on gross charge-offs", f"trailing 6M, lagged {LAG}M (per deal, see below)", "x0.8", "x0.8"),
     ("recovery lag (months)", f"{LAG} (assumption, a proxy: the monthly data cannot identify the lag and a cumulative fit prefers 0-1 months; sensitivity in lag_residual_delta.csv)", str(LAG + 1), str(LAG + 1)),
     ("previous base (scenarios base_uncalibrated, downside_uncalibrated, severe_uncalibrated)", "raw trailing-6M run-rate: no bias factor, no seasonal level. Kept for traceability; it under-predicted losses in the hindcast", "", ""),
     ("prepayment (SMM)", "calibrated last 3M, held constant", "same", "same"),
     ("interest yield", "current WA APR x trailing 3M realization", "same", "same"),
     ("clean-up call (5% of cutoff pool)", "exercised if it retires all notes (assumption; no-call sensitivities kept)", "same", "same (if it retires notes)"),
     ("loss timing curve (alternative only)", "ALTERNATIVE (scenario alt_method, uncalibrated) = Annex A recent-regime curve (2022-1..2023-1, to month 41) + mature tail, tail loss rate after month 56, scaled to CNL to date", "same", "same"),
     ("tail net loss rate after month 56 (monthly, on pool)", f"{TAIL:.6f}", "x multiplier", "x multiplier")]
at = pd.DataFrame(a, columns=["assumption", "base", "downside", "severe"])
cal = calib.melt("deal", var_name="assumption", value_name="value").assign(value=lambda x: x.value.astype(str))
cal = cal.pivot(index="assumption", columns="deal", values="value").reset_index()
at = pd.concat([at.assign(section="scenario"), cal.assign(section="calibrated per deal (estimate)")])
save(at, period, "assumptions_table.csv")
# step 1 and 2 of the Outlook page (tables from 11_collateral_outlook.py) ---------------------------------------------------
S11 = "scripts/analysis/cashflow/11_collateral_outlook.py"
add("collateral_outlook", "Collateral outlook, next 6 months vs last 6, base and downside (estimates; 60+ DQ direction is a seasonal proxy)", "collateral_outlook.csv", S11, "estimate", "portfolio",
    "table cols=deal,scenario,last6_net_loss,next6_net_loss,next6_vs_last6,last6_annualized_nl_rate,next6_annualized_nl_rate,dq60_now,dq60_proxy_after_6m,dq60_direction_next6",
    "Net losses fall in dollars in the base case only because the pools amortize: the annualized loss rate is higher than in the last 6 months, more so in the downside, and the 60+ DQ direction is a seasonal proxy, not a model output.",
    column_nature={"last6_net_loss": "reported", "last6_annualized_nl_rate": "reported", "dq60_start_last6": "reported", "dq60_now": "reported", "dq60_change_last6_actual": "reported",
                   "dq60_change_last6_seasonal_median": "proxy", "dq60_change_next6_seasonal_median": "proxy", "dq60_proxy_after_6m": "proxy", "dq60_direction_next6": "proxy", "pool_now": "reported"},
    format={"last6_net_loss": "usd", "next6_net_loss": "usd", "next6_vs_last6": "mult", "last6_annualized_nl_rate": "pct", "next6_annualized_nl_rate": "pct", "pool_now": "usd", "pool_after_6m": "usd",
            "dq60_start_last6": "pct", "dq60_now": "pct", "dq60_change_last6_actual": "pct", "dq60_change_last6_seasonal_median": "pct", "dq60_change_next6_seasonal_median": "pct", "dq60_proxy_after_6m": "pct"})
add("collateral_outlook_seasonal", "60+ DQ, seasonal proxy path (not a model output; projected losses have no seasonal shape)", "collateral_outlook_monthly.csv", S11, "proxy", "portfolio",
    "line x=distribution_date y=dq60_proxy_level series=deal", "The seasonal history points to 60+ DQ rising into early 2027 and easing from March; the projected losses carry a seasonal level from the same index.",
    column_nature={"seasonal_dq60_mom_median": "proxy", "seasonal_nl_rate_mom_median": "proxy", "dq60_proxy_level": "proxy", "seasonal_n_obs": "reported"},
    format={"net_loss": "usd", "pool_beg": "usd", "annualized_nl_rate": "pct", "seasonal_dq60_mom_median": "pct", "seasonal_nl_rate_mom_median": "pct", "dq60_proxy_level": "pct"})
add("hindcast_credibility", "Credibility: hindcast ratio of predicted to actual CNL added over 6 months (run-rate, portfolio ages 22/26/34)", "hindcast_credibility.csv", "scripts/analysis/cashflow/07_hindcast.py", "estimate",
    "portfolio", "table", "The calibrated base is close to unbiased for October-December origins (the current origin season), but overshoots for other origin months and under-predicts slightly at 12 months.")
add("deal_oc_es_path", "Per deal, next 6 months: OC vs target, excess spread vs net loss rate, first residual-cash month (estimates)", "deal_oc_es_path.csv", S11, "estimate", "portfolio",
    "line x=distribution_date y=oc_gap series=deal,scenario", "OC reaches its target first in the base case and later or not at all in the downside; excess spread must outrun annualized net losses for OC to rebuild.",
    format={"oc": "usd", "oc_target": "usd", "oc_gap": "usd", "residual_cash": "usd", "net_loss": "usd", "annualized_nl_rate": "pct", "excess_spread_annualized": "pct"})
add("deal_oc_summary", "Per deal after 6 months: OC vs target, excess spread vs net loss rate, first residual month; base and downside (estimates)", "deal_oc_es_summary.csv", S11, "estimate", "portfolio",
    "table cols=deal,scenario,oc_after_6m,oc_target_after_6m,oc_gap_after_6m,avg_excess_spread,avg_nl_rate,first_residual_month",
    "The 2024-1 OC stays below its target through the next 6 months in both cases; 2024-5 and 2025-1 are at target in the base case and 2024-5 slips just below it in the downside.",
    format={"oc_after_6m": "usd", "oc_target_after_6m": "usd", "oc_gap_after_6m": "usd", "avg_excess_spread": "pct", "avg_nl_rate": "pct"})
add("residual_release_timing", "Months until residual cash resumes and remaining residual cash, by deal and scenario (estimates)", "residual_oc_release.csv", "scripts/analysis/cashflow/09_residual_tables.py", "estimate",
    "portfolio", "table cols=deal,scenario,months_until_residual_cash,first_release_date,residual_cash_next6,residual_cash_remaining",
    "The 2025-1 residual cash resumes within the first month in the base case and the 2024-1 residual cash only after a long delay; the downside withholds 2025-1 cash for longer and 2024-1 cash entirely.",
    format={"oc_now": "usd", "oc_target_now": "usd", "residual_cash_next6": "usd", "residual_cash_remaining": "usd"})
# calibration workpapers (no section: Workpapers + scope Detail only)
add("calibration_factor", "Calibration of the base loss level: bias factor by hindcast subset, and the calibrated hindcast validation rows", "calibration_factor.csv", "scripts/analysis/cashflow/07_hindcast.py", "estimate", "portfolio", "table",
    "The selected factor is the hindcast ratio of actual to predicted CNL added for origins in the same season as the current distribution; other subsets are shown for comparison.")
add("seasonal_origin_bias", "Hindcast bias factor by origin month: raw run-rate vs total-preserving re-timing vs deseasonalized run-rate", "seasonal_origin_bias.csv", "scripts/analysis/cashflow/07_hindcast.py", "estimate", "portfolio",
    "line x=origin_month y=factor series=method", "The raw run-rate under-predicts most for origins in the second half of the year; deseasonalizing narrows the spread across origin months.")
add("calibration_effect_deal", "Calibration effect per deal: lifetime CNL, next-6-month losses and residual cash, previous vs calibrated base", "calibration_effect_deal.csv", "scripts/analysis/cashflow/12_calibration_effect.py", "estimate", "portfolio",
    "table", "Calibration raises projected lifetime CNL for every deal and lowers the residual cash that the base case expects.", format={"lifetime_cnl_before": "pct", "lifetime_cnl_after": "pct", "lifetime_cnl_change_pts": "pct"})
add("calibration_effect_position", "Calibration effect per position: cash, principal loss and break-even multiple, previous vs calibrated base", "calibration_effect_position.csv", "scripts/analysis/cashflow/12_calibration_effect.py", "estimate", "portfolio",
    "table", "Calibration leaves break-even CNLs unchanged but shrinks each break-even multiple because the base lifetime CNL is higher.")
add("near_term_check", "Near-term back-check from each of the last origin months: residual cash and net loss error, previous vs calibrated base", "near_term_check_summary.csv", "scripts/analysis/cashflow/10_near_term_check.py", "estimate", "portfolio",
    "table", "Calibration cuts the near-term over-statement of residual cash, but the 2025-1 base still under-predicts net losses in the back-check.")
# page placement tags ---------------------------------------------------------------------------------------------------------
TAG = {"collateral_outlook": ("outlook", 1), "collateral_outlook_seasonal": ("outlook", 3), "hindcast_credibility": ("outlook", 3),
       "deal_oc_es_path": ("outlook", 3), "deal_oc_summary": ("outlook", 1), "residual_release_timing": ("outlook", 3),
       "outlook_by_position": ("outlook", 1), "breakeven_by_position": ("outlook", 2), "assumptions": ("outlook", 3)}
for d_ in X["live"]:
    TAG[f"{d_}_oc_vs_target"] = ("deal", 1)
    TAG[f"{d_}_cnl_vs_breakeven"] = ("deal", 3)
    TAG[f"{d_}_oc_gap"] = ("deal", 2)
    TAG[f"{d_}_residual_cash"] = ("deal", 2)
for p_ in [2, 3, 4, 6, 7]:
    TAG[f"position{p_}_cashflows"] = ("position", 1)
    TAG[f"position{p_}_breakeven"] = ("position", 2)
for p_ in [3, 7]:
    TAG[f"position{p_}_residual_pv"] = ("position", 3)
    TAG[f"position{p_}_runrate_window"] = ("position", 3)
STEP = {"collateral_outlook": 1, "collateral_outlook_seasonal": 1, "hindcast_credibility": 1, "deal_oc_es_path": 2, "deal_oc_summary": 2, "residual_release_timing": 2,
        "outlook_by_position": 3, "breakeven_by_position": 3}  # no step (assumptions) = Detail block
USD = ["oc", "oc_target", "oc_gap", "residual", "residual_cash", "pool_end", "notes_end", "net_loss", "gross_co", "balance", "interest", "principal", "total_cash", "balance_end", "pv_remaining", "undiscounted_remaining"]
for e in ex:
    if e["id"] in TAG:
        e["section"], e["priority"] = TAG[e["id"]]
    if e["id"] in STEP:
        e["step"] = STEP[e["id"]]
    if e["scope"] != "portfolio" and "format" not in e:  # axis formats for deal/position charts
        cols = pd.read_csv(T / Path(e["table"]).name, nrows=0).columns
        f = {c: "usd" for c in cols if c in USD}
        f.update({c: "pct" for c in cols if c in ("cnl",)})
        if f:
            e["format"] = f
    if e["id"] == "outlook_by_position":
        e["headline"] = True
assert sum(bool(e.get("headline")) for e in ex) == 1
json.dump(ex, open(T.parent / "exhibits.json", "w"), indent=1)
print("wrote", (T.parent / "exhibits.json").relative_to(ROOT), len(ex), "exhibits")
