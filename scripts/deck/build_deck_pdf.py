"""IC deck (PDF): saved tables -> HTML (inline SVG charts) -> PDF via Playwright (scripts/deck/print_pdf.mjs).

Usage: .venv/bin/python scripts/deck/build_deck_pdf.py --period 2026-11
Display only: reads data/processed and findings/<period>/<role>/tables, selects and formats; computes no new metric.
Every displayed number goes through V() and is logged to drafts/<period>/deck/deck_provenance.csv (slide, table, column, row, value, shown).
Writes drafts/<period>/deck/deck.html, deck.pdf, deck_provenance.csv.
"""
import argparse
import csv
import html
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

# ---------- design tokens (one place; used by CSS and SVG) ----------
INK, MUTED, RULE, ACCENT, BANDC, GREY = "#1b1f27", "#667085", "#e4e7ec", "#12355b", "#dde5ef", "#b8c0cc"
SC = {"base": "#2f6fb3", "downside": "#e08a00", "severe": "#b4235a"}          # validated (dataviz validator, light)
SC_DASH = {"base": "5 3", "downside": "2 3", "severe": "8 3 2 3"}              # secondary encoding
DEAL_C = {"2024-1": "#5b3fc4", "2024-2": "#0f9488", "2024-5": "#9a7b00", "2025-1": "#c2489a"}  # validated (light, adjacent order); always with the deal name
SC_NAME = {"base": "Expected", "downside": "Downside", "severe": "Severe"}
# Position calls as displayed (user decision 2026-12-06; data values unchanged): label, background, text colour, border
CALL = {"reduce candidate": ("Warning", "#b42318", "#fff", "#b42318"), "watch": ("Watch", "#fdf0c4", "#7a4a00", "#e0a800"),
        "hold": ("Stable", "#dcfae6", "#067647", "#75e0a7"), "closed": ("Repaid", "#f2f4f7", "#667085", "#d0d5dd")}
FOOT = "EART Portfolio Performance Review"

# ---------- provenance-logged access ----------
LOG, SLIDE = [], ["cover"]


class Src:
    def __init__(self, label, df):
        self.label, self.df = label, df

    def row(self, **flt):
        d = self.df
        for k, v in flt.items():
            d = d[d[k].astype(str) == str(v)]
        if len(d) != 1:
            raise ValueError(f"{self.label} {flt}: {len(d)} rows")
        return d.iloc[0], flt


def V(src, col, kind, **flt):
    r, f = src.row(**flt)
    v = r[col]
    s = fmt(v, kind)
    LOG.append({"slide": SLIDE[0], "table": src.label, "column": col, "row": ";".join(f"{k}={v}" for k, v in f.items()), "value": v, "shown": s})
    return s


def raw(src, col, **flt):
    r, f = src.row(**flt)
    LOG.append({"slide": SLIDE[0], "table": src.label, "column": col, "row": ";".join(f"{k}={v}" for k, v in f.items()), "value": r[col], "shown": "(chart/logic)"})
    return r[col]


def fmt(v, kind):
    s = _fmt(v, kind)
    return s if kind in ("mon", "str") else s.replace("-", "−")


def _r1(v):
    """Fraction -> percent to 1 dp, half-up on the stored decimal (0.0885 -> 8.9, not float's 8.8)."""
    from decimal import Decimal, ROUND_HALF_UP
    return (Decimal(str(float(v))) * 100).quantize(Decimal("0.1"), ROUND_HALF_UP)


def _fmt(v, kind):
    if v is None or (isinstance(v, float) and pd.isna(v)) or (isinstance(v, str) and v == ""):
        return "–"
    if kind == "pct":
        return f"{_r1(v)}%"
    if kind == "pts":
        return f"{_r1(v):+} pts"
    if kind == "usd":
        m = float(v) / 1e6
        return f"−${abs(m):.1f}m" if m < -0.05 else f"${abs(m):.1f}m"
    if kind == "mult":
        return f"{float(v):.2f}x"
    if kind == "ord":
        n = int(round(float(v) * 100))
        return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
    if kind == "mon":
        return pd.Timestamp(v).strftime("%b-%y")
    if kind == "int":
        return f"{int(round(float(v)))}"
    if kind == "num2":
        return f"{float(v):.2f}"
    if kind == "num1":
        return f"{float(v):.1f}"
    return str(v)


# ---------- SVG line plots ----------
class Plot:
    def __init__(self, w, h, x0, x1, y0, y1, xticks, yticks, l=38, r=10, t=8, b=20):
        self.w, self.h, self.x0, self.x1, self.y0, self.y1 = w, h, x0, x1, y0, y1
        self.l, self.r, self.t, self.b = l, r, t, b
        self.xticks, self.yticks, self.el, self.top = xticks, yticks, [], []

    def X(self, x):
        return self.l + (x - self.x0) / (self.x1 - self.x0) * (self.w - self.l - self.r)

    def Y(self, y):
        return self.t + (self.y1 - y) / (self.y1 - self.y0) * (self.h - self.t - self.b)

    def span(self, a, b, fill="#eef2f7"):
        self.el.append(f'<rect x="{self.X(a):.1f}" y="{self.t}" width="{self.X(b) - self.X(a):.1f}" height="{self.h - self.t - self.b}" fill="{fill}"/>')

    def band(self, xs, lo, hi, fill=BANDC):
        pts = [f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in zip(xs, hi)] + [f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in zip(xs[::-1], lo[::-1])]
        self.el.append(f'<polygon points="{" ".join(pts)}" fill="{fill}"/>')

    def line(self, xs, ys, color, w=2.0, dash=None, top=True):
        d = " ".join(f"{'M' if i == 0 else 'L'}{self.X(x):.1f},{self.Y(y):.1f}" for i, (x, y) in enumerate(zip(xs, ys)))
        (self.top if top else self.el).append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"{f" stroke-dasharray=\"{dash}\"" if dash else ""}/>')

    def hline(self, y, color=MUTED, dash="4 3", w=1.2, label=None):
        self.el.append(f'<line x1="{self.l}" x2="{self.w - self.r}" y1="{self.Y(y):.1f}" y2="{self.Y(y):.1f}" stroke="{color}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
        if label:
            self.top.append(f'<text class="lab" x="{self.l + 4}" y="{self.Y(y) - 3:.1f}">{html.escape(label)}</text>')

    def vline(self, x, label=None):
        self.el.append(f'<line x1="{self.X(x):.1f}" x2="{self.X(x):.1f}" y1="{self.t}" y2="{self.h - self.b}" stroke="{MUTED}" stroke-width="1" stroke-dasharray="2 2"/>')
        if label:
            self.top.append(f'<text class="lab" x="{self.X(x) - 3:.1f}" y="{self.t + 9}" text-anchor="end">{label}</text>')

    def endlabel(self, x, y, s, color=INK, dy=3.5, anchor="start", dx=4):
        self.top.append(f'<text class="end" x="{self.X(x) + dx:.1f}" y="{self.Y(y) + dy:.1f}" fill="{color}" text-anchor="{anchor}">{html.escape(s)}</text>')

    def svg(self):
        g = [f'<line x1="{self.l}" x2="{self.w - self.r}" y1="{self.Y(y):.1f}" y2="{self.Y(y):.1f}" stroke="{RULE}" stroke-width="1"/>'
             f'<text class="ax" x="{self.l - 5}" y="{self.Y(y) + 3.5:.1f}" text-anchor="end">{s}</text>' for y, s in self.yticks]
        g += [f'<text class="ax" x="{self.X(x):.1f}" y="{self.h - 6}" text-anchor="middle">{s}</text>' for x, s in self.xticks]
        base = f'<line x1="{self.l}" x2="{self.w - self.r}" y1="{self.h - self.b}" y2="{self.h - self.b}" stroke="{GREY}" stroke-width="1"/>'
        return f'<svg viewBox="0 0 {self.w} {self.h}" width="100%" preserveAspectRatio="xMidYMid meet">{"".join(g)}{"".join(self.el)}{base}{"".join(self.top)}</svg>'


def mi(d):  # month index for calendar x
    t = pd.Timestamp(d)
    return t.year * 12 + t.month - 1


def pct_ticks(top, step):
    return [(i * step, f"{round(i * step * 100)}%") for i in range(int(round(top / step)) + 1)]


# ---------- HTML helpers ----------
def chip(call):
    name, bg, fg, bd = CALL[call]
    return f'<span class="chip" style="background:{bg};color:{fg};box-shadow:inset 0 0 0 1px {bd}">{name}</span>'


def table(cols, rows, cls=""):
    """cols: list of (header, align, group). rows: list of lists of html cells; row may be ('muted', cells)."""
    groups = [c[2] if len(c) > 2 else "" for c in cols]
    head = ""
    if any(groups):
        cells, i = [], 0
        while i < len(cols):
            g = groups[i]
            n = 1
            while g and i + n < len(cols) and groups[i + n] == g:
                n += 1
            cells.append(f'<th colspan="{n}" class="grp">{g}</th>' if g else "<th></th>")
            i += n
        head += f"<tr>{''.join(cells)}</tr>"
    head += "<tr>" + "".join(f'<th class="{c[1]}">{c[0]}</th>' for c in cols) + "</tr>"
    body = ""
    for r in rows:
        klass, cells = (r[0], r[1]) if isinstance(r, tuple) else ("", r)
        body += f'<tr class="{klass}">' + "".join(f'<td class="{c[1]}">{v}</td>' for c, v in zip(cols, cells)) + "</tr>"
    return f'<table class="t {cls}"><thead>{head}</thead><tbody>{body}</tbody></table>'


def dealtag(d):
    return f'<b><span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:{DEAL_C[d]};margin-right:6px"></span>{d}</b>'


MW2 = 190


def axis2(lo, hi, ticks, fmt_):
    x = lambda v: 10 + (v - lo) / (hi - lo) * (MW2 - 20)
    return x, (f'<svg viewBox="0 0 {MW2} 14" width="{MW2}" height="14">' + "".join(f'<text class="ax" x="{x(t):.1f}" y="11" text-anchor="middle">{fmt_(t)}</text>' for t in ticks) + "</svg>")


def track(x, ticks):
    return [f'<line x1="10" x2="{MW2 - 10}" y1="13" y2="13" stroke="{RULE}" stroke-width="1"/>'] + [f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="9" y2="17" stroke="{RULE}"/>' for t in ticks]


def svg2(g):
    return f'<svg viewBox="0 0 {MW2} 26" width="{MW2}" height="26">{"".join(g)}</svg>'


def pc(t):
    return f"{round(t * 100)}%"


def hbars(items, lo, hi, w=470, labw=170, bh=16, gap=11, zero=True, est=False, ref=None, ref_label=""):
    """Horizontal bars. items: (label, value, fill, shown); value None = group header row."""
    bx = lambda v: labw + (v - lo) / (hi - lo) * (w - labw - 60)
    g, y = [], 2
    for lab, v, fill, shown in items:
        if v is None:
            g.append(f'<text x="0" y="{y + 12}" font-size="11" font-weight="600" fill="{INK}">{html.escape(lab)}</text>')
            y += 18
            continue
        v = float(v)
        a, b = sorted([bx(0), bx(v)])
        g.append(f'<text x="{0 if zero else 12}" y="{y + bh - 3}" font-size="{11 if zero else 10.5}" fill="{INK if zero else MUTED}">{html.escape(lab)}</text>')
        g.append(f'<rect x="{a:.1f}" y="{y}" width="{max(b - a, 0.5):.1f}" height="{bh}" fill="{fill}"/>')
        g.append(f'<text class="end" x="{(b + 5) if v >= 0 else (a - 5):.1f}" y="{y + bh - 3}" text-anchor="{"start" if v >= 0 else "end"}" fill="{INK}"{' font-style="italic"' if est else ""}>{shown}</text>')
        y += bh + gap
    g.insert(0, f'<line x1="{bx(0):.1f}" x2="{bx(0):.1f}" y1="0" y2="{y}" stroke="{GREY}"/>')
    if ref is not None:
        g.append(f'<line x1="{bx(ref):.1f}" x2="{bx(ref):.1f}" y1="0" y2="{y}" stroke="{ACCENT}" stroke-dasharray="4 3" stroke-width="1.2"/>')
        g.append(f'<text class="lab" x="{bx(ref):.1f}" y="{y + 11}" text-anchor="middle">{ref_label}</text>')
        y += 14
    return f'<svg viewBox="0 0 {w} {y + 2}" width="{w}" height="{y + 2}">{"".join(g)}</svg>'


def E(s):  # estimate styling
    return f'<span class="e">{s}</span>'


def slide(section, title, body, sources, n):
    sub = f'<div class="takeaway">{title}</div>' if title else ""
    return f'''<section class="slide"><div class="hd"><h1>{section}</h1>{sub}</div><div class="body">{body}</div>
<div class="foot"><span>{FOOT}</span><span>{n}</span></div></section>'''


CSS = f"""
@page {{ size: 1280px 720px; margin: 0 }}
* {{ box-sizing: border-box; margin: 0; padding: 0 }}
body {{ font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: {INK}; -webkit-print-color-adjust: exact; print-color-adjust: exact; font-variant-numeric: tabular-nums }}
.slide {{ width: 1280px; height: 720px; padding: 40px 56px 0; position: relative; page-break-after: always; overflow: hidden; background: #fff }}
.hd {{ border-bottom: 2px solid {ACCENT}; padding-bottom: 12px }}
h1 {{ font-size: 26px; line-height: 1.2; font-weight: 600; color: {ACCENT} }}
.takeaway {{ font-size: 15px; color: {INK}; margin-top: 5px }}
.sub {{ font-size: 10.5px; color: {MUTED}; margin-top: 2px; font-weight: 400 }}
.t.lim td {{ font-size: 13px; padding: 12px 8px; vertical-align: top }} .t.lim th {{ font-size: 11px }}
.num {{ display: inline-block; width: 20px; height: 20px; border-radius: 50%; background: {ACCENT}; color: #fff; font-size: 11px; font-weight: 600; text-align: center; line-height: 20px }}
.flow {{ display: grid; grid-template-columns: 1fr 24px 1fr 24px 1fr 24px 1fr; align-items: stretch }}
.flow .arrow {{ align-self: center; text-align: center; color: {ACCENT}; font-size: 20px }}
.box {{ border: 1px solid {RULE}; border-top: 3px solid {ACCENT}; padding: 12px 14px; font-size: 12px }} .box ul.k li {{ margin-bottom: 6px }}
.bt2 {{ font-weight: 600; font-size: 13px; margin-bottom: 8px; color: {ACCENT} }}
.wstep {{ display: grid; grid-template-columns: 26px 1fr 70px; gap: 10px; align-items: center; border: 1px solid {RULE}; border-left: 3px solid {ACCENT}; padding: 8px 12px; font-size: 12.5px }}
.wn {{ width: 22px; height: 22px; border-radius: 50%; background: {ACCENT}; color: #fff; font-size: 11px; font-weight: 600; text-align: center; line-height: 22px }}
.wref {{ font-size: 10px; color: {MUTED}; text-align: right }} .wdown {{ text-align: center; color: {ACCENT}; font-size: 14px; line-height: 16px }}
.dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; vertical-align: 1px }}
.t.wl td {{ font-size: 12px }}
.t.pos td {{ vertical-align: middle; padding-top: 7px; padding-bottom: 7px }} .t th.mini {{ padding-bottom: 2px }} .t td.why {{ max-width: 300px }}
.body {{ margin-top: 18px; font-size: 13px; line-height: 1.45 }}
.foot {{ position: absolute; left: 56px; right: 56px; bottom: 16px; font-size: 9px; color: {MUTED}; display: flex; justify-content: space-between; border-top: 1px solid {RULE}; padding-top: 5px }}
h2 {{ font-size: 13px; font-weight: 600; margin: 0 0 8px; color: {INK} }}
.cols {{ display: grid; gap: 28px }}
ul.k {{ list-style: none }} ul.k li {{ position: relative; padding-left: 14px; margin-bottom: 9px }}
ul.k li:before {{ content: ""; position: absolute; left: 0; top: 7px; width: 6px; height: 6px; background: {ACCENT} }}
ol.k {{ list-style: none; counter-reset: k }} ol.k li {{ counter-increment: k; position: relative; padding-left: 26px; margin-bottom: 12px }}
ol.row3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 28px }} ol.row3 li {{ margin-bottom: 0 }}
ol.k li:before {{ content: counter(k); position: absolute; left: 0; top: 0; width: 18px; height: 18px; border-radius: 50%; background: {ACCENT}; color: #fff; font-size: 11px; font-weight: 600; text-align: center; line-height: 18px }}
table.t {{ border-collapse: collapse; width: 100%; font-size: 11.5px }}
.t th {{ font-weight: 600; color: {MUTED}; font-size: 10.5px; text-align: left; padding: 5px 6px; border-bottom: 1px solid {GREY}; vertical-align: bottom }}
.t th.grp {{ text-align: center; color: {INK}; border-bottom: 1px solid {RULE}; padding-bottom: 3px }}
.t td {{ padding: 5px 6px; border-bottom: 1px solid {RULE}; vertical-align: top }}
.t .r {{ text-align: right; white-space: nowrap }} .t .c {{ text-align: center }}
.t tr.muted td {{ color: {MUTED} }}
.e {{ font-style: italic }}
.chip {{ display: inline-block; color: #fff; font-size: 10px; font-weight: 600; padding: 1px 7px; border-radius: 9px; letter-spacing: .02em }}
.panels {{ display: grid; gap: 10px 14px }}
.pt {{ font-size: 11.5px; font-weight: 600; margin-bottom: 2px }} .pt span {{ font-weight: 400; color: {MUTED} }}
svg text.ax {{ font-size: 10px; fill: {MUTED} }} svg text.lab {{ font-size: 10px; fill: {MUTED} }} svg text.end {{ font-size: 10px; font-weight: 600 }}
.legend {{ display: flex; gap: 16px; font-size: 10.5px; color: {MUTED}; margin: 0 0 8px; flex-wrap: wrap; align-items: center }}
.legend i {{ display: inline-block; width: 18px; height: 0; border-top: 2px solid; margin-right: 5px; vertical-align: middle }}
.legend b {{ display: inline-block; width: 14px; height: 9px; margin-right: 5px; vertical-align: middle }}
.note {{ font-size: 11px; color: {MUTED}; margin-top: 8px }}
.cover {{ background: {ACCENT}; color: #fff; padding: 0 }}
.cover .in {{ position: absolute; left: 80px; top: 230px; right: 80px }}
.cover .k {{ font-size: 12px; letter-spacing: .12em; text-transform: uppercase; opacity: .8 }}
.cover .ti {{ font-size: 40px; font-weight: 600; line-height: 1.15; margin: 14px 0 16px }}
.cover .st {{ font-size: 18px; opacity: .92 }}
.cover .bt {{ position: absolute; left: 80px; bottom: 48px; font-size: 11px; opacity: .75 }}
.small {{ font-size: 11px }}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", required=True)
    P = ap.parse_args().period
    F = ROOT / "findings" / P
    out = ROOT / "drafts" / P / "deck"
    out.mkdir(parents=True, exist_ok=True)

    def T(role, name):
        return Src(f"findings/{P}/{role}/tables/{name}.csv", pd.read_csv(F / role / "tables" / f"{name}.csv"))

    dm = Src("data/processed/deal_monthly.csv", pd.read_csv(ROOT / "data/processed/deal_monthly.csv"))
    pos = pd.read_csv(ROOT / "data/static/positions.csv")
    mp, pcalls = T("credit-risk", "monitor_positions"), T("credit-risk", "position_calls")
    wl, ww, prot = T("credit-risk", "watchlist"), T("credit-risk", "what_would_change"), T("credit-risk", "protection_now")
    psum = T("credit-risk", "position_summary")
    closed = T("cashflow", "closed_positions")
    om, be, do = T("cashflow", "ex_outcome_matrix"), T("cashflow", "ex_breakeven_positions"), T("cashflow", "deal_outlook")
    co, ocs = T("cashflow", "collateral_outlook"), T("cashflow", "deal_oc_es_summary")
    hc, ntc, calf = T("cashflow", "hindcast_credibility"), T("cashflow", "near_term_check_summary"), T("cashflow", "calibration_factor")
    rro, lag = T("cashflow", "residual_oc_release"), T("cashflow", "lag_residual_delta")
    t6, rk, ps = T("collateral", "trend_6v6_by_deal"), T("collateral", "rank_move_summary"), T("collateral", "peer_status")
    shock, ext = T("collateral", "age_adjusted_common_shock"), T("collateral", "driver_extensions_test")
    mg, why, gap = T("collateral", "margin_portfolio_last12"), T("collateral", "why_deals_differ_table"), T("collateral", "pair_gap_attribution")
    reg, bands, dma = T("collateral", "driver_regression"), T("collateral", "peer_bands_by_age"), T("collateral", "deal_metrics_by_age")

    dist = dm.df[dm.df.collection_period_end.notna()]
    today = dist[dist.deal == "2024-1"].distribution_date.max()  # latest distribution date in the period's data
    ALL = ["2024-1", "2024-2", "2024-5", "2025-1"]
    OPEN = ["2024-1", "2024-5", "2025-1"]
    dlast = {d: dm.df[(dm.df.deal == d) & (dm.df.distribution_date <= today)].distribution_date.max() for d in ALL}
    pid = lambda s: int(str(s).split(" ")[0])
    mp.df["pid"] = mp.df.position.map(pid)
    label = {int(r.position): f"{r.deal} {'Residual' if str(r['class']).lower().startswith('res') else str(r['class']).replace('Class ', '')}" for _, r in pos.iterrows()}
    slides = []

    # ================= 1. Performance overview =================
    SLIDE[0] = "1"
    m = {
        "nl1": V(t6, "ann_net_loss_rate", "pct", deal="2024-1", window="last6"), "nl1p": V(t6, "ann_net_loss_rate", "pct", deal="2024-1", window="prior6"),
        "mg1": V(mg, "margin_t3", "pts", deal="2024-1", distribution_date=dlast["2024-1"]),
        "ocg": V(prot, "oc_gap", "usd", position=7).replace("−", ""),
        "nn1": V(co, "next6_annualized_nl_rate", "pct", deal="2024-1", scenario="base"),
        "eloss": V(om, "principal_loss", "usd", position=2, scenario="severe"),
    }
    keys = f'''<ol class="k row3">
<li><b>Losses rose in every deal.</b> 2024-1 annualized net loss {m["nl1"]} vs {m["nl1p"]} in the prior 6 months; 2024-1 and 2024-2 run above Exeter's median for their age.</li>
<li><b>The 2024-1 residual is cut off.</b> Excess spread no longer covers losses (margin {m["mg1"]}); OC is {m["ocg"]} below target, so all spare cash is trapped.</li>
<li><b>Notes safe, residuals exposed.</b> Losses rise further (2024-1 {E(m["nn1"])} annualized). Only 2025-1 E loses principal, and only in severe ({E(m["eloss"])}).</li></ol>'''
    # mini chart: lifetime CNL by scenario vs the position's break-even (shared axis)
    LO, HI, MW = 0.15, 0.40, 300
    mx = lambda v: 16 + (v - LO) / (HI - LO) * (MW - 32)
    scen_basis = {"base": "base_nocall", "downside": "downside_nocall", "severe": "severe"}

    def mini(p, deal, metric):
        lb = str(raw(be, "is_lower_bound", position=p, metric=metric)).lower() == "true"
        bev = float(raw(be, "breakeven_cnl_lb" if lb else "breakeven_cnl", position=p, metric=metric))
        g = [f'<line x1="16" x2="{MW - 16}" y1="13" y2="13" stroke="{RULE}" stroke-width="1"/>']
        g += [f'<line x1="{mx(t / 100):.1f}" x2="{mx(t / 100):.1f}" y1="9" y2="17" stroke="{RULE}" stroke-width="1"/>' for t in range(15, 41, 5)]
        for s in ["severe", "downside", "base"]:
            v = float(raw(do, "lifetime_cnl", deal=deal, scenario=scen_basis[s]))
            g.append(f'<circle cx="{mx(v):.1f}" cy="13" r="5" fill="{SC[s]}" stroke="#fff" stroke-width="1.5"/>')
        x = mx(bev)
        g.append(f'<rect x="{x - 1.5:.1f}" y="2" width="3" height="22" fill="{INK}" stroke="#fff" stroke-width="1"/>')
        if lb:
            g.append(f'<path d="M{x + 4:.1f},9 L{x + 10:.1f},13 L{x + 4:.1f},17 Z" fill="{INK}"/>')
        return f'<svg viewBox="0 0 {MW} 26" width="{MW}" height="26">{"".join(g)}</svg>'

    axis = (f'<svg viewBox="0 0 {MW} 14" width="{MW}" height="14">'
            + "".join(f'<text class="ax" x="{mx(t / 100):.1f}" y="11" text-anchor="middle">{t}%</text>' for t in range(15, 41, 5)) + "</svg>")
    seg = {1: "Class A-3 note", 5: "Class B note", 2: "Class E note", 3: "Residual (equity)", 4: "Class C note", 6: "Class D note", 7: "Residual (equity)"}
    metric_of = {2: "principal_loss", 3: "residual_half_call", 4: "principal_loss", 6: "principal_loss", 7: "residual_half_call"}
    why_txt = {
        7: lambda: "Expected losses already pass its break-even; no cash while OC is below target.",
        3: lambda: f'Break-even sits just above expected; downside cuts next-6m cash from {E(V(om, "total_cash_next6", "usd", position=3, scenario="base"))} to {E(V(om, "total_cash_next6", "usd", position=3, scenario="downside"))}.',
        6: lambda: f'Repays in full even in severe; on Watch because its hard CE is thin against remaining losses ({V(wl, "current", "mult", position=6, trigger="ce_proxy_vs_typical")} vs a {V(wl, "threshold", "mult", position=6, trigger="ce_proxy_vs_typical")} line).',
        2: lambda: f'Severe crosses its break-even: {E(m["eloss"])} principal loss. Repays in expected and downside.',
        4: lambda: "No loss at any loss level tested.",
    }
    act = {"reduce candidate": "Seek bids", "watch": "Monitor monthly", "hold": "Hold"}
    rows, closed_txt = [], []
    for p in [7, 3, 6, 2, 4, 1, 5]:
        c = raw(mp, "call", pid=p)
        if c == "closed":
            rows.append(("muted", [str(p), f'<b>{label[p]}</b><div class="sub">{seg[p]} · {V(closed, "face_held", "usd", position=p)} held</div>', chip(c), "", "–",
                                   V(mp, "cash_last_6m", "usd", pid=p), f'Repaid in full {V(closed, "repaid_date", "mon", position=p)}; {V(closed, "cum_cash_received", "usd", position=p)} received in total.']))
            continue
        sub = seg[p] + (f' · {V(psum, "balance_held", "usd", position=p)} held' if not label[p].endswith("Residual") else "")
        lb = str(raw(be, "is_lower_bound", position=p, metric=metric_of[p])).lower() == "true"
        bev = E(("≥" if lb else "") + V(be, "breakeven_cnl_lb" if lb else "breakeven_cnl", "pct", position=p, metric=metric_of[p]))
        rows.append([str(p), f'<b>{label[p]}</b><div class="sub">{sub}</div>', chip(c),
                     mini(p, label[p][:6], metric_of[p]), bev, V(mp, "cash_last_6m", "usd", pid=p), why_txt[p]()])
    pt = table([("#", ""), ("Position", ""), ("Call", ""), (axis, "mini"), ("CNL break-even", "r"), ("Cash, last 6m", "r"), ("Why", "why")], rows, "pos")
    leg = (f'<div class="legend"><span style="color:{INK};font-weight:600">Lifetime loss (cumulative net loss, % of original pool):</span>'
           + "".join(f'<span><b style="background:{SC[s]};border-radius:50%;width:9px;height:9px"></b>{SC_NAME[s]}</span>' for s in SC)
           + f'<span><b style="background:{INK};width:3px;height:12px"></b>CNL break-even: where the position is first hurt</span>'
           f'<span><span style="color:{INK}">▸</span> no loss up to the highest level tested</span></div>')
    note = ('A position is safe while its break-even sits right of the dots. Break-even = loss at which a note loses its first dollar of principal, '
            'or a residual\'s remaining cash halves. Expected and downside without the clean-up call. <i>Italic</i> = model estimate.')
    body = (f'{keys}<div style="margin-top:22px"><h2>Positions</h2>{leg}{pt}</div>')
    slides.append(("Portfolio Overview", "2024-1 residual on warning; notes repay in full outside the severe case", body,
                   "credit-risk monitor_positions, position_summary, protection_now; cashflow ex_outcome_matrix, ex_breakeven_positions, deal_outlook, collateral_outlook, closed_positions; collateral trend_6v6_by_deal, margin_portfolio_last12"))
    # ================= 2. Last 6 months: collateral =================
    SLIDE[0] = "2"
    ann = bands.df[(bands.df.metric == "cnl_annexa") & bands.df.peer_p10.notna()].sort_values("months_seasoned")
    LOG.append({"slide": "2", "table": bands.label, "column": "peer_p10,peer_median,peer_p90", "row": "metric=cnl_annexa", "value": "series", "shown": "chart"})
    a = ann[ann.months_seasoned <= 36]
    panels = ""
    for d in ALL:
        own = dma.df[(dma.df.deal == d) & (dma.df.metric == "cnl_ratio")].sort_values("months_seasoned")
        LOG.append({"slide": "2", "table": dma.label, "column": "value", "row": f"deal={d};metric=cnl_ratio", "value": "series", "shown": "chart"})
        lx, ly = int(own.months_seasoned.iloc[-1]), own.value.iloc[-1]
        pl = Plot(300, 160, 0, 36, 0, 0.25, [(x, str(x)) for x in range(0, 37, 6)], pct_ticks(0.25, 0.05), r=36)
        pl.span(lx - 6, lx)
        pl.band(list(a.months_seasoned), list(a.peer_p10), list(a.peer_p90))
        pl.line(list(a.months_seasoned), list(a.peer_median), MUTED, 1.2, "4 3", top=False)
        pl.line(list(own.months_seasoned), list(own.value), DEAL_C[d], 2.2)
        pl.endlabel(lx, ly, V(dma, "value", "pct", deal=d, metric="cnl_ratio", months_seasoned=lx), INK)
        panels += (f'<div><div class="pt">{dealtag(d)} <span>· {V(rk, "hist_pctile_now", "ord", deal=d, metric="cnl_ratio")} percentile vs Exeter '
                   f'(6m ago {V(rk, "hist_pctile_6m_ago", "ord", deal=d, metric="cnl_ratio")})</span></div>{pl.svg()}</div>')
    leg = (f'<div class="legend"><span><i style="border-color:{INK}"></i>Deal CNL (deal colour)</span><span><i style="border-color:{MUTED};border-top-style:dashed"></i>Exeter median</span>'
           f'<span><b style="background:{BANDC}"></b>Exeter 10th–90th pct (2018–24 deals)</span><span><b style="background:#eef2f7"></b>Last 6 months</span></div>')
    rows = []
    for d in ALL:
        last_ = dlast[d]
        oc_ok = raw(dm, "oc_amount", deal=d, distribution_date=last_) >= raw(dm, "oc_target", deal=d, distribution_date=last_) - 0.5
        rows.append([dealtag(d), V(t6, "ann_net_loss_rate", "pct", deal=d, window="prior6"), V(t6, "ann_net_loss_rate", "pct", deal=d, window="last6"),
                     V(t6, "dq_60_plus_pct", "pct", deal=d, window="prior6"), V(t6, "dq_60_plus_pct", "pct", deal=d, window="last6"),
                     ("At target" if oc_ok else '<b style="color:#b42318">Below</b>')])
    G1, G2 = "Net loss, annualized", "60+ day delinquency"
    dt = table([("Deal", ""), ("Prior 6m", "r", G1), ("Last 6m", "r", G1), ("Prior 6m", "r", G2), ("Last 6m", "r", G2), ("OC vs target", "r")], rows)
    srow = shock.df[shock.df.metric == "dq_60_plus_pct"].ym.max()
    sk = dict(metric="dq_60_plus_pct", ym=srow)
    bw, lo_, hi_ = 470, -0.01, 0.03
    bx = lambda v: 170 + (v - lo_) / (hi_ - lo_) * (bw - 220)
    g = [f'<line x1="{bx(0):.1f}" x2="{bx(0):.1f}" y1="0" y2="84" stroke="{GREY}"/>']
    for i, (col, lab, fill) in enumerate([("raw_median_yoy", "Observed change", INK), ("mean_age_effect_yoy", "Expected from ageing alone", MUTED), ("calendar_shock_yoy", "Calendar effect, after ageing", GREY)]):
        v = float(raw(shock, col, **sk))
        y = 6 + i * 27
        x0_, x1_ = sorted([bx(0), bx(v)])
        g.append(f'<text x="0" y="{y + 12}" font-size="11" fill="{INK}">{lab}</text>')
        g.append(f'<rect x="{x0_:.1f}" y="{y}" width="{x1_ - x0_:.1f}" height="16" fill="{fill}"/>')
        g.append(f'<text class="end" x="{(x1_ + 5) if v >= 0 else (x0_ - 5):.1f}" y="{y + 12}" text-anchor="{"start" if v >= 0 else "end"}" fill="{INK}">{V(shock, col, "pts", **sk)}</text>')
    bars = f'<svg viewBox="0 0 {bw} 86" width="{bw}" height="86">{"".join(g)}</svg>'
    xp = lambda d: V(ps, "peer_pctile", "ord", deal=d, metric="extension_rate", asof="now")
    bl = f'''<ul class="k" style="margin-top:12px">
<li><b>Extensions are not hiding delinquency</b> (correlation {V(ext, "r", "num2", deal="ALL_deals_pooled")}). Early flag: extension use at 2024-5 and 2025-1 rose to the {xp("2024-5")} and {xp("2025-1")} peer percentile.</li></ul>'''
    right = (f'<h2>Last 6 vs prior 6 months</h2>{dt}'
             f'<h2 style="margin-top:18px">60+ delinquency, year on year, across {V(shock, "n_deals", "int", **sk)} Exeter deals</h2>{bars}{bl}')
    body = f'<div class="cols" style="grid-template-columns: 640px 1fr"><div><h2>Cumulative net loss (CNL) vs Exeter history, by months since cutoff</h2>{leg}<div class="panels" style="grid-template-columns:1fr 1fr">{panels}</div></div><div>{right}</div></div>'
    slides.append(("Performance – Collateral", "Losses rose in every deal, mostly from ageing; 2024-1 and 2024-2 run above Exeter history", body,
                   "collateral deal_metrics_by_age, peer_bands_by_age (Exeter range = prospectus Annex A static pools), rank_move_summary, trend_6v6_by_deal, age_adjusted_common_shock, driver_extensions_test, peer_status; OC: data/processed/deal_monthly (reported)"))

    # ================= 3. Last 6 months: why deals differ =================
    SLIDE[0] = "3"
    allm = mg.df[mg.df.deal.isin(ALL)]
    lo, hi = -0.10, 0.06
    panels = ""
    for d in ALL:
        s = allm[allm.deal == d].sort_values("distribution_date")
        LOG.append({"slide": "3", "table": mg.label, "column": "margin_t3", "row": f"deal={d}", "value": "series", "shown": "chart"})
        xs = [int(a_) for a_ in s.months_seasoned]
        tick = [(a_, str(a_)) for a_ in xs[::3]]
        pl = Plot(300, 160, xs[0], xs[-1], lo, hi, tick, [(y, f"{round(y * 100):+d}".replace("-", "−") if y else "0") for y in (-0.10, -0.05, 0, 0.05)], r=44)
        pl.span(xs[-1] - 6, xs[-1])
        pb = bands.df[(bands.df.metric == "margin_t3") & bands.df.months_seasoned.between(xs[0], xs[-1])].sort_values("months_seasoned")
        LOG.append({"slide": "3", "table": bands.label, "column": "peer_p10,peer_median,peer_p90", "row": f"metric=margin_t3;ages {xs[0]}-{xs[-1]}", "value": "series", "shown": "chart"})
        pl.band(list(pb.months_seasoned), list(pb.peer_p10), list(pb.peer_p90), "#f3e6d3")
        pl.line(list(pb.months_seasoned), list(pb.peer_median), MUTED, 1.2, "4 3", top=False)
        pl.hline(0, GREY, "0", 1)
        pl.line(xs, list(s.margin_t3), DEAL_C[d], 2.2)
        pl.endlabel(xs[-1], s.margin_t3.iloc[-1], V(mg, "margin_t3", "pts", deal=d, distribution_date=s.distribution_date.iloc[-1]).replace(" pts", ""), INK)
        panels += f'<div><div class="pt">{dealtag(d)}</div>{pl.svg()}</div>'
    rows = []
    for key, lab, k in [("cnl_ratio", "Cumulative net loss", "pct"), ("cum_gross_ratio", "Cumulative gross loss", "pct"), ("cum_recovery_rate", "Recovery rate", "pct"),
                        ("cutoff_proprietary_score", "Proprietary score at cutoff", "int"), ("cutoff_new_pct", "New vehicles at cutoff", "pct"), ("cutoff_term_73plus_pct", "Term 73+ months at cutoff", "pct")]:
        rows.append([lab] + [V(why, d, k, metric_key=key) for d in ALL])
    age = V(why, "months_seasoned", "int", metric_key="cnl_ratio")
    wt = table([("Metric", "")] + [(dealtag(d), "r") for d in ALL], rows)
    g = dict(pair="2024-1 vs 2025-1", basis="same_age")
    bars = hbars([("Total CNL gap", raw(gap, "cnl_ratio_gap", **g), INK, V(gap, "cnl_ratio_gap", "pts", **g)),
                  ("More defaults (gross losses)", raw(gap, "cnl_gap_from_gross_loss", **g), MUTED, V(gap, "cnl_gap_from_gross_loss", "pts", **g)),
                  ("Less recovered per default", raw(gap, "cnl_gap_from_recovery", **g), GREY, V(gap, "cnl_gap_from_recovery", "pts", **g))], -0.005, 0.035)
    bl = f'''<ul class="k" style="margin-top:12px">
<li><b>Borrower quality at origination tracks losses.</b> Across {V(reg, "n", "int", age=12, feature="proprietary_score", outcome="cnl_ratio")} Exeter deals, pools with a higher Exeter proprietary score lost less (rank correlation {V(reg, "spearman", "num2", age=12, feature="proprietary_score", outcome="cnl_ratio")}). 2024-1 scored {V(why, "2024-1", "int", metric_key="cutoff_proprietary_score")}, 2025-1 {V(why, "2025-1", "int", metric_key="cutoff_proprietary_score")}. A link, not proof.</li></ul>'''
    leg = (f'<div class="legend"><span><i style="border-color:{INK}"></i>Margin, 3-month average (pts)</span>'
           f'<span><i style="border-color:{MUTED};border-top-style:dashed"></i>EART peer median</span><span><b style="background:#f3e6d3"></b>Peer 10th–90th pct</span>'
           f'<span>x: months since cutoff · above zero: spread covers losses</span><span><b style="background:#eef2f7"></b>Last 6 months</span></div>')
    body = (f'<div class="cols" style="grid-template-columns: 640px 1fr"><div><h2>Excess spread minus net loss (margin), annualized</h2>{leg}<div class="panels" style="grid-template-columns:1fr 1fr">{panels}</div></div>'
            f'<div><h2>Pools compared at {age} months since cutoff</h2>{wt}<h2 style="margin-top:18px">2024-1 vs 2025-1 at {age} months: why 2024-1 lost more</h2>{bars}{bl}</div></div>')
    slides.append(("Performance – Deals", "2024-1 and 2024-2 started with weaker pools; margins turn negative with age, as for peers", body,
                   "collateral margin_portfolio_last12 (excess spread is approximate: trustee fees ignored), why_deals_differ_table (424B5 pool strats; servicer reports), pair_gap_attribution, driver_regression (proxy)"))

    # ================= 4. Next 6 months: collateral and deals =================
    SLIDE[0] = "4"
    panels = ""
    for d in OPEN:
        act_ = dm.df[(dm.df.deal == d) & (dm.df.distribution_date <= today)].sort_values("distribution_date")
        LOG.append({"slide": "4", "table": dm.label, "column": "cnl_ratio", "row": f"deal={d}", "value": "series", "shown": "chart"})
        pj = pd.read_csv(F / "cashflow/tables" / f"ex_{d}_cnl_vs_breakeven.csv")
        LOG.append({"slide": "4", "table": f"findings/{P}/cashflow/tables/ex_{d}_cnl_vs_breakeven.csv", "column": "cnl", "row": "series=base,downside,severe", "value": "series", "shown": "chart"})
        x0 = mi(act_.distribution_date.iloc[0])
        x1 = max(mi(x) for x in pj.distribution_date)
        t0 = mi(today)
        yrs = [(y * 12, str(y)) for y in range(x0 // 12 + 1, x1 // 12 + 1)]
        pl = Plot(380, 200, x0, x1, 0, 0.40, yrs, pct_ticks(0.40, 0.10), r=12)
        pl.span(t0, t0 + 6)
        pl.vline(t0)
        pl.top.append(f'<text class="lab" x="{pl.X(t0) + 4:.1f}" y="{pl.h - pl.b - 5}">today</text>')
        held = be.df[(be.df.deal == d) & be.df.metric.isin(["principal_loss", "residual_half_call"])]
        for _, h in held.iterrows():
            lb = str(h.is_lower_bound).lower() == "true"
            col = "breakeven_cnl_lb" if lb else "breakeven_cnl"
            lab = ("Residual cash halves " if h.cls == "Residual" else f"Class {h.cls} first loss ") + ("≥" if lb else "") + V(be, col, "pct", position=int(h.position), metric=h.metric)
            res = h.cls == "Residual"
            pl.hline(h[col], MUTED if res else INK, "6 3", 1.2)
            pl.top.append(f'<text class="lab" x="{pl.l + 4}" y="{pl.Y(h[col]) + (11 if res else -3):.1f}">{html.escape(lab)}</text>')
        pl.line([mi(x) for x in act_.distribution_date], list(act_.cnl_ratio), DEAL_C[d], 2.2)
        lastv = act_.cnl_ratio.iloc[-1]
        for s in ["base", "downside", "severe"]:
            q = pj[pj.series == s].sort_values("distribution_date")
            pl.line([t0] + [mi(x) for x in q.distribution_date], [lastv] + list(q.cnl), SC[s], 2.0, SC_DASH[s])
        panels += f'<div><div class="pt">{dealtag(d)}</div>{pl.svg()}</div>'
    leg = (f'<div class="legend"><span><i style="border-color:{INK}"></i>Actual (deal colour)</span>' + "".join(f'<span><i style="border-color:{SC[s]};border-top-style:dashed"></i>{SC_NAME[s]}</span>' for s in SC)
           + f'<span><i style="border-color:{INK};border-top-style:dashed"></i>Break-even of the class we hold</span><span><b style="background:#eef2f7"></b>Next 6 months</span></div>')
    T4 = [.08, .12, .16, .20, .24, .28]
    xq, axq = axis2(.08, .28, T4, pc)
    rows = []
    for d in OPEN:
        def fr(s):
            v = raw(ocs, "first_residual_month", deal=d, scenario=s)
            return E(V(ocs, "first_residual_month", "mon", deal=d, scenario=s)) if isinstance(v, str) else E("none")
        l6 = raw(co, "last6_annualized_nl_rate", deal=d, scenario="base")
        gq = track(xq, T4) + [f'<circle cx="{xq(l6):.1f}" cy="13" r="4.5" fill="#fff" stroke="{INK}" stroke-width="1.8"/>']
        for s in ("downside", "base"):
            gq.append(f'<circle cx="{xq(raw(co, "next6_annualized_nl_rate", deal=d, scenario=s)):.1f}" cy="13" r="5" fill="{SC[s]}" stroke="#fff" stroke-width="1.5"/>')
        cell = (svg2(gq) + f'<div class="sub">{V(co, "last6_annualized_nl_rate", "pct", deal=d, scenario="base")} → {E(V(co, "next6_annualized_nl_rate", "pct", deal=d, scenario="base"))}'
                f' / {E(V(co, "next6_annualized_nl_rate", "pct", deal=d, scenario="downside"))}</div>')
        rows.append([dealtag(d), cell, E(V(ocs, "oc_gap_after_6m", "usd", deal=d, scenario="base")), E(V(ocs, "oc_gap_after_6m", "usd", deal=d, scenario="downside")),
                     fr("base"), fr("downside")] + [E(V(do, "lifetime_cnl", "pct", deal=d, scenario=s)) for s in SC])
    G2, G3 = "OC vs target in 6m", "First residual cash"
    dt = table([("Deal", ""), (f'Net loss, annualized: last 6m (○) → next 6m<br>{axq}', "mini"), ("Expected", "r", G2), ("Downside", "r", G2), ("Expected", "r", G3), ("Downside", "r", G3)]
               + [(SC_NAME[s], "r", "Lifetime CNL") for s in SC], rows, "pos")
    body = f'<h2>Cumulative net loss: actual, then projected to deal end</h2>{leg}<div class="panels" style="grid-template-columns:1fr 1fr 1fr">{panels}</div><div style="margin-top:14px">{dt}</div>'
    slides.append(("Outlook – Collateral and Deals", "Losses rise into the seasonal peak; 2024-1 OC stays below target", body,
                   "cashflow ex_&lt;deal&gt;_cnl_vs_breakeven, deal_outlook, ex_breakeven_positions, collateral_outlook, deal_oc_es_summary, assumptions_table; actual CNL: data/processed/deal_monthly"))

    # ================= 5. Next 6 months: positions =================
    SLIDE[0] = "5"
    order = [7, 3, 6, 2, 4]
    items = []
    for p in order:
        items.append((f"#{p} {label[p]}", None, None, None))
        for s in SC:
            items.append((SC_NAME[s], raw(om, "total_cash_to_end", position=p, scenario=s), SC[s], V(om, "total_cash_to_end", "usd", position=p, scenario=s)))
    cbars = hbars(items, 0, 9e7, w=500, labw=140, bh=21, gap=7, zero=False, est=True)
    rows = []
    for p in order:
        res = label[p].endswith("Residual")
        rows.append([f'<b>{label[p]}</b>', chip(raw(mp, "call", pid=p))] + [E(V(om, "total_cash_next6", "usd", position=p, scenario=s)) for s in SC]
                    + ["–" if res else E(V(om, "principal_loss", "usd", position=p, scenario="severe")), E(V(om, "expected_payoff_date", "mon", position=p, scenario="base"))])
    G1 = "Cash received"
    pt = table([("Position", ""), ("Call", "")] + [(SC_NAME[s], "r", G1) for s in SC] + [("Principal loss, severe", "r"), ("Final cash, expected", "r")], rows)
    stc = {"ok": MUTED, "near": "#b54708", "breached": "#b42318", "not met": "#b42318"}
    rows = []
    for _, r in ww.df[ww.df.primary.astype(str) == "True"].iterrows():
        p = int(r.position_id)
        LOG.append({"slide": "5", "table": ww.label, "column": "signal,threshold,current,status,check_date", "row": f"position_id={p};primary=True", "value": r.current, "shown": r.current})
        st = str(r.status)
        rows.append([f'<b>{label[p]}</b>', html.escape(r.signal), html.escape(str(r.threshold)), html.escape(str(r.current)),
                     f'<b style="color:{stc.get(st, INK)}">{html.escape(st)}</b>', fmt(r.check_date, "mon")])
    wt = table([("Position", ""), ("Test", ""), ("Changes view if", ""), ("Now", ""), ("Status", ""), ("Check", "r")],
               sorted(rows, key=lambda x: [label[q] for q in order].index(x[0][3:-4])), "small")
    body = (f'<div class="cols" style="grid-template-columns: 500px 1fr"><div><h2>Cash to deal end, by scenario</h2>{cbars}</div>'
            f'<div><h2>6-month forecast</h2>{pt}<h2 style="margin-top:18px">Key triggers</h2>{wt}</div></div>')
    slides.append(("Outlook – Positions", "Notes repay in full except 2025-1 E in severe; residual cash carries the risk", body,
                   "cashflow ex_outcome_matrix; credit-risk monitor_positions, what_would_change (primary tests)"))

    # ================= 6. Limitations and next steps =================
    SLIDE[0] = "6"
    nt = lambda d: V(ntc, "residual_err_pct_of_actual", "pct", deal=d, method="runrate_cal", horizon_months=6)
    lim = [("Aggregate pool model", "Losses follow the recent pace, not who is delinquent now; turning points show up late.", "Roll-rate model by delinquency bucket, with extensions."),
           ("Calibrated on 2022–23 deals", f'Near-term residual cash still over-stated in back-checks ({nt("2024-1")} for 2024-1, {nt("2025-1")} for 2025-1); read residual cash as the high end.', "Re-fit monthly; test on 2024–25 deals as they season."),
           ("Judgement stresses and lines", "Downside ×1.25 and severe ×1.5 losses, and the status lines, are choices. Recovery stress is already harsher than history (A2).", "Size the loss multipliers to Exeter's worst past deals at the same age, as done for recoveries."),
           ("Two calls sit on their lines", f'2025-1 Residual {E(V(be, "breakeven_multiple", "mult", position=3, metric="residual_half_call"))} vs {V(wl, "threshold", "mult", position=3, trigger="residual_halfcash_multiple")}; '
            f'2025-1 E {E(V(be, "breakeven_multiple", "mult", position=2, metric="principal_loss"))} vs {V(wl, "threshold", "mult", position=2, trigger="breakeven_multiple")}. One month can flip them.', "Decide on the dated tests (Dec-26, May-27), with a tolerance band."),
           ("Data scope", "Exeter-only peers; no market prices, so no marks, P&amp;L or residual valuation.", "Add other subprime auto issuers' filings and a price source.")]
    lt = table([("", ""), ("Limitation", ""), ("What it means for our view", ""), ("Next step", "")],
               [[f'<span class="num">{i + 1}</span>', f"<b>{a}</b>", b, c] for i, (a, b, c) in enumerate(lim)], "lim")
    body = lt
    slides.append(("Limitations and Next Steps", "A simplified loss model and judgement thresholds are the main limits", body,
                   "cashflow near_term_check_summary (method runrate_cal, 6-month horizon), ex_breakeven_positions; credit-risk watchlist"))


    # ================= Appendix =================
    SLIDE[0] = "A1"
    lagv = E(V(lag, "change_lag1_vs_lag3", "usd", deal="2024-1").replace("−", ""))
    steps = [("1 · Data", ["SEC EDGAR filings for Exeter Automobile Receivables Trust", "Servicer reports (10-D): our 4 deals + 21 peers", "Prospectuses (424B5): terms, pools, Annex A history", "Ratings FWPs: initial ratings only"]),
             ("2 · Processing", ["One rerunnable pipeline: parse, build, validate", "Cross-source checks: prospectus vs servicer, roll-forwards, Annex A", "All checks pass this period"]),
             ("3 · Analysis", ["Saved scripts per role: collateral, cashflow, credit-risk", "Deals compared at the same age first", "Waterfall back-tested to reported balances, OC, residual cash"]),
             ("4 · Output", ["Web app and this deck display saved tables only", "Every deck number logged to its table and row", "Estimates in italic; proxies labelled"])]
    flow = '<div class="flow">' + '<div class="arrow">→</div>'.join(
        f'<div class="box"><div class="bt2">{t}</div><ul class="k">{"".join(f"<li>{x}</li>" for x in xs)}</ul></div>' for t, xs in steps) + "</div>"
    bottom = f'''<div class="cols" style="grid-template-columns: 1fr 1fr; margin-top:22px">
<div class="box"><div class="bt2">Scope and judgement</div><ul class="k"><li>No market prices: no marks or P&amp;L.</li><li>FRED used-car prices and unemployment downloaded for context; not used in this deck.</li>
<li>Recovery lag assumed 1 month; at 3 months, 2024-1 residual remaining cash changes by {lagv}.</li></ul></div>
<div class="box"><div class="bt2">AI and tool use</div><ul class="k"><li>Built with an AI agent team (Claude Code): lead, three analysts, dashboard engineer, reviewer.</li>
<li>Rule: every number is printed by a saved script and cited; no figures typed by hand.</li><li>Automated provenance check on every cited number.</li></ul></div></div>'''
    slides.append(("Appendix A1: Data, Processing and AI Use", "Public SEC filings only; every number traces to a saved script", flow + bottom,
                   "data/processed (pipeline: scripts/run_pipeline.sh); cashflow lag_residual_delta; drafts/2026-11/deck/deck_provenance.csv"))

    SLIDE[0] = "A2"
    cf = dict(subset="origin Oct-Dec, ages 16-36", horizon_months=6, selected=True)
    asm = [("Remaining losses", "Recent 6-month charge-off pace, deseasonalised, ×" + V(calf, "factor", "num2", **cf) + ", calendar seasonal shape", "×1.25 of expected", "×1.50 of expected"),
           ("Recoveries", "Trailing 6-month rate, 1-month lag", "×0.8, 2-month lag", "×0.8, 2-month lag"),
           ("Prepayment, yield", "Last 3 months, held constant", "Same", "Same"),
           ("Clean-up call", "At 5% of original pool, if it retires all notes", "Same", "Same")]
    sh = lambda s: f'<span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:{SC[s]};margin-right:5px"></span>{SC_NAME[s]}'
    at = table([("Assumption", "")] + [(sh(s), "") for s in SC], [[f"<b>{a[0]}</b>"] + list(a[1:]) for a in asm])
    cal6 = dict(subset="origin Oct-Dec, ages 16-36", horizon_months=6)
    items = [(lab, raw(hc, "mean_added_ratio", method=mth, **cal6), INK if mth != "runrate" else GREY, V(hc, "mean_added_ratio", "num2", method=mth, **cal6) + "x")
             for mth, lab in [("runrate", "Before calibration"), ("runrate_cal", "Calibrated, in sample"), ("runrate_cal_loo", "Leave one deal out"), ("runrate_cal_split", "Fit 2022, test 2023")]]
    cbar = hbars(items, 0, 1.2, w=540, labw=160, ref=1.0, ref_label="1.00x = unbiased", est=True)
    rows = [[dealtag(d)] + [E(V(ntc, col, "pct", deal=d, method=mth, horizon_months=6)) for col in ("residual_err_pct_of_actual", "net_loss_err_pct_of_actual") for mth in ("runrate", "runrate_cal")] for d in ("2024-1", "2025-1")]
    nk = table([("Deal", ""), ("Before", "r", "Residual cash error"), ("After", "r", "Residual cash error"), ("Before", "r", "Net loss error"), ("After", "r", "Net loss error")], rows)
    rsc = Src(f"findings/{P}/cashflow/tables/recovery_stress_calibration.csv", pd.read_csv(F / "cashflow/tables/recovery_stress_calibration.csv"))
    rcl = Src(f"findings/{P}/credit-risk/tables/position_calls_recsens.csv", pd.read_csv(F / "credit-risk/tables/position_calls_recsens.csv"))
    nchg = int(rcl.df.changed.astype(str).eq("True").sum())
    LOG.append({"slide": "A2", "table": rcl.label, "column": "changed", "row": "all", "value": nchg, "shown": "no call changes" if nchg == 0 else f"{nchg} changes"})
    rtest = (f'<h2 style="margin-top:18px">Recovery stress tested against Exeter history</h2><p class="small">Same-age recovery rates across '
             f'{V(rsc, "value", "int", item="n_deal_age_observations")} deal-months imply ×{V(rsc, "value", "num2", item="ratio_p25")} (downside, 25th percentile) and '
             f'×{V(rsc, "value", "num2", item="ratio_p05")} (severe, 5th percentile). We use ×{V(rsc, "value", "num2", item="current_downside_multiplier")} for both, so our stresses are harsher than history. '
             f'{"No call changes" if nchg == 0 else "Calls change"} under the history-based stress.</p>')
    a2 = (f'<div class="cols" style="grid-template-columns: 1.1fr 1fr"><div><h2>Scenario assumptions</h2>{at}{rtest}</div>'
          f'<div><h2>Back-test: predicted ÷ actual losses, 6 months ahead ({V(calf, "n", "int", **cf)} starts, 2022–23 deals)</h2>{cbar}'
          f'<h2 style="margin-top:18px">Near-term check, last 12 months (+ = over-stated)</h2>{nk}</div></div>')
    slides.append(("Appendix A2: Scenario Assumptions and Calibration", "Expected case is calibrated to the back-test; downside and severe are stresses on top", a2,
                   "cashflow assumptions_table, calibration_factor, hindcast_credibility (origin Oct-Dec subset), near_term_check_summary"))

    SLIDE[0] = "A3"
    pmb = Src(f"findings/{P}/cashflow/tables/proj_monthly_base.csv", pd.read_csv(F / "cashflow/tables/proj_monthly_base.csv"))
    wk = dict(deal="2025-1", t=1)
    wmon = V(pmb, "distribution_date", "mon", **wk)
    steps = [("Fees", "Servicing fee, then trustee and other fees up to a cap", "1–2"),
             ("Interest and loss cover, class by class (A → E)", "Each class: interest, then principal so the notes do not exceed the pool. This pays for the month's losses", "3–17"),
             ("Reserve account", "Top up to its required amount", "18"),
             ("OC build", "Extra principal to the notes until OC reaches its target", "19"),
             ("Fees above the cap", "", "20"),
             ("Residual (certificates)", "Everything left", "21")]
    flow = "".join(f'<div class="wstep"><div class="wn">{i + 1}</div><div><b>{a}</b>{f"<div class=sub>{b}</div>" if b else ""}</div><div class="wref">{"steps" if "–" in c else "step"} {c}</div></div>'
                   + ('<div class="wdown">↓</div>' if i < len(steps) - 1 else "") for i, (a, b, c) in enumerate(steps))
    U = lambda col: E(V(pmb, col, "usd", **wk))
    rows = [("<b>Pool</b>", ""), ("Beginning pool", U("pool_beg")), ("Gross charge-offs", U("gross_co")), ("Recoveries", U("net_recoveries")), ("Net loss", U("net_loss")), ("Ending pool", U("pool_end")),
            ("<b>Cash</b>", ""), ("Available funds", U("cash_in")), ("1–2 Fees", U("fees")), ("3–17 Note interest", U("note_interest")),
            ("3–19 Principal to notes (loss cover and OC)", U("principal_paid")), ("21 Residual", U("residual")),
            ("<b>After payment</b>", ""), ("OC", U("oc")), ("OC target", U("oc_target"))]
    wt = table([(f"2025-1, {wmon} distribution, expected case", ""), ("", "r")], [list(r) for r in rows], "small")
    a3w = (f'<div class="cols" style="grid-template-columns: 1fr 1fr"><div><h2>Monthly order of payments (EART 2025-1 prospectus, simplified)</h2>{flow}</div>'
           f'<div><h2>One projected month from the model</h2>{wt}<p class="note">OC is at target, so the residual is paid. Notes fall by less than the pool because the OC target shrinks with the pool; the release goes to the residual.</p></div></div>')
    slides.append(("Appendix A3: Cash Waterfall", "Excess spread covers losses first, then rebuilds OC; the residual gets what is left", a3w,
                   "EART 2025-1 424B5 (priority of payments); cashflow proj_monthly_base"))

    SLIDE[0] = "A4"
    rows = []
    for p in [7, 3, 6, 2, 4]:
        for m_ in ["residual_half_call", "residual_zero_call", "principal_loss"]:
            q = be.df[(be.df.position == p) & (be.df.metric == m_)]
            if not len(q):
                continue
            lb = str(q.iloc[0].is_lower_bound).lower() == "true"
            d = q.iloc[0].deal
            rows.append([f'{dealtag(d)} {label[p][7:]}', {"residual_half_call": "Remaining cash halves", "residual_zero_call": "Remaining cash to zero", "principal_loss": "First principal loss"}[m_],
                         E(("≥" if lb else "") + V(be, "breakeven_cnl_lb" if lb else "breakeven_cnl", "pct", position=p, metric=m_)), E(V(be, "base_lifetime_cnl", "pct", position=p, metric=m_)),
                         E(V(do, "lifetime_cnl", "pct", deal=d, scenario="downside_nocall")), E(V(do, "lifetime_cnl", "pct", deal=d, scenario="severe")),
                         E(("≥" if lb else "") + V(be, "breakeven_multiple_lb" if lb else "breakeven_multiple", "mult", position=p, metric=m_))])
    G = "Lifetime CNL"
    bt = table([("Position", ""), ("Event", ""), ("Break-even", "r", G), ("Expected", "r", G), ("Downside, no call", "r", G), ("Severe, with call", "r", G), ("Cushion", "r")], rows)
    rl = [(chip("reduce candidate"), "Two triggers breached, or one breached and two near"), (chip("watch"), "Any trigger near or breached"), (chip("hold"), "No trigger near or breached"),
          ("<b>Note gate</b>", "A note reaches warning only on a modelled principal loss (expected or downside) or a breached break-even"),
          ("<b>Tolerance</b>", "A multiple within 0.02x below its line counts as near, not breached"),
          ("<b>Margin line</b>", "Residuals: below zero (OC erodes, residual cash stops). Notes: below the 25th percentile of EART peers at the same age"),
          ("<b>Triggers</b>", "Break-even cushion, residual downside cash, OC below target, excess-spread margin, extensions, 60+ delinquency, interest shortfall, reserve draws")]
    rt = table([("", ""), ("Rule (dated 2026-12-06)", "")], [list(r) for r in rl])
    a3 = f'<div class="cols" style="grid-template-columns: 1.9fr 1fr"><div><h2>Break-evens: lifetime CNL at which each position is hurt</h2>{bt}</div><div><h2>Status rules</h2>{rt}</div></div>'
    slides.append(("Appendix A4: Break-evens and Status Rules", "Break-evens set each position's cushion; fixed rules turn triggers into calls", a3,
                   "cashflow ex_breakeven_positions, deal_outlook; credit-risk position_calls (rule), watchlist"))

    SLIDE[0] = "A5"
    COLS = [("Break-even cushion", ["breakeven_multiple", "residual_halfcash_multiple"]), ("Downside test", ["remaining_loss_multiple", "residual_downside_pct_of_base"]),
            ("Months OC below target", ["oc_below_target_months"]), ("Margin (3m)", ["xs_margin"]), ("Hard CE vs typical", ["ce_proxy_vs_typical"]),
            ("Extension rate", ["extension_rate"]), ("60+ delinquency", ["dq_60plus"]), ("Interest shortfall", ["interest_carryover"]), ("Reserve draws", ["reserve_draw"])]
    UK = {"x": "mult", "fraction": "pct", "usd": "usd", "months": "int", "pts": "pts"}
    STC = {"ok": "#067647", "near": "#f2b705", "breached": "#b42318"}  # near = bright amber, distinct from red
    rows = []
    for p in [7, 3, 6, 2, 4]:
        cells = [f'<b>{label[p]}</b>', chip(raw(mp, "call", pid=p))]
        for _, trigs in COLS:
            hit = [t_ for t_ in trigs if len(wl.df[(wl.df.position == p) & (wl.df.trigger == t_)])]
            if not hit:
                cells.append('<span class="sub">–</span>')
                continue
            t_ = hit[0]
            u = UK[raw(wl, "unit", position=p, trigger=t_)]
            st = raw(wl, "status", position=p, trigger=t_)
            cur, thr = V(wl, "current", u, position=p, trigger=t_), V(wl, "threshold", u, position=p, trigger=t_).replace("+0.0", "0.0")
            if t_ == "breakeven_multiple" and str(raw(be, "is_lower_bound", position=p, metric="principal_loss")).lower() == "true":
                cur = "≥" + cur
            cells.append(f'<span class="dot" style="background:{STC[st]}"></span>{cur}<div class="sub">line {thr}</div>')
        rows.append(cells)
    gt = table([("Position", ""), ("Call", "")] + [(c, "") for c, _ in COLS], rows, "pos wl")
    leg = (f'<div class="legend">' + "".join(f'<span><span class="dot" style="background:{c}"></span>{n}</span>' for n, c in [("OK", STC["ok"]), ("Near the line", STC["near"]), ("Breached", STC["breached"])])
           + '<span>Break-even and downside tests are model estimates; the rest are reported or proxies. Rules: appendix A4.</span></div>')
    slides.append(("Appendix A5: Watchlist", "Every test behind the calls, by position", leg + gt, "credit-risk watchlist, monitor_positions"))

    SLIDE[0] = "A6"
    terms = [("CNL", "Cumulative net loss: charge-offs minus recoveries since cutoff, as a share of the original pool."),
             ("Annualized net loss", "One month's net loss ÷ beginning pool × 12."),
             ("60+ delinquency", "Share of the pool more than 60 days past due."), ("Extension", "Servicer defers a payment and the loan becomes current; can hide delinquency."),
             ("Excess spread", "Loan interest left after servicing fee and note interest; the first cushion against losses (approximate: trustee fees ignored)."),
             ("Margin", "Excess spread minus net loss, annualized. Below zero, losses eat into OC."),
             ("OC", "Overcollateralization: pool balance above the notes. Below its target, all spare cash rebuilds OC and the residual receives nothing."),
             ("CE", "Credit enhancement: cushion beneath a note class as a share of the pool (hard CE excludes excess spread)."),
             ("Residual", "The deal's equity (certificates); paid last, first to lose cash."),
             ("Break-even / cushion", "Lifetime CNL at which a position is first hurt; cushion = break-even ÷ expected lifetime CNL."),
             ("Expected / downside / severe", "Calibrated central case; remaining losses ×1.25 / ×1.5 with weaker, slower recoveries."),
             ("Exeter history (Annex A)", "Static-pool loss curves of earlier Exeter deals, published in each prospectus; the same-age benchmark."),
             ("Conventions", "$m to 1 decimal; rates to 1 decimal; cushions to 2 decimals (calls sit on lines). Reported in roman, model estimates in italic.")]
    half = (len(terms) + 1) // 2
    tt = lambda ts: table([("Term", ""), ("Meaning", "")], [[f"<b>{a}</b>", b] for a, b in ts])
    a4 = f'<div class="cols" style="grid-template-columns: 1fr 1fr"><div>{tt(terms[:half])}</div><div>{tt(terms[half:])}</div></div>'
    slides.append(("Appendix A6: Definitions and Conventions", "Terms and conventions used in this deck", a4, "docs/glossary.md"))

    # ================= assemble =================
    cover = '''<section class="slide cover"><div class="in"><div class="k">Structured Credit</div>
<div class="ti">EART Portfolio Performance Review</div><div class="st">November 2026</div></div></section>'''
    pages = [cover] + [slide(s, t, b, src, i + 1) for i, (s, t, b, src) in enumerate(slides)]
    doc = f'<!doctype html><html><head><meta charset="utf-8"><title>EART portfolio review {P}</title><style>{CSS}</style></head><body>{"".join(pages)}</body></html>'
    (out / "deck.html").write_text(doc)
    with open(out / "deck_provenance.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["slide", "table", "column", "row", "value", "shown"])
        w.writeheader()
        w.writerows(LOG)
    subprocess.run(["node", str(ROOT / "scripts/deck/print_pdf.mjs"), str(out / "deck.html"), str(out / "deck.pdf")], check=True)
    for f in ("deck.html", "deck.pdf", "deck_provenance.csv"):
        print("wrote", out / f)


if __name__ == "__main__":
    main()
