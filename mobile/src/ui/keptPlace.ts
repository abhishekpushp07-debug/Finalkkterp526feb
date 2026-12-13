import type { FlashListRef } from "@shopify/flash-list";
import { useFocusEffect } from "expo-router";
import { type RefObject, useCallback, useRef } from "react";

/**
 * Back to a screen: its FlashList returns to the line it was left at. A hidden screen's list is laid out again, so the place is kept
 * as (first visible item, pixels into it) once scrolling settles, not as a raw offset at leave time (a web focus jump is not kept).
 * Returns the onScroll handler for the list.
 */
export function useKeptPlace<T>(listRef: RefObject<FlashListRef<T> | null>) {
  const offset = useRef(0);
  const place = useRef<{ index: number; into: number } | null>(null);
  const settle = useRef<ReturnType<typeof setTimeout> | null>(null);
  const focused = useRef(false);
  const keep = useCallback(() => {
    settle.current = null;
    const list = listRef.current;
    if (!list) return;
    const index = list.getFirstVisibleIndex();
    const top = list.getLayout(index)?.y;
    if (index >= 0 && top !== undefined) place.current = { index, into: offset.current - top };
  }, [listRef]);

  useFocusEffect(
    useCallback(() => {
      const at = place.current;
      focused.current = !at;
      // The list is laid out again after being shown, so the place is put back a few times while it settles.
      const put = () => {
        const y = at ? listRef.current?.getLayout(at.index)?.y : undefined;
        if (at && y !== undefined) listRef.current?.scrollToOffset({ offset: y + at.into, animated: false });
      };
      const timers = at ? [60, 200, 450].map((ms) => setTimeout(put, ms)) : [];
      const ready = setTimeout(() => (focused.current = true), at ? 500 : 0);
      return () => {
        // A tap right after scrolling (before the 250 ms settle) still keeps the place.
        if (settle.current && focused.current) keep();
        focused.current = false;
        [...timers, ready].forEach(clearTimeout);
        if (settle.current) clearTimeout(settle.current);
      };
    }, [listRef, keep]),
  );

  return (y: number) => {
    if (!focused.current) return;
    offset.current = y;
    if (settle.current) clearTimeout(settle.current);
    settle.current = setTimeout(keep, 250);
  };
}
