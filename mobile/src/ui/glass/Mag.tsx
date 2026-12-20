import { type ReactNode, useEffect } from "react";
import Animated, { Easing, useAnimatedStyle, useReducedMotion, useSharedValue, withTiming } from "react-native-reanimated";

/** Phase 79 REQ-1240: what sits under the droplet lens is magnified (`k`, 1.1× by default) as the lens arrives; reduce-motion = it jumps. */
export function Mag({ on, k = 1.1, children }: { on: boolean; k?: number; children: ReactNode }) {
  const still = useReducedMotion();
  const z = useSharedValue(on ? k : 1);
  useEffect(() => {
    z.set(still ? (on ? k : 1) : withTiming(on ? k : 1, { duration: 240, easing: Easing.out(Easing.cubic) }));
  }, [on, still, z, k]);
  const look = useAnimatedStyle(() => ({ transform: [{ scale: z.value }] }));
  return <Animated.View style={look}>{children}</Animated.View>;
}
