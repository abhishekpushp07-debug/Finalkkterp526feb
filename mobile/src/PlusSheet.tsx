import { useCallback } from "react";
import { ScrollView, StyleSheet, View } from "react-native";

import type { Masters } from "@/src/pipeline";
import { useLoad } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import type { Target } from "@/src/ui/Glass";
import { Problem } from "@/src/ui/Problem";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

export function PlusSheet({ target, onClose }: { target: Target; onClose: () => void }) {
  const { colors } = useTheme();
  const [masters, again] = useLoad<Masters>("/masters");
  const close = useCallback(() => onClose(), [onClose]);
  return (
    <Sheet title="Naya jodo" onClose={close} target={target} testID="plus-sheet">
      <ScrollView contentContainerStyle={s.list}>
        {masters.kind === "loading" ? <Txt muted>…</Txt> : null}
        {masters.kind === "line" ? <Problem testID="plus-sheet-error" line={masters.line} onAgain={again} /> : null}
        {masters.kind === "refused" ? <Problem testID="plus-sheet-error" line={masters.line} /> : null}
        {masters.kind === "ok"
          ? masters.data.masters
              .filter((m) => m.can.add)
              .map((m) => (
                <View key={m.key} testID={`plus-master-${m.key}`} style={[s.cell, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim, boxShadow: `0 0 10px ${colors.bubbleGlow}` }]}>
                  <Txt v="label" lines={2} style={s.center}>
                    {m.name}
                  </Txt>
                </View>
              ))
          : null}
      </ScrollView>
    </Sheet>
  );
}

const s = StyleSheet.create({
  list: { paddingHorizontal: space.xl, paddingBottom: space.sm, flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between", rowGap: space.sm },
  cell: { width: "48.5%", minHeight: 52, paddingHorizontal: space.md, borderRadius: radius.md, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  center: { textAlign: "center" },
});
