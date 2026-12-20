import React from 'react';
import { ArrowUpRight, ChevronRight } from 'lucide-react';
import { FONT_SANS } from './homeTheme';
import { Dew } from '../ui/Dew';
import { activate, DotPill, Eyebrow, Index, Ring, Sheen, StatStrip, useGlow } from './HomeKit';

// Home module card (soft glass, two droplets on the top rim): pill + №, status eyebrow, headline figure, checked ring, 3-cell strip, footnote + chip, CTA.
export const HomeKpiCard = ({ tk, accent, testId, name, index, eyebrow, eyebrowColor, value, label, ring, icon: Icon,
  cells, footnote, chip, cta, onClick, flip, delay = 0 }) => {
  const [on, glow] = useGlow();
  const [hex, rgb] = accent;
  const dark = tk.mode === 'dark';
  const tint = `linear-gradient(${flip ? '330deg' : '150deg'}, rgba(${rgb},${dark ? 0.24 : 0.12}) 0%, rgba(${rgb},${dark ? 0.07 : 0.035}) 30%, rgba(${rgb},0) 58%)`;
  return <article role="button" tabIndex={0} onClick={onClick} onKeyDown={e => activate(e, onClick)} data-testid={testId} {...glow}
    className="sp-lift sp-rise lg-card" style={{ backdropFilter: tk.blur, WebkitBackdropFilter: tk.blur,
      position: 'relative', overflow: 'hidden', minWidth: 0, cursor: 'pointer', borderRadius: 28, padding: '22px 22px 20px',
      background: `radial-gradient(42% 5px at 50% 0, rgba(255,255,255,${dark ? 0.7 : 0.95}), transparent), ${tint}, ${tk.surface}`, border: `1px solid ${on ? `rgba(${rgb},0.4)` : `rgba(${rgb},${dark ? 0.12 : 0.1})`}`,
      boxShadow: on ? `0 32px 64px -28px rgba(${rgb},0.5), ${tk.soft}` : `0 18px 40px -30px rgba(${rgb},${dark ? 0.45 : 0.3}), ${tk.soft}`,
      transform: on ? 'translateY(-3px)' : 'none', animationDelay: `${delay}ms`, fontFamily: FONT_SANS }}>
    <Sheen on={on} strength={dark ? 0.07 : 0.35} /><Dew drops={[['92%', '7px', 9], ['88%', '4px', 4]]} />
    <div style={{ position: 'relative', zIndex: 2 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
        <DotPill color={hex} tk={tk}>{name}</DotPill>
        <Index color={tk.textSoft}>NO. {index}</Index>
      </div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 14, marginTop: 22 }}>
        <div style={{ minWidth: 0 }}>
          <Eyebrow color={eyebrowColor || hex} testId={`${testId}-status`}>{eyebrow}</Eyebrow>
          <p data-testid={`${testId}-value`} style={{ margin: '8px 0 4px', fontSize: 30, fontWeight: 800, color: tk.text, letterSpacing: '-0.03em', lineHeight: 1.05, fontVariantNumeric: 'tabular-nums', overflowWrap: 'anywhere', whiteSpace: 'normal' }}>{value}</p>
          <p data-testid={`${testId}-label`} style={{ margin: 0, fontSize: 13, fontWeight: 600, color: tk.muted }}>{label}</p>
        </div>
        {ring ? <Ring pct={ring.pct} label={`${ring.pct}%`} color={hex} track={dark ? 'rgba(255,255,255,0.08)' : 'rgba(15,23,42,0.07)'} text={tk.text} testId={`${testId}-ring`} />
          : Icon && <span style={{ width: 84, height: 84, borderRadius: 999, flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center',
            border: `5px solid rgba(${rgb},0.85)`, boxShadow: `0 0 18px rgba(${rgb},0.35)` }}><Icon style={{ width: 24, height: 24, color: tk.text }} /></span>}
      </div>
      <div style={{ marginTop: 20 }}><StatStrip cells={cells} tk={tk} testId={`${testId}-strip`} /></div><div style={{ height: 1, background: tk.borderSoft, margin: '18px 0 14px' }} />
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, minHeight: 30 }}>
        <p style={{ margin: 0, fontSize: 12, color: tk.muted, minWidth: 0, overflowWrap: 'anywhere' }}>{footnote}</p>
        {chip && <button type="button" data-testid={chip.testId} className="sp-press" disabled={!chip.onClick}
          onClick={e => { e.stopPropagation(); chip.onClick?.(); }} style={{
            flexShrink: 0, padding: '6px 12px', borderRadius: 999, border: `1px solid ${chip.color ? `${chip.color}66` : tk.borderHi}`, background: 'transparent',
            color: chip.color || tk.textSoft, fontFamily: FONT_SANS, fontSize: 10, fontWeight: 800, letterSpacing: '0.2em', textTransform: 'uppercase',
            cursor: chip.onClick ? 'pointer' : 'default', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
          {chip.text}{chip.onClick && <ArrowUpRight style={{ width: 11, height: 11 }} />}</button>}
      </div>
      <div data-testid={`${testId}-cta`} style={{
        marginTop: 16, height: 48, borderRadius: 16, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 4,
        background: `linear-gradient(180deg, rgba(255,255,255,0.32), rgba(255,255,255,0) 52%), ${hex}`, color: '#fff', textShadow: '0 1px 1px rgba(0,0,0,0.22)',
        fontSize: 14, fontWeight: 700, boxShadow: `inset 0 1px 1px rgba(255,255,255,0.55), inset 0 -2px 4px rgba(0,0,0,0.16), 0 12px 24px -12px rgba(${rgb},0.8)`,
        filter: on ? 'brightness(1.08)' : 'none', transition: 'filter .3s ease' }}>{cta}<ChevronRight style={{ width: 15, height: 15 }} /></div>
    </div>
  </article>;
};
