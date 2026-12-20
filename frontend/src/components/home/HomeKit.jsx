import React, { useCallback, useRef, useState } from 'react';
import { Moon, Sun } from 'lucide-react';
import { Droplet } from '../ui/droplet';
import { FONT_MONO, FONT_SANS } from './homeTheme';
import './periodLens.css';

export const activate = (e, fn) => { if (e.target !== e.currentTarget || !['Enter', ' '].includes(e.key)) return; e.preventDefault(); fn?.(); };   // Enter / Space on the card itself (not an inner chip) = click

// Hover that also answers a finger: touch lights the card briefly.
export const useGlow = () => {
  const [on, setOn] = useState(false), timer = useRef(null);
  const touch = useCallback(() => { setOn(true); clearTimeout(timer.current); timer.current = setTimeout(() => setOn(false), 900); }, []);
  return [on, { onMouseEnter: () => setOn(true), onMouseLeave: () => setOn(false), onTouchStart: touch }];
};

export const Sheen = ({ on, strength = 0.2 }) => <span aria-hidden="true" className="sp-sheen" style={{
  position: 'absolute', inset: '-40% -60%', pointerEvents: 'none', zIndex: 1,
  background: `linear-gradient(112deg, transparent 43%, rgba(255,255,255,${strength / 2}) 48%, rgba(255,255,255,${strength}) 50%, rgba(255,255,255,${strength / 2}) 52%, transparent 57%)`,
  transform: on ? 'translateX(38%)' : 'translateX(-38%)', opacity: on ? 1 : 0,
  transition: 'transform 1.1s cubic-bezier(.2,.7,.2,1), opacity .5s ease' }} />;

export const DotPill = ({ color, children, tk, testId, dark }) => <span data-testid={testId} style={{
  display: 'inline-flex', alignItems: 'center', gap: 8, maxWidth: '100%', padding: '6px 12px', borderRadius: 999,
  border: `1px solid ${dark ? 'rgba(255,255,255,0.14)' : tk.border}`, background: dark ? 'rgba(0,0,0,0.28)' : tk.inset,
  backdropFilter: 'blur(12px)', WebkitBackdropFilter: 'blur(12px)',
  fontFamily: FONT_SANS, fontSize: 10, fontWeight: 700, letterSpacing: '0.2em', textTransform: 'uppercase', color: dark ? '#E7EAF0' : tk.textSoft }}>
  <span style={{ width: 6, height: 6, borderRadius: 9, background: color, boxShadow: `0 0 10px ${color}`, flexShrink: 0 }} />
  <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{children}</span>
</span>;

export const Index = ({ children, color }) => <span style={{ fontFamily: FONT_MONO, fontSize: 10, letterSpacing: '0.24em', color, whiteSpace: 'nowrap' }}>{children}</span>;

export const Eyebrow = ({ color, children, testId }) => <p data-testid={testId} style={{ margin: 0, fontFamily: FONT_SANS, fontSize: 10, fontWeight: 700, letterSpacing: '0.24em', textTransform: 'uppercase', color }}>{children}</p>;

export const Ring = ({ pct, color, track, label, text, testId, sub = 'checked', size = 84 }) => {
  const r = (size - 8) / 2, c = 2 * Math.PI * r, p = Math.max(0, Math.min(100, pct ?? 0));
  return <div data-testid={testId} style={{ position: 'relative', width: size, height: size, flexShrink: 0 }}>
    <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }} aria-hidden="true">
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={track} strokeWidth="5" />
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth="5" strokeLinecap="round"
        strokeDasharray={c} strokeDashoffset={c * (1 - p / 100)} style={{ transition: 'stroke-dashoffset 1s cubic-bezier(.2,.7,.2,1)', filter: `drop-shadow(0 0 6px ${color}66)` }} />
    </svg>
    <div style={{ position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', fontFamily: FONT_SANS }}>
      <span style={{ fontSize: 17, fontWeight: 800, color: text, lineHeight: 1, letterSpacing: '-0.02em' }}>{label}</span>
      <span style={{ fontSize: 9, color: text, opacity: 0.78, marginTop: 3 }}>{sub}</span>
    </div>
  </div>;
};

export const StatStrip = ({ cells, tk, testId }) => <div data-testid={testId} style={{
  display: 'grid', gridTemplateColumns: `repeat(${cells.length}, minmax(0, 1fr))`, borderRadius: 16,
  border: `1px solid ${tk.borderSoft}`, background: tk.inset, overflow: 'hidden' }}>
  {cells.map(([value, label, color], i) => <div key={label} style={{ padding: '12px 8px', textAlign: 'center', minWidth: 0, borderLeft: i ? `1px solid ${tk.border}` : 'none' }}>
    <p style={{ margin: 0, fontFamily: FONT_SANS, fontSize: 14, fontWeight: 800, color: color || tk.text, letterSpacing: '-0.01em', fontVariantNumeric: 'tabular-nums', overflowWrap: 'anywhere' }}>{value}</p>
    <p style={{ margin: '3px 0 0', fontFamily: FONT_SANS, fontSize: 10, color: tk.muted }}>{label}</p>
  </div>)}
</div>;

export const Panel = ({ tk, children, style, testId, ...rest }) => <div data-testid={testId} {...rest} style={{ backdropFilter: tk.blur, WebkitBackdropFilter: tk.blur,
  background: tk.panel, border: `1px solid ${tk.borderSoft}`, borderRadius: 26, boxShadow: tk.soft, minWidth: 0, ...style }}>{children}</div>;

export const PanelTitle = ({ tk, color, children, right }) => <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, marginBottom: 14 }}>
  <p style={{ margin: 0, display: 'flex', alignItems: 'center', gap: 8, fontFamily: FONT_SANS, fontSize: 10, fontWeight: 700, letterSpacing: '0.24em', textTransform: 'uppercase', color: tk.muted }}>
    {color && <span style={{ width: 6, height: 6, borderRadius: 9, background: color }} />}{children}</p>{right}
</div>;

export const SectionHead = ({ tk, children, right, testId }) => <div data-testid={testId} style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', gap: 12, margin: '6px 2px 14px' }}>
  <p style={{ margin: 0, fontFamily: FONT_SANS, fontSize: 11, fontWeight: 700, letterSpacing: '0.28em', textTransform: 'uppercase', color: tk.muted }}>{children}</p>
  {right && <span style={{ fontFamily: FONT_SANS, fontSize: 11, color: tk.faint }}>{right}</span>}
</div>;

export const ModeToggle = ({ mode, onToggle, tk }) => <button type="button" onClick={onToggle} data-testid="home-theme-toggle"
  aria-label={mode === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'} title={mode === 'dark' ? 'Light mode' : 'Dark mode'}
  className="sp-press lg-drop-host hp-switch" style={{ display: 'inline-flex', alignItems: 'center', gap: 4, padding: 4, borderRadius: 999, border: `1px solid ${tk.borderSoft}`, background: tk.inset, cursor: 'pointer' }}>
  {[['dark', Moon], ['light', Sun]].map(([key, Icon]) => <span key={key} data-testid={`home-theme-${key}`} data-drop-on={mode === key ? 'true' : undefined} style={{
    display: 'inline-flex', alignItems: 'center', justifyContent: 'center', width: 30, height: 30, borderRadius: 999,
    color: mode === key ? tk.chipActiveText : tk.muted, transition: 'color .3s ease' }}><Icon style={{ width: 14, height: 14 }} /></span>)}
  <Droplet active={mode} testId="home-theme-droplet" />
</button>;

export const LENS = 'inset 0 1px 1px rgba(255,255,255,.7), inset 3px 0 4px -2px rgba(56,189,248,.55), inset -3px 0 4px -2px rgba(244,114,182,.5), 0 6px 16px -8px rgba(0,0,0,.55)';   // chosen chip = a clear glass lens; in a droplet track the sliding droplet draws it
const CHIP = { '': ['border', 'chipBg', 'textSoft', 'none'], On: ['chipActiveBg', 'chipActiveBg', 'chipActiveText', LENS], drop: [null, null, 'textSoft', 'none'], dropOn: [null, null, 'text', 'none'] };
export const GhostButton = ({ tk, active, drop, children, ...rest }) => {
  const [line, fill, ink, shadow] = CHIP[`${drop ? 'drop' : ''}${active ? 'On' : ''}`];
  return <button type="button" {...rest} data-drop-on={drop && active ? 'true' : undefined} className="sp-press" style={{
    display: 'inline-flex', alignItems: 'center', gap: 6, padding: '9px 16px', borderRadius: 999, cursor: 'pointer', fontFamily: FONT_SANS, fontSize: 12, fontWeight: active ? 800 : 700, whiteSpace: 'nowrap',
    border: `1px solid ${line ? tk[line] : 'transparent'}`, background: fill ? tk[fill] : 'transparent', color: tk[ink], boxShadow: shadow, backdropFilter: drop ? 'none' : tk.blur, transition: 'background-color .25s ease, color .25s ease, border-color .25s ease' }}>{children}</button>;
};

// Page-scoped CSS: fonts smoothing, press feedback, reduced motion.
export const HomeStyles = () => <style>{`
  .sp-home, .sp-home * { -webkit-font-smoothing: antialiased; }
  .sp-bleed { margin: -24px; } @media (max-width: 1023px) { .sp-bleed { margin: -12px; } } @media (max-width: 480px) { .sp-bleed { margin: -8px; } }
  .sp-press { transition: transform .18s ease; } .sp-press:active { transform: scale(0.97); } .sp-qa { transition: transform .25s ease, border-color .25s ease; } .sp-qa:hover { transform: translateX(3px); }
  .sp-lift { transition: transform .35s cubic-bezier(.2,.7,.2,1), box-shadow .35s ease, border-color .35s ease; }
  .sp-rise { animation: spRise .7s cubic-bezier(.2,.7,.2,1) both; }
  @keyframes spRise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
  @keyframes spShimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }
  @media (prefers-reduced-motion: reduce) { .sp-rise, .sp-sheen, .sp-lift { animation: none !important; transition: none !important; } }
`}</style>;
