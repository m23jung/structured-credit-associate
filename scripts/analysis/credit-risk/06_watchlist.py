"""Watchlist: named thresholds per position, current value, headroom, status and position call.
ALL thresholds and the near-band are JUDGEMENT (labeled). Status: breached / near / ok."""
import pandas as pd
from _common import setup, save

period, out = setup()
pn = pd.read_csv(out / "protection_now.csv").set_index("position")
cov = pd.read_csv(out / "coverage_multiples.csv").set_index("position")
res = pd.read_csv(out / "residual_sensitivity.csv").set_index("position")
ps = pd.read_csv(out / "position_status.csv").set_index("position")
dm = pd.read_csv(out / "oc_history.csv")

# (id, label, direction, threshold, near_band, unit)   near = within near_band of threshold on the safe side
MULT = ("breakeven_multiple", "Break-even multiple (BE CNL / base lifetime CNL)", "below", 1.15, 0.15, "x")
OCM = ("oc_below_target_months", "Consecutive months OC below target", "at_or_above", 3, 1, "months")
EXT = ("extension_rate", "Extension rate", "above", 0.08, 0.015, "fraction")
CARRY = ("interest_carryover", "Interest carryover ($)", "above", 0, 0, "usd")
RES = ("reserve_draw", "Reserve draws since closing ($)", "above", 0, 0, "usd")
HALF = ("residual_halfcash_multiple", "Residual half-cash break-even multiple", "below", 1.10, 0.10, "x")
DOWN = ("residual_downside_pct_of_base", "Residual downside remaining cash as % of base", "below", 0.30, 0.30, "fraction")
DQ = {"2025-1": 0.10, "2024-5": 0.10, "2024-1": 0.12}
XSM = ("xs_margin", "Excess spread minus annualized net loss rate (below 0 = losses outrun excess spread; JUDGEMENT: breach on TRAILING-3-MONTH margin below zero)", "below", 0.0, 0.005, "pts")  # value stored as a fraction; the app shows it in percentage points
# RULE 2026-12-06 (user): NOTES use a peer-relative margin test: breached = trailing-3m margin below the 25th percentile of EART peers at the same months_seasoned;
# near = between that p25 and the peer median (collateral/peer_bands_by_age.csv, metric margin_t3). RESIDUALS keep the zero line (below zero OC erodes and residual cash stops).
pb = pd.read_csv(out.parents[1] / "collateral" / "tables" / "peer_bands_by_age.csv")
pb = pb[pb.metric == "margin_t3"].set_index("months_seasoned")
def xs_note(deal):
    g = dm[dm.deal == deal].iloc[-1]; b = pb.loc[g.months_seasoned]
    return ("xs_margin", "Excess spread minus net loss rate, trailing 3 months vs EART peers at same age (JUDGEMENT: breached below peer p25, near up to peer median)", "below", b.peer_p25, b.peer_median - b.peer_p25, "pts")
xs = {d: (g.iloc[-1].xs_margin_t3, f"deal-level, excess spread sits outside hard CE; consecutive months below zero: {int(g.iloc[-1].months_xs_below_zero_consec)}")
      for d, g in dm.groupby("deal")}
cov_xs = {}; deal_of = {2: "2025-1", 3: "2025-1", 4: "2024-5", 6: "2024-1", 7: "2024-1"}
_c = cov.reset_index()
for r in _c.itertuples(): cov_xs[r.deal] = r.excess_spread_cover
why = {  # collateral drivers, no numbers
    "2025-1": "Excess-spread margin over net losses has narrowed sharply in recent months (collateral/excess_spread_vs_net_loss_last6.csv); the DQ rise is mostly ageing.",
    "2024-5": "Hard CE is large and still building; DQ rise is mostly ageing.",
    "2024-1": "Highest-loss pool, above Annex A median CNL at its age with rising percentile (collateral/rank_move_summary.csv); OC has slipped below target.",
}
TOL = 0.02  # RULE 2026-12-06 (user): a multiple within +/-0.02x of its line counts as near, not breached
def status(v, d, thr, band, tol=0.0):
    if pd.isna(v): return "n/a"
    if d == "below": return "breached" if v < thr - tol else ("near" if v < thr + band else "ok")
    if d == "above": return "breached" if v > thr else ("near" if (band and v > thr - band) else "ok")
    return "breached" if v >= thr else ("near" if v >= thr - band else "ok")  # at_or_above
def room(v, d, thr):
    return None if pd.isna(v) else (v - thr if d == "below" else thr - v)

rows = []
def add(pos, trig, cur, note=""):
    tid, label, d, thr, band, unit = trig
    p = pn.loc[pos]
    rows.append(dict(position=pos, deal=p.deal, cls=p.cls, trigger=tid, metric=label, direction=d, unit=unit,
        current=cur, threshold=thr, near_band=band, headroom=room(cur, d, thr), status=status(cur, d, thr, band, TOL if unit == "x" else 0.0),
        why_it_matters=why[p.deal], note=note, nature="estimate" if tid in ("breakeven_multiple", "remaining_loss_multiple", "residual_halfcash_multiple", "residual_downside_pct_of_base", "ce_proxy_vs_typical") else "reported",
        threshold_nature="scenario-linked (cashflow)" if tid in ("breakeven_multiple", "remaining_loss_multiple") else "judgement"))
for pos in (2, 4, 6):
    c = cov.loc[pos]; p = pn.loc[pos]
    # thresholds tied to cashflow scenarios: breached if the class would take a loss in the DOWNSIDE case, near if in the SEVERE case
    add(pos, ("breakeven_multiple", "Break-even multiple vs cashflow downside (threshold = downside lifetime CNL / base)", "below", c.downside_multiple, c.severe_multiple - c.downside_multiple, "x"),
        c.multiple_lower_bound, "near band ends at the severe-scenario multiple; lower bound if no loss up to max CNL tested" if c.no_loss_up_to_max_tested else "near band ends at the severe-scenario multiple")
    if pd.notna(c.remaining_loss_multiple):
        add(pos, ("remaining_loss_multiple", "Remaining-loss multiple vs downside (break-even remaining losses / base remaining losses)", "below", c.downside_remaining_loss_multiple, c.severe_remaining_loss_multiple - c.downside_remaining_loss_multiple, "x"), c.remaining_loss_multiple, "secondary view on remaining losses; threshold = downside remaining / base remaining")
    if c.proxy_ce_multiple < 2.0:  # JUDGEMENT: only where hard CE alone does not comfortably cover base remaining losses
      add(pos, xs_note(deal_of[pos]), xs[deal_of[pos]][0], xs[deal_of[pos]][1] + "; peer-relative line for notes (rule 2026-12-06)")
    if pd.notna(c.judgement_typical_multiple):
        add(pos, ("ce_proxy_vs_typical", "Hard-CE proxy multiple vs typical for rating at issuance (judgement)", "below", c.judgement_typical_multiple, 0.15, "x"), c.proxy_ce_multiple, "CE / base remaining losses as % of current pool; proxy")
    add(pos, EXT, p.extension_rate, "read with 60+ DQ")
    t = (("dq_60plus", "60+ DQ % of pool", "above", DQ[p.deal], 0.01, "fraction"))
    add(pos, t, p.dq_60_plus_pct)
    add(pos, CARRY, p.interest_carryover_now); add(pos, RES, p.reserve_draws_since_closing)
for pos in (3, 7):
    r = res.loc[pos]; p = pn.loc[pos]
    add(pos, HALF, r.halfcash_breakeven_multiple, "early-warning: loss level at which remaining residual cash halves (calibrated expected case; cashflow near-term back-check still over-states residual cash)")
    add(pos, DOWN, r.downside_remaining_pct_of_base, "calibrated expected-case residual cash; cashflow near_term_check_summary.csv shows it is still over-stated in the near-term back-check")
    add(pos, OCM, p.months_below_target, "while OC < target residual cash = 0")
    add(pos, XSM, xs[deal_of[pos]][0], xs[deal_of[pos]][1])
    add(pos, EXT, p.extension_rate)
    add(pos, ("dq_60plus", "60+ DQ % of pool", "above", DQ[p.deal], 0.01, "fraction"), p.dq_60_plus_pct)
w = pd.DataFrame(rows)
lastxs = dm.groupby('deal').months_xs_below_zero_consec.last(); lastcur = dm.groupby('deal').xs_margin.last()
w['current_month_margin_info'] = [lastcur[d] if t == 'xs_margin' else None for d, t in zip(w.deal, w.trigger)]
w['consecutive_months_below_zero'] = [lastxs[d] if t == 'xs_margin' else None for d, t in zip(w.deal, w.trigger)]
# calls
ce = pd.read_csv(out.parent.parent / "cashflow" / "tables" / "calibration_effect_position.csv")
loss_bd = set(ce[(ce.scenario.isin(["base", "downside"])) & (ce.principal_loss_after > 0)].position)  # model principal loss in base or downside
NOTES = (2, 4, 6)
RULE = ("RULE (user decision 2026-12-06; data keys reduce candidate / watch / hold shown as Warning / Watch / Stable): Warning = >=2 breached, or 1 breached and >=2 near; Watch = any near/breached; Stable = none. "
        "MARGIN (2026-12-06): for notes the excess-spread margin trigger is peer-relative (breached below the 25th percentile of EART peers at the same months_seasoned, near up to the peer median); residuals keep the zero line. "
        "GATE: a note (not a residual) can be Warning only if cashflow shows a principal loss in the base or downside case, or its break-even multiple trigger is breached; judgement/proxy triggers move a note to Watch at most. "
        "TOLERANCE: a multiple-type value within 0.02x below its line counts as near, not breached. OLD (first run): Warning = >=1 breached and >=2 breached+near.")
calls = []
for pos, g in w.groupby("position"):
    nb, nn = (g.status == "breached").sum(), (g.status == "near").sum()
    call = "reduce candidate" if nb >= 2 or (nb >= 1 and nn >= 2) else ("watch" if nb + nn else "hold")
    be_breached = ((g.trigger == "breakeven_multiple") & (g.status == "breached")).any()
    gated = call == "reduce candidate" and pos in NOTES and not (pos in loss_bd or be_breached)
    if gated: call = "watch"
    old_call = "reduce candidate" if nb >= 1 and nb + nn >= 2 else ("watch" if nb + nn else "hold")
    calls.append(dict(position=pos, deal=g.deal.iloc[0], cls=g.cls.iloc[0], call=call, breached=nb, near=nn, call_under_old_rule=old_call,
                      rule=RULE, gated_to_watch=gated))
for pos in (1, 5):
    calls.append(dict(position=pos, deal=ps.loc[pos].deal, cls=ps.loc[pos].cls, call="closed", breached=0, near=0, rule="repaid in full"))
save(w, out, "watchlist.csv"); save(pd.DataFrame(calls).sort_values("position"), out, "position_calls.csv")

# per-position watchlist tables for the app's Position pages
for pos, g in w.groupby("position"):
    save(g.drop(columns=["position"]).assign(position=pos), out, f"watchlist_pos{pos}.csv")

# sensitivity of the residual calls to the half-cash threshold (JUDGEMENT: 1.0x / 1.10x / 1.20x)
sens = []
for thr in (1.0, 1.10, 1.20):
    for pos in (3, 7):
        g = w[w.position == pos].copy()
        m = g.trigger == "residual_halfcash_multiple"
        g.loc[m, "status"] = [status(v, "below", thr, 0.10, TOL) for v in g[m].current]
        nb, nn = (g.status == "breached").sum(), (g.status == "near").sum()
        sens.append(dict(position=pos, deal=g.deal.iloc[0], halfcash_threshold=thr,
                         halfcash_current=g[m].current.iloc[0], halfcash_status=g[m].status.iloc[0], breached=nb, near=nn,
                         call="reduce candidate" if nb >= 2 or (nb >= 1 and nn >= 2) else ("watch" if nb + nn else "hold")))
save(pd.DataFrame(sens), out, "threshold_sensitivity.csv")
