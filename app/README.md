# EART Portfolio Monitor (display-only, v2)

Read-only FastAPI backend over `data/processed/`, `data/static/` and `findings/<period>/`, plus a React/Vite/Recharts
frontend. It computes nothing: it filters, selects, joins and reshapes. New metrics belong in analyst scripts.

    app/run.sh            # backend :8000 + frontend :5173 -> http://localhost:5173
    curl -X POST localhost:8000/api/reload   # after re-running the pipeline (also re-runs validation)

Pages: Monitor `/`, Explain `/explain`, Outlook `/outlook`, Deals `/deals/:deal` (4 tabs), Positions `/positions/:id`,
Workpapers `/workpapers` (every exhibit, filter by role/scope/nature), Data `/data`, plus the Glossary panel (`docs/glossary.md`).

Placement is driven only by the analysts' exhibit fields: `section`, `finding` (explain), `step` (outlook, 1-3), `priority`
(1 main, 2 supporting, 3+ detail), `headline` (page sentence). A missing field shows "Pending"; no `section` = Workpapers only.
Visual grammar: fixed deal colours in `theme.ts` (shared with deck PNGs), <= 3 series per chart (else small multiples; `facet=col`
forces them), peers grey, status/call chips. Every number is a `Num` with a provenance hover; estimates are italic with an E badge.

Tests: `.venv/bin/pytest app/tests -q` (API smoke, reconciliation to source CSVs, every exhibit reachable, placement pass-through).

Dev-only (Playwright; also checks <= 3 series and no raw legend names, exits non-zero on failure):

    node app/tools/shots.mjs 2026-11         # -> drafts/2026-11/app_screens/ (clears old PNGs)
    node app/tools/deck_charts.mjs 2026-11   # -> drafts/2026-11/deck_charts/ (exhibits with "deck": true)
