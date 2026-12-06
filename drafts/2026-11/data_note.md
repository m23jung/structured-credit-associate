# Data, processing and AI use

EART Portfolio Performance Review · Nov-26 distribution (Oct-26 collections)

**Data sources.** All public. From SEC EDGAR, for Exeter Automobile Receivables Trust:
- monthly servicer reports (Form 10-D) for our 4 deals and 21 Exeter peer deals, 777 deal-months; [src: data/processed/deal_monthly.csv]
- final prospectuses (424B5): deal terms, note classes, pool composition at cutoff, and the Annex A loss history of earlier Exeter deals (the same-age benchmark);
- ratings free-writing prospectuses: initial ratings only.

From FRED: used-car prices and unemployment, used as context only (proxy, not a driver). There are no market prices, so there are no marks or P&L.

**Processing.** One rerunnable pipeline downloads, parses, builds and validates the data. Cross-source checks tie prospectus terms to servicer reports, roll balances forward month to month, and match Annex A to the servicer reports at the same age; all pass this period. Deals are compared at the same months since cutoff before calendar time, and seasonal moves are read year on year.

**Method.** A waterfall model runs each deal forward. It was first back-tested from closing on actual collections and reproduces reported note balances, OC and residual cash. The expected case is the recent loss pace with one correction factor from a back-test on 2022–23 deals; it predicts 1.01x actual 6-month losses leaving each deal out. [src: scripts/analysis/cashflow/07_hindcast.py → findings/2026-11/cashflow/tables/hindcast_credibility.csv] Downside and severe are judgement stresses on top; the recovery stress is harsher than Exeter's history. Each number is labelled reported, estimate (italic) or proxy.

**AI and tool use.** The work was done with an AI agent team in Claude Code: a lead session, three analysts (collateral, cashflow, credit risk), a dashboard engineer and a senior reviewer. Tools: Python and pandas for the pipeline and analysis, FastAPI and React for the web app, and Playwright to print the deck and these notes to PDF. One rule governed the team: every number is printed by a saved, rerunnable script and cited to its table; the deck and the app only display saved outputs. An automated check confirms each cited number exists in its source. I set the scope, approved the app spec and every rule change, and made the calls.
