#!/bin/sh
# Usage: scripts/analysis/collateral/run_all.sh YYYY-MM
# Order matters: 11 reads 09's table; 12 reads 05, 10; 13 (exhibits.json) runs last.; 14 adds its own exhibits after 13.
set -e
P=${1:?period YYYY-MM}
cd "$(dirname "$0")"
for s in 01_trends 02_benchmark 03_calendar 04_drivers 05_why_differ 06_runrates 07_lag_comparables 08_next6_reference 09_age_adjusted_shock 10_margin_seasonality 11_macro_context 12_explain_tables 13_exhibits 14_peer_bands; do
  ../../../.venv/bin/python $s.py --period "$P"
done
