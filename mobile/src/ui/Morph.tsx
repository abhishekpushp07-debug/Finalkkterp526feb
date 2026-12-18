import { type ComponentRef, createContext, type RefObject, useEffect } from "react";
import { Platform, StyleSheet, type View } from "react-native";
import Animated, { useAnimatedStyle, useSharedValue, withTiming } from "react-native-reanimated";
import { scheduleOnRN } from "react-native-worklets";

import { ease } from "@/src/motion";
import { Txt } from "@/src/ui/Txt";

/**
 * Phase 59 D-65: the tapped tile's / line's title flies into the report's title bar. The tap opens the report at once
 * (nothing waits for the measure); the tile's title box is measured in the window at press-in (while it is still on
 * screen), and the report's Frame — if the
 * measure is fresh (< 1 s) — draws a light copy (no testID, not readable, taps pass through) from there to its own title,
 * which shows when the copy lands (≤ 260 ms). No fresh measure (deep link, Back, reduce-motion, low-end) → the slide.
 */
type Rect = { x: number; y: number; w: number; h: number };
type From = Rect & { title: string; size: number; at: number };
/** A tap's pending morph: known at once (so the report's title waits hidden), its box filled when measured. */
export type Pending = { title: string; size: number; at: number; box: From | null; tapped?: boolean };

let from: Pending | null = null;

export function morphFrom(box: RefObject<ComponentRef<typeof View> | null>, title: string, size: number) {
  const at = Date.now();
  const mine: Pending = { title, size, at, box: null };
  from = mine;
  measure(box, (r) => (mine.box = { ...r, title, size, at }));
}

/** The box in the window; on web at once (the router hides the screen before an async measure returns). */
function measure(box: RefObject<ComponentRef<typeof View> | null>, got: (r: Rect) => void) {
  const node = box.current as unknown as { getBoundingClientRect?: () => DOMRect } | null;
  if (Platform.OS === "web" && node?.getBoundingClientRect) {
    const r = node.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) got({ x: r.left, y: r.top, w: r.width, h: r.height });
    return;
  }
  box.current?.measureInWindow((x, y, w, h) => {
    if (w > 0 && h > 0) got({ x, y, w, h });
  });
}

/** Pocket 7: the story viewer grows out of the tapped ring (fresh measure only; else the router's fade). */
let ring: (Rect & { at: number }) | null = null;
export function zoomFrom(box: RefObject<ComponentRef<typeof View> | null>) {
  ring = null;
  const at = Date.now();
  measure(box, (r) => (ring = { ...r, at }));
}
export function takeZoom(): Rect | null {
  const r = ring;
  ring = null;
  return r && Date.now() - r.at < 1000 ? r : null;
}
/** Phase 60: true inside a screen while its title is still flying in (the heavy body waits; its request does not). */
export const Flying = createContext(false);

/** Taken once by the next pushed screen's title bar. */
/** The press really opened it (a press-in that became a scroll never morphs the next screen). */
export function tapped() {
  if (from) from.tapped = true;
}

export function takeMorph(): Pending | null {
  const f = from;
  from = null;
  return f && f.tapped && Date.now() - f.at < 1000 ? f : null;
}

/** The flying copy: from the tile's title (scaled to its size) to the title bar's title box `to`. */
export function MorphGhost({ src, to, size, onLanded }: { src: From; to: Rect; size: number; onLanded: () => void }) {
  const p = useSharedValue(0);
  useEffect(() => {
    // Phase 60: off on the frame after the ghost first draws, so the new screen's mount is not eaten out of the flight
    const f = requestAnimationFrame(() =>
      p.set(
        withTiming(1, { duration: 260, easing: ease }, (done) => {
          if (done) scheduleOnRN(onLanded);
        }),
      ),
    );
    return () => cancelAnimationFrame(f);
  }, [p, onLanded]);
  const k0 = src.size / size;
  const fly = useAnimatedStyle(() => {
    const k = k0 + (1 - k0) * p.value;
    // scale is about the box centre (no transformOrigin, F-28c): shift so the left / top edge follows the path
    return {
      opacity: p.value > 0.92 ? (1 - p.value) / 0.08 : 1,
      transform: [{ translateX: (src.x - to.x) * (1 - p.value) - (to.w * (1 - k)) / 2 }, { translateY: (src.y - to.y) * (1 - p.value) - (to.h * (1 - k)) / 2 }, { scale: k }],
    };
  });
  return (
    <Animated.View testID="morph-ghost" pointerEvents="none" aria-hidden style={[s.ghost, { left: to.x, top: to.y, width: to.w, height: to.h }, fly]}>
      <Txt v="title" lines={1}>
        {src.title}
      </Txt>
    </Animated.View>
  );
}

const s = StyleSheet.create({ ghost: { position: "absolute", zIndex: 50 } });
