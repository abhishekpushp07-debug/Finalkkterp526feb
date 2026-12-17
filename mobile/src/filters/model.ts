import type { Filter, Params } from "@/src/report/types";

/** Filters the owner chooses (hidden ones only travel in `open.params`). */
export const shownFilters = (filters: Filter[]) => filters.filter((f) => !f.hidden);

const flagOn = (v: unknown) => v === true || v === 1 || v === "1" || v === "true";

/** A filter's value in its sending form (REQ-128): multi "a,b", one / choice id, date YYYY-MM-DD, flag "1" / "0", text / number as typed. */
function sendForm(f: Filter, v: unknown): string {
  if (f.kind === "flag") return flagOn(v) ? "1" : "0";
  if (v === undefined || v === null) return "";
  if (f.kind === "number" && typeof v === "number") return String(v);
  return String(v);
}

export const defaultOf = (f: Filter) => sendForm(f, f.default);
export const currentOf = (f: Filter, params: Params) => (params[f.key] === undefined || params[f.key] === "" ? defaultOf(f) : sendForm(f, params[f.key]));

/** Count of shown filters the owner changed on this level (badge on the Filters pill): against the params the level was opened with
 * (a drill's own open.params), else the catalog default. */
export const changedCount = (filters: Filter[], params: Params, opened: Params = {}) =>
  shownFilters(filters).filter((f) => currentOf(f, params) !== currentOf(f, opened)).length;

/** Sets one filter; a value equal to the default (or an empty one) is left out, so the pipeline applies its own default. */
export function put(params: Params, f: Filter, value: string): Params {
  const next = { ...params };
  if (value === "" || value === defaultOf(f)) delete next[f.key];
  else next[f.key] = value;
  return next;
}

/** Every shown filter back to its catalog default; hidden ones (drill context) stay. */
export function resetAll(filters: Filter[], params: Params): Params {
  const next = { ...params };
  shownFilters(filters).forEach((f) => delete next[f.key]);
  return next;
}

export const idsOf = (value: string) => value.split(",").filter(Boolean);

/** `parties` and `items` take the extra list filter 03-GLOBAL-LISTS.md names when the same report has that filter chosen. */
export function listExtra(f: Filter, filters: Filter[], params: Params): string {
  const by = f.list === "parties" ? ["party-types", "type"] : f.list === "items" ? ["item-categories", "category_id"] : null;
  if (!by) return "";
  const source = filters.find((x) => x.list === by[0]);
  const value = source ? currentOf(source, params) : "";
  return value ? `${by[1]}=${encodeURIComponent(value)}` : "";
}

// Per-report filter memory while the app is open (REQ-141: forgotten on Darshan).
const kept = new Map<string, Params>();
export const recallFilters = (key: string) => kept.get(key);
export const keepFilters = (key: string, params: Params) => kept.set(key, params);
export const forgetFilters = () => kept.clear();

/** D-48 (5.4 §3): a report with `either` opens only once one of those filters has a value. */
export const eitherMet = (either: string[] | undefined, params: Params) => !either?.length || either.some((k) => params[k] !== undefined && String(params[k]) !== "");

/** D-48: the line on the panel: the CTO's words for Party type / Party, else the filters' own labels joined with "ya". */
export function eitherLine(either: string[], filters: Filter[]): string {
  if (either.includes("party_types") && either.includes("parties") && either.length === 2) return "Party type ya Party chuniye";
  return `${either.map((k) => filters.find((f) => f.key === k)?.label ?? k).join(" ya ")} chuniye`;
}
