import { useRouter } from "expo-router";
import { useCallback, useEffect } from "react";
import { ScrollView, StyleSheet } from "react-native";

import { EntryRows } from "@/src/create/EntryRows";
import { type MastersAnswer, ordered } from "@/src/masters/data";
import { masterLook } from "@/src/masters/look";
import { useLoad } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import type { Target } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Empty } from "@/src/ui/Empty";
import { Problem } from "@/src/ui/Problem";
import { Sheet } from "@/src/ui/Sheet";
import { Bone } from "@/src/ui/Shimmer";
import { ToneBubble } from "@/src/ui/ToneBubble";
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

/** Rises from the "+" bubble (the bar stays visible under it; the bubble shows × while open, REQ-209). */
export function PlusSheet({ target, onClose, lift, shut }: { target: Target; onClose: () => void; lift: number; shut: boolean }) {
  const { colors } = useTheme();
  const router = useRouter();
  const [masters, again] = useLoad<MastersAnswer>("/masters");
  const close = useCallback(() => onClose(), [onClose]);
  return (
    <Sheet title="Naya jodo" onClose={close} target={target} testID="plus-sheet" rise lift={lift} shut={shut}>
      <ScrollView contentContainerStyle={s.list}>
        <EntryRows close={close} />
        {masters.kind === "loading" ? [0, 1, 2, 3].map((i) => <Bone key={i} style={s.bone} />) : null}
        {masters.kind === "line" ? <Problem testID="plus-sheet-error" line={masters.line} onAgain={again} /> : null}
        {masters.kind === "refused" ? <Problem testID="plus-sheet-error" line={masters.line} /> : null}
        {masters.kind === "ok" && !masters.data.masters.some((m) => m.can.add) ? (
          <Empty testID="plus-sheet-none" line="Aapke right me naya jodna nahi hai" style={s.whole} />
        ) : null}
        {masters.kind === "ok"
          ? ordered(masters.data)
              .filter((m) => m.can.add)
              .map((m) => {
                const look = masterLook(m.key);
                return (
                <Press
                  key={m.key}
                  testID={`plus-master-${m.key}`}
                  onPress={() => {
                    close();
                    router.push(`/master/${m.key}/form?plus=1`);
                  }}
                  glow={radius.md}
                  style={[s.cell, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim, boxShadow: `0 0 10px ${colors.bubbleGlow}` }]}
                >
                  <ToneBubble icon={look.Icon} tone={look.tone} size={30} shadow={false} />
                  <Txt v="label" lines={3} style={s.grow}>
                    {m.name}
                  </Txt>
                </Press>
                );
              })
          : null}
      </ScrollView>
    </Sheet>
  );
}

const s = StyleSheet.create({
  list: { paddingHorizontal: space.lg, paddingBottom: space.sm, flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between", rowGap: space.sm },
  cell: { width: "48.5%", minHeight: 52, paddingHorizontal: space.sm + 2, borderRadius: radius.md, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  whole: { width: "100%" },
  bone: { width: "48.5%", height: 52 },
});
