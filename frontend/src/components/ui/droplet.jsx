// One water droplet that slides to the chosen item of its parent `.lg-drop-host` (marked data-drop-on="true").
import React, { useLayoutEffect, useRef, useState } from 'react';

const measure = (host) => {
  const el = host?.querySelector('[data-drop-on="true"]');
  return el ? { x: el.offsetLeft, y: el.offsetTop, w: el.offsetWidth, h: el.offsetHeight } : null;
};

// Controls can mount a moment after their track, so size and marker changes are watched too.
const watch = (node, update) => {
  const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(update) : null;
  const mo = new MutationObserver(update);
  ro?.observe(node);
  mo.observe(node, { subtree: true, childList: true, attributes: true, attributeFilter: ['data-drop-on'] });
  return () => { ro?.disconnect(); mo.disconnect(); };
};

const same = (a, b) => a && b && a.x === b.x && a.y === b.y && a.w === b.w && a.h === b.h;

export const Droplet = ({ active, testId = 'droplet' }) => {
  const me = useRef(null);
  const [box, setBox] = useState(null);
  useLayoutEffect(() => {
    const host = me.current?.parentElement;
    const update = () => setBox(prev => { const next = measure(host); return same(prev, next) ? prev : next; });
    update();
    return host ? watch(host, update) : undefined;
  }, [active]);
  if (!box) return <span ref={me} hidden />;
  return <span ref={me} aria-hidden="true" data-testid={testId} className="lg-drop"
    style={{ transform: `translate(${box.x}px, ${box.y}px)`, width: box.w, height: box.h }} />;
};
