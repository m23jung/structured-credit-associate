# EART Portfolio Performance Review

Monthly monitoring of a hypothetical portfolio of 7 positions in four Exeter Automobile Receivables Trust (subprime auto ABS) deals,
built from public SEC filings. Period shown: Nov-26 distribution (Oct-26 collections).

## Deliverables
- **IC deck:** [`drafts/2026-11/deck/deck.pdf`](drafts/2026-11/deck/deck.pdf). 6 core pages plus appendix.
- **Data, processing and AI note:** [`drafts/2026-11/data_note.pdf`](drafts/2026-11/data_note.pdf)
- **Monitoring web app:** `app/` (FastAPI + React). Portfolio → deal → position → servicer-report line.

## Run it
```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
app/run.sh                      # http://localhost:5173 (installs frontend packages on first run)
```
Rebuild the deck: `.venv/bin/python scripts/deck/build_deck_pdf.py --period 2026-11` writes `deck.html`; print it to PDF
from a browser at 1280×720 (the Playwright print helper is not in this repo).

## How it fits together
- `data/processed/`: tables parsed from the filings (`docs/data_dictionary.md`). Raw filings are not in the repo; re-download with
  `scripts/download_edgar.py` (needs your own SEC user agent), then `./scripts/run_pipeline.sh` (parse → build → validate).
- `scripts/analysis/<role>/`: collateral, cashflow and credit-risk analysis, rerun with `--period YYYY-MM`.
- `findings/<period>/<role>/`: each role's tables, exhibits and memo.
- Every number in the deck, app and memos is printed by a saved script and traceable to its table
  (`drafts/2026-11/deck/deck_provenance.csv`, `scripts/check_provenance.py`).
- `JOURNAL.md`: step-by-step project log. `CLAUDE.md`: the working rules for the AI agent team.
