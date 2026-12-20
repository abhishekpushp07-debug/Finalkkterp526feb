import { useMemo } from "react";
import { StyleSheet } from "react-native";

import { useListed } from "@/src/report/drill";
import { openCount } from "@/src/report/route";
import type { ReportAnswer } from "@/src/report/types";
import { Txt } from "@/src/ui/Txt";

/** Phase 66 REQ-988: "N cards open aage" under the report name when at least one card has a website open. */
export function OpenCount({ answer }: { answer: ReportAnswer }) {
  const listed = useListed();
  const n = useMemo(() => openCount(answer, listed), [answer, listed]);
  if (!n) return null;
  return (
    <Txt v="caption" muted testID="report-open-count" style={s.line}>
      {`${n} ${n === 1 ? "card" : "cards"} open aage`}
    </Txt>
  );
}

// Phase 70: left with the other header lines when it stands alone (no ⓘ row), centred on the ⓘ row's 32 when it shares it
const s = StyleSheet.create({ line: { lineHeight: 32 } });
