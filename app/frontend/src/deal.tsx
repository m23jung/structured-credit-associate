import { useState, ReactNode } from "react";
import { useLocation, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { PLink, useApi, useCtx, useFindings } from "./api";
import { Cell, Chart, Col, DataTable, Num, Pending } from "./components";
import { Load, MetricChart, ProjectionChart, SCEN, SC_COLOR, SC_NAME, beLines, posId, projWindow } from "./pages";
import { DEAL_COLOR, INK } from "./theme";
import { monthLabel, fmt } from "./fmt";
import { Chip, Fold, Gl } from "./ui";

const pend = (what: string) => <span className="pending" style={{ padding: "0 4px", margin: 0 }} title={`Pending: ${what}`}>pending</span>;

/** Findings table rows: undefined while loading, null if the table does not exist. */
const T = (role: string, n: string | null, period: string) => { const { d, err } = useApi(n ? `/api/table/${role}/${n}?period=${period}` : null); return (err ? null : d?.rows) as any[] | null | undefined; };
const clsShort = (c: any) => String(c ?? "").replace(/^Class /, "");
const KV = ({ items }: { items: [ReactNode, ReactNode][] }) => <div className="card kvrow">{items.map(([l, v], i) => <div key={i}><span>{l}</span><b>{v}</b></div>)}</div>;
const scKey = (s: string) => `proj_${s}`;

/** Route element for /<lens>/deal/:deal and /<lens>/position/:id: the lens pages zoomed to one deal or one position. */
export function Scoped({ lens }: { lens: string }) {
  const { deal, id } = useParams();
  return <><ScopeBar />{id ? <PositionScope id={id} lens={lens} /> : <DealScope deal={deal!} lens={lens} />}</>;
}

/** Scope bar under the nav: Portfolio › deal › position, with the position's status. Changing scope keeps the lens. */
export function ScopeBar() {
  const { period, meta, to } = useCtx(); const nav = useNavigate(); const loc = useLocation();
  const mp = T("credit-risk", "monitor_positions", period);
  const { deal: dParam, id } = useParams();
  const lens = lensOf(loc.pathname);
  const pos = id ? meta.positions.find((p: any) => String(p.position) === id) : null;
  const deal = dParam ?? pos?.deal ?? "";
  const deals = meta.deals.filter((x: any) => x.portfolio).map((x: any) => x.deal) as string[];
  const plist = meta.positions.filter((p: any) => !deal || p.deal === deal);
  const call = (n: number) => mp?.find((r: any) => posId(r.position) === n)?.call;
  const base = lens ? `/${lens}` : "";
  const go = (path: string) => nav(to(path));
  const st = pos && call(pos.position);
  return <div className="scopebar">
    <a className={!deal ? "on" : ""} onClick={() => go(lens === "source" ? "/" : base || "/")}>Portfolio</a><span className="sep">›</span>
    <select className="ui" value={deal} onChange={e => go(e.target.value ? `${base}/deal/${e.target.value}` : base || "/")}><option value="">All deals</option>{deals.map(d => <option key={d} value={d}>{d}</option>)}</select>
    <span className="sep">›</span>
    <select className="ui" value={id ?? ""} onChange={e => go(e.target.value ? `${base}/position/${e.target.value}` : deal ? `${base}/deal/${deal}` : base || "/")}>
      <option value="">{deal ? "All positions in deal" : "All positions"}</option>{plist.map((p: any) => <option key={p.position} value={p.position}>#{p.position} {p.deal} {clsShort(p.class)}{call(p.position) === "closed" ? " (repaid)" : ""}</option>)}</select>
    {st && <Chip v={st === "closed" ? "repaid" : st} />}
  </div>;
}
export const LENSES = ["performance", "outlook", "source"];
export const lensOf = (path: string) => { const s = path.split("/")[1]; return LENSES.includes(s) ? s : ""; };

function DealScope({ deal, lens }: { deal: string; lens: string }) {
  const { period, to } = useCtx(); const nav = useNavigate(); nav0 = (x: string) => nav(to(x));
  const { d, err } = useApi(`/api/deals/${deal}?period=${period}`);
  const mp = T("credit-risk", "monitor_positions", period);
  if (!d) return <Load d={d} err={err} />;
  const call = (id: number) => mp?.find((r: any) => posId(r.position) === id)?.call;
  if (lens === "performance") return <Perf d={d} deal={deal} />;
  if (lens === "outlook") return <DealOutlook d={d} deal={deal} />;
  if (lens === "source") return <Source deal={deal} />;
  return <Summary d={d} deal={deal} call={call} />;
}

/** Source: this deal's cash waterfall and servicer report lines (drill-down to the filing). */
function Source({ deal }: { deal: string }) {
  const [sp, setSp] = useSearchParams(); const t = sp.get("tab") === "servicer" ? "servicer" : "waterfall";
  const set = (x: string) => { const n = new URLSearchParams(sp); n.set("tab", x); setSp(n); };
  return <><div className="dtabs">{[["waterfall", "Cash waterfall"], ["servicer", "Servicer report"]].map(([k, l]) => <button key={k} className={t === k ? "on" : ""} onClick={() => set(k)}>{l}</button>)}</div>
    {t === "waterfall" ? <Waterfall deal={deal} /> : <Servicer deal={deal} />}</>;
}

/** Facts, capital structure, our positions, deal terms. */
function Summary({ d, deal, call }: any) {
  const { period } = useCtx();
  const rk = useApi(`/api/rank?period=${period}`).d?.rows as any[] | null | undefined;
  const prot = T("credit-risk", "protection_now", period)?.find((r: any) => r.deal === deal);
  const last = d.monthly[d.monthly.length - 1];
  const pc = rk?.find((x: any) => x.deal === deal && x.metric === "cnl_ratio");
  const posCols: Col[] = [{ key: "position", label: "#" }, { key: "cls", label: "Class", render: (r: any) => clsShort(r.class) }, { key: "st", label: "Status", render: (r: any) => call(r.position) ? <Chip v={call(r.position) === "closed" ? "repaid" : call(r.position)} /> : "–" },
    { key: "end_balance_held", label: "Balance", render: (r: any) => <Cell r={r} c="end_balance_held" f="position_monthly" /> }, { key: "cum_cash_received", label: "Cash since closing", render: (r: any) => <Cell r={r} c="cum_cash_received" f="position_monthly" /> }];
  return (<>
    <KV items={[["Months seasoned", <Cell r={last} c="months_seasoned" f="deal_monthly" />], ["Pool factor", <Cell r={last} c="pool_factor" f="deal_monthly" />],
      [<><Gl term="OC">OC</Gl> vs target</>, prot ? <><Chip v={prot.months_below_target > 0 ? "below" : "at target"} /> <Cell r={last} c="oc_amount" f="deal_monthly" /> vs <Cell r={last} c="oc_target" f="deal_monthly" /></> : pend("credit-risk protection_now")],
      [<><Gl term="CNL">CNL</Gl> (percentile vs Exeter history)</>, <><Cell r={last} c="cnl_ratio" f="deal_monthly" /> {pc && <span className="muted">({fmt(pc.hist_pctile_now, "ord")})</span>}</>],
      ["Net loss, annualized (latest month)", <Cell r={last} c="annualized_net_loss_rate" f="deal_monthly" />], ["60+ day delinquency", <Cell r={last} c="dq_60_plus_pct" f="deal_monthly" />]]} />
    <h3>Capital structure</h3>
    <div className="capgrid"><Structure d={d} /><Structure d={d} table /></div>
    <h3>Our positions</h3>
    <DataTable noCsv name="deal_positions" rows={d.positions} cols={posCols} onRow={(r: any) => nav0(`/positions/${r.position}`)} rowClass={(r: any) => (call(r.position) === "closed" ? "closed" : "")} />
    <h3>Deal terms</h3><TermsTable d={d} />
  </>);
}
let nav0: (p: string) => void = () => {};

/** The Performance page's benchmarked charts with this deal highlighted, then the deal-only loss-chain detail. */
function Perf({ d, deal }: any) {
  const { period, meta } = useCtx();
  const dm = T("collateral", "deal_metrics_by_age", period) ?? null, pb = T("collateral", "peer_bands_by_age", period) ?? null, ps = T("collateral", "peer_status", period) ?? null;
  const deals = meta.deals.filter((x: any) => x.portfolio).map((x: any) => x.deal) as string[];
  const p = { deals, dm, pb, ps, sel: deal };
  const m = d.monthly;
  const P = (t: string, y: string[], type: string, kind: any, lines: string[] = [], names: Record<string, string> = {}) => <div className="card mchart"><div className="mrowh"><h3>{t}</h3><span className="badge reported">reported</span></div>
    <Chart rows={m} spec={{ type, x: "distribution_date", y, bands: [], lines, kind }} height={220} mini names={names} /></div>;
  return (<>
    <div className="perfbar"><span className="muted pnote">{deal} highlighted, other portfolio deals in grey. Under each chart: percentile vs peers at the same age (6 months ago in brackets).</span></div>
    <div className="grid2">
      <MetricChart {...p} metric="cnl_ratio" title="Cumulative net loss" nature="reported" annexa />
      <MetricChart {...p} metric="net_loss_t3" title="Net loss, annualized (3m avg)" nature="reported" />
      <MetricChart {...p} metric="dq_60_plus_pct" title="60+ day delinquency" nature="reported" />
      <MetricChart {...p} metric="extension_rate" title="Extension rate" nature="reported" />
      <MetricChart {...p} metric="margin_t3" worse="lower" title="Excess spread minus net loss (3m avg)" nature="estimate" zero />
      {P("OC vs target", ["oc_amount", "oc_target"], "line", "usd", [], { oc_amount: "OC", oc_target: "OC target" })}
      {P("Delinquency by bucket (% of pool)", ["dq_31_60_pct", "dq_61_90_pct", "dq_91_plus_pct"], "stack", "pct", [], { dq_31_60_pct: "31–60 days", dq_61_90_pct: "61–90 days", dq_91_plus_pct: "91+ days" })}
      {P("Charge-offs and recoveries (monthly)", ["gross_chargeoffs", "net_liquidation_proceeds"], "line", "usd", [], { gross_chargeoffs: "Gross charge-offs", net_liquidation_proceeds: "Recoveries" })}
    </div></>);
}

/** Outlook for one deal: loss paths vs break-evens, OC vs target and residual cash, actual then projected by scenario. */
function DealOutlook({ d, deal }: any) {
  const { period, meta } = useCtx();
  const coll = useApi(`/api/collateral?period=${period}&metric=cnl`).d;
  const proj = T("cashflow", `ex_${deal}_cnl_vs_breakeven`, period), gap = T("cashflow", `ex_${deal}_oc_gap`, period), pr = T("cashflow", `ex_${deal}_projection`, period), be = T("cashflow", "ex_breakeven_positions", period);
  if (proj === null) return <p className="muted">No projection: we hold no open position in {deal}.</p>;
  if (!proj || !coll) return <Pending what="loading" />;
  const { today, in6 } = projWindow(meta, period, proj);
  const scLegend = <span className="legendnote"><span><i style={{ height: 3, background: "#1b2430" }} />Actual</span>{SCEN.map(s => <span key={s} style={{ color: SC_COLOR[scKey(s)], fontWeight: 600 }}><i style={{ height: 0, borderTop: `3px dotted ${SC_COLOR[scKey(s)]}` }} />{SC_NAME[s]}</span>)}<span><i style={{ height: 0, borderTop: "2px dashed #111827" }} />Break-even (held class)</span><span><i style={{ background: "#1f5fa8", opacity: .12 }} />Next 6 months</span></span>;
  // actual history (12 months) then scenario paths, joined at today
  const series = (hist: any[], hcol: string, fut: any[], fcol: string) => { const m = new Map<string, any>(); const put = (dt: string, k: string, v: any) => m.set(dt, { ...(m.get(dt) ?? { distribution_date: dt }), [k]: v });
    hist.forEach(r => put(r.distribution_date, "actual", r[hcol])); const l = hist[hist.length - 1];
    SCEN.forEach(s => l && put(l.distribution_date, scKey(s), l[hcol])); fut.filter(r => SCEN.includes(r.scenario)).forEach(r => put(r.distribution_date, scKey(r.scenario), r[fcol]));
    return [...m.values()].sort((a, b) => (a.distribution_date < b.distribution_date ? -1 : 1)); };
  const hist = d.monthly.slice(-12);
  const names = { actual: "Actual", ...Object.fromEntries(SCEN.map(s => [scKey(s), SC_NAME[s]])) };
  const C = (t: string, rows: any[], kind: any, ref?: number) => <div className="card mchart"><div className="mrowh"><h3>{t}</h3><span className="badge estimate">estimate</span></div>
    <Chart rows={rows} spec={{ type: "line", x: "distribution_date", y: ["actual", ...SCEN.map(scKey)], bands: [], lines: [], kind, ...(ref != null ? { ref } : {}) }} height={220} mini names={names}
      colors={{ actual: "#1b2430", ...SC_COLOR }} span={[today, in6]} marks={[{ x: today, label: "today" }]} /></div>;
  return (<>
    <div className="perfbar">{scLegend}<span className="muted pnote">All projections are model estimates. Expected case calibrated to the back-test; downside and severe are stresses on top.</span></div>
    <div className="card mchart"><div className="mrowh"><h3>Cumulative net loss: actual and projected, vs our break-evens</h3></div>
      <ProjectionChart deal={deal} title={false} height={260} actual={coll.rows.filter((r: any) => r.deal === deal)} proj={proj} be={beLines(be, deal)} sc={SCEN} today={today} in6={in6} /></div>
    <div className="grid2">
      {gap ? C("OC minus target (below zero: residual cash withheld)", series(gap.filter(r => r.scenario === "reported"), "oc_gap", gap, "oc_gap"), "usd", 0) : <Pending what={`cashflow ex_${deal}_oc_gap`} />}
      {pr ? C("Residual cash (monthly)", series(hist, "residual_cash", pr, "residual"), "usd") : <Pending what={`cashflow ex_${deal}_projection`} />}
    </div></>);
}

function TermsTable({ d }: any) {
  const { period } = useCtx(); const t = d.terms;
  const call = T("cashflow", "residual_oc_release", period)?.find((r: any) => r.deal === d.deal && r.scenario === "base");
  const rows = [["Cutoff date", t.cutoff_date, "date", "cutoff_date"], ["First distribution", t.first_distribution_date, "date", "first_distribution_date"], ["Original pool", t.original_pool_balance, "usd", "original_pool_balance"],
    ["OC target (% of current pool)", t.oc_target_pct, "pct", "oc_target_pct"], ["OC floor (% of cutoff pool)", t.oc_floor_pct_of_cutoff_pool, "pct", "oc_floor_pct_of_cutoff_pool"], ["Reserve (initial)", t.reserve_initial, "usd", "reserve_initial"],
    ["Clean-up call threshold (% of cutoff pool)", t.clean_up_call_pct, "pct", "clean_up_call_pct"], ["Class N", t.has_class_n ? "Yes" : "No", "text", "has_class_n"]];
  return (<div className="card terms"><table><tbody>
    {rows.map(([l, v, k, c]: any) => <tr key={l}><td>{l}</td><td><Num v={v} kind={k} file="deal_terms" col={c} url={t.source} /></td></tr>)}
    <tr><td>Projected clean-up call date (base, assumes the servicer calls)</td><td>{call?.call_date ? <span className="estv">{fmt(call.call_date, "date")}</span> : "–"}</td></tr></tbody></table></div>);
}

function Structure({ d, table }: any) {
  const cm = d.class_monthly; const dates = [...new Set(cm.map((r: any) => r.distribution_date))].sort() as string[];
  const first = cm.filter((r: any) => r.distribution_date === dates[0]); const now = cm.filter((r: any) => r.distribution_date === dates[dates.length - 1]);
  const last = d.monthly[d.monthly.length - 1];
  const classes = d.classes.filter((c: any) => c.class !== "Class N");
  const held = (cl: string) => d.positions.filter((p: any) => p.class === cl);
  const rat = (cl: string) => d.ratings.filter((r: any) => `Class ${r.class}` === cl).map((r: any) => `${r.agency[0]}: ${r.rating}`).join(" / ") || "not publicly rated";
  const rows = d.classes.map((c: any) => { const n = now.find((x: any) => x.class === c.class) ?? {}; const f = first.find((x: any) => x.class === c.class) ?? {};
    return { ...c, rating: rat(c.class), end_balance: n.end_balance, note_factor: n.note_factor, ce_now: n.credit_enhancement, ce_close: f.credit_enhancement, held: held(c.class).map((p: any) => `#${p.position}`).join(", ") }; });
  const cols: Col[] = [{ key: "class", label: "Class" }, { key: "rating", label: "Rating at issue" }, { key: "coupon", label: "Coupon", render: r => <Cell r={r} c="coupon" f="deal_classes" /> },
    { key: "initial_balance", label: "Original", render: r => <Cell r={r} c="initial_balance" f="deal_classes" /> }, { key: "end_balance", label: "Current", render: r => <Cell r={r} c="end_balance" f="class_monthly" /> },
    { key: "note_factor", label: "Factor", render: r => <Cell r={r} c="note_factor" f="class_monthly" /> },
    { key: "ce", label: "CE at close / now", render: r => <>{r.ce_close != null ? <Num v={r.ce_close} file="class_monthly" col="credit_enhancement" /> : "–"} / {r.ce_now != null && r.end_balance > 0 ? <Num v={r.ce_now} file="class_monthly" col="credit_enhancement" /> : "–"}</> },
    { key: "final_scheduled_date", label: "Final date" }, { key: "held", label: "Our holding" }];
  const box = (items: { l: string; v: number; hl?: boolean }[]) => <div className="stack">{items.map(x => <div key={x.l} style={{ flexGrow: Math.max(x.v, 1), background: x.hl ? "#bfc6d1" : "#e6e9ee", color: INK, outline: x.hl ? `3px solid ${DEAL_COLOR[d.deal] ?? "#000"}` : undefined }}>{x.l}{x.hl ? " ◄ ours" : ""}</div>)}</div>;
  return (<>
    {!table && <><div className="stackrow"><div><b>Original</b>{box(classes.map((c: any) => ({ l: c.class, v: c.initial_balance, hl: held(c.class).length > 0 })))}</div>
      <div><b>Current</b>{box([...now.filter((x: any) => x.class !== "Class N" && x.end_balance > 0).map((x: any) => ({ l: x.class, v: x.end_balance, hl: held(x.class).length > 0 })), { l: "OC", v: last.oc_amount }])}</div></div>
</>}
    {table && <DataTable noCsv cols={cols} rows={rows} name="capital_structure" />}</>);
}


function Waterfall({ deal }: { deal: string }) {
  const { period, meta } = useCtx(); const [p, setP] = useState(period);
  const { d, err } = useApi(`/api/deals/${deal}/waterfall?period=${p}`);
  const periods = meta.periods.filter((x: string) => x <= period).reverse();
  const row = d?.deal?.[0];
  const items = row ? [["Sources: available funds", "available_funds"], ["Servicing fee", "servicing_fee"], ["Note interest (all classes)", "note_interest"], ["Principal payment", "principal_payment"], ["Reserve deposit", "reserve_deposit"], ["Class N", "class_n_cash"], ["Residual", "residual_cash"]] : [];
  return (<>
    <div className="ctl"><label>Month <select value={p} onChange={e => setP(e.target.value)}>{periods.map((x: string) => <option key={x} value={x}>{monthLabel(x)}</option>)}</select></label></div>
    {!d ? <Load d={d} err={err} /> : !row ? <Pending what="no distribution this month" /> : (<div className="grid2">
      <div className="card"><table><tbody>{items.map(([l, c]) => <tr key={c}><td>{l}</td><td><Cell r={row} c={c} f="deal_monthly" /></td></tr>)}</tbody></table>
        <p className="q">Investment earnings and repurchases appear in the servicer report tab.</p></div>
      <div className="card"><Chart rows={items.map(([l, c]) => ({ item: l, value: row[c] }))} spec={{ type: "bar", x: "item", y: ["value"], bands: [], lines: [], kind: "usd" }} height={260} />
        <DataTable name="waterfall_classes" rows={d.classes} cols={[{ key: "class", label: "Class" }, { key: "interest_paid", label: "Interest", render: (r: any) => <Cell r={r} c="interest_paid" f="class_monthly" /> }, { key: "principal_paid", label: "Principal", render: (r: any) => <Cell r={r} c="principal_paid" f="class_monthly" /> }]} /></div></div>)}</>);
}

function Servicer({ deal }: { deal: string }) {
  const { period, meta } = useCtx(); const [p, setP] = useState(period); const [q, setQ] = useState("");
  const { d, err } = useApi(`/api/deals/${deal}/servicer-report?period=${p}`);
  const rows = (d?.rows ?? []).filter((r: any) => !q || `${r.section} ${r.label} ${r.column}`.toLowerCase().includes(q.toLowerCase()));
  const secs = [...new Set(rows.map((r: any) => r.section))] as string[];
  return (<>
    <div className="ctl"><label>Month <select value={p} onChange={e => setP(e.target.value)}>{meta.periods.filter((x: string) => x <= period).reverse().map((x: string) => <option key={x} value={x}>{monthLabel(x)}</option>)}</select></label>
      <label>Search <input value={q} onChange={e => setQ(e.target.value)} placeholder="e.g. extension" /></label>
      {d?.filing_url && <a href={d.filing_url} target="_blank" rel="noreferrer">Original SEC exhibit ↗</a>}</div>
    {!d ? <Load d={d} err={err} /> : secs.length === 0 ? <Pending what="no matching lines" /> : secs.map(s => <Fold key={s + (q ? 1 : 0)} open={!!q} title={`${s} (${rows.filter((r: any) => r.section === s).length} lines)`}>
      <DataTable name={`servicer_${deal}_${p}_${s}`} rows={rows.filter((r: any) => r.section === s)} cols={[{ key: "line_id", label: "Line" }, { key: "label", label: "Label" }, { key: "column", label: "Col" },
        { key: "value", label: "Value", render: (r: any) => <Num v={r.raw ?? r.value} prov={{ nature: "Reported", text: `data/processed/servicer_long.csv: raw (${r.section} / ${r.label})`, url: d.filing_url }} /> }]} /></Fold>)}</>);
}

/** One position: cushion (loss paths vs its break-even), cash (actual then projected), what would change our view. */
/** One position through the current lens: overview (facts, figures, what would change), performance (its own cash and CE, then its deal),
 * outlook (cushion, cash, valuation), source (its deal's filings). */
function PositionScope({ id, lens }: { id: string; lens: string }) {
  const { period, meta } = useCtx();
  const { d, err } = useApi(`/api/positions/${id}?period=${period}`);
  const coll = useApi(`/api/collateral?period=${period}&metric=cnl`).d;
  const mp = T("credit-risk", "monitor_positions", period), cp = T("cashflow", "closed_positions", period), be = T("cashflow", "ex_breakeven_positions", period);
  const p = d?.position, open = !!p && !(mp ?? []).some((r: any) => posId(r.position) === Number(id) && r.call === "closed");
  const proj = T("cashflow", p && open && (!lens || lens === "outlook") ? `ex_${p.deal}_cnl_vs_breakeven` : null, period), cf = T("cashflow", open && (!lens || lens === "outlook") ? `ex_position${id}_cashflows` : null, period);
  const ocr = T("cashflow", "residual_oc_release", period);
  const ww = T("credit-risk", open && !lens ? `what_would_change_pos${id}` : null, period), pv = T("cashflow", open && lens === "outlook" && p?.residual_share ? `ex_position${id}_pv` : null, period);
  if (!d || !coll) return <Load d={d} err={err} />;
  const m = d.monthly, last = m[m.length - 1], isRes = !!p.residual_share;
  const me = mp?.find((r: any) => posId(r.position) === Number(id)), c = cp?.find((r: any) => String(r.position) === String(id));
  if (lens === "source") return <Source deal={p.deal} />;
  const cumChart = <div className="card mchart"><div className="mrowh"><h3>Cash received since closing</h3><span className="badge reported">reported</span></div>
    <Chart rows={m} spec={{ type: "line", x: "distribution_date", y: ["cum_cash_received"], bands: [], lines: [], kind: "usd" }} height={220} mini names={{ cum_cash_received: "Cash received, cumulative" }} /></div>;
  if (lens === "performance") return (<>
    <div className="grid2">{cumChart}
      {!isRes && open && <div className="card mchart"><div className="mrowh"><h3>Credit enhancement (hard, % of pool)</h3><span className="badge reported">reported</span></div>
        <Chart rows={m} spec={{ type: "line", x: "distribution_date", y: ["credit_enhancement"], bands: [], lines: [], kind: "pct" }} height={220} mini names={{ credit_enhancement: "Credit enhancement" }} /></div>}</div>
    <h3>Collateral: deal {p.deal}</h3><DealScope deal={p.deal} lens="performance" /></>);
  if (!open) return lens === "outlook" ? <p className="muted">Repaid{c ? ` ${fmt(c.repaid_date, "date")}` : ""}: no outlook.</p> : (<>
    <KV items={[["Repaid", c ? fmt(c.repaid_date, "date") : "–"], ["Cash received since closing", c ? fmt(c.cum_cash_received, "usd") : <Cell r={last} c="cum_cash_received" f="position_monthly" />],
      ["Principal", c ? fmt(c.principal_received, "usd") : "–"], ["Interest", c ? fmt(c.interest_received, "usd") : "–"]]} />{cumChart}</>);
  // outlook
  const { today, in6 } = projWindow(meta, period, proj);
  const callDate = ocr?.find((r: any) => r.deal === p.deal && r.scenario === "base")?.call_date; // cashflow's assumed clean-up call date
  const cm = new Map<string, any>(); const put = (dt: string, k: string, v: any) => cm.set(dt, { ...(cm.get(dt) ?? { distribution_date: dt }), [k]: v });
  m.forEach((r: any) => put(r.distribution_date, "actual", r.total_cash_received));
  (cf ?? []).filter(r => SCEN.includes(r.scenario)).forEach(r => put(r.distribution_date, scKey(r.scenario), r.total_cash));
  const cash = [...cm.values()].sort((a, b) => (a.distribution_date < b.distribution_date ? -1 : 1));
  const scLegend = <span className="legendnote"><span><i style={{ height: 3, background: "#1b2430" }} />Actual</span>{SCEN.map(s => <span key={s} style={{ color: SC_COLOR[scKey(s)], fontWeight: 600 }}><i style={{ height: 0, borderTop: `3px dotted ${SC_COLOR[scKey(s)]}` }} />{SC_NAME[s]}</span>)}
    <span><i style={{ height: 0, borderTop: "2px dashed #111827" }} />Break-even</span><span><i style={{ background: "#1f5fa8", opacity: .12 }} />Next 6 months</span></span>;
  const charts = <>
    <div className="perfbar">{scLegend}<span className="muted pnote">Projections are model estimates. Expected case calibrated to the back-test; downside and severe are stresses on top.</span></div>
    <div className="grid2">
      <div className="card mchart"><div className="mrowh"><h3>Cushion: deal losses vs this position's break-even</h3></div>
        {proj ? <ProjectionChart deal={p.deal} title={false} actual={coll.rows.filter((r: any) => r.deal === p.deal)} proj={proj} be={beLines(be, p.deal, String(id))} sc={SCEN} today={today} in6={in6} /> : <Pending what="loading" />}</div>
      <div className="card mchart"><div className="mrowh"><h3>Cash received per month: actual and projected</h3></div>
        {cf ? <Chart rows={cash} spec={{ type: "line", x: "distribution_date", y: ["actual", ...SCEN.map(scKey)], bands: [], lines: [], kind: "usd" }} height={230} mini
          names={{ actual: "Actual", ...Object.fromEntries(SCEN.map(s => [scKey(s), SC_NAME[s]])) }} colors={{ actual: "#1b2430", ...SC_COLOR }} span={[today, in6]}
          marks={[{ x: today, label: "today" }, ...(isRes && callDate ? [{ x: callDate, label: "clean-up call (assumed)" }] : [])]} /> : <Pending what={`cashflow ex_position${id}_cashflows`} />}</div>
    </div>
  </>;
  if (!lens) return (<>
    <KV items={[["Security", isRes ? "Certificates, 100% held" : <span className="mono">{d.cusip ?? "144A, no CUSIP"}</span>], ...(!isRes ? [["Rating at issue", d.ratings.length ? d.ratings.map((r: any) => `${r.agency[0]}: ${r.rating}`).join(" / ") : "not publicly rated"], ["Coupon", <Cell r={last} c="coupon" f="position_monthly" />]] as [ReactNode, ReactNode][] : []),
      [isRes ? "Share of certificates" : "Balance held", me ? me.balance_or_share : "–"], [<Gl term="Break-even">Cushion (E)</Gl>, me ? <span className="estv">{me.cushion_estimate}</span> : "–"],
      ["Cash last 6 months", me ? fmt(me.cash_last_6m, "usd") : "–"], ["Cash since closing", <Cell r={last} c="cum_cash_received" f="position_monthly" />], ["Top trigger", me ? <span className="trig">{me.top_trigger}</span> : "–"]]} />
    {charts}
    <h3>Key triggers</h3>
    {ww ? <DataTable noCsv name={`what_would_change_pos${id}`} rows={ww} cols={[{ key: "status", label: "Status", render: (r: any) => <Chip v={r.status} /> }, { key: "signal", label: "Signal", render: (r: any) => <span className="wraptxt">{r.signal}</span> },
      { key: "current", label: "Current", render: (r: any) => <span className="wraptxt n">{r.current}</span> }, { key: "threshold", label: "Threshold", render: (r: any) => <span className="wraptxt n">{r.threshold}</span> },
      { key: "check_date", label: "Check date" }, { key: "action_if_trips", label: "Action if it trips", render: (r: any) => <span className="wraptxt">{r.action_if_trips}</span> }]} /> : <Pending what={`credit-risk what_would_change_pos${id}`} />}
  </>);
  return (<>
    {charts}
    {isRes && <><h3>Residual valuation (illustrative)</h3>
      {pv ? <DataTable noCsv name={`pv_pos${id}`} rows={pv.filter(r => SCEN.includes(r.scenario))} cols={[{ key: "scenario", label: "Scenario", render: (r: any) => SC_NAME[r.scenario] ?? r.scenario }, { key: "hurdle_rate", label: "Discount rate", render: (r: any) => fmt(r.hurdle_rate, "pct") },
        { key: "undiscounted_remaining", label: "Remaining cash (undiscounted)", render: (r: any) => <span className="estv">{fmt(r.undiscounted_remaining, "usd")}</span> }, { key: "pv_remaining", label: "Present value", render: (r: any) => <span className="estv">{fmt(r.pv_remaining, "usd")}</span> }]} /> : <Pending what={`cashflow ex_position${id}_pv`} />}
      <p className="muted small">Upper bounds, not a price; the discount rate is the PM's choice.</p></>}
  </>);
}
