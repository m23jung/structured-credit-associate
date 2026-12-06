"""Turn servicer_long.csv into analysis-ready tables and run reconciliation checks.

Usage:  python3 scripts/build_tables.py
Output (data/processed/):
  deal_monthly.csv   one row per deal x distribution date: collateral + structure metrics
  class_monthly.csv  one row per deal x distribution date x note class: balances, interest, credit enhancement
  position_monthly.csv  one row per portfolio position x distribution date (holdings from data/static/positions.csv)
Exits non-zero if any reconciliation check fails.
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

PROC = Path(__file__).resolve().parent.parent / "data" / "processed"
CLASSES = ["Class A-1", "Class A-2", "Class A-3", "Class B", "Class C", "Class D", "Class E"]

# metric name -> (section prefix, label regex, column). Mapped by label because line ids shift
# between template versions (a reserve-account line was added in Aug 2026).
DEAL_METRICS = {
    "pool_beg":              ("RECEIVABLES", r"^beginning of period aggregate", "value"),
    "collections":           ("RECEIVABLES", r"^collections on receivables", "value"),
    "interest_and_fees":     ("RECEIVABLES", r"^less amounts allocable to interest", "value"),
    "principal_collections": ("RECEIVABLES", r"^total cash principal", "value"),
    "gross_chargeoffs":      ("RECEIVABLES", r"^receivables becoming liquidated", "value"),
    "repurchases":           ("RECEIVABLES", r"^receivables becoming purchased", "value"),
    "other_adjustments":     ("RECEIVABLES", r"^other receivables adjustments", "value"),
    "pool_end":              ("RECEIVABLES", r"^end of period aggregate", "value"),
    "pool_factor":           ("RECEIVABLES", r"^pool factor", "value"),
    "available_funds":       ("RECONCILIATION OF COLLECTION", r"^total available funds", "value"),
    "servicing_fee":         ("RECONCILIATION OF COLLECTION", r"^base servicing fee", "value"),
    "principal_payment":     ("RECONCILIATION OF COLLECTION", r"^principal payment amount", "value"),
    "reserve_deposit":       ("RECONCILIATION OF COLLECTION", r"^to the reserve account", "value"),
    "residual_cash":         ("RECONCILIATION OF COLLECTION", r"^to the certificateholders", "value"),
    "class_n_reserve_deposit": ("RECONCILIATION OF COLLECTION", r"^to the class n reserve account", "value"),
    "reserve_required":      ("RECONCILIATION OF RESERVE", r"^specified reserve balance", "value"),
    "reserve_end":           ("RECONCILIATION OF RESERVE", r"^end of period reserve account balance", "value"),
    "reserve_draw":          ("RECONCILIATION OF RESERVE", r"^reserve account draw amount", "value"),
    "oc_target":             ("OVERCOLLATERALIZATION", r"^target overcollateralization", "value"),
    "notes_end":             ("OVERCOLLATERALIZATION", r"^end of period note balance", "value"),
    "oc_amount":             ("OVERCOLLATERALIZATION", r"^overcollateralization amount", "value"),
    "oc_pct":                ("OVERCOLLATERALIZATION", r"^overcollateralization percentage", "value"),
    "avg_loan_balance":      ("STATISTICAL", r"^average principal balance", "Current"),
    "wa_apr":                ("STATISTICAL", r"^weighted average apr", "Current"),
    "wa_remaining_term":     ("STATISTICAL", r"^weighted average remaining term", "Current"),
    "num_loans":             ("STATISTICAL", r"^number of receivables", "Current"),
    "net_liquidation_proceeds": ("CUMULATIVE NET LOSS", r"^net liquidation proceeds", "value"),
    "net_losses":            ("CUMULATIVE NET LOSS", r"^net losses during period", "value"),
    "cum_net_losses":        ("CUMULATIVE NET LOSS", r"^net losses since cutoff", "value"),
    "cnl_ratio":             ("CUMULATIVE NET LOSS", r"^cumulative net loss ratio", "value"),
    "dq_31_60":              ("DELINQUENCY", r"^31 60 days", "Dollars"),
    "dq_61_90":              ("DELINQUENCY", r"^61 90 days", "Dollars"),
    "dq_91_120":             ("DELINQUENCY", r"^91 120 days", "Dollars"),
    "dq_120_plus":           ("DELINQUENCY", r"^over 120 days", "Dollars"),
    "dq_over_90":            ("DELINQUENCY", r"^over 90 days", "Dollars"),  # older template: one 91+ bucket
    "dq_31_plus":            ("DELINQUENCY", r"^total$", "Dollars"),
    "dq_60_plus":            ("DELINQUENCY", r"more than 60 days delinquent", "value"),
    "dq_rate":               ("DELINQUENCY", r"^delinquency rate", "value"),
    "dq_trigger":            ("DELINQUENCY", r"^delinquency trigger$", "value"),
    "dq_trigger_hit":        ("DELINQUENCY", r"^delinquency trigger occurred", "value"),
    "extended":              ("EXTENSIONS", r"^principal balance of receivables extended", "value"),
    "extension_rate":        ("EXTENSIONS", r"^extension rate", "value"),
}
OPTIONAL = {"dq_91_120", "dq_120_plus", "dq_over_90", "class_n_reserve_deposit"}
BLANK_OK = {"reserve_deposit"}  # printed blank in two 2022-1 reports -> None  # template-dependent; dq_91_plus is always filled

CLASS_METRICS = {  # columns of section II, one per class
    "original_balance": r"^original note balance", "beg_balance": r"^beginning of period notes balance",
    "end_balance": r"^end of period note balance", "note_factor": r"^note pool factor",
}
ALLOC = r"allocation of principal|optional purchase payment"  # section II lines that pay principal


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def main():
    reports, meta = defaultdict(list), {}
    for r in csv.DictReader(open(PROC / "servicer_long.csv")):
        key = (r["deal"], r["distribution_date"])
        reports[key].append(r)
        meta[key] = {k: r[k] for k in ("collection_period_end", "months_seasoned", "closing_date",
                                       "original_pool_balance", "source")}

    deal_rows, class_rows, fails = [], [], []
    for key in sorted(reports):
        rows = reports[key]

        def pick(section, pattern, column, optional=False):
            hits = [r for r in rows if r["section"].startswith(section) and r["column"] == column
                    and re.search(pattern, norm(r["label"]))]
            if optional and not hits:
                return None
            if len(hits) != 1:
                fails.append(f"{key}: {pattern!r} matched {len(hits)} rows")
                return None
            h = hits[0]
            if h["unit"] == "blank":
                if section_metric_ok(pattern):
                    return None
                fails.append(f"{key}: {pattern!r} is blank")
                return None
            return float(h["value"]) if h["value"] else h["raw"]

        m = meta[key]
        d = {"deal": key[0], "distribution_date": key[1], **{k: m[k] for k in m if k != "source"}}
        section_metric_ok = lambda pattern: any(DEAL_METRICS[b][1] == pattern for b in BLANK_OK)
        d.update({name: pick(*spec, optional=name in OPTIONAL) for name, spec in DEAL_METRICS.items()})
        if d["dq_91_120"] is not None and d["dq_120_plus"] is None:
            # 2023-4's first report prints the over-120 row with only "0.00%" (blank $); treat as $0.
            # The dq-buckets-sum-to-total check below confirms it.
            pct_only = [r for r in rows if r["section"].startswith("DELINQUENCY") and norm(r["label"]) == "over 120 days"]
            if len(pct_only) == 1 and pct_only[0]["value"] != "" and float(pct_only[0]["value"]) == 0:
                d["dq_120_plus"] = 0.0
        split = d["dq_91_120"] is not None and d["dq_120_plus"] is not None
        if split == (d["dq_over_90"] is not None):
            fails.append(f"{key}: expected either 91-120/over-120 buckets or one over-90 bucket")
        d["dq_91_plus"] = d["dq_91_120"] + d["dq_120_plus"] if split else d["dq_over_90"]
        oc_label = next(r["label"] for r in rows if r["section"].startswith("OVERCOLLAT") and r["label"].startswith("(i)"))
        d["oc_target_pct_spec"] = float(re.search(r"([\d.]+)%", oc_label)[1]) / 100
        d["source"] = m["source"]

        # class table: section II columns + section III interest rows
        note_interest = 0.0
        senior = 0.0  # cumulative end balance of this class and everything senior to it
        # 2026+ deals add a Class N note, paid from excess cash ahead of the certificates (outside the OC test)
        has_n = any(r["column"] == "Class N" for r in rows if r["section"].startswith("NOTE BALANCE"))
        class_n_cash = None
        for c in CLASSES + (["Class N"] if has_n else []):
            cr = {"deal": key[0], "distribution_date": key[1], "class": c}
            cr.update({k: pick("NOTE BALANCE", p, c) for k, p in CLASS_METRICS.items()})
            cr["principal_paid"] = sum(float(r["value"]) for r in rows if r["section"].startswith("NOTE BALANCE")
                                       and r["column"] == c and re.search(ALLOC, norm(r["label"])))
            irow = {r["column"]: r for r in rows if r["section"].startswith("CALCULATION OF INTEREST") and r["label"] == c}
            cr["coupon"] = float(irow["Rate"]["value"])
            cr["interest_paid"] = float(irow["Interest"]["value"])  # "Calculated Interest" due this period
            cr["interest_carryover"] = float(irow["Carryover"]["value"])  # unpaid interest from prior periods
            if c == "Class N":
                cr["credit_enhancement"] = None  # not covered by pool OC; repaid from excess cash
                class_n_cash = cr["interest_paid"] + cr["principal_paid"] + (d["class_n_reserve_deposit"] or 0)
                class_rows.append(cr)
                continue
            note_interest += cr["interest_paid"]
            senior += cr["end_balance"]
            # hard credit enhancement = (pool + reserve - this class and all senior notes) / pool
            cr["credit_enhancement"] = (d["pool_end"] + d["reserve_end"] - senior) / d["pool_end"]
            class_rows.append(cr)

        # derived collateral metrics (annualized = monthly x 12, on beginning-of-period pool)
        b = d["pool_beg"]
        d["note_interest"] = note_interest  # classes A-E only
        d["class_n_cash"] = class_n_cash  # Class N interest + principal + N reserve deposit (2026+ deals), else blank
        d["residual_plus_class_n_cash"] = d["residual_cash"] + (class_n_cash or 0)
        d["annualized_net_loss_rate"] = d["net_losses"] / b * 12
        d["annualized_gross_co_rate"] = d["gross_chargeoffs"] / b * 12
        d["dq_31_plus_pct"] = d["dq_31_plus"] / d["pool_end"]
        d["dq_60_plus_pct"] = d["dq_60_plus"] / d["pool_end"]
        for k in ("dq_31_60", "dq_61_90", "dq_91_plus"):  # bucket shares, same basis as dq_31_plus_pct
            d[k + "_pct"] = None if d[k] is None else d[k] / d["pool_end"]
        # ponytail: excess spread approx = (|interest & fees| (reported negative) - servicing fee - note interest) / pool, annualized;
        # ignores small trustee/other fees
        d["excess_spread_annualized"] = (abs(d["interest_and_fees"]) - d["servicing_fee"] - note_interest) / b * 12
        deal_rows.append(d)

    # cumulative recovery rate per deal, and month-over-month checks
    by_deal = defaultdict(list)
    for d in deal_rows:
        by_deal[d["deal"]].append(d)
    for deal, ds in by_deal.items():
        cum_co = cum_rec = 0.0
        prev = None
        for d in ds:
            cum_co += d["gross_chargeoffs"]
            cum_rec += d["net_liquidation_proceeds"]
            d["cum_gross_chargeoffs"] = cum_co
            d["cum_recovery_rate"] = cum_rec / cum_co if cum_co else None
            if prev:
                check(fails, d, "pool_beg == prior pool_end", d["pool_beg"], prev["pool_end"])
                check(fails, d, "months_seasoned +1", int(d["months_seasoned"]), int(prev["months_seasoned"]) + 1)
                check(fails, d, "cum_net_losses rolls forward", d["cum_net_losses"], prev["cum_net_losses"] + d["net_losses"])
            prev = d

    # within-month reconciliation checks
    cls = {(c["deal"], c["distribution_date"], c["class"]): c for c in class_rows}
    for d in deal_rows:
        check(fails, d, "pool roll-forward", d["pool_end"], d["pool_beg"] - d["principal_collections"]
              - d["gross_chargeoffs"] - d["repurchases"] - d["other_adjustments"])
        check(fails, d, "net losses = chargeoffs - net recoveries", d["net_losses"],
              d["gross_chargeoffs"] - d["net_liquidation_proceeds"])
        check(fails, d, "CNL ratio = cum net losses / original pool", d["cnl_ratio"],
              d["cum_net_losses"] / float(d["original_pool_balance"]), tol=0.0001)
        notes = sum(cls[(d["deal"], d["distribution_date"], c)]["end_balance"] for c in CLASSES)
        check(fails, d, "class balances sum to note total", notes, d["notes_end"])
        check(fails, d, "OC = pool - notes", d["oc_amount"], d["pool_end"] - d["notes_end"])
        parts = [d["dq_31_60"], d["dq_61_90"], d["dq_91_plus"]]
        check(fails, d, "dq buckets sum to total", d["dq_31_plus"], None if None in parts else sum(parts))

    for c in class_rows:
        check(fails, {"deal": c["deal"], "distribution_date": c["distribution_date"]}, f"{c['class']} balance roll-forward",
              c["end_balance"], c["beg_balance"] - c["principal_paid"])
        if c["interest_carryover"]:
            fails.append(f"{c['deal']} {c['distribution_date']} {c['class']}: interest carryover {c['interest_carryover']:,.2f}")

    position_rows = positions(deal_rows, class_rows)
    write(PROC / "deal_monthly.csv", deal_rows)
    write(PROC / "class_monthly.csv", class_rows)
    write(PROC / "position_monthly.csv", position_rows)
    print(f"{len(deal_rows)} deal-months, {len(class_rows)} class-months, {len(position_rows)} position-months -> {PROC}")
    if fails:
        print(f"{len(fails)} CHECK FAILURES:", *fails[:30], sep="\n  ")
        sys.exit(1)
    print("All reconciliation checks passed.")


def positions(deal_rows, class_rows):
    """Scale deal/class cash flows to the holdings in data/static/positions.csv.
    Assumes each position has been held since the deal closed (the portfolio is hypothetical)."""
    held = list(csv.DictReader(open(PROC.parent / "static" / "positions.csv")))
    cls = {(c["deal"], c["class"]): [] for c in class_rows}
    for c in class_rows:
        cls[(c["deal"], c["class"])].append(c)
    out = []
    for p in held:
        cum = 0.0
        if p["class"] == "Residual":
            share = float(p["residual_share"])
            for d in (d for d in deal_rows if d["deal"] == p["deal"]):
                cash = share * d["residual_cash"]
                cum += cash
                out.append({"position": p["position"], "deal": p["deal"], "class": p["class"],
                            "distribution_date": d["distribution_date"], "months_seasoned": d["months_seasoned"],
                            "share_of_class": share, "residual_cash_received": cash, "total_cash_received": cash,
                            "cum_cash_received": cum})
            continue
        rows = cls[(p["deal"], p["class"])]
        share = float(p["face_held_usd"]) / rows[0]["original_balance"]
        for c in rows:
            cash = share * (c["principal_paid"] + c["interest_paid"])
            cum += cash
            out.append({"position": p["position"], "deal": p["deal"], "class": p["class"],
                        "distribution_date": c["distribution_date"],
                        "months_seasoned": next(d["months_seasoned"] for d in deal_rows
                                                if d["deal"] == c["deal"] and d["distribution_date"] == c["distribution_date"]),
                        "share_of_class": share, "face_held": float(p["face_held_usd"]),
                        "beg_balance_held": share * c["beg_balance"], "principal_received": share * c["principal_paid"],
                        "interest_received": share * c["interest_paid"], "end_balance_held": share * c["end_balance"],
                        "note_factor": c["note_factor"], "coupon": c["coupon"],
                        "credit_enhancement": c["credit_enhancement"], "total_cash_received": cash,
                        "cum_cash_received": cum})
    return out


def check(fails, d, name, got, expected, tol=1.0):
    if got is None or expected is None:
        return  # a missing input was already reported as a failed pick
    if abs(got - expected) > tol:
        fails.append(f"{d['deal']} {d['distribution_date']} {name}: {got:,.2f} vs {expected:,.2f}")


def write(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
