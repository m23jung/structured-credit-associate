"""Loss coverage. Headline = cashflow break-even multiple (BE CNL / base lifetime CNL, first $ principal loss).
Secondary proxy = hard CE / base remaining net losses as % of current pool (excludes excess spread).
Residuals: cash to date vs projected, sensitivity to losses. All projections are cashflow ESTIMATES."""
import pandas as pd
from _common import setup, save, ROOT

period, out = setup()
cf = ROOT / "findings" / period / "cashflow" / "tables"
be = pd.read_csv(cf / "breakeven.csv"); rl = pd.read_csv(cf / "remaining_losses.csv")
po = pd.read_csv(cf / "position_outlook.csv"); rel = pd.read_csv(cf / "residual_oc_release.csv").set_index(["deal", "scenario"])
pn = pd.read_csv(out / "protection_now.csv"); rat = pd.read_csv(out / "ratings_at_issuance.csv")
ps = pd.read_csv(out / "position_status.csv")
from _common import load, upto
_dm = upto(load("deal_monthly.csv"), period).sort_values("distribution_date")
def xs_cover(deal):  # trailing-6m average excess spread / annualized net loss rate (>1 = excess spread covers losses)
    g = _dm[_dm.deal == deal].tail(6)
    return g.excess_spread_annualized.mean(), g.annualized_net_loss_rate.mean()

rows = []
for _, p in pn[pn.cls.str.startswith("Class") & ~pn.repaid].iterrows():
    k = p.cls.replace("Class ", "")
    b = be[(be.deal == p.deal) & (be.cls == k)].set_index("variant")
    r = rl[(rl.deal == p.deal) & (rl.scenario == "base")].iloc[0]
    x = b.loc["base_rec"]; d = b.loc["dsrec"]
    lb = pd.isna(x.breakeven_multiple)
    proxy = p.ce_now / r.remaining_net_losses_pct_current_pool
    typ = rat[rat.position == p.position].judgement_typical_multiple.iloc[0]
    rows.append(dict(
        position=p.position, deal=p.deal, cls=p.cls, cnl_to_date=x.cnl_to_date, base_lifetime_cnl=x.base_lifetime_cnl,
        breakeven_cnl=x.breakeven_cnl, breakeven_multiple=x.breakeven_multiple,
        breakeven_multiple_downside_recoveries=d.breakeven_multiple,
        remaining_loss_multiple=x.remaining_loss_multiple,
        downside_lifetime_cnl=x.lifetime_cnl_downside, severe_lifetime_cnl=x.lifetime_cnl_severe,
        downside_multiple=x.lifetime_cnl_downside / x.base_lifetime_cnl, severe_multiple=x.lifetime_cnl_severe / x.base_lifetime_cnl,
        downside_remaining_loss_multiple=x.remaining_net_losses_downside / x.remaining_net_losses_base,
        severe_remaining_loss_multiple=x.remaining_net_losses_severe / x.remaining_net_losses_base,
        excess_spread_6m=xs_cover(p.deal)[0], net_loss_rate_6m=xs_cover(p.deal)[1],
        excess_spread_cover=xs_cover(p.deal)[0] / xs_cover(p.deal)[1],  # secondary: BE remaining losses / base remaining losses
        max_cnl_tested=x.max_cnl_tested,
        multiple_lower_bound=x.max_cnl_tested / x.base_lifetime_cnl if lb else x.breakeven_multiple,
        no_loss_up_to_max_tested=lb, headroom_cnl_pts=x.headroom_cnl_pts,
        base_remaining_loss_pct_current_pool=r.remaining_net_losses_pct_current_pool,
        ce_now=p.ce_now, proxy_ce_multiple=proxy, judgement_typical_multiple=typ,
        proxy_vs_typical=None if pd.isna(typ) else proxy - typ,
        nature_headline="estimate (cashflow)", nature_proxy="proxy", nature_typical="judgement"))
save(pd.DataFrame(rows), out, "coverage_multiples.csv")

# residuals
rr = []
for pos, deal in ((3, "2025-1"), (7, "2024-1")):
    o = po[(po.position == pos) & po.scenario.isin(["base", "downside", "severe"])].set_index("scenario")
    h = be[(be.deal == deal) & (be.cls == "Residual")].set_index(["variant", "metric"])
    td = ps[ps.position == pos].iloc[0]
    rr.append(dict(position=pos, deal=deal, cash_to_date=td.cash_since_closing, cash_last6m=td.cash_last6m,
        projected_next6_base=o.loc["base"].residual_cash_next6, projected_next6_downside=o.loc["downside"].residual_cash_next6,
        projected_next6_severe=o.loc["severe"].residual_cash_next6,
        projected_remaining_base=o.loc["base"].total_cash_to_end, projected_remaining_downside=o.loc["downside"].total_cash_to_end,
        projected_remaining_severe=o.loc["severe"].total_cash_to_end,
        downside_remaining_pct_of_base=o.loc["downside"].total_cash_to_end / o.loc["base"].total_cash_to_end,
        severe_remaining_pct_of_base=o.loc["severe"].total_cash_to_end / o.loc["base"].total_cash_to_end,
        lifetime_cash_base=td.cash_since_closing + o.loc["base"].total_cash_to_end,
        lifetime_cash_downside=td.cash_since_closing + o.loc["downside"].total_cash_to_end,
        cash_to_date_pct_of_lifetime_base=td.cash_since_closing / (td.cash_since_closing + o.loc["base"].total_cash_to_end),
        halfcash_breakeven_cnl=h.loc[("base_rec", "residual_half_call")].breakeven_cnl,
        halfcash_breakeven_multiple=h.loc[("base_rec", "residual_half_call")].breakeven_multiple,
        zero_cash_breakeven_multiple=h.loc[("base_rec", "residual_zero_call")].breakeven_multiple,
        residual_resume_date_base=rel.loc[(deal, "base")].first_release_date, residual_resume_months_base=rel.loc[(deal, "base")].months_until_residual_cash,
        residual_resume_date_downside=rel.loc[(deal, "downside")].first_release_date,
        nature="estimate (cashflow) for projections; reported for cash to date"))
save(pd.DataFrame(rr), out, "residual_sensitivity.csv")
