# Monitoring Platform & IC Deck: Outline for Approval

**Status: APPROVED (2026-12-05). App sections SUPERSEDED by `docs/dashboard_outline_v2.md` (APPROVED 2026-12-05); the deck section here still applies, with v2's "Deck alignment".** Originally: all 7 app pages, the 6-slide deck + appendix (.pptx) and the proposed tech stack are approved as written.

Two outputs, two audiences, the same numbers:
| | Web app (central monitoring platform) | IC presentation |
|---|---|---|
| Reader | Senior management, PM, analysts | Investment committee |
| Purpose | Explore everything, drill down from portfolio → deal → security → servicer-report line | Only what is needed to decide |
| Size | Unlimited depth | ≤ 10 slides, target 6 + appendix |
| Numbers | Read from `data/processed/` and `findings/<period>/` | Same exhibit tables, rendered by the same chart code |

## How it is layered
```
L1 DATA        data/raw → scripts/ pipeline → data/processed (validated)          lead
L2 ANALYTICS   scripts/analysis/<role>/ → findings/<period>/<role>/tables + exhibits.json + memo.md
                                                                                  3 analysts
L3 PLATFORM    app/backend (FastAPI, read-only API over L1+L2) → app/frontend (React)
                                                                                  dashboard engineer
L4 DECISION    deck (≤10 slides) + half-page data note, built from L2 exhibits    lead (+ engineer renders charts)
REVIEW         senior-mgmt: deck (budget, decisions) and app (screenshots: clarity, accuracy)
```
**Display-only rule:** the app and the deck compute nothing new. The backend may only filter, select, join and reshape.
Any new metric goes into an analyst script first. Every number in the UI has a hover with its **nature**
(Reported / Estimate / Proxy) and its **source** (file + column, or findings table + script, plus a link to the SEC filing where one applies).
Estimates are visually distinct: italic, with an "E" badge.

## Global layout (every page)
```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ EART Portfolio Monitor   Period [Nov-26 ▾] = Nov-26 distribution · Oct-26 collections │
│                                         Data: ✓ validated (pipeline run time)  [?]   │
├──────────────────────────────────────────────────────────────────────────────────────┤
│ Overview │ Collateral │ Deals ▾ │ Positions ▾ │ Outlook │ Exeter Shelf │ Data & Sources │
└──────────────────────────────────────────────────────────────────────────────────────┘
```
- The period selector changes every page (history up to the chosen period; findings for that period if they exist,
  otherwise "analysis pending").
- Breadcrumbs on drill-down pages: Overview › Deal 2024-1 › Class D.
- Every table can be sorted and downloaded as CSV.

---

## Page 1: Overview `/`. Question: is anything wrong, and where?
```
┌ KPI strip ───────────────────────────────────────────────────────────────────────────┐
│ Balance held (notes) │ Open / closed positions │ Cash this period │ Cash since close │
│ Watchlist count      │ Validation status                                             │
└──────────────────────────────────────────────────────────────────────────────────────┘
┌ Positions (7 rows; click a row → Position page) ─────────────────────────────────────┐
│ # │ Security │ Status │ Face │ Current bal │ Factor │ Coupon │ Hard CE now (Δ 6m) │     │
│   │ Coverage multiple (E) │ Cash period │ Cash last 6m │ Watch flag                 │
└──────────────────────────────────────────────────────────────────────────────────────┘
┌ Collateral snapshot (4 deals × metrics; click → Deal page) ─┐ ┌ Alerts ─────────────┐
│ Months seasoned │ Pool factor │ CNL │ CNL percentile vs      │ │ thresholds breached │
│ history at same age │ Ann. net loss (period, L6M) │ 60+ DQ │ │ or close (from the  │
│ Extension rate │ OC vs target │ Residual cash period        │ │ credit-risk          │
│ arrows = direction vs prior 6m (from analyst table)         │ │ watchlist)          │
└──────────────────────────────────────────────────────────────┘ └─────────────────────┘
┌ What changed this period (top month-over-month moves from collateral + credit-risk tables) ┐
└──────────────────────────────────────────────────────────────────────────────────────┘
```
Sources: `position_monthly`, `class_monthly`, `deal_monthly`; coverage, watchlist and percentiles come from the findings tables.

## Page 2: Collateral `/collateral`. Question: how are the pools doing vs history and peers, and why?
- **Controls:** metric [CNL · annualized net loss · gross charge-off rate · 31+ / 60+ DQ · extension rate ·
  cumulative recovery rate · pool factor · excess spread · ABS prepay speed]; x-axis [months seasoned | calendar];
  overlays [peer deals ☐ · Exeter history band (Annex A median, p10–p90) ☐]; date window.
- **Main chart:** one line per portfolio deal (+ optional peers and history band).
- **DQ vs extensions:** per deal, stacked bars 31–60 / 61–90 / 91+ with the extension-rate line (the masking check).
- **Losses vs excess spread:** annualized net loss vs excess spread per deal (when losses exceed excess spread, OC
  and residual cash come under pressure).
- **Last 6 vs prior 6 vs YoY table** per deal (collateral analyst table).
- **Pool mix at cutoff**, side by side: score buckets, APR, LTV, term, new/used, top states.
- **Analyst findings panel:** the collateral memo's key findings, with links to their tables.

## Page 3: Deal detail `/deals/:deal`. Tabs
1. **Summary:** closing/cutoff dates, original pool, months seasoned, pool factor, OC target rule, reserve,
   clean-up call threshold and projected call date (E), Class N flag; our positions in this deal.
2. **Capital structure:**
```
   original                    current
   ┌──────┐                    ┌──────┐
   │ A-1  │                    │      │  ← paid off
   │ A-2  │                    │  B   │  ◄ our position highlighted
   │ A-3  │                    │  C   │
   │  B   │                    │  D   │
   │  C   │                    │  E   │
   │  D   │                    │  OC  │
   │  E   │                    │ Res. │
   │ OC   │                    └──────┘
   └──────┘
```
   Table: class │ rating at issue │ coupon │ original │ current │ factor │ hard CE at close / now │ final date │ our holding.
3. **Performance (time series):**
   - pool roll-forward (principal collections, charge-offs, repurchases);
   - net losses and recoveries;
   - DQ buckets;
   - extensions;
   - OC vs target;
   - reserve;
   - residual cash;
   - excess spread vs net loss.
4. **Monthly cash waterfall:** pick a month → sources (collections, liquidation proceeds, repurchases, investment
   earnings) → uses (fees, interest by class, principal by class, reserve deposit, Class N, residual). Shown as a waterfall bar + table.
5. **Servicer report viewer:** pick a month → every line of the filing (section, line, label, value) from
   `servicer_long`, with a link to the original SEC exhibit.
6. **Pool composition at cutoff** (all strat tables).
7. **vs peers:** this deal's rank among EART deals at the same months seasoned, per metric.

## Page 4: Position detail `/positions/:id`. Question: what do I own, what has it paid, how safe is it?
```
┌ Header ──────────────────────────────────────────────────────────────────────────────┐
│ EART 2024-1 Class D │ CUSIP │ Rating at issue (Moody's / Fitch) │ Coupon │ Status    │
│ Face │ Share of class │ Current balance │ Factor │ Watch flag + reason                 │
└──────────────────────────────────────────────────────────────────────────────────────┘
┌ Cash received (monthly bars: principal / interest; residual: residual cash) + cumulative line ┐
┌ Protection: hard CE history (closing → now) │ deal OC vs target │ coverage multiple (E) │
│ break-even CNL (E) vs base projected lifetime CNL (E): gauge                         │
┌ Outlook (E): base / downside / severe → cash next 6m, WAL, payoff date, principal loss, │
│ residual: remaining projected cash; projected balance path chart                    │
┌ What would change our view: metric │ threshold │ current value │ status (ok / near / breached) ┐
┌ Analyst notes for this position (from memos)                                          ┐
```
Repaid positions show a closed summary: payoff date, total principal and interest received.

## Page 5: Outlook `/outlook`. Question: what do we expect, and how bad can it get?
- Scenario selector [base · downside · severe].
- Projected CNL path per deal vs the **break-even lines of each held class**.
- Position outcome matrix (positions × scenarios: principal loss, residual remaining cash, payoff date).
- Assumptions table and model back-test errors (from the cashflow analyst).

## Page 6: Exeter Shelf `/shelf`. Question: is it our deals, or the whole platform?
- All 25 EART deals: months seasoned, CNL, CNL percentile vs history at the same age, 60+ DQ, extension rate, OC status,
  residual + Class N cash.
- Vintage curves grouped by issuance year.
- Structure timeline: OC targets by deal, Class N from 2026-1.

## Page 7: Data & Sources `/data`. Question: can I trust it?
- Pipeline validation results (each check, pass/fail, run time).
- Data freshness per deal (latest distribution, filing date).
- File catalogue (rows, description), glossary of terms, known data notes.
- Findings index per period (rendered memos), SEC filing links (manifest).

**Non-goals:** no editing, no login (runs locally), no live market data, no metrics computed in the browser.

## Tech (proposed)
- **Backend:** Python FastAPI in the existing `.venv`, reusing pandas. Loads the CSVs at startup, with a reload
  endpoint for after the pipeline reruns.
  - `/api/meta` (periods, deals, positions, validation);
  - `/api/portfolio?period=`;
  - `/api/deals/{deal}` (summary, structure, timeseries, waterfall?period=, servicer-report?period=, strats, peers);
  - `/api/positions/{id}`;
  - `/api/collateral?metric=&axis=&overlays=`;
  - `/api/outlook?scenario=`;
  - `/api/shelf`;
  - `/api/findings/{period}` (exhibits + memos);
  - `/api/provenance`.
- **Frontend:** React + TypeScript + Vite, Recharts for charts, react-router. Plain CSS with one shared palette
  (the same palette is used for the deck charts).
- **Run:** one command, `app/run.sh`, starts both. Open `http://localhost:5173`.
- **Tests:**
  - an API smoke test;
  - a **number reconciliation test**: sampled values shown by the API equal the source CSVs;
  - Playwright screenshots of every page saved to `drafts/<period>/app_screens/` for the senior-mgmt review.

## Analyst → platform contract
Each analyst writes `findings/<period>/<role>/exhibits.json`. The app and deck render these generically:
```json
[{"id": "cnl_vs_history", "title": "CNL vs Exeter history at same seasoning",
  "table": "tables/cnl_vs_history.csv", "script": "scripts/analysis/collateral/02_benchmark.py",
  "nature": "reported", "scope": "portfolio | deal:2024-1 | position:6",
  "chart": "line x=months_seasoned y=cnl series=deal band=p10,p90", "deck": false,
  "takeaway": "one sentence, no new numbers"}]
```

---

## IC presentation (≤ 10 slides; target 6 + appendix)
| # | Slide | Content | Source |
|---|---|---|---|
| 1 | **Bottom line** | 3–5 decisions: position · action (hold / watch / reduce / no action) · one-line reason | all memos |
| 2 | **Portfolio snapshot** | 7-row position table: status, balance, hard CE, coverage (E), cash last 6m | credit-risk |
| 3 | **Collateral, last 6 months** | One chart (CNL vs history band, seasoning-aligned) + 3 driver bullets | collateral |
| 4 | **Why the deals differ** | Driver table by deal (pool mix, seasoning, recoveries, extensions) + 2 bullets | collateral |
| 5 | **Outlook by position** | Base / downside table: cash, loss, break-even multiple; key assumption stated | cashflow |
| 6 | **Watchlist & what would change our view** | Thresholds table: metric, trigger level, current value | credit-risk |
| A1 | Data sources & method | Half-page data note (brief deliverable 3) | lead |
| A2 | Model back-test & assumptions | Waterfall back-test errors, assumptions table | cashflow |
| A3 | Definitions | CE, OC, CNL, excess spread, extensions, Class N | lead |

- Each core slide: one headline sentence that states the conclusion, one exhibit, ≤ 3 bullets, ≤ ~60 words of text.
- Format: **PowerPoint (.pptx) built by a script** (`scripts/deck/build_deck.py`) from `drafts/<period>/deck.md`
  (the lead's text, with provenance tags) + exhibit tables + charts rendered from the same exhibits. Every number on a
  slide traces to a saved table.

## Decisions for you
1. Approve, cut or reorder the 7 app pages (Outlook and Exeter Shelf are the most cuttable).
2. Deck: 6 core slides + appendix OK? Format .pptx OK?
3. Tech stack: FastAPI + React/Vite + Recharts OK?
