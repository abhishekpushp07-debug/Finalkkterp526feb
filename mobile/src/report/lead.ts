import type { Block, ReportAnswer } from "@/src/report/types";

/**
 * Phase 68 REQ-1021 (interpreted): the report's own explanation (its about line and the website notes that come before its
 * first figure) sits behind one collapsed "ⓘ Yeh report kya batata hai" row, so the first figure is near the top. Opening it
 * shows the website's words whole, in their order.
 */
const FIGURE = new Set<Block["type"]>(["tiles", "headline", "table", "facts", "bars", "donut", "columns"]);

/** The note blocks before the first figure block (none when the report has no figure at all: then the notes stay in place). */
export function leadNotes(blocks: Block[]): Set<number> {
  const first = blocks.findIndex((b) => FIGURE.has(b.type));
  return new Set(first < 0 ? [] : blocks.flatMap((b, i) => (i < first && b.type === "note" ? [i] : [])));
}

const RAW_PERIOD = /^\s*\d{4}-\d{2}-\d{2}\s*→\s*\d{4}-\d{2}-\d{2}\s*$/; // a tagline that is only the ISO range repeats the period
/** The words behind the row: the about line (tagline), then those notes, in website order. */
export const explainTexts = (a: ReportAnswer) => [
  ...(a.tagline && !RAW_PERIOD.test(a.tagline) ? [a.tagline] : []),
  ...[...leadNotes(a.blocks)].map((i) => (a.blocks[i] as Extract<Block, { type: "note" }>).text),
];
