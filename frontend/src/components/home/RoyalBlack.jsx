import React from 'react';

// Home canvas, Night: the shared Liquid Glass aurora (styles/glass.css).
export const ROYAL_BLACK = 'var(--lg-aurora)';

// Home canvas, Day: the same aurora in its Day values.
export const ROYAL_IVORY = 'var(--lg-aurora)';

// Paints the whole content area (alert strip included) while Home is open; without :has the page keeps its own canvas.
export const RoyalBlackStyles = () => <style>{`
  .sp-royal-black { background: ${ROYAL_BLACK}; }
  main:has(.sp-royal-black) { background: ${ROYAL_BLACK}; }
  main:has(.sp-royal-black) .sp-royal-black { background: transparent; }
  .sp-royal-ivory { background: ${ROYAL_IVORY}; }
  main:has(.sp-royal-ivory) { background: ${ROYAL_IVORY}; }
  main:has(.sp-royal-ivory) .sp-royal-ivory { background: transparent; }
  main:has(.sp-royal-black) [data-testid="global-record-history"]:not(:hover) { background-color: #F8FAFC; color: #0F172A; }
`}</style>;
