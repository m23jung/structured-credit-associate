#!/bin/sh
# Rebuild every processed table from data/raw. Download first with scripts/download_edgar.py.
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
$PY scripts/parse_servicer.py
$PY scripts/build_tables.py
$PY scripts/parse_prospectus.py
$PY scripts/parse_ratings.py
$PY scripts/validate.py
