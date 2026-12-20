import { makeMutable, ReduceMotion, withTiming } from "react-native-reanimated";

import { motion } from "@/src/theme";

/**
 * Phase 69 REQ-1048: the report header shrinks to a compact bar (name only) while the person scrolls down, and comes
 * back on the way up. One value for the report on screen (0 open, 1 compact); Frame and the sticky table head read it.
 */
export const headShrink = makeMutable(0);
export const SHRINK = 12;
let last = 0;
let heldTill = 0;
/** The app's own scrolls (Table view keeping its place) do not fold or open the header. */
export const holdShrink = (ms: number) => void (heldTill = Date.now() + ms);

export function shrinkOn(y: number) {
  if (Date.now() < heldTill) return void (last = y);
  const to = y > last + 4 && y > 80 ? 1 : y < last - 4 || y <= 0 ? 0 : null;
  last = y;
  if (to !== null && headShrink.value !== to) headShrink.value = withTiming(to, { duration: motion.fast, reduceMotion: ReduceMotion.System }); // REQ-1164: instant under reduce motion
}

/** A new report opens with the full header. */
export function resetShrink() {
  last = 0;
  headShrink.value = 0;
}
