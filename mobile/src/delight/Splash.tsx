import { StyleSheet, View } from "react-native";
import Animated, { type SharedValue, useAnimatedReaction, useAnimatedStyle, useSharedValue, withSequence, withTiming } from "react-native-reanimated";

import { ease } from "@/src/motion";
import { useTheme } from "@/src/theme";

const DROP = 22;
const BITS = [-1, -0.4, 0.4, 1];

/**
 * Phase 81 REQ-1282: the pull droplet splashes when the finger lets go — the first falling frame after a pull of ≥ 10
 * sag: one ring + four tiny drops, 460 ms, then nothing until the string is back at rest. Reduce-motion: no splash.
 */
export function Splash({ sag, x, still }: { sag: SharedValue<number>; x: number; still: boolean }) {
  const { colors } = useTheme();
  const t = useSharedValue(1);
  const peak = useSharedValue(0);
  const at = useSharedValue(0);
  useAnimatedReaction(
    () => sag.value,
    (v, was) => {
      if (v <= 0.5) return peak.set(0);
      if (was === null) return;
      if (peak.value >= 0 && v >= was) return peak.set(Math.max(peak.value, v));
      if (peak.value >= 10 && v < was - 0.3) {
        peak.set(-1);
        at.set(was);
        if (!still) t.set(withSequence(withTiming(0, { duration: 0 }), withTiming(1, { duration: 460, easing: ease })));
      }
    },
  );
  const ring = useAnimatedStyle(() => ({ opacity: t.value >= 1 ? 0 : 0.85 * (1 - t.value), transform: [{ translateY: at.value - DROP + 7 }, { scale: 1 + 1.6 * t.value }] }));
  return (
    <View pointerEvents="none" style={[s.box, { left: x - DROP / 2 }]} testID="pull-splash">
      <Animated.View style={[s.ring, { borderColor: colors.teal }, ring]} />
      {BITS.map((k) => (
        <Bit key={k} k={k} t={t} at={at} tint={colors.sky} />
      ))}
    </View>
  );
}

function Bit({ k, t, at, tint }: { k: number; t: SharedValue<number>; at: SharedValue<number>; tint: string }) {
  const look = useAnimatedStyle(() => ({
    opacity: t.value >= 1 ? 0 : 1 - t.value,
    transform: [{ translateX: k * 26 * t.value }, { translateY: at.value - DROP + 14 - 20 * t.value + 26 * t.value * t.value * Math.abs(k) }],
  }));
  return <Animated.View style={[s.bit, { backgroundColor: tint }, look]} />;
}

const s = StyleSheet.create({
  box: { position: "absolute", top: 0, width: DROP, height: DROP, alignItems: "center" },
  ring: { position: "absolute", top: 0, width: DROP, height: DROP, borderRadius: DROP / 2, borderWidth: 1.5, opacity: 0 },
  bit: { position: "absolute", top: 0, left: DROP / 2 - 3, width: 6, height: 6, borderRadius: 3, opacity: 0, boxShadow: "inset 0 1px 1px rgba(255,255,255,0.9)" },
});
