"""API smoke + reconciliation: displayed values must equal the source CSVs. Run: .venv/bin/pytest app/tests -q"""
import json, math, sys
from pathlib import Path
import pandas as pd
import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "app/backend"))
import main  # noqa: E402
from labels import COL, FILE_DEFAULT  # noqa: E402

c = TestClient(main.app)
P = "2026-11"
proc = lambda f: pd.read_csv(ROOT / f"data/processed/{f}.csv")


def same(a, b):
    return (a is None and (b is None or (isinstance(b, float) and math.isnan(b)))) or math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-9)


def test_labels_hold_no_numbers():
    def walk(o):
        if isinstance(o, dict):
            [walk(v) for v in o.values()]
        elif isinstance(o, (list, tuple)):
            [walk(v) for v in o]
        else:
            assert not isinstance(o, (int, float)), f"numeric label value {o!r}"
    walk(COL); walk(FILE_DEFAULT)


@pytest.mark.parametrize("url", ["/api/meta", "/api/provenance", f"/api/portfolio?period={P}", f"/api/deals/2024-1?period={P}", f"/api/deals/2024-1/waterfall?period={P}",
    f"/api/deals/2024-1/servicer-report?period={P}", "/api/deals/2024-1/strats", f"/api/deals/2024-1/peers?period={P}", f"/api/positions/6?period={P}",
    f"/api/collateral?period={P}&history=true", "/api/glossary", f"/api/findings/{P}", "/api/data"])
def test_smoke(url):
    assert c.get(url).status_code == 200


def test_reload():
    assert c.post("/api/reload").json()["ok"]


def test_overview_position_matches_csv():
    r = {x["position"]: x for x in c.get(f"/api/portfolio?period={P}").json()["positions"]}
    src = proc("position_monthly").query("distribution_date.str[:7] == @P")
    for _, s in src.iterrows():
        for col in ["end_balance_held", "total_cash_received", "cum_cash_received", "credit_enhancement", "note_factor"]:
            assert same(r[s.position][col], s[col]), (s.position, col)


def test_overview_deal_snapshot_matches_csv():
    rows = c.get(f"/api/portfolio?period={P}").json()["deals"]
    src = proc("deal_monthly").query("distribution_date.str[:7] == @P").set_index("deal")
    for r in rows:
        for col in ["cnl_ratio", "dq_60_plus_pct", "extension_rate", "oc_pct", "annualized_net_loss_rate"]:
            assert same(r[col], src.loc[r["deal"], col])


def test_collateral_page_matches_csv():
    d = c.get(f"/api/collateral?period={P}&metric=cnl").json()
    src = proc("deal_monthly").set_index(["deal", "distribution_date"])
    for r in d["rows"][::25]:
        assert same(r["cnl_ratio"], src.loc[(r["deal"], r["distribution_date"]), "cnl_ratio"])


def test_deal_page_matches_csv():
    d = c.get(f"/api/deals/2024-1?period={P}").json()
    last = d["monthly"][-1]
    src = proc("deal_monthly").query("deal == '2024-1'").sort_values("distribution_date").iloc[-1]
    assert same(last["oc_amount"], src.oc_amount) and last["distribution_date"][:7] == P
    t = proc("deal_terms").set_index("deal").loc["2024-1"]
    assert same(d["terms"]["oc_target_pct"], t.oc_target_pct)


def test_waterfall_and_servicer_report_match_csv():
    w = c.get(f"/api/deals/2024-1/waterfall?period={P}").json()["deal"][0]
    src = proc("deal_monthly").query("deal == '2024-1' and distribution_date.str[:7] == @P").iloc[0]
    assert same(w["available_funds"], src.available_funds)
    sr = c.get(f"/api/deals/2024-1/servicer-report?period={P}").json()
    assert len(sr["rows"]) == len(main.S["servicer_long"].query("deal == '2024-1' and distribution_date.str[:7] == @P"))


def test_position_matches_csv():
    p = c.get(f"/api/positions/6?period={P}").json()["monthly"][-1]
    src = proc("position_monthly").query("position == 6").iloc[-1]
    assert same(p["cum_cash_received"], src.cum_cash_received)


def test_sparkline_cash_matches_csv():
    rows = c.get(f"/api/portfolio?period={P}").json()["monthly_cash"]
    src = proc("position_monthly").set_index(["position", "distribution_date"])
    assert rows and all(same(r["total_cash_received"], src.loc[(r["position"], r["distribution_date"]), "total_cash_received"]) for r in rows)


def test_shelf_page_removed_and_glossary_served():
    assert c.get(f"/api/shelf?period={P}").status_code == 404
    assert c.get("/api/glossary").json()["text"] == (ROOT / "docs/glossary.md").read_text()


def exhibits():
    return [e for r in c.get(f"/api/findings/{P}").json()["roles"].values() for e in (r or {}).get("exhibits", [])]


def test_every_exhibit_reachable_via_workpapers():
    """Workpapers renders every exhibit of every role; the API must return each exhibits.json entry once."""
    want = sum(len(json.loads(p.read_text())) for p in (ROOT / f"findings/{P}").glob("*/exhibits.json"))
    got = exhibits()
    assert len(got) == want and all("role" in e and "id" in e for e in got)
    assert len({(e["role"], e["id"]) for e in got}) == want


def test_placement_fields_pass_through_unchanged():
    """The app places exhibits only from the analysts' section/finding/priority/headline fields; the backend must not alter them."""
    for p in (ROOT / f"findings/{P}").glob("*/exhibits.json"):
        src = {e["id"]: e for e in json.loads(p.read_text())}
        for e in exhibits():
            if e["role"] == p.parent.name:
                for k in ("section", "finding", "priority", "headline", "step"):
                    assert e.get(k) == src[e["id"]].get(k), (e["id"], k)


def test_headline_exhibits_have_text_and_one_per_page_role():
    seen = {}
    for e in exhibits():
        if e.get("headline"):
            key = (e["role"], e.get("section"), e["scope"] if e.get("section") in ("deal", "position") else "")
            assert key not in seen, f"two headlines for {key}: {seen[key]} and {e['id']}"
            seen[key] = e["id"]
            assert e.get("takeaway") or (isinstance(e["rows"], list) and e["rows"]), e["id"]


def test_findings_table_matches_csv():
    roles = c.get(f"/api/findings/{P}").json()["roles"]
    checked = 0
    for role, r in roles.items():
        for e in (r or {}).get("exhibits", []):
            if isinstance(e["rows"], list) and e["rows"]:
                src = pd.read_csv(ROOT / f"findings/{P}/{role}/{e['table']}")
                assert len(src) == len(e["rows"])
                for col in [k for k, v in e["rows"][0].items() if isinstance(v, (int, float))]:
                    assert same(e["rows"][0][col], src.iloc[0][col]), (e["table"], col)
                    checked += 1
    if checked == 0:
        pytest.skip("no findings tables delivered yet")


def test_dq_bucket_pct_matches_csv():
    d = c.get(f"/api/collateral?period={P}").json()["rows"][-1]
    src = proc("deal_monthly").set_index(["deal", "distribution_date"]).loc[(d["deal"], d["distribution_date"])]
    for col in ["dq_31_60_pct", "dq_61_90_pct", "dq_91_plus_pct"]:
        assert same(d[col], src[col])
