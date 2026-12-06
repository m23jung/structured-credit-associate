"""Break-even lifetime CNL per class and for the residual. ESTIMATES.
Method: scale the base-case remaining losses (BASE_METHOD in proj.py) by multiplier m; run the no-call waterfall to payoff;
find the smallest m at which (a) the class has its first $ of unpaid principal at the end (principal loss), (b) the class has any
interest carryover (interest shortfall), (c) the residual's remaining cash is zero. Break-even CNL = realized lifetime CNL of that run
(cum net losses at payoff / ORIGINAL cutoff pool). Break-even multiple = break-even CNL / base lifetime CNL (base_nocall run).
Residual also shown under the clean-up call (base assumption). 'dsrec' variant = downside recoveries (x0.8, +1 month lag).
BASE = calibrated expected case (bias factor + seasonal level, proj.calkw), so loss multipliers and break-even multiples are relative to it. The same tables for the
previous (uncalibrated) base are written as *_uncalibrated.csv for traceability.
Usage: .venv/bin/python scripts/analysis/cashflow/04_breakeven.py --period 2026-11"""
import sys
from proj import *

period = args_period()
bt = pd.read_csv(out_dir(period) / "backtest_summary.csv", dtype={"deal": str}).set_index("deal")
X = load_ctx(period)
if not all(bt.loc[d, "PASS"] for d in X["live"]):
    sys.exit("BACK-TEST FAILED: break-evens not published")
cv, pos = X["curve"], X["pos"]
M_MAX = 8.0


def bisect(pred, hi=M_MAX, tol=2e-4):
    """smallest m in [1, hi] with pred(m) True; NaN if pred(hi) False; 1.0 if already True at m=1."""
    if pred(1.0):
        return 1.0
    if not pred(hi):
        return np.nan
    lo = 1.0
    while hi - lo > tol:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if pred(mid) else (mid, hi)
    return hi


def build(cal):
    ck = calkw() if cal else dict(bias=1.0, season=None, season_mode="timing")  # calibration keywords for every run (uncalibrated = previous base)
    sfx = "" if cal else "_uncalibrated"
    rows, rem = [], []
    for deal in X["live"]:
        pc, P, st = calibrate(deal, X["dm"], X["dt"], X["dc"])
        base = project(pc, P, st, cv["median"], BASE_METHOD, **{**SCEN["base_nocall"], **ck})
        base_life = float(base.cnl.iloc[-1])
        for variant, kw in [("base_rec", dict(rec_mult=1.0, lag_add=0)), ("dsrec", dict(rec_mult=0.8, lag_add=1))]:
            cache = {}

            def run(m, call=False):
                key = (round(m, 6), call)
                if key not in cache:
                    cache[key] = project(pc, P, st, cv["median"], BASE_METHOD, loss_mult=m, call=call, **kw, **ck)
                return cache[key]

            def life(m):
                return float(run(m).cnl.iloc[-1])

            for k in P.classes:
                if st["bal"][k] < 1.0:
                    continue
                m_loss = bisect(lambda m: run(m)["bal_" + k].iloc[-1] > 1.0)
                max_tested = life(M_MAX)
                m_int = bisect(lambda m: run(m)["carry_" + k].max() > 1.0)
                held = pos[(pos.deal == deal) & (pos.cls == k)]
                rows.append(dict(deal=deal, cls=k, held_position=(int(held.position.iloc[0]) if len(held) else np.nan), variant=variant,
                                 metric="principal_loss", loss_multiplier=m_loss, breakeven_cnl=(life(m_loss) if m_loss == m_loss else np.nan),
                                 base_lifetime_cnl=base_life, cnl_to_date=pc["cnl_td"], max_cnl_tested=max_tested,
                                 interest_shortfall_multiplier=m_int, interest_shortfall_cnl=(life(m_int) if m_int == m_int else np.nan)))
            for lab, call in [("residual_zero_nocall", False), ("residual_zero_call", True)]:
                m_r = bisect(lambda m: run(m, call).residual.sum() < 1.0)
                held = pos[(pos.deal == deal) & (pos.cls == "Residual")]
                if len(held):
                    rows.append(dict(deal=deal, cls="Residual", held_position=int(held.position.iloc[0]), variant=variant, metric=lab,
                                     loss_multiplier=m_r, breakeven_cnl=(float(run(m_r, call).cnl.iloc[-1]) if m_r == m_r else np.nan),
                                     base_lifetime_cnl=base_life, cnl_to_date=pc["cnl_td"]))
            held = pos[(pos.deal == deal) & (pos.cls == "Residual")]
            if len(held):  # residual loses half of its base remaining cash (call basis)
                tot = run(1.0, True).residual.sum()
                m_h = bisect(lambda m: run(m, True).residual.sum() < 0.5 * tot)
                rows.append(dict(deal=deal, cls="Residual", held_position=int(held.position.iloc[0]), variant=variant, metric="residual_half_call",
                                 loss_multiplier=m_h, breakeven_cnl=(float(run(m_h, True).cnl.iloc[-1]) if m_h == m_h else np.nan),
                                 base_lifetime_cnl=base_life, cnl_to_date=pc["cnl_td"]))
        # remaining losses (no-call, to payoff) for credit-risk coverage
        for s, kw in [("base", {**SCEN["base_nocall"], **ck}), ("downside", {**SCEN["downside_nocall"], **ck}),
                      ("severe", dict(loss_mult=1.5, rec_mult=0.8, lag_add=1, call=False, **ck))]:
            df = project(pc, P, st, cv["median"], BASE_METHOD, **kw)
            rem.append(dict(deal=deal, scenario=s, cnl_to_date=pc["cnl_td"], lifetime_cnl=df.cnl.iloc[-1], cum_net_losses_to_date=pc["cum_nl"],
                            remaining_net_losses=df.net_loss.sum(), remaining_net_losses_pct_original_pool=df.net_loss.sum() / P.pool0,
                            remaining_net_losses_pct_current_pool=df.net_loss.sum() / pc["pool"], original_pool=P.pool0, pool_now=pc["pool"]))
        df = project(pc, P, st, cv["median"], ALT_METHOD, **SCEN["base_nocall"])
        rem.append(dict(deal=deal, scenario="alt_method", cnl_to_date=pc["cnl_td"], lifetime_cnl=df.cnl.iloc[-1], cum_net_losses_to_date=pc["cum_nl"],
                        remaining_net_losses=df.net_loss.sum(), remaining_net_losses_pct_original_pool=df.net_loss.sum() / P.pool0,
                        remaining_net_losses_pct_current_pool=df.net_loss.sum() / pc["pool"], original_pool=P.pool0, pool_now=pc["pool"]))
    save(pd.DataFrame(rem), period, f"remaining_losses{sfx}.csv")
    b = pd.DataFrame(rows)
    R = pd.DataFrame(rem)
    for s in ["base", "downside", "severe", "alt_method"]:
        r_ = R[R.scenario == s].set_index("deal")
        b["lifetime_cnl_" + s] = b.deal.map(r_.lifetime_cnl)
        b["remaining_net_losses_" + s] = b.deal.map(r_.remaining_net_losses)
        b["remaining_net_losses_pct_current_pool_" + s] = b.deal.map(r_.remaining_net_losses_pct_current_pool)
    b["cum_net_losses_to_date"] = b.deal.map(R[R.scenario == "base"].set_index("deal").cum_net_losses_to_date)
    b["position_id"] = b.held_position
    ro = pd.read_csv(out_dir(period) / "residual_oc_release.csv", dtype={"deal": str})
    for s in (["base", "downside", "severe", "alt_method"] if cal else []):
        r_ = ro[ro.scenario == s].set_index("deal")
        b["residual_cash_remaining_" + s] = np.where(b.cls == "Residual", b.deal.map(r_.residual_cash_remaining), np.nan)
    b["breakeven_multiple"] = b.breakeven_cnl / b.base_lifetime_cnl
    b["interest_shortfall_multiple"] = b.interest_shortfall_cnl / b.base_lifetime_cnl
    b["headroom_cnl_pts"] = b.breakeven_cnl - b.base_lifetime_cnl
    b["remaining_loss_multiple"] = b.loss_multiplier  # break-even / base REMAINING losses
    save(b, period, f"breakeven{sfx}.csv")
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(b[b.variant == "base_rec"].round(3).to_string())
    print(b[b.variant == "dsrec"][["deal", "cls", "metric", "loss_multiplier", "breakeven_cnl", "breakeven_multiple"]].round(3).to_string())
    return b


b = build(True)
build(False)
