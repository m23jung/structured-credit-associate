# Review v1: IC deck and app, 2026-11 (Nov-26 distribution, Oct-26 collections)

Reviewer: senior-mgmt. Inputs: `drafts/2026-11/deck.md` v1, `data_note.md`, `deck_charts/collateral__cnl_vs_history.png`.
App screenshots have not arrived yet; the app verdict is pending.

**Slide count: 6 core + 3 appendix (A1–A3), plus a title page.** This meets the 6-slide target.

**Provenance check.** I opened every table cited on slides 1–6 and A2:
- `position_calls`, `ex_outcome_matrix`, `coverage_multiples`, `watchlist`, `closed_positions`
- `position_summary`, `portfolio_kpis`
- `driver_seasoning`, `age_adjusted_common_shock`, `driver_extensions_test`, `deal_compare_same_age`, `pair_gap_attribution`, `driver_regression`
- `assumptions_table`, `near_term_check_summary`, `residual_pv_illustrative`, `margin_change_same_calendar_span`, `backtest_summary`

Every number is in its cited file. The problems below are about wording, a claim the table doesn't support, and one inconsistency inside a table.

---

## DECK

### Fix (must-do before APPROVE)
1. **Slide 6, rule-change line: "tightened" is wrong.** `position_calls.csv`: the OLD rule made D a reduce candidate on 1 breach + 2 breach-or-near. The NEW rule needs 2 breaches, or 1 breach + 2 near. The new rule is *looser*: it moved D from reduce to watch. Telling the committee we "tightened" the rule while it took a position off the reduce list is the one error here that could mislead the committee. Write: "Reduce rule loosened during review so that deal-level triggers alone don't force a sale of a note with no loss in severe; under the old rule D would be a reduce candidate (judgement)."
2. **Slide 4, "proprietary score is the only pool-mix factor still linked to CNL after controlling for vintage": `driver_regression.csv` doesn't support it.**
   - At age 12 the partial correlations are proprietary score -0.50, top-5 state share -0.46, lowest-score bucket +0.39 and bureau score -0.37.
   - At age 24 proprietary falls to -0.17 and initial OC is +0.61.
   - Either write "strongest at age 12 (P, n = 21)" or cut the bullet.
3. **Slide 4, attribution uses the wrong pair.** The 3.2 pt gap is 2024-2 vs 2025-1, and 2024-2 is a closed position. The same table has **2024-1 vs 2025-1 at age 22**: gap 3.05 pts, of which 2.06 from gross losses and 1.00 from recoveries (`pair_gap_attribution.csv`, same_age row). That pair is the one that supports decision #7, so use it. The attribution is a decomposition of reported data, so label it reported, not (E).
4. **Slide 4 doesn't state its decision link.** Add the "so what" to the headline or a bullet. For example: 2024-1's gap comes from borrower quality at cutoff, so it won't mean-revert. That supports reducing #7 and holding 2025-1/2024-5.
5. **Slide 6, seasonality line: name the deals.** "Older deals lost 3.1 to 4.7 pts" is in fact 2024-1, 2024-2 and 2024-5 in the year-earlier window (-3.08, -4.71, -4.72). They aren't "older deals"; they're our own deals a year ago. Say so.
6. **Slide 6, "what would change our view" contradicts itself for 2025-1.** It says the view changes if the trailing-3m margin goes below zero, then says to expect a seasonal dip. State which it is. For example: "a seasonal dip below zero in Dec–Feb alone doesn't change the view. It does if the trailing-3m margin is still below zero at the May-27 distribution (after tax-refund season), or if it falls below the same months last year." Current value +0.7 pts.
7. **Slide 6, add the exit condition for #7.** We're asking for a bid. What would make us keep the residual instead? For example: OC back at target and trailing-3m margin above zero. Current values: OC -$0.48m vs target, margin -6.8 pts.
8. **Slide 1, E row: "HOLD (rule), first to move" is jargon.** Write "HOLD. First to act on if the 2025-1 margin turns negative (now +0.7 pts, trailing 3m)."
9. **Slide 1, #7 row: the committee can't act without a level.** Add a reference such as "illustrative PV $6.0m–$8.5m at 15% (3M vs 6M window, E); hurdle = PM". The source is `residual_pv_illustrative.csv`. Also add a tag for "No cash since Sep-26" (`residual_cash_last6.csv`).
10. **Slide 5, the PV line needs "ceiling".** The line before it says the base over-stated 2024-1 residual cash by 111.8%. The PV line should say "upper bound", not just "illustrative".
11. **Slide 5, column label.** For the notes, "Remaining cash" is principal plus interest (D $27.0m on $25.0m face). Label it "principal + interest" so no one reads it as gain.
12. **Slide 3 chart (`collateral__cnl_vs_history.png`):**
    - **Band.** It shows the Annex A **min–max**, but the spec and the exhibit contract call for **p10–p90**. A min–max band makes 2024-1 look "within range" when it sits near the 75th percentile.
    - **Legend.** It shows raw column names ("annexa_cnl_min – annexa_cnl_max", "annexa_cnl_median"). Rename them to "Exeter history 2018–24, p10–p90" and "median".
    - **Title.** It says "and same-age peers", but no peers are plotted. Fix the title.
    - **2024-2.** Mark it "(repaid)".
    - **Axes.** Add an x-axis label (months seasoned). Shade or mark the last 6 months, since the headline is about them.
13. **A2 / assumptions inconsistency.** In `assumptions_table.csv` the recovery-rate row says "trailing 6M, **lagged 3M**", while the recovery-lag row and A2 say **1 month**, and the per-deal row says `recovery_lag_months` = 1. One of them is stale. Cashflow should fix the table so A2 can cite it cleanly.
14. **Data note: "results are not sensitive to it [recovery lag]"** needs a number or has to go. The earlier lag check moved the 2024-1 residual from $11.3m to $12.5m, which is about 10% and not nothing. Cite `lag_sensitivity.csv` or `lag_residual_delta.csv` or cut the phrase.

### Cut
- **Slide 3, bullet 3 (extensions, r = 0.03).** It doesn't move any decision. It belongs in the app's Collateral page. Use the slot for the "so what" (Fix 4 applies the same idea to slide 3: 2024-1 worse than history → #7; 2025-1/2024-5 in line → hold).

### Challenge
- **Slide 2 overlaps slides 1 and 6.** That's acceptable because the outline mandates it. The "Coverage (E)" column mixes two different measures: break-even for notes and half-cash for residuals. Either split the column, or keep the footnote and add "different basis" in the header.
- **A2 tests the waterfall, not the forecast.** The outline says "model back-test errors". The errors that matter to the committee are the forecast ones: the hindcast (all methods under-predict; run-rate 0.90 / curve 0.94 at our ages, `hindcast_summary.csv`) and the near-term check (111.8% / 31.7%). Add those two lines to A2.

### Missing
- **A3 definitions:** "half-cash multiple" (used on slides 2 and 6) and "trailing-3m margin".

### Deck verdict: **REVISE**
Fixes 1–3 are factual or misleading and block approval. The rest are wording and labels. Structure, count and decisions are right. Slide 1 is close to letting the committee act on its own once Fixes 8–9 are in.

---

## APP
Screens reviewed: overview, outlook, deal_2024-1 (summary + servicer_report tab), position_6, position_7. The others were spot-checked only by the drill path.

**Is anything wrong, and where, in under a minute?** Only from the top half of the Overview:
- The positions table flags #7 "reduce candidate" in red and shows the watch calls.
- The collateral snapshot shows 2024-1 OC 12.4% vs a 12.7% target.
- The Alerts box and everything below it work against that.

**Drill-down:** Overview → Deal → Position works, with breadcrumbs. Deal → Servicer report tab exists. Not linked: from a position's cash bar to the servicer-report line for that month.

**App vs deck agreement:**
- **Matches:** the slide 2 coverage column (1.3x / 1.1x / 1.8x / 1.2x / 1.0x), hard CE, $85.0m, $238.9m, $46.4m, the -6.8 pts margin and 0.0% downside share.
- **Mismatches:**
  - Multiples are rounded to one decimal in the app. The 2024-1 half-cash shows "1.0x vs 1.1x" (deck 1.01x vs 1.10x), the 2025-1 Residual shows "1.1x vs 1.1x, near" (deck 1.13x vs 1.10x), and D's CE proxy shows "1.5x vs 1.5x, near" (deck 1.52x vs 1.50x). Equal-looking numbers flagged "near" confuse the reader.
  - The Overview "Percentile rank" exhibit still says "every deal moved up… deterioration is worse than ageing alone". That contradicts deck slide 3 and collateral's corrected finding.
  - The deck's #1 walk-away numbers (PV $9.3m/$8.5m/$7.8m; 3M-window $6.7m/$6.0m/$5.5m; base $11.3m vs 3M $8.5m) appear nowhere in the app.

### Fix
1. **Overview Alerts:** each row shows position # and metric name only. There is no position name, current value, threshold or status, and the metric text is truncated. Show: position name · short metric label · current · threshold · status, sorted breached → near.
2. **Overview "What changed this period":** it renders every collateral exhibit, including a 68-row long-format table expanded by default. The spec says top month-over-month moves. Move the exhibits to the Collateral page and show at most 5 moves here.
3. **Tables collapsed by default everywhere.**
   - The Outlook page is ~35,600 px tall and Deal 2024-1 is ~10,900 px, because tables of 100–200+ rows are expanded by default (e.g. the 211-row projected note balances).
   - Outlook should be: scenario selector, position × scenario matrix, assumptions, back-test. Nothing else open.
4. **Nature badges wrong:**
   - The duplicate watchlist table on the position pages marks reported values (extension rate, 60+ DQ, carryover, reserve draws) with "E".
   - The pool-mix table badges `months_seasoned` and reported CNL as "P".
   - Overview "Cash last 6m" looks badged; please confirm. Cash received is reported.
   - Nature must be per column, not per exhibit.
5. **Closed positions show Hard CE ~101.9% / 102.8%** (rows #1 and #5 on Overview). Show "–" for repaid positions.
6. **Position 7 header** says "Status: Watch", while the call line says "reduce candidate". There must be one call. It also reads "Rating at issue: not publicly rated" for residual certificates; use "n/a (certificates)".
7. **Position 7: add the walk-away panel.** It should show the PV table (6M base and 3M window, 10/15/20%), labelled "illustrative, upper bound, hurdle = PM", and the base vs 3M/1M window remaining cash and first-cash month. That is decision #1 and it isn't in the app.
8. **Deal OC vs target chart** (positions 6 and 7): two overlapping lines on a $0–100m axis make the $0.48m shortfall invisible. Plot OC minus target (gap) instead, or add it as a second panel.
9. **Projected monthly cash, position 7:** one spike at 2029-08 dominates the chart. Annotate it "clean-up call release (assumed)".
10. **Break-even bar charts** (positions 6 and 7): bars at 28–35% are indistinguishable. Label the values on the bars, or show them as a horizontal number line with the base, downside and severe markers.
11. **Multiples to two decimals** wherever a threshold comparison is shown, so the app matches the deck.
12. **Deal 2024-1 Summary:** "Projected clean-up call date (E): pending: cashflow analysis". Cashflow has it (`residual_oc_release.csv`, call_date). Wire it in.
13. **Axis and legend hygiene:**
    - Position 6 cash chart y-axis repeats "$0.1m" four times.
    - Legends across the app show raw column names (`residual_cash_received`, `annexa_cnl_min – annexa_cnl_max`, `oc_amount`).
    - The CNL chart band is min–max, not p10–p90 (same as the deck chart).

### Cut
- **Duplicate "What would change our view: <position>" exhibit table** at the bottom of each position page. It repeats the table above with no threshold or status, and its badges are wrong.
- **Overview:** the month-over-month seasonality line chart and the pool-mix long table. Both belong on the Collateral page.

### Challenge
- **Position pages "Coverage multiple" box** is a single number in a large empty card. The spec asked for break-even vs base projected CNL as a gauge. Merge it into the break-even chart (Fix 10) and drop the card.

### Missing
- The deck's #1 walk-away numbers (Fix 7).
- A link from a position's monthly cash bar to the servicer-report line for that month.

### App verdict: **REVISE**
Fixes 1–4, 6, 7 and 11 block approval. The data matches the deck. The problems are clutter, wrong nature labels, and decision #1 missing from the app.
