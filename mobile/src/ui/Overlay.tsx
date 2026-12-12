import { type ReactNode, useSyncExternalStore } from "react";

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
  return useSyncExternalStore(subscribe, () => node, () => node);
}
