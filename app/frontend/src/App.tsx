import { NavLink, Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import { Provider, useCtx } from "./api";
import { monthLabel } from "./fmt";
import { Monitor, Performance, Outlook, Workpapers, DataPage } from "./pages";
import { Scoped, ScopeBar, lensOf } from "./deal";
import { RenderExhibit } from "./render";
import { GlossaryPanel, MonthPicker } from "./ui";

function Shell() {
  const { period, setPeriod, meta, to, gloss } = useCtx();
  const loc = useLocation();
  const pd = meta.period_dates.find((p: any) => p.period === period);
  const v = meta.validation; const ok = v.exit_code === 0;
  const lens = lensOf(loc.pathname), other = /^\/(workpapers|data)/.test(loc.pathname);
  const scope = (loc.pathname.match(/\/(deal|position)\/[^/]+$/) ?? [""])[0]; // keeps the deal/position when switching lens
  return (
    <>
      <header>
        <div className="hl"><b className="brand">EART Portfolio Monitor</b>
          <MonthPicker value={period} periods={meta.periods} onChange={setPeriod}
            hint={`${monthLabel(period)} distribution · ${pd ? monthLabel(pd.collection_period_end.slice(0, 7)) : "?"} collections`} />
        </div>
        <div><span className={ok ? "ok" : "bad"} title={v.checks.map((c: any) => `${c.status}: ${c.name}`).join("\n")}>
          {ok ? "✓ Data validated" : "✗ Data check failed"}</span>
          <button className="glbtn" onClick={() => gloss.show()} aria-label="Glossary"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5z" /><path d="M4 19.5V21h16" /></svg>Glossary</button></div>
      </header>
      <nav>
        {[["", "Overview"], ["performance", "Performance"], ["outlook", "Outlook"], ...(scope ? [["source", "Source"]] : [])].map(([l, n]) =>
          <NavLink key={l} to={to(`${l ? "/" + l : ""}${scope}` || "/")} className={() => (lens === l && !other ? "active" : "")}>{n}</NavLink>)}<span className="sep">|</span>
        <NavLink to={to("/workpapers")}>Workpapers</NavLink><NavLink to={to("/data")}>Data</NavLink>
      </nav>
      <main key={loc.pathname + period}>
        <Routes>
          <Route path="/" element={<><ScopeBar /><Monitor /></>} /><Route path="/performance" element={<><ScopeBar /><Performance /></>} /><Route path="/explain" element={<Navigate to={to("/performance")} replace />} /><Route path="/outlook" element={<><ScopeBar /><Outlook /></>} />
          {["", "/performance", "/outlook", "/source"].flatMap(l => [<Route key={l + "d"} path={`${l}/deal/:deal`} element={<Scoped lens={l.slice(1)} />} />, <Route key={l + "p"} path={`${l}/position/:id`} element={<Scoped lens={l.slice(1)} />} />])}
          <Route path="/source" element={<Navigate to={to("/")} replace />} />
          <Route path="/deals/:deal" element={<Old k="deal" />} /><Route path="/positions/:id" element={<Old k="position" />} />
          <Route path="/workpapers" element={<Workpapers />} /><Route path="/data" element={<DataPage />} />
          <Route path="/collateral" element={<Navigate to={to("/performance")} replace />} /><Route path="/shelf" element={<Navigate to={to("/workpapers")} replace />} />
        </Routes>
      </main>
      <GlossaryPanel />
    </>
  );
}
/** Old links (/deals/X, /positions/N) → Overview at that scope. */
function Old({ k }: { k: string }) { const { deal, id } = useParams(); const { to } = useCtx(); return <Navigate to={to(`/${k}/${deal ?? id}`)} replace />; }
export default function App() {
  return <Provider><Routes><Route path="/render/:role/:id" element={<RenderExhibit />} /><Route path="*" element={<Shell />} /></Routes></Provider>;
}
