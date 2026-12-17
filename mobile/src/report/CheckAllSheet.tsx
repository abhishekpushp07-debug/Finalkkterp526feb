import { CircleCheck, RotateCcw } from "@/src/icons";
import { ActivityIndicator, ScrollView, StyleSheet, View } from "react-native";

import { LiquidProgress } from "@/src/books/LiquidProgress";
import { indian } from "@/src/format";
import { startCheck, useJob } from "@/src/report/jobs";
import type { CheckAnswer } from "@/src/report/types";
import { radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

/** The Check everything answer (the old GET /check shape; 5.4: a job's `result`): every report this person may see, each with its Report check. */
type CheckAll = {
  ok: boolean;
  nothing_to_check?: boolean;
  reports: (CheckAnswer & { report: { id: string; name: string } })[];
};

/** D-47 (5.4 §1): Check everything runs as a background job: start, poll every 3 s (paused in the background), progress, the result as before. */
export function CheckAllSheet({ onClose }: { onClose: () => void }) {
  const { colors } = useTheme();
  const [job, again] = useJob<CheckAll>(startCheck<CheckAll>);
  return (
    <Sheet title="Check everything" onClose={onClose} testID="check-all-sheet">
      <ScrollView contentContainerStyle={s.body}>
        {job.kind === "starting" ? <ActivityIndicator color={colors.teal} testID="check-all-starting" /> : null}
        {job.kind === "waiting" ? <Progress done={job.done} total={job.total} /> : null}
        {job.kind === "failed" ? <Problem testID="check-all-failed" line={job.line} onAgain={again} /> : null}
        {job.kind === "line" ? <Problem testID="check-all-error" line={job.line} onAgain={again} /> : null}
        {job.kind === "gone" ? <StartAgain onPress={again} /> : null}
        {job.kind === "done" && job.job.result ? <CheckAllResult data={job.job.result} /> : null}
      </ScrollView>
    </Sheet>
  );
}

function Progress({ done, total }: { done: number; total: number }) {
  return (
    <View style={s.progress} testID="check-all-progress">
      <LiquidProgress testID="check-all-bar" done={false} part={total > 0 ? done / total : null} />
      <Txt v="small" muted testID="check-all-count">
        {total > 0 ? `${indian(done)} / ${indian(total)}` : "Shuru ho raha hai…"}
      </Txt>
    </View>
  );
}

/** 404 on the job: it was replaced by a newer start (or is gone): offer a fresh start. */
function StartAgain({ onPress }: { onPress: () => void }) {
  const { colors } = useTheme();
  return (
    <Press testID="check-all-restart" onPress={onPress} style={[s.again, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
      <RotateCcw size={15} color={colors.onSurface} />
      <Txt v="label">Dobara shuru karo</Txt>
    </Press>
  );
}

/** The result drawn exactly as the old GET /check sheet drew it. */
export function CheckAllResult({ data }: { data: CheckAll }) {
  const { colors, tone } = useTheme();
  // D-34: none of the reports is in this person's rights → a calm empty line, never "OK nahi"
  const none = data.nothing_to_check === true || !Array.isArray(data.reports);
  return (
    <>
        {none ? (
          <Txt v="card" color={colors.muted} testID="check-all-none">
            Aapke liye abhi koi report nahi
          </Txt>
        ) : null}
        {!none && data.ok ? (
          <View style={s.ok} testID="check-all-ok">
            <CircleCheck size={22} color={tone.green} />
            <Txt v="title" color={tone.green}>
              OK
            </Txt>
          </View>
        ) : null}
        {!none
          ? data.reports.map((r, i) => (
              <View key={`${r.report.id}-${i}`} testID={`check-all-report-${r.report.id}`} style={[s.line, { borderTopColor: colors.divider }]}>
                <Txt v="label">{r.report.name}</Txt>
                <Txt v="small" color={r.nothing_to_compare ? colors.muted : r.ok ? tone.green : tone.rose}>
                  {r.nothing_to_compare ? "Milane ko kuch nahi" : r.ok ? "OK" : r.error || (r.checks ?? []).filter((c) => !c.ok).map((c) => c.name).join(" · ") || "OK nahi"}
                </Txt>
              </View>
            ))
          : null}
    </>
  );
}

const s = StyleSheet.create({
  progress: { gap: space.sm },
  again: { height: 44, paddingHorizontal: space.xl, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: space.sm, alignSelf: "flex-start" },
  body: { paddingHorizontal: space.xl, gap: space.sm, paddingBottom: space.md },
  ok: { flexDirection: "row", alignItems: "center", gap: space.sm },
  line: { paddingTop: space.sm, borderTopWidth: StyleSheet.hairlineWidth, gap: 2 },
});
