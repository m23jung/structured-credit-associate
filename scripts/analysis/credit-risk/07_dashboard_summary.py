"""Dashboard feeds: portfolio KPIs and a one-row-per-position summary (call, reason, CE change, coverage)."""
import pandas as pd
from _common import setup, save

period, out = setup()
ps = pd.read_csv(out / "position_status.csv"); pn = pd.read_csv(out / "protection_now.csv")
cov = pd.read_csv(out / "coverage_multiples.csv").set_index("position")
res = pd.read_csv(out / "residual_sensitivity.csv").set_index("position")
calls = pd.read_csv(out / "position_calls.csv").set_index("position"); w = pd.read_csv(out / "watchlist.csv")

rows = []
for _, p in ps.iterrows():
    n = pn[pn.position == p.position].iloc[0]; pos = p.position
    flagged = w[(w.position == pos) & w.status.isin(["near", "breached"])]
    reason = "; ".join(f"{r.metric} ({r.status})" for r in flagged.itertuples()) or ("repaid in full" if calls.loc[pos].call == "closed" else "no trigger near")
    rows.append(dict(position=pos, deal=p.deal, cls=p.cls, status=p.status, balance_held=p.balance_held,
        ce_now=n.ce_now, ce_6m_ago=n.ce_6m_ago, ce_change_6m=n.ce_now - n.ce_6m_ago if pd.notna(n.ce_now) else None,
        coverage_multiple=cov.multiple_lower_bound.get(pos) if pos in cov.index else res.halfcash_breakeven_multiple.get(pos),
        coverage_basis=("break-even multiple (estimate)" if pos in cov.index else "half-cash break-even multiple (estimate)") if (pos in cov.index or pos in res.index) else None,
        cash_last6m=p.cash_last6m, call=calls.loc[pos].call, watch_flag=calls.loc[pos].call in ("watch", "reduce candidate"), watch_reason=reason))
summ = pd.DataFrame(rows); save(summ, out, "position_summary.csv")
open_ = ps[~ps.status.str.startswith("Repaid")]
kpi = pd.DataFrame([
    ("balance_held_usd", ps.balance_held.sum(), "reported"), ("open_positions", len(open_), "reported"),
    ("closed_positions", len(ps) - len(open_), "reported"), ("cash_this_period_usd", ps.cash_period.sum(), "reported"),
    ("cash_last6m_usd", ps.cash_last6m.sum(), "reported"), ("cash_since_closing_usd", ps.cash_since_closing.sum(), "reported"),
    ("watchlist_positions", int(summ.watch_flag.sum()), "estimate")], columns=["kpi", "value", "nature"])
save(kpi, out, "portfolio_kpis.csv")
