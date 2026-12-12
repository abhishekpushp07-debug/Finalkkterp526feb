import { CircleCheck } from "lucide-react-native";
import { ActivityIndicator, ScrollView, StyleSheet, View } from "react-native";

import { indian, show } from "@/src/format";
import { useLoad } from "@/src/shell";
import type { CheckAnswer, Value } from "@/src/report/types";
import { space, useTheme } from "@/src/theme";
import { Problem } from "@/src/ui/Problem";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

const num = (v: Value) => (typeof v === "number" ? indian(v, Number.isInteger(v) ? 0 : 2) : show(v, "text"));

export function CheckSheet({ path, onClose }: { path: string; onClose: () => void }) {
  const { colors, tone } = useTheme();
  const [check, again] = useLoad<CheckAnswer>(path);
  return (
    <Sheet title="Report check" onClose={onClose} testID="check-sheet">
      <ScrollView contentContainerStyle={s.body}>
        {check.kind === "loading" ? <ActivityIndicator color={colors.teal} /> : null}
        {check.kind === "line" ? <Problem testID="check-error" line={check.line} onAgain={again} /> : null}
        {check.kind === "refused" ? <Problem testID="check-error" line={check.line} /> : null}
        {check.kind === "ok" && check.data.nothing_to_compare ? (
          <Txt v="card" color={colors.muted} testID="check-nothing">
            Milane ko kuch nahi
          </Txt>
        ) : null}
        {check.kind === "ok" && !check.data.nothing_to_compare && check.data.ok ? (
          <View style={s.ok} testID="check-ok">
            <CircleCheck size={22} color={tone.green} />
            <Txt v="title" color={tone.green}>
              OK
            </Txt>
          </View>
        ) : null}
        {check.kind === "ok" && check.data.error ? <Txt v="small">{check.data.error}</Txt> : null}
        {check.kind === "ok" && !check.data.nothing_to_compare
          ? check.data.checks.map((c, i) => (
              <View key={`${c.name}-${i}`} testID={`check-line-${i}`} style={[s.line, { borderTopColor: colors.divider }]}>
                <Txt v="label" color={c.ok ? colors.onSurface : tone.rose}>
                  {c.name}
                </Txt>
                <Txt v="small" muted>{`${num(c.left)}  ·  ${num(c.right)}`}</Txt>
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
