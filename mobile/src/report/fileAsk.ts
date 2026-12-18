import type { FileJob } from "@/src/report/fileRuns";
import type { Params } from "@/src/report/types";
import { query } from "@/src/report/useReport";

export const FORMAT = { excel: "Excel", pdf: "PDF" } as const;

/** The one file address + background job for a report's Excel / PDF (the footer and the title-bar Files sheet, 7b). */
export function fileAsk(id: string, f: keyof typeof FORMAT, params: Params): { path: string; job: FileJob } {
  const ask = query(params);
  const tail = ask ? `?${ask}` : "";
  return { path: `/reports/${id}/files/${f}${tail}`, job: { report: id, fmt: f, tail } };
}
