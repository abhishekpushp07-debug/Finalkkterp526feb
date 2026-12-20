import type { Block, ReportAnswer } from "@/src/report/types";

/**
 * Phase 69 REQ-1044: the skeleton takes the shape of the report as it last came (this session): headline, tile rows,
 * facts, table rows, notes, in website order (first 6 blocks). Before the first answer the plain shape is drawn.
 */
export type Bone = { k: "headline" | "tiles" | "facts" | "table" | "note" | "heading"; n?: number };
const shapes = new Map<string, Bone[]>();

const boneOf = (b: Block): Bone | null =>
  b.type === "tiles" ? { k: "tiles", n: Math.min(3, Math.ceil(b.items.length / 2)) } : ["headline", "facts", "table", "note", "heading"].includes(b.type) ? { k: b.type as Bone["k"] } : null;

export function rememberShape(id: string, answer: ReportAnswer) {
  shapes.set(id, (answer.blocks ?? []).flatMap((b) => boneOf(b) ?? []).slice(0, 6));
}

export const shapeOf = (id?: string) => (id ? shapes.get(id) : undefined);

/** REQ-1046: "Abhi ka" — the website's own answer time, only when the website sends one (none recorded yet: WEBSITE-FINAL P69-1). */
export function answerTime(answer: ReportAnswer): string | null {
  const a = answer as ReportAnswer & { as_of?: unknown; generated_at?: unknown };
  const t = a.as_of ?? a.generated_at;
  return typeof t === "string" && t ? t : null;
}
