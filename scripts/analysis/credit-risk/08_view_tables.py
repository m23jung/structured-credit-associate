"""Page-ready tables: what-would-change-our-view (dated, with action), per-position headlines, Monitor headline and positions table.
Reads only credit-risk tables + data/processed. Calls and rules are NOT changed here; wording of actions is judgement."""
import datetime as dt
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from pandas.tseries.offsets import CustomBusinessDay
from _common import setup, save, load

period, out = setup()
w = pd.read_csv(out / "watchlist.csv"); calls = pd.read_csv(out / "position_calls.csv").set_index("position")
summ = pd.read_csv(out / "position_summary.csv").set_index("position"); ps = pd.read_csv(out / "position_status.csv").set_index("position")
oc = pd.read_csv(out / "oc_history.csv"); dm = load("deal_monthly.csv")

# --- check dates: next distribution = 15th of next month, rolled to Monday if weekend (matches Nov-26 -> 16th). Projected.
CBD = CustomBusinessDay(calendar=USFederalHolidayCalendar())
def proj(y, m):
    # 15th, or the next US federal business day (weekends and federal holidays)
    return ((pd.Timestamp(y, m, 15) - CBD) + CBD).date().isoformat()
last = max(d for d in dm.distribution_date if d[:7] <= period); y, m = int(last[:4]), int(last[5:7])
nxt = proj(y + (m == 12), m % 12 + 1)
SEAS = proj(y + 1, 5)  # seasonal test: May of next year (after the Feb-Apr tax-refund window); per deck slide 6
NXT_B, SEAS_B = "next distribution (projected)", "seasonal test (post tax-refund season, projected)"

def fmt(v, unit):
    return {"x": f"{v:.2f}x", "fraction": f"{v*100:.1f}%", "pts": (f"{v*100:+.1f} pts" if abs(v) >= 0.0005 else "0.0 pts"), "months": f"{v:.0f} months", "usd": f"${v:,.0f}"}[unit]
xb = pd.read_csv(out.parent.parent / "cashflow/tables/ex_breakeven_positions.csv").drop_duplicates("position").set_index("position")
def cur(r):  # break-even is a lower bound where no loss occurs up to the highest CNL tested (cashflow is_lower_bound)
    lb = r.trigger == "breakeven_multiple" and r.position in xb.index and bool(xb.loc[r.position].is_lower_bound)
    return ("≥" if lb else "") + fmt(r.current, r.unit)
def thr(r):
    if r.trigger == "oc_below_target_months": return f"{fmt(r.threshold, r.unit)} in a row"
    return f"{'below' if r.direction == 'below' else 'above'} {fmt(r.threshold, r.unit)}"
def line(r): return fmt(r.threshold, r.unit) if r.trigger != "oc_below_target_months" else f"{r.threshold:.0f}"
def wr(pos, trig): return w[(w.position == pos) & (w.trigger == trig)].iloc[0]

SEAS_NOTE = "a Dec-Feb breach no worse than the same months last year does not change the view on its own"
LAB = {2: "2 · 2025-1 E", 3: "3 · 2025-1 Residual", 4: "4 · 2024-5 C", 6: "6 · 2024-1 D", 7: "7 · 2024-1 Residual"}
# (position, trigger, plain-English signal, check date, basis, action if it trips)  -- action text is judgement
SPEC = [
 (2, "breakeven_multiple", "Class E break-even multiple (loss multiple at which it first loses principal)", nxt, NXT_B, "Breach means cashflow shows principal loss in the downside: 2025-1 E moves to Warning (note gate met); re-run cashflow downside. Within 0.02x of the line counts as near"),
 (2, "xs_margin", "2025-1 E: excess spread minus net loss rate, trailing 3 months vs EART peers at the same age", SEAS, SEAS_B, f"Below the peer 25th percentile at this date: 2025-1 E would be breached on this trigger but stays on Watch (a note needs principal loss in base or downside, or a break-even breach, to reach Warning); {SEAS_NOTE}"),
 (3, "residual_halfcash_multiple", "Loss multiple at which 2025-1 residual cash halves", nxt, NXT_B, "Now near (within the 0.02x tolerance band of the line); breaching by more than 0.02x makes one breached and one near, still Watch; it moves to Warning if downside cash as % of base also breaches (two breached)"),
 (3, "xs_margin", "2025-1 excess spread minus net loss rate, trailing 3 months", SEAS, SEAS_B, f"Below zero at this date: 2025-1 Residual moves to Warning (rule: one breached and two near); {SEAS_NOTE}"),
 (4, "breakeven_multiple", "Class C break-even multiple", nxt, NXT_B, "Move 2024-5 C to Watch"),
 (4, "extension_rate", "2024-5 extension rate (hides delinquency; read with 60+ DQ)", nxt, NXT_B, "Move 2024-5 C to Watch and review extension policy"),
 (6, "xs_margin", "2024-1 D: excess spread minus net loss rate, trailing 3 months vs EART peers at the same age", nxt, NXT_B, "Below the peer 25th percentile: second breached trigger with the CE proxy, but 2024-1 D stays on Watch unless cashflow shows principal loss in base or downside or the break-even multiple breaches (note gate)"),
 (6, "ce_proxy_vs_typical", "Class D hard CE / base remaining losses vs typical for BBB (proxy, judgement)", nxt, NXT_B, "Already breached: the one breached trigger is a judgement/proxy test, so 2024-1 D stays on Watch; Warning only if cashflow shows principal loss in base or downside or the break-even multiple breaches"),
 (7, "residual_halfcash_multiple", "Loss multiple at which 2024-1 residual cash halves", nxt, NXT_B, "Already breached: Warning stays"),
 (7, "oc_below_target_months", "2024-1 months in a row with OC (overcollateralization) below target", nxt, NXT_B, "At 3 months the trigger breaches: Warning stays and residual cash stays cut off"),
]
rows = []
for pos, trig, sig, cd, basis, act in SPEC:
    r = wr(pos, trig)
    rows.append(dict(position_id=pos, position=LAB[pos], signal=sig, threshold=thr(r), current=cur(r), status=r.status,
                     check_date=cd, check_date_basis=basis, action_if_trips=act))
# position 7 keep condition (deck slide 6): margin positive AND OC at target -> withdraw the Warning
o = oc[oc.deal == "2024-1"].iloc[-1]; ok_m = o.xs_margin_t3 > 0; ok_o = not bool(o.below_target)
rows.append(dict(position_id=7, position=LAB[7], signal="Keep test: 2024-1 trailing-3m margin above zero AND OC at target",
    threshold="margin above 0.0 pts and OC gap at or above $0",
    current=f"margin {o.xs_margin_t3*100:+.1f} pts; OC gap {'-' if o.oc_gap < 0 else ''}${abs(o.oc_gap)/1e6:.1f}m",
    status="met" if ok_m and ok_o else "not met", check_date=nxt, check_date_basis=NXT_B,
    action_if_trips="Both met: withdraw the Warning on 2024-1 Residual"))
o5 = oc[oc.deal == "2024-5"].iloc[-1]  # info-only row: margin is not a scored trigger for 2024-5
rows.append(dict(position_id=4, position=LAB[4], signal="2024-5 excess spread minus net loss rate, trailing 3 months (info only, not scored)",
    threshold="not scored", current=f"{fmt(o5.xs_margin_t3, 'pts')} (current month {fmt(o5.xs_margin, 'pts')})", status="info only, not scored",
    check_date=nxt, check_date_basis=NXT_B,
    action_if_trips="No change to the call: watched because 2024-5 residual cash depends on the margin; Class C cushion is unaffected unless losses run far above the downside (no principal loss in any tested case, coverage_multiples.csv)"))
PRIMARY = {(2, "breakeven_multiple"), (3, "xs_margin"), (4, "breakeven_multiple"), (6, "ce_proxy_vs_typical"), (7, "keep_test")}  # row that decides the call; judgement
KEY = {"Class E break-even multiple (loss multiple at which it first loses principal)": "breakeven_multiple", "2025-1 E: excess spread minus net loss rate, trailing 3 months vs EART peers at the same age": "xs_margin_e", "2025-1 excess spread minus net loss rate, trailing 3 months": "xs_margin", "Class C break-even multiple": "breakeven_multiple",
       "Class D hard CE / base remaining losses vs typical for BBB (proxy, judgement)": "ce_proxy_vs_typical"}
for x in rows: x["primary"] = (x["position_id"], "keep_test" if x["signal"].startswith("Keep test") else KEY.get(x["signal"], "")) in PRIMARY
wc = pd.DataFrame(rows).sort_values("position_id", kind="stable").reset_index(drop=True)
save(wc, out, "what_would_change.csv")
for pid, g in wc.groupby("position_id"): save(g.reset_index(drop=True), out, f"what_would_change_pos{pid}.csv")

# --- headlines
SHORT = {"breakeven_multiple": "break-even multiple", "remaining_loss_multiple": "remaining-loss multiple", "xs_margin": "excess spread minus net loss (3m)",
         "ce_proxy_vs_typical": "hard CE vs typical for rating", "residual_halfcash_multiple": "half-cash loss multiple",
         "residual_downside_pct_of_base": "downside cash as % of base", "oc_below_target_months": "months OC below target",
         "extension_rate": "extension rate", "dq_60plus": "60+ DQ", "interest_carryover": "interest carryover", "reserve_draw": "reserve draws"}
def trig_txt(r): return f"{SHORT[r.trigger]} {cur(r)} vs line {line(r)}"
RANK = {"breached": 0, "near": 1, "ok": 2}
def top(pos):
    g = w[w.position == pos].copy(); g["k"] = g.status.map(RANK); return g.sort_values("k", kind="stable").iloc[0]
LBL = {"reduce candidate": "Warning", "watch": "Watch", "hold": "Stable", "closed": "Repaid"}
H = {}
for pos, c in calls.call.items():
    if c == "closed":
        H[pos] = f"Repaid: repaid in full; ${ps.loc[pos].cash_since_closing/1e6:.1f}m received since closing"; continue
    g = w[(w.position == pos) & w.status.isin(["breached", "near"])].copy(); g["k"] = g.status.map(RANK)
    if len(g): why = "; ".join(f"{trig_txt(r)} ({r.status})" for r in g.sort_values("k", kind="stable").head(2).itertuples())
    else: why = f"nothing near; tightest {trig_txt(top(pos))}"
    H[pos] = f"{LBL[c]}: {why}"
hp = pd.DataFrame([dict(position_id=p, position=f"{calls.loc[p].deal} {calls.loc[p].cls}", call=calls.loc[p].call, headline=h) for p, h in H.items()])
save(hp, out, "position_headlines.csv")
for pid, g in hp.groupby("position_id"): save(g.reset_index(drop=True), out, f"headline_pos{pid}.csv")

W = {0: "no", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven"}
n = calls.call.value_counts(); ind = lambda c: ", ".join(f"{calls.loc[p].deal} {calls.loc[p].cls}" for p in calls.index[calls.call == c])
parts = [f"{W[n.get('reduce candidate',0)].capitalize()} position needs action: {ind('reduce candidate')} (Warning)",
         f"{W[n.get('watch',0)]} on Watch: {ind('watch')}", f"{W[n.get('hold',0)]} Stable: {ind('hold')}", f"{W[n.get('closed',0)]} Repaid"]
save(pd.DataFrame([dict(headline="; ".join(parts))]), out, "monitor_headline.csv")

# --- Monitor positions table (6 columns)
ORD = {"reduce candidate": 0, "watch": 1, "hold": 2, "closed": 3}
mr = []
for pos in calls.index:
    s, c = summ.loc[pos], calls.loc[pos]; cls = c.cls
    if c.call == "closed": bal, cush, trg = "repaid", "n/a", "repaid in full"
    else:
        bal = f"${s.balance_held/1e6:.1f}m" if pd.notna(s.balance_held) and cls != "Residual" else "100% of certificates"
        cush = (f"≥{xb.loc[pos].breakeven_multiple_lb:.2f}x" if pos in xb.index and xb.loc[pos].is_lower_bound  # lower bound per cashflow
                else f"{s.coverage_multiple:.2f}x") if pd.notna(s.coverage_multiple) else "n/a"
        trg = trig_txt(top(pos))
    mr.append(dict(call=c.call, position=f"{pos} · {c.deal} {cls}", balance_or_share=bal, cushion_estimate=cush,
                   cash_last_6m=s.cash_last6m, top_trigger=trg, _o=ORD[c.call]))
mt = pd.DataFrame(mr).sort_values(["_o"], kind="stable").drop(columns="_o")
save(mt, out, "monitor_positions.csv")

# --- deal headlines (OC and protection sentence), one per portfolio deal
pn = pd.read_csv(out / "protection_now.csv").drop_duplicates("deal")
def dh(r):
    oc_txt = (f"OC {r.oc_pct*100:.2f}% at its {r.oc_target_pct_of_pool*100:.2f}% target" if r.months_below_target == 0 else
              f"OC {r.oc_pct*100:.2f}% below its {r.oc_target_pct_of_pool*100:.2f}% target for {r.months_below_target:.0f} months (gap ${abs(r.oc_gap)/1e6:.1f}m)")
    prot = "no reserve draws or interest carryover" if r.reserve_draws_since_closing == 0 and r.months_with_carryover == 0 else "reserve draws or interest carryover present"
    return f"{oc_txt}; {prot}; clean-up call about {r.months_to_clean_up_call_est:.0f} months away (estimate, whether it is called is an assumption)"
dd = pd.DataFrame([dict(deal=r.deal, headline=dh(r)) for r in pn.itertuples()])
save(dd, out, "deal_headlines.csv")
for d, g in dd.groupby("deal"): save(g.reset_index(drop=True), out, f"headline_deal_{d}.csv")
