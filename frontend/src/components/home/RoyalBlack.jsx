import React from 'react';

// Royal black of the Home dashboard, dark mode only: deep black with a faint violet and gold glow in the corners.
export const ROYAL_BLACK = 'radial-gradient(900px 520px at 100% 0%, rgba(122,82,214,0.12), transparent 62%), radial-gradient(820px 480px at 0% 100%, rgba(196,154,72,0.08), transparent 60%), #060508';

// Royal ivory of the Home dashboard, light mode only: warm ivory with a soft gold glow in the corners.
export const ROYAL_IVORY = 'radial-gradient(900px 520px at 100% 0%, rgba(212,175,55,0.16), transparent 62%), radial-gradient(820px 480px at 0% 100%, rgba(201,162,74,0.10), transparent 60%), #F8F4EA';

// Paints the whole content area (alert strip included) while Home is open; without :has the page keeps its own canvas.
export const RoyalBlackStyles = () => <style>{`
  .sp-royal-black { background: ${ROYAL_BLACK}; }
  main:has(.sp-royal-black) { background: ${ROYAL_BLACK}; }
  main:has(.sp-royal-black) .sp-royal-black { background: transparent; }
  .sp-royal-ivory { background: ${ROYAL_IVORY}; }
  main:has(.sp-royal-ivory) { background: ${ROYAL_IVORY}; }
  main:has(.sp-royal-ivory) .sp-royal-ivory { background: transparent; }
  main:has(.sp-royal-black) [data-testid="global-record-history"]:not(:hover) { background-color: #F8FAFC; }
`}</style>;
