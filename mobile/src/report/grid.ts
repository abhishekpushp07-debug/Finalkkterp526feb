import { show } from "@/src/format";
import { underKeys } from "@/src/report/above";
import { cellOf, rowParts } from "@/src/report/anatomy";
import type { Column, Kind, Row, TableBlock } from "@/src/report/types";

/**
 * Phase 67 (REQ-1000…1008): layout facts of a website table. Nothing here makes a figure: values, counts and totals are the
 * website's; only widths, which columns are figures, and which words the head shows are decided here.
 */
const WIDTH: Partial<Record<Kind, number>> = { text: 164, date: 104, datetime: 152, month: 104, money2: 140, money: 124, count: 84, qty: 100, number: 100, pct: 84 };
const FIGURE = new Set<string>(["money2", "money", "count", "qty", "number", "pct"]);
export const isFigure = (c: Column) => FIGURE.has(c.kind);
export const widthOf = (c: Column) => WIDTH[c.kind] ?? 140;
export const isDated = (t: TableBlock) => t.columns.some((c) => c.kind === "date");

/** REQ-1005: more columns than the card shows (title · hero · one secondary line) → the "Table view" toggle. */
export function wide(t: TableBlock) {
  const under = underKeys(t.columns);
  return t.columns.filter((c) => !under.has(c.key)).length > 3;
}

/** REQ-1008: "N of M lines": the lines the website has sent so far, of the website's own total. */
export const linesOf = (t: TableBlock) => (t.page?.total === undefined ? null : `${show(t.rows.length, "count")} of ${show(t.page.total, "count")} lines`);

/** REQ-1002 (interpreted): the website sends no group rows, so the group pinned is the website's date on the top line. */
export function groupOf(t: TableBlock, row: Row | null) {
  const c = t.columns.find((x) => x.kind === "date");
  return row && c && row[c.key] ? cellOf(row, c) : null;
}

/** REQ-1001 in cards: the names of the title column and the hero column, as the card draws them. */
export function cardHeads(t: TableBlock) {
  const { main, hero } = rowParts(t.columns);
  return { left: main?.label ?? "", right: hero?.label ?? null };
}

const slots = new WeakMap<TableBlock, boolean>();
/** REQ-1000: a table whose lines carry website opens keeps the chevron's room on every line: figures share one right edge. */
export function slotted(t: TableBlock) {
  let has = slots.get(t);
  if (has === undefined) slots.set(t, (has = t.rows.some((r) => !!r._open)));
  return has;
}

/** A Table view cell: the website value as the app formats it; a field the website did not send on this line stays blank. */
export const gridCell = (row: Row, c: Column) => (c.key in row ? cellOf(row, c) : "");
