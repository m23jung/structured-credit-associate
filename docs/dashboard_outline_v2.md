# Monitoring Platform v2: Redesign Outline for Approval

**Status: APPROVED (2026-12-05).** The user approved all four decisions: v2 navigation (Exeter Shelf removed as a page),
the answer-first template with curation, Explain as loss-chain findings plus Outlook in three steps, and external macro data
(used-vehicle prices and unemployment). v2 replaces v1's app sections. The deck section of v1 is unchanged except
where noted in "Deck alignment".

Unchanged from v1: display-only rule, provenance hovers, E styling, period selector, tech stack, tests, exhibits contract
(extended below).

## Why a redesign
Review of the 2026-11 screenshots:
- **Pages are too long.**
  - Collateral is ~7,000 px.
  - Deal 2024-1 servicer report is ~11,000 px.
  - Shelf is ~10,000 px.
  - Pool composition is ~9,900 px.
- **Exhibits are rendered in file order with equal weight.**
  - The Collateral page stacks about a dozen charts, then the pool tables, then the raw memo.
  - The reader has to find the story.
- **The Overview has no headline.** It shows three wide tables (about 12 columns each) and no sentence saying what's wrong.
- **Charts carry too many series.** Some have up to 12 series per chart, deal colours change between pages, and legends are long.
- **Navigation overlaps.** There are 6 top-level items plus 2 dropdowns, and 7 tabs per deal. Collateral, Shelf and the deal pages show versions of the same curves.

## Design principles
1. **Organise by the brief's three questions.** *Monitor* (is anything wrong?), *Explain* (what happened to the collateral
   in the last 6 months, and why do the deals differ?), *Outlook* (next 6 months, what it means per position, what
   would change our view). Deals and positions are drill-downs, not separate stories.
2. **Answer first, then evidence, then detail.** Every page follows the same template (below). The answer must fit in the
   first screen (≈ 900 px on a laptop). Everything else is collapsed under "Detail" or moved to "Workpapers".
3. **Curate.** At most 4 headline exhibits per page, chosen by the analyst who owns them (new `section`/`priority`
   fields). Every other exhibit stays one click away in Workpapers.
4. **One visual grammar.**
   - **Deal colours:** each deal has one fixed colour everywhere (app and deck). Peers are grey, Annex A history is a light band.
   - **Axes:** same-age comparisons use months seasoned. Calendar time is used only for shared shocks and seasonality, and the axis title says which.
   - **Series:** ≤ 3 per chart. More than that becomes small multiples (one small chart per deal, shared y-axis).
   - **Labels:** charts use display labels, never raw column names. Tables keep raw names in the hover only.
   - **Status:** chips in 3 colours (ok / near / breached) and 4 call colours (hold / watch / reduce / closed), the same on every page.
5. **The collateral story follows the loss chain.** Borrowers fall behind (delinquency) → loans are written off
   (charge-offs) → the car is sold (recoveries) → net loss → absorbed first by excess spread → which builds OC → cash
   to the residual; the notes sit behind both. Explain and Outlook both use this order, so the reader always knows where a
   metric sits.

## Navigation
```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ EART Portfolio Monitor   Period [Nov-26 ▾] = Nov-26 distribution · Oct-26 collections │
│                                                     Data ✓ validated   Glossary [?]   │
├──────────────────────────────────────────────────────────────────────────────────────┤
│  Monitor   Explain   Outlook   │   Deals ▾   Positions ▾   │   Workpapers   Data        │
└──────────────────────────────────────────────────────────────────────────────────────┘
```
- **Top-level pages:**
  - **Monitor**, **Explain** and **Outlook** are the three questions.
  - **Deals** and **Positions** are drill-downs.
  - **Workpapers** holds every analyst exhibit and memo, filterable by role and scope.
  - **Data** covers validation, freshness, sources and the servicer-report viewer index.
- **Exeter Shelf is removed as a page.** Peer context appears as a grey overlay or "vs peers" panel where it answers a question (Explain, Deal).
- **Glossary [?]** opens a side panel with plain-English definitions (collateral, CNL, DQ, extensions, excess spread, OC, CE, residual, break-even). Metric names in the UI link to it.

## Page template (every page)
```
┌ HEADLINE ──────────────────────────────────────────────────────────────────────────┐
│ One sentence stating the conclusion (from the owning analyst's exhibit takeaway or │
│ a `headline` row in their table; the app never writes its own sentence)            │
├ KEY FIGURES (3–4 tiles: value · vs benchmark · status chip · sparkline) ───────────┤
├ MAIN EXHIBIT (one chart or one compact table) ─────────────────────────────────────┤
├ SUPPORTING (≤ 3 exhibits, side by side where possible) ────────────────────────────┤
├ ▸ Detail (collapsed: full tables, secondary charts)                                │
└ ▸ Workpapers for this page (link, pre-filtered)                                    ┘
```

## Page 1: Monitor `/`. Question: is anything wrong, and where?
```
┌ HEADLINE: e.g. "One position needs action: 2024-1 Residual (reduce candidate); four hold." ┐
├ Tiles: Balance held │ Cash last 6m │ Positions by call (chips) │ Breached triggers │
├ Positions (6 columns) ─────────────────────────────────────────────────────────────┤
│ Call chip │ Position │ Balance / share │ Cushion (CE or half-cash multiple, E) │   │
│ Cash last 6m + sparkline │ Top trigger (metric · current vs threshold)          │   │
│ closed positions collapsed into one line: "2 repaid: …"                           │
├ Deal cards (4, one per deal) ──────────────────────────────────────────────────────┤
│ [2024-1] CNL vs Exeter history at same age: percentile + mini curve with band │    │
│          OC vs target chip │ residual paying? yes/no                           │    │
├ ▸ Detail: full position table (all v1 columns), full collateral snapshot, alerts  │
└────────────────────────────────────────────────────────────────────────────────────┘
```
"What changed this period" becomes a tile row once a prior period exists. On the first run it is hidden, not shown as text.

## Page 2: Explain `/explain`. Question: what happened to the collateral in the last 6 months, and why do the deals differ?
Replaces v1 "Collateral". The page is a short story of **3–5 numbered findings**, each one row of the template:
```
┌ HEADLINE (collateral analyst) ─────────────────────────────────────────────────────┐
├ "What the collateral is" strip: one line + loss-chain diagram (static, no numbers)  │
│   delinquency → charge-off → recovery → net loss → excess spread → OC → residual    │
│   each step clickable → scrolls to the finding that covers it                       │
├ Finding 1  [title = conclusion]   one chart   2–3 lines of text   ▸ evidence        │
├ Finding 2  …                                                                        │
├ Finding 3  …                                                                        │
├ Finding 4  …                                                                        │
├ Why the deals differ: one compact table (deals × drivers at the same age) + 1 chart │
├ ▸ Explore: v1 metric explorer (metric · axis · overlays), collapsed by default      │
└ ▸ Detail: pool mix at cutoff (tables), last 6 vs prior 6 vs YoY table               ┘
```
- Findings come from collateral `exhibits.json` entries with `"section": "explain"` and `"finding": N`, in that order.
- Each finding states its **benchmark**: vs its own history (seasonality-aware), vs Exeter history at the same age, or across deals. A level without a benchmark is not a finding.
- Pool-mix tables move to Detail. The explorer is still there for drill-down but no longer the first thing on the page.

## Page 3: Outlook `/outlook`. Question: what do we expect for the next 6 months, what does it mean per position, and what would change our view?
Three steps, in order:
```
┌ HEADLINE (cashflow analyst) ───────────────────────────────────────────────────────┐
├ STEP 1  What we expect for the collateral (E)                                       │
│   per deal: projected net loss next 6m, base vs downside, with the last 6m actual   │
│   beside it; expected seasonal path (DQ/loss into Q4–Jan, relief Feb–Apr)           │
│   credibility line: model back-test and hindcast bias, one sentence + link          │
├ STEP 2  What it does to each deal (E)                                               │
│   per deal: OC vs target path, excess spread vs losses, month residual cash resumes │
├ STEP 3  What it means per position (E)                                              │
│   position × scenario matrix: cash next 6m, principal loss, remaining cash (residuals)│
│   + break-even vs scenario lifetime CNL (one bar per position, threshold line)      │
├ WHAT WOULD CHANGE OUR VIEW: one table, one row per position:                        │
│   signal · threshold · current · when we check (date) · what we'd do                │
├ ▸ Detail: assumptions table, scenario definitions, per-scenario cash paths          │
└────────────────────────────────────────────────────────────────────────────────────┘
```
Scenario selector stays, but the default view shows base and downside side by side, not one at a time.

## Page 4: Deal `/deals/:deal`
Tabs cut from 7 to 4:
1. **Summary:** the template. Headline, tiles (seasoning, pool factor, CNL vs history percentile, OC vs target), capital-structure stack with our positions highlighted, and the "vs peers" panel (from the v1 vs-peers tab).
2. **Performance:** small multiples along the loss chain (DQ + extensions, charge-offs/recoveries, net loss vs excess spread, OC vs target, residual cash). Fixed order, fixed colours.
3. **Cash waterfall:** unchanged.
4. **Servicer report:** sections collapsed by default, with a search box. The original-filing link stays.

Pool composition moves into Summary ▸ Detail.

## Page 5: Position `/positions/:id`
Same content as v1, reordered to the template:
- **Headline:** the call, plus the reason in one line from credit-risk.
- **Tiles:** balance, cushion, cash last 6m, top trigger.
- **Main exhibit:** projected cash, base vs downside.
- **Supporting:** protection, break-even, and the "what would change our view" rows for this position.
- **Detail:** walk-away PV and loss-rate window, for residuals.

Closed positions get a one-card page.

## Page 6: Workpapers `/workpapers`
Every exhibit from every role, filterable by role / scope / nature, with its takeaway, chart, table, script and memo.
Nothing is lost from v1; it is only moved off the main path.

## Page 7: Data `/data`
As v1, plus the glossary and the servicer-report index.

## Exhibits contract additions (CLAUDE.md to be updated on approval)
```json
{"section": "monitor | explain | outlook | deal | position | workpaper",
 "finding": 1,             // explain only: order of the finding on the page
 "priority": 1,            // 1 = main exhibit, 2 = supporting, 3+ = Detail/Workpapers
 "headline": true}         // this exhibit's takeaway is the page headline (one per page per role)
```
The defaults keep v1 behaviour. An exhibit with no `section` goes to Workpapers only, so nothing breaks and the analysts opt in.

## Acceptance criteria (senior-mgmt checks these on screenshots)
1. **One-minute test:** on each of Monitor, Explain and Outlook, the headline and key figures answer the page's question in the first screen with nothing expanded.
2. **Length:** no page is taller than ~2.5 screens with Detail collapsed. Exception (user decision 2026-12-05): Outlook may run to ≤ 3 screens, because it carries three steps and already passes the one-minute test.
3. **Charts:** at most 3 series per chart. Deal colours are the same on every page and in the deck. No raw column names in legends or axes.
4. **Content:** every v1 exhibit is still reachable within two clicks (via Workpapers).
5. **Unchanged rules:** the app and the deck show the same value for the same metric. Provenance hovers and E styling stay as in v1.

## Work split (once approved)
| Who | What |
|---|---|
| dashboard | navigation, page template, Monitor/Explain/Outlook/Deal/Position/Workpapers pages, colour and axis rules, glossary panel |
| collateral | restructure into 3–5 findings along the loss chain (`section`, `finding`, `priority`, headline), plus a compact "why the deals differ" table |
| cashflow | collateral-level outlook tables (Step 1: projected net loss next 6m per deal vs last 6m actual; seasonal path) and deal-level Step 2 tables |
| credit-risk | "what would change our view" table with a check date and an action per position; per-position headline |
| lead | glossary text (no numbers), CLAUDE.md contract update, deck alignment |
| senior-mgmt | review against the acceptance criteria |

## Deck alignment
- No change to the slide count or structure.
- Slides 3–4 adopt the Explain findings (same titles, same charts).
- Slide 5 adds the Step 1 collateral outlook line above the position table.
- Deal colours match the app.

## Decisions (approved 2026-12-05)
1. **Navigation:** approve Monitor / Explain / Outlook + Deals / Positions + Workpapers / Data, with Exeter Shelf removed as a page?
2. **Template and curation:** approve the answer-first template, ≤ 4 headline exhibits per page, and the rest to Workpapers?
3. **Explain as numbered findings along the loss chain**, and **Outlook as three steps** (collateral → deal → position)?
4. **External macro data:** add one or two public series to strengthen the "why" (e.g. used-vehicle prices, which drive recoveries; unemployment, which drives defaults)? If yes, the lead adds a saved download script under `data/external/` and records it in CLAUDE.md and JOURNAL.md. If no, Explain states that drivers are limited to deal data and Exeter history.

## Amendment (user request, 2026-12-05): Overview page and header
- Monitor renamed **Overview**. No question line, no headline sentence, no KPI tiles, no "Repaid:" text line.
- Positions table: all 7 positions in position-number order, repaid rows greyed with a "repaid" status and repaid date; separate Deal and Class columns.
  The Deal cell opens the deal page and the row opens the position page; the Deals and Positions dropdowns are removed.
- Period selector: a month grid with a year switch (months without data disabled). The distribution/collection months show on hover.
- Status "reduce candidate" displays as **reduce** (the data value is unchanged).

## Amendment 2 (user request, 2026-12-05)
- Header: larger product name; no page title on Overview (the tab names it). Deals above Positions.
- Deal cards: one shared y scale and x range (months since cutoff) across the four deals, with a legend line above them.
- Charts app-wide: hover values show in a readout strip below the plot, not a floating box over it.
- "Detail": folds restyled as a light ▸ link; Overview detail is a tab strip (Alerts / All position fields / Collateral snapshot).
- Positions table: sortable by any column (status sorts reduce → watch → hold → repaid); CUSIP column ("144A, none" for Class E, "certificates" for residuals).
- Number hover pop-ups removed app-wide; nature still shown by style (italic + E, P badge). Supersedes "provenance hover" in acceptance criteria.

## Amendment 3 (user decision, 2026-12-05): Explain → Performance
- The app is the monitoring tool; the monthly narrative (findings, takeaways, headline) lives in the IC deck only.
- Explain is replaced by **Performance** (`/performance`; `/explain` redirects): four rows of per-deal small multiples on one shared scale,
  x = months since cutoff (cumulative net loss vs Exeter and peer ranges; annualized net loss; 60+ DQ with extension rate;
  excess spread minus net loss, last 12 months), then the same-age pool comparison table, then tab headers for the metric explorer and pool mix.
- No finding cards, loss-chain strip, takeaways or evidence folds. `section: explain` exhibits remain reachable in Workpapers.

## Amendment 4 (user decision, 2026-12-05): Performance as combined benchmarked charts
- One chart per metric with all four deals as lines (x = months since cutoff, axis ends at the oldest deal), one shared same-age
  benchmark band: Exeter (Annex A, excluding our four deals) and peers for cumulative net loss; peers for net loss (3m avg),
  60+ DQ, extension rate and excess spread minus net loss (3m avg, zero line). Dashed line = median.
- Under each chart: each deal's percentile vs peers at the same age, with 6 months ago in brackets, and which direction is worse.
- Deal chips at the top highlight one deal across all charts (others grey). Combined charts may show 4 lines (one per portfolio deal).
- Source: collateral `14_peer_bands.py` → deal_metrics_by_age.csv, peer_bands_by_age.csv, peer_status.csv.

## Amendment 5 (user decision, 2026-12-06): Outlook rebuilt
- Outlook stays a separate page (estimates), visually continuous with Performance (reported). No question line, headline, takeaways or
  per-number E badges; one page note says every projection is an estimate and the base is an upper estimate (hindcast).
- Scenario switch (base / downside / severe). One chart per deal with an open position (calendar x): actual cumulative net loss,
  then dotted base / downside / severe paths from today, shaded next 6 months, held classes' break-evens as red dashed lines.
- Tables in the Overview convention: deals after 6 months; positions (cash last 6m actual vs next 6m, cash to end, payoff,
  break-even multiple, principal loss); what would change our view (primary rows). Multi-scenario cells read B/D/S in order.
- Tab headers: More signals, Assumptions (scenario rows), Model back-test. The cluttered break-even bar chart is replaced by the
  break-even column; other exhibits remain in Workpapers. The narrative headline lives on deck slide 5.

## Amendment 6 (user decision, 2026-12-06): deal and position pages fold into the three lenses
- Deal page = Overview / Performance / Outlook zoomed to one deal, plus source drill-down. Header: deal name and our positions as
  status chips. Tabs: Summary (key figures, capital structure boxes + table with CE at close / now, our positions, deal terms),
  Performance (the five benchmarked Performance charts with this deal highlighted, plus OC vs target, delinquency buckets,
  charge-offs vs recoveries), Outlook (loss paths vs held break-evens; OC minus target and residual cash, actual then
  base/downside/severe), Cash waterfall, Servicer report.
- Position page: key figures; cushion (deal loss paths vs this position's break-even) and monthly cash (actual then projected,
  assumed clean-up call marked) side by side; what would change our view; tabs Residual valuation (residuals) or Credit
  enhancement history (notes), and Cash since closing. Closed positions: repaid date, cash received, cumulative cash chart.
- Dropped: narrative headlines, big tiles, peer spaghetti chart, multi-panel OC charts, break-even bar charts, "Detail" folds,
  pool composition on the deal page (Performance > Pool mix covers it). All remain in Workpapers.

## Amendment 7 (user decision, 2026-12-06): one app, two dimensions (lens × scope); supersedes the page layout in amendment 6
- Top nav = lens: Overview / Performance / Outlook (+ Source, shown only at deal or position scope). A scope bar under the nav
  (Portfolio › deal ▾ › position ▾, with the position's status chip) sets the zoom; every lens respects it.
- URLs: /<lens>/deal/<deal>, /<lens>/position/<n> (Overview has no prefix). Clicking a deal or position anywhere keeps the
  current lens; switching lens keeps the scope. Old /deals/… and /positions/… links redirect to Overview at that scope.
- Deal scope: Overview = key figures, capital structure, our positions, terms; Performance = benchmarked charts with the deal
  highlighted + deal-only charts; Outlook = loss paths vs break-evens, OC gap, residual cash; Source = cash waterfall and
  servicer report. Position scope: Overview = facts, key figures, what would change our view; Performance = its cash and CE,
  then its deal's performance; Outlook = cushion, cash, residual valuation (residuals); Source = its deal's filings.

**Amendment 8 (user decision 2026-12-06):** the position Overview keeps the cushion and cumulative-cash charts (the Step 27 trial is now part of the spec).

**Amendment 9 (user decision 2026-12-06):** position calls display as warning (data: reduce candidate) / watch / stable (data: hold) / repaid (data: closed). Watch is a tinted amber chip so it never reads like warning. Data values and rules are unchanged; the deck uses the same labels.
