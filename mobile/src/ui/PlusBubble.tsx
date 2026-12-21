import { Plus } from "@/src/icons";
import { useEffect, useId } from "react";
import { StyleSheet, View } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSpring } from "react-native-reanimated";
import Svg, { Circle, Defs, RadialGradient, Stop } from "react-native-svg";

import { tick } from "@/src/delight/haptic";
import { motion, useTheme } from "@/src/theme";
import { IrisRim, svgId } from "@/src/ui/flux/Iris";
import { Lens } from "@/src/ui/glass/Lens";
import { LIQUID } from "@/src/ui/glass/Material";
import { Press } from "@/src/ui/Press";

const SIZE = 64;

/** Pocket 7: the "+" = a big pearl-clear lens with the full iridescent rim and a liquid squish on press; the plus turns into × while the sheet is open. */
export function PlusBubble({ onPress, open }: { onPress: () => void; open: boolean }) {
  const { colors, scheme } = useTheme();
  const id = svgId(useId());
  const still = useReducedMotion();
  const turn = useSharedValue(open ? 1 : 0);
  const [sx, sy] = [useSharedValue(1), useSharedValue(1)];
  useEffect(() => {
    turn.set(still ? (open ? 1 : 0) : withSpring(open ? 1 : 0, motion.spring));
  }, [open, still, turn]);
  const squish = (down: boolean) => {
    if (still) return;
    sx.set(withSpring(down ? 1.1 : 1, LIQUID));
    sy.set(withSpring(down ? 0.9 : 1, LIQUID));
  };
  const body = useAnimatedStyle(() => ({ transform: [{ scaleX: sx.value }, { scaleY: sy.value }] }));
  const mark = useAnimatedStyle(() => ({ transform: [{ rotate: `${turn.value * 45}deg` }] }));
  const dark = scheme === "dark";
  const r = SIZE / 2;
  return (
    <Press
      testID="tab-plus"
      label={open ? "Close" : "Naya"}
      onPress={() => (tick(), onPress())}
      onPressIn={() => squish(true)}
      onPressOut={() => squish(false)}
      style={[s.ball, { boxShadow: `0 10px 24px ${dark ? "rgba(0,0,0,0.55)" : "rgba(15,39,51,0.16)"}, 0 0 10px 3px ${dark ? "rgba(165,112,240,0.32)" : "rgba(143,92,230,0.26)"}, 0 0 18px ${dark ? "rgba(150,224,255,0.22)" : "rgba(63,179,230,0.2)"}` }]}
    >
      <Animated.View style={[StyleSheet.absoluteFill, s.round, body]}>
        {/* Pearl-clear body: almost clear in Dark, milky in Light, a soft inner glow from the top-left. */}
        <Svg width={SIZE} height={SIZE} style={StyleSheet.absoluteFill}>
          <Defs>
            <RadialGradient id={`${id}b`} cx="40%" cy="35%" r="70%">
              <Stop offset="0" stopColor="#FFFFFF" stopOpacity={dark ? 0.28 : 0.98} />
              <Stop offset="0.7" stopColor={dark ? "#C9B8F0" : "#F4F2FA"} stopOpacity={dark ? 0.08 : 0.75} />
              <Stop offset="1" stopColor={dark ? "#A570F0" : "#DCD3EE"} stopOpacity={dark ? 0.16 : 0.7} />
            </RadialGradient>
          </Defs>
          <Circle cx={r} cy={r} r={r} fill={`url(#${id}b)`} />
        </Svg>
        <Lens width={SIZE} height={SIZE} clear />
        <IrisRim width={SIZE} height={SIZE} radius={r} stroke={2.2} />
        <View style={s.center}>
          <Animated.View style={mark}>
            <Plus size={24} color={colors.onSurface} />
          </Animated.View>
        </View>
      </Animated.View>
    </Press>
  );
}

const s = StyleSheet.create({
  ball: { width: SIZE, height: SIZE, borderRadius: SIZE / 2 },
  round: { borderRadius: SIZE / 2 },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
});
