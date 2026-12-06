import { useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { PLink, useApi, useCtx, useFindings } from "./api";
import { exNature, Cell, Chart, Col, DataTable, Exhibit, Num, Pending, ChartSpec, exRows, UNIT_KIND, exhibitPlain, parseSpec } from "./components";
import { colorFor, BAND } from "./theme";
import type { Kind } from "./fmt";
import { monthLabel, label, fmt } from "./fmt";
import { Chip, Fold, Gl, Headline, Spark, Stage, Tile, bySection } from "./ui";

export const Load = ({ d, err }: { d: any; err: string | null }) => err ? <div className="pending bad">{err}</div> : !d ? <Pending what="loading" /> : null;
const pend = (what: string) => <span className="pending" style={{ padding: "0 4px", margin: 0 }} title={`Pending: ${what}`}>pending</span>;
const Title = ({ t, q }: { t: string; q?: string }) => <div className="ptitle"><h1>{t}</h1>{q && <span>{q}</span>}</div>;
export const posId = (s: string) => Number(String(s).split(" ")[0]);

/** Shared identity columns so every Overview table reads the same way: # · Issuer · Deal (opens deal) · Class. Rows need id, deal, cls. */
export const idCols = (go: (p: string) => (e: any) => void, withPos = true): Col[] => [
  ...(withPos ? [{ key: "id", label: "#" }] : []),
  { key: "issuer", label: "Issuer", render: () => "EART" },
  { key: "deal", label: "Deal", render: r => <a className="cell" onClick={go(`/deals/${r.deal}`)}>{r.deal}</a> },
  ...(withPos ? [{ key: "cls", label: "Class" }] : []),
];
const clsShort = (c: any) => String(c ?? "").replace(/^Class /, "");

function MonitorDetail({ d, roles, rk, show, go }: { d: any; roles: any; rk: any[] | null | undefined; show: string; go: (p: string) => (e: any) => void }) {
  const ps = exRows(roles, "position_summary"), wl = exRows(roles, "watchlist");
  const RANK: Record<string, number> = { "reduce candidate": 0, watch: 1, hold: 2, closed: 3 };
  const sum = (id: number) => ps?.rows.find((x: any) => x.position === id);
  const posRows = d.positions.map((r: any) => { const s = sum(r.position); return { ...r, id: r.position, cls: clsShort(r.class), s, rank: RANK[s?.call] ?? 9, closed: s?.call === "closed" }; }).sort((x: any, y: any) => x.id - y.id);
  const dash = (r: any, el: any) => (r.closed ? "–" : el);
  const pos: Col[] = [...idCols(go),
    { key: "rank", label: "Status", render: r => r.s ? <Chip v={r.closed ? "repaid" : r.s.call} /> : pend("credit-risk position_summary") },
    { key: "face_held", label: "Face / share", render: r => (r.residual_share ? <Num v={r.residual_share} kind="pct" /> : <Cell r={r} c="face_held" f="position_monthly" />) },
    { key: "end_balance_held", label: "Current balance", render: r => r.residual_share ? "–" : dash(r, <Cell r={r} c="end_balance_held" f="position_monthly" />) },
    { key: "note_factor", label: "Factor", render: r => r.residual_share ? "–" : dash(r, <Cell r={r} c="note_factor" f="position_monthly" />) },
    { key: "coupon", label: "Coupon", render: r => r.residual_share ? "–" : <Cell r={r} c="coupon" f="position_monthly" /> },
    { key: "credit_enhancement", label: "Hard CE", render: r => r.residual_share ? "–" : dash(r, <Cell r={r} c="credit_enhancement" f="position_monthly" />) },
    { key: "ce6", label: "CE change 6m", render: r => r.s?.ce_change_6m == null ? "–" : <Num v={r.s.ce_change_6m} kind="pct" /> },
    { key: "cov", label: "Coverage (E)", render: r => r.s?.coverage_multiple == null ? "–" : <Num v={r.s.coverage_multiple} kind="mult" prov={{ nature: "estimate" }} /> },
    { key: "total_cash_received", label: "Cash this month", render: r => <Cell r={r} c="total_cash_received" f="position_monthly" /> },
    { key: "cash6", label: "Cash last 6m", render: r => r.s ? <Num v={r.s.cash_last6m} kind="usd" /> : "–" },
    { key: "cum_cash_received", label: "Cash since closing", render: r => <Cell r={r} c="cum_cash_received" f="position_monthly" /> },
  ];
  const deals: Col[] = [...idCols(go, false),
    ...([["months_seasoned", "Months seasoned"], ["pool_factor", "Pool factor"], ["cnl_ratio", "CNL"], ["annualized_net_loss_rate", "Net loss, ann."], ["dq_60_plus_pct", "60+ DQ"], ["extension_rate", "Extension rate"], ["oc_pct", "OC"], ["oc_target_pct_spec", "OC target"], ["residual_plus_class_n_cash", "Residual cash"]] as const)
      .map(([c, l]) => ({ key: c, label: l, render: (r: any) => <Cell r={r} c={c} f="deal_monthly" /> })),
    { key: "pc", label: "CNL percentile vs history", render: (r: any) => { const k = rk?.find((x: any) => x.deal === r.deal && x.metric === "cnl_ratio");
      return k ? <><Num v={k.hist_pctile_now} kind="ord" /> {k.pctile_change > 0 ? "▲" : k.pctile_change < 0 ? "▼" : "▬"}</> : pend("collateral rank_move_summary"); } },
  ];
  const SEV: Record<string, number> = { breached: 0, near: 1 };
  const alertRows = (wl?.rows ?? []).filter((r: any) => r.status !== "ok").map((r: any) => ({ ...r, id: r.position, cls: clsShort(r.cls), sev: SEV[r.status] ?? 2 }))
    .sort((x: any, y: any) => x.id - y.id || x.sev - y.sev);
  const alerts: Col[] = [...idCols(go),
    { key: "sev", label: "Status", render: r => <Chip v={r.status} /> },
    { key: "trigger", label: "Metric", render: r => label(r.trigger) },
    { key: "current", label: "Current", render: r => <Num v={r.current} kind={UNIT_KIND[r.unit] ?? "num"} prov={{ nature: r.nature }} /> },
    { key: "threshold", label: "Threshold", render: r => <Num v={r.threshold} kind={UNIT_KIND[r.unit] ?? "num"} /> },
  ];
  const open = (r: any) => go(`/positions/${r.id}`)({ stopPropagation() {} });
  return <>
    {show === "positions" && <DataTable cols={pos} rows={posRows} name="positions" noCsv onRow={open} rowClass={r => (r.closed ? "closed" : "")} />}
    {show === "collateral" && <DataTable cols={deals} rows={d.deals.map((r: any) => ({ ...r, issuer: "EART" }))} name="collateral_snapshot" noCsv onRow={r => go(`/deals/${r.deal}`)({ stopPropagation() {} })} />}
    {show === "alerts" && (wl ? <DataTable name="alerts" cols={alerts} rows={alertRows} noCsv onRow={open} /> : <Pending what="credit-risk watchlist" />)}
  </>;
}

/** Page 1. Question: is anything wrong, and where? Headline + tiles + positions + deal cards; the v1 tables sit under Detail. */
export function Monitor() {
  const { period, to, meta } = useCtx(); const nav = useNavigate();
  const { d, err } = useApi(`/api/portfolio?period=${period}`);
  const rk = useApi(`/api/rank?period=${period}`).d?.rows as any[] | null | undefined;
  const F = useFindings();
  const cpRows = useApi(`/api/table/cashflow/closed_positions?period=${period}`).d?.rows as any[] | null | undefined;
  if (!d || !F.roles) return <Load d={d} err={err} />;
  const mon = bySection(F.all, "monitor");
  const main = mon.find(e => !e.headline && Array.isArray(e.rows) && e.rows[0] && "call" in e.rows[0] && "top_trigger" in e.rows[0]);
  const prot = mon.find(e => Array.isArray(e.rows) && e.rows[0] && "oc_gap" in e.rows[0] && "months_below_target" in e.rows[0]);
  const RANK: Record<string, number> = { "reduce candidate": 0, watch: 1, hold: 2, closed: 3 };
  const nat = (c: string) => ({ ...exhibitPlain(main!, c) });
  const cpv = { nature: "reported", text: `findings/${period}/cashflow/tables/closed_positions.csv` };
  const rows = (main?.rows ?? []).map((r: any) => { const id = posId(r.position), p = meta.positions.find((x: any) => x.position === id), pp = d.positions.find((x: any) => x.position === id);
    return { ...r, id, deal: p?.deal, cls: String(p?.class ?? "").replace(/^Class /, ""), cusip: pp?.cusip ?? (p?.residual_share ? "certificates" : "144A, none"),
      rank: RANK[r.call] ?? 9, bal: p?.residual_share ? null : p?.face_held_usd, cush: parseFloat(String(r.cushion_estimate).replace(/[^0-9.]/g, "")) || null, closed: r.call === "closed",
      cp: cpRows?.find((x: any) => x.position === id) }; }).sort((x: any, y: any) => x.id - y.id);
  const dealsP = meta.deals.filter((x: any) => x.portfolio);
  const go = (path: string) => (e: any) => { e.stopPropagation(); nav(to(path)); };
  const curves = dealsP.map((dl: any) => F.all.find(e => e.scope === `deal:${dl.deal}` && /band=/.test(e.chart ?? "") && Array.isArray(e.rows)));
  const all = curves.flatMap((c: any) => c?.rows ?? []);
  const yMax = Math.max(0, ...all.flatMap((r: any) => [r.deal_cnl, r.annexa_cnl_p90, r.peer_cnl_p90].filter((v: any) => v != null)));
  const xMax = Math.max(1, ...all.map((r: any) => r.months_seasoned ?? 0));
  const xEnd = Math.ceil(xMax / 6) * 6, xTicks = Array.from({ length: xEnd / 6 + 1 }, (_, i) => i * 6); // months since cutoff, every 6
  const cols: Col[] = [
    ...idCols(go),
    { key: "cusip", label: "CUSIP", render: r => <span className="mono">{r.cusip}</span> },
    { key: "rank", label: "Status", render: r => <Chip v={r.closed ? "repaid" : r.call} /> },
    { key: "bal", label: "Balance / share", render: r => r.closed ? "–" : <Num v={r.balance_or_share} prov={nat("balance_or_share")} /> },
    { key: "cush", label: "Cushion (E)", render: r => r.closed ? "–" : <Num v={r.cushion_estimate} prov={{ ...nat("cushion_estimate"), nature: "estimate" }} /> },
    { key: "cash_last_6m", label: "Cash last 6m", render: r => <><Num v={r.cash_last_6m} kind="usd" prov={nat("cash_last_6m")} /> {!r.closed && <Spark v={d.monthly_cash.filter((m: any) => m.position === r.id).map((m: any) => m.total_cash_received)} />}</> },
    { key: "top_trigger", label: "Top trigger", render: r => r.closed ? (r.cp ? <>repaid <Num v={r.cp.repaid_date} kind="date" prov={cpv} /></> : "repaid") : r.top_trigger },
  ];
  return (<>
    <h3 style={{ marginTop: 4 }}>Deals</h3>
    <div className="legendnote"><span><i style={{ height: 3, background: "#1b2430" }} />Deal (in its colour)</span><span><i style={{ height: 0, borderTop: "2px dashed #111" }} />Exeter median</span>
      <span title="Exeter's earlier deals (2018-1 to 2024-5, prospectus Annex A static pools), 10th–90th percentile at the same age"><i style={{ background: BAND, opacity: .5 }} />Exeter range</span>
      <span title="The other EART deals in our dataset (2022-1 to 2026-4), 10th–90th percentile at the same age"><i style={{ background: "#e7c9a5", opacity: .6 }} />Peer range</span></div>
    <div className="deal-cards">{dealsP.map((dl: any, i: number) => {
      const r = d.deals.find((x: any) => x.deal === dl.deal); const pr = prot?.rows.find((x: any) => x.deal === dl.deal);
      const pc = rk?.find((x: any) => x.deal === dl.deal && x.metric === "cnl_ratio");
      const curve = curves[i]; const sp = curve && parseSpec(curve.chart);
      return <div key={dl.deal} className="card dealcard"><div className="dh"><PLink to={`/deals/${dl.deal}`}><b className="dname" style={{ borderColor: colorFor([dl.deal])[dl.deal] }}>{dl.deal}</b></PLink></div>
        <div className="kv"><span><Gl term="OC">OC</Gl> vs target</span><b>{pr ? <Chip v={pr.months_below_target > 0 ? "below" : "at target"} /> : pend("credit-risk OC table")}</b></div>
        <div className="kv"><span><Gl term="CNL">CNL</Gl> percentile vs Exeter history</span><b>{pc ? <Num v={pc.hist_pctile_now} kind="ord" prov={{ nature: "Reported" }} /> : pend("collateral rank_move_summary")}</b></div>
        <div className="kv"><span>Net loss, annualized (latest month)</span><b>{r ? <Cell r={r} c="annualized_net_loss_rate" f="deal_monthly" /> : "–"}</b></div>
        <div className="kv"><span>60+ day delinquency</span><b>{r ? <Cell r={r} c="dq_60_plus_pct" f="deal_monthly" /> : "–"}</b></div>
        <div className="kv"><span>Residual cash this month</span><b>{r ? <Cell r={r} c="residual_plus_class_n_cash" f="deal_monthly" /> : "–"}</b></div>
        {curve && sp ? <Chart rows={curve.rows} spec={{ ...sp, yDomain: [0, yMax] }} xDomain={[0, xEnd]} xTicks={xTicks} height={150} mini plotLabel="Cumulative net loss"
          names={{ [sp.y[0]]: "Deal", __line0: "Exeter median", __band0: "Exeter range", __band1: "Peer range" }} colors={{ [sp.y[0]]: colorFor([dl.deal])[dl.deal] }} /> : <Pending what="collateral CNL curve with band" />}
      </div>; })}</div>
    <h3>Positions</h3>
    {!main ? <Pending what="credit-risk monitor_positions table (section: monitor)" /> :
      <DataTable cols={cols} rows={rows} name="positions" noCsv onRow={r => nav(to(`/positions/${r.id}`))} rowClass={r => (r.closed ? "closed" : "")} />}
    <DetailTabs d={d} roles={F.roles} rk={rk} go={go} />
  </>);
}

function DetailTabs({ d, roles, rk, go }: { d: any; roles: any; rk: any; go: (p: string) => (e: any) => void }) {
  const [t, setT] = useState<string | null>(null);
  const tabs: [string, string][] = [["alerts", "Alerts"], ["positions", "Position details"], ["collateral", "Collateral snapshot"]];
  return <><div className="dtabs">{tabs.map(([k, l]) => <button key={k} className={t === k ? "on" : ""} onClick={() => setT(t === k ? null : k)}>{l}</button>)}</div>
    {t && <MonitorDetail d={d} roles={roles} rk={rk} show={t} go={go} />}</>;
}

/** One metric, all four deals on one chart, one shared same-age benchmark band. Reads collateral's long tables; computes nothing. */
export function MetricChart({ metric, title, nature, deals, dm, pb, ps, sel, annexa, zero, worse = "higher" }: { metric: string; title: string; nature: string; deals: string[]; dm: any[] | null; pb: any[] | null; ps: any[] | null;
  sel: string | null; annexa?: boolean; zero?: boolean; worse?: "higher" | "lower" }) {
  const { to } = useCtx(); const nav = useNavigate();
  if (!dm || !pb) return <div className="card mchart"><div className="mrowh"><h3>{title}</h3></div><Pending what={`collateral deal_metrics_by_age / peer_bands_by_age (${metric})`} /></div>;
  const band = (m: string, p: string) => pb.filter(r => r.metric === m && r.peer_p10 != null).map(r => ({ months_seasoned: r.months_seasoned, [`${p}10`]: r.peer_p10, [`${p}90`]: r.peer_p90, [`${p}med`]: r.peer_median }));
  const own = dm.filter(r => r.metric === metric && deals.includes(r.deal));
  const x1 = Math.ceil(Math.max(...own.map(r => r.months_seasoned)) / 6) * 6, xTicks = Array.from({ length: x1 / 6 + 1 }, (_, i) => i * 6); // axis ends at our oldest deal
  const rows = [...own, ...[...band(metric, "p"), ...(annexa ? band("cnl_annexa", "a") : [])].filter(r => r.months_seasoned <= x1)];
  const spec = annexa ? "line x=months_seasoned y=value series=deal band=a10,a90 band2=p10,p90 line2=amed" : "line x=months_seasoned y=value series=deal band=p10,p90 line2=pmed";
  const sp = parseSpec(spec)!;
  const vals = rows.flatMap((r: any) => ["value", "p10", "p90", "a10", "a90"].map(c => r[c]).filter((v: any) => typeof v === "number"));
  const names: Record<string, string> = annexa ? { __band0: "Exeter range", __band1: "Peer range", __line0: "Exeter median" } : { __band0: "Peer range", __line0: "Peer median" };
  const st = (deal: string, asof: string) => ps?.find(r => r.deal === deal && r.metric === metric && r.asof === asof);
  return <div className="card mchart">
    <div className="mrowh"><h3>{title}</h3><span className={`badge ${nature}`}>{nature}</span></div>
    <Chart rows={rows} spec={{ ...sp, yDomain: [Math.min(0, ...vals), Math.max(0, ...vals)], kind: "pct", ...(zero ? { ref: 0 } : {}) }} xDomain={[0, x1]} xTicks={xTicks} height={220} mini names={names}
      colors={colorFor(deals)} muted={sel ? deals.filter(d => d !== sel) : []} bandFills={annexa ? undefined : ["#e7c9a5"]} />
    <div className="pstat">{deals.map(d => { const n = st(d, "now"), o = st(d, "6m_ago");
      const bad = (v: number) => (worse === "higher" ? v : 1 - v); // 0 = best, 1 = worst
      const cls = n ? (bad(n.peer_pctile) >= 0.75 ? "pbad" : bad(n.peer_pctile) <= 0.25 ? "pgood" : "") : "";
      return <a key={d} className="cell" onClick={() => nav(to(`/deals/${d}`))}><i style={{ background: colorFor([d])[d] }} />{d} <b className={cls}>{n ? fmt(n.peer_pctile, "ord") : "–"}</b>{o ? <span className="muted"> ({fmt(o.peer_pctile, "ord")})</span> : null}</a>; })}</div>
  </div>;
}

/** Performance: monitoring charts of the collateral (no narrative; the monthly story lives in the IC deck). */
export function Performance() {
  const F = useFindings(); const { period, meta } = useCtx();
  const T = (n: string) => useApi(`/api/table/collateral/${n}?period=${period}`).d?.rows as any[] | null | undefined;
  const dm = T("deal_metrics_by_age") ?? null, pb = T("peer_bands_by_age") ?? null, ps = T("peer_status") ?? null;
  const [tab, setTab] = useState<string | null>(null);
  const [sel, setSel] = useState<string | null>(null);
  if (!F.roles) return <Pending what="loading" />;
  const wd = F.all.find(e => e.id === "why_deals_differ_table" && Array.isArray(e.rows));
  const mg = F.all.find(e => e.id === "margin_last12_by_deal");
  const deals = meta.deals.filter((x: any) => x.portfolio).map((x: any) => x.deal) as string[];
  const KIND: Record<string, Kind> = { pct: "pct", int: "int" };
  const line = (c: string, dash = false) => ({ height: 0, borderTop: `2px ${dash ? "dashed" : "solid"} ${c}` });
  const tabs: [string, string][] = [["explore", "Metric explorer"], ["mix", "Pool mix at cutoff"]];
  const p = { deals, dm, pb, ps, sel };
  return (<>
    <div className="perfbar"><span className="dsel">{deals.map(d => <button key={d} className={sel === d ? "on" : ""} onClick={() => setSel(sel === d ? null : d)}><i style={{ background: colorFor([d])[d] }} />{d}</button>)}</span>
      <span className="legendnote"><span><i style={line("#111", true)} />Median</span><span><i style={{ background: BAND, opacity: .5 }} />Exeter range</span><span><i style={{ background: "#e7c9a5", opacity: .6 }} />Peer range</span></span>
      <span className="muted pnote">Under each chart: percentile vs peers at the same age, 6 months ago in brackets · <b className="pbad">red</b> = worst quarter, <b className="pgood">green</b> = best quarter</span></div>
    <div className="grid2">
      <MetricChart {...p} metric="cnl_ratio" title="Cumulative net loss" nature="reported" annexa />
      <MetricChart {...p} metric="net_loss_t3" title="Net loss, annualized (3m avg)" nature="reported" />
      <MetricChart {...p} metric="dq_60_plus_pct" title="60+ day delinquency" nature="reported" />
      <MetricChart {...p} metric="extension_rate" title="Extension rate" nature="reported" />
      <MetricChart {...p} metric="margin_t3" worse="lower" title="Excess spread minus net loss (3m avg)" nature={mg ? exNature(mg) : "estimate"} zero />
      <div className="card mchart"><div className="mrowh"><h3>Pool comparison at the same age</h3>{wd && <span className="badge reported">reported</span>}{wd && <span className="muted">{wd.rows[0]?.months_seasoned} months since cutoff</span>}</div>
        {wd ? <DataTable noCsv name="pool_comparison" rows={wd.rows} cols={[{ key: "driver", label: "Metric" },
          ...deals.map(dl => ({ key: dl, label: dl, render: (r: any) => <Num v={r[dl]} kind={KIND[r.unit] ?? "num"} /> }))]} /> : <Pending what="collateral why_deals_differ_table" />}</div>
    </div>
    <div className="dtabs">{tabs.map(([k, l]) => <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(tab === k ? null : k)}>{l}</button>)}</div>
    {tab === "explore" && <Explorer />}{tab === "mix" && <PoolMix />}
  </>);
}

const METRICS: [string, string][] = [["cnl", "CNL"], ["annualized_net_loss", "Annualized net loss"], ["gross_co", "Annualized gross charge-off"], ["dq_31_plus", "31+ DQ"], ["dq_60_plus", "60+ DQ"],
  ["extension_rate", "Extension rate"], ["recovery", "Cumulative recovery rate"], ["pool_factor", "Pool factor"], ["excess_spread", "Excess spread (proxy)"], ["abs_speed", "ABS prepay speed"]];
function Explorer() {
  const { period, meta } = useCtx();
  const [metric, setMetric] = useState("cnl"); const [axis, setAxis] = useState("months_seasoned");
  const [peers, setPeers] = useState(false); const [hist, setHist] = useState(false); const [win, setWin] = useState(0);
  const { d, err } = useApi(`/api/collateral?period=${period}&metric=${metric}&peers=${peers}&history=${hist && metric === "cnl"}`);
  const posDeals = meta.deals.filter((x: any) => x.portfolio).map((x: any) => x.deal) as string[];
  const [sel, setSel] = useState<string | null>(null);
  const cut = win && meta.periods.length > win ? meta.periods[meta.periods.length - win] : "";
  const xk = axis === "months_seasoned" ? "months_seasoned" : "distribution_date";
  const main = useMemo(() => {
    if (!d || !d.column) return [];
    const r = d.rows.filter((x: any) => axis === "months_seasoned" || !cut || x.distribution_date >= cut).map((x: any) => ({ [xk]: x[xk], y: x[d.column], s: x.deal }));
    const h = axis === "months_seasoned" ? d.history.map((x: any) => ({ [xk]: x.months_seasoned, y: x.value, s: `Exeter ${x.securitization}` })) : [];
    return [...h, ...r];
  }, [d, axis, cut]);
  const others = useMemo(() => [...new Set(main.map((r: any) => r.s))].filter((s: any) => !posDeals.includes(s)) as string[], [main]);
  const xs = main.map((r: any) => r[xk]).filter((v: any) => typeof v === "number");
  const x1 = xs.length ? Math.ceil(Math.max(...xs) / 6) * 6 : 0;
  const ys = main.map((r: any) => r.y).filter((v: any) => typeof v === "number");
  const spec: ChartSpec = { type: "line", x: xk, y: ["y"], series: "s", bands: [], lines: [], kind: d?.metric === "pool_factor" ? "num" : "pct", ...(ys.length ? { yDomain: [Math.min(0, ...ys), Math.max(...ys)] as [number, number] } : {}) };
  const Seg = ({ v, set, opts }: { v: any; set: (x: any) => void; opts: [any, string][] }) => <span className="seg">{opts.map(([k, l]) => <button key={String(k)} className={v === k ? "on" : ""} onClick={() => set(k)}>{l}</button>)}</span>;
  return <div className="card explorer">
    <div className="exctl">
      <label className="exlab">Metric</label><select className="ui" value={metric} onChange={e => setMetric(e.target.value)}>{METRICS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
      <label className="exlab">X-axis</label><Seg v={axis} set={setAxis} opts={[["months_seasoned", "Months since cutoff"], ["distribution_date", "Calendar"]]} />
      {axis === "distribution_date" && <><label className="exlab">Window</label><Seg v={win} set={setWin} opts={[[0, "All"], [24, "24m"], [12, "12m"]]} /></>}
      <label className="exlab">Compare</label>
      <span className="seg"><button className={peers ? "on" : ""} onClick={() => setPeers(!peers)}>Peer deals</button>
        <button className={hist ? "on" : ""} disabled={metric !== "cnl" || axis !== "months_seasoned"} title="Exeter history (Annex A) exists for cumulative net loss only, by age" onClick={() => setHist(!hist)}>Exeter history</button></span>
    </div>
    <div className="perfbar"><span className="dsel">{posDeals.map(dl => <button key={dl} className={sel === dl ? "on" : ""} onClick={() => setSel(sel === dl ? null : dl)}><i style={{ background: colorFor([dl])[dl] }} />{dl}</button>)}</span>
      {(peers || hist) && <span className="legendnote"><span><i style={{ height: 0, borderTop: "2px solid #c3c8d0" }} />{[peers && "peer deals", hist && "Exeter history"].filter(Boolean).join(" and ")} (grey)</span></span>}</div>
    {!d ? <Load d={d} err={err} /> : !d.column ? <Pending what="ABS speed by deal: collateral analyst table (abs_speed_estimate)" /> :
      <Chart rows={main} spec={spec} height={360} mini colors={colorFor(posDeals)} muted={[...others, ...(sel ? posDeals.filter(x => x !== sel) : [])]}
        {...(axis === "months_seasoned" ? { xDomain: [0, x1] as [number, number], xTicks: Array.from({ length: x1 / 6 + 1 }, (_, i) => i * 6) } : {})} />}
  </div>;
}

/** Pool composition at cutoff (424B5 strats), one card per dimension: buckets as rows, deals as columns, light data bars. */
function PoolMix() {
  const { period, meta } = useCtx();
  const { d, err } = useApi(`/api/collateral?period=${period}`);
  const posDeals = meta.deals.filter((x: any) => x.portfolio).map((x: any) => x.deal) as string[];
  if (!d) return <Load d={d} err={err} />;
  const dimOf = (x: string) => (x === "LTV" ? "Wholesale LTV" : x); // 2025-1's prospectus titles the same table "LTV"
  const clean = (b: string) => b.replace(/\(\d\)$/, "").replace("®", "").replace("Weighted Average Wholesale LTV", "Weighted Average LTV").replace(/^Weighted Average.*$/, "Weighted average");
  const strat = ([dim, title]: [string, string]) => {
    const rows = d.strats.filter((s: any) => dimOf(s.dimension) === dim && /% of Aggregate|Percent of Aggregate/.test(s.column)).map((r: any) => ({ ...r, b: clean(r.bucket) })).filter((r: any) => r.b !== "Total");
    const buckets = [...new Set(rows.map((r: any) => r.b))] as string[];
    const max = Math.max(...rows.filter((r: any) => r.b !== "Weighted average").map((r: any) => r.value));
    return <div key={dim} className="card pmix"><h4>{title}</h4><table><thead><tr><th>{dim === "APR" ? "APR" : "Bucket"}</th>{posDeals.map(x => <th key={x} className="r"><i style={{ background: colorFor([x])[x] }} />{x}</th>)}</tr></thead>
      <tbody>{buckets.map(b => { const wa = b === "Weighted average";
        return <tr key={b} className={wa ? "wa" : ""}><td>{b}</td>{posDeals.map(x => { const r = rows.find((q: any) => q.b === b && q.deal === x);
          const v = r?.value; const kind: Kind = wa && v > 2 ? "int" : "pct";
          return <td key={x} className="r" style={!wa && v != null ? { backgroundImage: "linear-gradient(rgba(31,95,168,.45), rgba(31,95,168,.45))", backgroundSize: `${(v / max) * 100}% 3px`, backgroundPosition: "right bottom", backgroundRepeat: "no-repeat" } : undefined}>{v != null ? <Num v={v} kind={kind} /> : "–"}</td>; })}</tr>; })}</tbody></table></div>;
  };
  return <div className="grid2">{([["Credit Bureau Score", "Credit bureau score (FICO-type)"], ["Proprietary Credit Score", "Exeter proprietary score"], ["Wholesale LTV", "Loan-to-value (wholesale)"],
    ["Original Term to Scheduled Maturity", "Original term (months)"], ["APR", "APR"]] as [string, string][]).map(strat)}</div>;
}


export const SCEN = ["base", "downside", "severe"];
export const SC_COLOR: Record<string, string> = { proj_base: "#2f6fb3", proj_downside: "#e08a00", proj_severe: "#b4235a" }  // same as the IC deck;
export const SC_NAME: Record<string, string> = { base: "Expected", downside: "Downside", severe: "Severe" };
export const BE_COLORS = ["#111827", "#6b7280"]; // break-evens: black / grey dashed, so red stays "severe"

/** One deal: actual cumulative net loss (reported) then base/downside/severe paths from today (cashflow estimates), held classes' break-evens. */
/** Today's distribution date and the 6th projected month (for the shaded window). */
export const projWindow = (meta: any, period: string, proj: any[] | null | undefined) => {
  const today = meta.period_dates.find((p: any) => p.period === period)?.distribution_date;
  const p = (proj ?? []).filter(r => r.series === "base" || r.scenario === "base").map(r => r.distribution_date).sort();
  return { today, in6: p[5] ?? today };
};
/** Held classes' break-even CNL (cashflow ex_breakeven_positions): first principal loss for notes, residual cash halves for residuals. */
export const beLines = (be: any[] | null | undefined, deal: string, pos?: string) => (be ?? []).filter(r => r.deal === deal && (pos == null || String(r.position) === pos) && (r.metric === "principal_loss" || r.metric === "residual_half_call")).map(r => {
  const lb = String(r.is_lower_bound).toLowerCase() === "true";
  return { v: lb ? r.breakeven_cnl_lb : r.breakeven_cnl, lb, label: r.cls === "Residual" ? "Residual cash halves" : `Class ${r.cls} first loss` }; });
export function ProjectionChart({ deal, actual, proj, be, sc, today, in6, height = 230, title = true }: { height?: number; title?: boolean; deal: string; actual: any[]; proj: any[] | null | undefined; be: any[]; sc: string[]; today: string; in6: string }) {
  if (!proj) return <div className="card mchart"><Pending what={`cashflow ex_${deal}_cnl_vs_breakeven`} /></div>;
  const m = new Map<string, any>();
  const put = (dt: string, k: string, v: any) => { const o = m.get(dt) ?? { distribution_date: dt }; o[k] = v; m.set(dt, o); };
  actual.forEach(r => put(r.distribution_date, "actual", r.cnl_ratio));
  const last = actual[actual.length - 1];
  SCEN.forEach(s => last && put(last.distribution_date, `proj_${s}`, last.cnl_ratio)); // paths start from today's reported value
  proj.filter(r => SCEN.includes(r.series)).forEach(r => put(r.distribution_date, `proj_${r.series}`, r.cnl));
  const beCols = be.map((_, i) => `be${i}`);
  const rows = [...m.values()].sort((x, y) => (x.distribution_date < y.distribution_date ? -1 : 1)).map(o => ({ ...o, ...Object.fromEntries(be.map((b, i) => [`be${i}`, b.v])) }));
  const ys = ["actual", ...sc.map(s => `proj_${s}`)];
  const vals = rows.flatMap(r => [...ys, ...beCols].map(c => r[c]).filter((v: any) => typeof v === "number"));
  const names: Record<string, string> = { actual: "Actual", proj_base: "Expected", proj_downside: "Downside", proj_severe: "Severe", ...Object.fromEntries(be.map((b, i) => [`__line${i}`, b.label])) };
  const yearTicks = rows.map(r => r.distribution_date).filter((d: string, i: number, a: string[]) => i > 0 && d.slice(0, 4) !== a[i - 1].slice(0, 4)); // first month of each year
  return <div className={title ? "card mchart" : ""}>
    {title && <div className="mrowh"><PLink to={`/deals/${deal}`}><b className="dname" style={{ borderColor: colorFor([deal])[deal] }}>{deal}</b></PLink></div>}
    <div className="legendnote belist">{be.map((b, i) => <span key={i}><i style={{ height: 0, borderTop: `2px dashed ${BE_COLORS[i]}` }} />{b.label} <b>{b.lb ? "≥" : ""}{fmt(b.v, "pct")}</b></span>)}</div>
    <Chart rows={rows} spec={{ type: "line", x: "distribution_date", y: ys, bands: [], lines: beCols, kind: "pct", yDomain: [0, Math.max(...vals)] }} height={height} mini names={names}
      colors={{ actual: "#1b2430", ...SC_COLOR }} lineColors={BE_COLORS} span={[today, in6]} xTicks={yearTicks as any} xLabels={Object.fromEntries(yearTicks.map(d => [d, d.slice(0, 4)]))}
      marks={[{ x: today, label: "today" }]} />
  </div>;
}

/** Page 3. What next: collateral paths, deals after 6 months, positions, what would change our view. All model estimates; no narrative (the story is in the deck). */
export function Outlook() {
  const F = useFindings(); const { period, meta, to } = useCtx(); const nav = useNavigate();
  const [sc, setSc] = useState<string[]>(["base", "downside", "severe"]);
  const [tab, setTab] = useState<string | null>(null);
  const T = (role: string, n: string) => useApi(`/api/table/${role}/${n}?period=${period}`).d?.rows as any[] | null | undefined;
  const coll = useApi(`/api/collateral?period=${period}&metric=cnl`).d;
  const oc = T("cashflow", "deal_oc_es_summary"), co = T("cashflow", "collateral_outlook"), om = T("cashflow", "ex_outcome_matrix"), be = T("cashflow", "ex_breakeven_positions");
  const ww = T("credit-risk", "what_would_change"), mp = T("credit-risk", "monitor_positions"), asm = T("cashflow", "assumptions_table"), hc = T("cashflow", "hindcast_credibility");
  const pj: Record<string, any[] | null | undefined> = { "2024-1": T("cashflow", "ex_2024-1_cnl_vs_breakeven"), "2024-5": T("cashflow", "ex_2024-5_cnl_vs_breakeven"), "2025-1": T("cashflow", "ex_2025-1_cnl_vs_breakeven") };
  if (!F.roles || !coll) return <Pending what="loading" />;
  const go = (path: string) => (e: any) => { e.stopPropagation(); nav(to(path)); };
  const pd = meta.period_dates.find((p: any) => p.period === period);
  const today = pd?.distribution_date ?? coll.rows.filter((r: any) => r.portfolio).map((r: any) => r.distribution_date).sort().pop();
  const openPos = meta.positions.filter((p: any) => !(mp ?? []).some((r: any) => String(r.position).split(" ")[0] === String(p.position) && r.call === "closed"));
  const deals = Object.keys(pj).filter(d => openPos.some((p: any) => p.deal === d));
  const beFor = (deal: string) => beLines(be, deal);
  const in6 = (() => { const p = pj[deals[0]]?.filter(r => r.series === "base").map(r => r.distribution_date).sort() ?? []; return p[5] ?? today; })();
  const by = (rows: any[] | null | undefined, k: (r: any) => boolean) => (rows ?? []).filter(k);
  const scen = (rows: any[], col: string, kind: Kind) => { const v = sc.map(s => rows.find(r => r.scenario === s)).filter(Boolean);
    return v.length ? <span className="estv">{v.map((r: any) => (r[col] == null || r[col] === "" ? "–" : fmt(r[col], kind))).join(" / ")}</span> : "–"; };
  /** One metric → one sub-column per selected scenario that the source table has (header coloured by scenario). */
  const grp = (src: any[] | null | undefined, title: string, col: string, kind: Kind, pick: (r: any) => any[]): Col[] => sc.filter(s => (src ?? []).some(r => r.scenario === s)).map(s => ({
    key: `${col}_${s}`, group: title, label: <span style={{ color: SC_COLOR["proj_" + s] }}>{SC_NAME[s]}</span>, sortVal: (r: any) => pick(r).find((q: any) => q.scenario === s)?.[col],
    render: (r: any) => { const q = pick(r).find((x: any) => x.scenario === s); return q && q[col] != null && q[col] !== "" ? <span className="estv">{fmt(q[col], kind)}</span> : "–"; } }));
  const chip = (call: string) => <Chip v={call} />;
  // deal rows
  const dealRows = deals.map(d => ({ deal: d, issuer: "EART", oc: by(oc, r => r.deal === d), co: by(co, r => r.deal === d) }));
  const dealCols: Col[] = [...idCols(go, false),
    { key: "nl6", label: "Net loss rate, last 6m", render: r => r.co[0] ? fmt(r.co[0].last6_annualized_nl_rate, "pct") : "–" },
    ...grp(co, "Net loss rate, next 6m", "next6_annualized_nl_rate", "pct", r => r.co),
    ...grp(oc, "Excess spread, next 6m", "avg_excess_spread", "pct", r => r.oc),
    ...grp(oc, "OC vs target after 6m", "oc_gap_after_6m", "usd", r => r.oc),
    ...grp(oc, "First residual cash", "first_residual_month", "date", r => r.oc),
  ];
  // position rows
  const posRows = openPos.map((p: any) => { const id = p.position, m = (mp ?? []).find((r: any) => String(r.position).split(" ")[0] === String(id));
    const b = (be ?? []).find(r => String(r.position) === String(id) && (r.metric === "principal_loss" || r.metric === "residual_half_call"));
    return { id, deal: p.deal, cls: String(p.class).replace(/^Class /, ""), call: m?.call, rank: ({ "reduce candidate": 0, watch: 1, hold: 2 } as any)[m?.call] ?? 9, last6: m?.cash_last_6m,
      om: by(om, r => String(r.position) === String(id)), be: b, bem: b ? (String(b.is_lower_bound).toLowerCase() === "true" ? b.breakeven_multiple_lb : b.breakeven_multiple) : null }; });
  const posCols: Col[] = [...idCols(go),
    { key: "rank", label: "Status", render: r => r.call ? chip(r.call) : "–" },
    { key: "last6", label: "Cash last 6m", render: r => <Num v={r.last6} kind="usd" /> },
    ...grp(om, "Cash next 6m", "total_cash_next6", "usd", r => r.om),
    ...grp(om, "Cash to end", "total_cash_to_end", "usd", r => r.om),
    { key: "pay", label: "Payoff (expected)", render: r => { const q = r.om.find((x: any) => x.scenario === "base"); return q ? <span className="estv">{fmt(q.expected_payoff_date, "date")}</span> : "–"; } },
    { key: "bem", label: "Break-even multiple", render: r => r.bem == null ? "–" : <span className="estv">{r.be && String(r.be.is_lower_bound).toLowerCase() === "true" ? "≥" : ""}{fmt(r.bem, "mult2")}</span> },
    ...grp(om, "Principal loss", "principal_loss", "usd", r => (r.cls === "Residual" ? [] : r.om)),
  ];
  // what would change
  const wwRows = (prim: boolean) => (ww ?? []).filter(r => (String(r.primary).toLowerCase() === "true") === prim).map(r => { const p = meta.positions.find((q: any) => q.position === r.position_id);
    return { ...r, id: r.position_id, deal: p?.deal, cls: String(p?.class ?? "").replace(/^Class /, "") }; }).sort((x: any, y: any) => x.id - y.id);
  const wwCols: Col[] = [...idCols(go), { key: "status", label: "Status", render: r => <Chip v={r.status} /> }, { key: "signal", label: "Signal", render: (r: any) => <span className="wraptxt">{r.signal}</span> }, { key: "current", label: "Current", render: (r: any) => <span className="wraptxt n">{r.current}</span> },
    { key: "threshold", label: "Threshold", render: (r: any) => <span className="wraptxt n">{r.threshold}</span> }, { key: "check_date", label: "Check date" }, { key: "action_if_trips", label: "Action if it trips", render: (r: any) => <span className="wraptxt">{r.action_if_trips}</span> }];
  const tabs: [string, string][] = [["more", "More signals"], ["asm", "Assumptions"], ["bt", "Model back-test"]];
  return (<>
    <div className="perfbar"><span className="seg scseg">{SCEN.map(s => <button key={s} className={sc.includes(s) ? "on" : ""} style={sc.includes(s) ? { background: SC_COLOR["proj_" + s], borderColor: SC_COLOR["proj_" + s] } : { color: SC_COLOR["proj_" + s] }} onClick={() => setSc(sc.includes(s) ? sc.filter(x => x !== s) : SCEN.filter(x => x === s || sc.includes(x)))}>{SC_NAME[s]}</button>)}</span>
      <span className="legendnote"><span><i style={{ height: 3, background: "#1b2430" }} />Actual</span>{sc.map(s => <span key={s} style={{ color: SC_COLOR["proj_" + s], fontWeight: 600 }}><i style={{ height: 0, borderTop: `3px dotted ${SC_COLOR["proj_" + s]}` }} />{SC_NAME[s]}</span>)}
        <span><i style={{ height: 0, borderTop: "2px dashed #111827" }} />Break-even (held class)</span><span><i style={{ background: "#1f5fa8", opacity: .12 }} />Next 6 months</span></span>
      <span className="muted pnote">All projections are model estimates. Expected case calibrated to the back-test; downside and severe are stresses on top.</span></div>
    <h3 style={{ marginTop: 4 }}>Cumulative net loss: actual and projected</h3>
    <div className="grid3">{deals.map(d => <ProjectionChart key={d} deal={d} actual={coll.rows.filter((r: any) => r.deal === d)} proj={pj[d]} be={beFor(d)} sc={sc} today={today} in6={in6} />)}</div>
    <h3>Deals after 6 months</h3>
    {oc && co ? <DataTable noCsv name="deals_outlook" rows={dealRows} cols={dealCols} onRow={r => go(`/deals/${r.deal}`)({ stopPropagation() {} })} /> : <Pending what="cashflow deal_oc_es_summary / collateral_outlook" />}
    <h3>Positions</h3>
    {om && mp ? <DataTable noCsv name="positions_outlook" rows={posRows} cols={posCols} onRow={r => go(`/positions/${r.id}`)({ stopPropagation() {} })} /> : <Pending what="cashflow ex_outcome_matrix / credit-risk monitor_positions" />}
    <h3>Key triggers</h3>
    {ww ? <DataTable noCsv name="what_would_change" rows={wwRows(true)} cols={wwCols} onRow={r => go(`/positions/${r.id}`)({ stopPropagation() {} })} /> : <Pending what="credit-risk what_would_change" />}
    <div className="dtabs">{tabs.map(([k, l]) => <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(tab === k ? null : k)}>{l}</button>)}</div>
    {tab === "more" && <DataTable noCsv name="more_signals" rows={wwRows(false)} cols={wwCols} onRow={r => go(`/positions/${r.id}`)({ stopPropagation() {} })} />}
    {tab === "asm" && (asm ? <DataTable noCsv name="assumptions" rows={asm.filter(r => r.section === "scenario")} cols={["assumption", "base", "downside", "severe"].map(k => ({ key: k, label: k[0].toUpperCase() + k.slice(1),
      render: (r: any) => <span className="wraptxt">{r[k] == null || r[k] === "" ? "–" : k === "assumption" ? String(r[k])[0].toUpperCase() + String(r[k]).slice(1) : String(r[k])}</span> }))} /> : <Pending what="cashflow assumptions_table" />)}
    {tab === "bt" && (hc ? <DataTable noCsv name="hindcast" rows={hc} cols={[{ key: "subset", label: "Deals" }, { key: "horizon_months", label: "Horizon (months)" }, { key: "method", label: "Method", render: (r: any) => label(r.method) }, { key: "n", label: "Cases" },
      { key: "mean_added_ratio", label: "Predicted ÷ actual loss added", render: (r: any) => fmt(r.mean_added_ratio, "mult2") }]} /> : <Pending what="cashflow hindcast_credibility" />)}
  </>);
}

/** Every exhibit from every role, filterable. Nothing from v1 is lost; it is only moved off the main path. */
export function Workpapers() {
  const F = useFindings(); const [sp, setSp] = useSearchParams();
  const role = sp.get("role") ?? "", scope = sp.get("scope") ?? "", nature = sp.get("nature") ?? "", q = sp.get("q") ?? "";
  const set = (k: string, v: string) => { const n = new URLSearchParams(sp); v ? n.set(k, v) : n.delete(k); setSp(n); };
  if (!F.roles) return <Pending what="loading" />;
  const scopes = [...new Set(F.all.map(e => e.scope))].sort() as string[];
  const rows = F.all.filter(e => (!role || e.role === role) && (!scope || e.scope === scope || (scope === "deals" && e.scope.startsWith("deal:")) || (scope === "positions" && e.scope.startsWith("position:"))) && (!nature || e.nature === nature)
    && (!q || `${e.id} ${e.title} ${e.takeaway ?? ""}`.toLowerCase().includes(q.toLowerCase())));
  return (<>
    <Title t="Workpapers" q="Every analyst exhibit and memo. Filter, then open one." />
    <div className="ctl">
      <label>Role <select value={role} onChange={e => set("role", e.target.value)}><option value="">all</option>{["collateral", "cashflow", "credit-risk"].map(r => <option key={r}>{r}</option>)}</select></label>
      <label>Scope <select value={scope} onChange={e => set("scope", e.target.value)}><option value="">all</option><option value="deals">all deals</option><option value="positions">all positions</option>{scopes.map(s => <option key={s}>{s}</option>)}</select></label>
      <label>Nature <select value={nature} onChange={e => set("nature", e.target.value)}><option value="">all</option>{["reported", "estimate", "proxy"].map(r => <option key={r}>{r}</option>)}</select></label>
      <label>Search <input value={q} onChange={e => set("q", e.target.value)} /></label><small>{rows.length} of {F.all.length} exhibits</small></div>
    <h3>Memos</h3>
    {Object.entries(F.roles).map(([r, v]: any) => <Fold key={r} title={<><b>{r}</b> memo {v?.memo ? "" : "(pending)"}</>}>{v?.memo ? <pre className="memo">{v.memo}</pre> : <Pending what={`${r} memo`} />}</Fold>)}
    <h3>Exhibits</h3>
    {rows.map(e => <Fold key={e.role + e.id} title={<span className="wprow"><b>{e.title}</b><span className="badge">{e.role}</span><span className="badge">{e.scope}</span><span className={`badge ${e.nature}`}>{e.nature}</span>{e.section ? <span className="badge">on {e.section} page</span> : <span className="badge">workpaper only</span>}</span>}><Exhibit e={e} /></Fold>)}
  </>);
}

export function DataPage() {
  const { d, err } = useApi("/api/data"); const { meta, period, to, gloss } = useCtx(); const f = useApi(`/api/findings/${period}`);
  if (!d) return <Load d={d} err={err} />;
  const _GL: [string, string][] = [["CE (credit enhancement)", "Hard CE = (pool + reserve - this class and all senior) / pool. Excludes excess spread."], ["OC (overcollateralisation)", "Pool balance above note balance. While OC is below target, residual cash is zero."],
    ["CNL", "Cumulative net loss as a share of the original pool."], ["Excess spread", "Collateral interest less fees and note interest, annualized. Approximate in this data."],
    ["Extensions", "Accounts brought current by extension. They hide delinquency; read DQ and extension rate together."], ["Class N", "Paid from excess cash before the certificates; sits outside the OC test (2026-1 onward)."]];
  return (<>
    <Title t="Data" q="Can I trust it?" />
    <h3>Pipeline validation (scripts/validate.py, run {d.validation.run_at})</h3>
    <DataTable cols={[{ key: "status", label: "Result" }, { key: "name", label: "Check" }]} rows={d.validation.checks} name="validation" />
    <h3>Data freshness per deal</h3>
    <DataTable cols={[{ key: "deal", label: "Deal" }, { key: "latest_distribution", label: "Latest distribution" }, { key: "filing_url", label: "SEC filing", render: r => r.filing_url ? <a href={r.filing_url} target="_blank" rel="noreferrer">10-D exhibit ↗</a> : "–" }]} rows={d.freshness} name="freshness" />
    <h3>File catalogue</h3><DataTable cols={[{ key: "file", label: "File" }, { key: "rows", label: "Rows" }, { key: "columns", label: "Columns" }]} rows={d.files} name="files" />
    <h3>Servicer reports</h3>
    <p className="q">Original 10-D exhibits, parsed line by line. Open a deal's report viewer (searchable) for the selected period.</p>
    <DataTable cols={[{ key: "deal", label: "Deal", render: (r: any) => <PLink to={`/source/deal/${r.deal}?tab=servicer`}>{r.deal} servicer report →</PLink> }, { key: "latest_distribution", label: "Latest distribution" }]} rows={d.freshness.filter((r: any) => meta.deals.find((x: any) => x.deal === r.deal)?.portfolio)} name="servicer_index" />
    <h3>Glossary</h3><button onClick={() => gloss.show()}>Open glossary panel</button>
    <h3>Findings index ({monthLabel(period)})</h3>
    {!f.d ? <Pending what="loading" /> : Object.entries(f.d.roles).map(([role, r]: any) => <details key={role} className="card"><summary><b>{role}</b> {r ? `· ${r.exhibits?.length ?? 0} exhibits` : "· pending"}</summary>
      {r?.memo ? <pre className="memo">{r.memo}</pre> : <Pending what={`${role} memo`} />}</details>)}
    <p className="q">Known data notes: see docs/data_dictionary.md (gotchas on Class N, extensions, interest sign, excess spread). Loaded {d.loaded_at}; {meta.periods.length} periods.</p>
  </>);
}
