import { deIso } from "@/src/format";
import { answerTime } from "@/src/report/shape";
import type { ReportAnswer } from "@/src/report/types";
import { Txt } from "@/src/ui/Txt";

/** "2026-12-20T14:05:09+05:30" → "20 Dec 2026, 2:05 PM": the website's own wall-clock time (IST as sent), no conversion. */
export function asOfText(t: string): string {
  const m = /^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})/.exec(t);
  if (!m) return deIso(t);
  const h = Number(m[2]);
  return `${deIso(m[1]).replace(/^0/, "")}, ${h % 12 || 12}:${m[3]} ${h < 12 ? "AM" : "PM"}`;
}

/** Phase 78 REQ-1220 (was the phase-69 footer line): "Abhi ka · <time>" once, quietly, at the end of the header area; none sent → nothing. */
export function AsOf({ answer }: { answer: ReportAnswer | null }) {
  const t = answer ? answerTime(answer) : null;
  return t ? (
    <Txt v="caption" muted testID="report-as-of">
      {`Abhi ka · ${asOfText(t)}`}
    </Txt>
  ) : null;
}
