import { LinearGradient } from "expo-linear-gradient";
import { Moon, Sun } from "@/src/icons";
import { useEffect } from "react";
import { Pressable, StyleSheet, View } from "react-native";
import Animated, { interpolate, useAnimatedStyle, useDerivedValue, useSharedValue, withTiming } from "react-native-reanimated";

import { motion, useTheme } from "@/src/theme";
import { IrisRim } from "@/src/ui/flux/Iris";
import { Pearl } from "@/src/ui/flux/Pearl";
import { useLiquid } from "@/src/ui/glass/Material";

type Props = { on: boolean; onChange: (on: boolean) => void; testID: string; label: string; morph?: boolean };

/**
 * Phase 28 Liquid Switch (pocket 4): a thick clear capsule with the hair-thin iridescent rim (brightest at the knob),
 * a pearl knob that glides with a droplet stretch and one overshoot (M-3 spring). Same props and behaviour as before;
 * `morph` = the Settings theme switch (sun ↔ moon inside the pearl).
 */
export function Toggle({ on, onChange, testID, label, morph }: Props) {
  const { colors, scheme } = useTheme();
  const liquid = useLiquid();
  const dark = scheme === "dark";
  const W = morph ? 84 : 64;
  const H = morph ? 44 : 36;
  const KNOB = morph ? 36 : 30;
  const end = W - KNOB - 4;
  const x = useSharedValue(on ? end : 4);
  const sx = useSharedValue(1);
  const sy = useSharedValue(1);
  const t = useSharedValue(on ? 1 : 0);
  useEffect(() => {
    liquid.go(x, on ? end : 4, sx, sy);
    t.set(liquid.still ? (on ? 1 : 0) : withTiming(on ? 1 : 0, { duration: motion.base }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [on, end, liquid.still, x, sx, sy, t]);
  const hot = useDerivedValue(() => x.value + KNOB / 2);
  const knob = useAnimatedStyle(() => ({ transform: [{ translateX: x.value }, { scaleX: sx.value }, { scaleY: sy.value }] }));
  const halo = useAnimatedStyle(() => ({ transform: [{ translateX: x.value }] }));
  const sun = useAnimatedStyle(() => ({ opacity: 1 - t.value, transform: [{ scale: interpolate(t.value, [0, 1], [1, 0.4]) }, { rotate: `${t.value * 90}deg` }] }));
  const moon = useAnimatedStyle(() => ({ opacity: t.value, transform: [{ scale: interpolate(t.value, [0, 1], [0.4, 1]) }] }));
  const fill = useAnimatedStyle(() => ({ opacity: morph ? 0 : t.value }));
  return (
    <Pressable
      testID={testID}
      accessibilityRole="switch"
      hitSlop={6}
      accessibilityLabel={label}
      accessibilityState={{ checked: on }}
      aria-checked={on}
      onPress={() => onChange(!on)}
      style={[s.track, { width: W, height: H, borderRadius: H / 2, backgroundColor: dark ? "rgba(255,255,255,0.03)" : "rgba(255,255,255,0.38)", boxShadow: colors.glassInset }]}
    >
      <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, fill]}>
        <LinearGradient colors={[colors.tintHome, colors.tintBill]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 0 }} style={[StyleSheet.absoluteFill, { borderRadius: H / 2 }]} />
      </Animated.View>
      <IrisRim width={W} height={H} radius={H / 2} stroke={1.8} hot={hot} hotWidth={KNOB * 1.2} />
      {/* The rim's glow follows the knob. */}
      <Animated.View pointerEvents="none" style={[s.halo, { width: KNOB, height: KNOB, borderRadius: KNOB / 2, top: (H - KNOB) / 2, boxShadow: dark ? "0 0 10px 2px rgba(165,112,240,0.32), 0 0 6px rgba(150,224,255,0.3)" : "0 0 10px 2px rgba(143,92,230,0.3), 0 0 6px rgba(63,179,230,0.25)" }, halo]} />
      <Animated.View style={[s.knob, { width: KNOB, height: KNOB, borderRadius: KNOB / 2, top: (H - KNOB) / 2 }, knob]}>
        <Pearl size={KNOB} />
        {morph ? (
          <View style={StyleSheet.absoluteFill}>
            <Animated.View style={[s.icon, sun]}>
              <Sun size={KNOB * 0.45} color={colors.amberInk} />
            </Animated.View>
            <Animated.View style={[s.icon, moon]}>
              <Moon size={KNOB * 0.42} color="#6D4BB3" />
            </Animated.View>
          </View>
        ) : null}
      </Animated.View>
    </Pressable>
  );
}

const s = StyleSheet.create({
  track: { justifyContent: "center" },
  knob: { position: "absolute", left: 0 },
  halo: { position: "absolute", left: 0 },
  icon: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, alignItems: "center", justifyContent: "center" },
});
