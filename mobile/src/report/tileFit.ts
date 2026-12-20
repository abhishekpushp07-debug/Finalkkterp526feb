import { useState } from "react";
import type { LayoutChangeEvent } from "react-native";

import { show } from "@/src/format";
import type { Tile } from "@/src/report/types";

const MAX = 22;
const MIN = 13;
/** Rough em width of a figure: digits and ₹ / minus wide, separators narrow (bold, tabular digits). */
const ems = (text: string) => [...text].reduce((n, ch) => n + (/[\d₹]/.test(ch) ? 0.56 : /[,.·\s]/.test(ch) ? 0.26 : 0.45), 0);
const figure = (t?: Tile) => (t && t.value !== null && t.value !== undefined && t.value !== "" ? String(show(t.value, t.kind)) : "");

/**
 * Phase 70 (REQ-1065, review of the Finance tiles): the two cards of one tile row draw their figures at one size, the
 * size the longer of the two needs to fit its half (22 at most, 13 at least), so a row reads level and no figure is cut.
 * A last card alone on its row spans the width and keeps 22. The Txt `fit` stays as the last guard.
 */
/** Rows as drawn: a sentence tile (website text over 24 letters) gets its own full-width row; the rest pair up in order. */
export function tileRows(items: Tile[]) {
  const prose = (t: Tile) => t.kind === "text" && figure(t).length > 24; // Phase 71
  const rows: number[][] = [];
  let open: number | null = null;
  items.forEach((t, i) => {
    if (prose(t)) rows.push([i]);
    else if (open === null) open = rows.push([i]) - 1;
    else {
      rows[open].push(i);
      open = null;
    }
  });
  return { rows, prose: items.map(prose) };
}

export function rowSizes(items: Tile[], width: number) {
  const room = width * 0.486 - 44;
  const size = (a: string, b: string) => (width ? Math.max(MIN, Math.min(MAX, room / Math.max(ems(a), ems(b), 1))) : MAX);
  const { rows, prose } = tileRows(items);
  const out = items.map(() => MAX);
  for (const r of rows) for (const i of r) out[i] = prose[i] ? 0 : r.length === 1 ? MAX : size(figure(items[r[0]]), figure(items[r[1]]));
  return out;
}

export function useRowSizes(items: Tile[]) {
  const [width, setWidth] = useState(0);
  const wide = new Set(tileRows(items).rows.filter((r) => r.length === 1).flat());
  return { sizes: rowSizes(items, width), wide, onLayout: (e: LayoutChangeEvent) => setWidth(e.nativeEvent.layout.width) };
}
