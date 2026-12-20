import { StyleSheet, View } from "react-native";

import { PctBar } from "@/src/report/Bar";
import { pctOf } from "@/src/report/pct";
import type { Tile } from "@/src/report/types";
import { LiquidOrb } from "@/src/ui/LiquidOrb";

/**
 * A tile's bar (its own website percent only, Phase 68) + Phase 79 REQ-1245 a small glass orb whose liquid stands at that
 * level (ref 2), beside the bar under the unchanged number. Drawn capped 0–100; a negative figure gets rose liquid (empty).
 */
export function TileBar({ tile, testID, color }: { tile: Tile; testID: string; color?: string }) {
  const pct = pctOf(tile.kind, tile.label, tile.value);
  if (pct === null) return null;
  return (
    <View style={s.row}>
      <View style={s.grow}>
        <PctBar value={pct} testID={testID} color={color} />
      </View>
      <LiquidOrb tone={pct < 0 ? "rose" : "teal"} level={pct / 100} size={42} wave testID={`orb-${testID}`} />
    </View>
  );
}

const s = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", gap: 10, marginTop: 2 },
  grow: { flex: 1 },
});
