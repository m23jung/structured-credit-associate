// Shared template pieces: headline, tiles, chips, lazy folds, sparkline, glossary panel, and exhibit placement by the analysts' section/priority fields.
import { ReactNode, useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { PLink, useApi, useCtx } from "./api";
import { Pending, chartArg, Exhibit } from "./components";
import { CHIP, chipKey } from "./theme";

/** Status chip. Position calls display as warning / watch / stable / repaid (user decision 2026-12-06; data values unchanged, same labels as the IC deck).
 *  Watch is a tinted chip so it never reads like warning. */
const CALL_LABEL: Record<string, string> = { reduce: "warning", hold: "stable", closed: "repaid" };
export const Chip = ({ v }: { v: string }) => {
  const k = chipKey(v);
  const st = k === "watch" ? { background: "#fdf0c4", color: "#7a4a00", boxShadow: "inset 0 0 0 1px #e0a800" } : { background: CHIP[k] ?? "#6b7787" };
  return <span className="chip" style={st}>{CALL_LABEL[k] ?? v}</span>;
};

/** Metric name that opens the glossary on its definition. */
export const Gl = ({ term, children }: { term: string; children?: ReactNode }) => { const { gloss } = useCtx(); return <a className="gl" onClick={() => gloss.show(term)} title="Open glossary">{children ?? term}</a>; };

export const Tile = ({ label, term, children, sub }: { label: string; term?: string; children: ReactNode; sub?: ReactNode }) =>
  <div className="tile"><small>{term ? <Gl term={term}>{label}</Gl> : label}</small><b>{children}</b>{sub && <div className="sub">{sub}</div>}</div>;

/** Collapsed block whose children mount only when opened (keeps pages short and fast). */
export function Fold({ title, children, open = false, id }: { title: ReactNode; children: ReactNode; open?: boolean; id?: string }) {
  const [on, setOn] = useState(open);
  return <details className="fold" id={id} open={open} onToggle={e => setOn((e.target as HTMLDetailsElement).open)}><summary>{title}</summary>{on && children}</details>;
}

export function Spark({ v, w = 70, h = 20 }: { v: number[]; w?: number; h?: number }) {
  const ok = v.filter(x => x != null);
  if (ok.length < 2) return null;
  const lo = Math.min(...ok), hi = Math.max(...ok), sp = hi - lo || 1;
  const pts = ok.map((x, i) => `${(i / (ok.length - 1)) * w},${h - 2 - ((x - lo) / sp) * (h - 4)}`).join(" ");
  return <svg width={w} height={h} className="spark"><polyline points={pts} fill="none" stroke="#1f5fa8" strokeWidth="1.5" /></svg>;
}

/** Exhibits for a page, ordered by finding then priority. `scope` may be a predicate. */
export const bySection = (all: any[], section: string, scope?: (s: string) => boolean) =>
  all.filter(e => e.section === section && (!scope || scope(e.scope))).sort((a, b) => (a.finding ?? 99) - (b.finding ?? 99) || (a.priority ?? 9) - (b.priority ?? 9));

/** Page headline = an exhibit flagged headline:true: the `text col=` cell if it is a text exhibit, else its takeaway. The app writes no sentences. */
export function Headline({ all, section, scope, owner }: { all: any[]; section: string; scope?: (s: string) => boolean; owner: string }) {
  const e = bySection(all, section, scope).find(x => x.headline);
  if (!e) return <div className="headline pend"><Pending what={`headline (${owner} to flag one exhibit "headline": true)`} /></div>;
  const col = /^text\b/.test(e.chart ?? "") ? chartArg(e.chart, "col")?.[0] : undefined;
  const text = col ? (Array.isArray(e.rows) ? e.rows[0]?.[col] : null) : e.takeaway;
  if (!text) return <div className="headline pend"><Pending what={`headline text from ${e.table}`} /></div>;
  return <div className="headline"><h2>{text}</h2><small title={`${e.table}\n${e.script}`}>{e.role} · {e.nature}{e.nature === "estimate" ? " (E)" : ""}</small></div>;
}

/** Link to Workpapers pre-filtered by scope or role. */
export const WpLink = ({ q }: { q: string }) => <p className="wp"><PLink to={`/workpapers?${q}`}>Workpapers for this page →</PLink></p>;

/** Main exhibit, up to 3 supporting side by side, the rest folded under Detail. */
export function Stage({ list, fixedMain, marksFor, openSupport }: { openSupport?: boolean; list: any[]; fixedMain?: any; marksFor?: (e: any) => { x: any; label: string }[] }) {
  const m = fixedMain ?? list[0];
  const rest = list.filter(x => x !== m);
  return <>{m ? <Exhibit wide e={m} height={270} marks={marksFor?.(m)} open={/^(line|bar|stack|area)\b/.test(m.chart ?? "") ? undefined : true} /> : null}
    {rest.length > 0 && <div className="support">{rest.slice(0, 3).map(e => <Exhibit key={e.role + e.id} e={e} height={190} marks={marksFor?.(e)} open={openSupport ? undefined : false} />)}</div>}
    {rest.length > 3 && <Fold title={`Detail: ${rest.length - 3} more exhibits`}>{rest.slice(3).map(e => <Exhibit key={e.role + e.id} e={e} />)}</Fold>}</>;
}

export function GlossaryPanel() {
  const { gloss } = useCtx(); const { d } = useApi<{ text: string }>(gloss.open ? "/api/glossary" : null);
  const paras = (d?.text ?? "").split(/\n\s*\n/).filter(p => p.startsWith("**"));
  const loc = useLocation();
  useEffect(() => { gloss.hide(); }, [loc.pathname]);
  useEffect(() => { if (gloss.term) document.querySelector(`[data-hit="1"]`)?.scrollIntoView({ block: "center" }); }, [gloss.term, d]);
  if (!gloss.open) return null;
  const head = (p: string) => (p.match(/^\*\*(.+?)\.?\*\*/)?.[1] ?? "");
  return <aside className="gloss"><button onClick={gloss.hide}>✕</button><h3>Glossary</h3>
    {!d ? <Pending what="loading" /> : paras.map((p, i) => { const h = head(p); const hit = !!gloss.term && new RegExp(`\\b${gloss.term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`, "i").test(h);
      return <p key={i} className={hit ? "hit" : ""} data-hit={hit ? 1 : 0}><b>{h}.</b> {p.replace(/^\*\*.+?\*\*\s*/, "")}</p>; })}</aside>;
}

const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/** Month-grid period picker: year arrows + 12 months; months without data are disabled. `hint` shows on hover. */
export function MonthPicker({ value, periods, onChange, hint }: { value: string; periods: string[]; onChange: (p: string) => void; hint?: string }) {
  const [open, setOpen] = useState(false);
  const [y, setY] = useState(+value.slice(0, 4));
  const years = [...new Set(periods.map(p => +p.slice(0, 4)))];
  const has = new Set(periods);
  return <span className="mp" onMouseLeave={() => setOpen(false)}>
    <button className="mpbtn" title={hint} onClick={() => { setY(+value.slice(0, 4)); setOpen(!open); }}>{MON[+value.slice(5) - 1]} {value.slice(0, 4)} ▾</button>
    {open && <div className="mppop">
      <div className="mpy"><button disabled={y <= Math.min(...years)} onClick={() => setY(y - 1)}>‹</button><b>{y}</b><button disabled={y >= Math.max(...years)} onClick={() => setY(y + 1)}>›</button></div>
      <div className="mpg">{MON.map((m, i) => { const p = `${y}-${String(i + 1).padStart(2, "0")}`;
        return <button key={m} disabled={!has.has(p)} className={p === value ? "on" : ""} onClick={() => { onChange(p); setOpen(false); }}>{m}</button>; })}</div>
    </div>}
  </span>;
}
