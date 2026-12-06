"""Loss-timing curve, lifetime CNL by method (curve vs run-rate), calibrated assumptions. ESTIMATES.
Usage: .venv/bin/python scripts/analysis/cashflow/02_loss_curves.py --period 2026-11"""
from proj import *

period = args_period()
X = load_ctx(period)
cv = X["curve"]
cm_ = X["curve_mature"]
save(pd.concat([cv.reset_index().assign(curve="recent", basis="shape to month 41 from " + ",".join(RECENT) + "; mature tail after 41"),
                cm_.reset_index().assign(curve="mature", basis=f"Annex A deals >= {MATURE_MIN_AGE} months (2017-1..2021-4)")]),
     period, "loss_curves.csv")
sp = pd.read_csv(PROC / "static_pool.csv")
absr = sp[(sp.is_latest) & (sp.metric == "abs_speed") & (~sp.securitization.str.contains(r"\*"))]
abs_med = absr[absr.securitization.isin(X["curve_deals"])].groupby("months_seasoned").value.median()
cn = sp[(sp.is_latest) & (sp.metric == "cnl")].pivot_table(index="months_seasoned", columns="securitization", values="value")
PEERS = RECENT
life_rows, assum = [], []
for deal in X["live"]:
    pc, P, st = calibrate(deal, X["dm"], X["dt"], X["dc"])
    a = min(pc["age"], MATURE_MIN_AGE)
    base = project(pc, P, st, cv["median"], "curve", call=False)
    mat = project(pc, P, st, cm_["median"], "curve", call=False)
    rr = project(pc, P, st, cv["median"], "runrate", call=False)  # raw (uncalibrated) trailing-6M run-rate
    bc = project(pc, P, st, cv["median"], BASE_METHOD, **SCEN["base_nocall"])  # calibrated base (no call: lifetime to payoff)
    r = dict(deal=deal, as_of=pc["last_date"].date(), months_seasoned=pc["age"], pool_end=pc["pool"],
             original_pool=P.pool0, cum_net_losses=pc["cum_nl"], cnl_to_date=pc["cnl_td"])
    r["lifetime_cnl_curve_mature"] = pc["cnl_td"] / cm_["median"].loc[a]
    r["net_losses_next6_curve_mature"] = float(mat.net_loss.head(6).sum())
    r["next6_cnl_pts_curve_mature"] = r["net_losses_next6_curve_mature"] / P.pool0
    for q, lab in [("p75", "curve_low"), ("median", "curve_base"), ("p25", "curve_high")]:
        sh = cv[q].loc[a]
        r["share_realized_" + lab] = sh
        r["lifetime_cnl_" + lab] = pc["cnl_td"] / sh
    r["lifetime_cnl_curve_base_incl_tail"] = float(base.cnl.iloc[-1])
    r["lifetime_cnl_runrate"] = float(rr.cnl.iloc[-1])  # raw run-rate = previous base (scenario base_uncalibrated)
    r["lifetime_cnl_base_calibrated"] = float(bc.cnl.iloc[-1])
    r["net_losses_next6_base_calibrated"] = float(bc.net_loss.head(6).sum())
    r["remaining_net_losses_curve_base"] = (r["lifetime_cnl_curve_base_incl_tail"] - pc["cnl_td"]) * P.pool0
    r["remaining_net_losses_runrate"] = (r["lifetime_cnl_runrate"] - pc["cnl_td"]) * P.pool0
    r["runrate_vs_curve_ratio"] = r["remaining_net_losses_runrate"] / r["remaining_net_losses_curve_base"]
    # next 6 months, to compare with the last 6 months of actual net losses
    d = X["dm"][X["dm"].deal == deal].sort_values("distribution_date")
    r["net_losses_last6_actual"] = float(d.tail(6).net_losses.sum())
    r["net_losses_next6_curve_base"] = float(base.net_loss.head(6).sum())
    r["net_losses_next6_runrate"] = float(rr.net_loss.head(6).sum())
    r["lifetime_cnl_scenario_downside_curve"] = pc["cnl_td"] + 1.25 * (r["lifetime_cnl_curve_base"] - pc["cnl_td"])
    r["lifetime_cnl_scenario_severe_curve"] = pc["cnl_td"] + 1.5 * (r["lifetime_cnl_curve_base"] - pc["cnl_td"])
    pe = pd.Series({p: cn[p].get(pc["age"] + 6, np.nan) - cn[p].get(pc["age"], np.nan) for p in PEERS})
    r["peer_next6_cnl_pts_min"], r["peer_next6_cnl_pts_median"], r["peer_next6_cnl_pts_max"] = pe.min(), pe.median(), pe.max()
    a_ = pc["age"]
    scaled = pd.Series({p: (cn[p].get(a_ + 6, np.nan) - cn[p].get(a_, np.nan)) / cn[p].get(a_, np.nan) * pc["cnl_td"] for p in PEERS})
    r["peer_scaled_next6_cnl_pts_min"], r["peer_scaled_next6_cnl_pts_median"], r["peer_scaled_next6_cnl_pts_max"] = scaled.min(), scaled.median(), scaled.max()
    chg = pd.Series({p: (cn[p].get(a_ + 6, np.nan) - cn[p].get(a_, np.nan)) / (cn[p].get(a_, np.nan) - cn[p].get(a_ - 6, np.nan)) for p in PEERS})
    r["peer_next6_over_last6_min"], r["peer_next6_over_last6_median"], r["peer_next6_over_last6_max"] = chg.min(), chg.median(), chg.max()
    r["last6_cnl_pts_actual"] = r["net_losses_last6_actual"] / P.pool0
    r["next6_over_last6_curve_base"] = r["net_losses_next6_curve_base"] / r["net_losses_last6_actual"]
    r["next6_over_last6_runrate"] = r["net_losses_next6_runrate"] / r["net_losses_last6_actual"]
    r["next6_over_last6_base_calibrated"] = r["net_losses_next6_base_calibrated"] / r["net_losses_last6_actual"]
    r["next6_cnl_pts_curve_base"] = r["net_losses_next6_curve_base"] / P.pool0
    r["next6_cnl_pts_runrate"] = r["net_losses_next6_runrate"] / P.pool0
    life_rows.append(r)
    cpr = 1 - (1 - pc["smm"]) ** 12
    assum.append(dict(deal=deal, as_of=pc["last_date"].date(), months_seasoned=pc["age"],
                      wa_apr=pc["apr"], interest_realization=pc["real"], smm_calibrated=pc["smm"], cpr_equivalent=cpr,
                      abs_equivalent=pc["smm"] / (1 + pc["smm"] * (pc["age"] - 1)),
                      annexa_abs_median_same_age=float(abs_med.get(pc["age"], np.nan)),
                      wa_remaining_term=pc["rem_term"], recovery_rate_6m_lagged=pc["rho"], recovery_rate_cum_reported=pc["rho_cum"],
                      recovery_lag_months=LAG, recovery_fee_rate=pc["rec_rate"], misc_fees_monthly=pc["misc"],
                      fee_collections_pct_pool=pc["fees_ratio"], other_inflows_pct_pool=pc["other_ratio"],
                      gross_co_monthly_rate_6m=pc["gco_rate_6m"], servicing_fee_pct=P.fee_pct, oc_target_pct=P.oc_pct,
                      oc_floor_usd=P.oc_floor, reserve_required=P.reserve_req, clean_up_call_pct=P.call_pct,
                      clean_up_call_pool_usd=P.call_pct * P.pool0))
L = pd.DataFrame(life_rows)
save(L, period, "lifetime_cnl_methods.csv")
save(pd.DataFrame(assum), period, "calibration.csv")
pd.set_option("display.width", 250, "display.max_columns", 40)
print(L.round(4).T.to_string())
