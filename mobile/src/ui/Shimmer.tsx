import { LinearGradient } from "expo-linear-gradient";
import { useEffect, useState } from "react";
import { type StyleProp, StyleSheet, View, type ViewStyle } from "react-native";
import Animated, { cancelAnimation, Easing, useAnimatedStyle, useReducedMotion, useSharedValue, withRepeat, withTiming } from "react-native-reanimated";

import { radius, useTheme } from "@/src/theme";

/** A loading placeholder with a soft teal shimmer (1.2 s); still with reduce-motion. */
export function Bone({ style, testID }: { style?: StyleProp<ViewStyle>; testID?: string }) {
  const { colors } = useTheme();
  const still = useReducedMotion();
  const [w, setW] = useState(0);
  const x = useSharedValue(0);
  useEffect(() => {
    if (still || !w) return;
    x.set(0);
    x.set(withRepeat(withTiming(1, { duration: 1200, easing: Easing.inOut(Easing.quad) }), -1, false));
    return () => cancelAnimation(x);
  }, [still, w, x]);
  const band = useAnimatedStyle(() => ({ transform: [{ translateX: (x.value * 1.8 - 0.6) * w }] }));
  return (
    <View testID={testID} onLayout={(e) => setW(e.nativeEvent.layout.width)} style={[s.bone, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }, style]}>
      {!still && w > 0 ? (
        <Animated.View pointerEvents="none" style={[s.band, { width: w * 0.6 }, band]}>
          <LinearGradient colors={["transparent", colors.shimmer, "transparent"]} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={StyleSheet.absoluteFill} />
        </Animated.View>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  bone: { borderRadius: radius.md, borderWidth: 1, overflow: "hidden" },
  band: { position: "absolute", top: 0, bottom: 0, left: 0 },
});
