import { useRouter } from "expo-router";
import { useCallback, useEffect } from "react";
import { ScrollView, StyleSheet } from "react-native";

import { type MastersAnswer, ordered } from "@/src/masters/data";
import { useLoad } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import type { Target } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

// After a save from the "+" sheet the sheet opens again (REQ-194).
let reopen: (() => void) | null = null;
export const askPlus = () => reopen?.();
export function usePlusAsk(open: () => void) {
  useEffect(() => {
    reopen = open;
    return () => {
      reopen = null;
    };
  }, [open]);
}

export function PlusSheet({ target, onClose }: { target: Target; onClose: () => void }) {
  const { colors } = useTheme();
  const router = useRouter();
  const [masters, again] = useLoad<MastersAnswer>("/masters");
  const close = useCallback(() => onClose(), [onClose]);
  return (
    <Sheet title="Naya jodo" onClose={close} target={target} testID="plus-sheet">
      <ScrollView contentContainerStyle={s.list}>
        {masters.kind === "loading" ? <Txt muted>…</Txt> : null}
        {masters.kind === "line" ? <Problem testID="plus-sheet-error" line={masters.line} onAgain={again} /> : null}
        {masters.kind === "refused" ? <Problem testID="plus-sheet-error" line={masters.line} /> : null}
        {masters.kind === "ok" && !masters.data.masters.some((m) => m.can.add) ? (
          <Txt muted testID="plus-sheet-none">
            Aapke right me naya jodna nahi hai
          </Txt>
        ) : null}
        {masters.kind === "ok"
          ? ordered(masters.data)
              .filter((m) => m.can.add)
              .map((m) => (
                <Press
                  key={m.key}
                  testID={`plus-master-${m.key}`}
                  onPress={() => {
                    close();
                    router.push(`/master/${m.key}/form?plus=1`);
                  }}
                  style={[s.cell, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim, boxShadow: `0 0 10px ${colors.bubbleGlow}` }]}
                >
                  <Txt v="label" lines={2} style={s.center}>
                    {m.name}
                  </Txt>
                </Press>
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
