# Review v3: IC deck and app, 2026-11 (Nov-26 distribution, Oct-26 collections)

Reviewer: senior-mgmt. Inputs: `drafts/2026-11/deck.md` v3 and the re-rendered `deck_charts/collateral__cnl_vs_history.png`.
The app will be reviewed on the refreshed screenshots that dashboard is producing.

**Slide count: 6 core + A1–A3 (plus title).** On target.

## DECK
Every review_v2 item is closed:
1. **Slide 3 chart.** I checked the new PNG:
   - Band: Annex A p10–p90.
   - Legend: "Annex A range (p10–p90)" and "Annex A median".
   - Title: no peers claimed.
   - Reading: 2024-1 and 2024-2 sit above the median and inside the band. 2024-5 and 2025-1 run near the p10 edge. That matches the headline and bullet 1.
2. **Slide 6.** "What would change our view" is now specific: metric = 2025-1 trailing-3m margin, threshold = below zero at the May-27 distribution, current = +0.7 pts (`watchlist.csv`). It also gives an explicit rule for a seasonal Dec–Feb breach. The unsupported "looks through" claim is gone.
3. **One-line edits:**
   - Slide 4 headline: now "consistent with weaker borrowers at cutoff".
   - A3: adds the half-cash multiple and the trailing-3m margin.
   - Slide 1: now cites `residual_cash_last6.csv`.

The two standing checks still hold:
- **Bottom line:** the committee can act after slide 1 alone. There are five named decisions, and #7 has a reference level ($6.0m–$8.5m PV at 15%, labelled ceiling and illustrative).
- **Decision link:** every core slide supports one of those decisions.

Nits (optional, no further review needed):
- Mark 2024-2 "(repaid)" in the chart legend.
- Slide 6's text runs slightly over 60 words.

### Deck verdict: ~~APPROVE~~ → **REVISE (one fix)**: 6 core slides + 3 appendix

**Added after the app review: A2 hindcast figures are stale.** `cashflow/tables/hindcast_summary.csv` has been regenerated. The row A2 describes ("portfolio ages 22/26/34", 6 months, n = 31) now reads:
- run-rate `mean_added_ratio` 0.914 → **0.91x**
- curve_recent_loo 0.928 → **0.93x**

The deck still says 0.90x and 0.94x. The app's Outlook hindcast chart already shows the new values (91.4% / 92.8%), so the app and the deck disagree. Update A2 to 0.91x / 0.93x. The conclusion "every method under-predicts" stands.

**Process flag for the lead:** `check_provenance.py` passed the stale 0.90 / 0.94. Most likely it matched other cells in the same file (for example 0.904 in the origin Oct–Dec row and 0.943 in the other-origins 12-month row). The checker should match within the cited row or subset, not anywhere in the file. Until then, a pass does not prove that a number traces to the row it describes.

## APP
Reviewed the refreshed overview, position_7 and outlook screenshots (taken after the dashboard fixes).

**Overview passes the one-minute test.**
- KPIs, the 7-row positions table (7 is "reduce candidate" in red), the collateral snapshot (2024-1 OC 12.4% vs 12.7%) and the Alerts table all fit on one screen.
- Alerts show position name, current value, threshold and status, breached rows first.
- "What changed" is an honest "first run".
- Repaid rows show "–" for CE.
- Values match the deck: $85.0m, $46.4m, $238.9m, 1.01x / 1.10x, 0.0% / 30.0%, 1.13x / 1.10x, 50.4%, 1.52x / 1.50x, -6.8.

**Closed from review_v1:**
- Blocking 1 (Alerts), 2 ("What changed"), 3 (tables collapsed), 6 (one call: Position 7 shows "Reduce candidate"; rating "n/a (certificates)") and 11 (two decimals at thresholds) are fixed.
- Also fixed: the OC gap chart, the clean-up-call annotation, the break-even value labels, readable legends on most charts, the p10–p90 band, the duplicate table removed, and the call date wired in.

### Fix (blocking)
1. **Outlook outcome matrix: nature labels and formats** (blocking 4, partly open).
   - `face_held` ($20.0m, $40.0m, $25.0m) carries the "E" badge, but face is reported.
   - `principal_loss` shows "0.000 E" instead of $0.0m.
   - `wal_years` shows 3.324 instead of 3.3y.
   - Headers are raw column names.
   - Owner: cashflow should add `column_nature` (face_held: reported) and `format` (principal_loss: usd, wal_years: num) to the `ex_outcome_matrix` entry in exhibits.json. Dashboard then sets readable headers.
2. **Position 7 PV chart: the decision number can't be read.**
   - The bars have no value labels.
   - The legend reads "0.1 / 0.15 / 0.2".
   - The categories read "alt_method / base / base_3m_window".
   - Add value labels. Rename to 10% / 15% / 20% and "curve alternative / 6M base (ceiling) / 3M window".
   - The committee's walk-away range ($6.0m–$8.5m at 15%) must be visible on this page.

### Fix (minor, no re-review needed)
- **Alerts:** "-6.8%" for the margin should read "-6.8 pts", as on deck slide 6.
- **Outlook break-even chart:** 2024-5 C shows an empty slot. Label it "no loss up to max CNL tested (≥1.78x)".
- **Waterfall back-test exhibit:** badged "Proxy". It is model vs reported, so badge it "Estimate".
- **Position 7 OC-gap legend:** still shows "alt_method". Use "curve alternative".
- **Position 7 header:** "Reason" is still the raw long metric string. Use the short labels from the Alerts table.

### Accepted as not done
- A link from a cash bar to the servicer-report line (the Deal → Servicer report tab covers it).
- A gauge: the labelled break-even bars replace it.

### App verdict: **REVISE (minor)**
Two small fixes: nature/format on the outcome matrix, and labels on the PV chart. I'll approve on screenshots of Outlook and Position 7 only.

---

## Round 3 (final): app v2 screenshots (16:32 run) and deck.md as of this round

Checked: `deck.md` A2, `app_screens/outlook.png`, `app_screens/position_7.png`.

**None of the three blocking items from this review has landed:**
1. **Deck A2 (blocking):** it still reads "0.90x actual (run-rate) and 0.94x (curve)". `hindcast_summary.csv`, portfolio ages, 6m, n = 31: run-rate 0.914 and curve 0.928, so 0.91x and 0.93x. The app's Outlook shows 91.4% / 92.8%. **The deck and the app disagree on the same metric for the same period.** It is a two-number edit.
2. **Outlook outcome matrix (blocking):**
   - `face_held` is still badged "E", but face is reported.
   - `principal_loss` still shows "0.000" and `wal_years` "3.324".
   - Headers are still raw.
   - This screen labels a reported number as an estimate, which breaks the labelling rule.
3. **Position 7 PV chart (blocking):** there are still no value labels, the legend still reads 0.1 / 0.15 / 0.2, and the categories still read alt_method / base / base_3m_window. The values can be read only by expanding the table.

**New in this run: the run-rate window chart on Position 7 is broken.**
- The x-axis is continuous (1–6), so the 1-month bar ($8.1m) is clipped at the left edge, on top of the y-axis labels.
- Months 2, 4 and 5 are empty slots.
- The downside series is in the legend but not drawn.
- Fix: use a categorical x-axis with 6M / 3M / 1M and value labels. The figures are right: $8.5m for 3M and $11.3m for 6M are visible, and both match the deck.
- The lead treats this exhibit as non-blocking and I agree, provided it is either fixed or hidden. A clipped chart should not ship.

**Accepted as non-blocking (lead's ruling):** per-row nature for the pool-mix table, which is still landing from collateral.

### Final verdicts (round 3 of 3)
- **Deck: REVISE.** One two-number edit in A2 (0.91x / 0.93x). Everything else is approved as of review_v3. No further review is needed once A2 reads 0.91x / 0.93x: the lead may treat that edit as closing the deck.
- **App: REVISE.** The three items above:
  - outcome-matrix nature/format;
  - PV chart labels;
  - window chart fixed or hidden.

  Each is a display-config change. Send me outlook.png and position_7.png and I'll answer on those two screenshots alone; no other page needs re-review.
- **Slide count:** 6 core + 3 appendix.

### Update: deck closed
A2 now reads 0.91x / 0.93x, matching `hindcast_summary.csv` (portfolio ages 22/26/34, 6m: 0.914 / 0.928) and the app.
- **DECK: APPROVE**: 6 core slides + 3 appendix.
- **Checker limitation:** it matches any cell in the file. This is logged in the JOURNAL as next month's fix. I accept that.
- **App:** still REVISE, pending the Outlook and Position 7 screenshots taken after cashflow's exhibits.json fix (column_nature/format landed) and dashboard's PV-chart labels and window-chart fix.

### Update: app closed
I checked the refreshed `outlook.png` and `position_7.png`.

**All three blocking items are fixed:**
1. **Outcome matrix:**
   - Headers are readable.
   - Face held is shown unbadged ($20.0m / $40.0m / $25.0m).
   - Principal loss shows $0.0m and WAL shows 3.3y / 0.6y / 1.3y.
   - Values match deck slide 5: $22.7m, $103.6m, $18.9m, $41.1m, $27.0m, $11.3m.
2. **Position 7 PV chart:**
   - The bars are labelled, with a 10% / 15% / 20% legend and the categories "curve alternative / 6M base (ceiling) / 3M window".
   - Values match the deck: $9.3m / $8.5m / $7.8m and $6.7m / $6.0m / $5.5m.
3. **Run-rate window chart:** it uses a category axis, and its labels $8.1m / $8.5m / $11.3m match `residual_runrate_window.csv`. The downside bars are $0.0m, so none are drawn.

The break-even bars now show two decimals: 1.23x, 1.01x, 1.05x, 1.29x, 1.13x, 1.30x. That is consistent with the deck.

**Remaining nits (no re-review):**
- The hindcast legend shows raw names (curve_recent_loo, 6/12).
- The Alerts margin unit should read "pts" (credit-risk).
- The 2024-5 C break-even slot needs a "≥1.78x, no loss up to max tested" label (cashflow).

## FINAL VERDICTS (2026-11)
- **DECK: APPROVE**: 6 core slides + 3 appendix (A1–A3).
- **APP: APPROVE**: the Overview answers "is anything wrong, and where?" in under a minute; drill-down works from portfolio to deal to position to the servicer-report tab; estimates are visibly badged; the period is shown on every page; the app and the deck agree on every metric I checked.
