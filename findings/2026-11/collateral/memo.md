# Collateral memo, Nov-26 distribution (Oct-26 collections)

Internal working paper, structured as the Explain page: findings follow the loss chain (delinquency, charge-offs, recoveries, net loss, excess spread, OC, residual cash). Windows: last 6 = Jun-26 to Nov-26 distributions; prior 6 = Dec-25 to May-26; YoY = same months a year earlier. Rates are annualized unless marked cumulative. CNL = cumulative net loss as a share of the original pool; DQ = delinquency; extended = accounts brought current by an extension; excess spread = interest from the loans left after note interest and fees (approximate); OC = overcollateralization, pool balance above note balance. Nature: reported unless marked estimate or proxy.

**Headline (exhibit trend_6v6):** Annualized net loss rose in all four deals, last 6 vs prior 6 months: 2024-1 17.3% vs 15.1%, 2024-2 15.4% vs 13.4%, 2024-5 11.4% vs 10.1%, 2025-1 10.2% vs 8.5%. [src: 01_trends.py → trend_6v6_by_deal.csv] Only 2024-1 and 2024-2 are above Exeter's history at the same age, driven by gross losses and weaker pool quality at cutoff; 2024-5 and 2025-1 track it. Extensions, recoveries and a shared shock do not explain the gap.

## Findings along the loss chain

**Finding 1. Delinquency is higher than a year ago mostly because the pools are older, and extensions are not hiding it.** Benchmark: same calendar months a year earlier, all deals, age removed. The median year-over-year change in 60+ DQ across 20 deals is +1.7 points; ageing accounts for +2.5 points and the common calendar effect is -0.5 points. [src: 09_age_adjusted_shock.py → age_adjusted_common_shock.csv] Extension rates are 5.5% to 6.0% in the last 6 months, close to the prior 6 months, and the change in 60+ DQ against the change in extension rate shows no relation (r = 0.03, n = 631). [src: 04_drivers.py → driver_extensions.csv, driver_extensions_test.csv] Macro (proxy, consistent with, not caused by): the 60+ DQ calendar effect against the year-over-year change in unemployment has r = 0.71 over the last 12 months (n = 12) but -0.20 over the full overlap (n = 42), so the sign is not stable and I do not use it. Six months is descriptive only: unemployment was 4.3% in May-26 collections and 4.1% in Oct-26 collections. [src: 11_macro_context.py → macro_relations.csv]

**Finding 2. 2024-1 and 2024-2 are above Exeter history at the same age; 2024-5 and 2025-1 are in line.** Benchmark: Annex A at the same age. CNL points added over six months versus the Annex A median over the same age span: 2024-1 +1.4 and 2024-2 +0.8 points above, 2024-5 -0.1 and 2025-1 -0.2 points. [src: 04_drivers.py → driver_seasoning.csv] CNL percentile against Annex A at the same age is now 75th (2024-1), 66th (2024-2), 34th (2024-5) and 21st (2025-1), versus 66th, 61st, 18th and 15th six months ago, so every deal ranks worse than six months ago. [src: 02_benchmark.py → rank_move_summary.csv] Annualized net loss, last 6 vs prior 6: 2024-1 17.3% vs 15.1%, 2024-2 15.4% vs 13.4%, 2024-5 11.4% vs 10.1%, 2025-1 10.2% vs 8.5%. [src: 01_trends.py → trend_6v6_by_deal.csv]

**Finding 3. The gap between deals comes from gross losses, not recoveries.** Benchmark: across the four deals at 22 months. CNL is 12.4% (2024-1) and 12.5% (2024-2) versus 9.6% (2024-5) and 9.3% (2025-1). [src: 05_why_differ.py → deal_compare_same_age.csv] Of the 2024-1 vs 2025-1 CNL gap, 2.1 points come from higher gross losses and 1.0 point from weaker recoveries (the deck uses the same pair, since 2024-2 is repaid). [src: 05_why_differ.py → pair_gap_attribution.csv] Cumulative recovery is 31.4% (2024-1), 33.4% (2024-2), 37.6% (2024-5) and 38.4% (2025-1), against same-age peer medians of 30.9%, 31.2%, 31.9% and 32.5%. [src: 04_drivers.py → driver_recovery_severity.csv] Used-car prices (proxy): the recovery change against used-car CPI has r = 0.08 in the last 12 months and -0.09 over the full overlap, so no usable link; used-car CPI year-over-year was -2.0% in May-26 and -3.3% in Oct-26 collections. [src: 11_macro_context.py → macro_relations.csv]

**Finding 4. On the trailing three-month average, 2024-1, 2024-2 and 2024-5 are below zero margin (excess spread minus net loss); 2024-5's November move is a one-month spike.** Benchmark: each deal's own prior months. Trailing three-month margin in Nov-26 is -6.8 points (2024-1), -4.2 (2024-2), -0.4 (2024-5) and +0.7 (2025-1). [src: 10_margin_seasonality.py → margin_portfolio_last12.csv] The current month is worse: -7.2, -6.3, -2.3 and +0.1 points, versus -3.9, -2.2, +2.9 and +2.4 in May-26, because November net loss is high in every deal; 2024-5 was positive on the three-month basis until now. [src: 10_margin_seasonality.py → margin_portfolio_last12.csv] 2024-1 OC is $0.5m below target and residual cash was zero in Oct-26 and Nov-26; 2025-1 residual cash fell from $5.9m (Jun-26) to $3.4m (Nov-26). [src: 09_age_adjusted_shock.py → excess_spread_vs_net_loss_last6.csv]

**Finding 5. Why the deals differ (table why_deals_differ_table).** The 2024 pools started with lower proprietary scores (249, 248 vs 255, 257), fewer new vehicles (2.0%, 2.4% vs 8.9%, 11.2%) and shorter terms (term 73+ months 47.7%, 49.8% vs 58.3%, 58.9%). [src: 12_explain_tables.py → why_deals_differ_table.csv] Across 21 peers at age 12, proprietary score has the strongest link to CNL (Spearman -0.88, partial -0.50 controlling for vintage); proxy, small sample, features move with vintage. [src: 04_drivers.py → driver_regression.csv] Prepayment (estimate) is 11.3% for 2025-1 vs 6.2% for 2024-1, second order for losses. [src: 04_drivers.py → driver_prepay.csv]

## Deal by deal

- **2024-1 (Class D, residual).** Weakest: CNL 19.5% vs Annex A median 14.6%, pool factor 34.2%, lowest cumulative recovery; OC under target and no residual cash for two months (finding 4). [src: 04_drivers.py → driver_seasoning.csv; 01_trends.py → trend_6v6_by_deal.csv]
- **2024-2 (Class B, repaid).** Same profile: CNL 17.4% vs 13.9% median. [src: 04_drivers.py → driver_seasoning.csv]
- **2024-5 (Class C).** CNL 11.6% vs 12.7% median at 26 months, inside history but the trailing three-month margin is slightly below zero after a one-month spike in Nov-26 (finding 4). [src: 04_drivers.py → driver_seasoning.csv]
- **2025-1 (A-3 repaid, E, residual).** Best: CNL 9.3% vs 10.8% median, but the monthly margin has gone from +2.4 to 0.1 points in six months and the trailing three-month margin is just above zero (finding 4). [src: 04_drivers.py → driver_seasoning.csv; 10_margin_seasonality.py → margin_portfolio_last12.csv]

## Drivers, ranked

1. Pool quality at cutoff (finding 5)
2. Seasoning: where each deal sits on the loss curve (finding 2)
3. Gross losses over recoveries (finding 3)
4. Common calendar shock: small net of age (finding 1)
5. Prepayment: second order
6. Extensions, seasonality and macro series: not material or not stable

## Data caveats

Annex A has no DQ series, so DQ is benchmarked against peers only (peer sets contain only deals that reached the age, mostly older vintages). Prepayment, excess spread and the age-adjusted shock are estimates or proxies. The bureau score basis changes from 2025-2 and LTV definitions differ by deal. Macro series (FRED, data/external) are monthly, shelf-wide, compared by collection month; 12 and 42 observations are too few for causal claims.

Workpaper bands: the Annex A band (`cnl_annexa` in `peer_bands_by_age.csv`) excludes the four portfolio deals (2024-1, 2024-2, 2024-5, 2025-1) so one band can be shared across deals; the EART peer band also excludes them. [src: scripts/analysis/collateral/14_peer_bands.py → findings/2026-11/collateral/tables/peer_bands_by_age.csv]

## Open questions for other analysts

- cashflow: is your recovery assumption the cumulative rate or the lower recent rate? The three-month annualized net loss in 2024-1 is 18.7%. [src: 06_runrates.py → runrates_for_cashflow.csv]
- credit-risk: 2024-1 OC is under target and residual cash is zero; how long does that last at the current margin? 2024-5's trailing three-month margin is slightly below zero after a one-month spike; is that a watchlist signal?
