"""Collateral projection + forward waterfall (imported by 02..05). All outputs are ESTIMATES.
Collateral monthly: gross charge-offs (curve method: Annex A loss-timing curve scaled to a target lifetime CNL;
run-rate method: trailing-6M annualized gross CO rate held on the pool), recoveries = rho x gross CO lagged LAG months
(cash received net of recovery fee), principal = level-pay scheduled (current WA APR / WA remaining term) + constant
calibrated SMM, interest = WA APR x trailing realization. Cash goes through common.waterfall."""
import copy
from common import *

TAIL = None  # set at import below
BASE_METHOD = "runrate"  # base-case loss method (lead decision, option b: trailing-6M run-rate); the recent-regime curve is the labelled alternative
ALT_METHOD = "runrate" if BASE_METHOD == "curve" else "curve"
LAG = 1  # months between gross charge-off and net recovery cash; cumulative-fit (08_lag_check.py) prefers 0-1, not 3
MATURE_MIN_AGE = 56  # Annex A deals with at least this many months of history define the loss-timing curve


RECENT = ["2022-1", "2022-2", "2022-3", "2022-4", "2022-5", "2022-6", "2023-1"]  # recent-regime Annex A deals, >= 41 months
RECENT_AGE = 41


def share_curve(kind="mature", exclude=()):
    """Loss timing curve: share of lifetime CNL realized by month of seasoning, Annex A deals with >= 56 months.
    Returns DataFrame age x [p25, median, p75, n]. Lifetime = CNL at month 56 (tail beyond 56 months ignored)."""
    d = pd.read_csv(PROC / "static_pool.csv")
    d = d[(d.is_latest) & (d.metric == "cnl")]
    w = d.pivot_table(index="months_seasoned", columns="securitization", values="value")
    w = w.loc[:MATURE_MIN_AGE, [c for c in w.columns if w[c].dropna().index.max() >= MATURE_MIN_AGE and "*" not in c]]
    sh = w.div(w.loc[MATURE_MIN_AGE])
    out = pd.DataFrame({"p25": sh.quantile(.25, axis=1), "median": sh.median(axis=1), "p75": sh.quantile(.75, axis=1),
                        "n_deals": sh.notna().sum(axis=1)})
    if kind == "recent":
        # shape from recent-regime deals up to month 41 (own CNL at 41 = 1), re-based on the mature curve's share at 41; mature tail after
        r = d.pivot_table(index="months_seasoned", columns="securitization", values="value")[[x for x in RECENT if x not in exclude]].loc[:RECENT_AGE]
        rs = r.div(r.loc[RECENT_AGE])
        base41 = out.loc[RECENT_AGE]
        new = pd.DataFrame({q: base41[q] * rs.quantile(qq, axis=1) for q, qq in [("p25", .25), ("median", .5), ("p75", .75)]})
        # lower share realized = higher lifetime; keep p25 as low-share (high-loss) bound
        out.loc[:RECENT_AGE, ["p25", "median", "p75"]] = new[["p25", "median", "p75"]]
        out["n_deals"] = np.where(out.index <= RECENT_AGE, r.shape[1], out["n_deals"])
        names = [x for x in RECENT if x not in exclude]
    else:
        names = list(sh.columns)
    for c in ["p25", "median", "p75"]:
        out[c] = out[c].cummax().clip(upper=1.0)
    out.index.name = "months_seasoned"
    return out, names


def tail_rate():
    """Monthly net loss rate on the beginning pool after the curve ends (month 56+): median over mature Annex A deals of
    (CNL added in month a) / (pool factor at a-1), averaged over months 51-56."""
    d = pd.read_csv(PROC / "static_pool.csv")
    d = d[(d.is_latest) & (~d.securitization.str.contains(r"\*"))]
    c = d[d.metric == "cnl"].pivot_table(index="months_seasoned", columns="securitization", values="value")
    f = d[d.metric == "pool_factor"].pivot_table(index="months_seasoned", columns="securitization", values="value")
    cols = [x for x in c.columns if c[x].dropna().index.max() >= MATURE_MIN_AGE]
    r = (c[cols].diff().loc[51:56] / f[cols].shift(1).loc[51:56]).mean()
    return float(r.median())


def calibrate(deal, dm, dt_, dc):
    """Run-rate calibration from actuals up to the period. Returns dict (all estimates)."""
    d = dm[dm.deal == deal].sort_values("distribution_date").reset_index(drop=True)
    last = d.iloc[-1]
    t3, t6, t12 = d.tail(3), d.tail(6), d.tail(12)
    apr = float(last.wa_apr)
    real = float(((-t3.interest_and_fees / t3.pool_beg * 12) / t3.wa_apr).mean())
    smms = []
    for _, r in t3.iterrows():
        n, i = max(float(r.wa_remaining_term), 2.0), r.wa_apr / 12
        sf = i / ((1 + i) ** n - 1)
        b = r.pool_beg - r.gross_chargeoffs
        sch = b * sf
        smms.append(max(0.0, (r.principal_collections - sch) / max(b - sch, 1.0)))
    smm = float(np.mean(smms))
    gco = d.gross_chargeoffs.values
    nl = d.net_liquidation_proceeds.values
    n_ = len(gco)
    rho = float(nl[-6:].sum() / gco[n_ - 6 - LAG:n_ - LAG].sum())
    rho_cum = float(last.cum_recovery_rate)
    other = float(((t3.available_funds - t3.collections - t3.liq) / t3.pool_beg).mean())
    pc = copy.deepcopy(dict(
        deal=deal, last_date=last.distribution_date, age=int(last.months_seasoned), pool=float(last.pool_end),
        cum_nl=float(last.cum_net_losses), cnl_td=float(last.cnl_ratio), cum_gco=float(last.cum_gross_chargeoffs),
        apr=apr, real=real, smm=smm, rem_term=float(last.wa_remaining_term), rho=rho, rho_cum=rho_cum,
        rec_rate=float(t12.rec_fee.sum() / max(t12.liq.sum(), 1.0)), misc=float(t6.misc.mean()),
        fees_ratio=float((t3.fees_coll / t3.pool_beg).mean()), other_ratio=other,
        gco_rate_6m=float(t6.gross_chargeoffs.sum() / t6.pool_beg.sum()),  # monthly rate on beginning pool
        nl_rate_6m=float(t6.net_losses.sum() / t6.pool_beg.sum()),
        gco_hist=[float(x) for x in gco[-6:]], win_months=[int(x) for x in d.distribution_date.dt.month.tail(6)]))
    P = DealParams(deal, dt_, dc, pc["rec_rate"], pc["misc"])
    cl = pd.read_csv(PROC / "class_monthly.csv", parse_dates=["distribution_date"])
    cl = cl[(cl.deal == deal) & (cl.distribution_date == last.distribution_date) & (cl["class"] != "Class N")]
    st = dict(bal={r["class"].replace("Class ", ""): float(r.end_balance) for _, r in cl.iterrows()},
              carry={r["class"].replace("Class ", ""): float(r.interest_carryover or 0) for _, r in cl.iterrows()},
              reserve=float(last.reserve_end))
    return pc, P, st


def season_levels(period):
    """Calendar-month seasonal LEVEL of the annualized net loss rate (rate points, mean zero over the 12 months), by distribution month.
    Built from collateral's saved seasonality_index.csv (median month-on-month change by calendar month): the 12 changes are de-trended so
    the cycle closes (they do not sum to zero), cumulated, and centred. Uses all history incl. months after the hindcast origins (small look-ahead, disclosed)."""
    s = pd.read_csv(ROOT / "findings" / period / "collateral" / "tables" / "seasonality_index.csv").set_index("cal_month").sort_index()
    d = s.annualized_net_loss_rate_mom_median
    lv = (d - d.mean()).cumsum()
    return lv - lv.mean()


def season_mult(pc, lv, date):
    """Multiplier for the calendar month of `date`: 1 + level / deal's trailing-6M annualized net loss rate, bounded to [0.5, 1.5]."""
    R = pc["nl_rate_6m"] * 12
    return float(np.clip(1 + lv.loc[pd.Timestamp(date).month] / R, 0.5, 1.5))


def window_mult(pc, lv):
    """Mean seasonal multiplier over the months in the trailing-6M window the run-rate was measured on (deseasonalizing factor)."""
    return float(np.mean([season_mult(pc, lv, pd.Timestamp(2000, m, 1)) for m in pc["win_months"]]))


def project(pc, P, st0, curve=None, method="curve", lifetime_cnl=None, loss_mult=1.0, rec_mult=1.0, lag_add=0,
            call=True, max_m=100, bias=1.0, season=None, season_mode="timing", _k=None):
    """Run to payoff (or clean-up call). curve: Series share by age (cumulative share of lifetime CNL).
    method 'curve': target lifetime CNL = lifetime_cnl (default CNL_td / share(age)), remaining net loss scaled by loss_mult.
    method 'runrate': gross CO = trailing-6M monthly gross CO rate x pool_beg x loss_mult x bias x seasonal multiplier.
    bias = calibration factor (hindcast actual/predicted CNL added), applied to every projected month. season = seasonal LEVEL series (season_levels);
    its multipliers are rescaled by k so the run's total gross charge-offs equal the unshaped run's (timing only, total preserved)."""
    if method == "runrate" and season is not None and _k is None and season_mode == "timing":
        kw = dict(lifetime_cnl=lifetime_cnl, loss_mult=loss_mult, rec_mult=rec_mult, lag_add=lag_add, call=call, max_m=max_m, bias=bias)
        u = project(pc, P, st0, curve, method, **kw)
        m_ = np.array([season_mult(pc, season, d) for d in pd.to_datetime(u.distribution_date)])
        k = u.gross_co.sum() / (u.gross_co.values * m_).sum()
        for _ in range(4):  # the shaped run has a slightly different pool path; refine k so total gross charge-offs match
            r = project(pc, P, st0, curve, method, season=season, _k=k, **kw)
            k *= u.gross_co.sum() / r.gross_co.sum()
        return project(pc, P, st0, curve, method, season=season, _k=k, **kw)
    st = copy.deepcopy(st0)
    pool, age = pc["pool"], pc["age"]
    lag = LAG + lag_add
    rho = pc["rho"] * rec_mult
    gh = pc["gco_hist"]  # actual gross CO, last 6 months; last element is month t=0
    gcos = {idx - len(gh) + 1: v for idx, v in enumerate(gh)}
    # curve schedule
    sched = {}
    if method == "curve":
        s = curve
        a0 = s.loc[min(age, MATURE_MIN_AGE)]
        life = lifetime_cnl if lifetime_cnl is not None else pc["cnl_td"] / a0
        target_rem = max(0.0, (life - pc["cnl_td"]) * P.pool0)
        target_rem *= loss_mult if lifetime_cnl is None else 1.0
        shape = {t: float(s.loc[min(age + t, MATURE_MIN_AGE)] - s.loc[min(age + t - 1, MATURE_MIN_AGE)]) for t in range(1, 200)}
        ssum = sum(shape.values())
        pipe_future = sum(v for k, v in gcos.items() if k <= 0 and k + lag > 0)  # actual COs whose recoveries land in future
        k = (target_rem + rho * pipe_future) / max((1 - rho) * max(ssum, 1e-12), 1e-12)
        sched = {t: k * shape[t] for t in shape}
    cum_nl = pc["cum_nl"]
    cur_date = pc["last_date"]
    rows = []
    notes_end_prev = sum(st["bal"].values())
    called = False
    for t in range(1, max_m):
        date = cur_date + pd.DateOffset(months=1)
        days_act = (date - cur_date).days
        pb = pool
        if method == "curve":
            g = min(sched.get(t, 0.0) if age + t <= MATURE_MIN_AGE else TAIL / (1 - rho) * pb * loss_mult, pb)
        else:
            if season is None:
                sm = 1.0
            elif season_mode == "deseason":  # run-rate measured in the trailing window's seasonal conditions: remove them, apply the projected month's
                sm = season_mult(pc, season, date) / window_mult(pc, season)
            else:
                sm = _k * season_mult(pc, season, date)
            g = min(pc["gco_rate_6m"] * pb * loss_mult * bias * sm, pb)
        gcos[t] = g
        r_net = rho * gcos.get(t - lag, 0.0)  # net recovery cash (after recovery fee)
        liq = r_net / (1 - P.rec_rate)
        b = pb - g
        i = pc["apr"] / 12
        n = max(pc["rem_term"] - t, 1.0)
        sch = b * (i / ((1 + i) ** n - 1)) if n > 1 else b
        prin = sch + pc["smm"] * (b - sch)
        prin = min(prin, b)
        inter = pb * pc["apr"] / 12 * pc["real"]
        pool = b - prin
        fees_coll = pc["fees_ratio"] * pb
        cash_in = inter + prin + liq + pc["other_ratio"] * pb
        call_now = False
        if call and pool <= P.call_pct * P.pool0 and sum(st["bal"].values()) > 0:
            trial = copy.deepcopy(st)
            o = waterfall(P, trial, pb, 0.0, cash_in + pool, liq, fees_coll, 1.0, 30, days_act)
            if o["notes_end"] < 1.0:  # call exercised only if it retires the notes in full
                call_now = True
        pe = 0.0 if call_now else pool
        o = waterfall(P, st, pb, pe, cash_in + (pool if call_now else 0.0), liq, fees_coll, 1.0, 30, days_act)
        net_loss = g - r_net
        cum_nl += net_loss
        rows.append(dict(t=t, distribution_date=date.date(), months_seasoned=age + t, pool_beg=pb, pool_end=pe,
                         gross_co=g, net_recoveries=r_net, net_loss=net_loss, cum_net_loss=cum_nl,
                         cnl=cum_nl / P.pool0, interest_collections=inter, principal_collections=prin,
                         cash_in=cash_in + (pool if call_now else 0.0), fees=o["fees"], note_interest=o["interest"],
                         principal_paid=o["parity"] + o["regular"], reserve_end=o["reserve_end"], residual=o["residual"],
                         notes_end=o["notes_end"], oc=pe - o["notes_end"], oc_target=target_oc(P, pe),
                         called=call_now, **{"bal_" + k: st["bal"][k] for k in P.classes},
                         **{"int_" + k: o["int_by"][k] for k in P.classes},
                         **{"prin_" + k: o["prin_by"][k] for k in P.classes},
                         **{"carry_" + k: st["carry"][k] for k in P.classes}))
        cur_date = date
        if call_now:
            break
        pend = sum(gcos.get(t - j, 0.0) for j in range(0, lag))
        if pool < 1.0 and pend < 1.0:
            break
    df = pd.DataFrame(rows)
    return df


def breakeven_inputs(df, P):
    """Summaries of a projection run: class principal loss (unpaid balance at end), first interest shortfall, residual cash."""
    last = df.iloc[-1]
    loss = {k: float(last["bal_" + k]) if not last.called else 0.0 for k in P.classes}
    short = {k: float(df["carry_" + k].max()) for k in P.classes}
    return loss, short, float(df.residual.sum()), float(last.cnl)


SCEN = {  # name -> kwargs for project(); losses multiply REMAINING net losses (CNL to date is fixed)
    "base": dict(loss_mult=1.0, rec_mult=1.0, lag_add=0, call=True),
    "downside": dict(loss_mult=1.25, rec_mult=0.8, lag_add=1, call=True),
    "severe": dict(loss_mult=1.5, rec_mult=0.8, lag_add=1, call=True),
    "base_uncalibrated": dict(loss_mult=1.0, rec_mult=1.0, lag_add=0, call=True),  # previous base (raw run-rate, no bias factor, no seasonal shape)
    "downside_uncalibrated": dict(loss_mult=1.25, rec_mult=0.8, lag_add=1, call=True),
    "severe_uncalibrated": dict(loss_mult=1.5, rec_mult=0.8, lag_add=1, call=True),
    "base_nocall": dict(loss_mult=1.0, rec_mult=1.0, lag_add=0, call=False),
    "downside_nocall": dict(loss_mult=1.25, rec_mult=0.8, lag_add=1, call=False),
}


CAL = {}  # filled by set_cal: calibration factor + seasonal level used by every base-derived scenario


def set_cal(period):
    """Load the chosen calibration factor (calibration_factor.csv, written by 07_hindcast.py) and the seasonal levels into every calibrated scenario."""
    f = out_dir(period) / "calibration_factor.csv"
    if not f.exists():
        return
    c = pd.read_csv(f)
    CAL["f"] = float(c[c.selected == True].factor.iloc[0])
    CAL["season"] = season_levels(period)
    for name, kw in SCEN.items():
        if not name.endswith("_uncalibrated"):
            kw["bias"], kw["season"], kw["season_mode"] = CAL["f"], CAL["season"], "deseason"


def calkw():
    """The base-case calibration keywords (bias factor, seasonal levels, mode); pass to project() when a run must follow the calibrated base."""
    return {k: SCEN["base"][k] for k in ("bias", "season", "season_mode")}


def load_ctx(period):
    """Common context: data up to the period, curve, live deals/positions."""
    set_cal(period)
    dm, cm, dt_, dc, pos = load_all()
    lines = load_lines()
    dm = dm[dm.distribution_date <= pd.Timestamp(period + "-28")].merge(lines, on=["deal", "distribution_date"], how="left")
    cv, names = share_curve("recent")
    cv_m, _ = share_curve("mature")
    last = cm[cm.distribution_date == cm.groupby("deal").distribution_date.transform("max")]
    last = last[last.distribution_date.dt.strftime("%Y-%m") == period]
    pos = pos.assign(deal=pos.deal.astype(str))
    pos["cls"] = pos["class"].str.replace("Class ", "")
    bal = {(r.deal, r["class"].replace("Class ", "")): (r.end_balance, r.original_balance) for _, r in last.iterrows()}
    pos["end_balance"] = [bal.get((r.deal, r.cls), (np.nan, np.nan))[0] for _, r in pos.iterrows()]
    pos["class_orig"] = [bal.get((r.deal, r.cls), (np.nan, np.nan))[1] for _, r in pos.iterrows()]
    pos["share"] = np.where(pos.cls == "Residual", pos.residual_share, pos.face_held_usd / pos.class_orig)
    pos["closed"] = (pos.cls != "Residual") & (pos.end_balance < 1.0)
    live = sorted(pos[~pos.closed].deal.unique())
    return dict(dm=dm, cm=cm, dt=dt_, dc=dc, pos=pos, curve=cv, curve_deals=names, curve_mature=cv_m, live=live)


TAIL = tail_rate()
