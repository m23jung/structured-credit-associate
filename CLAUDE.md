# Structured Credit Portfolio: Monthly Performance Review

Hypothetical portfolio of 7 Exeter Automobile Receivables Trust (EART, subprime auto ABS) positions. A monthly agent team
produces two deliverables:
- **Monitoring web app**, the central platform. Senior management and the PM use it to explore detail and drill down from
  portfolio → deal → position → servicer-report line.
- **Investment committee (IC) deck** with only the information needed to decide: ≤ 10 slides, target 6 + appendix.

Plus a half-page data and method note (appendix). Analyst memos are internal working papers. The source case brief is
`private/ASC Associate - Take-Home Case (Candidate Brief).docx` (git-ignored). It asks for three things: a monitoring dashboard, an explanation of the last 6 months of
collateral performance (trends, drivers, why the deals differ), and a 6-month outlook per position (and what would change the view).

## Non-negotiable rule: every number comes from a saved script

1. **Every figure** in a memo, draft or report (amounts, %, multiples, dates derived from data, counts, ranks)
   must be printed in an output file written by a **saved script** under `scripts/`.
2. **No figures computed in prose.** No mental math, no "roughly X", no differences, averages or ratios worked out
   while writing. If you need a number, add it to a script, rerun it, and cite the output.
3. **No throwaway computation.** `python -c`, REPL sessions and ad-hoc shell math don't count as sources. Exploring with
   them is fine; publishing a number from them is not.
4. **Cite every number** with a provenance tag after the sentence, or once per table:
   `[src: scripts/analysis/<role>/<script>.py → findings/<period>/<role>/tables/<file>.csv]`
5. Scripts must be **rerunnable and deterministic**: `.venv/bin/python scripts/analysis/<role>/<script>.py --period YYYY-MM`.
   They read only `data/processed/`, `data/static/` (and `data/external/` once it exists), plus other roles' saved tables, and they write only to
   `findings/<period>/<role>/tables/`. Each script prints the files it wrote.
6. Numbers quoted straight from a filing (e.g. a coupon, an OC target %) are allowed if they come from the
   processed data. Cite the processed file and column instead: `[src: data/processed/deal_terms.csv: oc_target_pct]`.
7. A number without a resolvable tag gets cut, no matter how good it is.
8. **Display-only layers.** The web app and the deck compute nothing new. The app backend may only filter, select, join and
   reshape. Any new metric goes into an analyst script first. Every number in the app shows its nature
   (Reported / Estimate / Proxy) by style (user decision 2026-12-05: no hover pop-up); sources are shown under each exhibit and in Workpapers.

## Ownership and folders

```
data/raw/            SEC filings as downloaded (never edit)              owner: lead
data/processed/      pipeline output (never edit by hand)                owner: lead
data/static/         hand inputs: positions.csv                          owner: lead
scripts/*.py, *.sh   data pipeline (download, parse, build, validate)    owner: lead
scripts/analysis/<role>/   analyst scripts, reused every month            owner: that analyst
scripts/deck/        deck build (saved tables → deck.html → deck.pdf)     owner: lead
findings/<period>/<role>/  memo.md + exhibits.json + tables/*.csv        owner: that analyst
app/backend, app/frontend  monitoring web app (FastAPI + React)          owner: dashboard
docs/dashboard_outline_v2.md  approved app spec (v2); dashboard_outline.md = deck spec  owner: lead (the user approves)
drafts/<period>/     shortlist.md, deck.md, data_note.md, review_vN.md          owner: lead / senior-mgmt (reviews)
drafts/<period>/deck/deck.pdf  final IC deck (scripts/deck/build_deck_pdf.py)  owner: lead
JOURNAL.md           project log; the lead appends one entry per monthly run
```
Roles: `collateral`, `cashflow`, `credit-risk` (analysts), `dashboard` (engineer), `senior-mgmt` (reviewer),
lead = the associate session.
**Never edit another role's files.** Ask the owner via message instead.

## Periods and time conventions
- **Period `YYYY-MM` = the month of the distribution date.** `2026-11` = distribution 2026-11-16, which reports **October 2026
  collections** (`collection_period_end`). Always state both in the memo: "Nov-26 distribution (Oct-26 collections)".
- **Last 6 months** = the 6 latest distribution dates ≤ period. **Prior 6 months** = the 6 before those.
  **YoY** = the same distribution month one year earlier.
- **Seasoning first.** Compare deals at the same `months_seasoned` (months since cutoff, same basis as Annex A)
  before comparing them in calendar time. Calendar views are for common shocks (macro, servicing changes) and seasonality.
- **Seasonality**: delinquencies typically improve with Feb–Apr tax refunds and worsen into Q4/January. Don't call a
  seasonal move a trend. Compare year over year or against the same months in prior deals.
- Annualized rates = monthly amount / beginning pool × 12.

## The portfolio (`data/static/positions.csv`)
| # | Deal | Class | Held | Notes |
|---|---|---|---|---|
| 1 | 2025-1 | A-3 | $50m face | Repaid in full Jul-2026 |
| 2 | 2025-1 | E | $20m face | Privately placed (144A); no CUSIP or public price |
| 3 | 2025-1 | Residual | 100% | Certificates = equity; receives cash after the OC target is met |
| 4 | 2024-5 | C | $40m face | |
| 5 | 2024-2 | B | $30m face | Repaid in full |
| 6 | 2024-1 | D | $25m face | |
| 7 | 2024-1 | Residual | 100% | |
Positions are assumed held since closing. The portfolio is hypothetical: in reality Exeter keeps a 5% vertical slice for risk retention.
Repaid positions are reported as closed (cash received), not padded.

## Data dictionary
Rebuild everything: `./scripts/run_pipeline.sh` (parse → build → validate; exits non-zero on any failed check).
Download (the user runs this, because SEC needs their contact details):
`SEC_USER_AGENT="Name email" python3 scripts/download_edgar.py --shelf`.
Full column-level reference: `docs/data_dictionary.md`.

**Units:** money in USD (not millions); **percentages stored as fractions** (0.1231 = 12.31%); ISO dates.
**Universe:** 25 EART deals with data (2022-1 … 2026-4): **4 portfolio deals + 21 peers**, 777 deal-months. Filter
to the portfolio with `positions.csv`. Annex A adds history for 31 prior deals (2018-1 … 2024-5).

| File | Grain | Key columns |
|---|---|---|
| `deal_monthly.csv` | deal × distribution_date | pool_beg/end, pool_factor; principal_collections, gross_chargeoffs, net_liquidation_proceeds, net_losses, cum_net_losses, **cnl_ratio**, cum_recovery_rate; annualized_net_loss_rate, annualized_gross_co_rate; dq_31_60, dq_61_90, **dq_91_plus** (use across deals), dq_31_plus_pct, **dq_60_plus_pct**, dq_31_60_pct, dq_61_90_pct, dq_91_plus_pct (all ÷ pool_end); extended, **extension_rate**; oc_amount, oc_pct, oc_target, oc_target_pct_spec; reserve_end, reserve_draw; available_funds, servicing_fee, note_interest, principal_payment, **residual_cash**, class_n_cash, residual_plus_class_n_cash; **excess_spread_annualized** (approx.); wa_apr, wa_remaining_term, num_loans; months_seasoned, collection_period_end; source |
| `class_monthly.csv` | deal × date × class (A-1…E, N) | original/beg/end balance, note_factor, principal_paid, coupon, interest_paid, interest_carryover, **credit_enhancement** = (pool + reserve − this class and all senior) / pool. Excludes excess spread; blank for Class N |
| `position_monthly.csv` | position × date | share_of_class, face_held, beg/end_balance_held, principal_received, interest_received, residual_cash_received, total_cash_received, cum_cash_received, note_factor, coupon, credit_enhancement |
| `deal_terms.csv` | deal | cutoff/first distribution date, original pool, initial_oc_pct, **oc_target_pct** (of current pool), oc_floor_pct_of_cutoff_pool (1.5%), reserve, **clean_up_call_pct** (5%), servicing_fee_pct (3%), WA APR/term/scores at cutoff, has_class_n |
| `deal_classes.csv` | deal × class | initial_balance, coupon, accrual, final_scheduled_date, price_to_public, cusip, offered (E and N are private) |
| `pool_strats.csv` | deal × dimension × bucket × column | composition at cutoff: FICO/credit bureau score, proprietary score, APR, LTV, state, make, term, model year, new/used |
| `static_pool.csv` | prospectus × metric × securitization × months_seasoned | Annex A curves: `cnl`, `cumulative_gross_loss`, `pool_factor`, `abs_speed`; filter `is_latest` |
| `ratings_at_issuance.csv` | deal × class × agency | initial Moody's/Fitch ratings from the ratings FWP (4 portfolio deals; A-1…D only, E/N unrated publicly). Initial only, no later rating actions |
| `static_pool_deals.csv` | securitization | prior deals' cutoff characteristics. The FICO column name differs between older and newer prospectuses |
| `servicer_long.csv`, `prospectus_tables_long.csv` | every value/cell | lossless; join on section + label, **not line_id** (line ids shift between template versions) |
Raw FWPs (`data/raw/EART_<deal>/*_FWP_*`) hold **initial ratings and new-issue pricing**. They are downloaded for the 4 portfolio
deals only. Ratings are parsed into `ratings_at_issuance.csv` (`scripts/parse_ratings.py`); pricing is not parsed.

**Gotchas**
- `interest_and_fees` is reported **negative** ("Less …").
- `excess_spread_annualized` ignores small trustee fees.
- Hard CE excludes excess spread.
- **Class N (2026-1 onward)** is paid from excess cash *before* the certificates and sits outside the OC test. Compare residual economics
  across deals with `residual_plus_class_n_cash`, not `residual_cash`.
- **Extensions** bring accounts current, which hides delinquency. Always read DQ and extension_rate together.
- OC target = max(oc_target_pct × current pool, 1.5% × cutoff pool). While OC is below target, residual cash = 0.
- Charge-off rule: >10% of a payment 120+ days past due, or the car repossessed and sold or held >60 days, or deemed uncollectible.
- Clean-up call: the servicer may call when the pool is ≤ 5% of the cutoff pool. Whether it will is an assumption; label it.
- Principal pays **sequentially** (A-1 → A-2 → A-3 → B → … → E). Every class receives interest monthly.
- The delinquency trigger (`dq_trigger`) only starts an asset-representations review. It does not redirect cash.

**External data (approved 2026-12-05):** `scripts/download_external.py` (lead) writes public FRED series to `data/external/`:
`CUSR0000SETA02.csv` (CPI used cars and trucks, SA index; drives recoveries) and `UNRATE.csv` (unemployment rate, SA, %;
drives defaults), columns `date, value` (monthly, first of month), plus `manifest.csv`. Analysts may read these; they must not
fetch web data themselves. Anything else external must be added the same way and recorded here and in JOURNAL.md.
Macro links are correlations across few deals: label them proxy and don't call them causes.

## Visual gate
The web app and deck charts are built **only once the spec (`docs/dashboard_outline_v2.md` for the app, `docs/dashboard_outline.md` for the deck) says APPROVED** (the user decides). Until
then, the team produces tables, `exhibits.json` and text only.

## Analyst → app/deck contract: `findings/<period>/<role>/exhibits.json`
```json
[{"id": "cnl_vs_history", "title": "CNL vs Exeter history at same seasoning",
  "table": "tables/cnl_vs_history.csv", "script": "scripts/analysis/collateral/02_benchmark.py",
  "nature": "reported | estimate | proxy", "scope": "portfolio | deal:2024-1 | position:6",
  "chart": "line x=months_seasoned y=cnl series=deal band=p10,p90", "deck": false,
  "takeaway": "one sentence, no numbers that aren't in the table"}]
```
Optional `"column_nature": {"cpr_proxy": "proxy", ...}` overrides `nature` for individual columns of a mixed table (a `nature` column in the table overrides it per row); the app
honours it in hovers and styling. Optional `"format": {"col": "pct|usd|mult|int|num"}` sets display format per column. The app renders every exhibit on the page matching its `scope`. `"deck": true` marks a candidate for the IC deck
(1–2 per analyst at most).
**Page placement (v2):** optional `"section": "monitor|explain|outlook|deal|position|workpaper"`, `"finding": N` (Explain order),
`"priority": 1|2|3` (1 = main exhibit, 2 = supporting, 3 = Detail), `"headline": true` (this takeaway is the page headline), `"step": 1|2|3` (Outlook only: collateral → deal → position), `"chain": "Delinquency|Charge-off|Recovery|Excess spread|OC|Residual"` (Explain only: the loss-chain step a finding covers).
An exhibit with no `section` appears only in Workpapers, plus its scope's Detail section.

## Reporting rules
**Both deliverables**
- **Label every number's nature**: *reported* (filings), *estimate* (model/projection, with its assumptions stated),
  or *proxy*. Never present an estimate as a fact.
- Formats: $m with 1 decimal ($24.6m); rates with 1 decimal (9.3%); multiples with 1 decimal (2.4x); always state the
  period and collection month. Use "annualized" and "cumulative" explicitly.
- Compare against a benchmark (Annex A history and same-age peers, or the prior period). A level without context
  isn't a finding.
- Write plainly: define a term the first time it appears (CE, OC, CNL, excess spread).

**IC deck** (PDF, user decision 2026-12-06: `scripts/deck/build_deck_pdf.py --period` reads saved tables only → `drafts/<period>/deck/deck.pdf` + `deck_provenance.csv` logging every displayed number; the old deck.md → build_deck.py → deck.pptx path is superseded)
- **≤ 10 slides excluding the appendix; target 6:** (1) bottom line, i.e. 3–5 decisions (position · action · reason);
  (2) portfolio snapshot; (3) collateral, last 6 months; (4) why the deals differ; (5) outlook by position, base and downside;
  (6) watchlist and what would change our view. Appendix: data and method note (half page), model back-test and
  assumptions, definitions.
- Each core slide: a headline that states the conclusion, one exhibit, ≤ 3 bullets, ≤ ~60 words.
- **Every slide must change or support a decision on a named position.** Detail belongs in the app.

**Web app**: built to the approved spec in `docs/dashboard_outline_v2.md`. Every number's nature is styled (estimate italic + E, proxy P);
no hover pop-ups; sources sit under exhibits and in Workpapers; the period selector drives every page; the app and the deck must agree.

## Team workflow (monthly; kickoff: `/monthly-review YYYY-MM`)
1. Lead: confirm the data is current, run the pipeline (must pass), create the period folders, start the team, assign tasks.
2. Analysts work in parallel, message each other for dependencies, and write tables, `exhibits.json` and `memo.md`.
   Dashboard refreshes the app for the new period (if the spec is approved) and renders exhibits as they land.
3. Lead drafts `drafts/<period>/shortlist.md` (candidate decision points). Senior-mgmt challenges it.
4. Lead writes `deck.md` and the data note. Dashboard renders the deck charts and app screenshots. Senior-mgmt reviews the deck and the app
   (`review_vN.md`) and challenges analysts and dashboard directly. They fix it; the lead revises until both are APPROVED.
5. Lead builds `deck/deck.pdf`, checks every provenance tag resolves, and appends a JOURNAL.md entry.
