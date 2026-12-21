import { LinearGradient } from "expo-linear-gradient";
import { StyleSheet, View } from "react-native";
import { type SharedValue, useReducedMotion, withSequence, withSpring, withTiming } from "react-native-reanimated";

import { useTheme } from "@/src/theme";

/** M-3 liquid travel: the one spring every lens settles with. */
export const LIQUID = { damping: 18, stiffness: 220 } as const;

/** Stretch along the path while moving (scaleX up to 1.3, scaleY 0.9), then settle with the one spring. */
export function useLiquid() {
  const still = useReducedMotion();
  return {
    still,
    go: (x: SharedValue<number>, to: number, sx: SharedValue<number>, sy: SharedValue<number>) => {
      if (still) {
        x.set(to);
        return;
      }
      x.set(withSpring(to, LIQUID));
      sx.set(withSequence(withTiming(1.3, { duration: 140 }), withSpring(1, LIQUID)));
      sy.set(withSequence(withTiming(0.9, { duration: 140 }), withSpring(1, LIQUID)));
    },
    squish: (sx: SharedValue<number>, sy: SharedValue<number>, down: boolean) => {
      if (still) return;
      sx.set(withSpring(down ? 1.08 : 1, LIQUID));
      sy.set(withSpring(down ? 0.92 : 1, LIQUID));
    },
  };
}

/** M-1 track: thick glass capsule — translucent fill, hairline rim brighter top-left, soft inner shadow. */
export function Track({ radius, seg }: { radius: number; seg?: boolean }) {
  const { colors, scheme } = useTheme(); // F-79c: a segment track in Light is a cool teal-grey frost (ref 1), so the clear lens reads on pale silk
  return (
    <View pointerEvents="none" style={[StyleSheet.absoluteFill, s.track, { borderRadius: radius, backgroundColor: seg && scheme === "light" ? "rgba(86,128,142,0.3)" : colors.glassTrack, boxShadow: colors.glassInset, borderTopColor: colors.glassRimHi, borderLeftColor: colors.glassRimHi, borderRightColor: colors.glassRimLo, borderBottomColor: colors.glassRimLo }]}>
      <LinearGradient colors={[colors.paneGlow, "transparent"]} locations={[0, 0.5]} start={{ x: 0.2, y: 0 }} end={{ x: 0.5, y: 1 }} style={[StyleSheet.absoluteFill, { borderRadius: radius, opacity: 0.35 }]} />
    </View>
  );
}

/** M-4 pane: translucent fill over silk, hairline rim and inner top glow (absolute-fill inside a card). */
export function Pane({ radius }: { radius: number }) {
  const { colors } = useTheme();
  return (
    <View pointerEvents="none" style={[StyleSheet.absoluteFill, { borderRadius: radius, overflow: "hidden" }]}>
      <LinearGradient colors={[colors.paneGlow, "transparent"]} locations={[0, 0.35]} style={StyleSheet.absoluteFill} />
    </View>
  );
}

const s = StyleSheet.create({
  track: { borderWidth: 1 },
});
