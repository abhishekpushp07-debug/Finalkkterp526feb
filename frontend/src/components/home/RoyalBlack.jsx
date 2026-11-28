import React from 'react';

// Royal black of the Home dashboard, dark mode only: deep black with a faint violet and gold glow in the corners.
export const ROYAL_BLACK = 'radial-gradient(900px 520px at 100% 0%, rgba(122,82,214,0.12), transparent 62%), radial-gradient(820px 480px at 0% 100%, rgba(196,154,72,0.08), transparent 60%), #060508';

// Paints the whole content area (alert strip included) while Home is open in dark mode; without :has the page keeps its own black.
export const RoyalBlackStyles = () => <style>{`
  .sp-royal-black { background: ${ROYAL_BLACK}; }
  main:has(> div > .sp-royal-black) { background: ${ROYAL_BLACK}; }
  main:has(> div > .sp-royal-black) > div > .sp-royal-black { background: transparent; }
  main:has(> div > .sp-royal-black) [data-testid="global-record-history"]:not(:hover) { background-color: #F8FAFC; }
`}</style>;
