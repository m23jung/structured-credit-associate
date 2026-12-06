"""SENSITIVITY (not adopted): test the recovery stress (x0.8, +1 month lag) against Exeter history. ESTIMATES.
Recovery rate = trailing-6M net liquidation proceeds / trailing-6M gross charge-offs lagged one month (the model's rho definition) per deal and age.
Ratio = deal's rate / cross-deal median at the same months_seasoned, over ages 20+ where >= MIN_DEALS deals report (the median is meaningless on fewer).
Downside multiplier = 25th percentile of the ratio; severe = 5th percentile (the minimum belongs to a single deal, 2023-1, whose low ratio persists across consecutive
ages, so it is one observation not a tail; both are written out). Lag stays at +1 month (2 months in total) for both: judgement, not data-identified.
Reruns downside/severe with these multipliers as NEW scenarios downside_recsens / severe_recsens; nothing in the existing scenarios changes.
Break-even 'watch lines' = break-even CNL / multiple under the downside recovery variant (as 04_breakeven.py 'dsrec'), recomputed with the sensitivity multiplier.
Usage: .venv/bin/python scripts/analysis/cashflow/13_recovery_stress_sensitivity.py --period 2026-11"""
from proj import *

MIN_DEALS, MIN_AGE = 5, 20
period = args_period()
X = load_ctx(period)
dm, pos, cv = X["dm"], X["pos"], X["curve"]
# --- calibration from the 25-deal history ---
rows = []
for deal, g in dm.sort_values(["deal", "distribution_date"]).groupby("deal"):
    g = g.reset_index(drop=True)
    rho = g.net_liquidation_proceeds.rolling(6).sum() / g.gross_chargeoffs.shift(1).rolling(6).sum()
    rows += [dict(deal=deal, age=int(a), rho6=r) for a, r in zip(g.months_seasoned, rho) if pd.notna(r)]
R = pd.DataFrame(rows)
R["n_deals_at_age"] = R.groupby("age").deal.transform("count")
R["median_at_age"] = R.groupby("age").rho6.transform("median")
R["ratio"] = R.rho6 / R.median_at_age
U = R[(R.age >= MIN_AGE) & (R.n_deals_at_age >= MIN_DEALS)]
q = U.ratio.quantile([0, 0.05, 0.25, 0.5])
m_down, m_sev = float(q[0.25]), float(q[0.05])
worst = U.loc[U.ratio.idxmin()]
cal = [dict(item="ratio_min", value=q[0], note=f"worst deal-age {worst.deal} at age {worst.age}; this deal's ratio stays low across consecutive ages (single-deal outlier)"),
       dict(item="ratio_p05", value=q[0.05], note="SEVERE multiplier (5th percentile)"), dict(item="ratio_p25", value=q[0.25], note="DOWNSIDE multiplier (25th percentile)"),
       dict(item="ratio_median", value=q[0.5], note=""), dict(item="n_deal_age_observations", value=len(U), note=f"ages {int(U.age.min())}-{int(U.age.max())}, >= {MIN_DEALS} deals per age, {U.deal.nunique()} deals"),
       dict(item="current_downside_multiplier", value=SCEN["downside"]["rec_mult"], note="judgement; applied to each deal's OWN trailing rate"),
       dict(item="current_severe_multiplier", value=SCEN["severe"]["rec_mult"], note="judgement"),
       dict(item="lag_months_total_downside_and_severe", value=LAG + 1, note="judgement (recovery lag assumed 1 + 1 stress month); not identifiable from monthly data")]
for d in X["live"]:
    last = R[R.deal == d].sort_values("age").iloc[-1]
    cal.append(dict(item=f"{d}_current_rate_vs_median", value=last.ratio, note=f"{d} trailing-6M recovery rate / cross-deal median at age {last.age} ({int(last.n_deals_at_age)} deals); x0.8 of the own rate = this ratio x 0.8"))
    cal.append(dict(item=f"{d}_x0.8_stress_vs_median", value=0.8 * last.ratio, note="what the current stress implies relative to the cross-deal median"))
save(pd.DataFrame(cal), period, "recovery_stress_calibration.csv")
ratio_tbl = U.groupby("age").ratio.agg(n="count", min="min", p05=lambda s: s.quantile(.05), p25=lambda s: s.quantile(.25), median="median").reset_index()
save(ratio_tbl, period, "recovery_stress_ratio_by_age.csv")

# --- scenarios ---
def kw(name, rec):
    k = dict(SCEN[name])
    k["rec_mult"] = rec
    return k


S = {"downside": ("downside", SCEN["downside"]["rec_mult"]), "downside_recsens": ("downside", m_down),
     "severe": ("severe", SCEN["severe"]["rec_mult"]), "severe_recsens": ("severe", m_sev)}
out, mon = [], []
for deal in X["live"]:
    pc, P, st = calibrate(deal, dm, X["dt"], X["dc"])
    runs = {}
    for nm, (base_nm, rec) in S.items():
        for call in (True, False):
            k = kw(base_nm, rec)
            k["call"] = call
            df = project(pc, P, st, cv["median"], BASE_METHOD, **k)
            runs[(nm, call)] = df
            if call and nm.endswith("recsens"):
                mon.append(df.assign(deal=deal, scenario=nm))
        d_ = {}
        for call in (True, False):
            df = runs[(nm, call)]
            out.append(dict(level="deal", entity=deal, label=deal, scenario=nm, metric="lifetime_cnl_" + ("call" if call else "nocall"), value=float(df.cnl.iloc[-1])))
        df = runs[(nm, True)]
        out.append(dict(level="deal", entity=deal, label=deal, scenario=nm, metric="residual_cash_next6", value=float(df.head(6).residual.sum())))
        for _, p in pos[(pos.deal == deal) & (~pos.closed)].iterrows():
            k_, sh = p.cls, p.share
            if k_ == "Residual":
                cash, loss = df.residual * sh, 0.0
            else:
                cash = (df["int_" + k_] + df["prin_" + k_]) * sh
                loss = float(df["bal_" + k_].iloc[-1] * sh) if not df.called.iloc[-1] else 0.0
            lab = f"#{p.position} {deal} {k_}"
            for met, v in [("total_cash_next6", cash.head(6).sum()), ("total_cash_to_end", cash.sum()), ("principal_loss", loss if k_ != "Residual" else np.nan)]:
                out.append(dict(level="position", entity=str(p.position), label=lab, scenario=nm, metric=met, value=float(v)))
# break-even under downside-type recoveries (current x0.8 vs sensitivity), relative to the calibrated base lifetime CNL
def bisect(pred, hi=8.0, tol=2e-4):
    if pred(1.0):
        return 1.0
    if not pred(hi):
        return np.nan
    lo = 1.0
    while hi - lo > tol:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if pred(mid) else (mid, hi)
    return hi


for deal in X["live"]:
    pc, P, st = calibrate(deal, dm, X["dm"].pipe(lambda x: X["dt"]), X["dc"]) if False else calibrate(deal, dm, X["dt"], X["dc"])
    base_life = float(project(pc, P, st, cv["median"], BASE_METHOD, **SCEN["base_nocall"]).cnl.iloc[-1])
    for tag, rec in [("current_x0.8", SCEN["downside"]["rec_mult"]), ("recsens_downside", m_down), ("recsens_severe", m_sev)]:
        cache = {}

        def run(m, call=False):
            if (round(m, 6), call) not in cache:
                cache[(round(m, 6), call)] = project(pc, P, st, cv["median"], BASE_METHOD, loss_mult=m, call=call, rec_mult=rec, lag_add=1, bias=SCEN["base"]["bias"],
                                                     season=SCEN["base"]["season"], season_mode=SCEN["base"]["season_mode"])
            return cache[(round(m, 6), call)]
        for _, p in pos[(pos.deal == deal) & (~pos.closed)].iterrows():
            if p.cls == "Residual":
                mm = bisect(lambda m: run(m, True).residual.sum() < 1.0)
                metric = "breakeven_residual_zero_call"
            else:
                mm = bisect(lambda m: run(m)["bal_" + p.cls].iloc[-1] > 1.0)
                metric = "breakeven_principal_loss"
            cnl = float(run(mm, p.cls == "Residual").cnl.iloc[-1]) if mm == mm else np.nan
            lab = f"#{p.position} {deal} {p.cls}"
            for met, v in [(metric + "_cnl", cnl), (metric + "_multiple", cnl / base_life if cnl == cnl else np.nan), (metric + "_loss_multiplier", mm)]:
                out.append(dict(level="position", entity=str(p.position), label=lab, scenario="watch_" + tag, metric=met, value=v))
O = pd.DataFrame(out)
save(pd.concat(mon), period, "proj_monthly_recsens.csv")
# summary: current next to sensitivity
pairs = [("downside", "downside", "downside_recsens"), ("severe", "severe", "severe_recsens"),
         ("watch_downside", "watch_current_x0.8", "watch_recsens_downside"), ("watch_severe", "watch_current_x0.8", "watch_recsens_severe")]
key = ["level", "entity", "label", "metric"]
parts = []
for nm, c_, s_ in pairs:
    m_ = O[O.scenario == c_][key + ["value"]].merge(O[O.scenario == s_][key + ["value"]], on=key, suffixes=("_cur", "_sens"))
    parts.append(m_.assign(scenario=nm))
W = pd.concat(parts).rename(columns={"value_cur": "current_value", "value_sens": "sensitivity_value"})
W["change"] = W.sensitivity_value - W.current_value
W["downside_multiplier_current"], W["downside_multiplier_sens"] = SCEN["downside"]["rec_mult"], m_down
W["severe_multiplier_current"], W["severe_multiplier_sens"] = SCEN["severe"]["rec_mult"], m_sev
W["note"] = "SENSITIVITY, not adopted. Recovery multipliers from history (recovery_stress_calibration.csv); lag +1 month kept (judgement). watch = break-even under downside-type recoveries; watch_severe pairs current x0.8 with the severe-sensitivity multiplier"
save(W.sort_values(["level", "entity", "scenario", "metric"]), period, "recovery_sensitivity_summary.csv")
pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_rows", 300)
print(pd.DataFrame(cal).round(4).to_string())
print(W[["label", "scenario", "metric", "current_value", "sensitivity_value"]].round(4).to_string())
