import { type ReactNode, useEffect, useState } from "react";
import { type StyleProp, type ViewStyle } from "react-native";
import Animated, { Easing, useAnimatedStyle, useReducedMotion, useSharedValue, withDelay, withTiming } from "react-native-reanimated";

import { LITE, motion } from "@/src/theme";

/**
 * Phase 59 (D-63…D-70): the motion pieces every screen uses. Look + motion only: nothing here asks, waits for, or
 * changes what is shown; reduce-motion = instant (layout animations follow the system setting, the rest checks it);
 * Android 9–11 (`LITE`) = fades only. All run on the UI thread (Reanimated).
 */
export const ease = Easing.out(Easing.cubic);
export const fadeTiming = { duration: motion.fade, easing: ease };

/** Fancy motion (morph, stagger, sheen, zoom) only when motion is on and the phone is not a low-end one. */
export function useCalm(): boolean {
  const still = useReducedMotion();
  return still || LITE;
}

/**
 * D-64: a pushed screen comes in 24 px from the right with a fade (Back mirrors it with the router's fade); "fade" =
 * a content swap (दिखाओ chip, Welcome tab). Played once on mount as a plain animated style — not a layout animation,
 * so a screen the router hides and shows again keeps its layout (F-59-1). Reduce-motion: drawn in place at once.
 */
export function useEnter(want: "slide" | "fade" | null) {
  const still = useReducedMotion();
  // low-end (Android 9–11): the slide becomes a plain fade
  const kind = want === "slide" && LITE ? "fade" : want;
  const [play] = useState(() => !!kind && !still);
  const t = useSharedValue(play ? 0 : 1);
  useEffect(() => {
    if (!play) return;
    // starts on the frame after the screen's first draw, so the mount's own work is not eaten out of the motion
    const f = requestAnimationFrame(() => t.set(withTiming(1, { duration: kind === "slide" ? 220 : motion.fade, easing: ease })));
    return () => cancelAnimationFrame(f);
  }, [play, kind, t]);
  // always the full style (an emptied style on web keeps the last frame's opacity: F-59-2)
  return useAnimatedStyle(() => ({ opacity: t.value, transform: [{ translateX: kind === "slide" ? 24 * (1 - t.value) : 0 }] }));
}

/**
 * D-66: a list's first paint only: the first 8 items rise in 20 ms apart. Not on scroll or paging: the window closes
 * 600 ms after the list first drew, and items past the 8th never animate.
 */
export function useFirstPaint(): boolean {
  const [on, setOn] = useState(true);
  useEffect(() => {
    const t = setTimeout(() => setOn(false), 600);
    return () => clearTimeout(t);
  }, []);
  return on;
}

export function Stagger({ i, on, style, children }: { i: number; on: boolean; style?: StyleProp<ViewStyle>; children: ReactNode }) {
  const calm = useCalm();
  // Decided once, at the item's first draw: a plain animated style (no layout animation — a hidden tab / screen shown
  // again by the router must keep its layout exactly; F-59-1).
  const [play] = useState(() => on && !calm && i < 8);
  const t = useSharedValue(play ? 0 : 1);
  useEffect(() => {
    if (play) t.set(withDelay(i * motion.stagger, withTiming(1, fadeTiming)));
  }, [play, i, t]);
  const look = useAnimatedStyle(() => ({ opacity: t.value, transform: [{ translateY: 8 * (1 - t.value) }] }));
  return <Animated.View style={[style, look]}>{children}</Animated.View>;
}
