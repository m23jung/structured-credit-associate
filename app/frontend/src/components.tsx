import { ReactNode, useMemo, useState } from "react";
import { ComposedChart, Line, Bar, Area, XAxis, YAxis, Tooltip, Legend, CartesianGrid, ResponsiveContainer, ReferenceLine, ReferenceArea, LabelList } from "recharts";
import { useCtx } from "./api";
import { fmt, guessKind, Kind, label, axisTitle } from "./fmt";
import { Chip } from "./ui";
import { CHIP, SCENARIO_DASH, PEER, BAND, INK, MUTED, DEAL_COLOR, PALETTE, colorFor } from "./theme";

export const Pending = ({ what }: { what: string }) => <div className="pending">Pending: {what}</div>;
const natureOf = (n?: string) => (n ? n[0].toUpperCase() + n.slice(1).toLowerCase() : "Reported");

export type Prov1 = { nature?: string; text?: string; url?: string | null };
/** A displayed number. Nature is shown by style only (user decision 2026-12-05: no hover pop-up): estimates italic + E badge, proxies P badge. */
export function Num({ v, kind = "num", file, col, url, prov }: { v: unknown; kind?: Kind; file?: string; col?: string; url?: string | null; prov?: Prov1 }) {
  const { prov: P } = useCtx();
  const cp = file && col ? P.columns[file]?.[col] : undefined;
  const nature = natureOf(prov?.nature ?? cp?.nature);
  const k = cp?.kind ?? kind;
  const empty = v === null || v === undefined || v === "";
  return (
    <span className={`num ${nature.toLowerCase()}`}>
      {fmt(v, k)}{nature === "Estimate" && !empty && <sup className="eb">E</sup>}{nature === "Proxy" && !empty && <sup className="pb">P</sup>}
    </span>
  );
}

export type Col = { key: string; label: ReactNode; render?: (r: any) => ReactNode; csv?: (r: any) => unknown; group?: string; sortVal?: (r: any) => any };
export function DataTable({ cols, rows, name = "table", onRow, rowClass, noCsv }: { cols: Col[]; rows: any[]; name?: string; onRow?: (r: any) => void; rowClass?: (r: any) => string; noCsv?: boolean }) {
  const [sort, setSort] = useState<{ k: string; dir: number } | null>(null);
  const sorted = useMemo(() => {
    if (!sort) return rows;
    return [...rows].sort((a, b) => {
      const c = cols.find(q => q.key === sort.k); const x = c?.sortVal ? c.sortVal(a) : a[sort.k], y = c?.sortVal ? c.sortVal(b) : b[sort.k];
      if (x == null) return 1; if (y == null) return -1;
      return (x < y ? -1 : x > y ? 1 : 0) * sort.dir;
    });
  }, [rows, sort]);
  const csv = () => {
    const q = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const body = [cols.map(c => q(typeof c.label === "string" ? c.label : c.key)).join(","), ...sorted.map(r => cols.map(c => q(c.csv ? c.csv(r) : r[c.key])).join(","))].join("\n");
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([body], { type: "text/csv" })); a.download = `${name}.csv`; a.click();
  };
  return (
    <div className="tablewrap">
      <table>
        <thead>{cols.some(c => c.group) && <tr className="grp">{cols.map((c, i) => c.group ? (i > 0 && cols[i - 1].group === c.group ? null : <th key={c.key} colSpan={cols.filter((q, j) => j >= i && q.group === c.group && cols.slice(i, j + 1).every(z => z.group === c.group)).length}>{c.group}</th>)
            : <th key={c.key} rowSpan={2} onClick={() => setSort(s => ({ k: c.key, dir: s?.k === c.key ? -s.dir : 1 }))}>{c.label}{sort?.k === c.key ? (sort.dir > 0 ? " ▲" : " ▼") : ""}</th>)}</tr>}
          <tr>{cols.filter(c => !cols.some(q => q.group) || c.group).map(c => <th key={c.key} className={c.group ? "sub" : ""} onClick={() => setSort(s => ({ k: c.key, dir: s?.k === c.key ? -s.dir : 1 }))}>{c.label}{sort?.k === c.key ? (sort.dir > 0 ? " ▲" : " ▼") : ""}</th>)}</tr></thead>
        <tbody>{sorted.map((r, i) => <tr key={i} className={`${onRow ? "click" : ""} ${rowClass?.(r) ?? ""}`} onClick={() => onRow?.(r)}>{cols.map(c => <td key={c.key} className={c.group ? "sub" : ""}>{c.render ? c.render(r) : String(r[c.key] ?? "–")}</td>)}</tr>)}</tbody>
      </table>
      {!noCsv && <button className="csv" onClick={csv}>Download CSV</button>}
    </div>
  );
}

/** Typed table cell helper: <Cell r={row} c="end_balance_held" f="position_monthly" /> */
export const Cell = ({ r, c, f, kind }: { r: any; c: string; f: string; kind?: Kind }) => <Num v={r[c]} file={f} col={c} kind={kind} url={r.source ?? r.filing_url} />;

/** Generic line/bar/stack/area chart. The same component renders app pages, exhibits and deck PNGs. */
export type ChartSpec = { type: string; x: string; y: string[]; series?: string; bands: string[][]; lines: string[]; filter?: [string, string]; kind?: Kind; yDomain?: [number, number]; ref?: number; facet?: string };
export function parseSpec(s: string): ChartSpec | null {
  const t = s.trim().split(/\s+/); let type = t[0]; if (type === "stacked_bar") type = "stack";
  if (!["line", "bar", "stack", "area"].includes(type)) return null;
  const kv: Record<string, string> = {}; t.slice(1).forEach(p => { const i = p.indexOf("="); if (i > 0) kv[p.slice(0, i)] = p.slice(i + 1); });
  if (!kv.x || !kv.y) return null;
  const f = kv.filter?.split(":");
  return { type, x: kv.x, y: kv.y.split(","), series: kv.series, bands: [kv.band, kv.band2].filter(Boolean).map(b => b.split(",")),
    lines: [kv.line, kv.line2].filter(Boolean) as string[], filter: f && f.length === 2 ? [f[0], f[1]] : undefined, ref: kv.ref ? Number(kv.ref) : undefined, facet: kv.facet };
}
/** `table cols=a,b,c` -> the listed columns (analyst's compact view); `text col=headline` -> the column name. */
export function chartArg(chart: string, key: string): string[] | null { const m = new RegExp(`(?:^|\\s)${key}=(\\S+)`).exec(chart ?? ""); return m ? m[1].split(",") : null; }
export const seriesCols = (spec: ChartSpec) => (spec.series ? spec.series.split(",") : []);
const LINE_STYLE = ["#111", "#555"];
/** Round axis bounds and ticks (axis arithmetic only, no metric). */
export function niceScale(lo: number, hi: number): { domain: [number, number]; ticks: number[] } {
  const span = hi - lo || Math.abs(hi) || 1, raw = span / 4, mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = ([1, 2, 2.5, 5, 10].find(m => m * mag >= raw) ?? 10) * mag;
  const a = Math.floor(lo / step + 1e-9) * step, b = Math.ceil(hi / step - 1e-9) * step;
  const ticks: number[] = []; for (let v = a; v <= b + step / 2; v += step) ticks.push(Math.abs(v) < step / 1e6 ? 0 : v);
  return { domain: [a, b], ticks };
}
export function Chart({ rows, spec, height = 300, highlight, muted = [], colors, big, marks = [], xLabels, seriesKind, title, mini, xDomain, xTicks, names, plotLabel, bandFills, lineColors, span }: { span?: [any, any]; lineColors?: string[]; bandFills?: string[]; xDomain?: [number, number]; xTicks?: number[]; names?: Record<string, string>; plotLabel?: string; mini?: boolean; title?: string; xLabels?: Record<string, string>; seriesKind?: Kind; big?: boolean; marks?: { x: any; label: string }[]; rows: any[]; spec: ChartSpec; height?: number; highlight?: string[]; muted?: string[]; colors?: Record<string, string> }) {
  const { prov, meta } = useCtx();
  const closed: string[] = (meta?.deals ?? []).filter((d: any) => d.all_closed).map((d: any) => d.deal);
  const { x, y, series, bands, lines, type } = spec;
  const fs = big ? 18 : 11, sw = big ? 1.6 : 1;
  if (spec.filter) rows = rows.filter(r => String(r[spec.filter![0]]) === spec.filter![1]);
  const numX = (type === "line" || type === "area") && rows.length > 0 && rows.every(r => typeof r[x] === "number"); // bars need a category axis so they are not clipped
  const xt = mini || title ? undefined : axisTitle(x, numX);
  const kindOf = (c: string): Kind => spec.kind ?? (Object.values(prov.columns).map(f => f[c]?.kind).find(Boolean) as Kind) ?? guessKind(c);
  const { data, keys } = useMemo(() => {
    const m = new Map<any, any>(); const ks = new Set<string>();
    for (const r of rows) {
      if (r[x] == null) continue;
      const o = m.get(r[x]) ?? { [x]: r[x] }; m.set(r[x], o);
      y.forEach(c => { const k = series ? (y.length > 1 ? `${r[series]} · ${c}` : String(r[series])) : c; if (r[c] != null) { ks.add(k); o[k] = r[c]; } });
      bands.forEach((b, i) => { if (r[b[0]] != null && r[b[1]] != null) o[`__band${i}`] = [r[b[0]], r[b[1]]]; });
      lines.forEach((c, i) => { if (r[c] != null) o[`__line${i}`] = r[c]; });
    }
    return { data: (() => { const v = [...m.values()]; return v.every(o => typeof o[x] === "number" || /^\d{4}-\d{2}/.test(String(o[x]))) ? v.sort((a, b) => (a[x] < b[x] ? -1 : 1)) : v; })(), keys: [...ks] };
  }, [rows, spec]);
  const col = colors ?? colorFor(keys);
  const sc = spec.yDomain ? niceScale(spec.yDomain[0], spec.yDomain[1]) : null;
  const yk = kindOf(y[0]);
  const maxAbs = spec.yDomain ? Math.max(Math.abs(spec.yDomain[0]), Math.abs(spec.yDomain[1])) : Math.max(0, ...data.flatMap(r => keys.map(k => Math.abs(Number(r[k]) || 0))));
  const tickFmt = (v: number) => mini && yk === "pct" ? `${Math.round(v * 100)}%` : (yk === "usd" && maxAbs < 1e6 ? `${v < 0 ? "-" : ""}$${(Math.abs(v) / 1e3).toFixed(0)}k` : fmt(v, yk));
  const labelBars = type === "bar" && data.length * Math.max(keys.length, 1) <= 18;
  const BAND_NAME: Record<string, string> = { annexa_cnl_min: "Annex A range (min–max)", annexa_cnl_p10: "Annex A range (p10–p90)", peer_cnl_p10: "Peer range (p10–p90)", lo: "Annex A range (p10–p90)" };
  const name = (n: string): string => names?.[n] ?? baseName(n);
  const baseName = (n: string) => n.startsWith("__band") ? (BAND_NAME[bands[+n.slice(6)][0]] ?? `${label(bands[+n.slice(6)][0])} – ${label(bands[+n.slice(6)][1])}`)
    : n.startsWith("__line") ? label(lines[+n.slice(6)]) : series && seriesKind && n !== "" && !isNaN(Number(n)) ? fmt(Number(n), seriesKind) : n === "alt_method" ? label(n) : closed.includes(n) ? `${n} (position repaid)` : n.includes(" · ") ? n.split(" · ").map(q => (q.includes("_") ? label(q) : q)).join(" · ") : y.includes(n) && !series ? label(n) : n;
  const stacked = type === "stack" || type === "area";
  const longCats = !numX && data.length <= 8 && data.some(r => String(r[x]).length > 14);
  return (
    <div className="chart" style={{ height }}>{plotLabel && <span className="plabel">{plotLabel}</span>}
      {title && <div className="ctitle"><i style={{ background: DEAL_COLOR[title] ?? "transparent" }} />{(/^[a-z0-9]+_[a-z0-9_]+$/.test(title) ? label(title) : title).replace(/\(([a-z0-9_]+)\)/, (_m, w) => `(${label(w)})`)}</div>}
      <ResponsiveContainer height={height}>
        <ComposedChart data={data} margin={mini ? { top: 6, right: 6, left: 0, bottom: 0 } : { top: 8, right: 16, left: 8, bottom: 8 }}>
          <CartesianGrid stroke="#e6e9ee" vertical={false} />
          <XAxis height={xt ? 38 : longCats ? 84 : undefined} angle={longCats ? -25 : 0} textAnchor={longCats ? "end" : "middle"} interval={longCats ? 0 : "preserveEnd"} dataKey={x} type={numX ? "number" : "category"} domain={numX ? (xDomain ?? ["dataMin", "dataMax"]) : undefined} ticks={xTicks} tick={{ fontSize: fs }} minTickGap={xTicks ? 0 : 24} tickFormatter={xLabels ? (v: any) => xLabels[String(v)] ?? v : undefined}
            label={xt ? { value: xt, position: "insideBottom", offset: 0, fontSize: fs, fill: MUTED } : undefined} />
          <YAxis label={!mini && !title && y.length === 1 ? { value: label(y[0]), angle: -90, position: "insideLeft", fontSize: fs, fill: MUTED, style: { textAnchor: "middle" } } : undefined} ticks={sc?.ticks} tickFormatter={tickFmt} tick={{ fontSize: fs }} width={big ? 80 : mini ? (spec.kind === "usd" ? 52 : 34) : (!title && y.length === 1 ? 70 : 56)} domain={sc?.domain ?? (labelBars ? [0, (m: number) => m * 1.15] : undefined)} />
          <Tooltip cursor={{ stroke: "#9aa5b4", strokeDasharray: "3 3" }} position={{ y: 0 }} allowEscapeViewBox={{ x: false, y: true }} isAnimationActive={false} wrapperStyle={{ pointerEvents: "none", zIndex: 30 }}
            content={(t: any) => !t.active || !t.payload?.length ? null : <div className="tipbox"><b>{xLabels?.[String(t.label)] ?? (mini ? `Month ${t.label}` : `${label(x)} ${t.label}`)}</b>{t.payload.filter((q: any) => q.value != null && !muted.includes(String(q.dataKey))).map((q: any) =>
              <div key={q.dataKey}><i style={{ background: q.color ?? q.stroke ?? q.fill }} />{name(String(q.dataKey))} <b>{Array.isArray(q.value) ? `${fmt(q.value[0], yk)}–${fmt(q.value[1], yk)}` : fmt(q.value, yk)}</b></div>)}</div>} />
          {!mini && (keys.length > 1 || bands.length > 0 || lines.length > 0) && <Legend wrapperStyle={{ fontSize: fs, paddingTop: 0 }} formatter={v => name(String(v))} />}
          {bands.map((_, i) => <Area key={i} dataKey={`__band${i}`} stroke="none" fill={bandFills?.[i] ?? (i ? "#e7c9a5" : BAND)} fillOpacity={0.4} isAnimationActive={false} />)}
          {type === "line" && keys.map(k => {
            const dim = muted.includes(k);
            return <Line key={k} dataKey={k} stroke={dim ? PEER : col[k]} strokeWidth={(dim ? 1 : highlight && !highlight.includes(k) ? 1 : 2.2) * sw} dot={false} connectNulls isAnimationActive={false} legendType={dim ? "none" : "line"} strokeDasharray={SCENARIO_DASH[k] || undefined} />;
          })}
          {type === "area" && keys.map(k => <Area key={k} dataKey={k} stackId="s" stroke={col[k]} fill={col[k]} fillOpacity={0.75} isAnimationActive={false} />)}
          {(type === "bar" || type === "stack") && keys.map(k => <Bar key={k} dataKey={k} stackId={stacked ? "s" : undefined} fill={col[k]} isAnimationActive={false}>{labelBars && <LabelList dataKey={k} content={(q: any) => (q.value == null ? null : <text x={q.x + q.width / 2} y={q.y - 4} textAnchor="middle" fontSize={fs} fill="#6b7787">{fmt(q.value, yk === "mult" ? "mult2" : yk)}</text>)} />}</Bar>)}
          {(spec.ref != null || (sc && sc.domain[0] < 0 && sc.domain[1] > 0)) && <ReferenceLine y={spec.ref ?? 0} stroke={INK} strokeDasharray="4 3" />}
          {span && <ReferenceArea x1={span[0]} x2={span[1]} fill="#1f5fa8" fillOpacity={0.06} stroke="none" />}
          {marks.map((m, i) => <ReferenceLine key={i} x={m.x} stroke="#b45309" strokeDasharray="4 3" label={{ value: m.label, position: "insideTopRight", fontSize: fs, fill: "#b45309" }} />)}
          {lines.map((_, i) => <Line key={i} dataKey={`__line${i}`} stroke={lineColors?.[i] ?? LINE_STYLE[i]} strokeDasharray="5 3" strokeWidth={1.6 * sw} dot={false} connectNulls isAnimationActive={false} />)}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}

/** Visual grammar: at most 3 series per chart. Line/bar charts with more split into small multiples (one chart per first series value, shared y-axis). Stacks and areas are one whole and stay together. */
export function SmartChart({ rows, spec, height = 300, big, muted = [], colors, wide, ...rest }: { wide?: boolean; rows: any[]; spec: ChartSpec; height?: number; big?: boolean; muted?: string[]; colors?: Record<string, string>; marks?: { x: any; label: string }[]; xLabels?: Record<string, string>; seriesKind?: Kind; highlight?: string[] }) {
  if (spec.filter) rows = rows.filter(r => String(r[spec.filter![0]]) === spec.filter![1]);
  spec = { ...spec, filter: undefined };
  const sc = seriesCols(spec);
  if (sc.length > 1) { rows = rows.map(r => ({ ...r, __s: sc.map(c => r[c]).join(" · ") })); }
  const first = sc[0];
  const groups = first ? [...new Set(rows.map(r => String(r[first])))].filter(g => !muted.includes(g)) : [];
  const fullKeys = first ? new Set(rows.filter(r => !muted.includes(String(r[first]))).map(r => (sc.length > 1 ? r.__s : r[first]))).size : 1;
  const nKeys = fullKeys * spec.y.length;
  const fc = spec.facet;
  if (!fc && (nKeys <= 3 || spec.type === "stack" || spec.type === "area")) return <Chart rows={rows} spec={sc.length > 1 ? { ...spec, series: "__s" } : spec} height={height} big={big} muted={muted} colors={colors} {...rest} />;
  let parts: { t?: string; spec: ChartSpec; rows: any[]; colors?: Record<string, string> }[];
  if (fc) {
    parts = [...new Set(rows.map(r => String(r[fc])))].map(g => ({ t: g, spec: { ...spec, facet: undefined }, rows: rows.filter(r => String(r[fc]) === g),
      colors: Object.fromEntries(spec.y.map((c, i) => [c, i === 0 ? (DEAL_COLOR[g] ?? PALETTE[0]) : "#555"])) }));
  } else if (first) {
    parts = groups.map(g => {
      const sub = rows.filter(r => String(r[first]) === g);
      const sp = { ...spec, series: sc[1] };
      return { t: g, spec: sp, rows: sub, colors: !sc[1] && spec.y.length === 1 && DEAL_COLOR[g] ? { [spec.y[0]]: DEAL_COLOR[g] } : undefined };
    });
  } else parts = spec.y.map(c => ({ t: label(c), spec: { ...spec, y: [c] }, rows }));
  const nums = rows.flatMap(r => [...spec.y, ...spec.bands.flat()].map(c => r[c])).filter((v: any) => typeof v === "number") as number[];
  const lo = Math.min(0, ...nums), hi = Math.max(...nums);
  const cols = wide ? Math.min(parts.length, 4) : parts.length <= 2 || parts.length === 4 ? 2 : 3;
  const ph = big ? Math.round(height / Math.ceil(parts.length / cols)) : Math.max(wide ? 175 : 130, Math.round(height * 0.7));
  return <div className="multi" style={{ gridTemplateColumns: `repeat(${cols}, 1fr)` }}>
    {parts.map((p, i) => <Chart key={i} title={p.t} rows={p.rows} spec={{ ...p.spec, yDomain: p.spec.type === "bar" || p.spec.type === "line" ? [lo, hi] : undefined }} height={ph} big={big} colors={p.colors ?? colors} xLabels={rest.xLabels} marks={rest.marks} seriesKind={rest.seriesKind} />)}
  </div>;
}

/** Renders every exhibit generically: takeaway, chart per its spec, table, provenance. */
export function ExhibitPanel({ roles, scope, empty, skip, marksFor }: { roles: Record<string, any>; scope?: string; empty?: string; skip?: (e: any) => boolean; marksFor?: (e: any) => { x: any; label: string }[] }) {
  const out: ReactNode[] = [];
  Object.entries(roles ?? {}).forEach(([role, r]) => {
    if (r === null) { out.push(<Pending key={role} what={`${role} analysis (exhibits.json not delivered for this period)`} />); return; }
    if (r.error) { out.push(<div key={role} className="pending bad">{role}: {r.error}</div>); return; }
    (r.exhibits ?? []).filter((e: any) => (!scope || e.scope === scope) && !(skip && skip(e))).forEach((e: any) => out.push(<Exhibit key={role + e.id} e={e} marks={marksFor?.(e)} />));
  });
  return <div>{out.length ? out : <Pending what={empty ?? "no analyst exhibits for this scope"} />}</div>;
}
export function exhibitPlain(e: any, col?: string): Prov1 {
  return { nature: e.column_nature?.[col ?? ""] ?? e.nature, text: `findings table: ${e.table}\nscript: ${e.script}\nrole: ${e.role}` };
}
const PV_X: Record<string, string> = { alt_method: "curve alternative", base: "6M base (ceiling)", base_3m_window: "3M window" };
const WIN_X: Record<string, string> = { "1": "1M window", "3": "3M window", "6": "6M window" };
/** Badge nature = nature of the charted columns when column_nature settles it (all the same), else the exhibit's. */
export function exNature(e: any): string {
  const sp = parseSpec(e.chart ?? ""); const cn = e.column_nature;
  if (sp && cn) { const ns = new Set(sp.y.map(c => cn[c] ?? e.nature)); if (ns.size === 1) return [...ns][0] as string; }
  return e.nature;
}
export function Exhibit({ e, marks, height = 300, open, bare, wide }: { wide?: boolean; bare?: boolean; e: any; marks?: { x: any; label: string }[]; height?: number; open?: boolean }) {
  let spec = parseSpec(e.chart ?? "");
  const hdr = Array.isArray(e.rows) && e.rows.length ? Object.keys(e.rows[0]) : null;
  const need = spec ? [spec.x, ...spec.y, ...seriesCols(spec), ...spec.bands.flat(), ...spec.lines, ...(spec.filter ? [spec.filter[0]] : []), ...(spec.facet ? [spec.facet] : [])] : [];
  const missing = hdr ? need.filter(c => !hdr.includes(c)) : [];
  if (missing.length) spec = null;
  const rows = Array.isArray(e.rows) ? e.rows : null;
  const nat = natureOf(exNature(e));
  const kinds: Record<string, Kind> = e.format ?? {};
  const textCol = /^text\b/.test(e.chart ?? "") ? chartArg(e.chart, "col")?.[0] : undefined;
  const only = /^table\b/.test(e.chart ?? "") ? chartArg(e.chart, "cols") : null;
  const PLAIN = /^(position|months_seasoned|age|age_[ab]|rank|n_peers|n|n_obs|cal_month|trailing_months)$/;
  const UNIT_COLS = ["current", "threshold", "headroom", "near_band"];
  const cols: Col[] = rows?.length ? Object.keys(rows[0]).filter(k => (!only || only.includes(k)) && !/_key$/.test(k) && k !== "unit").sort((a, b) => (only ? only.indexOf(a) - only.indexOf(b) : 0)).map(k => ({ key: k, label: label(k), render: (r: any) => {
    if (k === "status" && typeof r[k] === "string") return CHIP[r[k]] ? <Chip v={r[k]} /> : <span className="muted">{r[k]}</span>;
    if (r[k] == null && /principal_loss/.test(k)) return <span title="Certificates carry no principal">n/a</span>;
    if (typeof r[k] !== "number") return String(r[k] ?? "–");
    if (PLAIN.test(k)) return String(r[k]);
    let kind = r.unit && (UNIT_COLS.includes(k) || !kinds[k]) ? (UNIT_KIND[r.unit] ?? "num") : (kinds[k] ?? guessKind(k)); // a per-row `unit` column sets the format of mixed-unit tables
    if (kind === "num" && /wal/.test(k)) kind = "yrs";
    const nat = (k === "threshold" ? r.threshold_nature : undefined) ?? r.nature ?? e.column_nature?.[k] ?? e.nature; // row-level nature column wins, then per column, then exhibit
    return <Num v={r[k]} kind={kind} prov={{ ...exhibitPlain(e), nature: nat }} />; } })) : [];
  return (
    <div className={`exhibit${spec ? "" : " tbl"}`} id={`ex-${e.id}`}>
      {!bare && <h4>{e.title} <span className={`badge ${nat.toLowerCase()}`}>{nat}</span></h4>}
      {e.takeaway && !e.headline && <p className="take">{e.takeaway}</p>}
      {e.rows?.error ? <div className="pending bad">{e.table}: {e.rows.error}</div> : rows === null ? <Pending what={`table ${e.table} not yet delivered by ${e.role}`} /> : (
        <>
          {missing.length > 0 && <div className="pending bad">Chart spec "{e.chart}" references columns not in the table: {missing.join(", ")}</div>}
          {spec && rows.length > 0 && <SmartChart wide={wide} rows={rows} spec={{ ...spec, kind: kinds[spec.y[0]] }} marks={marks} height={height} seriesKind={spec.series ? kinds[spec.series] : undefined} xLabels={/residual_pv/.test(e.id) ? PV_X : /runrate_window/.test(e.id) ? WIN_X : undefined} />}
          {textCol && rows[0] && <p className="headline-text">{String(rows[0][textCol])}</p>}
          {!textCol && <details open={open ?? (!spec && rows.length <= 12)}><summary>Table ({rows.length} rows)</summary><DataTable cols={cols} rows={rows} name={e.id} /></details>}
        </>)}
      {!bare && <div className="src">{e.table} · {e.script} · {e.role}</div>}
    </div>
  );
}

/** Find a delivered exhibit's rows by id across roles (null if pending). */
export function exRows(roles: Record<string, any> | undefined, id: string): { e: any; rows: any[] } | null {
  for (const r of Object.values(roles ?? {}) as any[]) {
    const e = r?.exhibits?.find((x: any) => x.id === id);
    if (e && Array.isArray(e.rows)) return { e, rows: e.rows };
  }
  return null;
}
export const UNIT_KIND: Record<string, Kind> = { pct: "pct", int: "int", num: "num", score: "int", pts: "pts", x: "mult2", fraction: "pct", months: "int", usd: "usd" };
const NAT_ROW = (e: any, r: any) => ({ ...exhibitPlain(e), nature: r.nature ?? e.nature });
export const rowProv = NAT_ROW;
