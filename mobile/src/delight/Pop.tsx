import { useFocusEffect } from "expo-router";
import { type ReactNode, useCallback, useEffect, useSyncExternalStore } from "react";
import { StyleSheet } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSequence, withSpring, withTiming } from "react-native-reanimated";

import { tick } from "@/src/delight/haptic";
import { ease } from "@/src/motion";
import { useTheme } from "@/src/theme";

/** Phase 81 REQ-1283: the last pin the website accepted (`PUT /pins` answered); a Home bubble for it lands once. */
let last: { id: string; at: number } | null = null;
const landed = new Set<number>();
const subs = new Set<() => void>();
const sub = (fn: () => void) => (subs.add(fn), () => void subs.delete(fn));

export function pinnedNow(id: string) {
  last = { id, at: Date.now() };
  subs.forEach((fn) => fn());
}

/** On the report's pin button (Home is not on screen there): a glass bubble pops in place — ring out + the button springs. */
export function Pop({ id }: { id: string }) {
  const { colors } = useTheme();
  const still = useReducedMotion();
  const ev = useSyncExternalStore(sub, () => last, () => last);
  const t = useSharedValue(1);
  const at = ev && ev.id === id ? ev.at : 0;
  useEffect(() => {
    if (!at) return;
    tick();
    if (!still) t.set(withSequence(withTiming(0, { duration: 0 }), withTiming(1, { duration: 560, easing: ease })));
  }, [at, still, t]);
  const look = useAnimatedStyle(() => ({ opacity: t.value >= 1 ? 0 : 0.9 * (1 - t.value), transform: [{ scale: 1 + 0.9 * t.value }] }));
  return <Animated.View pointerEvents="none" testID="report-pin-pop" style={[s.ring, { borderColor: colors.teal, backgroundColor: colors.tileTeal }, look]} />;
}

/** On Home: the bubble of the report just pinned springs into the row the first time Home is in view after the pin. */
export function Landing({ id, children }: { id: string; children: ReactNode }) {
  const still = useReducedMotion();
  const k = useSharedValue(1);
  useFocusEffect(
    useCallback(() => {
      if (!last || last.id !== id || landed.has(last.at) || Date.now() - last.at > 120000) return;
      landed.add(last.at);
      if (!still) k.set(withSequence(withTiming(0.2, { duration: 0 }), withSpring(1, { damping: 11, stiffness: 170 })));
    }, [id, still, k]),
  );
  const look = useAnimatedStyle(() => ({ opacity: Math.min(1, k.value * 1.5), transform: [{ scale: k.value }] }));
  return <Animated.View style={look}>{children}</Animated.View>;
}

const s = StyleSheet.create({ ring: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, borderRadius: 999, borderWidth: 2, opacity: 0 } });
