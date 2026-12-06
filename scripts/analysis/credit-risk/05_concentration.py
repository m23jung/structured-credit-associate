"""Concentration: issuer/servicer/sector, deal & vintage exposure, pool mix, shared collateral, platform signals."""
import pandas as pd
from _common import setup, load, upto, positions, save

period, out = setup()
pos = positions(); ps = pd.read_csv(out / "position_status.csv")
# exposure by deal / vintage (current balance held; residuals have no note balance -> flagged)
ex = ps.assign(vintage=ps.deal.str[:4], is_residual=ps.residual_share.notna(),
               balance_held=ps.balance_held.fillna(0), face_held=ps.face_held.fillna(0))
rows = []
for dim, key in (("deal", "deal"), ("vintage", "vintage"), ("class_seniority", None)):
    if key is None:
        ex["class_seniority"] = ex.cls.map(lambda c: "Residual (equity)" if "Residual" in c else ("Senior (A)" if c.startswith("Class A") else "Mezzanine/sub (B-E)"))
        key = "class_seniority"
    g = ex.groupby(key).agg(face_held=("face_held", "sum"), balance_held=("balance_held", "sum"),
                            cash_since_closing=("cash_since_closing", "sum"), positions=("position", "count")).reset_index()
    g["share_of_current_balance"] = g.balance_held / g.balance_held.sum()
    g["share_of_face"] = g.face_held / g.face_held.sum()
    g.insert(0, "dimension", dim); g = g.rename(columns={key: "bucket"}); rows.append(g)
conc = pd.concat(rows)
conc = pd.concat([conc, pd.DataFrame([
    dict(dimension="issuer", bucket="Exeter Finance (EART)", share_of_current_balance=1.0, share_of_face=1.0),
    dict(dimension="servicer", bucket="Exeter Finance", share_of_current_balance=1.0, share_of_face=1.0),
    dict(dimension="sector", bucket="Subprime auto ABS", share_of_current_balance=1.0, share_of_face=1.0)])])
conc["nature"] = "reported (balances); note residuals carry no note balance"
save(conc, out, "concentration.csv")

# shared collateral
sh = pd.DataFrame([
    dict(deal="2025-1", positions="1 (A-3, repaid), 2 (E), 3 (Residual)", note="E and residual both sit behind the same pool; residual is first-loss economics"),
    dict(deal="2024-1", positions="6 (D), 7 (Residual)", note="D and residual share the pool; residual cash is zero while OC is below target"),
    dict(deal="2024-5", positions="4 (C)", note="single position"),
    dict(deal="2024-2", positions="5 (B, repaid)", note="closed")])
save(sh, out, "shared_collateral.csv")

# pool mix at cutoff: portfolio deals vs peer median (all deals with strats)
s = load("pool_strats.csv"); terms = load("deal_terms.csv").set_index("deal")
def pct(d, dim): return d[(d.dimension == dim) & d.column.str.startswith("% of Aggregate")]
mix = []
for deal, d in s.groupby("deal"):
    m = {"deal": deal, "wa_apr": terms.wa_apr.get(deal)}
    c = d[(d.dimension == "Composition") & (d.column.str.startswith("Percent")) & (d.bucket.isin(["Used"]) | d.column.eq("Used"))]
    u = d[(d.dimension == "Composition") & (d.bucket == "Percent of Aggregate Principal Balance") & (d.column == "Used")]
    m["used_pct"] = u.value.iloc[0] if len(u) else None
    f = pct(d, "FICO Score"); lt = f[f.bucket == "Less than 540"]
    m["fico_lt540_pct"] = lt.value.iloc[0] if len(lt) else None
    st = pct(d, "Geographic Location of Obligor"); st = st[st.bucket != "Total"].sort_values("value", ascending=False)
    m["top_state"] = st.bucket.iloc[0] if len(st) else None
    m["top_state_pct"] = st.value.iloc[0] if len(st) else None
    m["top3_state_pct"] = st.value.head(3).sum() if len(st) else None
    mk = pct(d, "Vehicle Make"); mk = mk[mk.bucket != "Total"].sort_values("value", ascending=False)
    m["top_make"] = mk.bucket.iloc[0] if len(mk) else None
    m["top_make_pct"] = mk.value.iloc[0] if len(mk) else None
    t = pct(d, "Original Term to Scheduled Maturity")
    m["term_73plus_pct"] = t[t.bucket.str.startswith("73")].value.sum() if len(t) else None
    mix.append(m)
mix = pd.DataFrame(mix)
num = ["wa_apr", "used_pct", "fico_lt540_pct", "top_state_pct", "top3_state_pct", "top_make_pct", "term_73plus_pct"]
port = mix[mix.deal.isin(pos.deal.unique())].copy(); port.insert(1, "group", "portfolio deal")
med = mix[num].median().to_frame().T; med.insert(0, "deal", "peer median (all deals)"); med.insert(1, "group", "peer median")
save(pd.concat([port, med]), out, "pool_mix.csv")

# platform signals: all deals at same seasoning
dm = upto(load("deal_monthly.csv"), period)
sig = []
for m in (6, 12, 18):
    x = dm[dm.months_seasoned == m][["deal", "cnl_ratio", "dq_60_plus_pct", "extension_rate", "oc_pct", "residual_plus_class_n_cash"]].copy()
    x.insert(1, "months_seasoned", m); sig.append(x)
sig = pd.concat(sig).merge(terms[["has_class_n"]], left_on="deal", right_index=True)
sig["vintage"] = sig.deal.str[:4]
sig["is_portfolio_deal"] = sig.deal.isin(pos.deal.unique())
save(sig.sort_values(["months_seasoned", "deal"]), out, "platform_signals.csv")
vs = sig.groupby(["months_seasoned", "vintage"])[["cnl_ratio", "dq_60_plus_pct", "extension_rate"]].median().reset_index()
vs["deals"] = sig.groupby(["months_seasoned", "vintage"]).deal.count().values
save(vs, out, "platform_signals_by_vintage.csv")
