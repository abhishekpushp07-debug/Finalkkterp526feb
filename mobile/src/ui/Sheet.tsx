import { type ReactNode, useEffect } from "react";
import { BackHandler, Platform, Pressable, StyleSheet, useWindowDimensions, View } from "react-native";
import { GestureDetector, usePanGesture } from "react-native-gesture-handler";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSpring, withTiming } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useReanimatedKeyboardAnimation } from "react-native-keyboard-controller";
import { scheduleOnRN } from "react-native-worklets";

import { motion, radius, space, useTheme } from "@/src/theme";
import { IrisEdge } from "@/src/ui/flux/Iris";
import { GlassBar, type Target } from "@/src/ui/Glass";
import { Txt } from "@/src/ui/Txt";

type Props = {
  title: string;
  onClose: () => void;
  target?: Target;
  testID: string;
  tall?: boolean;
  /** The "+" sheet: it rises and grows from the bubble below it (spring), and shrinks back into it on close. */
  rise?: boolean;
  /** Space kept free under the sheet (the bottom bar stays visible under a rising sheet). */
  lift?: number;
  /** Set from outside (the × bubble) to close with the same motion. */
  shut?: boolean;
  children: ReactNode;
};

export function Sheet({ title, onClose, target, testID, tall, rise, lift, shut, children }: Props) {
  const keyboard = useReanimatedKeyboardAnimation();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const { height } = useWindowDimensions();
  const still = useReducedMotion();
  const y = useSharedValue(still || rise ? 0 : height);
  const grow = useSharedValue(still || !rise ? 1 : 0);
  const time = still ? 0 : motion.slow;

  useEffect(() => {
    if (rise) grow.set(still ? 1 : withSpring(1, motion.spring));
    // Phase 59 D-63 / D-68: sheets rise on spring B (reduce-motion: in place at once)
    else y.set(still ? 0 : withSpring(0, motion.sheet));
  }, [y, grow, rise, still, time]);

  useEffect(() => {
    const away = () => {
      if (rise && !still) grow.set(withTiming(0, { duration: motion.base }, () => scheduleOnRN(onClose)));
      else y.set(withTiming(height, { duration: time }, () => scheduleOnRN(onClose)));
    };
    if (shut) away();
    const sub = BackHandler.addEventListener("hardwareBackPress", () => {
      away();
      return true;
    });
    return () => sub.remove();
  }, [y, grow, rise, still, shut, height, time, onClose]);

  const tallness = useSharedValue(0);
  const close = () => {
    if (rise && !still) grow.set(withTiming(0, { duration: motion.base }, () => scheduleOnRN(onClose)));
    else y.set(withTiming(height, { duration: time }, () => scheduleOnRN(onClose)));
  };
  // F-28b: on the web, Escape closes the sheet like Android Back and a scrim tap.
  useEffect(() => {
    if (Platform.OS !== "web" || typeof document === "undefined") return;
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
    };
    document.addEventListener("keydown", key);
    return () => document.removeEventListener("keydown", key);
  });

  const pan = usePanGesture({
    // D-68: the sheet follows the finger down; up, it gives a little and pulls back (rubber band, ≤ 24 px)
    onUpdate: (e) => {
      const t = e.translationY;
      y.set(t >= 0 ? t : -Math.min(24, -t * 0.3));
    },
    onDeactivate: (e) => {
      if (e.translationY > 90 || e.velocityY > 800) y.set(withTiming(height, { duration: time }, () => scheduleOnRN(onClose)));
      else y.set(still ? 0 : withSpring(0, motion.sheet));
    },
  });

  const slide = useAnimatedStyle(() => ({
    opacity: Math.min(1, grow.value * 1.4),
    // Grows from its bottom centre: the scale is about the middle, so shift down by half the height × (1 − scale) (no transformOrigin, F-28c).
    transform: [{ translateY: y.value + (1 - grow.value) * 70 + (tallness.value / 2) * (1 - (0.2 + 0.8 * grow.value)) }, { scale: 0.2 + 0.8 * grow.value }],
  }));
  const raise = useAnimatedStyle(() => ({ paddingBottom: Math.abs(keyboard.height.value) }));
  // D-68: the scrim fades with the drag (gone when the sheet is all the way down)
  const dim = useAnimatedStyle(() => ({ opacity: Math.min(1, grow.value) * (1 - Math.min(1, Math.max(0, y.value) / Math.max(tallness.value, 240))) }));

  return (
    <View style={StyleSheet.absoluteFill} testID={testID}>
      <Animated.View style={[StyleSheet.absoluteFill, { backgroundColor: colors.scrim }, dim]}>
        <Pressable testID={`${testID}-scrim`} style={StyleSheet.absoluteFill} onPress={close} accessibilityRole="button" accessibilityLabel="Close" />
      </Animated.View>
      <Animated.View onLayout={(e) => tallness.set(e.nativeEvent.layout.height)} style={[s.wrap, tall && s.tall, lift !== undefined && { bottom: lift, maxHeight: height * 0.8 - lift }, slide]}>
        <GlassBar kind="sheet" target={target} style={[s.panel, tall && s.fill, lift !== undefined && [s.floating, { backgroundColor: colors.sheet }], { borderColor: colors.rim, paddingBottom: lift !== undefined ? space.lg : insets.bottom + space.lg }]}>
          <IrisEdge />
          <GestureDetector gesture={pan}>
            <View style={s.grab} testID={`${testID}-handle`}>
              <View style={[s.handle, { backgroundColor: colors.borderStrong }]} />
              <Txt v="title">{title}</Txt>
            </View>
          </GestureDetector>
          <Animated.View style={[s.body, tall && s.fill, raise]}>{children}</Animated.View>
        </GlassBar>
      </Animated.View>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { position: "absolute", left: 0, right: 0, bottom: 0, maxHeight: "80%" },
  floating: { marginHorizontal: space.sm, borderRadius: radius.lg + 4, borderBottomWidth: 1 },
  panel: { flexShrink: 1, borderTopLeftRadius: radius.lg + 4, borderTopRightRadius: radius.lg + 4, borderWidth: 1, borderBottomWidth: 0 },
  grab: { paddingTop: space.sm, paddingBottom: space.md, paddingHorizontal: space.xl, gap: space.md },
  tall: { top: "14%", maxHeight: "86%" },
  fill: { flex: 1 },
  body: { flexShrink: 1 },
  handle: { alignSelf: "center", width: 40, height: 5, borderRadius: 3 },
});
