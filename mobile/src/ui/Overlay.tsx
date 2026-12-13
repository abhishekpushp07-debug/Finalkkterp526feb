import { usePathname } from "expo-router";
import { type ReactNode, useEffect, useRef, useSyncExternalStore } from "react";

let node: ReactNode = null;
const listeners = new Set<() => void>();
const subscribe = (fn: () => void) => {
  listeners.add(fn);
  return () => listeners.delete(fn);
};
const set = (next: ReactNode) => {
  node = next;
  listeners.forEach((fn) => fn());
};

export const showOverlay = (next: ReactNode) => set(next);
export const hideOverlay = () => set(null);

export function OverlayHost() {
  // A layer belongs to the screen it opened on: leaving that screen (Back / history) closes it (REQ-216).
  const path = usePathname();
  const at = useRef(path);
  useEffect(() => {
    if (at.current === path) return;
    at.current = path;
    hideOverlay();
  }, [path]);
  return useSyncExternalStore(subscribe, () => node, () => node);
}
