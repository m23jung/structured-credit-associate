// HTML -> PDF (one 1280x720 page per <section class="slide">). Usage: node scripts/deck/print_pdf.mjs in.html out.pdf [out_png_dir]
import { chromium } from "../../app/frontend/node_modules/playwright/index.mjs";
import { pathToFileURL } from "url";
const [, , inp, out, pngDir] = process.argv;
const b = await chromium.launch();
const pg = await b.newPage({ viewport: { width: 1280, height: 720 } });
await pg.goto(pathToFileURL(inp).href);
await pg.pdf({ path: out, width: "1280px", height: "720px", printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 }, preferCSSPageSize: true });
if (pngDir) {
  const n = await pg.locator("section.slide").count();
  for (let i = 0; i < n; i++) await pg.locator("section.slide").nth(i).screenshot({ path: `${pngDir}/slide_${String(i).padStart(2, "0")}.png` });
}
await b.close();
