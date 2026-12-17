import { LinearGradient } from "expo-linear-gradient";
import { useEffect } from "react";
import { StyleSheet, View } from "react-native";
import Animated, { Easing, useAnimatedStyle, useReducedMotion, useSharedValue, withRepeat, withTiming } from "react-native-reanimated";

import { radius, useTheme } from "@/src/theme";

const H = 14;

/** A liquid fill bar: the job gives no percentage, so the fill eases towards the end while the job runs and fills up when it is done.
 * `part` (5.4 jobs: done / total): the fill follows the website's own count instead. */
export function LiquidProgress({ done, testID, part }: { done: boolean; testID: string; part?: number | null }) {
  const { colors } = useTheme();
  const still = useReducedMotion();
  const fill = useSharedValue(0.08);
  const wave = useSharedValue(0);
  const counted = typeof part === "number" && Number.isFinite(part);
  useEffect(() => {
    if (counted && !done) fill.set(withTiming(Math.max(0.08, Math.min(1, part as number)), { duration: 600, easing: Easing.out(Easing.cubic) }));
    else fill.set(withTiming(done ? 1 : 0.9, { duration: done ? 300 : 24000, easing: Easing.out(Easing.cubic) }));
  }, [done, fill, counted, part]);
  useEffect(() => {
    if (!still) wave.set(withRepeat(withTiming(1, { duration: 1600, easing: Easing.inOut(Easing.sin) }), -1, true));
  }, [still, wave]);
  const bar = useAnimatedStyle(() => ({ width: `${fill.value * 100}%` }));
  const sheen = useAnimatedStyle(() => ({ opacity: 0.35 + wave.value * 0.45, transform: [{ translateX: (wave.value - 0.5) * 24 }] }));
  return (
    <View testID={testID} accessibilityRole="progressbar" accessibilityValue={counted ? { min: 0, max: 100, now: Math.round((part ?? 0) * 100) } : undefined} style={[s.track, { backgroundColor: colors.ringTrack, borderColor: colors.rim }]}>
      <Animated.View style={[s.fill, { boxShadow: `0 0 14px ${colors.bubbleGlow}` }, bar]}>
        <LinearGradient colors={[colors.ringA, colors.ringB]} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={StyleSheet.absoluteFill} />
        <Animated.View style={[s.sheen, { backgroundColor: colors.rimSoft }, sheen]} />
      </Animated.View>
    </View>
  );
}

const s = StyleSheet.create({
  track: { height: H, borderRadius: radius.pill, borderWidth: 1, overflow: "hidden", padding: 2 },
  fill: { height: H - 6, borderRadius: radius.pill, overflow: "hidden" },
  sheen: { position: "absolute", left: 4, right: 4, top: 1, height: 3, borderRadius: 2 },
});
