import type { Kind } from "@/src/report/types";

/**
 * Phase 68 REQ-1025 / 1026 / 1028: a thin bar only for a figure the website itself sends as a percent: kind `pct`, or a text
 * value under a label ending in "%" that reads as a percent ("4.55%"). The number beside it is drawn unchanged; the bar is
 * capped 0–100 for drawing and a value outside that gets a marker at the capped end. A count under a "%" label ("Biggest 5%")
 * is not a percent and gets no bar. Nothing is computed from other figures.
 */
const TEXT_PCT = /^\s*(-?\d+(?:\.\d+)?)\s*%\s*$/;

export function pctOf(kind: Kind | string | undefined, label: string, value: unknown): number | null {
  if (kind === "pct") return typeof value === "number" && Number.isFinite(value) ? value : null;
  if (kind !== "text" || !/%\s*$/.test(label) || typeof value !== "string") return null;
  const m = TEXT_PCT.exec(value);
  return m ? Number(m[1]) : null;
}
