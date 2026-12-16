import { CircleCheck } from "@/src/icons";
import { ActivityIndicator, ScrollView, StyleSheet, View } from "react-native";

import type { CheckAnswer } from "@/src/report/types";
import { useLoad } from "@/src/shell";
import { space, useTheme } from "@/src/theme";
import { Problem } from "@/src/ui/Problem";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

/** GET /check (5.1.0): the 50 reports and their दिखाओ views this person may see, each with its own Report check. */
type CheckAll = {
  ok: boolean;
  nothing_to_check?: boolean;
  reports: (CheckAnswer & { report: { id: string; name: string } })[];
};

export function CheckAllSheet({ onClose }: { onClose: () => void }) {
  const { colors, tone } = useTheme();
  const [check, again] = useLoad<CheckAll>("/check");
  const data = check.kind === "ok" ? check.data : null;
  // D-34: none of the 50 is in this person's rights → a calm empty line, never "OK nahi"
  const none = !!data && (data.nothing_to_check === true || !Array.isArray(data.reports));
  return (
    <Sheet title="Check everything" onClose={onClose} testID="check-all-sheet">
      <ScrollView contentContainerStyle={s.body}>
        {check.kind === "loading" ? <ActivityIndicator color={colors.teal} /> : null}
        {check.kind === "line" ? <Problem testID="check-all-error" line={check.line} onAgain={again} /> : null}
        {check.kind === "refused" ? <Problem testID="check-all-error" line={check.line} /> : null}
        {none ? (
          <Txt v="card" color={colors.muted} testID="check-all-none">
            Aapke liye abhi koi report nahi
          </Txt>
        ) : null}
        {data && !none && data.ok ? (
          <View style={s.ok} testID="check-all-ok">
            <CircleCheck size={22} color={tone.green} />
            <Txt v="title" color={tone.green}>
              OK
            </Txt>
          </View>
        ) : null}
        {data && !none
          ? data.reports.map((r, i) => (
              <View key={`${r.report.id}-${i}`} testID={`check-all-report-${r.report.id}`} style={[s.line, { borderTopColor: colors.divider }]}>
                <Txt v="label">{r.report.name}</Txt>
                <Txt v="small" color={r.nothing_to_compare ? colors.muted : r.ok ? tone.green : tone.rose}>
                  {r.nothing_to_compare ? "Milane ko kuch nahi" : r.ok ? "OK" : r.error || (r.checks ?? []).filter((c) => !c.ok).map((c) => c.name).join(" · ") || "OK nahi"}
                </Txt>
              </View>
            ))
          : null}
      </ScrollView>
    </Sheet>
  );
}

const s = StyleSheet.create({
  body: { paddingHorizontal: space.xl, gap: space.sm, paddingBottom: space.md },
  ok: { flexDirection: "row", alignItems: "center", gap: space.sm },
  line: { paddingTop: space.sm, borderTopWidth: StyleSheet.hairlineWidth, gap: 2 },
});
