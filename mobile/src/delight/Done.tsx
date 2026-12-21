import { useEffect } from "react";
import { StyleSheet, View } from "react-native";
import Animated, { Easing, useAnimatedStyle, useReducedMotion, useSharedValue, withSequence, withTiming } from "react-native-reanimated";
import { scheduleOnRN } from "react-native-worklets";

import { cheer } from "@/src/delight/haptic";
import { Check } from "@/src/icons";
import { useTheme } from "@/src/theme";

const RISE = 420;
const HOLD = 260;

/**
 * Phase 86 REQ-1383: a confirmed decision — a teal liquid drop swells behind a tick (≈ 0.7 s) with a success haptic,
 * then `onEnd` runs the existing flow (toast, list re-read, next entry). Reduce motion: the haptic and `onEnd` at once.
 */
export function DoneDrop({ onEnd }: { onEnd: () => void }) {
  const { colors } = useTheme();
  const still = useReducedMotion();
  const grow = useSharedValue(0);
  useEffect(() => {
    cheer();
    if (still) return onEnd();
    grow.set(withSequence(withTiming(1, { duration: RISE, easing: Easing.out(Easing.back(1.6)) }), withTiming(1, { duration: HOLD }, (ok) => ok && scheduleOnRN(onEnd))));
  }, [still, grow, onEnd]);
  const drop = useAnimatedStyle(() => ({ transform: [{ scale: 0.2 + 0.8 * grow.value }], opacity: Math.min(1, grow.value * 1.6) }));
  if (still) return null;
  return (
    <View testID="decision-done" pointerEvents="auto" style={[StyleSheet.absoluteFill, s.center, { backgroundColor: colors.scrim }]}>
      <Animated.View style={[s.drop, { backgroundColor: colors.ringA, borderColor: colors.rim, boxShadow: `0 0 28px ${colors.bubbleGlow}, 0 12px 30px ${colors.bubbleSheenB}, inset 0 2px 6px rgba(255,255,255,0.7)` }, drop]}>
        <Check size={44} color={colors.ink} strokeWidth={3} />
      </Animated.View>
    </View>
  );
}

const s = StyleSheet.create({
  center: { alignItems: "center", justifyContent: "center" },
  drop: { width: 112, height: 112, borderRadius: 56, borderWidth: 2, alignItems: "center", justifyContent: "center" },
});
