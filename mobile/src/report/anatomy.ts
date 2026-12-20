import { cap, show } from "@/src/format";
import { stacked, underKeys } from "@/src/report/above";
import type { Column, Kind, Row, Tile, Tone } from "@/src/report/types";

/**
 * Phase 65 (REQ-960…964): one card anatomy for every tile and table row: one label, one hero figure, at most one secondary
 * line, and an optional chip. The website sends no hero hint for table columns, so the hero is the first money column in
 * website order, else the first other figure column (REQ-961; each guess is listed in WEBSITE-FINAL "needs hero hint").
 * Nothing is dropped: `rowFacts` / `tileFacts` list every field for the facts sheet, with website labels and order.
 */
export type Fact = { label: string; value: string; open?: unknown; tech?: boolean; last?: boolean };

const MONEY = new Set<Kind>(["money2", "money"]);
const FIGURE = new Set<Kind>(["money2", "money", "count", "qty", "number", "pct"]);
const filled = (row: Row, c: Column) => row[c.key] !== undefined && row[c.key] !== null && row[c.key] !== "";
export const cellOf = (row: Row, c: Column | undefined) => (c ? show(row[c.key] as never, c.kind) : "");

export function rowParts(columns: Column[]) {
  const under = underKeys(columns);
  const shown = columns.filter((c) => !under.has(c.key));
  const main = shown.find((c) => c.kind === "text") ?? shown[0];
  const hint = shown.find((c) => c.hero === true && c !== main); // Phase 78 REQ-1221: the website's hero marker first
  const hero = hint ?? shown.find((c) => MONEY.has(c.kind) && c !== main) ?? shown.find((c) => FIGURE.has(c.kind) && c !== main);
  return { main, hero, rest: shown.filter((c) => c !== main && c !== hero) };
}

/** REQ-962: the website's own "below" (D-45 `above`) for the title, else the next filled column in website order. */
export function rowCard(row: Row, columns: Column[]) {
  const { main, hero, rest } = rowParts(columns);
  const top = main ? stacked(row, main, columns) : { top: "", below: null };
  const next = rest.find((c) => (c.above ? stacked(row, c, columns).top !== show(null, c.kind) : filled(row, c)));
  const second = top.below ?? (next ? secondLine(row, next, columns) : null);
  return { title: top.top, hero: hero ? cellOf(row, hero) : null, second };
}

function secondLine(row: Row, c: Column, columns: Column[]) {
  const value = c.above ? stacked(row, c, columns).top : cellOf(row, c);
  return c.kind === "text" || c.kind === "date" ? value : `${cap(c.label)}: ${value}`; // Phase 76 REQ-1185
}

const UUID = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;
/** Phase 66 REQ-984: internal ids (a `_id(s)` key, or a value that is a uuid / uuid list) go under "Technical". */
const technical = (c: Column, v: unknown) => /(^|_)ids?$/i.test(c.key) || UUID.test(typeof v === "string" ? v : JSON.stringify(v ?? ""));
const link = (open: unknown, title?: unknown): Fact[] => (open ? [{ label: "Aage", value: typeof title === "string" && title ? title : "Kholo", open }] : []); // REQ-983: the card's own open, first

/** Every column the website sent for this row, in website order and words (REQ-963/964); ids last, under Technical; Phase 68: then the website's line `_note`. */
export const rowFacts = (row: Row, columns: Column[]): Fact[] => [
  ...link(row._open, row._open?.title),
  ...columns.filter((c) => c.key in row).map((c) => ({ label: c.label, value: cellOf(row, c), tech: technical(c, row[c.key]) })),
  ...(typeof row._note === "string" && row._note ? [{ label: "", value: row._note, last: true }] : []), // Phase 78 REQ-1227: the sheet's last line
];

export const tileFacts = (t: Tile): Fact[] => [
  ...link(!t.lock ? t.open : null, t.open?.title),
  { label: t.label, value: show(t.value, t.kind) },
  ...(t.sub ? [{ label: "", value: t.sub }] : []),
];

/** REQ-969: the website's 8 tones folded into 5 accents: positive, negative, warning, brand, and neutral (no tone = the plain edge). */
const ACCENT: Partial<Record<Tone, Tone>> = { green: "green", rose: "rose", gold: "gold", teal: "teal" };
export const accentOf = (tone: Tone | undefined): Tone | undefined => (tone ? ACCENT[tone] : undefined);
