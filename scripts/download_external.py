"""Download approved external macro series (public FRED CSVs, no API key) into data/external/.

Usage: .venv/bin/python scripts/download_external.py
Approved by the user on 2026-12-05 (dashboard v2 decision 4). Series:
  CUSR0000SETA02  CPI-U: used cars and trucks, seasonally adjusted (BLS via FRED). Drives recoveries.
  UNRATE          US unemployment rate, seasonally adjusted, % (BLS via FRED). Drives defaults.
Writes data/external/<SERIES>.csv (date, value) and data/external/manifest.csv (series, url, rows, first, last, downloaded_at).
Raw values are kept as published (UNRATE in percent points, CPI as an index). Analysts transform them in their own scripts.
"""
import csv
import io
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "external"
SERIES = {
    "CUSR0000SETA02": "CPI-U used cars and trucks, SA, index 1982-84=100",
    "UNRATE": "Unemployment rate, SA, percent",
}
URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    for sid, desc in SERIES.items():
        url = URL.format(sid)
        req = urllib.request.Request(url, headers={"User-Agent": "eart-portfolio-monitor/1.0"})
        text = urllib.request.urlopen(req, timeout=60).read().decode()
        rows = [r for r in csv.reader(io.StringIO(text))][1:]
        rows = [(d, v) for d, v in rows if v not in ("", ".")]
        assert rows, f"{sid}: no data"
        with open(OUT / f"{sid}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "value"])
            w.writerows(rows)
        manifest.append([sid, desc, url, len(rows), rows[0][0], rows[-1][0],
                         datetime.now(timezone.utc).strftime("%Y-%m-%d")])
        print(f"wrote data/external/{sid}.csv ({len(rows)} rows, {rows[0][0]} to {rows[-1][0]})")
    with open(OUT / "manifest.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["series", "description", "url", "rows", "first", "last", "downloaded_on"])
        w.writerows(manifest)
    print("wrote data/external/manifest.csv")


if __name__ == "__main__":
    main()
