"""Back-test: run the waterfall from closing on ACTUAL pool balances and available funds; compare with reported
note balances, OC, reserve and residual cash. Free-run (errors accumulate) and one-step (state reset monthly).
Pass criteria (fixed before looking at results; do not loosen):
  portfolio deals, free-run: max |note balance err| <= 0.10% of original pool; max |OC err| <= 0.10% of original pool;
  cumulative residual cash within 1% of reported (or <= 0.05% of original pool if reported cum residual is tiny);
  no single month |residual err| > 0.25% of original pool.
Usage: .venv/bin/python scripts/analysis/cashflow/01_backtest.py --period 2026-11"""
from common import *

period = args_period()
dm, cm, dt_, dc, pos = load_all()
lines = load_lines()
dm = dm[dm.distribution_date <= pd.Timestamp(period + "-28")].merge(lines, on=["deal", "distribution_date"], how="left")
cm = cm[cm["class"] != "Class N"].assign(k=lambda d: d["class"].str.replace("Class ", ""))
PORT = set(pos.deal.astype(str))
rows, summ = [], []
for deal, d in dm.groupby("deal"):
    d = d.sort_values("distribution_date").reset_index(drop=True)
    rr, misc = fee_params(d, d)
    P = DealParams(deal, dt_, dc, rr, misc)
    c = cm[cm.deal == deal]
    cb = {k: g.set_index("distribution_date") for k, g in c.groupby("k")}
    st = new_state(P)  # free-run state
    prev = d.closing_date.iloc[0]
    prev_res, prev_car = P.reserve0, {k: 0.0 for k in P.classes}
    for i, r in d.iterrows():
        fee_frac = days360(P.cutoff, r.collection_period_end) / 30.0 if i == 0 else 1.0
        d30, dact = days360(prev, r.distribution_date), (r.distribution_date - prev).days
        cash_in = r.available_funds - r.res_wd
        args = (r.pool_beg, r.pool_end, cash_in, r.liq, r.fees_coll, fee_frac, d30, dact)
        o = waterfall(P, st, *args)
        # one-step: actual beginning state
        st1 = dict(bal={k: float(cb[k].loc[r.distribution_date, "beg_balance"]) for k in P.classes}, carry=dict(prev_car),
                   reserve=prev_res)
        o1 = waterfall(P, st1, *args)
        rep_notes = sum(float(cb[k].loc[r.distribution_date, "end_balance"]) for k in P.classes)
        rep_res = r.residual_plus_class_n_cash if P.has_n else r.residual_cash
        rep_res = 0.0 if pd.isna(rep_res) else rep_res
        rows.append(dict(deal=deal, distribution_date=r.distribution_date.date(), months_seasoned=r.months_seasoned,
                         portfolio=deal in PORT, original_pool=P.pool0,
                         rep_notes_end=rep_notes, mod_notes_end=o["notes_end"], rep_oc=r.oc_amount, mod_oc=o["oc"],
                         rep_reserve_end=r.reserve_end, mod_reserve_end=o["reserve_end"],
                         rep_residual=rep_res, mod_residual=o["residual"],
                         onestep_notes_end=o1["notes_end"], onestep_residual=o1["residual"],
                         rep_interest=r.note_interest, mod_interest=o["interest"]))
        prev = r.distribution_date
        prev_res = float(r.reserve_end)
        prev_car = {k: float(cb[k].loc[r.distribution_date, "interest_carryover"] or 0) for k in P.classes}
bt = pd.DataFrame(rows)
bt["err_notes"] = bt.mod_notes_end - bt.rep_notes_end
bt["err_oc"] = bt.mod_oc - bt.rep_oc
bt["err_reserve"] = bt.mod_reserve_end - bt.rep_reserve_end
bt["err_residual"] = bt.mod_residual - bt.rep_residual
bt["err_notes_onestep"] = bt.onestep_notes_end - bt.rep_notes_end
bt["err_residual_onestep"] = bt.onestep_residual - bt.rep_residual
bt["err_interest"] = bt.mod_interest - bt.rep_interest
for s in ["notes", "oc", "residual", "notes_onestep", "residual_onestep", "interest"]:
    bt["pct_" + s] = bt["err_" + s] / bt.original_pool
save(bt, period, "backtest_monthly.csv")

for deal, g in bt.groupby("deal"):
    cum_rep, cum_mod = g.rep_residual.sum(), g.mod_residual.sum()
    cum_err = (cum_mod - cum_rep) / cum_rep if cum_rep > 0 else np.nan
    cum_err_pool = abs(cum_mod - cum_rep) / g.original_pool.iloc[0]
    tests = dict(
        notes=g.pct_notes.abs().max() <= 0.0010,
        oc=g.pct_oc.abs().max() <= 0.0010,
        resid_cum=(abs(cum_err) <= 0.01) if cum_rep > 0.0005 * g.original_pool.iloc[0] else cum_err_pool <= 0.0005,
        resid_month=g.pct_residual.abs().max() <= 0.0025)
    summ.append(dict(deal=deal, portfolio=deal in PORT, months=len(g),
                     max_abs_pct_notes_freerun=g.pct_notes.abs().max(), final_pct_notes_freerun=g.pct_notes.iloc[-1],
                     max_abs_pct_oc=g.pct_oc.abs().max(), max_abs_pct_notes_onestep=g.pct_notes_onestep.abs().max(),
                     max_abs_pct_residual_month=g.pct_residual.abs().max(),
                     max_abs_pct_residual_onestep=g.pct_residual_onestep.abs().max(),
                     max_abs_reserve_err=g.err_reserve.abs().max(), cum_residual_reported=cum_rep,
                     cum_residual_model=cum_mod, cum_residual_err_pct=cum_err, cum_residual_err_pct_of_pool=cum_err_pool,
                     max_abs_pct_interest=g.pct_interest.abs().max(),
                     pass_notes=tests["notes"], pass_oc=tests["oc"], pass_resid_cum=tests["resid_cum"],
                     pass_resid_month=tests["resid_month"], PASS=all(tests.values())))
s = pd.DataFrame(summ)
save(s, period, "backtest_summary.csv")
pd.set_option("display.width", 250, "display.max_columns", 30)
print(s[["deal", "portfolio", "max_abs_pct_notes_freerun", "max_abs_pct_oc", "max_abs_pct_residual_month",
         "cum_residual_err_pct", "max_abs_pct_notes_onestep", "PASS"]].round(5).to_string())
print("portfolio deals pass:", bool(s[s.portfolio].PASS.all()), "| all deals pass:", int(s.PASS.sum()), "/", len(s))
