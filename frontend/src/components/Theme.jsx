/**
 * Site Pe — Shared Theme Components
 * Matches the "inside Company Report" premium design system exactly.
 * Use these across all pages for visual consistency.
 */
import React, { useState } from 'react';

// ── Palette ───────────────────────────────────────────────────────────────────
export const PALETTE = [
  { accent: '#0d9488', shadow: '13,148,136',  bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1,#d1fae5)' },   // teal
  { accent: '#7c3aed', shadow: '124,58,237',  bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe,#ddd6fe)' },   // violet
  { accent: '#ea580c', shadow: '234,88,12',   bg: 'linear-gradient(145deg,#fff7ed,#fed7aa,#fef3c7)' },   // orange
  { accent: '#059669', shadow: '5,150,105',   bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7,#d1fae5)' },   // emerald
  { accent: '#e11d48', shadow: '225,29,72',   bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6,#fce7f3)' },   // rose
  { accent: '#ca8a04', shadow: '202,138,4',   bg: 'linear-gradient(145deg,#fefce8,#fef9c3,#fde68a)' },   // yellow
  { accent: '#0891b2', shadow: '8,145,178',   bg: 'linear-gradient(145deg,#f0f9ff,#e0f2fe,#bae6fd)' },   // cyan
  { accent: '#9333ea', shadow: '147,51,234',  bg: 'linear-gradient(145deg,#fdf4ff,#fae8ff,#ede9fe)' },   // purple
  { accent: '#0284c7', shadow: '2,132,199',   bg: 'linear-gradient(145deg,#eff6ff,#dbeafe,#e0e7ff)' },   // blue
  { accent: '#16a34a', shadow: '22,163,74',   bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7,#bbf7d0)' },   // green
];

// Header card — white with subtle teal
export const HEADER_CARD = {
  bg: 'linear-gradient(145deg,#ffffff,#f8fafc)',
  accent: '#0d9488',
  shadow: '13,148,136',
};

// Page background
export const PAGE_BG = 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)';

// Deep purple for totals
export const DEEP_PURPLE = 'linear-gradient(135deg,#1e1b4b,#312e81)';

// ── FloatCard ─────────────────────────────────────────────────────────────────
export const FloatCard = ({ children, bg, accent, shadow, style = {}, onClick, className = '', ...rest }) => {
  const [hovered, setHovered] = useState(false);
  return (
    <div
      onClick={onClick}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      className={className}
      {...rest}
      style={{
        background: bg || HEADER_CARD.bg,
        borderRadius: 16,
        borderTop: '1.5px solid rgba(255,255,255,0.9)',
        borderLeft: '1px solid rgba(255,255,255,0.7)',
        borderRight: '1px solid rgba(255,255,255,0.3)',
        borderBottom: `3px solid rgba(${shadow || HEADER_CARD.shadow},0.22)`,
        boxShadow: hovered
          ? `0 4px 8px rgba(${shadow || HEADER_CARD.shadow},0.13),0 16px 36px rgba(${shadow || HEADER_CARD.shadow},0.20),0 32px 64px rgba(${shadow || HEADER_CARD.shadow},0.12),0 1px 0 rgba(255,255,255,0.9) inset`
          : `0 2px 4px rgba(${shadow || HEADER_CARD.shadow},0.10),0 8px 20px rgba(${shadow || HEADER_CARD.shadow},0.14),0 20px 48px rgba(${shadow || HEADER_CARD.shadow},0.10),0 1px 0 rgba(255,255,255,0.9) inset`,
        transition: 'transform 0.22s cubic-bezier(.4,0,.2,1), box-shadow 0.22s',
        transform: hovered && onClick ? 'translateY(-2px)' : 'none',
        overflow: 'hidden',
        cursor: onClick ? 'pointer' : 'default',
        ...style,
      }}
    >
      {children}
    </div>
  );
};

// ── SectionLabel ──────────────────────────────────────────────────────────────
export const SectionLabel = ({ text, className = '' }) => (
  <p className={className} style={{
    fontSize: 11, fontWeight: 800, color: '#94a3b8',
    letterSpacing: '0.12em', textTransform: 'uppercase',
    marginBottom: 16, marginTop: 4,
  }}>
    {text}
  </p>
);

// ── PageWrapper — replaces className="-m-4 sm:-m-6 min-h-screen" pattern ──
export const PageWrapper = ({ children, style = {} }) => (
  <div
    className="-m-4 sm:-m-6 min-h-screen"
    style={{ background: PAGE_BG, ...style }}
  >
    <div className="max-w-2xl mx-auto px-4 py-6 space-y-6">
      {children}
    </div>
  </div>
);

// ── PageWrapperWide — for wider report/list pages ──────────────────────────
export const PageWrapperWide = ({ children, style = {}, inset = false, wide = false, ...props }) => (
  <div
    {...props}
    className={inset ? 'min-h-screen min-w-0 max-w-full' : '-m-4 sm:-m-6 min-h-screen'}
    style={{ background: PAGE_BG, ...style }}
  >
    <div className={`${wide ? 'max-w-[1600px]' : 'max-w-5xl'} mx-auto px-4 py-6 space-y-6`}>
      {children}
    </div>
  </div>
);

// ── KpiCard — numbered card matching 40-point analysis style ──────────────
export const KpiCard = ({ no, label, value, accent, shadow, bg, onClick, hint = 'Tap for details →' }) => {
  return (
    <FloatCard bg={bg} accent={accent} shadow={shadow} onClick={onClick} style={{ cursor: onClick ? 'pointer' : 'default' }}>
      <div style={{ padding: '14px' }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 6, marginBottom: 10 }}>
          <p style={{ fontSize: 10, fontWeight: 600, color: '#475569', lineHeight: 1.4, flex: 1 }}>{label}</p>
          {no !== undefined && (
            <span style={{
              flexShrink: 0, minWidth: 20, height: 20, borderRadius: 6, padding: '0 5px',
              background: accent, color: '#fff', fontSize: 9, fontWeight: 900,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              boxShadow: `0 2px 6px rgba(${shadow},0.35)`,
            }}>{no}</span>
          )}
        </div>
        <p style={{ fontSize: 16, fontWeight: 900, color: accent, letterSpacing: '-0.02em', lineHeight: 1 }}>{value}</p>
        {onClick && <p style={{ fontSize: 9, color: `rgba(${shadow},0.5)`, marginTop: 6, fontWeight: 600 }}>{hint}</p>}
      </div>
    </FloatCard>
  );
};

// ── StatTile — compact metric tile for headers ─────────────────────────────
export const StatTile = ({ label, value, color, shadow }) => (
  <div style={{
    padding: '12px 14px', borderRadius: 12,
    background: `rgba(${shadow},0.05)`,
    border: `1px solid rgba(${shadow},0.12)`,
    boxShadow: `0 2px 8px rgba(${shadow},0.08), 0 1px 0 rgba(255,255,255,0.9) inset`,
  }}>
    <p style={{ fontSize: 9, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 4 }}>{label}</p>
    <p style={{ fontSize: 17, fontWeight: 900, color, letterSpacing: '-0.02em', margin: 0 }}>{value}</p>
  </div>
);

// ── ReportCard — card for a report link in hubs ───────────────────────────
export const ReportCard = ({ icon: Icon, title, description, accent, shadow, bg, onClick, badge }) => (
  <FloatCard bg={bg} accent={accent} shadow={shadow} onClick={onClick}>
    <div style={{ padding: '14px 16px' }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10 }}>
        {Icon && (
          <div style={{
            width: 36, height: 36, borderRadius: 10, flexShrink: 0,
            background: `linear-gradient(135deg,${accent},rgba(${shadow},0.8))`,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            boxShadow: `0 4px 10px rgba(${shadow},0.25)`,
          }}>
            <Icon style={{ width: 16, height: 16, color: '#fff' }} />
          </div>
        )}
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6 }}>
            <p style={{ fontSize: 12, fontWeight: 800, color: '#0f172a', margin: 0, lineHeight: 1.3 }}>{title}</p>
            {badge && <span style={{ fontSize: 9, fontWeight: 800, padding: '1px 7px', borderRadius: 20, background: `rgba(${shadow},0.1)`, color: accent, flexShrink: 0 }}>{badge}</span>}
          </div>
          {description && <p style={{ fontSize: 10, color: '#94a3b8', margin: '3px 0 0', lineHeight: 1.4 }}>{description}</p>}
        </div>
      </div>
    </div>
  </FloatCard>
);

// ── TableCard — premium table container ───────────────────────────────────
export const TableCard = ({ children, shadow = HEADER_CARD.shadow }) => (
  <div style={{
    background: '#fff',
    borderRadius: 16,
    borderTop: '1.5px solid rgba(255,255,255,0.9)',
    borderBottom: `3px solid rgba(${shadow},0.12)`,
    boxShadow: `0 2px 4px rgba(${shadow},0.08),0 8px 20px rgba(${shadow},0.10)`,
    overflow: 'hidden',
  }}>
    {children}
  </div>
);

// ── PremiumTable — table with sticky header ────────────────────────────────
export const PremiumTableHeader = ({ columns, accent = '#0d9488', shadow = '13,148,136' }) => (
  <thead>
    <tr style={{ background: `linear-gradient(90deg,rgba(${shadow},0.07),rgba(${shadow},0.04))` }}>
      {columns.map((col, i) => (
        <th key={i} style={{
          padding: '10px 14px', fontSize: 9, fontWeight: 800, color: accent,
          textTransform: 'uppercase', letterSpacing: '0.12em',
          textAlign: col.right ? 'right' : 'left',
          borderBottom: `2px solid rgba(${shadow},0.12)`,
          whiteSpace: 'nowrap',
        }}>
          {col.label || col}
        </th>
      ))}
    </tr>
  </thead>
);

// ── SectionHeader — card header band ─────────────────────────────────────
export const SectionHeader = ({ icon: Icon, title, subtitle, accent, shadow, extra }) => (
  <div style={{
    padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between',
    borderBottom: `1px solid rgba(${shadow},0.1)`,
  }}>
    <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
      {Icon && (
        <div style={{
          width: 40, height: 40, borderRadius: 12, flexShrink: 0,
          background: `linear-gradient(135deg,${accent},rgba(${shadow},0.8))`,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          boxShadow: `0 4px 14px rgba(${shadow},0.3)`,
        }}>
          <Icon style={{ width: 18, height: 18, color: '#fff' }} />
        </div>
      )}
      <div>
        <p style={{ fontSize: 16, fontWeight: 900, color: '#0f172a', margin: 0 }}>{title}</p>
        {subtitle && <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{subtitle}</p>}
      </div>
    </div>
    {extra && <div>{extra}</div>}
  </div>
);

export default FloatCard;
