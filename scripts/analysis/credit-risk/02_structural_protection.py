"""CE / OC / reserve / carryover / DQ-trigger headroom / clean-up-call timing for the 4 portfolio deals."""
import numpy as np, pandas as pd
from _common import setup, load, upto, positions, save

period, out = setup()
pos = positions()
deals = sorted(pos.deal.unique())
dm = upto(load("deal_monthly.csv"), period)
dm = dm[dm.deal.isin(deals)].sort_values(["deal", "distribution_date"])
cm = upto(load("class_monthly.csv"), period)
terms = load("deal_terms.csv").set_index("deal")
TOL = 1.0  # $1 rounding tolerance on OC vs target

# OC history with consecutive months below target
dm["oc_gap"] = dm.oc_amount - dm.oc_target
dm["below_target"] = dm.oc_gap < -TOL
def run(s):
    n, o = 0, []
    for b in s:
        n = n + 1 if b else 0
        o.append(n)
    return o
dm["months_below_target_consec"] = dm.groupby("deal").below_target.transform(run)
dm["xs_margin"] = dm.excess_spread_annualized - dm.annualized_net_loss_rate  # excess spread minus annualized net loss rate
dm["xs_margin_t3"] = dm.groupby("deal").xs_margin.transform(lambda x: x.rolling(3).mean())  # trailing-3-month mean, damps seasonality
dm["xs_below_zero"] = dm.xs_margin < 0
dm["months_xs_below_zero_consec"] = dm.groupby("deal").xs_below_zero.transform(run)
dm["oc_target_pct_of_pool"] = dm.oc_target / dm.pool_end
cols = ["deal", "distribution_date", "months_seasoned", "pool_end", "oc_amount", "oc_target", "oc_gap", "oc_pct",
        "oc_target_pct_of_pool", "below_target", "months_below_target_consec", "reserve_end", "reserve_required",
        "reserve_draw", "residual_cash", "excess_spread_annualized", "annualized_net_loss_rate", "xs_margin", "xs_margin_t3", "months_xs_below_zero_consec", "dq_60_plus_pct", "dq_trigger", "extension_rate"]
save(dm[cols], out, "oc_history.csv")

# class CE history for held classes
held = pos[pos["class"].str.startswith("Class")].assign(cls=lambda d: d["class"])
ce = cm.merge(held[["deal", "cls"]], left_on=["deal", "class"], right_on=["deal", "cls"])
ce = ce[["deal", "class", "distribution_date", "end_balance", "credit_enhancement", "interest_carryover", "interest_paid"]]
ce = ce.merge(dm[["deal", "distribution_date", "months_seasoned"]], on=["deal", "distribution_date"])
save(ce, out, "ce_history.csv")

# position-level protection now
rows = []
for _, p in pos.iterrows():
    d = dm[dm.deal == p.deal]; last = d.iloc[-1]; ago6 = d.iloc[-7] if len(d) > 6 else d.iloc[0]
    t = terms.loc[p.deal]
    callpool = t.clean_up_call_pct * t.original_pool_balance
    rate = (last.pool_end / ago6.pool_end) ** (1 / 6)  # geometric monthly run-off, trailing 6m
    m_call = 0 if last.pool_end <= callpool else float(np.ceil(np.log(callpool / last.pool_end) / np.log(rate)))
    r = dict(position=p.position, deal=p.deal, cls=p["class"], distribution_date=last.distribution_date,
             oc_amount=last.oc_amount, oc_target=last.oc_target, oc_gap=last.oc_gap, oc_pct=last.oc_pct,
             oc_target_pct_of_pool=last.oc_target_pct_of_pool, months_below_target=last.months_below_target_consec,
             months_below_target_last12=int(d.tail(12).below_target.sum()),
             reserve_end=last.reserve_end, reserve_draws_since_closing=d.reserve_draw.sum(),
             dq_60_plus_pct=last.dq_60_plus_pct, dq_trigger=last.dq_trigger,
             dq_trigger_headroom=last.dq_trigger - last.dq_60_plus_pct, dq_trigger_hit=last.dq_trigger_hit,
             extension_rate=last.extension_rate, pool_factor=last.pool_factor,
             clean_up_call_pool=callpool, months_to_clean_up_call_est=m_call,
             clean_up_call_nature="estimate: geometric run-off at trailing-6m pace; whether servicer calls is an assumption")
    if p["class"].startswith("Class"):
        c = ce[(ce.deal == p.deal) & (ce["class"] == p["class"])].sort_values("distribution_date")
        repaid = c.iloc[-1].end_balance == 0
        r.update(repaid=repaid, ce_now=None if repaid else c.iloc[-1].credit_enhancement,
                 ce_closing=c.iloc[0].credit_enhancement,
                 ce_6m_ago=None if repaid else c.iloc[-7].credit_enhancement,
                 interest_carryover_now=c.iloc[-1].interest_carryover,
                 months_with_carryover=int((c.interest_carryover > 0).sum()))
    else:
        r.update(repaid=False)
    rows.append(r)
save(pd.DataFrame(rows), out, "protection_now.csv")

# residual cash, last 6 distributions, residual positions' deals (shows when the cut-off started)
rd = dm[dm.deal.isin(pos[pos["class"] == "Residual"].deal)].groupby("deal").tail(6)[
    ["deal", "distribution_date", "residual_cash", "oc_gap", "months_below_target_consec", "pool_end"]].copy()
rd["residual_cash_mom_chg"] = dm.groupby("deal").residual_cash.diff().loc[rd.index]
save(rd, out, "residual_cash_last6.csv")
