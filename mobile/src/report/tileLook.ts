import type { Tile, Tone } from "@/src/report/types";

/**
 * Phase 76 (REQ-1180…1184): which tile is the page's hero, which tiles are counts for the chip row, and what colour a tile
 * may carry. Presentation only: the website's tiles, values, words and order stay as sent.
 */
const PALETTE: Tone[] = ["navy", "teal", "blue", "green", "purple", "rose", "gold", "slate"];
const MONEY = new Set(["money", "money2"]);
const COUNT = new Set(["count", "number"]);
const MEANING = new Set(["green", "rose", "gold"]);
const filled = (t: Tile) => t.value !== null && t.value !== undefined && t.value !== "";

/** The website gives tile i the colour PALETTE[start + i]: such a tone is a position, not a meaning (WEBSITE-FINAL P-56). */
function positional(items: Tile[]) {
  const fit = (start: number) => items.filter((t, i) => t.tone === PALETTE[(start + i) % 8]).length;
  const best = PALETTE.reduce((b, _, k) => (fit(k) > fit(b) ? k : b), 0);
  return (i: number) => fit(best) >= 2 && items[i].tone === PALETTE[(best + i) % 8];
}

/** REQ-1182 / REQ-1183: a website tone that means something (green / rose / gold, not its rotation), else negative → rose, else none. */
export function meanings(items: Tile[]): (Tone | undefined)[] {
  const isPos = positional(items);
  return items.map((t, i) => (t.tone && MEANING.has(t.tone) && !isPos(i) ? t.tone : typeof t.value === "number" && t.value < 0 ? "rose" : undefined));
}

export const isZero = (t: Tile) => typeof t.value === "number" && t.value === 0;

/** REQ-1180 / REQ-1181: the hero (website hint, else the first money tile), the count chips, the rest. */
export function tileLayout(items: Tile[], lead: boolean) {
  const all = items.map((_, i) => i);
  if (items.some((t) => t.on !== undefined)) return { hero: -1, grid: all, chips: [] as number[] }; // tab tiles stay a grid
  const hint = items.findIndex((t) => t.hero === true);
  const money = items.findIndex((t) => MONEY.has(t.kind) && filled(t));
  const own = !lead || items.length < 2 ? -1 : money; // no money tile: no hero (a lone count is a chip, REQ-1181)
  const hero = hint >= 0 ? hint : own; // Phase 78 REQ-1221: the website's marker wins wherever it is
  const chip = (i: number) => i !== hero && COUNT.has(items[i].kind) && filled(items[i]) && items[i].role !== "info";
  const chips = all.filter(chip);
  return { hero, grid: all.filter((i) => i !== hero && !chips.includes(i)), chips };
}
