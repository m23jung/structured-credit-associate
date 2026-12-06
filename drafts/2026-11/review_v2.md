# Review v2: IC deck and app, 2026-11 (Nov-26 distribution, Oct-26 collections)

Reviewer: senior-mgmt. Inputs: `drafts/2026-11/deck.md` v2 (with A2 hindcast added), `data_note.md`.
The app will be reviewed on the refreshed screenshots that dashboard is producing; that section is pending.

**Slide count: 6 core + A1–A3 (plus title).** On target.

**Provenance.** I re-checked every number that is new or changed in v2:
- `pair_gap_attribution` (2024-1 vs 2025-1 at age 22: 3.05 / 2.06 / 1.00)
- `driver_regression` (-0.50 / -0.46 at age 12)
- `residual_pv_illustrative` (3M $6.0m, 6M $8.5m at 15%)
- `margin_change_same_calendar_span` (-3.08 / -4.71 / -4.72, year earlier)
- `hindcast_summary` (0.90 / 0.94, n = 31)
- `near_term_check_summary`
- `lag_residual_delta` ($1.2m)
- `assumptions_table` (the lag text now reads 1M; the inconsistency is gone)

All of them resolve.

## DECK

### Closed from review_v1
- All three blockers are closed:
  - Slide 6 now says "LOOSENED", with the D move stated.
  - Slide 4 no longer claims "only".
  - Slide 4 now uses the 2024-1 vs 2025-1 pair, labelled reported.
- Slide 1: #7 now has a level. E's wording is fixed.
- Slide 5: the PV is labelled "ceiling", and the notes column is labelled principal + interest.
- Slide 6: the seasonality comparison names its deals, and #7 has an exit condition.
- Slide 3: the extensions bullet is cut.
- A2: the hindcast and the near-term check are added.
- Data note: the lag sensitivity is quantified.

### Fix (small; two block final approval)
1. **Slide 3 chart (blocking).** The PNG in `deck_charts/` is still the v1 render: min–max band, raw legend names, "same-age peers" in the title. I'll approve once the p10–p90 version lands and I've checked it.
2. **Slide 6, "the 3-month trigger looks through a one-month winter dip" (blocking).** The cited table doesn't support it. Last year's declines (3.1–4.7 pts) built up over five months, Jun→Nov, not one. A Dec–Feb seasonal dip lasting three months would trip a 3-month trigger. Say what the committee should do if it trips. For example: "A breach in Dec–Feb no worse than the same months last year does not by itself change the view. A breach still present at the May-27 distribution, after tax-refund season, does." Current value: +0.7 pts.
3. **Slide 4 headline vs bullet.** The headline says weaker borrowers "drive" the gap, while bullet 2 says the mix links are "weak". Soften the headline to "consistent with weaker borrowers at cutoff".
4. **A3.** Add "half-cash multiple" (used on slides 2 and 6) and "trailing-3m margin" (slide 6).
5. **Slide 1, #7 "No cash since Sep-26".** Add the `residual_cash_last6.csv` tag.

### Challenge (no change required)
- **Slide 2, "Coverage" column.** It still mixes the note break-even and the residual half-cash multiple. The footnote explains it. Acceptable.

### Deck verdict: **REVISE (minor)**
Fixes 1–2 are needed. Fixes 3–5 are one-line edits. Once the chart lands, I'll re-check and expect to approve without another full round.

## APP
Pending: refreshed screenshots after the p10–p90 band change. I'll check them against review_v1's app list (blocking items 1–4, 6, 7 and 11) and app–deck agreement.

### App verdict: **PENDING**
