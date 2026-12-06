"""Position status: face, balance held, factor, cash received (period / last 6m / since closing), coupon, status."""
import pandas as pd
from _common import setup, load, upto, positions, save

period, out = setup()
pm = upto(load("position_monthly.csv"), period).sort_values(["position", "distribution_date"])
pos = positions()
rows = []
for _, p in pos.iterrows():
    g = pm[pm.position == p.position]
    last, l6 = g.iloc[-1], g.tail(6)
    resid = pd.isna(p.face_held_usd)
    repaid = (not resid) and last.end_balance_held == 0
    rep_date = g[g.end_balance_held == 0].distribution_date.min() if repaid else None
    rows.append(dict(
        position=p.position, deal=p.deal, cls=p["class"], period=period,
        distribution_date=last.distribution_date, months_seasoned=last.months_seasoned,
        face_held=None if resid else p.face_held_usd, residual_share=p.residual_share if resid else None,
        balance_held=None if resid else last.end_balance_held,
        note_factor=None if resid else last.note_factor, coupon=None if resid else last.coupon,
        cash_period=last.total_cash_received, cash_last6m=l6.total_cash_received.sum(),
        cash_since_closing=last.cum_cash_received,
        status="Repaid (closed)" if repaid else ("Residual (equity)" if resid else "Outstanding"),
        repaid_date=rep_date,
        principal_returned_pct_of_face=None if resid else g.principal_received.sum() / p.face_held_usd,
        nature="reported"))
save(pd.DataFrame(rows), out, "position_status.csv")
