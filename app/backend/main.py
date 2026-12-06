"""Read-only API over data/processed, data/static and findings/<period>/. Filters, selects, joins, reshapes. No metrics."""
import json, re, subprocess, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
try:
    from .labels import COL, FILE_DEFAULT
except ImportError:
    from labels import COL, FILE_DEFAULT

ROOT = Path(__file__).resolve().parents[2]
PROC, STATIC, FIND = ROOT / "data/processed", ROOT / "data/static", ROOT / "findings"
ROLES = ["collateral", "cashflow", "credit-risk"]
app = FastAPI(title="EART monitor")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
S: dict = {}


def clean(df: pd.DataFrame):
    """DataFrame -> JSON-safe records (NaN -> None)."""
    return json.loads(df.replace({np.nan: None, np.inf: None, -np.inf: None}).astype(object).where(df.notna(), None).to_json(orient="records"))


def load():
    S.clear()
    for f in PROC.glob("*.csv"):
        if f.stem not in ("servicer_long", "prospectus_tables_long"):
            S[f.stem] = pd.read_csv(f)
    S["positions"] = pd.read_csv(STATIC / "positions.csv")
    # long tables stay on disk-backed frames, filtered per request
    S["servicer_long"] = pd.read_csv(PROC / "servicer_long.csv")
    man = pd.read_csv(ROOT / "data/raw/manifest.csv")
    S["filings"] = {r.local_path: r.url for r in man.itertuples()}
    S["validation"] = run_validation()
    S["loaded_at"] = time.strftime("%Y-%m-%d %H:%M:%S")


def run_validation():
    """Parse the lead's scripts/validate.py output (display only)."""
    t = time.strftime("%Y-%m-%d %H:%M:%S")
    p = subprocess.run([sys.executable, str(ROOT / "scripts/validate.py")], capture_output=True, text=True, cwd=ROOT)
    checks = [{"status": "pass" if m.group(1) == "OK" else "fail", "name": m.group(2)}
              for m in re.finditer(r"^\s+(OK|FAIL)\s+(.*)$", p.stdout, re.M)]
    return {"run_at": t, "exit_code": p.returncode, "checks": checks, "output": p.stdout}


load()
POS_DEALS = sorted(S["positions"].deal.unique())


def upto(df, period, col="distribution_date"):
    return df[df[col].str[:7] <= period]


def at(df, period, col="distribution_date"):
    return df[df[col].str[:7] == period]


def filing_url(src):
    return S["filings"].get(str(src).replace("data/raw/", "")) if src else None


def with_url(df):
    if "source" in df:
        df = df.assign(filing_url=df.source.map(filing_url))
    return df


def periods():
    return sorted(S["deal_monthly"].distribution_date.str[:7].unique())


@app.post("/api/reload")
def reload():
    load()
    return {"ok": True, "loaded_at": S["loaded_at"]}


@app.get("/api/meta")
def meta():
    p = periods()
    avail = {pp: [r for r in ROLES if (FIND / pp / r / "exhibits.json").exists()] for pp in p}
    dm = S["deal_monthly"]
    last = dm.groupby("deal").agg(latest_distribution=("distribution_date", "max")).reset_index()
    terms = S["deal_terms"][["deal", "has_class_n", "cutoff_date"]]
    deals = last.merge(terms, on="deal", how="left")
    deals["portfolio"] = deals.deal.isin(POS_DEALS)
    lp = S["position_monthly"].sort_values("distribution_date").groupby("position").tail(1)
    lp = lp.assign(closed=lp.end_balance_held.eq(0) & lp.residual_cash_received.isna())
    closed = lp.groupby("deal").closed.all()
    deals["all_closed"] = deals.deal.map(closed).fillna(False).astype(bool)  # classification of reported balances, for chart legends
    pm = dm.sort_values("distribution_date").groupby("deal").tail(1)[["deal", "collection_period_end"]]
    deals = deals.merge(pm, on="deal")
    return {"periods": p, "latest": p[-1], "deals": clean(deals), "positions": clean(S["positions"]),
            "validation": {k: S["validation"][k] for k in ("run_at", "exit_code", "checks")}, "findings": avail,
            "loaded_at": S["loaded_at"],
            "period_dates": clean(dm.assign(period=dm.distribution_date.str[:7]).groupby("period").agg(distribution_date=("distribution_date", "max"), collection_period_end=("collection_period_end", "max")).reset_index())}


@app.get("/api/provenance")
def provenance():
    cols = {}
    for f, d in COL.items():
        nat, src = FILE_DEFAULT[f]
        cols[f] = {c: {"kind": k, "nature": n or nat, "desc": ds, "source": src} for c, (k, n, ds) in d.items()}
    return {"columns": cols, "filings": S["filings"]}


def pos_table(period):
    pm = at(S["position_monthly"], period)
    pos = S["positions"].merge(pm.drop(columns=["deal", "class"]), on="position", how="left")
    cus = S["deal_classes"].assign(**{"class": lambda d: d["class"]})[["deal", "class", "cusip"]]
    pos = pos.merge(cus, on=["deal", "class"], how="left")
    return pos


@app.get("/api/portfolio")
def portfolio(period: str):
    dm = at(S["deal_monthly"], period)
    dm = dm[dm.deal.isin(POS_DEALS)]
    return {"period": period, "positions": clean(pos_table(period)), "deals": clean(with_url(dm)),
            "monthly_cash": clean(last_n(S["position_monthly"], period)[["position", "distribution_date", "total_cash_received"]])}


def last_n(df, period, n=6):
    """The n latest distribution dates <= period per position (a selection for sparklines)."""
    return upto(df, period).sort_values("distribution_date").groupby("position").tail(n)


def ratings(deal):
    r = S["ratings_at_issuance"]
    return with_url(r[r.deal == deal])


@app.get("/api/deals/{deal}")
def deal_detail(deal: str, period: str):
    if deal not in set(S["deal_terms"].deal):
        raise HTTPException(404, "unknown deal")
    cm = upto(S["class_monthly"][S["class_monthly"].deal == deal], period)
    dm = upto(S["deal_monthly"][S["deal_monthly"].deal == deal], period)
    return {"deal": deal, "terms": clean(S["deal_terms"][S["deal_terms"].deal == deal])[0],
            "classes": clean(S["deal_classes"][S["deal_classes"].deal == deal]),
            "ratings": clean(ratings(deal)), "monthly": clean(with_url(dm)), "class_monthly": clean(cm),
            "positions": clean(pos_table(period).query("deal == @deal"))}


@app.get("/api/deals/{deal}/waterfall")
def waterfall(deal: str, period: str):
    return {"deal": clean(with_url(at(S["deal_monthly"].query("deal == @deal"), period))),
            "classes": clean(at(S["class_monthly"].query("deal == @deal"), period))}


@app.get("/api/deals/{deal}/servicer-report")
def servicer_report(deal: str, period: str):
    d = at(S["servicer_long"].query("deal == @deal"), period)
    url = filing_url(d.source.iloc[0]) if len(d) else None
    return {"rows": clean(d[["section", "line_id", "label", "column", "raw", "value", "unit"]]), "filing_url": url}


@app.get("/api/deals/{deal}/strats")
def strats(deal: str):
    return {"rows": clean(S["pool_strats"].query("deal == @deal")[["dimension", "bucket", "column", "raw", "value"]])}


@app.get("/api/deals/{deal}/peers")
def peers(deal: str, period: str):
    """Raw monthly series of all deals (the frontend picks metric and highlights this deal). Ranks come from analyst tables."""
    cols = ["deal", "distribution_date", "months_seasoned", "cnl_ratio", "annualized_net_loss_rate", "dq_60_plus_pct", "extension_rate"]
    return {"rows": clean(upto(S["deal_monthly"], period)[cols])}


@app.get("/api/positions/{pid}")
def position(pid: int, period: str):
    p = S["positions"].query("position == @pid")
    if p.empty:
        raise HTTPException(404, "unknown position")
    deal = p.deal.iloc[0]
    pm = upto(S["position_monthly"].query("position == @pid"), period)
    return {"position": clean(p)[0], "ratings": clean(ratings(deal).query("`class` == @p['class'].iloc[0].replace('Class ', '')")),
            "cusip": clean(pos_table(period).query("position == @pid")[["cusip"]])[0]["cusip"] if len(pos_table(period).query("position == @pid")) else None,
            "monthly": clean(pm), "deal_monthly": clean(upto(S["deal_monthly"].query("deal == @deal"), period))}


METRICS = {"cnl": ("cnl_ratio", "cnl"), "annualized_net_loss": ("annualized_net_loss_rate", None), "gross_co": ("annualized_gross_co_rate", None),
           "dq_31_plus": ("dq_31_plus_pct", None), "dq_60_plus": ("dq_60_plus_pct", None), "extension_rate": ("extension_rate", None),
           "recovery": ("cum_recovery_rate", None), "pool_factor": ("pool_factor", "pool_factor"), "excess_spread": ("excess_spread_annualized", None),
           "abs_speed": (None, "abs_speed")}


@app.get("/api/collateral")
def collateral(period: str, metric: str = "cnl", peers: bool = False, history: bool = False):
    col, hist = METRICS[metric]
    dm = upto(S["deal_monthly"], period)
    if not peers:
        dm = dm[dm.deal.isin(POS_DEALS)]
    cols = ["deal", "distribution_date", "months_seasoned", "dq_31_60", "dq_61_90", "dq_91_plus", "pool_beg", "extension_rate",
            "annualized_net_loss_rate", "excess_spread_annualized", "dq_31_plus_pct", "dq_60_plus_pct", "dq_31_60_pct", "dq_61_90_pct", "dq_91_plus_pct"] + ([col] if col else [])
    out = {"metric": metric, "column": col, "rows": clean(dm[list(dict.fromkeys(cols))].assign(portfolio=dm.deal.isin(POS_DEALS))),
           "strats": clean(S["pool_strats"][S["pool_strats"].deal.isin(POS_DEALS) & ~S["pool_strats"].dimension.eq("Composition")][["deal", "dimension", "bucket", "column", "value"]]),
           "history": []}
    if history and hist:
        sp = S["static_pool"].query("metric == @hist and is_latest")
        out["history"] = clean(sp[["securitization", "months_seasoned", "value"]])
        t = FIND / period / "collateral/tables/curve_cnl_by_age.csv"  # analyst-computed Annex A min/median/max by age
        if metric == "cnl" and t.exists():
            b = pd.read_csv(t)[["months_seasoned", "annexa_cnl_p10", "annexa_cnl_median", "annexa_cnl_p90"]].drop_duplicates("months_seasoned")
            out["band"] = clean(b)
            out["band_src"] = "findings/%s/collateral/tables/curve_cnl_by_age.csv: annexa_cnl_p10/median/p90 (scripts/analysis/collateral/02_benchmark.py)" % period
    return out


@app.get("/api/table/{role}/{name}")
def table(role: str, name: str, period: str):
    """Read-only passthrough of one analyst findings table."""
    if role not in ROLES or not re.fullmatch(r"[\w\-]+", name):
        raise HTTPException(404, "unknown table")
    t = FIND / period / role / "tables" / f"{name}.csv"
    return {"rows": clean(pd.read_csv(t)) if t.exists() else None}


@app.get("/api/rank")
def rank(period: str):
    """Analyst percentile table passthrough (collateral rank_move_summary)."""
    t = FIND / period / "collateral/tables/rank_move_summary.csv"
    return {"rows": clean(pd.read_csv(t)) if t.exists() else None}


@app.get("/api/glossary")
def glossary():
    """docs/glossary.md verbatim (lead-owned text)."""
    return {"text": (ROOT / "docs/glossary.md").read_text()}


def read_tbl(p: Path):
    try:
        return clean(pd.read_csv(p))
    except Exception as e:  # pending / malformed -> reported to the UI, never crashes
        return {"error": str(e)}


def findings(period: str, scope: str | None = None):
    """exhibits.json + tables + memo per role. scope filters exhibits (None = all, 'portfolio' = portfolio scope)."""
    roles = {}
    for r in ROLES:
        d = FIND / period / r
        ex_p = d / "exhibits.json"
        if not ex_p.exists():
            roles[r] = None
            continue
        try:
            ex = json.loads(ex_p.read_text())
        except Exception as e:
            roles[r] = {"error": f"malformed exhibits.json: {e}", "exhibits": [], "memo": None}
            continue
        out = []
        for e in ex:
            if scope and e.get("scope") != scope:
                continue
            t = d / e.get("table", "")
            e = {**e, "role": r}
            if (d / e.get("table", "")).is_file():
                e["rows"] = read_tbl(t)
            else:
                e["rows"] = None  # pending
            out.append(e)
        memo = d / "memo.md"
        roles[r] = {"exhibits": out, "memo": memo.read_text() if memo.exists() else None}
    return {"period": period, "roles": roles}


@app.get("/api/findings/{period}")
def findings_api(period: str):
    return findings(period)


@app.get("/api/data")
def data_page():
    mf = S["filings"]
    files = [{"file": k, "rows": int(len(v)), "columns": int(len(v.columns))} for k, v in S.items() if isinstance(v, pd.DataFrame)]
    dm = S["deal_monthly"].groupby("deal").agg(latest_distribution=("distribution_date", "max"), source=("source", "last")).reset_index()
    return {"validation": S["validation"], "files": files, "freshness": clean(with_url(dm)), "loaded_at": S["loaded_at"],
            "periods_with_findings": {p: [r for r in ROLES if (FIND / p / r / "exhibits.json").exists()] for p in sorted(x.name for x in FIND.glob("*") if x.is_dir())}}
