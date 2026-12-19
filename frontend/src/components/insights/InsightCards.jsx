import React from 'react';
import { ChevronRight } from 'lucide-react';
import { brushedMetal, CHROME_TEXT, FONT_SANS, FONT_SERIF, hexRgb, ROSE_CHROME_TEXT } from '../home/homeTheme';
import { activate, DotPill, Sheen, useGlow } from '../home/HomeKit';

const GLYPH = { currency: '₹', percent: '%', number: '#', count: '#' };

const Foot = ({ no, color }) => <p style={{ margin: 0, display: 'flex', alignItems: 'center', gap: 4, fontFamily: FONT_SANS, fontSize: 9, fontWeight: 700,
  letterSpacing: '0.24em', textTransform: 'uppercase', color }}>#{no} · tap for details<ChevronRight style={{ width: 11, height: 11 }} /></p>;

// Summary KPIs: Elite charcoal brushed metal, chrome serif figure, accent rule + spaced caption.
export const EliteMetalCard = React.memo(({ kpi, theme, value, onCardClick, delay = 0 }) => {
  const [on, glow] = useGlow();
  const rgb = hexRgb(theme.accent);
  const negative = ['currency', 'percent'].includes(kpi.type) && kpi.value < 0;
  return <article data-testid={`insight-card-${kpi.no}`} role="button" tabIndex={0} onClick={() => onCardClick?.(kpi)} onKeyDown={e => activate(e, () => onCardClick?.(kpi))} {...glow}
    className="sp-lift sp-rise lg-card" style={{ backdropFilter: 'blur(20px) saturate(170%)', WebkitBackdropFilter: 'blur(20px) saturate(170%)',
      position: 'relative', overflow: 'hidden', minWidth: 0, minHeight: 208, cursor: 'pointer', borderRadius: 24, padding: '20px 22px 18px',
      display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: 18, background: brushedMetal(rgb),
      border: `1px solid ${on ? 'rgba(255,255,255,0.22)' : 'rgba(255,255,255,0.09)'}`,
      boxShadow: `inset 0 1px 0 rgba(255,255,255,0.12), inset 0 -1px 0 rgba(0,0,0,0.6), 0 30px 56px -32px rgba(0,0,0,0.95)${on ? `, 0 22px 46px -28px rgba(${rgb},0.65)` : ''}`,
      transform: on ? 'translateY(-3px)' : 'none', animationDelay: `${delay}ms` }}>
    <Sheen on={on} strength={0.17} />
    <div style={{ position: 'relative', zIndex: 2, display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
      <DotPill color={theme.accent} dark testId={`insight-card-${kpi.no}-group`}>{theme.cat}</DotPill>
      <span aria-hidden="true" className="lg-orb" style={{ '--tint': rgb, '--orb': '36px', fontFamily: FONT_SERIF }}><b>{GLYPH[kpi.type] || '·'}</b></span>
    </div>
    <div style={{ position: 'relative', zIndex: 2, minWidth: 0 }}>
      <p data-testid={`insight-card-${kpi.no}-value`} style={{ margin: 0, fontFamily: FONT_SERIF, fontWeight: 600, fontSize: 'clamp(30px, 2.7vw, 40px)', lineHeight: 1.02,
        fontVariantNumeric: 'lining-nums tabular-nums', overflowWrap: 'anywhere', whiteSpace: 'normal', ...(negative ? ROSE_CHROME_TEXT : CHROME_TEXT) }}>{value}</p>
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10, marginTop: 12 }}>
        <span style={{ width: 22, height: 1.5, marginTop: 6, background: theme.accent, boxShadow: `0 0 8px ${theme.accent}`, flexShrink: 0 }} />
        <span data-testid={`insight-card-${kpi.no}-label`} style={{ fontFamily: FONT_SANS, fontSize: 10, fontWeight: 700, letterSpacing: '0.26em', lineHeight: 1.6,
          textTransform: 'uppercase', color: `rgba(${rgb},1)`, filter: 'brightness(1.25)', overflowWrap: 'anywhere' }}>{kpi.label}</span>
      </div>
    </div>
    <div style={{ position: 'relative', zIndex: 2 }}><Foot no={kpi.no} color="rgba(231,234,240,0.5)" /></div>
  </article>;
});

// Other KPIs: quiet slate card tinted from its corner by the group accent.
export const SlateInsightCard = React.memo(({ kpi, theme, value, tk, Icon, onCardClick, delay = 0 }) => {
  const [on, glow] = useGlow();
  const rgb = hexRgb(theme.accent);
  const dark = tk.mode === 'dark';
  const negative = ['currency', 'percent'].includes(kpi.type) && kpi.value < 0;
  return <article data-testid={`insight-card-${kpi.no}`} role="button" tabIndex={0} onClick={() => onCardClick?.(kpi)} onKeyDown={e => activate(e, () => onCardClick?.(kpi))} {...glow}
    className="sp-lift sp-rise lg-card" style={{ backdropFilter: tk.blur, WebkitBackdropFilter: tk.blur,
      position: 'relative', overflow: 'hidden', minWidth: 0, cursor: 'pointer', borderRadius: 22, padding: '18px 18px 16px',
      background: `radial-gradient(42% 5px at 50% 0, rgba(255,255,255,${dark ? 0.7 : 0.95}), transparent), linear-gradient(150deg, rgba(${rgb},${dark ? 0.2 : 0.1}) 0%, rgba(${rgb},0) 56%), ${tk.surface}`,
      border: `1px solid ${on ? `rgba(${rgb},0.5)` : `rgba(${rgb},${dark ? 0.18 : 0.2})`}`,
      boxShadow: on ? `0 26px 50px -30px rgba(${rgb},0.6), ${tk.shadow}` : tk.shadow,
      transform: on ? 'translateY(-3px)' : 'none', animationDelay: `${delay}ms`, fontFamily: FONT_SANS }}>
    <Sheen on={on} strength={dark ? 0.06 : 0.3} />
    <div style={{ position: 'relative', zIndex: 2 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, marginBottom: 18 }}>
        <DotPill color={theme.accent} tk={tk} testId={`insight-card-${kpi.no}-group`}>{theme.cat}</DotPill>
        {Icon && <Icon color={theme.accent} size={24} />}
      </div>
      <p data-testid={`insight-card-${kpi.no}-value`} style={{ margin: 0, fontSize: 24, fontWeight: 800, letterSpacing: '-0.03em', lineHeight: 1.05,
        color: negative ? '#F0644F' : tk.text, fontVariantNumeric: 'tabular-nums', overflowWrap: 'anywhere', whiteSpace: 'normal' }}>{value}</p>
      <p data-testid={`insight-card-${kpi.no}-label`} style={{ margin: '6px 0 14px', fontSize: 12, fontWeight: 600, color: tk.muted, lineHeight: 1.4 }}>{kpi.label}</p>
      <Foot no={kpi.no} color={tk.faint} />
    </div>
  </article>;
});

export const InsightSkeleton = ({ metal, tk }) => <div style={{ minHeight: metal ? 208 : 150, borderRadius: metal ? 24 : 22, padding: 20,
  background: metal ? brushedMetal('79,124,255') : tk.surface, border: `1px solid ${metal ? 'rgba(255,255,255,0.08)' : tk.border}` }}>
  {[[110, 22, 999], ['55%', 30, 10], ['70%', 10, 6]].map(([w, h, r], i) => <div key={i} style={{ width: w, height: h, borderRadius: r, marginBottom: 16, backgroundSize: '200% 100%',
    animation: 'spShimmer 1.6s linear infinite', background: metal || tk.mode === 'dark' ? 'linear-gradient(90deg, rgba(255,255,255,0.04) 25%, rgba(255,255,255,0.1) 50%, rgba(255,255,255,0.04) 75%)' : 'linear-gradient(90deg, rgba(15,23,42,0.04) 25%, rgba(15,23,42,0.09) 50%, rgba(15,23,42,0.04) 75%)' }} />)}
</div>;
