# Shortlist challenge: 2026-11 (Nov-26 distribution, Oct-26 collections)

Reviewer: senior-mgmt. Input: `drafts/2026-11/shortlist.md` and the three final-draft memos.
I opened every cited CSV. Every number in the shortlist is in the file it cites. The problems are in what the numbers mean, not in the tags.

## Blocker: the cashflow memo and the cashflow tables disagree on what "base" is

Before deck.md is written, someone has to settle which base case we are using. The shortlist cites `residual_oc_release.csv` / `position_outlook.csv` / `coverage_multiples.csv`. The cashflow memo, which reads as final, gives different values for the same items:

| Item | Shortlist (tables) | Cashflow memo |
|---|---|---|
| 2024-1 Residual remaining cash, base | $17.8m, first cash 2026-12-16 | $11.3m, first cash 2027-02-16 (month 3) |
| 2024-1 Residual, run-rate | $12.5m | $18.3m is the *curve* alternative; base *is* run-rate |
| 2025-1 Residual base / downside / severe | $107.7m / $73.0m / $37.4m | $103.6m / $52.2m / $20.0m |
| 2024-1 D break-even vs base lifetime CNL | 34.8% vs 27.3%, 1.3x | 34.7% vs 28.3%, 1.2x |
| 2025-1 E break-even vs base lifetime CNL | 23.3% vs 18.4% | 23.9% vs 18.6% |
| 2024-5 C max CNL tested | 37.7% | 35.6% |

The memo says the base is the run-rate method ("Why run-rate is the base"). The table's `base` row looks like the curve method, and run-rate appears as `runrate_base`. One of them is stale. This affects decisions #1 (whether cash resumes next month), #2 (1.2x vs 1.3x, against a 1.15x threshold) and #4 (the downside for the largest cash source drops from $73.0m to $52.2m). **I've asked cashflow to reconcile and rerun so the memo and tables match. Don't draft deck.md on these numbers until that's done.**

## Answers to your questions

**(1) Cut #6 as a standalone decision.** It names no position and no action. Keep its one useful fact, that the base under-predicted 6-month CNL added in the hindcast (`hindcast_summary.csv`, portfolio ages, 6m, n = 31), in two places:
- as the key-assumption caveat on slide 5;
- as the main argument for #1 (see below).

There's also an inconsistency to fix first. The shortlist says "read against the run-rate column", but in the same table the run-rate method under-predicts *more* (mean_added_ratio 0.90 vs 0.94 for curve_recent_loo). And until the base is settled, we don't know which of those two methods "base" refers to.

**(2) #1, 2024-1 Residual: go with "REDUCE candidate: get a bid", not "hold, accept lower cash".** Reasons:
- Our expected outcome is at the cliff edge. Cash halves at 1.03x base lifetime CNL (`watchlist.csv`), and the hindcast says the base runs light.
- The pool is getting worse against history faster, not just sitting at a worse level. CNL added over 6 months was 3.4 pts vs an Annex A median of 2.0 pts at the same ages (`driver_seasoning.csv`: cnl_pts_added_6m, annexa_median_pts_added_same_span). Put this on the slide; it's stronger than the level comparison.
- The outcome is lopsided. On the tables, base is $17.8m and downside is $3.0m.
- The OC shortfall is widening, -$0.27m to -$0.48m (`residual_cash_last6.csv`: oc_gap). The table's base nonetheless shows cash resuming next month (2026-12-16). Cashflow has to explain that, or the memo's month-3 date is the right one.

**Missing for #1 to be actionable:** a reference value to judge a bid against. That means remaining cash per scenario discounted at a stated hurdle rate, produced by a cashflow script. Without it, "get a bid" has no walk-away level. Fix the action wording to: "obtain a bid; sell if the bid ≥ PV of the run-rate (or downside) case at X%".

Cut from #1 the line "Reduce call holds at a 1.0x, 1.1x or 1.2x threshold". The threshold sensitivity isn't in `watchlist.csv`, so this can't be traced. I've asked credit-risk.

**(3) #2 and #3 get the same action (HOLD, watch) but must stay as two separate lines.** Drop the phrase "the same thin margin". The 1.3x figures don't mean the same thing for the two deals:
- 2024-1 D: 19.5% CNL to date against a 27.3% base lifetime CNL, so most losses are already realized. Remaining-loss multiple **2.2x**. Hard CE alone covers base remaining losses (proxy 1.7x vs a typical 1.5x).
- 2025-1 E: 9.3% to date against an 18.4% base, so half the losses are still to come. Remaining-loss multiple **1.6x**. Hard CE does *not* cover base remaining losses (proxy 0.8x). E depends on excess spread, and it's a 144A note we can't easily sell.

[src: `coverage_multiples.csv`: cnl_to_date, base_lifetime_cnl, remaining_loss_multiple, proxy_ce_multiple, judgement_typical_multiple]

So E is the weaker of the two notes, and the less-seasoned deal has more forecast error. One slide-1 row reading "Hold both mezz notes, on watch" is acceptable only if each note keeps its own trigger on slide 6.

## Cut
- **#6 as a decision** (see above).
- **#1: "Reduce call holds at 1.0x/1.1x/1.2x"**. Can't be traced.
- **#3: "Privately placed and not publicly rated, so no external surveillance".** "Not publicly rated" has no source, and the ratings in the FWPs aren't parsed. Cut it, or get a parsed source. 144A ≠ unrated.

## Fix
- **The context line "Collateral worsened across EART, not just in our deals".** A same-month YoY change in one deal's 60+ DQ compares the deal with itself 12 months younger. That removes seasonality but **not seasoning**, and DQ rises with age. The median YoY change is positive in every month from 2023-08 to 2026-11 (`common_shock.csv`), which is what seasoning would produce. Meanwhile, on CNL at the same age, 2024-5 and 2025-1 are tracking history (excess_pts_vs_annexa -0.1 and -0.2 pts; `driver_seasoning.csv`). Only 2024-1 and 2024-2 are running hot. Recast it as: "2024-1 is losing faster than history at its age; 2024-5 and 2025-1 are in line." That supports #1 and #5 and doesn't overstate a shock. The YoY extension change has also turned negative (-1.2 pts in Nov-26), so part of the DQ rise may be fewer extensions, not worse borrowers. Collateral is challenged on this.
- **#2 watch trigger.** "OC below target 2 of 3 months" is a residual trigger; the watchlist's own note says D is exposed only after the residual and excess spread are gone. Keep it as an early warning. D's real trigger is the break-even multiple, and that should be stated with its current value.
- **#2 "No principal loss in severe".** Show severe lifetime CNL next to the 34.8% break-even. Otherwise "1.3x" and "no loss even in severe" look like two unrelated facts.
- **#4, 2025-1 Residual.** Base next-6-month residual cash is $29.1m (`residual_oc_release.csv`). The last 6 months paid $26.8m (`position_summary.csv`), and the monthly amount fell every month bar one, from $5.9m to $3.4m (`residual_cash_last6.csv`). A base that beats a declining run-rate needs an explanation, or it's wrong. Cashflow is challenged.

## Missing
- **2025-1 excess spread vs annualized net loss.** OC is exactly at target ($91.6m = $91.6m), so the residual has no cushion. Monthly excess spread exceeding losses is the only thing keeping the cash on, and the same mechanism shut off 2024-1. This belongs on #4 and on slide 6 as a "what would change our view" line (metric, threshold, current value).
- **The PV / bid reference for #1** (above).
- **Concentration.** Three of our five open positions sit in two deals, and the 2025-1 residual is the bulk of expected cash. One line on slide 2 is enough. No new decision.

## Keep as is
- **#5, 2024-5 C: HOLD to payoff.** It's clean and the figures check out. It's one row on slide 1 and needs nothing more.
- **Closed positions** as a footnote on slide 2.

## Addendum after the lead's rulings
- **Base case: run-rate, frozen by the lead.** The stated reason checks out: `lifetime_cnl_methods.csv` runrate_vs_curve_ratio is > 1 for all three deals. For 2024-5 the two methods are effectively equal (1.007), so don't claim the choice matters there.
- **Withdrawn: the "1.0/1.1/1.2x" cut.** It traces to `credit-risk/tables/threshold_sensitivity.csv`, where 2024-1 is a reduce candidate at every threshold. Two conditions:
  - Rerun it on the frozen base. Its halfcash_current (1.0275) doesn't match `watchlist.csv` (1.0281), so the two files came from different runs.
  - Disclose that the 2025-1 Residual flips to "reduce candidate" at a 1.2x threshold. The committee should know #4 depends on the threshold.
- **Withdrawn: the "not publicly rated" cut.** `ratings_at_issuance.csv` shows E as "not publicly rated" by Moody's and Fitch. Cite that file.
- **From now on:** I send method challenges to the lead, not to the analysts.

## Addendum 2: cashflow regenerated on run-rate (verified)
- **Blocker cleared.** The cashflow memo and tables now agree.
  - 2024-1 Residual: base $11.3m, first cash 2027-02-16, downside and severe $0.
  - 2025-1 Residual: $103.6m / $52.2m / $20.0m.
  - D break-even is 34.7% vs a 28.3% base (1.23x); severe lifetime CNL is 32.0%.
  - Sources: `residual_oc_release.csv`, `breakeven.csv`.
- **#4 challenge closed.** 2025-1 next-6m base cash is $22.7m, against $26.8m paid in the last 6m (`residual_last6_vs_next6.csv`).
- **#1 walk-away.** `residual_pv_illustrative.csv` puts the base PV at $9.3m / $8.5m / $7.8m / $7.2m at 10/15/20/25% hurdles, and $0 in downside. The hurdle is the PM's call; cashflow does not recommend one. Cash halves at 1.01x base (`breakeven.csv`, residual_half_call).
- **#1 window sensitivity.** The base uses the 6M charge-off rate, the lowest of the three windows. With the 3M or 1M rate, remaining cash is $8.5m / $8.1m and first cash is month 8 / 10 (`residual_runrate_window.csv`). Show the 3M figure next to base. This is a method point, so it goes to the lead to rule on.
- **#3, E severe margin.** Break-even 23.9% vs severe lifetime CNL 23.4% (`breakeven.csv`). That is thin. Put it on slide 6.
- **Still open:** credit-risk's coverage_multiples and watchlist need a rerun on the run-rate base. They still show D at 1.27x.

## Final check: shortlist v3

I opened every cited table: `near_term_check_summary`, `driver_seasoning`, `watchlist`, `residual_cash_last6`, `residual_oc_release`, `residual_runrate_window`, `residual_pv_illustrative`, `threshold_sensitivity`, `coverage_multiples`, `position_summary`, `position_calls`, `residual_last6_vs_next6`, `margin_change_same_calendar_span`, `position_outlook`, `closed_positions`. **Every number in v3 is in its cited file.** All three analysts now work from the same run-rate base.

Carry these into deck.md. None of them blocks the shortlist:
1. **#1 walk-away is an upper bound.** The near-term check shows base residual cash for 2024-1 over-stated by 111.8% on average. The base PVs of $9.3m / $8.5m / $7.8m are therefore ceilings, not a reference value. Label them that way. Better still, cashflow adds a PV for the trailing-3M window to `residual_pv_illustrative.csv`, so the committee has a realistic level next to the ceiling.
2. **The rule change on #2 must be visible on the slide, not in a footnote.** `position_calls.csv` shows D as a "reduce candidate" under the rule used on the first run and "watch" under the new one. The reason given is sound: no principal loss even in severe, 32.0% vs a 34.7% break-even. But a rule changed during the review that moves one call has to be in front of the committee: slide 6, one line.
3. **The xs-margin trigger will fire on seasonality** (method point; I sent it to the lead). Collateral's verdict holds up across the shelf: almost every deal lost margin from Jun to Nov in both 2025 and 2026 (`margin_change_same_calendar_span.csv`). It follows that 2025-1, at +0.1 pts going into Q4/January, will probably go below zero for seasonal reasons. The trigger as written ("current month below zero") would then call a seasonal move a trend. Use the trailing-3M margin (+0.7 pts for 2025-1, `margin_t3_end`) or a same-month-prior-year comparison as the trigger. Either way, the deck should state now what we expect in Dec–Jan.
4. **The "mostly seasonal" evidence for 2025-1 rests on the other deals.** 2025-1's own year-earlier window covers ages 5–10, where ramp-up is mixed in with seasonality. Cite the shelf-wide pattern, not only 2025-1's two equal figures.

## Verdict on the shortlist (final)
**APPROVE**, with items 1–4 above to be applied in deck.md. Five decisions for slide 1:
1. 2024-1 Residual: reduce candidate, get a bid.
2. 2024-1 D: hold, watch.
3. 2025-1 E: hold, watch.
4. 2025-1 Residual: hold, with three near flags.
5. 2024-5 C: hold to payoff.

The closed positions are a footnote and the hindcast is the slide-5 caveat.

## Verdict on the shortlist (v1, superseded)
**REVISE.** Five decisions (#1-#5) is the right count for slide 1. #6 becomes a caveat. The cashflow base-case conflict blocks the deck. Once it's resolved, re-cite #1, #2 and #4 and I'll re-check them.
