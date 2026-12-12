import { type ReactNode, useEffect } from "react";
import { BackHandler, Pressable, StyleSheet, useWindowDimensions, View } from "react-native";
import { GestureDetector, usePanGesture } from "react-native-gesture-handler";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withTiming } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useReanimatedKeyboardAnimation } from "react-native-keyboard-controller";
import { scheduleOnRN } from "react-native-worklets";

import { motion, radius, space, useTheme } from "@/src/theme";
import { GlassBar, type Target } from "@/src/ui/Glass";
import { Txt } from "@/src/ui/Txt";

type Props = { title: string; onClose: () => void; target?: Target; testID: string; tall?: boolean; children: ReactNode };

export function Sheet({ title, onClose, target, testID, tall, children }: Props) {
  const keyboard = useReanimatedKeyboardAnimation();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const { height } = useWindowDimensions();
  const still = useReducedMotion();
  const y = useSharedValue(still ? 0 : height);
  const time = still ? 0 : motion.slow;

  useEffect(() => {
    y.set(withTiming(0, { duration: time }));
  }, [y, time]);

  const close = () => {
    y.set(withTiming(height, { duration: time }, () => scheduleOnRN(onClose)));
  };

  useEffect(() => {
    const sub = BackHandler.addEventListener("hardwareBackPress", () => {
      y.set(withTiming(height, { duration: time }, () => scheduleOnRN(onClose)));
      return true;
    });
    return () => sub.remove();
  }, [y, height, time, onClose]);

  const pan = usePanGesture({
    onUpdate: (e) => {
      y.set(Math.max(0, e.translationY));
    },
    onDeactivate: (e) => {
      if (e.translationY > 90 || e.velocityY > 800) y.set(withTiming(height, { duration: time }, () => scheduleOnRN(onClose)));
      else y.set(withTiming(0, { duration: time }));
    },
  });

  const slide = useAnimatedStyle(() => ({ transform: [{ translateY: y.value }] }));
  const lift = useAnimatedStyle(() => ({ paddingBottom: Math.abs(keyboard.height.value) }));
  const dim = useAnimatedStyle(() => ({ opacity: 1 - Math.min(1, y.value / 400) }));

  return (
    <View style={StyleSheet.absoluteFill} testID={testID}>
      <Animated.View style={[StyleSheet.absoluteFill, { backgroundColor: colors.scrim }, dim]}>
        <Pressable testID={`${testID}-scrim`} style={StyleSheet.absoluteFill} onPress={close} accessibilityLabel="Close" />
      </Animated.View>
      <Animated.View style={[s.wrap, tall && s.tall, slide]}>
        <GlassBar kind="sheet" target={target} style={[s.panel, tall && s.fill, { borderColor: colors.rim, paddingBottom: insets.bottom + space.lg }]}>
          <GestureDetector gesture={pan}>
            <View style={s.grab} testID={`${testID}-handle`}>
              <View style={[s.handle, { backgroundColor: colors.borderStrong }]} />
              <Txt v="title">{title}</Txt>
            </View>
          </GestureDetector>
          <Animated.View style={[s.body, tall && s.fill, lift]}>{children}</Animated.View>
        </GlassBar>
      </Animated.View>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { position: "absolute", left: 0, right: 0, bottom: 0, maxHeight: "80%" },
  panel: { borderTopLeftRadius: radius.lg + 4, borderTopRightRadius: radius.lg + 4, borderWidth: 1, borderBottomWidth: 0 },
  grab: { paddingTop: space.sm, paddingBottom: space.md, paddingHorizontal: space.xl, gap: space.md },
  tall: { top: "14%", maxHeight: "86%" },
  fill: { flex: 1 },
  body: { flexShrink: 1 },
  handle: { alignSelf: "center", width: 40, height: 5, borderRadius: 3 },
});
