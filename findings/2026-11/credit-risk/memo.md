# Credit risk memo, Nov-26 distribution (Oct-26 collections)

Internal working paper. Projections are cashflow estimates on its calibrated expected case (loss bias factor fitted on hindcast origins; downside and severe rerun on top); thresholds marked judgement are ours; the clean-up call is an assumption. Post-issuance rating actions are not in the data and none are assumed.

## 1. Position calls

| # | Position | Call | Reason |
|---|---|---|---|
| 1 | 2025-1 A-3 | Repaid | Repaid 2026-07-15; $52.9m received |
| 2 | 2025-1 E | Watch (was Stable) | Break-even 1.2x expected losses, near its 1.17x line; CE 13.9%; principal loss appears in the severe case only; excess-spread margin 0.7 pts (3-month) |
| 3 | 2025-1 Residual | Watch (unchanged) | $107.3m received; half-cash multiple 1.10x vs 1.10x line (near, inside the 0.02x tolerance band); downside cash 32.4% of base (near) |
| 4 | 2024-5 C | Stable | No principal loss in any tested case; CE 68.0% |
| 5 | 2024-2 B | Repaid | Repaid 2026-02-17; $32.4m received |
| 6 | 2024-1 D | Watch (unchanged) | One breached proxy trigger (hard-CE proxy 1.37x vs 1.50x line); margin -6.8 pts is above the -8.3 pts peer p25 line; no principal loss in any tested case and break-even 1.2x is above its line, so it stays at Watch |
| 7 | 2024-1 Residual | Warning | OC below target 2 months; downside leaves 0.0% of base cash |

[src: scripts/analysis/credit-risk/01_position_status.py → findings/2026-11/credit-risk/tables/position_status.csv; scripts/analysis/credit-risk/03_loss_coverage.py → findings/2026-11/credit-risk/tables/coverage_multiples.csv; scripts/analysis/credit-risk/03_loss_coverage.py → findings/2026-11/credit-risk/tables/residual_sensitivity.csv; scripts/analysis/credit-risk/02_structural_protection.py → findings/2026-11/credit-risk/tables/oc_history.csv]

## 2. Structural protection

- Only 2024-1 is below its OC (overcollateralization) target: 2 consecutive months, $0.5m short in Nov-26. No deal has drawn its reserve or shows interest carryover. [src: scripts/analysis/credit-risk/02_structural_protection.py → findings/2026-11/credit-risk/tables/protection_now.csv]
- 2024-1 residual cash was $0.4m in Aug-26, $6.4k in Sep-26 (OC still at target), then $0.0m in Oct-26 and Nov-26: the cash cut-off preceded the OC miss. [src: scripts/analysis/credit-risk/02_structural_protection.py → findings/2026-11/credit-risk/tables/residual_cash_last6.csv]
- Hard CE (credit enhancement, excludes excess spread), now / closing / 6 months ago: E 13.9% / 8.4% / 13.5%; C 68.0% / 32.5% / 56.9%; D 38.9% / 15.7% / 33.5%. The delinquency trigger only starts an asset review. The clean-up call (pool at or below 5% of cutoff) is an estimated 68, 61 and 49 months away for 2025-1, 2024-5 and 2024-1; whether it is called is an assumption. [src: scripts/analysis/credit-risk/02_structural_protection.py → findings/2026-11/credit-risk/tables/protection_now.csv]

## 3. Loss coverage (estimates)

Headline multiple = break-even lifetime CNL (cumulative net loss, % of original pool, at which the class first loses principal) / expected-case lifetime CNL. Proxy = hard CE / expected remaining losses as % of current pool (ignores excess spread).

| Class | CNL to date | Expected lifetime CNL | Break-even CNL | Multiple | Remaining-loss multiple | CE proxy | Typical (judgement) |
|---|---|---|---|---|---|---|---|
| 2025-1 E | 9.3% | 19.7% | 23.9% | 1.2x | 1.6x | 0.7x | none (no rating) |
| 2024-5 C | 11.6% | 21.0% | none up to 36.3% | at least 1.7x | n/a | 3.3x | 2.3x |
| 2024-1 D | 19.5% | 29.3% | 34.7% | 1.2x | 2.0x | 1.4x | 1.5x |

[src: scripts/analysis/credit-risk/03_loss_coverage.py → findings/2026-11/credit-risk/tables/coverage_multiples.csv]

Residuals: 2025-1 has received $107.3m and projects $82.9m more in the expected case, $26.9m in the downside; 2024-1 has received $35.7m and projects $2.9m expected, $0.0m downside, and expected residual cash resumes in 32 months. [src: scripts/analysis/credit-risk/03_loss_coverage.py → findings/2026-11/credit-risk/tables/residual_sensitivity.csv]
Caution: even after calibration, cashflow's near-term back-check still over-states residual cash 6 months ahead by 26.4% for 2025-1 and 37.0% for 2024-1 (net losses under-stated 20.9% and 4.3%), so residual projections remain somewhat generous. [src: findings/2026-11/cashflow/tables/near_term_check_summary.csv]
Ratings at issuance (Moody's/Fitch): 2025-1 A-3 Aaa/AAA, 2024-2 B Aaa/AA, 2024-5 C Aa2/A, 2024-1 D Baa3/BBB. 2025-1 E has no rating row in the data (private 144A, not offered). [src: data/processed/deal_classes.csv: offered; data/processed/ratings_at_issuance.csv: rating] Judgement: CE has built up 1.7x, 2.1x and 2.5x since closing for E, C and D, which supports the original ratings. [src: scripts/analysis/credit-risk/04_ratings.py → findings/2026-11/credit-risk/tables/ratings_at_issuance.csv]

## 4. Watchlist: what would change our view

Break-even thresholds are tied to cashflow's scenarios (breached if the class would lose principal in the downside case, near if in the severe case); the rest are judgement. OC below target is a residual trigger only.

| Position | Trigger | Current | Threshold | Status |
|---|---|---|---|---|
| 2025-1 E | Break-even multiple (downside-linked) | 1.21x | 1.17x | near |
| 2025-1 E | Excess spread minus net loss rate, trailing 3 months, vs EART peers at same age (breach below peer p25) | 0.7 pts | -4.8 pts | ok |
| 2024-1 D | Break-even multiple (downside-linked) | 1.18x | 1.08x | ok |
| 2024-5 C | Break-even multiple (downside-linked) | at least 1.72x | 1.14x | ok |
| 2024-1 D | Excess spread minus net loss rate, trailing 3 months, vs EART peers at same age (breach below peer p25) | -6.8 pts | -8.3 pts | ok (was breached at the 0.0 pts line) |
| 2024-1 D | Hard-CE proxy vs typical for BBB | 1.37x | 1.50x | breached |
| 2025-1 Residual | Half-cash multiple | 1.10x | 1.10x | near |
| 2025-1 Residual | Downside cash as % of base | 32.4% | 30.0% | near |
| 2024-1 Residual | Half-cash multiple | 0.99x | 1.10x | breached |
| 2024-1 Residual | Downside cash as % of base | 0.0% | 30.0% | breached |
| 2024-1 Residual | OC below target, consecutive months | 2 | 3 | near |
| All | Extension rate, carryover, reserve draw | 5.8% to 6.5%, 0, 0 | 8.0%, 0, 0 | ok |

[src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/watchlist.csv]

The key risk is 2024-1: excess spread has been below net losses for 17 months (watchlist column consecutive_months_below_zero), so OC is eroding and the residual is first in line. [src: scripts/analysis/credit-risk/02_structural_protection.py → findings/2026-11/credit-risk/tables/oc_history.csv] For 2025-1, the trailing-3-month margin is 0.7 pts and the current month 0.1 pts; for the residual a breach is a negative trailing-3-month margin; for notes the test is peer-relative since 2026-12-06 (breached below the 25th percentile of EART peers at the same age, near up to the peer median), because a negative margin is normal for older deals and a note's risk is measured by its break-even (judgement; 3 months damps seasonality; the current month and consecutive-month count are shown as info columns). [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/watchlist.csv; findings/2026-11/collateral/tables/peer_bands_by_age.csv] Net of age the DQ rise is mostly ageing, and only 2024-1 and 2024-2 run hotter than Annex A history. [src: findings/2026-11/collateral/tables/excess_spread_vs_net_loss_last6.csv]

Why 1.10x for the residual half-cash multiple (judgement): a modest cushion above 1.0x, where residual cash halves at base losses. Both residual calls are the same at 1.00x, 1.10x and 1.20x. [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/threshold_sensitivity.csv]
Rule disclosure (current rules, user decision 2026-12-06): note Warning gate and 0.02x tolerance band are described in section 7. Earlier history: the Warning rule was tightened after the first run (old: 1 breached and 2 breached or near; new: 2 breached, or 1 breached and 2 near). The rule is applied as written, unchanged by the recalibration: 2024-1 D is a Warning under both old and new rules; the 2025-1 Residual would be one under the old rule only. [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/position_calls.csv]
2024-1 D moves to Warning only if cashflow shows principal loss in base or downside, or its break-even multiple breaches its line. Both are unmet today.

## 5. Concentration

- 100% Exeter issuer and servicer, subprime auto. Note exposure by current balance: 2024-5 47.1%, 2024-1 29.4%, 2025-1 23.5%; residuals carry no note balance. [src: scripts/analysis/credit-risk/05_concentration.py → findings/2026-11/credit-risk/tables/concentration.csv]
- Shared collateral: 2025-1 E and Residual, and 2024-1 D and Residual, sit behind the same pools. Texas is the top state in all four pools (18.5% of 2025-1 vs 15.4% in 2024-1; peer median 16.0%). [src: scripts/analysis/credit-risk/05_concentration.py → findings/2026-11/credit-risk/tables/pool_mix.csv]
- Platform: at 18 months median CNL is 8.2% for 2025 deals vs 9.1% for 2024 deals. [src: scripts/analysis/credit-risk/05_concentration.py → findings/2026-11/credit-risk/tables/platform_signals_by_vintage.csv]

## 6. Dated checks (what would change our view)

Each open position has one or two dated tests with an action if it trips; seasonal tests (the 2025-1 margin) are set for the May-27 distribution, and a Dec-Feb breach no worse than last year's does not change the view on its own. 2024-1 Residual's Warning call is withdrawn only if the trailing 3-month margin is positive and OC is back at target; both are unmet today. Check dates are projected distribution dates, not published. [src: scripts/analysis/credit-risk/08_view_tables.py → findings/2026-11/credit-risk/tables/what_would_change.csv]

## 7. What changed vs the earlier 2026-11 run, and rules (user decisions 2026-12-06)

Cashflow replaced the run-rate base with a calibrated expected case (1.156x loss bias factor, seasonal shape). Expected lifetime CNL rose, so break-even multiples fell (break-even CNLs are structural and barely moved). The "base is an upper estimate" caveat was removed except for residual cash, where the back-check still shows over-statement. [src: scripts/analysis/cashflow/07_hindcast.py → findings/2026-11/cashflow/tables/calibration_factor.csv]
Calls, three stages: (1) earlier run: E Stable, D Watch; (2) after recalibration with unchanged rules: E Watch, D Warning, 2025-1 Residual Watch; (3) after the two rule changes below: E Watch, D Watch, 2025-1 Residual Watch, 2024-1 Residual Warning. [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/position_calls.csv]
Rule 1 (note Warning gate): a note can be a Warning only if cashflow shows a principal loss in base or downside, or its break-even multiple trigger is breached; judgement/proxy triggers move a note to watch at most. Rule 2 (tolerance): a multiple within 0.02x below its line counts as near, not breached, for all multiple-type triggers. The rule text is saved in the rule column of position_calls.csv. [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/position_calls.csv]
Margin rule (user decision 2026-12-06): residuals keep the zero line; notes use the peer-relative line above. Effect: 2024-1 D's margin trigger moves from breached to ok, so it has one breached trigger (the CE proxy); no call changes. 2025-1 E's primary dated test is now its break-even multiple rather than the margin. [src: scripts/analysis/credit-risk/06_watchlist.py → findings/2026-11/credit-risk/tables/position_calls.csv]
