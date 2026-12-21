import { type ReactNode, useEffect } from "react";
import Animated, { Easing, useAnimatedStyle, useReducedMotion, useSharedValue, withSpring, withTiming } from "react-native-reanimated";

/** Phase 79 REQ-1240: what sits under the droplet lens is magnified (`k`, 1.1× by default) as the lens arrives; reduce-motion = it jumps. `spring`: Phase 81 REQ-1287 gentle tab spring. */
export function Mag({ on, k = 1.1, spring, children }: { on: boolean; k?: number; spring?: boolean; children: ReactNode }) {
  const still = useReducedMotion();
  const z = useSharedValue(on ? k : 1);
  useEffect(() => {
    z.set(still ? (on ? k : 1) : spring ? withSpring(on ? k : 1, { damping: 11, stiffness: 180 }) : withTiming(on ? k : 1, { duration: 240, easing: Easing.out(Easing.cubic) }));
  }, [on, still, z, k, spring]);
  const look = useAnimatedStyle(() => ({ transform: [{ scale: z.value }] }));
  return <Animated.View style={look}>{children}</Animated.View>;
}
