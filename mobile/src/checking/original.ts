import type { Detail } from "@/src/checking/types";
import type { EntryOpen } from "@/src/report/types";

/** 5.6 §2: the "Asli entry" pill's open: only a reverse entry's `original` with a path (absent / null / no path → no pill). */
export const originalOf = (d: Detail): EntryOpen | null =>
  d.original && typeof d.original.path === "string" && d.original.path.startsWith("/entries/") ? d.original : null;
