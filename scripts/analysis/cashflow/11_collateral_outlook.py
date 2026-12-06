"""Step 1 of the Outlook page: collateral outlook per portfolio deal, next 6 months vs last 6 (ESTIMATES; new reporting of existing model output,
no assumption changed). Reads proj_monthly_{base,downside}.csv, deal_monthly and collateral's seasonality_index.csv.
60+ DQ is NOT modelled: the direction is a proxy = last-6m actual + collateral's median calendar-month change (cal_month = distribution month).
Usage: .venv/bin/python scripts/analysis/cashflow/11_collateral_outlook.py --period 2026-11"""
from proj import *

period = args_period()
T = out_dir(period)
X = load_ctx(period)
dm = X["dm"]
seas = pd.read_csv(ROOT / "findings" / period / "collateral" / "tables" / "seasonality_index.csv").set_index("cal_month")
rd = lambda n: pd.read_csv(T / n, dtype={"deal": str})
proj = {s: rd(f"proj_monthly_{s}.csv") for s in ("base", "downside")}
BASE_NOTE = "Base = calibrated expected case (bias factor and seasonal level from the hindcast; see calibration_factor.csv)"
rows, mrows, orows = [], [], []
for d in X["live"]:
    g = dm[dm.deal == d].sort_values("distribution_date").tail(7).reset_index(drop=True)  # 7 rows: 6 months plus the start level
    l6 = g.iloc[1:]
    now = g.iloc[-1]
    nl6, pb6 = l6.net_losses.sum(), l6.pool_beg.sum()
    dq0, dq_now = g.iloc[0].dq_60_plus_pct, now.dq_60_plus_pct
    last_months = l6.distribution_date.dt.month.tolist()
    seas_last6 = seas.loc[last_months, "dq_60_plus_pct_mom_median"].sum()
    for s in ("base", "downside"):
        p = proj[s][proj[s].deal == d].sort_values("t").head(6)
        nxt = p.distribution_date.pipe(pd.to_datetime).dt.month.tolist()
        seas_next = seas.loc[nxt, "dq_60_plus_pct_mom_median"].sum()
        rows.append(dict(deal=d, scenario=s, last6_net_loss=nl6, next6_net_loss=p.net_loss.sum(), next6_vs_last6=p.net_loss.sum() / nl6,
                         last6_annualized_nl_rate=nl6 / pb6 * 12, next6_annualized_nl_rate=p.net_loss.sum() / p.pool_beg.sum() * 12,
                         pool_now=now.pool_end, pool_after_6m=p.pool_end.iloc[-1],
                         dq60_start_last6=dq0, dq60_now=dq_now, dq60_change_last6_actual=dq_now - dq0, dq60_change_last6_seasonal_median=seas_last6,
                         dq60_change_next6_seasonal_median=seas_next, dq60_proxy_after_6m=dq_now + seas_next,
                         dq60_direction_next6=("up" if seas_next > 0 else "down"), note=BASE_NOTE if s == "base" else "Downside changes loss severity and recoveries only, not DQ; DQ direction is the same seasonal proxy"))
        lvl = dq_now
        for r in p.itertuples():
            m_ = pd.Timestamp(r.distribution_date).month
            lvl += seas.loc[m_, "dq_60_plus_pct_mom_median"]
            mrows.append(dict(deal=d, scenario=s, distribution_date=r.distribution_date, cal_month=m_, net_loss=r.net_loss, pool_beg=r.pool_beg,
                              annualized_nl_rate=r.net_loss / r.pool_beg * 12, seasonal_dq60_mom_median=seas.loc[m_, "dq_60_plus_pct_mom_median"],
                              seasonal_nl_rate_mom_median=seas.loc[m_, "annualized_net_loss_rate_mom_median"], dq60_proxy_level=lvl,
                              seasonal_n_obs=seas.loc[m_, "n_obs"]))
        for r in p.itertuples():
            orows.append(dict(deal=d, scenario=s, distribution_date=r.distribution_date, oc=r.oc, oc_target=r.oc_target, oc_gap=r.oc - r.oc_target,
                              residual_cash=r.residual, net_loss=r.net_loss, annualized_nl_rate=r.net_loss / r.pool_beg * 12,
                              excess_spread_annualized=(r.interest_collections - r.fees - r.note_interest) / r.pool_beg * 12))
save(pd.DataFrame(rows), period, "collateral_outlook.csv")
save(pd.DataFrame(mrows), period, "collateral_outlook_monthly.csv")
O = pd.DataFrame(orows)
first = O[O.residual_cash > 0].groupby(["deal", "scenario"]).distribution_date.min().rename("first_residual_month_in_window")
O = O.merge(first, on=["deal", "scenario"], how="left")
save(O, period, "deal_oc_es_path.csv")
Sm = O.sort_values("distribution_date").groupby(["deal", "scenario"]).agg(oc_after_6m=("oc", "last"), oc_target_after_6m=("oc_target", "last"),
        avg_excess_spread=("excess_spread_annualized", "mean"), avg_nl_rate=("annualized_nl_rate", "mean"), first_residual_month=("first_residual_month_in_window", "first")).reset_index()
Sm.insert(4, "oc_gap_after_6m", Sm.oc_after_6m - Sm.oc_target_after_6m)
save(Sm, period, "deal_oc_es_summary.csv")
print(pd.DataFrame(rows).round(4).to_string())
