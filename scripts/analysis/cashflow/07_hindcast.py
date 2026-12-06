"""Hindcast of the loss methods on 2022-2023 deals: project CNL at origin age a (data up to a only; recent-regime curve built
leave-one-out), compare with actual CNL at a+6 and a+12. Origin ages 16-36 (portfolio ages 22, 26, 34 flagged). ESTIMATE quality check.
Pseudo out-of-sample: curve peers' later history is known (disclosed).

CALIBRATION (user decision 2026-12-06: base = central expected case). Two corrections to the raw trailing-6M run-rate, both measured here:
 1. Seasonal level ('deseason'): the run-rate is measured on a trailing 6-month window whose calendar months are seasonally low or high. We divide
    it by the window's mean seasonal multiplier and apply each projected month's multiplier (collateral's seasonality_index.csv, median month-on-month change
    in the annualized net loss rate by distribution month, de-trended and cumulated to a level; proj.season_levels). This is NOT total-preserving: it is
    a level correction that depends on the origin month. A total-preserving re-timing alternative ('timing') is tested alongside; seasonal_origin_bias.csv
    shows the bias by origin month for raw / timing / deseason (deseason halves the spread, so it is used).
 2. Bias factor f = sum(actual CNL added) / sum(predicted CNL added) over the SELECTED hindcast subset, using the deseasonalized run-rate; applied to every
    projected month of base (proj.set_cal).
Calibrated rows: runrate_cal = deseason + f (f fitted on the same deals: in-sample); runrate_cal_loo = f fitted on the OTHER deals (leave-one-deal-out);
runrate_cal_split = f fitted on 2022 deals only, tested on 2023 deals. Seasonal levels use all history (small look-ahead, disclosed).
Usage: .venv/bin/python scripts/analysis/cashflow/07_hindcast.py --period 2026-11"""
from proj import *

SELECTED = ("origin Oct-Dec, ages 16-36", 6)  # subset, horizon used for the factor: same season of origin as the current Nov-26 distribution
period = args_period()
X = load_ctx(period)
dm, dt_, dc = X["dm"], X["dt"], X["dc"]
cm_, _ = share_curve("mature")
lv = season_levels(period)
TEST = ["2022-1", "2022-2", "2022-3", "2022-4", "2022-5", "2022-6", "2023-1", "2023-2", "2023-3", "2023-4", "2023-5"]
rows, ctx = [], []


def row(deal, a, pc, h, k, df, full, act):
    pred = float(df.cnl.iloc[h - 1])
    ac = float(act.cnl_ratio.iloc[0])
    return dict(deal=deal, origin_age=a, origin_month=int(full[full.months_seasoned == a].distribution_date.dt.month.iloc[0]), portfolio_age=a in (22, 26, 34),
                horizon_months=h, method=k, cnl_at_origin=pc["cnl_td"], predicted_cnl=pred, actual_cnl=ac, error_pts=pred - ac,
                predicted_added_pts=pred - pc["cnl_td"], actual_added_pts=ac - pc["cnl_td"])


for deal in TEST:
    full = dm[dm.deal == deal]
    cv_loo, _ = share_curve("recent", exclude=(deal,))
    for a in range(16, 37):
        if full.months_seasoned.max() < a + 6:
            continue
        cut = dm[(dm.deal != deal) | (dm.months_seasoned <= a)]
        pc, P, st = calibrate(deal, cut, dt_, dc)
        ctx.append((deal, a, pc, P, st))
        runs = {"curve_recent_loo": project(pc, P, st, cv_loo["median"], "curve", call=False, max_m=14),
                "curve_mature": project(pc, P, st, cm_["median"], "curve", call=False, max_m=14),
                "runrate": project(pc, P, st, cm_["median"], "runrate", call=False, max_m=14),
                "runrate_timing": project(pc, P, st, cm_["median"], "runrate", call=False, max_m=14, season=lv),
                "runrate_ds": project(pc, P, st, cm_["median"], "runrate", call=False, max_m=14, season=lv, season_mode="deseason")}
        for h in (6, 12):
            act = full[full.months_seasoned == a + h]
            if act.empty:
                continue
            for k, df in runs.items():
                rows.append(row(deal, a, pc, h, k, df, full, act))
H = pd.DataFrame(rows)
H["added_ratio_pred_over_actual"] = H.predicted_added_pts / H.actual_added_pts
H["vintage"] = H.deal.str[:4]
oct_dec = H.origin_month.isin([10, 11, 12])


def sub_masks(h):
    od = h.origin_month.isin([10, 11, 12])
    return {"all origins, ages 16-36": h.index == h.index, "portfolio ages 22/26/34": h.portfolio_age,
            "portfolio age 22": h.origin_age == 22, "portfolio age 26": h.origin_age == 26, "portfolio age 34": h.origin_age == 34,
            "portfolio ages, 2022 deals only": h.portfolio_age & (h.vintage == "2022"), "portfolio ages, 2023 deals only": h.portfolio_age & (h.vintage == "2023"),
            "origin Oct-Dec, ages 16-36": od, "origin Oct-Dec, portfolio ages": od & h.portfolio_age, "origin Nov only": h.origin_month == 11,
            "origin Oct-Dec, 2022 deals": od & (h.vintage == "2022"), "origin Oct-Dec, 2023 deals": od & (h.vintage == "2023")}


def factor(h):  # actual/predicted CNL added, pooled
    return float(h.actual_added_pts.sum() / h.predicted_added_pts.sum())


# --- factor table ---
cal = []
for meth in ("runrate", "runrate_ds"):
    for hz in (6, 12):
        r = H[(H.method == meth) & (H.horizon_months == hz)]
        for nm, mk in sub_masks(r).items():
            g = r[mk]
            cal.append(dict(subset=nm, horizon_months=hz, n=len(g), mean_ratio_pred_over_actual=g.added_ratio_pred_over_actual.mean(), factor=factor(g),
                            factor_std_across_deals=float(g.groupby("deal").apply(factor).std()), method=meth, selected=(nm, hz, meth) == (*SELECTED, "runrate_ds")))
C = pd.DataFrame(cal)
sel = C[C.selected].iloc[0]
f = float(sel.factor)
C["note"] = np.where(C.selected, f"SELECTED: origin season matches the current Nov-26 distribution (hindcast bias depends strongly on the origin month, see seasonal_origin_bias.csv), n={int(sel.n)} origins over 11 deals, "
                     "6-month horizon (the outlook horizon). One portfolio-wide factor: per-age cells (n about 10) are too thin to separate from noise; the 12-month factor is shown for comparison. "
                     "Factor = sum(actual CNL added)/sum(predicted CNL added) with the deseasonalized run-rate; applied to remaining gross charge-offs in every projected month",
                     "comparison only")
# seasonal bias by origin month (justifies deseason over timing-only)
ob = []
for meth in ("runrate", "runrate_timing", "runrate_ds"):
    for hz in (6, 12):
        r = H[(H.method == meth) & (H.horizon_months == hz)]
        for om, g in r.groupby("origin_month"):
            ob.append(dict(method=meth, horizon_months=hz, origin_month=om, n=len(g), factor=factor(g)))
OB = pd.DataFrame(ob)
OB["factor_std_across_origin_months"] = OB.groupby(["method", "horizon_months"]).factor.transform("std")
save(OB, period, "seasonal_origin_bias.csv")

# --- calibrated reruns ---
fit = H[(H.method == "runrate_ds") & (H.horizon_months == SELECTED[1]) & sub_masks(H[(H.method == "runrate_ds") & (H.horizon_months == SELECTED[1])])[SELECTED[0]].reindex(H.index, fill_value=False)]
f22 = factor(fit[fit.vintage == "2022"])
rows2 = []
for deal, a, pc, P, st in ctx:
    full = dm[dm.deal == deal]
    f_loo = factor(fit[fit.deal != deal])
    runs = {"runrate_cal": project(pc, P, st, cm_["median"], "runrate", call=False, max_m=14, bias=f, season=lv, season_mode="deseason"),
            "runrate_cal_loo": project(pc, P, st, cm_["median"], "runrate", call=False, max_m=14, bias=f_loo, season=lv, season_mode="deseason")}
    if deal.startswith("2023"):
        runs["runrate_cal_split"] = project(pc, P, st, cm_["median"], "runrate", call=False, max_m=14, bias=f22, season=lv, season_mode="deseason")
    for h in (6, 12):
        act = full[full.months_seasoned == a + h]
        if act.empty:
            continue
        for k, df in runs.items():
            rows2.append(row(deal, a, pc, h, k, df, full, act))
H2_ = pd.DataFrame(rows2)
H2_["added_ratio_pred_over_actual"] = H2_.predicted_added_pts / H2_.actual_added_pts
H = pd.concat([H.drop(columns="vintage"), H2_], ignore_index=True)
H["origin_window"] = np.where(H.origin_month.isin([10, 11, 12]), "origin Oct-Dec", "other origin months")
H["subset"] = "all origins, ages 16-36"
save(H, period, "hindcast.csv")
H["vintage"] = H.deal.str[:4]
Hs = pd.concat([H[mk].assign(subset=nm) for nm, mk in sub_masks(H).items()])
S = Hs.groupby(["subset", "horizon_months", "method"]).agg(n=("error_pts", "size"), mean_error_pts=("error_pts", "mean"), mean_abs_error_pts=("error_pts", lambda x: x.abs().mean()),
                                                           mean_added_ratio=("added_ratio_pred_over_actual", "mean"), median_added_ratio=("added_ratio_pred_over_actual", "median"),
                                                           pred_sum=("predicted_added_pts", "sum"), act_sum=("actual_added_pts", "sum")).reset_index()
S["pooled_added_ratio"] = S.pred_sum / S.act_sum
S = S.drop(columns=["pred_sum", "act_sum"])
S["fit_note"] = S.method.map({"runrate_cal": "factor fitted on origin Oct-Dec hindcasts of the same 11 deals (in-sample for Oct-Dec origins)",
                              "runrate_cal_loo": "factor fitted on the other deals (leave-one-deal-out: out-of-sample for the deal)",
                              "runrate_cal_split": "factor fitted on 2022 deals, tested on 2023 deals (out-of-sample)",
                              "runrate_ds": "deseasonalized run-rate, no bias factor", "runrate_timing": "total-preserving seasonal re-timing, no bias factor"}).fillna("no calibration")
save(S, period, "hindcast_summary.csv")
for meth in ("runrate_cal", "runrate_cal_loo", "runrate_cal_split"):
    for nm, hz in [(SELECTED[0], 6), (SELECTED[0], 12), ("portfolio ages 22/26/34", 6), ("portfolio ages 22/26/34", 12), ("all origins, ages 16-36", 6), ("all origins, ages 16-36", 12)]:
        q = S[(S.subset == nm) & (S.horizon_months == hz) & (S.method == meth)]
        if len(q):
            q = q.iloc[0]
            C = pd.concat([C, pd.DataFrame([dict(subset=nm, horizon_months=hz, n=int(q.n), mean_ratio_pred_over_actual=q.mean_added_ratio, factor=np.nan, method=meth, selected=False,
                                                 note="validation row (" + q.fit_note + "): mean predicted/actual CNL added after calibration; target 1.0")])])
save(C, period, "calibration_factor.csv")
cr = S[(S.subset.isin([SELECTED[0], "portfolio ages 22/26/34", "all origins, ages 16-36"])) & S.horizon_months.isin([6, 12]) & S.method.isin(["runrate", "runrate_cal", "runrate_cal_loo", "runrate_cal_split"])].copy()
cr["note"] = "Mean predicted/actual CNL added on 2022-23 deals. runrate = previous (uncalibrated) base method; runrate_cal = calibrated base (deseasonalized + factor); see fit_note for in-sample vs out-of-sample. Target 1.0"
save(cr, period, "hindcast_credibility.csv")
pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 50)
print(C.drop(columns="note").round(4).to_string())
print(S[S.subset.isin([SELECTED[0], "portfolio ages 22/26/34", "all origins, ages 16-36"]) & S.method.str.startswith("runrate")].round(4).to_string())
print(OB.groupby(["method", "horizon_months"]).factor_std_across_origin_months.first())
