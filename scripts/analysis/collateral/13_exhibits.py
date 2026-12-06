"""Builds exhibits.json: keeps earlier exhibits, sets Explain placement fields (section/finding/priority/headline), adds the Explain-specific exhibits.
Takeaways contain no numbers. Chart spec 'facet=deal' = one small chart per deal with a shared y-axis."""
import json
from common import *

period = args()
f = P("findings", period, "collateral", "exhibits.json")
ex = {e["id"]: e for e in json.load(open(f))}
S = "scripts/analysis/collateral/"
new = [
 dict(id="why_deals_differ_table", title="Why the deals differ: outcomes and pool at cutoff, all four deals at the same age",
      table="tables/why_deals_differ_table.csv", script=S + "12_explain_tables.py", nature="reported", scope="portfolio",
      chart="table x=driver y=2024-1,2024-2,2024-5,2025-1",
      column_nature={"cpr_proxy": "estimate"}, deck=False,
      takeaway="The two 2024 pools started with lower proprietary scores, fewer new vehicles and shorter terms, and they show higher gross losses at the same age; recovery rates and extension rates differ much less."),
 dict(id="margin_last12_by_deal", title="Excess spread minus net loss: trailing 3-month average (headline) and current month, last 12 months",
      table="tables/margin_portfolio_last12.csv", script=S + "10_margin_seasonality.py", nature="estimate", scope="portfolio",
      chart="line x=ym_s y=margin_t3,margin facet=deal", deck=False,
      takeaway="On the trailing 3-month average, net losses exceed excess spread in 2024-1, 2024-2 and 2024-5, and 2025-1 is just above zero; the current month is shown as context."),
 dict(id="oc_residual_last6", title="Residual cash and OC gap to target, last 6 months",
      table="tables/excess_spread_vs_net_loss_last6.csv", script=S + "09_age_adjusted_shock.py", nature="reported", scope="portfolio",
      chart="line x=distribution_date y=residual_cash facet=deal", deck=False,
      takeaway="Residual cash is what the thinner margin takes away first, and it is the position that carries this exposure."),
 dict(id="macro_relations", title="Macro context: recoveries vs used-car prices, DQ and losses vs unemployment (proxy)",
      table="tables/macro_relations.csv", script=S + "11_macro_context.py", nature="proxy", scope="portfolio",
      chart="table x=relation y=pearson_r,n series=window",
      takeaway="The links to used-car prices and unemployment are small or change sign between the 12-month and full samples, so they are consistent with at most a minor common influence and do not explain the gaps between deals."),
]
new.append(dict(id="why_deals_differ_full", title="Why the deals differ: all drivers at the same age", table="tables/why_deals_differ_full.csv",
      script=S + "12_explain_tables.py", nature="reported", scope="portfolio", chart="table x=driver y=2024-1,2024-2,2024-5,2025-1", column_nature={"cpr_proxy": "estimate"}, deck=False,
      takeaway="Full driver list behind the compact table, including delinquency, extensions, prepayment and the other pool features."))
new.append(dict(id="pair_gap_all_pairs", title="CNL gap by deal pair at the same age and today (all 6 pairs)", table="tables/pair_gap_attribution.csv",
      script=S + "05_why_differ.py", nature="reported", scope="portfolio", chart="stacked_bar x=pair y=cnl_gap_from_gross_loss,cnl_gap_from_recovery filter=basis:same_age", deck=False,
      takeaway="All six pairs, including the pairs that do not involve a position's main comparison."))
new.append(dict(id="why_deals_differ_chart", title="Gross loss, net loss and recovery at the same age", table="tables/why_deals_differ_chart.csv",
      script=S + "12_explain_tables.py", nature="reported", scope="portfolio", chart="bar x=deal y=cum_gross_ratio,cnl_ratio", deck=False,
      takeaway="At the same age the two 2024 deals have lost more gross and net, which is the pool-quality gap seen in the table."))
for e in new:
    ex[e["id"]] = e
place = {  # id: (finding, priority)
 "age_adjusted_shock": (1, 1), "dq_vs_extensions": (1, 2), "macro_relations": (1, 3),
 "cnl_vs_history": (2, 1), "rank_vs_history_peers": (2, 3), "trend_6v6": (2, 2),
 "pair_gap": (3, 1), "recovery_severity": (3, 3),
 "margin_last12_by_deal": (4, 1), "oc_residual_last6": (4, 3),
 "why_deals_differ_table": (None, 1), "why_deals_differ_chart": (None, 3), "why_deals_differ_full": (None, 3), "pair_gap_all_pairs": (3, 3),
}
for e in ex.values():
    e.setdefault("deck", False)
    for k in ("section", "finding", "priority", "headline"):
        e.pop(k, None)
for i, (fd, pr) in place.items():
    ex[i].update(section="explain", priority=pr)
    if fd:
        ex[i]["finding"] = fd
ex["cnl_vs_history"].update(deck=True, chart="line x=months_seasoned y=deal_cnl,annexa_cnl_median band=annexa_cnl_p10,annexa_cnl_p90 facet=deal")
ex["cnl_vs_history"]["title"] = "Two of four deals sit above Exeter's history at the same age"
ex["cnl_vs_history"]["takeaway"] = ("2024-1 and 2024-2 are above Exeter's history at the same age and 2024-5 and 2025-1 are in line: over six months the first two added "
    "+1.4 and +0.8 points of CNL more than the Annex A median, the other two -0.1 and -0.2 points.")
ex["rank_vs_history_peers"]["takeaway"] = "Every deal ranks worse against Exeter's history at the same age than it did six months ago."
ex["trend_6v6"].update(headline=True, title="Net loss rose in all four deals over the last 6 months",
    takeaway=("Net loss rose in all four deals over the last 6 months (annualized, 10.2% to 17.3% vs 8.5% to 15.1% before); only 2024-1 and 2024-2 are above "
              "Exeter's history at the same age, because of gross losses and weaker pool quality, not recoveries."))
T = {  # finding titles: conclusion + 2-3 lines in takeaway
 "age_adjusted_shock": ("Delinquency is higher than a year ago because the loans are older, not because of a market-wide shock",
   "Delinquency is up from a year ago because the loans are older (+2.5 points), not a market-wide shock (-0.5 points); extensions are not hiding it. Unemployment and used-car prices show no stable link (the correlation changes sign between the 12-month and full samples)."),
 "pair_gap": ("The gap between deals comes from gross losses, not recoveries",
   "2024-1 is behind 2025-1 mostly because it charged off more (+2.1 points of CNL) rather than recovered less (+1.0 point). Benchmark: 2024-1 vs 2025-1 at the same age."),
 "margin_last12_by_deal": ("On the trailing 3-month average, 2024-1, 2024-2 and 2024-5 are below zero margin; 2024-5's November move is a one-month spike",
   "Excess spread minus net loss, trailing 3 months: -6.8 (2024-1), -4.2 (2024-2), -0.4 (2024-5) and +0.7 (2025-1) points; below zero the pool stops building OC from cash flow. The current month is context. Benchmark: each deal's own last 12 months."),
 "why_deals_differ_table": ("Why the deals differ: the 2024-1 and 2024-2 pools started weaker",
   ex["why_deals_differ_table"]["takeaway"]),
}
for i, (t, tk) in T.items():
    ex[i]["title"], ex[i]["takeaway"] = t, tk
ex["pair_gap"]["deck"] = True
ex["pair_gap"]["table"] = "tables/pair_gap_held.csv"
ex["pair_gap"]["nature"] = "reported"  # midpoint decomposition of reported CNL; no modelled input (cpr/stress/excess spread columns keep column_nature)
for i in ("trend_6v6", "mix_comparison"):
    ex[i]["deck"] = False
chain = {1: "Delinquency", 2: "Charge-off", 3: "Recovery", 4: "Excess spread"}
RATE = ("pct", "rate", "ratio", "cnl", "dq", "spread", "margin", "yoy", "effect", "stress", "cpr", "gap_from", "recovery")
for e in ex.values():
    if e.get("finding") and e["priority"] == 1:
        e["chain"] = chain[e["finding"]]
    if e.get("section") == "explain" and e["id"] not in ("why_deals_differ_table", "macro_relations"):
        cols = list(pd.read_csv(P("findings", period, "collateral", e["table"]), nrows=0).columns)
        e["format"] = {c: "pct" for c in cols if any(k in c for k in RATE) and not c.startswith("n_") and c != "months_seasoned"}
order = [e for e in ex.values() if e.get("section") == "explain"]
order.sort(key=lambda e: (e.get("finding") or 99, e["priority"]))
out = order + [e for e in ex.values() if e.get("section") != "explain"]
json.dump(out, open(f, "w"), indent=1)
print("wrote", os.path.relpath(f, ROOT), len(out), "exhibits")
