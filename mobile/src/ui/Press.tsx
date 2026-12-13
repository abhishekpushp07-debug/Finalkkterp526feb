import type { ReactNode } from "react";
import { Pressable, StyleSheet, type StyleProp, type ViewStyle } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSpring, withTiming } from "react-native-reanimated";

import { motion, useTheme } from "@/src/theme";

const Pressing = Animated.createAnimatedComponent(Pressable);

type Props = {
  onPress?: () => void;
  style?: StyleProp<ViewStyle>;
  testID?: string;
  label?: string;
  slop?: number;
  /** The card's corner radius: pressing shows a soft rose-rim glow with the liquid squish. */
  glow?: number;
  children: ReactNode;
};

export function Press({ onPress, style, testID, label, slop, glow, children }: Props) {
  const { colors } = useTheme();
  const still = useReducedMotion();
  const scale = useSharedValue(1);
  const lit = useSharedValue(0);
  const look = useAnimatedStyle(() => ({ transform: [{ scale: scale.value }] }));
  const rim = useAnimatedStyle(() => ({ opacity: lit.value }));
  const to = (v: number) => {
    scale.set(still ? v : withSpring(v, motion.spring));
    if (glow !== undefined) lit.set(still ? (v < 1 ? 1 : 0) : withTiming(v < 1 ? 1 : 0, { duration: motion.fast }));
  };
  return (
    <Pressing
      testID={testID}
      accessibilityRole="button"
      accessibilityLabel={label}
      hitSlop={slop}
      onPress={onPress}
      onPressIn={() => to(motion.press)}
      onPressOut={() => to(1)}
      style={[style, look]}
    >
      {children}
      {glow !== undefined ? (
        <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, { borderRadius: glow, borderWidth: 1.5, borderColor: colors.roseRim, boxShadow: `0 0 16px ${colors.bubbleGlow}` }, rim]} />
      ) : null}
    </Pressing>
  );
}
