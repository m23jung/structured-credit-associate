"""Shared waterfall engine and loaders for the cashflow analyst scripts (import as `from common import *`).

Reads only data/processed and data/static. Money in USD, rates as fractions.
Waterfall order (per servicer reports, all EART deals 2022-1..2026-4):
  fees (base servicing, recovery fees, fee pass-through, trustee/misc) -> interest class group A (A-1..A-3), parity A,
  interest B, parity A+B, ..., interest E, parity A..E -> reserve deposit -> regular principal (to the OC target,
  sequential) -> residual (after Class N for 2026-1+).
"""
import argparse
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
PROC = ROOT / "data" / "processed"
STATIC = ROOT / "data" / "static"


def args_period():
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", required=True, help="YYYY-MM (month of the distribution date)")
    return ap.parse_args().period


def out_dir(period):
    d = ROOT / "findings" / period / "cashflow" / "tables"
    d.mkdir(parents=True, exist_ok=True)
    return d


def save(df, period, name):
    p = out_dir(period) / name
    df.to_csv(p, index=False)
    print("wrote", p.relative_to(ROOT), len(df), "rows")


def days360(a, b):
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    d1, d2 = min(a.day, 30), min(b.day, 30)
    return (b.year - a.year) * 360 + (b.month - a.month) * 30 + (d2 - d1)


def load_all():
    dm = pd.read_csv(PROC / "deal_monthly.csv", parse_dates=["distribution_date", "collection_period_end", "closing_date"])
    cm = pd.read_csv(PROC / "class_monthly.csv", parse_dates=["distribution_date"])
    dt_ = pd.read_csv(PROC / "deal_terms.csv", parse_dates=["cutoff_date", "first_distribution_date"]).set_index("deal")
    dc = pd.read_csv(PROC / "deal_classes.csv")
    pos = pd.read_csv(STATIC / "positions.csv", dtype={"deal": str})
    return dm, cm, dt_, dc, pos


_RK = {
    "liq": "Liquidation Proceeds collected during period",
    "fees_coll": "Fees collected during period",
    "rec_fee": "Recovery fees reimbursed to Servicer as Supplemental Servicing Fees",
    "fee_pass": "Fee collections (excluding extension fees) reimbursed to Servicer as Supplemental Servicing Fees",
    "oth_due": "Other amounts due to Servicer",
    "purch": "Purchase Amounts or amounts from Servicer deposited in Collection Account",
    "res_wd": "Reserve Account Withdrawal Amount",
}
_MISC = ["Indenture Trustee Fees", "Backup Servicing Fees", "Lockbox Bank Fees", "Owner Trustee Fees", "Custodian Fees",
         "Asset Representations Reviewer Fees", "Transition Fees to the successor Servicer", "Intercreditor Agent Fees",
         "Additional fees due to parties in excess of related limits"]


def load_lines():
    """Per deal x date waterfall lines from servicer_long (RECONCILIATION OF COLLECTION ACCOUNT)."""
    s = pd.read_csv(PROC / "servicer_long.csv", usecols=["deal", "distribution_date", "section", "label", "value"])
    s = s[s.section.str.startswith("RECONCILIATION OF COLLECTION") & s.value.notna()]
    p = s.pivot_table(index=["deal", "distribution_date"], columns="label", values="value", aggfunc="first")
    out = pd.DataFrame({k: p[v] if v in p else 0.0 for k, v in _RK.items()})
    out["misc"] = p[[m for m in _MISC if m in p]].sum(axis=1) + out["oth_due"].fillna(0)
    out = out.fillna(0.0).reset_index()
    out["distribution_date"] = pd.to_datetime(out["distribution_date"])
    return out


class DealParams:
    """Static structure + fee parameters for one deal."""

    def __init__(self, deal, dt_, dc, rec_rate, misc):
        t = dt_.loc[deal]
        self.deal = deal
        self.cutoff = t.cutoff_date
        self.pool0 = float(t.original_pool_balance)
        self.oc_pct = float(t.oc_target_pct)
        self.oc_floor = float(t.oc_floor_pct_of_cutoff_pool) * self.pool0
        self.reserve_req = float(t.reserve_pct_of_cutoff_pool) * self.pool0
        self.reserve0 = float(t.reserve_initial)
        self.fee_pct = float(t.servicing_fee_pct)
        self.call_pct = float(t.clean_up_call_pct)
        self.has_n = bool(t.has_class_n)
        c = dc[(dc.deal == deal) & (dc["class"] != "Class N")].copy()
        c["k"] = c["class"].str.replace("Class ", "")
        self.classes = list(c.k)
        self.group = [k[0] for k in self.classes]  # A-1 -> A
        self.init = dict(zip(c.k, c.initial_balance.astype(float)))
        self.coupon = dict(zip(c.k, c.coupon.astype(float)))
        self.act360 = {k: ("Actual" in a) for k, a in zip(c.k, c.accrual)}
        self.rec_rate = rec_rate  # recovery fee / gross liquidation proceeds
        self.misc = misc  # monthly trustee/other fees


def target_oc(P, pool_end):
    return max(P.oc_pct * pool_end, P.oc_floor)


def waterfall(P, st, pool_beg, pool_end, cash_in, liq, fees_coll, fee_frac, days30, days_act):
    """One distribution. st = dict(bal={class:bal}, carry={class:amt}, reserve=float). Mutates st; returns dict of outputs.
    cash_in = total available funds before any reserve draw (includes gross liquidation proceeds and call proceeds)."""
    bal, carry = st["bal"], st["carry"]
    cash = cash_in
    draw = 0.0

    def pay(due):
        nonlocal cash, draw
        if cash < due and st["reserve"] > 0:
            d = min(st["reserve"], due - cash)
            st["reserve"] -= d
            draw += d
            cash += d
        x = min(cash, due)
        cash -= x
        return x

    fee_base = P.fee_pct / 12.0 * pool_beg * fee_frac
    fees = fee_base + P.rec_rate * liq + fees_coll + P.misc
    f_paid = pay(fees)
    notes_beg = sum(bal.values())
    int_paid, prin_paid = {}, {k: 0.0 for k in P.classes}
    parity_total = 0.0
    groups = []
    for k, g in zip(P.classes, P.group):
        if g not in groups:
            groups.append(g)
    for g in groups:
        for k in [c for c, gg in zip(P.classes, P.group) if gg == g]:
            days = days_act if P.act360[k] else days30
            due = bal[k] * P.coupon[k] * days / 360.0 + carry[k]
            paid = pay(due)
            int_paid[k] = paid
            carry[k] = due - paid
        # parity: notes through this group must not exceed the pool
        senior = [c for c, gg in zip(P.classes, P.group) if gg <= g]
        need = max(0.0, sum(bal[c] for c in senior) - pool_end)
        if need > 0 and cash > 0:
            x = min(cash, need)
            cash -= x
            parity_total += x
            for c in senior:  # sequential, most senior first
                y = min(bal[c], x)
                bal[c] -= y
                prin_paid[c] += y
                x -= y
                if x <= 0:
                    break
    # reserve top-up
    dep = min(cash, max(0.0, P.reserve_req - st["reserve"]))
    st["reserve"] += dep
    cash -= dep
    # regular principal to reach OC target
    notes_now = sum(bal.values())
    need = max(0.0, notes_now - max(pool_end - target_oc(P, pool_end), 0.0))
    x = min(cash, need)
    cash -= x
    reg = x
    for c in P.classes:
        y = min(bal[c], x)
        bal[c] -= y
        prin_paid[c] += y
        x -= y
        if x <= 1e-9:
            break
    notes_end = sum(bal.values())
    return dict(fees=f_paid, interest=sum(int_paid.values()), parity=parity_total, regular=reg, reserve_dep=dep,
                reserve_draw=draw, residual=cash, notes_beg=notes_beg, notes_end=notes_end,
                oc=pool_end - notes_end, reserve_end=st["reserve"], int_by=int_paid, prin_by=prin_paid,
                fee_base=fee_base)


def new_state(P):
    return dict(bal=dict(P.init), carry={k: 0.0 for k in P.classes}, reserve=P.reserve0)


def fee_params(dm_d, lines_d):
    """Calibrated fee parameters per deal (recovery-fee rate and misc fees), life-to-date; used in back-test.
    rec_rate = sum(recovery fees)/sum(gross liquidation proceeds); misc = mean monthly trustee/other fees."""
    rr = lines_d.rec_fee.sum() / max(lines_d.liq.sum(), 1.0)
    return float(rr), float(lines_d.misc.mean())
