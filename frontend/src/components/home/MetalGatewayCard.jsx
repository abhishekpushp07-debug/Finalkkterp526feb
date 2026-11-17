import React from 'react';
import { ChevronRight } from 'lucide-react';
import { brushedMetal, CHROME_TEXT, FONT_SANS, FONT_SERIF } from './homeTheme';
import { activate, DotPill, Sheen, useGlow } from './HomeKit';

// Elite brushed-metal gateway card (Current Status / Company Insights on Home).
export const MetalGatewayCard = ({ testId, accent, pill, kicker, value, label, sub, cta, no, total, onClick, delay = 0 }) => {
  const [on, glow] = useGlow();
  const [hex, rgb] = accent;
  return <article role="button" tabIndex={0} onClick={onClick} onKeyDown={e => activate(e, onClick)} data-testid={testId} {...glow}
    className="sp-lift sp-rise" style={{
      position: 'relative', overflow: 'hidden', minWidth: 0, minHeight: 300, cursor: 'pointer', borderRadius: 26, padding: '22px 24px',
      display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 22,
      background: brushedMetal(rgb), border: `1px solid ${on ? 'rgba(255,255,255,0.22)' : 'rgba(255,255,255,0.09)'}`,
      boxShadow: `inset 0 1px 0 rgba(255,255,255,0.12), inset 0 -1px 0 rgba(0,0,0,0.6), 0 34px 60px -34px rgba(0,0,0,0.95)${on ? `, 0 24px 50px -30px rgba(${rgb},0.6)` : ''}`,
      transform: on ? 'translateY(-3px)' : 'none', animationDelay: `${delay}ms`, fontFamily: FONT_SANS }}>
    <Sheen on={on} strength={0.16} />
    <div style={{ position: 'relative', zIndex: 2, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10 }}>
      <DotPill color={hex} dark>{pill}</DotPill>
      <span style={{ fontFamily: FONT_SERIF, fontSize: 13, letterSpacing: '0.5em', color: 'rgba(231,234,240,0.55)' }}>{kicker}</span>
    </div>
    <div style={{ position: 'relative', zIndex: 2, minWidth: 0 }}>
      <p data-testid={`${testId}-value`} style={{ margin: 0, fontFamily: FONT_SERIF, fontWeight: 600, fontSize: 'clamp(30px, 3.2vw, 44px)', lineHeight: 1.02,
        letterSpacing: '0.01em', fontVariantNumeric: 'lining-nums', overflowWrap: 'anywhere', whiteSpace: 'normal', ...CHROME_TEXT }}>{value}</p>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginTop: 14 }}>
        <span style={{ width: 28, height: 1.5, background: hex, boxShadow: `0 0 8px ${hex}`, flexShrink: 0 }} />
        <span style={{ fontSize: 10, fontWeight: 700, letterSpacing: '0.34em', textTransform: 'uppercase', color: hex, overflowWrap: 'anywhere' }}>{sub}</span>
      </div>
    </div>
    <div style={{ position: 'relative', zIndex: 2, display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', gap: 12 }}>
      <div style={{ minWidth: 0 }}>
        <p data-testid={`${testId}-label`} style={{ margin: 0, fontSize: 15, fontWeight: 600, letterSpacing: '0.16em', fontVariant: 'all-small-caps', color: '#E7EAF0' }}>{label}</p>
        <span data-testid={`${testId}-cta`} style={{ marginTop: 10, display: 'inline-flex', alignItems: 'center', gap: 4, padding: '8px 14px', borderRadius: 999,
          border: '1px solid rgba(255,255,255,0.22)', background: on ? 'rgba(255,255,255,0.10)' : 'rgba(255,255,255,0.04)', color: '#F5F7FB',
          fontSize: 12, fontWeight: 700, transition: 'background-color .3s ease' }}>{cta}<ChevronRight style={{ width: 14, height: 14 }} /></span>
      </div>
      <p style={{ margin: 0, fontFamily: FONT_SERIF, color: hex, whiteSpace: 'nowrap', lineHeight: 1 }}>
        <span style={{ fontSize: 15 }}>№ </span><span style={{ fontSize: 34, fontWeight: 600 }}>{no}</span><span style={{ fontSize: 15 }}> / {total}</span></p>
    </div>
  </article>;
};
