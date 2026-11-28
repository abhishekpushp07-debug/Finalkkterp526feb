import { useLayoutEffect, useRef, useState } from 'react';

// Folder silhouette of the Home showcase cards: a raised tab top-right, a raised tab bottom-left, soft S-ramps between.
export const TAB = { top: 26, bottom: 24 };

export const folderPath = (w, h, r = 24, label = 12) => {
  const { top, bottom } = TAB, s = 34, tabW = Math.min(w * 0.55, Math.max(130, label * 9 + 60)), botW = Math.min(150, w * 0.36), x = w - tabW, y = h - bottom;
  return `M0 ${top + r}A${r} ${r} 0 0 1 ${r} ${top}L${x - s} ${top}C${x - s / 2} ${top} ${x - s / 2} 0 ${x} 0L${w - r} 0A${r} ${r} 0 0 1 ${w} ${r}`
    + `L${w} ${y - r}A${r} ${r} 0 0 1 ${w - r} ${y}L${botW + s} ${y}C${botW + s / 2} ${y} ${botW + s / 2} ${h} ${botW} ${h}L${r} ${h}A${r} ${r} 0 0 1 0 ${h - r}Z`;
};

// Live size of an element, so the silhouette is redrawn exactly at every width.
export const useBox = () => {
  const ref = useRef(null);
  const [box, setBox] = useState(null);
  useLayoutEffect(() => {
    const node = ref.current;
    if (!node || typeof ResizeObserver === 'undefined') return undefined;
    const watch = new ResizeObserver(() => {
      const w = node.offsetWidth, h = node.offsetHeight;
      setBox(b => (b && b.w === w && b.h === h ? b : { w, h }));
    });
    watch.observe(node);
    return () => watch.disconnect();
  }, []);
  return [ref, box];
};
