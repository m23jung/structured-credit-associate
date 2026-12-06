// Dev-only (Playwright). Usage: node app/tools/shots.mjs <period> [outdir]  (app must be running)
// Screenshots every v2 page -> drafts/<period>/app_screens/ (old files removed first). Deck charts: node app/tools/deck_charts.mjs <period>
import { chromium } from "../frontend/node_modules/playwright/index.mjs";
import { mkdirSync, rmSync, readdirSync } from "fs";
const period = process.argv[2], base = "http://localhost:5173";
const out = process.argv[3] ?? `drafts/${period}/app_screens`;
mkdirSync(out, { recursive: true });
if (!process.argv[4]) for (const f of readdirSync(out)) if (f.endsWith(".png")) rmSync(`${out}/${f}`);
const meta = await (await fetch(`${base}/api/meta`)).json();
const deals = meta.deals.filter(d => d.portfolio).map(d => d.deal);
const pages = [["monitor", "/"], ["performance", "/performance"], ["outlook", "/outlook"], ["workpapers", "/workpapers"], ["data", "/data"],
  ...deals.map(d => [`deal_${d}`, `/deal/${d}`]), ...meta.positions.map(p => [`position_${p.position}`, `/position/${p.position}`]),
  ...["performance", "outlook", "source"].flatMap(l => [[`deal_${deals[deals.length - 1]}_${l}`, `/${l}/deal/${deals[deals.length - 1]}`], [`position_7_${l}`, `/${l}/position/7`]]),
  ["deal_servicer", `/source/deal/${deals[deals.length - 1]}?tab=servicer&x=1`], ["redirect_old_link", "/positions/4"]];
const only = process.argv[4];
const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1500, height: 900 } });
const errs = []; pg.on("pageerror", e => errs.push(String(e))); pg.on("console", m => m.type() === "error" && errs.push(m.text()));
// acceptance checks: <= 3 series per chart (4 on combined deal charts: one line per portfolio deal, user decision 2026-12-05), no raw column names in legends
const check = async (n) => { const bad = await pg.evaluate(() => [...document.querySelectorAll(".chart")].flatMap(c => {
  const lines = [...c.querySelectorAll(".recharts-line .recharts-line-curve")].filter(p => p.getAttribute("stroke") !== "#c3c8d0" && !p.getAttribute("stroke-dasharray")).length;
  const bars = c.querySelectorAll(".recharts-bar").length, raw = [...c.querySelectorAll(".recharts-legend-item-text")].map(t => t.textContent).filter(t => /_/.test(t));
  return [...(lines > 4 || bars > 3 ? [`${lines} lines/${bars} bars`] : []), ...raw.map(r => `raw legend ${r}`)]; }));
  bad.forEach(b => { console.log(`ACCEPTANCE FAIL ${n}: ${b}`); errs.push(`${n}: ${b}`); }); };
const shot = async (n) => { await pg.waitForTimeout(1500); await check(n); await pg.screenshot({ path: `${out}/${n}.png`, fullPage: true }); const h = await pg.evaluate(() => document.body.scrollHeight); console.log("wrote", `${out}/${n}.png`, "height", h); };
for (const [n, p] of pages) { if (only && !n.includes(only)) continue; await pg.goto(`${base}${p}${p.includes("?") ? "&" : "?"}period=${period}`); await shot(n); }
if (!only) { await pg.goto(`${base}/?period=${period}`); await pg.getByRole("button", { name: "Glossary" }).click(); await shot("glossary_open"); }
await b.close(); if (errs.length) { console.log("CONSOLE ERRORS:\n" + [...new Set(errs)].join("\n")); process.exit(1); }
