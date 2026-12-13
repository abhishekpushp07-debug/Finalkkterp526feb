import { LinearGradient } from "expo-linear-gradient";
import { Moon, Sun } from "lucide-react-native";
import { useEffect } from "react";
import { Pressable, StyleSheet } from "react-native";
import Animated, { interpolate, useAnimatedStyle, useSharedValue, withTiming } from "react-native-reanimated";

import { useTheme } from "@/src/theme";
import { Lens } from "@/src/ui/glass/Lens";
import { Track, useLiquid } from "@/src/ui/glass/Material";

type Props = { on: boolean; onChange: (on: boolean) => void; testID: string; label: string; morph?: boolean };

/** M-1 track + M-2 lens knob with M-3 liquid travel; `morph` = the Settings theme switch (sun ↔ moon inside the lens). */
export function Toggle({ on, onChange, testID, label, morph }: Props) {
  const { colors } = useTheme();
  const liquid = useLiquid();
  const W = morph ? 84 : 56;
  const H = morph ? 44 : 32;
  const KNOB = morph ? 36 : 26;
  const end = W - KNOB - 4;
  const x = useSharedValue(on ? end : 4);
  const sx = useSharedValue(1);
  const sy = useSharedValue(1);
  const t = useSharedValue(on ? 1 : 0);
  useEffect(() => {
    liquid.go(x, on ? end : 4, sx, sy);
    t.set(liquid.still ? (on ? 1 : 0) : withTiming(on ? 1 : 0, { duration: 180 }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [on, end, liquid.still, x, sx, sy, t]);
  const knob = useAnimatedStyle(() => ({ transform: [{ translateX: x.value }, { scaleX: sx.value }, { scaleY: sy.value }] }));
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
      onPress={() => onChange(!on)}
      style={[s.track, { width: W, height: H, borderRadius: H / 2 }]}
    >
      <Track radius={H / 2} />
      <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, fill]}>
        <LinearGradient colors={[colors.tintHome, colors.tintBill]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 0 }} style={[StyleSheet.absoluteFill, { borderRadius: H / 2 }]} />
      </Animated.View>
      <Animated.View style={[s.knob, { width: KNOB, height: KNOB, borderRadius: KNOB / 2, top: (H - KNOB) / 2, boxShadow: colors.lensShadow }, knob]}>
        <Lens width={KNOB} height={KNOB} selected={on} />
        {morph ? (
          <>
            <Animated.View style={[s.icon, sun]}>
              <Sun size={KNOB * 0.45} color={colors.amberInk} />
            </Animated.View>
            <Animated.View style={[s.icon, moon]}>
              <Moon size={KNOB * 0.42} color={colors.lensSpec} />
            </Animated.View>
          </>
        ) : null}
      </Animated.View>
    </Pressable>
  );
}

const s = StyleSheet.create({
  track: { justifyContent: "center" },
  knob: { position: "absolute", left: 0 },
  icon: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, alignItems: "center", justifyContent: "center" },
});
