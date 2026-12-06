// One palette for app and deck charts (labels/colours only, no data). The deck renderer is the app's /render route, so it shares this file.
// Same as the IC deck (scripts/deck/build_deck_pdf.py DEAL_C); validated for colour-blind separation in deal order.
export const DEAL_COLOR: Record<string, string> = { "2024-1": "#5b3fc4", "2024-2": "#0f9488", "2024-5": "#9a7b00", "2025-1": "#c2489a" };
// Scenarios and every non-deal series are neutral (never a deal hue); scenarios are also told apart by dash.
export const SCENARIO_COLOR: Record<string, string> = { base: "#1b2430", downside: "#6b7787", severe: "#98a2b3" };
export const SCENARIO_DASH: Record<string, string> = { base: "", downside: "6 3", severe: "2 3", proj_base: "4 3", proj_downside: "8 4", proj_severe: "2 3" };
export const NEUTRAL = ["#3b4a5c", "#98a2b3", "#8c564b", "#b8a99a", "#5f6b2a", "#c9a0a0", "#6b7787", "#d6d9de"];
export const PALETTE = ["#1f5fa8", "#d1495b", "#2a9d8f", "#e9a23b", "#7b5ea7", "#4c9f38", "#8c564b", "#17becf"];
export const PEER = "#c3c8d0";       // peers and Annex A history lines
export const BAND = "#9bb4d3";       // Annex A band
export const INK = "#1b2430";
export const MUTED = "#6b7787";
export const EST = "#b45309";
// status chips (ok / near / breached) and call chips (hold / watch / reduce / closed); the same on every page
export const CHIP: Record<string, string> = { ok: "#15803d", near: "#b7791f", breached: "#b91c1c", hold: "#15803d", watch: "#b7791f", reduce: "#b91c1c", closed: "#6b7787", below: "#b91c1c", "at target": "#15803d" };
export const chipKey = (s: string) => (s ?? "").toLowerCase().startsWith("reduce") ? "reduce" : (s ?? "").toLowerCase();
/** Fixed colour per deal and per scenario; anything else takes the next palette colour. */
export function colorFor(keys: string[]): Record<string, string> {
  let i = 0;
  return Object.fromEntries(keys.map(k => [k, DEAL_COLOR[k] ?? SCENARIO_COLOR[k] ?? NEUTRAL[i++ % NEUTRAL.length]]));
}
