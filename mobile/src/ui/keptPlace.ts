import type { FlashListRef } from "@shopify/flash-list";
import { useFocusEffect } from "expo-router";
import { type RefObject, useCallback, useRef } from "react";

import { notePlace, takePlace } from "@/src/android/resumePlace";

/** Back to a screen: its FlashList returns to the line it was left at. A hidden screen's list is laid out again, so the place is kept
 * as (first visible item, pixels into it) once scrolling settles, not as a raw offset at leave time (a web focus jump is not kept).
 * Phase 83 REQ-1325 `key` (the screen's path): the place is also noted for the PIN lock, and taken back once after it (the answer
 * is asked again then, so it is put back for longer). Put back a few times while the list settles; a tap right after scrolling still
 * keeps the place. Returns the onScroll handler for the list. */
export function useKeptPlace<T>(listRef: RefObject<FlashListRef<T> | null>, key?: string) {
  const place = useRef<{ index: number; into: number } | null>(null);
  const settle = useRef<ReturnType<typeof setTimeout> | null>(null);
  const offset = useRef(0);
  const focused = useRef(false);
  const keep = useCallback(() => {
    settle.current = null;
    const list = listRef.current;
    const index = list ? list.getFirstVisibleIndex() : -1;
    const top = list?.getLayout(index)?.y;
    if (index >= 0 && top !== undefined) [(place.current = { index, into: offset.current - top })].forEach((p) => key && notePlace(key, p.index, p.into));
  }, [listRef, key]);

  useFocusEffect(
    useCallback(() => {
      const back = !place.current && key ? takePlace(key) : null;
      const at = (place.current ??= back);
      focused.current = !at;
      const put = () => {
        const y = at ? listRef.current?.getLayout(at.index)?.y : undefined;
        if (at && y !== undefined) listRef.current?.scrollToOffset({ offset: y + at.into, animated: false });
      };
      const timers = at ? (back ? [300, 700, 1200, 2000, 3000] : [60, 200, 450]).map((ms) => setTimeout(put, ms)) : [];
      const ready = setTimeout(() => (focused.current = true), at ? (back ? 3100 : 500) : 0);
      return () => {
        if (settle.current && focused.current) keep();
        focused.current = false;
        [...timers, ready].forEach(clearTimeout);
        if (settle.current) clearTimeout(settle.current);
      };
    }, [listRef, keep, key]),
  );

  return (y: number) => {
    if (!focused.current) return;
    offset.current = y;
    if (settle.current) clearTimeout(settle.current);
    settle.current = setTimeout(keep, 250);
  };
}
