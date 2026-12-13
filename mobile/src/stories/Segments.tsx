import { LinearGradient } from "expo-linear-gradient";
import { StyleSheet, View } from "react-native";

import { useTheme } from "@/src/theme";

/** Thin glossy progress segments, one per visible module; the current one is filled (REQ-145). */
export function Segments({ count, at }: { count: number; at: number }) {
  const { colors } = useTheme();
  return (
    <View style={s.row} testID="story-segments" accessibilityLabel={`${at + 1} of ${count}`}>
      {Array.from({ length: count }, (_, i) => (
        <View
          key={i}
          testID={`story-segment-${i}${i === at ? "-on" : ""}`}
          style={[s.seg, { backgroundColor: colors.ringTrack }, i === at && { boxShadow: `0 0 8px ${colors.ringA}, 0 0 3px ${colors.ringB}` }]}
        >
          {i === at ? (
            <>
              <LinearGradient colors={[colors.ringA, colors.ringB]} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={StyleSheet.absoluteFill} />
              <View style={[s.sheen, { backgroundColor: colors.rimSoft }]} />
            </>
          ) : null}
        </View>
      ))}
    </View>
  );
}

const s = StyleSheet.create({
  row: { flexDirection: "row", gap: 4, height: 4 },
  seg: { flex: 1, height: 4, borderRadius: 2, overflow: "hidden" },
  sheen: { position: "absolute", left: 0, right: 0, top: 0, height: 1.5 },
});
