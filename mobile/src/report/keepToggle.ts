import type { FlashListRef } from "@shopify/flash-list";
import { type RefObject, useRef, useState } from "react";
import { makeMutable, type SharedValue } from "react-native-reanimated";

import { holdShrink } from "@/src/ui/headShrink";

export const toggled = (f: Set<string>, key: string) => {
  const next = new Set(f);
  if (!next.delete(key)) next.add(key);
  return next;
};

/** Phase 67 REQ-1005: which tables show Table view (switching keeps the place) and each table's one sideways offset. */
export function useTableView<T>(listRef: RefObject<FlashListRef<T> | null>, at: number) {
  const [grid, setGrid] = useState<Set<string>>(new Set());
  const onGrid = (tb: string) => keepToggle(listRef, () => setGrid((g) => toggled(g, tb)), at);
  const xs = useRef(new Map<string, SharedValue<number>>()).current;
  const xOf = (tb: string) => xs.get(tb) ?? (xs.set(tb, makeMutable(0)).get(tb) as SharedValue<number>);
  return { grid, onGrid, xOf };
}

/**
 * Phase 67 REQ-1005 / JRN-1001: switching cards ↔ Table view keeps the line under the sticky head in place: the item at `at`
 * pixels below the list's top edge keeps its screen position once the list is laid out again (put back while it settles).
 */
export function keepToggle<T>(listRef: RefObject<FlashListRef<T> | null>, change: () => void, at: number) {
  const list = listRef.current;
  const offset = list?.getAbsoluteLastScrollOffset() ?? 0;
  let index = list ? list.getFirstVisibleIndex() : -1;
  let was = list && index >= 0 ? list.getLayout(index) : undefined;
  while (list && was && was.y + was.height < offset + at) was = list.getLayout(++index);
  holdShrink(600); // Phase 69: the header stays as it is while the list is put back
  change();
  if (!was) return;
  const screen = was.y - offset;
  const put = () => {
    const now = listRef.current?.getLayout(index);
    if (now) listRef.current?.scrollToOffset({ offset: Math.max(0, now.y - screen), animated: false });
  };
  [40, 160, 360].forEach((ms) => setTimeout(put, ms));
}
