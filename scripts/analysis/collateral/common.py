"""Shared helpers for collateral scripts. Reads only data/processed and data/static."""
import argparse, os
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
P = lambda *a: os.path.join(ROOT, *a)


def args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", required=True, help="YYYY-MM = month of distribution date")
    return ap.parse_args().period


def outdir(period):
    d = P("findings", period, "collateral", "tables")
    os.makedirs(d, exist_ok=True)
    return d


def save(df, period, name):
    f = os.path.join(outdir(period), name)
    df.to_csv(f, index=False, float_format="%.6g")
    print("wrote", os.path.relpath(f, ROOT), len(df), "rows")


def load(period):
    """deal_monthly up to period, with derived columns; returns (dm, portfolio_deals)."""
    dm = pd.read_csv(P("data/processed/deal_monthly.csv"), parse_dates=["distribution_date"])
    end = pd.Period(period, "M").end_time
    dm = dm[dm.distribution_date <= end].sort_values(["deal", "distribution_date"]).copy()
    dm["ym"] = dm.distribution_date.dt.to_period("M")
    dm["stress"] = dm.dq_60_plus_pct + dm.extension_rate  # 60+ DQ plus extended
    # prepay proxy: level-pay scheduled principal from WA APR / remaining term (estimate)
    r = dm.wa_apr / 12
    n = dm.wa_remaining_term.clip(lower=1)
    sched = dm.pool_beg * r / ((1 + r) ** n - 1)
    dm["smm_proxy"] = ((dm.principal_collections - sched) / (dm.pool_beg - sched)).clip(lower=0)
    dm["cpr_proxy"] = 1 - (1 - dm.smm_proxy) ** 12
    dm["dq_91_plus_pct"] = dm.dq_91_plus / dm.pool_end  # proxy: $ 91+ over end pool
    dm["prin_coll_rate_ann"] = dm.principal_collections / dm.pool_beg * 12
    pos = pd.read_csv(P("data/static/positions.csv"))
    return dm, sorted(pos.deal.unique())


def windows(g, k=6):
    """Per deal: label rows last6 / prior6 / yoy (same 6 dist months a year earlier)."""
    g = g.sort_values("distribution_date")
    last = g.tail(k)
    prior = g.iloc[-2 * k:-k]
    months = set(last.ym)
    yoy = g[g.ym.isin({m - 12 for m in months})]
    return {"last6": last, "prior6": prior, "yoy6": yoy}


def agg(w):
    """Aggregate a window of monthly rows to rate metrics (pool-weighted for rates)."""
    if len(w) == 0:
        return {}
    b = w.pool_beg.sum()
    return dict(
        n_months=len(w), first_dist=w.distribution_date.min().date(), last_dist=w.distribution_date.max().date(),
        months_seasoned_end=w.months_seasoned.iloc[-1],
        ann_net_loss_rate=w.net_losses.sum() / b * 12,
        ann_gross_co_rate=w.gross_chargeoffs.sum() / b * 12,
        cnl_ratio=w.cnl_ratio.iloc[-1], cum_recovery_rate=w.cum_recovery_rate.iloc[-1],
        dq_31_plus_pct=w.dq_31_plus_pct.mean(), dq_60_plus_pct=w.dq_60_plus_pct.mean(),
        dq_91_plus_pct=w.dq_91_plus_pct.mean(), extension_rate=w.extension_rate.mean(),
        stress_60dq_plus_ext=w.stress.mean(),
        cpr_proxy=w.cpr_proxy.mean(), prin_coll_rate_ann=w.principal_collections.sum() / b * 12,
        pool_factor=w.pool_factor.iloc[-1], excess_spread_annualized=w.excess_spread_annualized.mean(),
        wa_apr=w.wa_apr.mean(),
        severity_proxy=1 - w.net_liquidation_proceeds.sum() / w.gross_chargeoffs.sum() if w.gross_chargeoffs.sum() else np.nan,
    )


def mix_features():
    """Cutoff pool features per deal from pool_strats + deal_terms (all fractions / points). LTV definitions differ by deal (LTV vs Wholesale LTV)."""
    p = pd.read_csv(P("data/processed/pool_strats.csv"))
    t = pd.read_csv(P("data/processed/deal_terms.csv")).set_index("deal")
    f = pd.DataFrame(index=t.index)
    f["wa_apr"] = t.wa_apr; f["wa_orig_term"] = t.wa_original_term_months
    f["bureau_score"] = t.wa_bureau_score; f["proprietary_score"] = t.wa_proprietary_score
    f["initial_oc_pct"] = t.initial_oc_pct; f["oc_target_pct"] = t.oc_target_pct
    c = p[(p.dimension == "Composition") & (p.bucket == "Percent of Aggregate Principal Balance") & (p.column == "New")]
    f["new_pct"] = c.groupby("deal").value.first()
    l = p[p.dimension.isin(["LTV", "Wholesale LTV"]) & p.bucket.str.startswith("Weighted Average")]
    f["wa_ltv"] = l.groupby("deal").value.first()
    s = p[p.dimension.str.startswith("Geographic") & (p.column == "% of Aggregate Principal Balance") & (p.bucket != "Total")]
    f["top_state_pct"] = s.groupby("deal").value.apply(lambda x: x.max() if len(x) else np.nan)
    f["top5_state_pct"] = s.groupby("deal").value.apply(lambda x: x.nlargest(5).sum())
    b = p[p.dimension.isin(["Credit Bureau Score", "FICO Score"]) & p.bucket.str.startswith("Less than 540")]
    f["bureau_lt540_pct"] = b.groupby("deal").value.first()
    pr = p[(p.dimension == "Proprietary Credit Score") & p.bucket.str.startswith("Less than")]
    f["prop_lowest_bucket_pct"] = pr.groupby("deal").value.first()
    o = p[(p.dimension == "Original Term to Scheduled Maturity") & (p.column == "% of Aggregate Principal Balance") & p.bucket.str.contains("73")]
    f["term_73plus_pct"] = o.groupby("deal").value.first()
    return f.reset_index()
