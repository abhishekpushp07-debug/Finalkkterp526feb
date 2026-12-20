import { useCallback, useMemo, useSyncExternalStore } from "react";

import type { Row, TableBlock } from "@/src/report/types";

/**
 * Phase 67 REQ-1001/1002: what the sticky head shows (the table on top, its key, and the top line for the group). Kept outside
 * React state so scrolling redraws only the sticky head, never the list.
 */
export type Pinned = { table: TableBlock; tb: string; row: Row | null } | null;

export function makePin() {
  let now: Pinned = null;
  const subs = new Set<() => void>();
  return {
    get: () => now,
    set: (p: Pinned) => {
      if (p?.table === now?.table && p?.row === now?.row) return;
      now = p;
      subs.forEach((f) => f());
    },
    subscribe: (f: () => void) => {
      subs.add(f);
      return () => {
        subs.delete(f);
      };
    },
  };
}

export type Pin = ReturnType<typeof makePin>;
export const usePinned = (pin: Pin) => useSyncExternalStore(pin.subscribe, pin.get, pin.get);

/** The list's viewability callback feeds the pin with the first viewable item (`pick` must be stable). */
export function useTopPin<T>(pick: (item: T) => Pinned) {
  const pin = useMemo(() => makePin(), []);
  const onViewable = useCallback(
    ({ viewableItems }: { viewableItems: { index: number | null; item: T }[] }) => {
      const first = viewableItems.filter((v) => v.index !== null).sort((a, b) => (a.index ?? 0) - (b.index ?? 0))[0]?.item;
      pin.set(first === undefined ? null : pick(first));
    },
    [pin, pick],
  );
  return { pin, onViewable };
}
