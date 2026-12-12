import type { ReactNode } from "react";
import { Pressable, type StyleProp, type ViewStyle } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withTiming } from "react-native-reanimated";

import { motion } from "@/src/theme";

const Pressing = Animated.createAnimatedComponent(Pressable);

type Props = {
  onPress?: () => void;
  style?: StyleProp<ViewStyle>;
  testID?: string;
  label?: string;
  slop?: number;
  children: ReactNode;
};

export function Press({ onPress, style, testID, label, slop, children }: Props) {
  const still = useReducedMotion();
  const scale = useSharedValue(1);
  const look = useAnimatedStyle(() => ({ transform: [{ scale: scale.value }] }));
  const to = (v: number) => {
    scale.set(still ? v : withTiming(v, { duration: motion.fast }));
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
    </Pressing>
  );
}
