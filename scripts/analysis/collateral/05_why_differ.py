"""Why deals differ: pairwise gaps at the SAME age (default age = youngest portfolio deal's age) and at today's calendar date.
CNL gap is split into gross-loss and recovery effects (midpoint decomposition of CNL = cum_gross_co_ratio x (1 - cum_recovery_rate))."""
from common import *
from itertools import combinations

period = args()
dm, deals = load(period)
dm["cum_gross_ratio"] = dm.cum_gross_chargeoffs / dm.original_pool_balance
dm["identity_check"] = dm.cum_gross_ratio * (1 - dm.cum_recovery_rate) - dm.cnl_ratio
age = int(min(dm[dm.deal == d].months_seasoned.max() for d in deals))
f = mix_features().set_index("deal")
feats = ["proprietary_score", "bureau_score", "wa_apr", "new_pct", "term_73plus_pct", "wa_ltv", "bureau_lt540_pct"]
cols = ["cnl_ratio", "cum_gross_ratio", "cum_recovery_rate", "dq_60_plus_pct", "extension_rate", "stress", "annualized_net_loss_rate", "cpr_proxy", "pool_factor", "excess_spread_annualized"]


def snap(d, a):
    g = dm[(dm.deal == d) & (dm.months_seasoned == a)]
    g = dm[dm.deal == d].iloc[[-1]] if a is None else g
    return g.iloc[0]


rows, chk = [], []
for basis in ("same_age", "today"):
    for hi, lo in combinations(sorted(deals), 2):  # hi/lo only alphabetical; sign = first minus second
        a, b = (snap(hi, age), snap(lo, age)) if basis == "same_age" else (snap(hi, None), snap(lo, None))
        r = dict(basis=basis, age_a=int(a.months_seasoned), age_b=int(b.months_seasoned), deal_a=hi, deal_b=lo)
        for c in cols:
            r[c + "_a"], r[c + "_b"], r[c + "_gap"] = a[c], b[c], a[c] - b[c]
        gbar, rbar = (a.cum_gross_ratio + b.cum_gross_ratio) / 2, (a.cum_recovery_rate + b.cum_recovery_rate) / 2
        r["cnl_gap_from_gross_loss"] = (a.cum_gross_ratio - b.cum_gross_ratio) * (1 - rbar)
        r["cnl_gap_from_recovery"] = -gbar * (a.cum_recovery_rate - b.cum_recovery_rate)
        r["cnl_gap_decomp_residual"] = r["cnl_ratio_gap"] - r["cnl_gap_from_gross_loss"] - r["cnl_gap_from_recovery"]
        for ft in feats:
            r[ft + "_gap"] = f.loc[hi, ft] - f.loc[lo, ft]
        rows.append(r)
P_ = pd.DataFrame(rows)
P_["comparison_age"] = age
P_.insert(0, "pair", P_.deal_a + " vs " + P_.deal_b)
save(P_, period, "pair_gap_attribution.csv")
save(dm[dm.deal.isin(deals)][["deal", "months_seasoned", "identity_check"]].groupby("deal").identity_check.agg(["min", "max"]).reset_index(), period, "check_cnl_identity.csv")
# compact long table at same age for charts: deal x metric
L = []
for d in deals:
    s = snap(d, age)
    for c in cols:
        nat = "proxy" if c in ("cpr_proxy", "stress") else "estimate" if c == "excess_spread_annualized" else "reported"
        L.append(dict(deal=d, months_seasoned=age, metric=c, value=s[c], nature=nat))
    for ft in feats:
        L.append(dict(deal=d, months_seasoned=age, metric="cutoff_" + ft, value=f.loc[d, ft], nature="reported"))
save(pd.DataFrame(L), period, "deal_compare_same_age.csv")
