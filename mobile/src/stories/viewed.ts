import { useSyncExternalStore } from "react";

// Which stories were viewed since the app was opened: memory only, cleared at Darshan (REQ-152).
let viewed: ReadonlySet<string> = new Set();
const listeners = new Set<() => void>();
const subscribe = (fn: () => void) => {
  listeners.add(fn);
  return () => listeners.delete(fn);
};
const set = (next: ReadonlySet<string>) => {
  viewed = next;
  listeners.forEach((fn) => fn());
};

export const useViewed = () => useSyncExternalStore(subscribe, () => viewed, () => viewed);
export const markViewed = (key: string) => {
  if (!viewed.has(key)) set(new Set([...viewed, key]));
};
export const forgetViewed = () => {
  if (viewed.size) set(new Set());
};
