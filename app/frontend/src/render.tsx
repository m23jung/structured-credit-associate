// Deck chart route: same SmartChart component and palette as the app, bare page, fixed size. Playwright screenshots #deck-chart -> PNG.
import { useParams } from "react-router-dom";
import { useApi, useCtx } from "./api";
import { SmartChart, Pending, parseSpec, seriesCols } from "./components";
export function RenderExhibit() {
  const { role, id } = useParams(); const { period } = useCtx();
  const { d } = useApi(`/api/findings/${period}`);
  if (!d) return <Pending what="loading" />;
  const e = d.roles?.[role!]?.exhibits?.find((x: any) => x.id === id);
  const spec = e && parseSpec(e.chart ?? "");
  const need = spec ? [spec.x, ...spec.y, ...seriesCols(spec), ...spec.bands.flat(), ...spec.lines, ...(spec.facet ? [spec.facet] : [])] : [];
  const bad = Array.isArray(e?.rows) && e.rows.length && need.some(c => !(c in e.rows[0]));
  if (!e || !spec || !Array.isArray(e.rows) || bad) return <Pending what={`exhibit ${role}/${id}`} />;
  return <div id="deck-chart" style={{ width: 1600, padding: 16, background: "#fff" }}>
    <h3 style={{ margin: "0 0 8px", font: "600 20px system-ui" }}>{e.title}</h3>
    <SmartChart rows={e.rows} spec={{ ...spec, kind: e.format?.[spec.y[0]] }} height={680} big />
    <div style={{ font: "12px system-ui", color: "#6b7787", marginTop: 14 }}>{e.nature} · {e.table} · {e.script}</div></div>;
}
