import { startTransition, useState } from "react";
import { useReducedMotion } from "react-native-reanimated";

/**
 * Phase 79 / F-79b Q-1242: the lens moves on the tap itself — the chosen key is shown at once (urgent) and the screen's own
 * change (`heavy`: a list or report re-render) starts only when the 260 ms glide has ended, as a transition, so the lens never waits for
 * the list. Reduce-motion: no glide, so no wait. A new `value` from outside wins.
 */
export function useShown(value: string, onChange: (key: string) => void, heavy?: boolean): [string, (key: string) => void] {
  const still = useReducedMotion();
  const [shown, setShown] = useState(value);
  const [seen, setSeen] = useState(value);
  if (seen !== value) {
    setSeen(value);
    setShown(value);
  }
  const pick = (key: string) => {
    setShown(key);
    if (heavy) setTimeout(() => startTransition(() => onChange(key)), still ? 0 : 330);
    else onChange(key); // a cheap change (a filter panel's draft) lands at once: Apply right after a tap must see it
  };
  return [shown, pick];
}
