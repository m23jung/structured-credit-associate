import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { useLocation, useNavigate, Link } from "react-router-dom";
import type { Kind } from "./fmt";

export type ColProv = { kind: Kind; nature: string; desc: string; source: string };
export type Prov = { columns: Record<string, Record<string, ColProv>>; filings: Record<string, string> };
export type Meta = any;
type Gloss = { open: boolean; term?: string; show: (t?: string) => void; hide: () => void };
type Ctx = { gloss: Gloss; period: string; setPeriod: (p: string) => void; meta: Meta; prov: Prov; to: (path: string) => string };
const C = createContext<Ctx>(null as any);
export const useCtx = () => useContext(C);

export function useApi<T = any>(url: string | null, deps: any[] = []) {
  const [d, setD] = useState<T | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    if (!url) return;
    let live = true; setD(null); setErr(null);
    fetch(url).then(r => (r.ok ? r.json() : Promise.reject(`${r.status} ${url}`))).then(j => live && setD(j)).catch(e => live && setErr(String(e)));
    return () => { live = false; };
  }, [url, ...deps]);
  return { d, err };
}

export function Provider({ children }: { children: ReactNode }) {
  const { d: meta, err } = useApi<Meta>("/api/meta");
  const { d: prov } = useApi<Prov>("/api/provenance");
  const loc = useLocation(); const nav = useNavigate();
  const [g, setG] = useState<{ open: boolean; term?: string }>({ open: false });
  if (err) return <div className="pending">Backend unreachable: {err}. Start with app/run.sh</div>;
  if (!meta || !prov) return <div className="pending">Loading…</div>;
  const period = new URLSearchParams(loc.search).get("period") || meta.latest;
  const setPeriod = (p: string) => nav(`${loc.pathname}?period=${p}`);
  // /deals/X and /positions/N keep the current lens (Overview / Performance / Outlook / Source): /<lens>/deal/X, /<lens>/position/N
  const to = (path: string) => { const lens = ["performance", "outlook", "source"].find(l => loc.pathname.split("/")[1] === l);
    const p = path.replace(/^\/(deals|positions)\/([^?]+)/, (_, k, v) => `${lens ? "/" + lens : ""}/${k === "deals" ? "deal" : "position"}/${v}`);
    return `${p}${p.includes("?") ? "&" : "?"}period=${period}`; };
  return <C.Provider value={{ gloss: { ...g, show: (term?: string) => setG({ open: true, term }), hide: () => setG({ open: false }) }, period, setPeriod, meta, prov, to }}>{children}</C.Provider>;
}

export function PLink({ to, children }: { to: string; children: ReactNode }) {
  const { to: t } = useCtx(); return <Link to={t(to)}>{children}</Link>;
}

/** All analyst exhibits + tables + memos for the period (one fetch, shared by every page). null while loading. */
const FCACHE: Record<string, Promise<any>> = {};
export function useFindings(): { roles: Record<string, any> | null; all: any[] } {
  const { period } = useCtx(); const [d, setD] = useState<any>(null);
  useEffect(() => { FCACHE[period] ??= fetch(`/api/findings/${period}`).then(r => r.json()); let live = true; FCACHE[period].then(j => live && setD(j.roles)); return () => { live = false; }; }, [period]);
  return { roles: d, all: d ? Object.values(d).flatMap((r: any) => r?.exhibits ?? []) : [] };
}
