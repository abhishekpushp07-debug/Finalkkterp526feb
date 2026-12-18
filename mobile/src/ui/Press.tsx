import type { ReactNode } from "react";
import { type Insets, Pressable, StyleSheet, type StyleProp, type ViewStyle } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSpring, withTiming } from "react-native-reanimated";

import { LITE, motion, useTheme } from "@/src/theme";

const Pressing = Animated.createAnimatedComponent(Pressable);

type Props = {
  onPress?: () => void;
  style?: StyleProp<ViewStyle>;
  testID?: string;
  label?: string;
  slop?: number | Insets;
  /** The card's corner radius: pressing shows a soft rose-rim glow with the liquid squish. */
  glow?: number;
  /** Extra press-in / press-out hooks (e.g. the "+" squish); the press itself is unchanged. */
  onPressIn?: () => void;
  onPressOut?: () => void;
  /** Pills: a liquid squish (wider + flatter) instead of the plain shrink while pressed. */
  squish?: boolean;
  /** Announced state: a chip that is on (selected) or a button that does nothing right now (disabled). */
  state?: { selected?: boolean; disabled?: boolean };
  /** D-70: a light sheen while pressed. On by default for glowing cards; `flat` = none (table rows); `sheen` adds it to a plain line. */
  flat?: boolean;
  sheen?: number;
  children: ReactNode;
};

export function Press({ onPress, style, testID, label, slop, glow, onPressIn, onPressOut, squish, state, flat, sheen, children }: Props) {
  const { colors, scheme } = useTheme();
  const still = useReducedMotion();
  const shine = flat || LITE ? undefined : (sheen ?? glow);
  const scale = useSharedValue(1);
  const lit = useSharedValue(0);
  const look = useAnimatedStyle(() => (squish ? { transform: [{ scaleX: 2 - scale.value * 0.5 - 0.5 }, { scaleY: scale.value * 2 - 1 }] } : { transform: [{ scale: scale.value }] }));
  const rim = useAnimatedStyle(() => ({ opacity: lit.value }));
  const to = (v: number) => {
    scale.set(still ? v : withSpring(v, motion.spring));
    if (glow !== undefined || shine !== undefined) lit.set(still ? (v < 1 ? 1 : 0) : withTiming(v < 1 ? 1 : 0, { duration: motion.fast }));
  };
  return (
    <Pressing
      testID={testID}
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={state}
      aria-pressed={state?.selected}
      aria-disabled={state?.disabled}
      // F-55-1: react-native-web's Pressable writes aria-disabled only from `disabled`, so a shut Flag / Reject
      // (offline, sending) was announced as an active button on web. The callers already pass no onPress when shut.
      disabled={state?.disabled}
      hitSlop={slop}
      onPress={onPress}
      onPressIn={() => {
        to(motion.press);
        onPressIn?.();
      }}
      onPressOut={() => {
        to(1);
        onPressOut?.();
      }}
      style={[style, look]}
    >
      {children}
      {shine !== undefined ? (
        <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, { borderRadius: shine, backgroundColor: scheme === "dark" ? "rgba(255,255,255,0.05)" : "rgba(255,255,255,0.22)" }, rim]} />
      ) : null}
      {glow !== undefined ? (
        <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, { borderRadius: glow, borderWidth: 1.5, borderColor: colors.roseRim, boxShadow: `0 0 16px ${colors.bubbleGlow}` }, rim]} />
      ) : null}
    </Pressing>
  );
}
