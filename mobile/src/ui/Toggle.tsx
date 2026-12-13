import { LinearGradient } from "expo-linear-gradient";
import { useEffect } from "react";
import { Pressable, StyleSheet } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSequence, withSpring, withTiming } from "react-native-reanimated";

import { motion, useTheme } from "@/src/theme";
import { Sheen } from "@/src/ui/Sheen";

const W = 56;
const H = 32;
const KNOB = 26;

export function Toggle({ on, onChange, testID, label }: { on: boolean; onChange: (on: boolean) => void; testID: string; label: string }) {
  const { colors } = useTheme();
  const still = useReducedMotion();
  const x = useSharedValue(on ? W - KNOB - 3 : 3);
  const stretch = useSharedValue(1);
  useEffect(() => {
    const to = on ? W - KNOB - 3 : 3;
    x.set(still ? to : withSpring(to, motion.spring));
    if (!still) stretch.set(withSequence(withTiming(1.22, { duration: motion.fast }), withSpring(1, motion.spring)));
  }, [on, still, x, stretch]);
  const knob = useAnimatedStyle(() => ({ transform: [{ translateX: x.value }, { scaleX: stretch.value }] }));
  return (
    <Pressable
      testID={testID}
      accessibilityRole="switch"
      hitSlop={6}
      accessibilityLabel={label}
      accessibilityState={{ checked: on }}
      onPress={() => onChange(!on)}
      style={[s.track, { borderColor: on ? colors.rim : colors.borderStrong, backgroundColor: on ? colors.teal : colors.track, boxShadow: colors.trackShade }]}
    >
      {on ? <LinearGradient colors={[colors.teal, colors.sky]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 0 }} style={[StyleSheet.absoluteFill, s.round]} /> : null}
      <LinearGradient pointerEvents="none" colors={[colors.rimSoft, "transparent"]} end={{ x: 0.5, y: 0.7 }} style={[StyleSheet.absoluteFill, s.round]} />
      <Animated.View style={[s.knob, { backgroundColor: colors.knob, borderColor: colors.bubbleRim, boxShadow: `0 0 12px ${colors.bubbleGlow}, 0 2px 6px rgba(15,39,51,0.18)` }, knob]}>
        <Sheen size={KNOB - 2} />
      </Animated.View>
    </Pressable>
  );
}

const s = StyleSheet.create({
  track: { width: W, height: H, borderRadius: H / 2, borderWidth: 1, justifyContent: "center" },
  round: { borderRadius: H / 2 },
  knob: { position: "absolute", width: KNOB, height: KNOB, borderRadius: KNOB / 2, borderWidth: 1, overflow: "hidden" },
});
