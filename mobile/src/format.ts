import type { Kind, Value } from "@/src/report/types";

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function indian(value: number, decimals = 0): string {
  const [whole, part] = Math.abs(value).toFixed(decimals).split(".");
  const last3 = whole.slice(-3);
  const rest = whole.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",");
  const grouped = rest ? `${rest},${last3}` : last3;
  return `${value < 0 ? "-" : ""}${grouped}${part ? `.${part}` : ""}`;
}

const rupee = (value: number, decimals: number) => `${value < 0 ? "-" : ""}₹${indian(Math.abs(value), decimals)}`;

export function day(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  return m ? `${m[3]} ${MONTHS[Number(m[2]) - 1]} ${m[1]}` : iso;
}

function month(iso: string): string {
  const m = /^(\d{4})-(\d{2})/.exec(iso);
  return m ? `${MONTHS[Number(m[2]) - 1]} ${m[1]}` : iso;
}

function qty(value: number): string {
  const [whole, part] = indian(value, 3).split(".");
  const kept = (part ?? "").replace(/0+$/, "");
  return kept ? `${whole}.${kept}` : whole;
}

const NUMBER: Record<Exclude<Kind, "date" | "datetime" | "month" | "text">, (v: number) => string> = {
  money2: (v) => rupee(v, 2),
  money: (v) => rupee(Math.sign(v) * Math.round(Math.abs(v)), 0),
  count: (v) => indian(v),
  qty,
  number: qty,
  pct: (v) => `${v.toFixed(1)} %`,
};

export function moment(iso: string): string {
  const at = new Date(iso);
  if (Number.isNaN(at.getTime())) return iso;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(at.getDate())} ${MONTHS[at.getMonth()]} ${at.getFullYear()}, ${pad(at.getHours())}:${pad(at.getMinutes())}`;
}

/** D-46: a website time in India time (UTC+5:30, whatever the phone's zone): "16 Dec, 10:42 am". */
export function indiaTime(iso: string): string {
  const at = new Date(iso);
  if (Number.isNaN(at.getTime())) return iso;
  const ist = new Date(at.getTime() + 330 * 60_000);
  const h = ist.getUTCHours();
  const m = String(ist.getUTCMinutes()).padStart(2, "0");
  return `${ist.getUTCDate()} ${MONTHS[ist.getUTCMonth()]}, ${h % 12 || 12}:${m} ${h < 12 ? "am" : "pm"}`;
}

export function show(value: Value | undefined, kind: Kind | undefined): string {
  if (value === null || value === undefined) return "—";
  if (kind === "date") return day(String(value));
  if (kind === "datetime") return moment(String(value));
  if (kind === "month") return month(String(value));
  if (kind && kind !== "text" && typeof value === "number" && kind in NUMBER) return NUMBER[kind](value);
  return typeof value === "string" ? deIso(value) : String(value);
}

/** Phase 76 REQ-1186: an ISO date inside website text shown as a date ("2026-12-01 → 2026-12-16" → "01 Dec 2026 → 16 Dec 2026"); words unchanged. */
const ISO = /\b(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?(?![\d-])/g;
export const deIso = (text: string) => text.replace(ISO, (_, y, mo, d, h, mi) => `${d} ${MONTHS[Number(mo) - 1]} ${y}${h ? `, ${h}:${mi}` : ""}`);
/** REQ-1185: a label with a capital first letter, its words unchanged ("missing history count" → "Missing history count"). */
export const cap = (label: string) => (label ? label.charAt(0).toUpperCase() + label.slice(1) : label);

type Period = { from?: string | null; to?: string | null; text?: string | null } | null | undefined; const dayMonth = (m: RegExpExecArray) => `${Number(m[3])} ${MONTHS[Number(m[2]) - 1]}`;
/** REQ-1186: a website range as "1 Apr – 19 Dec 2026" (one day: "19 Dec 2026"); any other period: the website's own text, its ISO dates shown as dates. */
export function periodLine(p: Period): string {
  const [a, b] = [/^(\d{4})-(\d{2})-(\d{2})$/.exec(p?.from ?? ""), /^(\d{4})-(\d{2})-(\d{2})$/.exec(p?.to ?? "")];
  if (!a || !b) return deIso(p?.text ?? "");
  if (a[1] === "1900") return p?.text && !p.text.includes("1900") ? deIso(p.text) : `Shuru se – ${dayMonth(b)} ${b[1]}`; // R-BUG-655: an open from "All recorded history" sends 1900-01-01
  if (p?.from === p?.to) return `${dayMonth(b)} ${b[1]}`;
  return a[1] === b[1] ? `${dayMonth(a)} – ${dayMonth(b)} ${b[1]}` : `${dayMonth(a)} ${a[1]} – ${dayMonth(b)} ${b[1]}`;
}
