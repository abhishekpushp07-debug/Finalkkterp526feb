import { useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withTiming } from "react-native-reanimated";

import { BRAND } from "@/src/brand";
import { useSession } from "@/src/door";
import { ease } from "@/src/motion";

/** The session the glow last played for (a fresh sign-in through Darshan = a new token). */
let glowedFor = "";

/**
 * Phase 81 REQ-1286: opened through Darshan → a warm diya glow fades into Home (850 ms, ≤ 900), once per open; it never
 * takes a tap. A brand without Darshan, or reduce-motion: nothing (Home is drawn at once).
 */
export function DiyaGlow() {
  const session = useSession();
  const still = useReducedMotion();
  const [play, setPlay] = useState(() => BRAND.darshan && !still && !!session && session.token !== glowedFor);
  const t = useSharedValue(0);
  useEffect(() => {
    if (!play || !session) return;
    glowedFor = session.token;
    t.set(withTiming(1, { duration: 850, easing: ease }));
    const k = setTimeout(() => setPlay(false), 880);
    return () => clearTimeout(k);
  }, [play, session, t]);
  const veil = useAnimatedStyle(() => ({ opacity: 1 - t.value }));
  const glow = useAnimatedStyle(() => ({ opacity: 1 - t.value * t.value, transform: [{ scale: 0.8 + 1.6 * t.value }] }));
  if (!play) return null;
  return (
    <View pointerEvents="none" style={s.wrap} testID="diya-glow">
      <Animated.View style={[StyleSheet.absoluteFill, s.veil, veil]} />
      <View style={s.center}>
        <Animated.View style={[s.flame, glow]} />
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, zIndex: 60 },
  veil: { backgroundColor: "#1A1005" },
  center: { position: "absolute", left: 0, right: 0, top: "38%", alignItems: "center" },
  // the diya's light: one warm core with a wide soft halo (a shadow, no blur filter, no gradient image)
  flame: { width: 56, height: 56, borderRadius: 28, backgroundColor: "#FFE2A0", boxShadow: "0 0 70px 46px rgba(245,167,66,0.6), 0 0 160px 90px rgba(217,150,42,0.28)" },
});
