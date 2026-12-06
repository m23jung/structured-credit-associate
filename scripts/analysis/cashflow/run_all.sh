#!/usr/bin/env bash
# Runs the cashflow analyst scripts in dependency order. Usage: scripts/analysis/cashflow/run_all.sh YYYY-MM
set -euo pipefail
P="${1:?period YYYY-MM}"
cd "$(dirname "$0")"
PY=../../../.venv/bin/python
for s in 01_backtest 07_hindcast 02_loss_curves 10_near_term_check 03_projections 04_breakeven 08_lag_check 09_residual_tables 11_collateral_outlook 12_calibration_effect 13_recovery_stress_sensitivity 05_exhibits 06_memo; do
  echo "== $s"; $PY $s.py --period "$P" > /dev/null
done
echo "cashflow run_all complete for $P"
