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
  return String(value);
}
