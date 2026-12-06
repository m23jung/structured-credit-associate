# Project Journal: ASC Associate Take-Home Case

How it works: one entry per step, with what we did, why, what I learned, and open questions.

---

## Step 1: Read the brief and build background knowledge (2026-12-04)

**What we did**
- Read the case brief (`ASC Associate - Take-Home Case (Candidate Brief).docx`).
- Before touching data, spent time learning the basics, starting from zero credit background.

**The brief in one paragraph**
I hold 7 hypothetical positions in Exeter Automobile Receivables Trust (EART) deals: 2025-1 (A-3, E, residual), 2024-5 C, 2024-2 B, 2024-1 (D, residual). I need to deliver (1) a month-by-month dashboard of collateral and positions, (2) an explanation of the last 6 months of collateral performance, including why the deals differ, and (3) a 6-month outlook per position, plus what would change my view. Data comes from SEC EDGAR only. Deliverables: the dashboard with its code, 10 slides or fewer plus an appendix, and a half-page note on data and AI use. I have 48 hours.

**Questions I asked**
1. What is a securitization position?
2. What is an auto receivables trust? What do the classes mean? What is a certificate? What does "100% residual" mean?
3. Does "face held" just mean the notional amount?
4. What does a performance review of assets consist of?

**Key learnings (short version)**
- Securitization: a lender (Exeter, a subprime auto lender) pools thousands of car loans into a legally separate trust. The trust sells bonds backed by the borrowers' payments. A "position" is the piece of that structure I own.
- Classes (tranches) are ranked by seniority. A gets paid first and absorbs losses last. E gets paid last among the notes. The residual/certificates are the equity: they collect whatever is left and take the first loss.
- Credit enhancement is the protection that keeps bondholders whole: excess spread, overcollateralization (OC), a reserve account, and subordination.
- Face held is the original principal (par) I hold. Current balance = face × factor. It is real principal that gets repaid, unlike a swap notional. The residual has no face, so it is quoted as a percentage.
- Performance review = collateral metrics (delinquencies, charge-offs, recoveries, net loss, prepayments, excess spread) + structure metrics (credit enhancement, OC vs target, triggers) + position metrics (cash received, balance, loss coverage, residual cash flow), compared across deals by seasoning.
- Compare deals by **months since issuance**, not by calendar month. Remember seasonality (tax refunds Feb–Apr, weaker Q4).
- Data on EDGAR: 424B prospectus (deal terms), monthly 10-D with the servicer report (EX-99.1), ABS-EE with loan-level data (EX-102).

**Open questions / to verify**
- Exact capital structure, CE levels, OC targets, and triggers for each deal (from the 424B prospectus).
- Is Class E publicly registered or 144A-only? How much do the filings say about it?
- How close is 2024-1 to its 10% clean-up call?
- Which distribution dates make up the "last 6 months"?

**Next step**
Find each trust on EDGAR and list the available filings.

---

## Step 2: Decide report structure and data approach (2026-12-05)

**Questions I asked**
1. Should the report be per security, per portfolio, or both? How is it usually done?
2. Are EDGAR filings standardized or specific to each trust? What data should we expect, and how should we process it?
3. Do we need to read every file, or only specific parts?

**Decisions / learnings**
- **Both, in three layers**: portfolio, then deal, then position. Collateral is analyzed per **deal** (4 deals). Positions are analyzed per **security** (7 positions). 2025-1 has 3 positions and 2024-1 has 2, and they share the same collateral.
- Don't average collateral across deals into one portfolio number, because the deals are at different ages. Show them side by side, aligned by months since issuance.
- Portfolio-level view = exposure, cash received, risk ranked by seniority, a watchlist, and a note on concentration: 100% single issuer (Exeter), single asset class (subprime auto).
- **How standardized EDGAR filings are:**
  - ABS-EE (EX-102): loan-level XML on a standard SEC schema, the same across issuers. Very large.
  - 10-D servicer report (EX-99.1): Exeter's own format, but the same template across Exeter deals, so one parser should cover all 4 (to verify).
  - 424B prospectus: long prose. Extract a few deal terms by hand, with page references.
- **Pipeline**: download the 10-D EX-99.1 files, parse them into one tidy table, run reconciliation checks, add derived metrics, export to CSV, and feed the dashboard. Keep the raw files as an audit trail.
- **What to read**: the 424B once per deal (specific sections only), every monthly servicer report but parsed automatically, and one servicer report read fully by hand first. Skip 10-K, ABS-15G and most 8-Ks.

**Next step**
Find the 4 trusts on EDGAR, then open one 10-D servicer report and one 424B by hand.

---

## Step 3: Download the raw EDGAR data (2026-12-05)

**What we did**
- SEC EDGAR blocks anonymous automated requests (HTTP 403, "Undeclared Automated Tool"). It requires a name and email in the User-Agent header.
- Wrote `scripts/download_edgar.py` (Python standard library only). It:
  1. Looks up each trust's CIK in SEC `cik-lookup-data.txt`.
  2. Pulls each trust's filing list from `data.sec.gov/submissions`.
  3. Downloads every document in every filing to `data/raw/EART_<deal>/<date>_<form>_<accession>/`.
  4. Writes `data/raw/manifest.csv`, which maps every local file back to its SEC URL (the audit trail).
- ABS-EE loan-level XML is skipped by default because it is several GB. Opt in with `--abs-ee` if we need it.
- I ran the script myself, with my email set in the `SEC_USER_AGENT` environment variable.

**Why**
Keep the raw files plus a manifest, so every number can be traced back to a specific SEC filing.

**Result**
- 523 files, 133 MB. CIKs: 2024-1 = 2005087, 2024-2 = 2013062, 2024-5 = 2035303, 2025-1 = 2049379.
- Each trust has a 424B5 (final prospectus), a 424H (preliminary prospectus), FWPs (pricing term sheets), 8-Ks (closing documents), 10-Ks (annual reports), and **monthly 10-Ds**.
- Each 10-D contains the cover form plus `exhibit991.htm`, the **Monthly Servicer's Certificate**. It is HTML with numbered lines ({1}, {2}, ...) in 11 sections (I–XI). That structure looks easy to parse.
- **Data timing:** the latest 10-D (filed 2026-12-01) covers the **Oct 2026 collection period**, distribution date 11/16/2026. So "last 6 months" ≈ the May–Oct 2026 collection periods.
- The prospectus has **Annex A, Static Pool Information**: Exeter's loss history on earlier deals. That is the benchmark for comparisons.

**First findings**
- **2025-1 Class A-3 is fully paid off.** A-1, A-2 and A-3 all have a $0 balance, and only B through E remain. Position 1 ($50m) has been fully repaid, so it now has no exposure.
- 2025-1 at issuance: pool $1,449m and notes $1,356m, so initial OC ≈ 6.45%. Class E ($163m, 7.48% coupon) appears in the servicer report.
- 2025-1 in Oct 2026: 22 months seasoned, pool factor 52.7%.
- 2024-2 has two 10-Ds filed on 2026-03-03. One may be an amendment or duplicate; check this.

---

## Step 4: Parse the servicer reports into standardized tables (2026-12-05)

**How the data is stored: three layers, all CSV**

| Layer | Location | What it is |
|---|---|---|
| Raw (never edited) | `data/raw/` + `manifest.csv` | SEC files exactly as downloaded |
| Long (lossless) | `data/processed/servicer_long.csv` | Every value from every report: one row per deal × month × line × column (29,304 values). Each row keeps its `{n}` line id and source file. |
| Analysis | `data/processed/deal_monthly.csv`, `class_monthly.csv` | Named metrics. The dashboard reads these. |

- Why CSV rather than a database: the data is small (113 deal-months), CSV opens in Excel, pandas and Power BI, and it is easy to inspect.
- Why keep a long layer: it keeps every number, even ones we don't use yet, so a template change doesn't lose data. The analysis layer is just a selection from it.
- Scripts: `scripts/parse_servicer.py` (raw → long) and `scripts/build_tables.py` (long → analysis, plus checks).

**Data-quality findings**
- The template is consistent: the same labels appear in all 113 reports for all 4 deals.
- **Line ids are not stable.** A reserve-account line was added in Aug 2026, which shifts every later {n} by one. So metrics are mapped by **label**, not line number.
- 2024-2 has 2 byte-identical 10-Ds for the 2026-02-17 distribution. One is kept.
- Some early reports have 3 unlabeled helper columns in Section III. They are kept as `unlabeled_*`.
- I caught and fixed a sign error: the report shows interest as a negative ("Less amounts allocable to interest").

**Reconciliation checks (all pass, every deal-month)**
pool roll-forward; month-to-month balance continuity; no missing months; net loss = charge-offs − net recoveries; cumulative net loss rolls forward; CNL ratio = cumulative net loss / original pool; class balances sum to the note total; OC = pool − notes; delinquency buckets sum to the total.

**First findings (Oct 2026 collection period)**

| | 2024-1 | 2024-2 | 2024-5 | 2025-1 |
|---|---|---|---|---|
| Months seasoned | 34 | 31 | 26 | 22 |
| Pool factor | 34% | 36% | 46% | 53% |
| CNL | 19.5% | 17.4% | 11.6% | 9.3% |
| Annualized net loss (month) | 19.8% | 19.0% | 14.9% | 12.0% |
| 60+ day delinquency | 10.2% | 10.0% | 8.4% | 7.6% |
| OC actual vs target | 12.45% vs 12.65% | 17.55% vs 17.55% | 11.85% vs 11.85% | 12.0% vs 12.0% |
| Cash to residual (month) | **$0** | $0.5m | $1.2m | $3.4m |
| Excess spread (approx., annualized) | 12.6% | 12.7% | 12.6% | 12.1% |

- **Positions 1 (2025-1 A-3) and 5 (2024-2 B) are fully repaid.** Their balances are zero.
- **2024-1 residual (position 7) received $0 this month.** OC is below target, so all excess cash goes to paying down notes.
- 2024-2's OC target is 17.55%, versus about 12% for the others. Find out why in the prospectus (a trigger step-up, or the original design?).
- Monthly loss rates are running above excess spread in the older deals (about 19–20% vs about 12.6%). That is why OC is under pressure.
- Caveat: excess spread is approximated as interest − servicing fee − note interest. Small trustee fees are ignored.

**Next step**
Enter the static deal terms from the 424B5s (capital structure, OC target rules, triggers, rating-agency base-case CNL), add the position table (face held → current balance, cash received), and compare deals by seasoning.

---

## Step 5: Environment, deal documents, positions, reproducible pipeline (2026-12-05)

**Instruction to myself:** build a clean, reproducible data pipeline first. No analytics or conclusions yet.

**What we did**
- **Environment**: `.venv/` (Python 3.14) with pandas, openpyxl and lxml, pinned in `requirements.txt`.
- **One command rebuilds everything**: `./scripts/run_pipeline.sh` (parse servicer reports → build tables + checks → parse prospectuses).
- **Prospectus parser** (`scripts/parse_prospectus.py`). It tags every table with the heading above it, then extracts:
  - `deal_terms.csv`: OC target and floor, initial OC, reserve, clean-up call, servicing fee, pool averages at cutoff.
  - `deal_classes.csv`: class sizes, coupons, final dates, prices, CUSIPs.
  - `pool_strats.csv`: pool composition by FICO, APR, LTV, state, make, term, etc.
  - `static_pool.csv` + `static_pool_deals.csv`: **Annex A** loss curves, pool factors and prepayment speeds for 31 earlier Exeter deals (2018-1 → 2024-5).
- **Positions**: `data/static/positions.csv` (from the brief) → `position_monthly.csv` (balance held, principal, interest, residual cash, credit enhancement). Assumes each position was held since closing.
- **Data dictionary**: `docs/data_dictionary.md`.
- **Peer data option**: `download_edgar.py --shelf` downloads the 10-Ds and 424B5s of every Exeter deal from 2022 on, so we can benchmark against other deals over the same calendar months. The Annex A data stops at Nov 2024.

**Validation (all pass)**
- Prospectus vs servicer reports: original pool balance, all 28 class sizes and coupons match exactly.
- Annex A early-life CNL and pool factor for 2024-1/2/5 match our 10-D data **exactly** at the same `months_seasoned`. Two independent sources agree, and the seasoning basis is confirmed to be the same.
- All 4 prospectuses agree exactly where their Annex A data overlaps.
- Every pool composition distribution sums to 100%.
- New checks: each class's balance rolls forward; no interest shortfalls (carryover = 0 everywhere).

**Issues found and fixed**
- In the 2024 prospectuses, `$` and `%` sit in separate table cells, which shifted columns. They are now merged.
- CUSIPs are plain text in 2024 filings and a table in 2025 ones. They are now read from the text.
- The 2025-1 prospectus wraps a number in a `<font>` tag after the `$`. Whitespace is now normalized.

**Answered open questions**
- 2024-2's 17.55% OC target was **set at issuance** in the prospectus. It was not caused by a trigger.
- The clean-up call is at **5%** of the cutoff pool (not 10%).
- Class E is **privately placed** (144A): no CUSIP or price in the prospectus, but it is fully visible in the servicer reports.
- Real-world risk retention is a 5% vertical slice held by Exeter, so "100% of residual" is hypothetical.

**Next step**
Run `--shelf` to get peer deals, then extend the parsers to handle any older template variations.

---

## Step 6: Peer data set and template robustness (2026-12-05)

**What we did**
- Started `download_edgar.py --shelf`: monthly reports and prospectuses for every Exeter (EART) deal from 2022 on. The lookup found 33 deals, 2022-1 → 2026-5 (my 4 + 29 peers). Why: Annex A benchmarks stop at Nov 2024, while the peers' 10-Ds cover the **same calendar months** as my deals, including newer vintages.
- The SEC returned transient 502/504 errors twice and stopped the download. The downloader is now hardened:
  - retries with backoff on 5xx and network errors;
  - logs a failed file and continues with the other deals, then lists failures at the end;
  - writes each file atomically, so a crash never leaves a truncated file;
  - marks each filing complete (`_index.json`), so reruns only fetch what is missing.
- Ran the pipeline on the 12 deals downloaded so far, to find older template variations early:
  - early 2022-1/2022-2 reports use one "over 90 days" bucket → added `dq_91_plus`, which works for both templates;
  - two 2022-1 reports print line {59} (reserve deposit) with a **blank** value → the parser keeps blank lines, and the metric reads as missing;
  - older prospectus wording varies → regexes generalized;
  - a stray "Class A" text row was picked up as a class → filtered out;
  - another byte-identical duplicate 10-D (2023-1).
- New `scripts/validate.py`, the last step of `run_pipeline.sh`. It runs the cross-source checks automatically.

**Result (12 deals, 475 deal-months)**
All reconciliation checks and cross-source validations pass. Annex A CNL and pool factor match our 10-D data at 218 points across 10 deals.

**Next step**
Finish the `--shelf` download (rerun the same command; it resumes), then rerun `./scripts/run_pipeline.sh`.

---

## Step 7: Reading the servicer report, Q&A (2026-12-05)

I read the 2025-1 Oct 2026 servicer report and asked about specific sections. Answers are from the 424B5 definitions.

- **Section I, lines {5}–{7}**: three ways the pool shrinks *without* cash principal being collected:
  - {5} Liquidated Receivables = charged-off loans. Definition: >10% of a payment is 120+ days unpaid and the car has not been repossessed; OR the car was repossessed and sold or held >60 days (up to 90); OR the servicer deems the loan uncollectible. Includes bankruptcy cram-downs.
  - {6} Purchased Receivables = loans Exeter buys back at principal + accrued interest (a breached rep, or a modification outside the rules). No loss; it works like a prepayment.
  - {7} other adjustments (zero).
- **Section II**: principal is **strictly sequential**. 2025-1: A-1 paid off May 2025, A-2 Feb 2026, A-3 **Jul 2026**, then B started receiving principal. **Interest** is paid to every class every month, in order of seniority.
  - Allocations 1–5 = "parity" payments, only needed if notes exceed the pool (zero now).
  - "Regular Allocation" = the OC build/maintain payment.
- **Section I vs IV**: I = the *asset* balance roll-forward (principal only, including non-cash write-offs). IV = the *cash* account: all money in (Available Funds) and where it went (the waterfall). Oct 2026: $34.04m in = fees $2.74m + note interest $3.32m + note principal $24.55m + residual $3.42m.
- **Section VII, OC**: OC = pool − notes. Target = max(12% × current pool, 1.5% × original pool).
  - 2025-1 started at 7.4% and was built up with excess spread ("turbo"). The residual got $0 until OC reached 12% in month 6 (Jul 2025).
  - Once at target, notes must shrink by 88% of every $ the pool shrinks. Charge-offs shrink the pool without bringing in cash, so excess spread has to make up the difference: Oct note principal $24.55m vs cash principal collected $15.74m.
- **Section IX**: charged-off loans leave the pool permanently. Cash can still come back (car auction, later borrower payments, insurance), and it is counted as recoveries (net of recovery fees), which reduce net loss. A charge-off is different from a delinquency, which can cure.
- **Section XI, extensions**: Exeter (as servicer) can let a borrower defer payments to the end of the loan. The account is then treated as current, so it does not show as delinquent. Prospectus limits:
  - 6 payments since origination or since the last extension;
  - ability to keep paying;
  - ≤ 8 months of extensions in total;
  - one temporary payment reduction of ≤ 6 months;
  - no extension past the Class E final date;
  - exceptions allowed if "approved at the appropriate level of authority".
  - Takeaway for monitoring: **read delinquencies and extensions together**.

---

## Step 8: Full peer data set processed (2026-12-05)

**What we did**
- The `--shelf` download finished with no failures: 2,119 files, 484 MB raw.
- **Correction:** the peer set is **26 Exeter deals from 2022 on**, not 33 as I said earlier (I miscounted, including 2017–2021 deals). 25 have data: my 4 + 21 peers. 2026-5 was issued too recently to have any 10-Ds.
- Full pipeline on 25 deals: **777 deal-months** through the 2026-11-16 distribution, 3 to 57 months per deal.

**New template issues found and fixed**
- **Class N (2026-1 onward)**: a new privately placed note below Class E, with its own reserve account. It is paid from excess cash *before* the certificates, and the OC test excludes it. Effect: in 2026 deals the certificates have received $0 so far, while Class N gets the excess cash.
  - Added Class N to `class_monthly`.
  - Added `class_n_cash` and `residual_plus_class_n_cash` to `deal_monthly`, so residual economics can be compared across old and new deals.
  - The prospectus parser handles Class N and the new OC wording.
  - `offered` is now defined as "has a public price".
- 2023-4's first report printed one delinquency row as "0.00%" only → treated as $0, confirmed by the bucket-sum check.
- Another duplicate 10-D (2023-3). The parser now **compares the values of duplicates** and stops if they differ (all 3 are identical).

**Validation (all pass)**
- Reconciliation checks on all 777 deal-months.
- Prospectus vs 10-D on all 25 deals: pool, class sizes, coupons, OC targets.
- Annex A vs 10-D: CNL and pool factor match at **638 points across 21 deals**.

**Next step**
The data pipeline is complete. Next phase (when I'm ready): the dashboard and the analysis.

---

## Step 9: Agent team set-up for the monthly review (2026-12-05)

**What we did**
- `.claude/settings.json`: `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`, `teammateMode: "auto"`.
- Folders: `scripts/` (existing; analyst scripts go in `scripts/analysis/<role>/`), `findings/`, `drafts/`.
- `CLAUDE.md`: the number-provenance rule (every figure comes from a saved script's output, with a `[src: …]` tag), folder
  ownership, period conventions, portfolio, data dictionary + gotchas, reporting rules (2 pages = ≤ 900 words + 1
  table), team workflow.
- Role files in `.claude/agents/`: collateral-analyst, cashflow-analyst, credit-risk-analyst (sonnet; no web access) and
  senior-mgmt-reviewer (opus; no Bash, no web; writes only review files).
- Slash command `/monthly-review [YYYY-MM]`: data readiness check → team start → task list with dependencies →
  review loop (max 3 rounds) → provenance check → journal entry.

**Decisions**
- **Dropped the P&L attribution analyst.** The brief is a credit surveillance exercise (collateral trends, drivers, outlook
  per position), not a mark-to-market review. Filings contain no secondary prices, so carry/spread/rates attribution
  would rest on proxies I couldn't defend number by number.
- **Re-scoped the analysts to map onto the brief:**
  - collateral (task 2: last 6 months, drivers, deal differences);
  - cashflow & scenarios (task 3 engine: projections, waterfall back-test, break-evens, residual cash);
  - structure & credit risk (task 3 calls: CE/OC, coverage, ratings at issuance, concentration, watchlist and thresholds).
- Market/RV was dropped for now. It can come back later: pricing FWPs contain new-issue spreads by class, but are only downloaded for portfolio deals.
- **External data: SEC-only for now.** The rule for adding public data (e.g. FRED macro) via a saved script into `data/external/` is
  in CLAUDE.md. My decision is pending.
- **Visuals on hold**: no charts or dashboard until I approve a detailed outline of what they show. The team produces
  tables + one-line chart specs.

**Open**
- Decide on macro data (unemployment, used-car prices) for the drivers/outlook sections.
- Dashboard outline to review before any build.
- Initial ratings: parsed from FWPs by credit-risk with a script (not in the pipeline yet).

---

## Step 10: Web app as the central platform + IC deck; team expanded (2026-12-05)

**Decisions**
- **Two deliverables, two audiences, the same numbers:**
  - a **monitoring web app** (central platform: overview → deal → position → servicer-report line, for detailed and dynamic exploration);
  - an **IC deck** (≤ 10 slides, target 6 + appendix, only what's needed to decide).
  The 2-page memo is replaced by the deck. Analyst memos remain as internal working papers.
- **Added a 5th teammate: `dashboard-engineer`** (sonnet), not another analyst. The app is a software build (API,
  frontend, tests), and separating it keeps the number rule clean: analysts own the numbers, the engineer only displays them.
  It also renders the deck charts, so the app and deck look the same and agree.
- **Display-only rule:** the app and deck compute nothing new. The backend may only filter/select/join/reshape. Every number shows its nature
  (Reported/Estimate/Proxy) and source on hover.
- **Analyst → app/deck contract:** `findings/<period>/<role>/exhibits.json` (table, script, nature, scope, chart spec,
  deck flag, takeaway).
- Proposed stack: FastAPI (existing .venv/pandas) + React/TypeScript/Vite + Recharts. Node v24 is already installed.
- Deck: .pptx built by `scripts/deck/build_deck.py` from `deck.md` + saved exhibits.

**Files**
- New: `docs/dashboard_outline.md` (**DRAFT, awaiting my approval**: 7 app pages with wireframes, data sources,
  API, tests; 6-slide deck outline); `.claude/agents/dashboard-engineer.md`.
- Updated:
  - CLAUDE.md (deliverables, ownership, display-only rule, visual gate, exhibits contract, deck rules, workflow);
  - analyst roles (exhibits.json);
  - senior-mgmt (reviews the deck and the app via screenshots);
  - `/monthly-review` (dashboard tasks, deck build; skips dashboard if the spec isn't approved).

**Open**
- Approve or edit the outline (pages, deck structure, stack).
- Time check: 48-hour case window. The first app build is the largest single task.

---

## Step 11: Outline approved (2026-12-05)
- Approved `docs/dashboard_outline.md` as written: all 7 app pages; 6-slide IC deck + appendix as .pptx; FastAPI +
  React/Vite + Recharts. The visual gate is lifted, so the dashboard engineer builds on the first `/monthly-review` run.
- Next: restart Claude Code (so `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` loads), then run `/monthly-review 2026-11`
  (Nov-26 distribution, Oct-26 collections: the latest data).

---

## Step 12: Monthly review 2026-11 (Nov-26 distribution, Oct-26 collections) (2026-12-05)
First run of `/monthly-review`. Pipeline passed; all 4 portfolio deals have the period. Team: collateral, cashflow,
credit-risk, dashboard, senior-mgmt. Deck APPROVED by senior-mgmt after 3 rounds (`drafts/2026-11/review_v1..v3.md`).

**Decisions (deck slide 1)**
- #7 2024-1 Residual: REDUCE candidate, get a bid. No residual cash since Sep-26; discounted at 15%, $6.0m
  (3-month loss-rate window) to $8.5m (6-month base, a ceiling). Illustrative, not a price; the hurdle is the PM's.
  [src: scripts/analysis/cashflow/09_residual_tables.py → findings/2026-11/cashflow/tables/residual_pv_illustrative.csv]
- #6 2024-1 D: hold, on watch. #3 2025-1 Residual: hold, on watch. #2 2025-1 E: hold (by rule), thinnest note cushion.
  #4 2024-5 C: hold to payoff. #1 2025-1 A-3 and #5 2024-2 B: closed (repaid).

**Changes vs last month:** none to report; this is the first run (no `findings/2026-10`).

**Judgement calls (lead rulings; open to the PM)**
- Base case = run-rate losses (trailing 6 months), the higher-loss of two methods, because every method under-predicted
  in the hindcast. The Annex A curve is the labelled alternative (`alt_method`). Base residual cash is an upper estimate.
- 6-month window kept as base; 3-month and 1-month windows shown beside it.
- Excess-spread trigger uses the trailing-3-month margin. Under it 2025-1 E is hold; credit-risk would have put it on
  watch, and I kept the rule output. A Dec–Feb seasonal breach alone does not change the view; still below zero at the
  May-27 distribution does.
- The reduce rule was LOOSENED mid-review (now ≥2 breached, or 1 breached and ≥2 near). Under the old rule 2024-1 D would
  be a reduce candidate. Disclosed on slide 6.
- Collateral's "common shock" finding withdrawn: the year-over-year DQ rise is mostly ageing.

**Mistakes caught in review (all fixed)**
- Lead: slide 6 said the reduce rule was "tightened" (it was loosened); A2 quoted stale hindcast ratios typed from a
  message instead of the table. Lesson: copy figures from the table, never from a message.
- Collateral memo had hand-typed rounding errors; deck chart band was min–max (now Annex A p10–p90).
- Credit-risk: scripts failed in numbered order (03 reads a table 04 writes) → `run_all.sh`. Its first test deleted
  the tables before the script existed; restored from its own backup, outputs byte-identical.

**New scripts and app changes**
- Lead: `scripts/parse_ratings.py` (→ `data/processed/ratings_at_issuance.csv`, in the pipeline),
  `scripts/check_provenance.py`, `scripts/deck/build_deck.py` (assembles only; refuses to build if provenance fails).
  `build_tables.py` adds DQ bucket pct columns. `python-pptx` added to requirements (the user installed it).
- Analysts: `scripts/analysis/{collateral,cashflow,credit-risk}/`; cashflow and credit-risk have `run_all.sh`.
- Contract: `column_nature`, `format`, and a per-row `nature` column (CLAUDE.md).
- App: built to the approved spec (FastAPI + React), tests pass. Deferred: link from a position's cash bar to the
  servicer-report line; gauge-style break-even chart (labelled bars instead).

**Close-out checks:** clean rerun of every analyst script → outputs byte-identical; app tests pass; deck.md and
data_note.md pass the provenance check.

**Data and method issues**
- Provenance checker limitation: a number passes if it appears in ANY cell of the cited table, not the row the sentence
  describes (this let the stale A2 figures through). Fix next month: match within the cited row/subset.
- Waterfall back-test fails for older peers (2022-1 … 2023-4) and the Class N deals (2026-1 … 2026-3); their model
  output is not used.
- Excess spread is approximate (ignores trustee fees). No post-issuance ratings. No market prices, so no marks or P&L.
- Recovery lag (1 month) is an assumption.

**Final (2026-11):** senior-mgmt APPROVED the deck (6 core + A1–A3) and the app (`review_v3.md`). Deck:
`drafts/2026-11/deck.pptx`. Carried to next month (cosmetic, no re-review): hindcast chart legend shows raw names;
2024-5 C break-even bar lower-bound label (cashflow added the columns; dashboard renders it); confirm the alerts show
the margin in pts.

---

## Step 13: Dashboard v2 approved; first external data (2026-12-05)
- Reviewed the 2026-11 app: it felt scattered.
  - Very long pages (Collateral ~7,000 px; servicer report ~11,000 px).
  - Every exhibit rendered with equal weight in file order.
  - No headline on the Overview.
  - Charts with up to 12 series.
  - Overlapping navigation.
- **Approved `docs/dashboard_outline_v2.md`:**
  - Navigation Monitor / Explain / Outlook + Deals / Positions + Workpapers / Data; Exeter Shelf removed as a page.
  - Answer-first page template with ≤ 4 headline exhibits per page.
  - Explain as numbered findings along the loss chain.
  - Outlook in three steps (collateral → deal → position) plus "what would change our view" with check dates.
  - v1 (`dashboard_outline.md`) keeps only the deck spec.
- **Contract:** new optional exhibit fields `section`, `finding`, `priority`, `headline` (CLAUDE.md).
- **External data (first):** `scripts/download_external.py` → `data/external/` (FRED: CPI used cars and trucks; unemployment
  rate). Recorded in CLAUDE.md and `docs/data_dictionary.md`. Macro links are labelled proxy and not called causes.
- New `docs/glossary.md` (plain-English definitions, no figures) for the app's Glossary panel.
- Next: dashboard rebuilds the app; collateral restructures into findings and adds the macro view; cashflow adds the
  collateral-level outlook; credit-risk adds check dates and actions; senior-mgmt reviews against the v2 acceptance criteria.

---

## Step 14: Dashboard v2 built and approved; story restructured (2026-12-05)
- **Verdicts:** senior-mgmt APPROVED app v2 after 2 rounds plus a final check (`drafts/2026-11/review_app_v2.md`); the deck stays APPROVED.
- **User decision:** Outlook may run to ≤ 3 screens (recorded in the v2 acceptance criteria).
- **App** (`app/`, 28 tests):
  - Monitor / Explain / Outlook + Deals / Positions + Workpapers / Data, plus the Glossary panel. Exeter Shelf removed.
  - Answer-first template; fixed deal colours; ≤ 3 series per chart.
  - Half-up rounding in the formatter, the same rule as `check_provenance.py`.
  - All 109 v1 exhibits reachable via Workpapers.
- **Collateral** (Explain, brief Q2):
  - 4 findings along the loss chain plus a 6-row "why the deals differ" table.
  - New scripts `11_macro_context.py`, `12_explain_tables.py`, `13_exhibits.py`, plus `run_all.sh`.
  - Macro result: unemployment and used-car prices show no stable link to these deals (correlation changes sign between the 12-month and full samples). Reported as context, not a driver.
- **Cashflow** (Outlook step 1, brief Q3):
  - New `11_collateral_outlook.py`: next-6-month net loss per deal, base vs downside, against the last 6 months.
  - The annualized rate is about flat in base; dollars fall only with pool run-off.
  - Seasonal 60+ DQ path is a proxy (the model has no DQ module); hindcast bias stated.
  - Base method and assumptions unchanged.
- **Credit-risk:**
  - New `08_view_tables.py`: "what would change our view" (12 rows, one `primary` per position, check dates on the 15th rolled to the next US business day), plus Monitor, position and deal headlines.
  - Calls and rule unchanged. A 2024-5 margin info row (not scored) was added to position 4.
- **Run order:** credit-risk now reads cashflow's `ex_breakeven_positions.csv`. Run collateral → cashflow → credit-risk (each via its `run_all.sh`).
- **Contract:** new exhibit fields `section`, `finding`, `priority`, `headline`, `step`, `chain` (CLAUDE.md).
- **Checks:**
  - Clean rerun of all three roles' scripts → byte-identical.
  - The deck, data note and all memos pass provenance.
  - `deck.pptx` rebuilt with the re-rendered slide 3 chart (small multiples, shared deal colours); the deck text is unchanged.
- **Lead slip:** an ambiguous "ignore shortening requests" message made collateral revert a correct cut; corrected.
- **Carry-overs to next month:**
  - Explain/Outlook key-figure tiles (needs a small analyst tiles table).
  - Deck slides 3–5 text alignment with the Explain findings (v2 "Deck alignment").
  - Row-level matching in `check_provenance.py`.
- Addendum: dashboard fixed the pool-factor % format and the "-$0.0m" sign before shutdown (no longer carry-overs).

## Step 15: Overview page simplified (user request, 2026-12-05)
- The lead made the change directly (dashboard teammate shut down). Spec amendment appended to `docs/dashboard_outline_v2.md`.
- Monitor → Overview; headline, question line, tiles and repaid text line removed; positions table now holds all 7 positions by number, repaid greyed,
  Deal and Class split, deal cell clickable; nav dropdowns removed; month-grid period picker; "reduce candidate" shown as "reduce".
- Display only: no new numbers. tsc clean, 28 app tests pass.
- Follow-up: deck slide 2 still says "Reduce cand."; align to "Reduce" next month.

## Step 16: Overview round 2 (user request, 2026-12-05)
- Deals above positions, shared chart scales, readout strip instead of floating tooltips (app-wide), tabbed Overview detail, restyled folds,
  sortable positions table with CUSIP, larger header name, Overview title removed.
- **Rule change (user):** number hover pop-ups removed; nature stays visible by style. CLAUDE.md and the v2 spec updated.
- Checks: tsc clean, 28 tests pass, all 20 pages render with no console errors or chart-check failures.

## Step 17: Deal cards round 3 (user request, 2026-12-05)
- OC status moved into each card's table; added annualized net loss and 60+ DQ rows (reported, deal_monthly). More space under the deal name.
- Chart: in-plot label "Cumulative net loss", wider plot (smaller margins), x ticks every 6 months from 0, short legend names
  (Deal / Exeter median / Exeter range / Peer range). Hover box restored but drawn above the plot, so it never covers the lines (app-wide).

## Step 18: Overview round 4 (user request, 2026-12-05)
- OC chip readable; "Workpapers for this page" links removed app-wide (Workpapers tab remains); header shows "✓ Data validated"
  (check list on hover); glossary is a book-icon pill button.
- Overview detail is now a section of tab headers (Alerts / Position details / Collateral snapshot), click to open, click again to close.
- All Overview tables share one convention: # · Issuer (EART) · Deal (opens deal) · Class, status chips, position-number order,
  repaid rows greyed, sortable, row opens the position (or deal).

## Step 19: Explain page replaced by Performance (user decision, 2026-12-05)
- Rationale: narrative is a monthly judgement that goes stale under the period picker and duplicates deck slides 3–4 (risk of app ≠ deck);
  the charts are monitoring views and stay. Spec amendment 3 in `docs/dashboard_outline_v2.md`.
- Display only: reads collateral's curve, margin and pool-comparison tables and deal_monthly via /api/collateral; no new numbers.
- Bug caught in own build: curve table holds all deals, so each panel first showed every deal's line; fixed by filtering rows per deal.
- Checks: tsc clean, 28 tests pass, all pages render with no errors.

## Step 20: Performance page benchmarked (user request, 2026-12-05)
- Collateral analyst restarted for one task (user approved): new `scripts/analysis/collateral/14_peer_bands.py` (in run_all.sh) writes
  deal_metrics_by_age, peer_bands_by_age (incl. cnl_annexa excluding our four deals) and peer_status, with a per-row nature column.
  Asserts reproduce 02_benchmark peer bands, margin_t3 and cnl_dq_vs_peers; shared Annex A band within 1.0 CNL pt of the per-deal band.
  Existing tables unchanged; memo provenance 115/0.
- App: combined charts per metric with shared bands, percentile status lines, deal highlight chips. Screenshot check now allows 4 lines.
- Checks: tsc clean, 28 tests pass, all pages render without errors. Collateral analyst shut down after delivery.

## Step 21: Performance polish (user request, 2026-12-05)
- Legend aligned with deal chips; the per-chart "percentile vs peers" label replaced by one note in the top bar, with percentiles
  coloured red (worst quarter) / green (best quarter) in each chart's worse direction.
- Metric explorer: pill and segmented controls, deal highlight chips, peers/Exeter history as grey context lines (out of the hover box),
  x ticks every 6 months, rounded y ticks, calendar window All/24m/12m instead of a free date field.
- Pool mix: 5 cards (credit bureau score, Exeter proprietary score, LTV, original term, APR); footnote markers and Total rows removed;
  weighted averages as a bold last row in the right unit (scores as integers, was shown ×100 as %); 2025-1's "LTV" table aligned
  with the others' "Wholesale LTV"; right-aligned numbers with thin data bars.
- Checks: tsc clean, 28 tests pass, all pages render without errors.

## Step 22: Deal → position link on position pages (user request, 2026-12-05)
- Each open note/residual page shows its deal's cumulative net loss by age (reported) with the Exeter range, plus two dashed lifetime
  lines from cashflow's ex_breakeven_positions.csv: the position's break-even (first principal loss; "cash halves" for residuals;
  lower bound "≥" where no loss up to the max tested) and the base lifetime CNL (both estimates). Join only, no new numbers.
- Metric explorer: metric back to a dropdown, styled to match (custom select with chevron).
- Checks: tsc clean, 28 tests pass, all pages render without errors.

## Step 23: Outlook rebuilt (user decision, 2026-12-06)
- Kept separate from Performance (reported vs estimate; 4 deals × 3 scenarios would be unreadable on one chart); continuity via
  per-deal actual-then-projected loss charts with break-evens. Spec amendment 5.
- Display only: joins cashflow ex_<deal>_cnl_vs_breakeven, deal_oc_es_summary, collateral_outlook, ex_outcome_matrix,
  ex_breakeven_positions, assumptions_table, hindcast_credibility and credit-risk what_would_change / monitor_positions.
  Projection paths are drawn from today's reported CNL. Caught in own build: a "principal loss, any scenario" column took a max
  in the app; replaced with the saved per-scenario values. Deal table shows B/D only (cashflow saved no severe there).
- Checks: tsc clean, 28 tests pass, all pages render without errors.

## Step 24: Outlook readability (user request, 2026-12-06)
- Scenario colours made explicit and used everywhere: base blue, downside amber, severe red (switch buttons, legend, lines,
  table headers). Actual line in ink; break-evens moved to black / grey dashed so red means only "severe".
- Multi-scenario cells replaced by grouped sub-columns (DataTable now supports `group` headers and a `sortVal` per column).
- Checks: tsc clean, 28 tests pass, all pages render without errors.

## Step 25: deal and position pages rebuilt (user decision, 2026-12-06)
- Same lenses as the main pages, zoomed in (spec amendment 6). Display only: deal_monthly, position_monthly, collateral
  deal_metrics_by_age / peer_bands_by_age / peer_status, cashflow ex_<deal>_cnl_vs_breakeven / _oc_gap / _projection,
  ex_position<N>_cashflows / _pv, ex_breakeven_positions, residual_oc_release, closed_positions, credit-risk monitor_positions,
  protection_now, what_would_change_pos<N>. Reused Outlook/Performance chart components (exported from pages.tsx).
- Checks: tsc clean, 28 tests pass, all pages (incl. new deal Outlook tab) render without errors.

## Step 26: lens × scope navigation (user decision, 2026-12-06)
- User found deal/position pages disconnected from the main pages. Replaced them with a scope bar: the nav is the lens, the
  scope bar the zoom (spec amendment 7). Link rewriting sits in one place (api.tsx `to()`), so every existing deal/position
  link now keeps the lens. Display only; no new numbers. PV table filtered to the three scenarios (method rows stay in Workpapers).
- Checks: tsc clean, 28 tests pass, all pages at all scopes render without errors (screenshot tool updated to the new URLs).

## Step 27: trial, position Overview shows the cushion and cash charts (user request, 2026-12-06)
- On trial for the user to judge: position Overview now shows the Outlook's cushion and cash charts between the key figures
  and "what would change our view". Outlook keeps them, plus residual valuation. Not yet a spec amendment.
- Checks: tsc clean, 28 tests pass, all pages render without errors.

## Step 28: interview talk track started (user request, 2026-12-06)
- drafts/2026-11/talk_track.md: Part 1 Overview, Part 2 Performance (walkthrough, defences, weak spots). Every figure tagged to
  saved collateral / credit-risk tables; no new analysis. Flagged for the user: the Overview CNL percentile (vs Exeter history)
  and the Performance percentile (vs EART peers) differ by design and need a ready answer. Part 3 Outlook next.
- Step 28 (cont.): Part 3 Outlook added (story, page walk, per-position table, triggers, defences, weak spots), all figures tagged to
  cashflow / credit-risk tables. Correction: base 2024-1 lifetime CNL (28.3%) ends just below the residual half-cash line (28.5%);
  my earlier chat statement that all three paths end above it was wrong. Removed an unsourced claim about the severe stress size.

## Step 29: base case calibrated to an expected case; two rule changes (user decisions, 2026-12-06)
- User asked why base was "optimistic" rather than expected; decided to calibrate. Cashflow: base = deseasonalised run-rate x 1.156
  (fitted on 57 Oct–Dec hindcast origins, 2022–23 deals), monthly seasonal shape; downside/severe rerun on top; old base kept as
  `base_uncalibrated`. Validation 6m predicted/actual 1.01 in-sample, 1.01 leave-one-deal-out, 0.99 2022→2023; residual cash still
  over-stated in near-term check (2024-1 37.0%, 2025-1 26.4%). [cashflow tables: calibration_factor, hindcast_credibility,
  near_term_check_summary, calibration_effect_deal/position]
- Credit-risk rerun on existing rules: 2024-1 D watch → reduce (two judgement triggers, no modelled loss), 2025-1 E hold → watch,
  2025-1 Residual breached its 1.10x line by 0.005x. User approved two rule changes recommended by credit-risk and the lead:
  (1) a note becomes reduce only on a modelled principal loss (base/downside) or a breached break-even multiple;
  (2) ±0.02x tolerance band on multiple-type lines. Credit-risk implementing.
- Provenance: both memos re-checked with check_provenance.py; 3 unresolved tags fixed by owners (now 0).
- Step 29 (cont.): credit-risk applied both rules (calls: reduce 2024-1 Residual; watch 2024-1 D, 2025-1 Residual, 2025-1 E;
  hold 2024-5 C). App wording changed from "base is an upper estimate" to "expected case, calibrated to the back-test".
  Talk track Part 1 and Part 3 rewritten on the calibrated numbers; check_provenance.py on talk_track.md: 0 unresolved
  (it caught one of my own slips: 2024-1 downside lifetime CNL is 31.6%, not 31.7%). Tests 28 pass; all pages render.

## Step 30: IC deck rebuilt as a PDF (user request, 2026-12-06)
- New lead script `scripts/deck/build_deck_pdf.py` (+ `print_pdf.mjs`, Playwright): saved tables → HTML with inline SVG charts → `drafts/2026-11/deck/deck.pdf`.
  No hand-typed figures: every displayed number is pulled by the script and logged (table, column, row, value, shown) to `deck_provenance.csv`.
- Structure follows the talk track: cover; 1 performance overview; 2 last 6m collateral; 3 why deals differ; 4 next 6m collateral and deals;
  5 next 6m positions; 6 limitations and next steps; appendix A1 data/method/AI note, A2 assumptions and calibration, A3 break-evens and status rules, A4 definitions.
- One design system (one font, size scale, margins, footer with page number, source line per page); scenario colours validated for colour-blind separation
  and dashed as secondary encoding; reported in roman, estimates in italic.
- A1 replaces the old half-page data note (`drafts/2026-11/data_note.md` describes the pre-calibration method and is superseded). Old `deck.md`/`deck.pptx` are stale.

## Step 31: deck revision 2; position-Overview charts kept (user decisions, 2026-12-06)
- App: the position-Overview charts trial (Step 27) is kept; spec amendment 8.
- Deck: cover cut to "Structured Credit / EART Portfolio Performance Review / November 2026". Section name is now the large page title, the takeaway a
  short one-line subtitle. Per-page source lines removed (sources moved to new appendix A5, every number still logged in deck_provenance.csv);
  footer = "EART Portfolio Performance Review" + page number.
- Overview page: "Positions" table ordered by risk; repaid positions folded into one line; each row has a dot chart of lifetime CNL
  (expected/downside without call, severe with call) against the position's break-even, the break-even value, and a one-line reason that
  names the driver. Replaces the abstract "cushion" footnote.

## Step 32: deck page 2 (Last 6 Months: Collateral) reframed; deal colours (user request, 2026-12-06)
- Same frame as the overview: three key messages, then one "Deals" table with row charts (CNL vs Exeter 10th–90th band and median at the
  same age; net loss and 60+ DQ prior 6m → last 6m), OC status and a one-line "what it means". The small-multiple CNL curves were dropped.
  Note added that the prior-6m window includes tax season, so the year-on-year test (message 2) is the trend evidence.
- Deal colours in the deck: 2024-1 violet #5b3fc4, 2024-2 teal #0f9488, 2024-5 ochre #9a7b00, 2025-1 magenta #c2489a (validated for colour-blind
  separation in this order; shades of one blue failed the check). Always shown with the deal name; scenario colours unchanged.

## Step 33: app colours match the deck; deck pages 1–2 revised (user request, 2026-12-06)
- App: DEAL_COLOR (theme.ts) and scenario SC_COLOR (pages.tsx) now equal the deck's validated colours; generic "Deal" legend swatch made neutral.
  tsc clean, app tests pass, screenshots checked.
- Deck overview: column renamed "CNL break-even"; bottom explanation removed; legend explains the ▸ marker (2024-5 C: no principal loss up to
  the highest loss level the model tested, 36.3%, so the true break-even is higher).
- Deck "Last 6 Months: Collateral": back to charts, in deal colours, with the last 6 months shaded; right side = last 6 vs prior 6 table,
  a bar chart of the year-on-year 60+ DQ change (observed vs ageing alone vs calendar), and the extensions flag. Key-message row removed so it no
  longer mirrors the overview.

## Step 34: deck pages 3–6 moved to the same frame (user request, 2026-12-06)
- Why the deals differ: margin charts in deal colours with the last 6 months shaded; pool table; new bar chart of the 2024-1 vs 2025-1 CNL gap
  (gross losses vs recoveries, pair_gap_attribution); one bullet.
- Next 6m collateral and deals: actual line in deal colour; deal table with a row chart of net loss last 6m → next 6m (expected, downside);
  calibration footnote removed (it is in appendix A2).
- Next 6m positions: grouped bar chart of cash to deal end by scenario; next-6m table; "what would change our view" with coloured status text.
- Limitations: one table, limitation → what it means for our view → next step.
- Shared row-chart and bar helpers moved to module level in build_deck_pdf.py.

## Step 35: appendix moved to the same frame (user request, 2026-12-06)
- A1: four-step flow (data → processing → analysis → output) plus "scope and judgement" and "AI and tool use" boxes.
- A2: assumptions table with scenario colour keys; back-test shown as a bar chart of predicted ÷ actual vs the 1.00x line; near-term check with deal tags.
- A3: break-even table with deal tags, lifetime CNL columns grouped, cushion last; status rules as a table with call chips.
- A4/A5: one-line subtitles; A5 note folded into its subtitle.

## Step 36: final deck iteration; call labels renamed (user decisions, 2026-12-06)
- Call labels (display only, app and deck): reduce candidate → "▲ Warning" (solid red), watch → "Watch" (tinted amber), hold → "Stable" (tinted green),
  closed → "Repaid". Reason (user): "reduce / seek bids" implies a sale we cannot assume is possible. Action sub-line removed from the overview.
- Page titles: Portfolio Overview; Performance – Collateral; Performance – Deals; Outlook – Collateral and Deals; Outlook – Positions.
- Overview: repaid #1 and #5 back as muted rows (face held, cash last 6m, total cash received). Question-style chart titles replaced by statements;
  "What would change our view" → "Key triggers"; "Next 6 months" → "6-month forecast"; cash bar chart extended to page height.
- Open: talk_track.md and the analysts' "action if it trips" text still say "reduce candidate"; to update if the user wants the wording everywhere.

## Step 37: deck fixes; margin chart now benchmarked to peers by age (2026-12-06)
- Warning chip without the triangle (deck and app); appendix A5 (sources by page) removed at the user's request; per-number provenance stays in deck_provenance.csv.
- Performance – Deals: gap bars relabelled (more defaults / less recovered per default); score bullet now plain English with the 249 vs 257 scores.
- Finding while answering the user: EART peers' margin (excess spread minus net loss, 3m) turns negative with age (peer median about −3.8 pts at
  22 months, −7.0 at 34; collateral/peer_bands_by_age.csv, metric margin_t3). 2024-1's −6.8 is about the peer median for its age; 2024-5 and
  2025-1 sit above the median. The margin charts now use months since cutoff with the peer band; subtitle changed to "margins turn negative with
  age, as for peers". The negative margin is normal ageing, not by itself a sign 2024-1 is worse; its weakness is the higher loss level from a weaker pool.

## Step 38: talk track relabelled; two appendix pages added (user request, 2026-12-06)
- talk_track.md: calls reworded to Warning / Watch / Stable / Repaid; "What would change our view" → "Key triggers"; margin line now says a negative
  margin is normal at these ages (read against the peer band). Provenance check: 143 resolved, 0 unresolved.
- Asked credit-risk to reword its free text (action_if_trips, rule notes, takeaways) to the new labels without changing call values, rules or numbers.
- Deck appendix now: A1 data/AI, A2 assumptions and calibration, A3 cash waterfall (21-step priority of payments from the EART 2025-1 424B5,
  grouped into 6 steps, plus one projected month for 2025-1 expected from proj_monthly_base), A4 break-evens and status rules, A5 watchlist grid
  (all tests, value vs line, status dot), A6 definitions.
- Open question to the user: differentiate the recovery stress between downside and severe (now both ×0.8 and a 2-month lag, judgement).

## Step 39: recovery stress tested against Exeter history (sensitivity, not adopted; user approved the test 2026-12-06)
- cashflow 13_recovery_stress_sensitivity.py: same-age recovery-rate ratio to the cross-deal median, 344 deal-months (18 deals, ages 20–49):
  25th pct 0.96x (downside), 5th pct 0.90x (severe; minimum 0.84x is one deal, 2023-1). Current stress ×0.8 on each deal's own rate for both.
  Relative to the median, ×0.8 puts 2024-1 at 0.82x (below the worst observed) and 2024-5 / 2025-1 at 0.93x / 0.94x.
- credit-risk 09_recovery_sensitivity_calls.py: no call changes under the history-based stress (position_calls_recsens.csv).
- Decision (per the plan agreed with the user): keep the current scenarios as deliberately harsher than history; appendix A2 states the comparison.
- Watchlist "near" dot changed to bright amber. Pending user decision: margin trigger = zero for residuals, peer-relative for notes.

## Step 40: margin trigger rule split by position type (user decision 2026-12-06)
- Residuals keep the zero line (below zero, OC erodes and residual cash stops). Notes: breached below the 25th percentile of EART peers at the
  same age, near between p25 and the peer median (collateral added peer_p25 to peer_bands_by_age.csv; credit-risk 06/08 updated).
- Changes: 2024-1 D margin breached → ok (−6.8 vs −8.3 line); 2025-1 E ok → ok. No call changes; recovery-sensitivity calls unchanged.
  2025-1 E's primary key trigger is now its break-even multiple (1.21x vs 1.17x, near).
- Deck: overview reason for 2024-1 D now cites the hard-CE breach; A4 rules add the margin line. Talk track updated (144 resolved, 0 unresolved).

## Step 41: pre-submission review (2026-12-06)
- App: scenario "Base" → "Expected", "What would change our view" → "Key triggers", latest-month tiles labelled; tsc clean, 28 tests pass.
  Asked credit-risk to show cushion multiples to 2 decimals in monitor_positions (2024-1 residual showed "1.0x" for 0.99x).
- Deck: limitation 3 now says recovery stress is already checked against history (A2); next step is the loss multipliers.
- New: drafts/2026-11/interview_brief.md/.pdf (point-form talk track with a narrative build; 119 resolved, 0 unresolved);
  data_note.md/.pdf rewritten (was stale: pre-calibration method, "no other external data", lag $1.2m vs current $1.1m).
- New script scripts/deck/build_notes_pdf.py (markdown → Letter PDF, source tags stripped); print_pdf.mjs honours CSS @page size.
- Superseded files still in drafts/: deck.md, deck.pptx (old pipeline).

## Step 42: repo cleanup and first push (2026-12-06)
- Deleted: app screenshots, old deck charts, deck.md/deck.pptx and their builders (build_deck.py, deck_charts.mjs), HTML build files, caches.
- Moved to private/ (git-ignored): case brief .docx, interview_brief.md/.pdf, talk_track.md. Also ignored: data/raw (re-downloadable), screenshots.
- Docs updated to the PDF deck path. Pushed to a private GitHub repo (main).
