import React from 'react';
import { FONT_SANS } from './homeTheme';

// Styles of the Home showcase cards only (scoped by the royal- prefix).
export const RoyalStyles = () => <style>{`
  .royal-slot { min-width: 0; height: 100%; }
  .royal-card { position: relative; height: 100%; filter: drop-shadow(0 26px 30px rgba(0,0,0,0.42)); transition: transform .5s cubic-bezier(.2,.8,.2,1), filter .5s ease; }
  .royal-light .royal-card { filter: drop-shadow(0 24px 26px rgba(15,23,42,0.26)); }
  .royal-card:hover, .royal-card:has(.royal-body:focus-visible) { transform: translateY(-5px); filter: drop-shadow(0 22px 30px rgba(var(--glow),0.5)) drop-shadow(0 0 26px rgba(var(--glow),0.32)); }
  .royal-card:active { transform: translateY(-2px) scale(.992); transition-duration: .15s; }
  .royal-body { position: relative; height: 100%; min-width: 0; cursor: pointer; overflow: hidden; outline: none; box-sizing: border-box;
    display: flex; flex-direction: column; gap: 20px; padding: 48px 24px 46px; color: #F5F3FA; font-family: ${FONT_SANS}; -webkit-backdrop-filter: blur(22px) saturate(170%); backdrop-filter: blur(22px) saturate(170%); }
  .royal-body::after { content: ''; position: absolute; left: 18%; right: 18%; top: 0; height: 7px; pointer-events: none; z-index: 3; background: radial-gradient(closest-side, rgba(255,255,255,0.7), transparent); }
  .royal-edge { position: absolute; inset: 0; pointer-events: none; z-index: 3; } .royal-edge path { transition: stroke-width .4s ease; }
  .royal-card:hover .royal-edge path { stroke-width: 3.4; }
  .royal-body:focus-visible { box-shadow: inset 0 0 0 2px rgba(255,255,255,0.85); }
  .royal-tab { position: absolute; top: 8px; right: 24px; z-index: 2; font-size: 10px; font-weight: 700; letter-spacing: .24em; text-transform: uppercase; white-space: nowrap; }
  .royal-frame { position: relative; flex-shrink: 0; aspect-ratio: 5 / 4; border-radius: 18px; overflow: hidden; background: #000;
    border: 1px solid rgba(255,255,255,0.14); box-shadow: 0 22px 34px -22px rgba(0,0,0,0.9); }
  .royal-frame::after { content: ''; position: absolute; inset: 0; pointer-events: none;
    background: linear-gradient(180deg, rgba(255,255,255,0.10), transparent 32%, transparent 68%, rgba(0,0,0,0.38)); }
  .royal-frame img { display: block; width: 100%; height: 100%; object-fit: cover; transform: scale(1.02); transition: transform 1.2s cubic-bezier(.2,.8,.2,1); }
  .royal-card:hover .royal-frame img, .royal-card:has(.royal-body:focus-visible) .royal-frame img { transform: scale(1.08); }
  .royal-copy { position: relative; z-index: 2; display: flex; flex-direction: column; align-items: flex-start; gap: 10px; min-width: 0; margin-top: auto; }
  .royal-eyebrow { margin: 0; font-size: 10px; font-weight: 700; letter-spacing: .26em; text-transform: uppercase; color: rgba(255,255,255,0.56); }
  .royal-title { margin: 0; font-family: 'Inter', ${FONT_SANS}; font-weight: 400; font-size: clamp(30px, 2.7vw, 38px); line-height: 1.04; letter-spacing: -0.035em; overflow-wrap: anywhere; }
  .royal-figure { margin: 2px 0 0; height: 45px; max-width: 100%; display: flex; flex-direction: column; gap: 3px; }
  .royal-hero .royal-figure { height: 51px; }
  .royal-figure:has(.royal-figure-extra) { height: auto; min-height: 45px; }
  .royal-figure span.royal-figure-extra { color: rgba(253,230,138,0.85); }
  .royal-figure b { font-family: 'Inter', ${FONT_SANS}; font-size: 24px; font-weight: 600; letter-spacing: -0.02em; color: #FFFFFF; font-variant-numeric: tabular-nums; line-height: 26px; }
  .royal-hero .royal-figure b { font-size: 30px; line-height: 32px; }
  .royal-figure span { font-size: 11px; line-height: 16px; font-weight: 600; letter-spacing: .04em; color: rgba(255,255,255,0.6); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .royal-skel { display: block; width: 132px; height: 24px; border-radius: 8px; background: linear-gradient(90deg, rgba(255,255,255,0.06), rgba(255,255,255,0.18), rgba(255,255,255,0.06)); background-size: 200% 100%; animation: royalSkel 1.3s linear infinite; }
  @keyframes royalSkel { from { background-position: 200% 0; } to { background-position: -200% 0; } }
  .royal-value { margin: 0; font-size: 14px; font-weight: 600; color: rgba(255,255,255,0.86); overflow-wrap: anywhere; }
  .royal-sub { margin: 0; font-size: 13px; line-height: 1.55; color: rgba(236,233,245,0.66); max-width: 46ch; }
  .royal-cta { margin-top: 4px; display: inline-flex; align-items: center; gap: 4px; padding: 8px 14px; border-radius: 999px; font-size: 12px; font-weight: 700;
    color: #F8F6FC; border: 1px solid rgba(255,255,255,0.24); background: rgba(255,255,255,0.05); transition: background-color .3s ease, border-color .3s ease; }
  .royal-card:hover .royal-cta { background: rgba(255,255,255,0.13); border-color: rgba(255,255,255,0.4); }
  .royal-dots { position: absolute; left: 28px; bottom: 10px; z-index: 2; display: flex; gap: 6px; }
  .royal-dots i { width: 5px; height: 5px; border-radius: 50%; background: currentColor; opacity: .32; }
  .royal-dots i:first-child { opacity: 1; box-shadow: 0 0 8px currentColor; }
  .royal-card:hover .royal-dots i { animation: royalDot 1.4s ease-in-out infinite; }
  .royal-card:hover .royal-dots i:nth-child(2) { animation-delay: .18s; } .royal-card:hover .royal-dots i:nth-child(3) { animation-delay: .36s; }
  @keyframes royalDot { 0%, 100% { opacity: .32; transform: none; } 45% { opacity: 1; transform: scale(1.3); } }
  .royal-hero .royal-body { padding: 52px 26px 50px; }
  .royal-hero .royal-frame { aspect-ratio: 16 / 10; }
  .royal-hero .royal-title { font-size: clamp(40px, 5.6vw, 68px); }
  .royal-hero .royal-sub { font-size: 14px; }
  @media (min-width: 768px) {
    .royal-hero .royal-body { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.12fr); align-items: center; gap: 40px; padding: 56px 34px 54px 40px; min-height: 360px; }
    .royal-hero .royal-copy { order: -1; margin-top: 0; }
  }
  @media (max-width: 767px) { .royal-row .royal-frame { aspect-ratio: 16 / 10; } }
  .royal-row { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 300px), 1fr)); gap: 22px; margin-top: 22px; }
  .royal-row .royal-copy { margin-top: 0; flex: 1 1 auto; }
  .royal-row .royal-copy > :nth-last-child(2) { margin-bottom: auto; }
  .royal-box { container: royal / inline-size; }
  @container royal (min-width: 540px) {
    .royal-row { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .royal-row[data-n="1"] { grid-template-columns: minmax(0, 1fr); }
    .royal-row[data-n="1"] .royal-frame { aspect-ratio: 21 / 9; }
  }
  @container royal (min-width: 880px) {
    .royal-row[data-n="3"] { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .royal-row[data-n="4"] { grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 18px; }
    .royal-row[data-n="2"] .royal-frame { aspect-ratio: 16 / 10; }
    .royal-row[data-n="4"] .royal-body { padding: 46px 20px 44px; gap: 18px; }
    .royal-row[data-n="4"] .royal-title { font-size: clamp(24px, 2.6cqi, 32px); }
  }
  @media (prefers-reduced-motion: reduce) {
    .royal-card, .royal-frame img, .royal-edge path { transition: none !important; }
    .royal-card:hover, .royal-card:has(.royal-body:focus-visible), .royal-card:active { transform: none; }
    .royal-card:hover .royal-frame img, .royal-card:has(.royal-body:focus-visible) .royal-frame img { transform: scale(1.02); } .royal-card:hover .royal-dots i, .royal-skel { animation: none; }
  }
`}</style>;
