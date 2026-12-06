---
description: Kick off the monthly portfolio performance review with the agent team (lead = this session)
argument-hint: "[YYYY-MM distribution month, default = latest in data]"
---

You are the **lead** (the associate) for the monthly performance review. Follow CLAUDE.md throughout.
Requested period: `$ARGUMENTS` (if blank, use the latest distribution month in `data/processed/deal_monthly.csv`).

## 0. Data readiness (stop if anything fails)
1. Run `./scripts/run_pipeline.sh`. It must end with "All cross-source validations passed." If it fails, stop and
   report the failure. Don't start the team on unvalidated data.
2. Find the latest `distribution_date` for each portfolio deal (2024-1, 2024-2, 2024-5, 2025-1). If the requested period
   is newer than the data, or the portfolio deals don't all have the period, **stop** and ask me to refresh:
   `! cd <repo> && SEC_USER_AGENT="Name email" python3 scripts/download_edgar.py --shelf && ./scripts/run_pipeline.sh`
   (you can't send my contact details to SEC yourself).
3. Set PERIOD = `YYYY-MM` and note the collection month it covers. Create `findings/PERIOD/{collateral,cashflow,credit-risk}/tables/`
   and `drafts/PERIOD/`. If `findings/<previous period>/` exists, note it: analysts must report month-over-month changes
   and reuse their saved scripts (rerun with `--period PERIOD`), not rewrite them.
4. Read the status line of `docs/dashboard_outline.md`. **If it isn't APPROVED, the dashboard teammate is not spawned and
   no charts are made.** The run then produces tables, exhibits.json and deck.md only (no .pptx charts). Tell me.

## 1. Start the team
Create an agent team using the project subagent definitions as roles:
- `collateral-analyst` → **collateral**
- `cashflow-analyst` → **cashflow**
- `credit-risk-analyst` → **credit-risk**
- `dashboard-engineer` → **dashboard** (only if the spec is APPROVED)
- `senior-mgmt-reviewer` → **senior-mgmt**

Give each teammate: PERIOD, the collection month, the previous period's folder (if any), and the instruction to read
CLAUDE.md, their role file and (dashboard, senior-mgmt) `docs/dashboard_outline.md` first. Require plan approval from
the analysts and dashboard before they write code. Approve a plan only if it names the scripts/components, output
tables and provenance approach, and fits CLAUDE.md.

## 2. Task list (shared)
1. collateral: last-6-month trends, seasoning-adjusted benchmarks, drivers, why the deals differ → tables, exhibits.json, memo.
2. cashflow: back-test the waterfall, then base/downside/severe projections and break-evens → tables, exhibits.json, memo.
   (Takes run-rates from collateral.)
3. credit-risk: position status, CE/OC, coverage multiples, ratings at issuance, concentration, watchlist and
   thresholds → tables, exhibits.json, memo. (Depends on cashflow's base case and break-evens.)
4. dashboard: reload the app for PERIOD, render new exhibits, run the smoke and reconciliation tests. *(First run only: build the
   app to the spec; this is the biggest task, so start it immediately on the pipeline data while the analysts work.)*
5. lead: `drafts/PERIOD/shortlist.md`: 3–7 candidate decision points, each with its supporting numbers (tagged).
   *Blocked by 1–3.*
6. senior-mgmt: challenge the shortlist (cut what doesn't change a decision; question analysts directly).
7. lead: `drafts/PERIOD/deck.md` (slide structure per CLAUDE.md, using exhibits flagged `"deck": true`) +
   `drafts/PERIOD/data_note.md` (half page: sources, processing, AI/tool use).
8. dashboard: screenshots of every app page → `drafts/PERIOD/app_screens/`.
9. senior-mgmt: `review_v1.md` for the deck and the app (Cut / Fix / Challenge / Missing; slide count; APPROVE or REVISE for each).
10. Iterate: owners fix scripts, memos and app; the lead revises the deck; senior-mgmt re-reviews until both are APPROVED (max 3 rounds,
    then escalate the open disagreements to me).

## 3. Lead rules while the team works
- Don't do the analysts' number crunching or the dashboard's coding yourself. Every figure you write must come from saved outputs.
- Watch for duplicated work and stuck teammates; redirect early. Make sure cashflow and credit-risk agree on loss and
  break-even definitions before credit-risk computes multiples.
- Make sure the app and the deck use the same exhibit tables, so the same metric shows the same value.

## 4. Close out
1. Provenance check: every number in `deck.md` and `data_note.md` has a tag pointing to an existing file that contains it.
   Fix or cut any that fail.
2. Rerun every analyst script once from clean with `--period PERIOD` (outputs must be unchanged). Rerun the app tests.
3. Build `drafts/PERIOD/deck/deck.pdf` with `scripts/deck/build_deck_pdf.py --period PERIOD`, then
   `node scripts/deck/print_pdf.mjs drafts/PERIOD/deck/deck.html drafts/PERIOD/deck/deck.pdf`.
4. Append a JOURNAL.md entry for PERIOD:
   - the decisions;
   - what changed vs last month;
   - open disagreements;
   - new scripts and app changes;
   - data issues.
5. Shut down the teammates and clean up the team.
6. Tell me: the 3–5 headline decisions, where the deck is, how to open the app (`app/run.sh`), and anything you need from me.
