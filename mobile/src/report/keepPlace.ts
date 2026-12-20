import type { FlashListRef } from "@shopify/flash-list";
import { useEffect, useRef, type RefObject } from "react";

type Line = { id: string };
type Spot = { id: string; y: number };

/** Q-1142 / REQ-1144: lines that arrive by themselves (end of the list reached) must not move the place being read. Before the
 *  load the first line below the title bar is noted; once the new lines are in, the list is put back so it sits where it was (≤ 4 px). */
export function useKeepPlace<T extends Line>(list: RefObject<FlashListRef<T> | null>, items: T[], top: number) {
  const spot = useRef<Spot | null>(null);
  const turn = useRef(0); // a newer load or answer stops the older putting-back
  const kept = useRef<number | null>(null); // where the place was last put back
  useEffect(() => {
    const mine = ++turn.current;
    const s = spot.current;
    const i = s ? items.findIndex((it) => it.id === s.id) : -1;
    if (!s || i < 0) return;
    spot.current = null;
    let set: number | null = null; // the offset last put
    let seen: number | null = null; // the offset read the frame before
    const put = () => {
      const l = list.current;
      const y = l?.getLayout(i)?.y;
      if (!l || !y) return true; // not laid out yet: try the next frame
      const now = l.getAbsoluteLastScrollOffset();
      if (set !== null && Math.abs(now - set) > 2 && seen !== null && Math.abs(now - seen) > 0.5) return false; // the person scrolled: stop
      seen = now;
      set = y - s.y;
      if (Math.abs(now - set) > 0.5) l.scrollToOffset({ offset: set, animated: false });
      kept.current = set;
      return true;
    };
    let n = 0; // new lines are measured over a few frames: the place is put back on each, for about a third of a second
    const tick = () => mine === turn.current && put() && ++n < 20 && requestAnimationFrame(tick);
    requestAnimationFrame(tick);
  }, [items, list]);
  /** Before a page that comes by itself: false while the person has not scrolled since the place was last kept (no cascade). */
  return () => {
    const now = list.current?.getAbsoluteLastScrollOffset() ?? 0;
    if (kept.current !== null && Math.abs(now - kept.current) < 40) return false;
    kept.current = null;
    spot.current = reading(list.current, items, top);
    return true;
  };
}

/** The line at the middle of the screen, below the title bar (what is being read at the end of the list; lines that come in
 *  above it must not move it). */
function reading<T extends Line>(l: FlashListRef<T> | null, items: T[], top: number): Spot | null {
  if (!l) return null;
  const off = l.getAbsoluteLastScrollOffset() - l.getFirstItemOffset() + (top + l.getWindowSize().height) / 2; // the reading line, in the list's own y
  for (let i = Math.max(0, l.getFirstVisibleIndex()); i < items.length; i++) {
    const box = l.getLayout(i);
    if (box && box.y >= off) return { id: items[i].id, y: box.y - l.getAbsoluteLastScrollOffset() };
  }
  return null;
}
