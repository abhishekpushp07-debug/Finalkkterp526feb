import { StyleSheet, View } from "react-native";

import { rowParts } from "@/src/report/anatomy";
import { pctOf } from "@/src/report/pct";
import type { Column, Row } from "@/src/report/types";
import { useTheme } from "@/src/theme";

export { pctOf };

/** Phase 68: the thin bar for a website percent (rule in pct.ts): drawn capped 0–100, a marker when the value is outside. */
export function PctBar({ value, testID, color }: { value: number; testID: string; color?: string }) {
  const { colors, tone } = useTheme();
  const out = value < 0 ? "under" : value > 100 ? "over" : null;
  return (
    <View testID={testID} style={[s.track, { backgroundColor: colors.divider }]} importantForAccessibility="no-hide-descendants" accessibilityElementsHidden>
      <View style={[s.fill, { width: `${Math.min(100, Math.max(0, value))}%`, backgroundColor: color ?? tone.teal }]} />
      {out ? <View testID={`${testID}-${out}`} style={[s.mark, out === "over" ? s.end : s.start, { backgroundColor: colors.onSurfaceSecondary }]} /> : null}
    </View>
  );
}

/** A table line's bar: only when the card's hero column is a website percent. */
export function RowBar({ row, columns, testID }: { row: Row; columns: Column[]; testID: string }) {
  const hero = rowParts(columns).hero;
  const pct = hero ? pctOf(hero.kind, hero.label, row[hero.key]) : null;
  return pct === null ? null : <PctBar value={pct} testID={testID} />;
}
export { Clamp } from "@/src/report/Clamp";

const s = StyleSheet.create({
  track: { height: 4, borderRadius: 2, marginTop: 6, alignSelf: "stretch" },
  fill: { height: 4, borderRadius: 2 },
  mark: { position: "absolute", top: -3, width: 3, height: 10, borderRadius: 1.5 },
  end: { right: -1 },
  start: { left: -1 },
});
