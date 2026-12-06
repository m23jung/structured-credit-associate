#!/bin/bash
# Run all credit-risk scripts in dependency order (03 needs 04's ratings table; 05 needs 01; 06 needs 02-05; 07 needs 06).
# Usage: scripts/analysis/credit-risk/run_all.sh YYYY-MM
set -euo pipefail
P=${1:?usage: run_all.sh YYYY-MM}
D="$(cd "$(dirname "$0")" && pwd)"
PY="$D/../../../.venv/bin/python"
for s in 01_position_status 02_structural_protection 04_ratings 03_loss_coverage 05_concentration 06_watchlist 07_dashboard_summary 08_view_tables 09_recovery_sensitivity_calls; do
  "$PY" "$D/$s.py" --period "$P"
done
