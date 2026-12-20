import type { Params } from "@/src/report/types";
import { toast } from "@/src/ui/Toast";

/** REQ-1143: the line shown when a hand-typed /report link carries a filter part the app cannot read. */
export const LINK_BAD = "Link me galti thi, default filter lagaye";

const plain = (v: unknown) => ["string", "number", "boolean"].includes(typeof v);

/** The `p` part of a report link (a JSON object of plain values). Anything else → default filters and the line above. */
export function linkParams(p?: string): Params {
  if (!p) return {};
  try {
    const v: unknown = JSON.parse(p);
    if (v && typeof v === "object" && !Array.isArray(v) && Object.values(v).every(plain)) return v as Params;
  } catch {
    // falls through to the default filters
  }
  setTimeout(() => toast(LINK_BAD), 0); // after this render, never during it
  return {};
}
