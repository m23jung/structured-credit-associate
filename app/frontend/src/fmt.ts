// The one formatting module: $m 1dp, % 1dp, multiples 1dp.
export type Kind = "ord" | "usd" | "pct" | "int" | "mult" | "mult2" | "yrs" | "pts" | "date" | "text" | "num";
/** Round half up to d places (matches the Python/deck side; JS toFixed shows 0.885 as 0.88). Never returns "-0.0". */
const R = (v: number, d: number): string => { const m = Math.pow(10, d), r = Math.sign(v) * Math.floor(Math.abs(v) * m + 0.5 + 1e-9) / m; return (r === 0 ? 0 : r).toFixed(d); };
export function fmt(v: unknown, kind: Kind = "num"): string {
  if (v === null || v === undefined || v === "") return "–";
  if (typeof v === "boolean") return v ? "Yes" : "No";
  if (typeof v !== "number") return String(v);
  switch (kind) {
    case "ord": { const n = Math.round(v * 100), s = n % 100 >= 11 && n % 100 <= 13 ? "th" : ["th", "st", "nd", "rd"][n % 10 > 3 ? 0 : n % 10]; return `${n}${s}`; } // percentile as 75th
    case "usd": { const s = R(Math.abs(v) / 1e6, 1); return `${v < 0 && +s !== 0 ? "-" : ""}$${s}m`; }
    case "pct": return `${R(v * 100, 1)}%`;
    case "mult": return `${R(v, 1)}x`;
    case "yrs": return `${R(v, 1)}y`;
    case "pts": return `${R(v * 100, 1)} pts`; // fraction shown as percentage points
    case "mult2": return `${R(v, 2)}x`; // next to a threshold, so equal-looking values are not misread
    case "int": return v.toLocaleString("en-US", { maximumFractionDigits: 0 });
    case "num": return Math.abs(v) >= 100 ? v.toLocaleString("en-US", { maximumFractionDigits: 1 }) : R(v, 3);
    default: return String(v);
  }
}
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export function monthLabel(p: string) { const [y, m] = p.split("-"); return `${MON[+m - 1]}-${y.slice(2)}`; }
// Guess a format for analyst-table columns not in the provenance map. Analysts may override with exhibit.format.
export function guessKind(col: string): Kind {
  if (/(months|age|^n_|_n$|count|num_|trailing|^cal_|^rank|lag|^position$)/.test(col)) return "int";
  if (/(multiple|coverage|_x$)/.test(col)) return "mult";
  if (/^(oc|oc_target|oc_gap|balance)$/.test(col)) return "usd";
  if (/(_usd|_amt|balance|cash|proceeds|pool_end|oc_amount|oc_target$|oc_gap|reserve|_pool$|face)/.test(col)) return "usd";
  if (/(cnl|dq|pctile|rate|ratio|pct|spread|stress|ext|gap|cpr|ce$|_ce|^ce_|coupon|share|severity|oc_)/.test(col)) return "pct";
  if (/date/.test(col)) return "date";
  return "num";
}

// Display labels for chart legends/tooltips. Known columns first, then a generic prettifier. Labels only.
const LABELS: Record<string, string> = {
  margin_t3: "Spread minus loss, trailing 3m", margin: "Spread minus loss, current month", cum_gross_ratio: "Cumulative gross loss", cnl_ratio_now: "CNL now",
  hist_pctile_now: "Percentile now", hist_pctile_6m_ago: "Percentile 6m ago", calendar_shock_yoy: "Calendar shock (YoY)", mean_age_effect_yoy: "Age effect (YoY)", raw_median_yoy: "Raw median (YoY)",
  annexa_cnl_median: "Annex A median", annexa_cnl_min: "Annex A min", annexa_cnl_max: "Annex A max",
  peer_cnl_median: "Peer median", peer_cnl_p10: "Peer p10", peer_cnl_p90: "Peer p90", deal_cnl: "Deal CNL",
  cnl_ratio: "CNL", dq_60_plus_pct: "60+ DQ", dq_31_plus_pct: "31+ DQ", dq_31_60_pct: "31-60 DQ", dq_61_90_pct: "61-90 DQ", dq_91_plus_pct: "91+ DQ",
  extension_rate: "Extension rate", annualized_net_loss_rate: "Annualized net loss", excess_spread_annualized: "Excess spread (proxy)",
  alt_method: "Curve alternative", oc_amount: "OC", oc_target: "OC target", oc_gap: "OC minus target", cum_cash_received: "Cumulative cash", credit_enhancement: "Hard CE",
};
const WORDS: Record<string, string> = { next6: "next 6m", dq60: "60+ DQ", nl: "net loss", t3: "trailing 3m", hist: "history", shock: "shock", cnl: "CNL", dq: "DQ", oc: "OC", ce: "CE", apr: "APR", cpr: "CPR", ann: "annualized", pct: "%", pctile: "percentile", yoy: "YoY", mom: "MoM", wal: "WAL", abs: "ABS", usd: "$", xs: "excess spread", halfcash: "half-cash", co: "charge-off", prior6: "prior 6m", last6: "last 6m" };
export function label(c: string): string {
  if (LABELS[c]) return LABELS[c];
  const w = c.split("_").map(x => WORDS[x] ?? x).join(" ");
  return w.charAt(0).toUpperCase() + w.slice(1);
}

/** Axis title that says which time basis a chart uses (seasoning vs calendar). Category axes get none. */
export function axisTitle(x: string, numeric: boolean): string | undefined {
  if (x === "months_seasoned") return "Months seasoned (same-age comparison)";
  if (/^(ym|cal_month|distribution_date|date|period)$/.test(x)) return "Calendar month (distribution date)";
  return numeric ? label(x) : undefined;
}
