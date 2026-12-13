import { LinearGradient } from "expo-linear-gradient";
import { Plus } from "lucide-react-native";
import { useEffect, useId } from "react";
import { StyleSheet, View } from "react-native";
import Animated, { cancelAnimation, Easing, useAnimatedStyle, useReducedMotion, useSharedValue, withRepeat, withSpring, withTiming } from "react-native-reanimated";
import Svg, { Circle, Defs, Stop, LinearGradient as SvgGradient } from "react-native-svg";

import { motion, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Lens } from "@/src/ui/glass/Lens";

const SIZE = 64;
// Brand-free prism hues, kept the same in Light and Dark (only their opacity changes).
const RAINBOW = ["#FF9AA8", "#FFD59A", "#C9F2A8", "#9FE6E0", "#A9CBFF", "#D9B8FF"];

/** The "+" bubble: lucid frosted body, a very fading rainbow rim that slowly turns (8 s, still with reduce-motion); the plus turns into × while the sheet is open. */
export function PlusBubble({ onPress, open }: { onPress: () => void; open: boolean }) {
  const { colors, scheme } = useTheme();
  const gid = `g${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  const still = useReducedMotion();
  const spin = useSharedValue(0);
  const turn = useSharedValue(open ? 1 : 0);
  useEffect(() => {
    if (still) return;
    spin.set(withRepeat(withTiming(1, { duration: 8000, easing: Easing.linear }), -1, false));
    return () => cancelAnimation(spin);
  }, [still, spin]);
  useEffect(() => {
    turn.set(still ? (open ? 1 : 0) : withSpring(open ? 1 : 0, motion.spring));
  }, [open, still, turn]);
  const rim = useAnimatedStyle(() => ({ transform: [{ rotate: `${spin.value * 360}deg` }] }));
  const mark = useAnimatedStyle(() => ({ transform: [{ rotate: `${turn.value * 45}deg` }] }));
  const dark = scheme === "dark";
  const glass: [string, string] = dark ? ["rgba(255,255,255,0.24)", "rgba(255,255,255,0.07)"] : ["rgba(255,255,255,0.96)", "rgba(255,255,255,0.55)"];
  return (
    <Press
      testID="tab-plus"
      label={open ? "Close" : "Naya"}
      onPress={onPress}
      style={[s.ball, { boxShadow: `0 10px 24px ${dark ? "rgba(0,0,0,0.5)" : "rgba(15,39,51,0.15)"}, 0 2px 6px ${dark ? "rgba(0,0,0,0.35)" : "rgba(15,39,51,0.08)"}, 0 0 18px ${colors.bubbleGlow}` }]}
    >
      <LinearGradient colors={glass} start={{ x: 0.2, y: 0 }} end={{ x: 0.8, y: 1 }} style={[StyleSheet.absoluteFill, s.round]} />
      <LinearGradient colors={[colors.bubbleSheenA, "transparent", colors.bubbleSheenB]} start={{ x: 0, y: 1 }} end={{ x: 1, y: 0 }} style={[StyleSheet.absoluteFill, s.round]} />
      <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, rim]}>
        <Svg width={SIZE} height={SIZE}>
          <Defs>
            <SvgGradient id={gid} x1="0" y1="0" x2="1" y2="1">
              {RAINBOW.map((c, i) => (
                <Stop key={c} offset={i / (RAINBOW.length - 1)} stopColor={c} stopOpacity={dark ? 0.5 : 0.6} />
              ))}
            </SvgGradient>
          </Defs>
          <Circle cx={SIZE / 2} cy={SIZE / 2} r={SIZE / 2 - 1.25} stroke={`url(#${gid})`} strokeWidth={1.8} fill="none" />
        </Svg>
      </Animated.View>
      <Lens width={SIZE} height={SIZE} />
      <View style={s.center}>
        <Animated.View style={mark}>
          <Plus size={27} color={colors.onSurface} strokeWidth={2.2} />
        </Animated.View>
      </View>
    </Press>
  );
}

const s = StyleSheet.create({
  ball: { width: SIZE, height: SIZE, borderRadius: SIZE / 2 },
  round: { borderRadius: SIZE / 2 },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
});
