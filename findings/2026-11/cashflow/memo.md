# Cash-flow outlook, 2026-11 (Nov-26 distribution, Oct-26 collections). ESTIMATES, not reported figures

**Back-test passed first.** Run from closing on actual pool balances and cash, the waterfall reproduces reported note balances and OC within 0.05% of original pool in all four portfolio deals; worst monthly residual-cash error 0.04%; cumulative residual within 0.12% of reported. [src: scripts/analysis/cashflow/01_backtest.py -> findings/2026-11/cashflow/tables/backtest_summary.csv]

## Base case = calibrated expected case (change of 2026-12-06)
The base was the raw trailing-6M run-rate and under-predicted losses in the hindcast (2022-23 deals). It now carries (1) a **bias factor of 1.156x** on projected gross charge-offs, fitted as sum(actual)/sum(predicted) CNL added over 57 hindcast origins in October-December (same season as this Nov-26 distribution), 6-month horizon, 11 deals; and (2) a **seasonal level**: the run-rate is deseasonalized for its trailing 6-month window and each projected month takes collateral's seasonal multiplier (a level effect, not total-preserving; it halves the spread of the bias across origin months). A single portfolio-wide factor is used because per-age and per-vintage cells are too thin; the factor by subset is in calibration_factor.csv. [src: scripts/analysis/cashflow/07_hindcast.py -> findings/2026-11/cashflow/tables/calibration_factor.csv, seasonal_origin_bias.csv]

**Validation (predicted/actual CNL added, target 1.0), origins Oct-Dec, 6m / 12m:** previous base 0.86 / 0.84; calibrated, factor fitted on the same deals (in-sample) 1.01 / 0.97; leave-one-deal-out 1.01 / 0.97; fitted on 2022 deals, tested on 2023 deals 0.99 / 0.94. Not unbiased everywhere: for all origin months the calibrated 6-month ratio is 1.05 (it overshoots outside Oct-Dec) and at 12 months the Oct-Dec ratio is still below 1. [src: scripts/analysis/cashflow/07_hindcast.py -> findings/2026-11/cashflow/tables/hindcast_credibility.csv]
**Near-term back-check on the live residual deals (6-month residual cash error, previous -> calibrated; net loss error):** 2024-1 111.8% -> 37.0% (net loss -13.3% -> -4.3%); 2025-1 31.7% -> 26.4% (net loss -25.4% -> -20.9%). Residual cash is still over-stated, and 2025-1 net losses are still under-stated: the factor comes from 2022-23 deals and does not capture a deal-specific deterioration. [src: scripts/analysis/cashflow/10_near_term_check.py -> findings/2026-11/cashflow/tables/near_term_check_summary.csv]

## Step 1. What we expect for the collateral, next 6 months (Dec-26 to May-27 distributions; estimate)
| Deal | Net loss last 6 (actual) | Next 6 base / downside | Annualized net loss rate: last 6 / next 6 base / downside | 60+ DQ now (Oct-26 collections) | 60+ DQ proxy after 6 months |
|---|---|---|---|---|---|
| 2024-1 | $24.0m | $21.5m / $28.9m | 17.3% / 20.0% / 27.2% | 10.2% | 11.2% |
| 2024-5 | $28.9m | $25.8m / $36.8m | 11.4% / 12.7% / 18.4% | 8.4% | 9.4% |
| 2025-1 | $44.2m | $40.6m / $58.5m | 10.2% / 11.7% / 17.0% | 7.6% | 8.6% |
[src: scripts/analysis/cashflow/11_collateral_outlook.py -> findings/2026-11/cashflow/tables/collateral_outlook.csv]

**60+ DQ direction is a proxy, not a model output** (no delinquency module; base and downside share it). It is the current level plus the historical median monthly change by calendar month across shelf deals (collateral's seasonality_index; month = distribution month): Dec-26 +0.7 pts, Jan-27 +0.8 pts, Feb-27 +0.5 pts, Mar-27 -0.8 pts, Apr-27 -0.5 pts, May-27 +0.4 pts, i.e. worse into the winter, relief from March. [src: scripts/analysis/cashflow/11_collateral_outlook.py -> findings/2026-11/cashflow/tables/collateral_outlook_monthly.csv]

## Step 2. What it does to each deal (estimate)
| Deal | OC after 6m vs target, base | OC after 6m vs target, downside | Excess spread vs net loss rate, 6m average, base | First residual cash, base / downside |
|---|---|---|---|---|
| 2024-1 | $21.4m vs $23.2m | $13.7m vs $22.4m | 10.0% vs 19.9% | none in 6m / none in 6m |
| 2024-5 | $41.6m vs $41.6m | $40.3m vs $40.5m | 10.2% vs 12.7% | Dec-26 / none in 6m |
| 2025-1 | $72.8m vs $72.8m | $71.0m vs $71.0m | 10.0% vs 11.6% | Dec-26 / May-27 |
[src: scripts/analysis/cashflow/11_collateral_outlook.py -> findings/2026-11/cashflow/tables/deal_oc_es_summary.csv]

## Next 6 months by deal: pool, loss and lifetime CNL (Dec-26 to May-27 distributions; supports steps 1 and 2)
| Deal | Pool now / after 6 months | Net losses next 6 months, base / downside (last 6 actual) | CNL to date | Lifetime CNL base / downside / severe (previous base in brackets) |
|---|---|---|---|---|
| 2024-1 | $240.1m / $183.6m | $21.5m / $28.9m ($24.0m) | 19.5% | 29.3% / 31.6% / 33.1% (28.3% / 30.5% / 32.0%) |
| 2024-5 | $446.8m / $351.2m | $25.8m / $36.8m ($28.9m) | 11.6% | 21.0% / 24.0% / 25.7% (20.0% / 22.7% / 24.3%) |
| 2025-1 | $763.3m / $606.6m | $40.6m / $58.5m ($44.2m) | 9.3% | 19.7% / 23.0% / 24.9% (18.6% / 21.6% / 23.4%) |
[src: scripts/analysis/cashflow/03_projections.py -> findings/2026-11/cashflow/tables/deal_outlook.csv; 04_breakeven.py -> tables/remaining_losses.csv; 02_loss_curves.py -> tables/lifetime_cnl_methods.csv (net_losses_last6_actual); 12_calibration_effect.py -> tables/calibration_effect_deal.csv]

## Step 3. What it means per position: 6-month cash, payoff, break-even (first $ of principal loss)
| Position | Base / downside cash, 6 months | Base WAL, payoff | Principal loss (or remaining cash) base / down / severe | Break-even CNL vs base lifetime | Multiple (previous) |
|---|---|---|---|---|---|
| #2 2025-1 E | $0.7m / $0.7m | 3.2y, 2030-06-16 | $0.0m / $0.0m / $1.8m | 23.9%; base 19.7% | 1.2x (1.3x) |
| #3 2025-1 Residual | $17.9m / $1.3m | end 2030-06-16 | remaining cash $82.9m / $26.9m / $0.0m | cash zero 24.1%; cash halves 21.6%; base 19.7% | 1.2x / 1.1x (1.3x zero) |
| #4 2024-5 C | $20.2m / $22.6m | 0.6y, 2027-11-16 | $0.0m / $0.0m / $0.0m | none up to 36.3%; base 21.0% | n/r (n/r) |
| #6 2024-1 D | $0.7m / $0.7m | 1.3y, 2029-01-16 | $0.0m / $0.0m / $0.0m | 34.7%; base 29.3% | 1.2x (1.2x) |
| #7 2024-1 Residual | $0.0m / $0.0m | end 2029-07-16 | remaining cash $2.9m / $0.0m / $0.0m | cash zero 29.6%; cash halves 28.9%; base 29.3% | 1.0x / 1.0x (1.0x zero) |
| #1 2025-1 A-3 | closed: repaid 2026-07-15; cash received $52.9m | | | | |
| #5 2024-2 B | closed: repaid 2026-02-17; cash received $32.4m | | | | |
[src: scripts/analysis/cashflow/03_projections.py -> findings/2026-11/cashflow/tables/position_outlook.csv, closed_positions.csv; 04_breakeven.py -> tables/breakeven.csv] n/r = not reached.

Residual release timing and remaining cash by scenario: tables/residual_oc_release.csv, residual_gap_path.csv.

## Previous base and alternative
Lifetime CNL, calibrated base vs previous (raw run-rate) vs curve alternative (alt_method, uncalibrated): 2024-1 29.3% vs 28.3% vs 27.4%; 2024-5 21.0% vs 20.0% vs 20.0%; 2025-1 19.7% vs 18.6% vs 18.4%. Next-six-month losses as a share of the last six months, calibrated base vs peers' range at the same age: 2024-1 0.90 (0.85 to 0.98); 2024-5 0.89 (0.74 to 1.06); 2025-1 0.92 (0.66 to 1.03). Recovery lag (assumed 1 month, not identifiable from monthly data): moving it to 3 months changes 2024-1 residual remaining cash by $1.1m.
[src: scripts/analysis/cashflow/02_loss_curves.py -> findings/2026-11/cashflow/tables/lifetime_cnl_methods.csv; 08_lag_check.py -> tables/lag_residual_delta.csv]

## Sensitivity (NOT adopted): recovery stress tested against Exeter history
Recovery rate (trailing-6M proceeds / lagged gross charge-offs) relative to the cross-deal median at the same age, 344 deal-ages: 25th percentile 0.96x, 5th percentile 0.90x, minimum 0.84x (one deal, 2023-1, so the 5th percentile is used for severe). The current stress is 0.8x applied to each deal's own rate, which for the live deals equals 2024-1 0.82x, 2024-5 0.93x, 2025-1 0.94x of the median: for 2024-1 that is below the history's 5th percentile, for the other two it sits between the 5th and 25th percentiles. The lag (two months) is judgement and unchanged. With data-based multipliers (downside_recsens 0.96x, severe_recsens 0.90x; loss multipliers unchanged): 2025-1 E severe principal loss $1.8m -> $0.0m; 2025-1 residual remaining cash downside $26.9m -> $46.7m, severe $0.0m -> $5.1m; 2024-1 residual stays at $0.0m in the downside. Downside-recovery break-even multiples move little: #6 2024-1 D 1.2x -> 1.2x; #7 2024-1 Residual 1.0x -> 1.0x; #2 2025-1 E 1.2x -> 1.2x; #3 2025-1 Residual 1.2x -> 1.2x. [src: scripts/analysis/cashflow/13_recovery_stress_sensitivity.py -> findings/2026-11/cashflow/tables/recovery_stress_calibration.csv, recovery_sensitivity_summary.csv]

## Assumptions and limitations
Assumptions: see tables/assumptions_table.csv. **The clean-up call (5% of cutoff pool) is assumed exercised in the base case**, at par and only if it retires all notes. Downside: remaining losses x1.25, recoveries x0.8, one month slower; severe: x1.5 with the same recovery stress.
- Estimates, not reported results. Pool modelled in aggregate (constant prepayment speed, one WA term); no roll rates or extensions.
- **Peers failing the back-test, not used for any projection:** 2022-1, 2022-2, 2022-3, 2022-4, 2022-5, 2022-6, 2023-1, 2023-2, 2023-3, 2023-4, 2026-1, 2026-2, 2026-3. The 2022-2023 deals miss the note/OC tolerance; 2026-1 to 2026-3 miss on residual because Class N cash is paid while OC is below target and Class N is not modelled. [src: scripts/analysis/cashflow/01_backtest.py -> findings/2026-11/cashflow/tables/backtest_summary.csv]
- **Residual cash is a thin margin between large flows**, so a few points of loss error move it a lot (the 2024-1 base residual cash is small and its break-even multiple sits just above the base); lead residual decisions with the downside and the run-rate-window sensitivity (residual_runrate_window.csv).
- The calibration factor is fitted on 2022-23 deals and is applied flat to every projected month; later 12-month hindcast ratios stay below 1, so late-life losses may still be under-stated. Seasonal levels use all history (small look-ahead).
- Interest shortfall never appears before principal loss in the model (n/r). Loss curve is a Annex A shape scaled to CNL to date; the run-rate alternative cannot see a turn in the trend.
