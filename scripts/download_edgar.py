"""Download raw SEC EDGAR filings for the Exeter trusts in the portfolio.

Usage:
    SEC_USER_AGENT="Your Name your@email.com" python3 scripts/download_edgar.py [--abs-ee] [--shelf]

--shelf  also download the other Exeter (EART) deals from 2022 on, as a peer benchmark.
         Peers get only their monthly 10-Ds and final prospectus (424B5).

SEC requires a declared name + email User-Agent (https://www.sec.gov/os/accessing-edgar-data).
Output: data/raw/EART_<deal>/<filing date>_<form>_<accession>/<files>, plus data/raw/manifest.csv.
Re-running skips files already downloaded.
"""
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEALS = ["2024-1", "2024-2", "2024-5", "2025-1"]  # the portfolio
PEER_FORMS = {"10-D", "10-D/A", "424B5"}
PEER_FROM_YEAR = 2022
RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
UA = os.environ.get("SEC_USER_AGENT") or sys.exit("Set SEC_USER_AGENT='Your Name your@email.com' first")
# ponytail: ABS-EE loan-level XML is GBs across all months; opt in with --abs-ee when needed
SKIP_FORMS = set() if "--abs-ee" in sys.argv else {"ABS-EE", "ABS-EE/A"}


def get(url, stream=False):
    time.sleep(0.12)  # SEC fair-access limit: 10 requests/second
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(6):
        try:
            r = urllib.request.urlopen(req, timeout=120)
            return r if stream else r.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            # retry rate limits, transient server errors (502/503/504) and network drops; fail on 404 etc.
            code = getattr(e, "code", None)
            if (code is None or code == 429 or code >= 500) and attempt < 5:
                print(f"    retry {attempt + 1} after {e} ({url})", flush=True)
                time.sleep(5 * 2 ** attempt)
                continue
            raise


def find_ciks():
    """CIK of every 'Exeter Automobile Receivables Trust yyyy-n', cached after the first lookup."""
    cache = RAW / "eart_ciks.json"
    if not cache.exists():
        prefix, ciks = "EXETER AUTOMOBILE RECEIVABLES TRUST ", {}
        print("Looking up CIKs in SEC cik-lookup-data.txt (large file, one-time)...")
        with get("https://www.sec.gov/Archives/edgar/cik-lookup-data.txt", stream=True) as r:
            for raw in r:
                name, _, cik = raw.decode("latin-1").strip().rstrip(":").rpartition(":")
                name = name.strip().upper()
                if name.startswith(prefix) and re.fullmatch(r"\d{4}-\d+", name[len(prefix):]):
                    ciks[name[len(prefix):]] = int(cik)
        cache.write_text(json.dumps(dict(sorted(ciks.items())), indent=2))
    ciks = json.loads(cache.read_text())
    missing = set(DEALS) - set(ciks)
    if missing:
        sys.exit(f"CIK not found for {missing}; check names on EDGAR company search")
    return ciks


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    all_ciks = find_ciks()
    shelf = "--shelf" in sys.argv
    ciks = {d: c for d, c in all_ciks.items()
            if d in DEALS or (shelf and int(d[:4]) >= PEER_FROM_YEAR)}
    manifest, failed = [], []
    for deal, cik in ciks.items():
        peer = deal not in DEALS
        deal_dir = RAW / f"EART_{deal}"
        deal_dir.mkdir(exist_ok=True)
        try:
            sub = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        except urllib.error.URLError as e:
            failed.append(f"{deal} filing list: {e}")
            continue
        (deal_dir / "submissions.json").write_bytes(sub)
        recent = json.loads(sub)["filings"]["recent"]
        filings = [dict(zip(recent, vals)) for vals in zip(*recent.values())]
        print(f"{deal} (CIK {cik}): {len(filings)} filings")
        for f in filings:
            form, acc = f["form"], f["accessionNumber"]
            if form in SKIP_FORMS or (peer and form not in PEER_FORMS):
                continue
            acc_nd = acc.replace("-", "")
            fdir = deal_dir / f"{f['filingDate']}_{form.replace('/', '-')}_{acc}"
            fdir.mkdir(exist_ok=True)
            base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc_nd}"
            done = fdir / "_index.json"  # written only after all of the filing's files are saved
            try:
                idx = done.read_bytes() if done.exists() else get(f"{base}/index.json")
            except urllib.error.URLError as e:
                failed.append(f"{deal} {acc} index: {e}")
                continue
            items = json.loads(idx)["directory"]["item"]
            complete = True
            for it in items:
                name = it["name"]
                # skip EDGAR's own index pages and the full-submission .txt (duplicates the docs)
                if "-index" in name or name == f"{acc}.txt" or it.get("type") == "folder.gif":
                    continue
                out = fdir / name
                if not out.exists():
                    tmp = out.with_name(out.name + ".part")  # rename only when complete, so a crash leaves no truncated file
                    try:
                        tmp.write_bytes(get(f"{base}/{name}"))
                    except urllib.error.URLError as e:
                        failed.append(f"{deal} {name}: {e}")
                        complete = False
                        continue
                    tmp.rename(out)
                manifest.append([deal, cik, form, f["filingDate"], f.get("reportDate", ""), acc,
                                 f.get("primaryDocument", ""), name, str(out.relative_to(RAW)), f"{base}/{name}"])
            if complete:
                done.write_bytes(idx)
            print(f"  {f['filingDate']} {form:8} {len(items)} items{'' if complete else '  INCOMPLETE'}", flush=True)
        if not any(f["form"].startswith("424B") for f in filings):
            print(f"  NOTE: no 424B prospectus under {deal}'s CIK; it may be filed under the depositor")
    with open(RAW / "manifest.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["deal", "cik", "form", "filing_date", "report_date", "accession",
                    "primary_document", "file", "local_path", "url"])
        w.writerows(manifest)
    print(f"Done: {len(manifest)} files listed in {RAW / 'manifest.csv'}")
    if failed:
        print(f"{len(failed)} downloads FAILED (rerun the same command to fetch only what is missing):", *failed, sep="\n  ")
        sys.exit(1)


if __name__ == "__main__":
    main()
