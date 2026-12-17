import { show } from "@/src/format";
import type { Column, Row } from "@/src/report/types";

/** D-45 (5.3 §3): the columns another column draws under itself (`above: "<key>"`); those are not drawn on their own. */
export const underKeys = (columns: Column[]) => new Set(columns.map((c) => c.above).filter((k): k is string => !!k));

const text = (row: Row, c: Column | undefined) => {
  const v = c ? row[c.key] : undefined;
  return v === null || v === undefined || v === "" ? "" : show(v as never, c?.kind);
};

/**
 * D-45: an `above` cell = its own value (bold) with the target column's value below (small, muted).
 * Only one written → that one on top; both the same (case-insensitive) → once. Nothing → "—" as any empty cell.
 */
export function stacked(row: Row, column: Column, columns: Column[]): { top: string; below: string | null } {
  const own = text(row, column);
  if (!column.above) return { top: own || show(null, column.kind), below: null };
  const under = text(row, columns.find((c) => c.key === column.above));
  if (!own && !under) return { top: show(null, column.kind), below: null };
  if (!own || !under) return { top: own || under, below: null };
  if (own.trim().toLowerCase() === under.trim().toLowerCase()) return { top: own, below: null };
  return { top: own, below: under };
}
