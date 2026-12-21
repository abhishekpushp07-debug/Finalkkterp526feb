import { useEffect, useRef } from "react";
import { StyleSheet } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSequence, withTiming } from "react-native-reanimated";

import { cheer } from "@/src/delight/haptic";
import { ease } from "@/src/motion";
import { useTheme } from "@/src/theme";

/**
 * Phase 81 REQ-1284: the file chip's "ready" moment — when its run ends without a line (the file is made), one teal ripple
 * leaves the chip (700 ms) and a light haptic. A refusal / error line: nothing. Reduce-motion: the haptic only.
 */
export function Ripple({ busy, line, testID }: { busy: boolean; line: string | null | undefined; testID: string }) {
  const { colors } = useTheme();
  const still = useReducedMotion();
  const t = useSharedValue(1);
  const was = useRef(busy);
  useEffect(() => {
    if (was.current && !busy && !line) {
      cheer();
      if (!still) t.set(withSequence(withTiming(0, { duration: 0 }), withTiming(1, { duration: 700, easing: ease })));
    }
    was.current = busy;
  }, [busy, line, still, t]);
  const look = useAnimatedStyle(() => ({ opacity: t.value >= 1 ? 0 : 0.9 * (1 - t.value), transform: [{ scaleX: 1 + 0.18 * t.value }, { scaleY: 1 + 0.5 * t.value }] }));
  return <Animated.View pointerEvents="none" testID={`${testID}-ripple`} style={[s.ring, { borderColor: colors.teal, backgroundColor: colors.tileTeal }, look]} />;
}

const s = StyleSheet.create({ ring: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, borderRadius: 999, borderWidth: 2, opacity: 0 } });
