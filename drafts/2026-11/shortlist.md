# Shortlist of decision points: 2026-11 (Nov-26 distribution, Oct-26 collections)

Lead draft v3, on final analyst outputs. The base case is frozen on run-rate losses (trailing 6 months), with the Annex A curve as the labelled
alternative. Estimates come from cashflow's model (back-test passed for all portfolio deals). Thresholds are credit-risk judgement.
**Base residual cash is an upper estimate.** Projecting from each month of the last year, the base over-stated 6-month residual cash
by 111.8% (2024-1) and 31.7% (2025-1) on average, because losses kept rising (estimate).
[src: scripts/analysis/cashflow/10_near_term_check.py → findings/2026-11/cashflow/tables/near_term_check_summary.csv]

**Context.** $85.0m face held across 5 open positions, 2 closed; $238.9m cash received since closing (reported).
[src: scripts/analysis/credit-risk/07_dashboard_summary.py → findings/2026-11/credit-risk/tables/portfolio_kpis.csv]
At the same age, 2024-1 (+1.4 pts) and 2024-2 (+0.8 pts) added more CNL over 6 months than the Annex A median. 2024-5 (-0.1) and 2025-1 (-0.2) track history (reported vs history).
[src: scripts/analysis/collateral/04_drivers.py → findings/2026-11/collateral/tables/driver_seasoning.csv]

## 1. 2024-1 Residual (#7): REDUCE candidate, get a bid
- Excess spread minus net losses is -7.2 pts (annualized), below zero for 17 consecutive months. Losses outrun excess spread, so OC (overcollateralization) erodes (reported).
  [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/watchlist.csv]
- OC is $29.9m vs a $30.4m target, so all excess cash is trapped. Residual cash fell to $6.4k at the Sep-26 distribution and was zero in Oct-26 and Nov-26 (reported).
  [src: scripts/analysis/credit-risk/02_structural_protection.py → findings/2026-11/credit-risk/tables/residual_cash_last6.csv; scripts/analysis/cashflow/03_projections.py → findings/2026-11/cashflow/tables/residual_oc_release.csv]
- Remaining residual cash (estimate; upper estimate in base): base $11.3m (first cash month 3), trailing-3M loss rate $8.5m (month 8), trailing-1M $8.1m (month 10). Downside $0.0m.
  [src: scripts/analysis/cashflow/09_residual_tables.py → findings/2026-11/cashflow/tables/residual_runrate_window.csv]
- Walk-away reference: base cash discounted at 10% / 15% / 20% is $9.3m / $8.5m / $7.8m. This is illustrative discounting, not a price; the hurdle is the PM's decision.
  [src: scripts/analysis/cashflow/09_residual_tables.py → findings/2026-11/cashflow/tables/residual_pv_illustrative.csv]
- Cash halves if lifetime CNL (cumulative net loss) comes in at 1.01x base (threshold 1.10x). It is a reduce candidate at a 1.0x, 1.1x or 1.2x threshold.
  [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/threshold_sensitivity.csv]

## 2. 2024-1 Class D (#6): HOLD, on watch. The cushion is thinner than last draft
- No principal loss in base, downside or severe. First-dollar loss at lifetime CNL 34.7% vs base 28.3% and severe 32.0% (estimate).
  [src: scripts/analysis/credit-risk/03_loss_coverage.py → findings/2026-11/credit-risk/tables/coverage_multiples.csv]
- D's own triggers: break-even 1.23x vs a 1.08x downside threshold (ok); remaining-loss 2.38x (ok); hard CE (credit enhancement) proxy 1.52x vs 1.50x typical for BBB (near). Deal excess spread is breached (see #1).
  [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/watchlist.csv]
- Hard CE is 38.9%, up from 33.5% six months ago (reported).
  [src: scripts/analysis/credit-risk/07_dashboard_summary.py → findings/2026-11/credit-risk/tables/position_summary.csv]
- Judgement disclosed: the watchlist rule changed this period. Under the old rule, D would be a reduce candidate.
  [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/position_calls.csv]

## 3. 2025-1 Class E (#2): HOLD, on watch. The weaker of the two notes
- First-dollar loss at lifetime CNL 23.9% vs base 18.6%, and the severe case reaches 23.4% (estimate).
  [src: scripts/analysis/credit-risk/03_loss_coverage.py → findings/2026-11/credit-risk/tables/coverage_multiples.csv]
- Hard CE is 13.9%. On hard CE alone the proxy multiple is 0.8x, so E depends on excess spread. No rating in data (144A, not offered).
  [src: scripts/analysis/credit-risk/03_loss_coverage.py → findings/2026-11/credit-risk/tables/coverage_multiples.csv]
- What would change our view: deal excess spread minus net losses, now +0.1 pts (near), turning negative.
  [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/watchlist.csv]

## 4. 2025-1 Residual (#3): HOLD, with three near flags
- Main cash source: $26.8m received over the last six months; base projects $22.7m over the next six (upper estimate).
  [src: scripts/analysis/cashflow/09_residual_tables.py → findings/2026-11/cashflow/tables/residual_last6_vs_next6.csv]
- Remaining cash (estimate): base $103.6m, downside $52.2m, severe $20.0m.
  [src: scripts/analysis/cashflow/03_projections.py → findings/2026-11/cashflow/tables/residual_oc_release.csv]
- Near flags: cash halves at 1.13x base CNL (threshold 1.10x); downside keeps 50.4% of base; excess spread minus net losses +0.1 pts.
  [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/watchlist.csv]
- It becomes a reduce candidate if the half-cash threshold is set at 1.2x instead of 1.1x.
  [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/threshold_sensitivity.csv]
- The margin squeeze looks mostly seasonal: 2025-1 lost 2.7 pts of margin from Jun to Nov in both 2025 and 2026. Trend not established.
  [src: scripts/analysis/collateral/10_margin_seasonality.py → findings/2026-11/collateral/tables/margin_change_same_calendar_span.csv]

## 5. 2024-5 Class C (#4): HOLD to payoff, no action
- No principal loss up to the highest CNL tested; base lifetime 20.0%, severe 24.3%; CE 68.0% (estimate / reported).
  [src: scripts/analysis/credit-risk/03_loss_coverage.py → findings/2026-11/credit-risk/tables/coverage_multiples.csv]
- $18.1m principal expected in the next 6 months; base payoff 2027-12-16 (estimate).
  [src: scripts/analysis/cashflow/03_projections.py → findings/2026-11/cashflow/tables/position_outlook.csv]

## Not decisions
- Closed: 2025-1 A-3 (#1) repaid 2026-07-15, $52.9m received; 2024-2 B (#5) repaid 2026-02-17, $32.4m received (reported).
  [src: scripts/analysis/cashflow/03_projections.py → findings/2026-11/cashflow/tables/closed_positions.csv]
- Slide-5 caveat (method): base uses the higher-loss of two methods (run-rate). Every method under-predicted in the hindcast, and the near-term check shows base residual cash running high.
