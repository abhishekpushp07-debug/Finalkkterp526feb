import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import * as DialogPrimitive from '@radix-ui/react-dialog';
import { PAGE_BG } from '../components/Theme.jsx';

const API = process.env.REACT_APP_BACKEND_URL;

// ══════════════════════════════════════════════════════════════════════════════
// Company Insights — Real Part A KPIs from detailed-analysis endpoint
// Same metallic/abstract design language, real formulas + data
// ══════════════════════════════════════════════════════════════════════════════

// ── METALLIC PALETTES (locked) ──
const METAL = {
  gold:        { stops: ['#4b3700','#7a5c00','#d6b35a','#fff2c6','#d6b35a','#c89a2b','#4b3700'], rim: '#c89a2b', spec: 'rgba(255,242,198,0.22)' },
  silver:      { stops: ['#2b2b2b','#3c3c3c','#bfc6cf','#ffffff','#bfc6cf','#9aa3ad','#2b2b2b'], rim: '#9aa3ad', spec: 'rgba(255,255,255,0.25)' },
  rose:        { stops: ['#3a171b','#5a2b2f','#d7a0a6','#fff1f2','#d7a0a6','#b97b83','#3a171b'], rim: '#b97b83', spec: 'rgba(255,241,242,0.22)' },
  steel:       { stops: ['#0f141a','#1f2a33','#7f93a3','#f5fbff','#7f93a3','#556a79','#0f141a'], rim: '#556a79', spec: 'rgba(245,251,255,0.22)' },
  chrome_blue: { stops: ['#050a14','#0b1a3d','#3c7bd9','#e9f2ff','#3c7bd9','#1f4ea3','#050a14'], rim: '#1f4ea3', spec: 'rgba(233,242,255,0.22)' },
  emerald:     { stops: ['#02140c','#05311f','#2bbf87','#eafff6','#2bbf87','#159a68','#02140c'], rim: '#159a68', spec: 'rgba(234,255,246,0.22)' },
};
const MetallicDefs = ({ id, palette }) => (
  <defs>
    <linearGradient id={`mg-${id}`} x1="0" y1="0" x2="1" y2="1">
      {palette.stops.map((s, i) => <stop key={i} offset={`${(i / (palette.stops.length - 1)) * 100}%`} stopColor={s} />)}
    </linearGradient>
    <linearGradient id={`ms-${id}`} x1="0.2" y1="0" x2="0.5" y2="1">
      <stop offset="0%" stopColor="#fff" stopOpacity="0.30" />
      <stop offset="40%" stopColor="#fff" stopOpacity="0.08" />
      <stop offset="100%" stopColor="#fff" stopOpacity="0" />
    </linearGradient>
  </defs>
);

const IconATM = ({ metal, size = 36 }) => {
  const p = METAL[metal] || METAL.gold;
  const uid = `atm-${metal}`;
  return (
    <svg width={size} height={size} viewBox="0 0 36 36" fill="none">
      <MetallicDefs id={uid} palette={p} />
      <rect x="4" y="3" width="28" height="30" rx="4" fill={`url(#mg-${uid})`} stroke={p.rim} strokeWidth="0.8" />
      <rect x="4" y="3" width="28" height="30" rx="4" fill={`url(#ms-${uid})`} />
      <rect x="9" y="7" width="18" height="8" rx="2" fill={p.spec} stroke={p.rim} strokeWidth="0.5" />
      <rect x="10" y="18" width="16" height="1.2" rx="0.6" fill={p.rim} opacity="0.5" />
      {[[11,22],[17,22],[23,22],[11,26],[17,26],[23,26]].map(([cx,cy],i) =>
        <circle key={i} cx={cx} cy={cy} r="1.8" fill={p.rim} opacity="0.45" />
      )}
      <circle cx="27" cy="8" r="1.2" fill="#fff" opacity="0.18" />
    </svg>
  );
};

// ── ABSTRACT ICONS ──
const AbsSolidRing = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <circle cx="16" cy="16" r="12" stroke={color} strokeWidth="4" opacity="0.85" />
    <circle cx="16" cy="16" r="5" fill={color} opacity="0.35" />
  </svg>
);
const AbsStar5 = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <path d="M16 3 L19.5 12 L29 12.5 L22 19 L24 29 L16 24 L8 29 L10 19 L3 12.5 L12.5 12 Z" fill={color} opacity="0.82" />
  </svg>
);
const AbsRhombus = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <rect x="16" y="3" width="18" height="18" rx="2" transform="rotate(45 16 3)" fill={color} opacity="0.80" />
  </svg>
);
const AbsCube = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <path d="M16 4 L28 10 L28 22 L16 28 L4 22 L4 10 Z" fill={color} opacity="0.75" stroke={color} strokeWidth="0.5" />
    <path d="M4 10 L16 16 L28 10" stroke="#fff" strokeWidth="0.8" opacity="0.20" />
    <path d="M16 16 L16 28" stroke="#fff" strokeWidth="0.8" opacity="0.15" />
  </svg>
);
const AbsInfinity = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <path d="M10 16 C10 12 4 8 4 16 C4 24 10 20 16 16 C22 12 28 8 28 16 C28 24 22 20 16 16" stroke={color} strokeWidth="3.5" strokeLinecap="round" fill="none" opacity="0.82" />
  </svg>
);
const AbsSpark = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <path d="M16 2 L18 13 L29 16 L18 19 L16 30 L14 19 L3 16 L14 13 Z" fill={color} opacity="0.82" />
  </svg>
);
const AbsWave = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <path d="M3 20 C7 12 11 22 16 14 C21 6 25 20 29 12" stroke={color} strokeWidth="3" strokeLinecap="round" fill="none" opacity="0.80" />
    <path d="M3 24 C7 16 11 26 16 18 C21 10 25 24 29 16" stroke={color} strokeWidth="2" strokeLinecap="round" fill="none" opacity="0.40" />
  </svg>
);
const AbsTriStack = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <path d="M16 3 L26 17 L6 17 Z" fill={color} opacity="0.75" />
    <path d="M16 11 L26 25 L6 25 Z" fill={color} opacity="0.45" />
  </svg>
);
const ABS_ICONS = [AbsSolidRing, AbsStar5, AbsRhombus, AbsCube, AbsInfinity, AbsSpark, AbsWave, AbsTriStack];

// ══════════════════════════════════════════════════════════════════════════════
// GROUP → THEME MAPPING for Part A KPIs
// ══════════════════════════════════════════════════════════════════════════════

const GROUP_THEMES = {
  Revenue:    { bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7,#d1fae5)', accent: '#10B981', shadow: '5,150,105',   badge: '#059669', cat: 'REVENUE' },
  Bills:      { bg: 'linear-gradient(145deg,#f0f9ff,#e0f2fe,#bae6fd)', accent: '#0EA5E9', shadow: '2,132,199',   badge: '#0284C7', cat: 'BILLS' },
  Payments:   { bg: 'linear-gradient(145deg,#eef2ff,#e0e7ff,#c7d2fe)', accent: '#6366F1', shadow: '79,70,229',   badge: '#4F46E5', cat: 'PAYMENTS' },
  Cost:       { bg: 'linear-gradient(145deg,#fef2f2,#fecaca,#fecdd3)', accent: '#EF4444', shadow: '220,38,38',   badge: '#DC2626', cat: 'COST' },
  Profit:     { bg: 'linear-gradient(145deg,#fffbeb,#fef3c7,#fde68a)', accent: '#F59E0B', shadow: '217,119,6',   badge: '#D97706', cat: 'PROFIT' },
  Dues:       { bg: 'linear-gradient(145deg,#fff7ed,#fed7aa,#fdba74)', accent: '#F97316', shadow: '194,65,12',   badge: '#C2410C', cat: 'DUES' },
  Salary:     { bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe,#ddd6fe)', accent: '#8B5CF6', shadow: '124,58,237',  badge: '#7C3AED', cat: 'SALARY' },
  Analysis:   { bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1,#99f6e4)', accent: '#14B8A6', shadow: '13,148,136',  badge: '#0D9488', cat: 'ANALYSIS' },
  Finance:    { bg: 'linear-gradient(145deg,#eff6ff,#dbeafe,#bfdbfe)', accent: '#3B82F6', shadow: '37,99,235',   badge: '#2563EB', cat: 'FINANCE' },
  Income:     { bg: 'linear-gradient(145deg,#ecfdf5,#d1fae5,#a7f3d0)', accent: '#10B981', shadow: '4,120,87',    badge: '#047857', cat: 'INCOME' },
  Materials:  { bg: 'linear-gradient(145deg,#f8fafc,#f1f5f9,#e2e8f0)', accent: '#64748B', shadow: '71,85,105',   badge: '#475569', cat: 'MATERIALS' },
  Suppliers:  { bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6,#fecdd3)', accent: '#F43F5E', shadow: '190,18,60',   badge: '#BE123C', cat: 'SUPPLIERS' },
  Parties:    { bg: 'linear-gradient(145deg,#fdf4ff,#fae8ff,#f5d0fe)', accent: '#D946EF', shadow: '168,34,191',  badge: '#A21CAF', cat: 'PARTIES' },
  Expense:    { bg: 'linear-gradient(145deg,#fff7ed,#fed7aa,#fef3c7)', accent: '#F97316', shadow: '194,65,12',   badge: '#C2410C', cat: 'EXPENSE' },
  Loans:      { bg: 'linear-gradient(145deg,#fdf4ff,#fae8ff,#f5d0fe)', accent: '#D946EF', shadow: '168,34,191',  badge: '#A21CAF', cat: 'LOANS' },
  'Current Reports': { bg: 'linear-gradient(145deg,#f0f9ff,#e0f2fe,#bae6fd)', accent: '#0EA5E9', shadow: '2,132,199', badge: '#0284C7', cat: 'REPORTS' },
};
const DEFAULT_THEME = { bg: 'linear-gradient(145deg,#f8fafc,#f1f5f9,#e2e8f0)', accent: '#64748B', shadow: '100,116,139', badge: '#475569', cat: 'KPI' };

// Metallic card metals per group (for summary sections)
const GROUP_METALS = {
  Revenue: 'gold', Bills: 'chrome_blue', Payments: 'silver',
  Cost: 'rose_gold', Profit: 'gold', Dues: 'rose_gold',
  Salary: 'lavender', Analysis: 'emerald', Finance: 'chrome_blue',
  Income: 'emerald', Materials: 'silver', Suppliers: 'rose_gold',
  Parties: 'lavender', Expense: 'champagne', Loans: 'lavender',
};

// Credit card surface metals (same as original)
const CARD_METAL = {
  gold: {
    base: '#c5a028',
    bg: `linear-gradient(175deg, rgba(255,255,255,0.18) 0%, transparent 35%, rgba(255,255,255,0.06) 50%, transparent 65%, rgba(255,255,255,0.12) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.08) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #e8c84a 0%, #d4a821 25%, #a37b10 50%, #d4a821 75%, #f0d860 100%)`,
    text: '#fff9e0', textShadow: '0 1px 2px rgba(120,80,0,0.6)', badgeBg: 'rgba(255,249,224,0.18)', badgeText: '#fff9e0',
    chipBg: 'linear-gradient(135deg, #d4a821 0%, #f0d860 40%, #d4a821 70%, #a37b10 100%)',
    chipRim: 'rgba(120,80,0,0.4)', shadow: '160,120,20', border: '1px solid rgba(255,249,224,0.25)',
  },
  rose_gold: {
    base: '#b07060',
    bg: `linear-gradient(175deg, rgba(255,255,255,0.15) 0%, transparent 30%, rgba(255,255,255,0.05) 50%, transparent 70%, rgba(255,255,255,0.10) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.06) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #e8b4a0 0%, #c07860 25%, #8b4835 50%, #c07860 75%, #e8c0b0 100%)`,
    text: '#fff1ee', textShadow: '0 1px 2px rgba(80,30,20,0.5)', badgeBg: 'rgba(255,241,238,0.18)', badgeText: '#fff1ee',
    chipBg: 'linear-gradient(135deg, #c07860, #e8b4a0 40%, #c07860 70%, #8b4835)',
    chipRim: 'rgba(80,30,20,0.4)', shadow: '180,100,80', border: '1px solid rgba(255,241,238,0.25)',
  },
  champagne: {
    base: '#d4b896',
    bg: `linear-gradient(175deg, rgba(255,255,255,0.28) 0%, transparent 30%, rgba(255,255,255,0.10) 50%, transparent 70%, rgba(255,255,255,0.20) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.09) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #f0dcc0 0%, #d4b896 25%, #b89870 50%, #d4b896 75%, #f0e4d0 100%)`,
    text: '#3a2800', textShadow: '0 1px 1px rgba(255,220,170,0.4)', badgeBg: 'rgba(60,40,0,0.12)', badgeText: '#5a3800',
    chipBg: 'linear-gradient(135deg, #d4b896, #f0dcc0 40%, #d4b896 70%, #b89870)',
    chipRim: 'rgba(120,80,40,0.25)', shadow: '180,150,110', border: '1px solid rgba(255,255,255,0.35)',
  },
  lavender: {
    base: '#a090c0',
    bg: `linear-gradient(175deg, rgba(255,255,255,0.22) 0%, transparent 30%, rgba(255,255,255,0.08) 50%, transparent 70%, rgba(255,255,255,0.16) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.07) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #c8b8e0 0%, #a090c0 25%, #7868a0 50%, #a090c0 75%, #d8c8f0 100%)`,
    text: '#1a1030', textShadow: '0 1px 1px rgba(200,180,230,0.4)', badgeBg: 'rgba(30,20,50,0.12)', badgeText: '#3a2860',
    chipBg: 'linear-gradient(135deg, #a090c0, #c8b8e0 40%, #a090c0 70%, #7868a0)',
    chipRim: 'rgba(60,40,80,0.25)', shadow: '140,120,180', border: '1px solid rgba(255,255,255,0.35)',
  },
  silver: {
    base: '#a0a8b0',
    bg: `linear-gradient(175deg, rgba(255,255,255,0.25) 0%, transparent 30%, rgba(255,255,255,0.08) 50%, transparent 70%, rgba(255,255,255,0.15) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.07) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #d8dde3 0%, #b8c0c8 25%, #8a9098 50%, #b8c0c8 75%, #e0e5ea 100%)`,
    text: '#ffffff', textShadow: '0 1px 2px rgba(50,55,60,0.5)', badgeBg: 'rgba(255,255,255,0.20)', badgeText: '#ffffff',
    chipBg: 'linear-gradient(135deg, #b8c0c8, #e0e5ea 40%, #b8c0c8 70%, #8a9098)',
    chipRim: 'rgba(50,55,60,0.3)', shadow: '120,128,136', border: '1px solid rgba(255,255,255,0.30)',
  },
  peach: {
    base: '#d8a090',
    bg: `linear-gradient(175deg, rgba(255,255,255,0.25) 0%, transparent 30%, rgba(255,255,255,0.08) 50%, transparent 70%, rgba(255,255,255,0.18) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.08) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #f0c8b8 0%, #d8a090 25%, #b87868 50%, #d8a090 75%, #f0d8c8 100%)`,
    text: '#301810', textShadow: '0 1px 1px rgba(240,190,170,0.4)', badgeBg: 'rgba(48,24,16,0.12)', badgeText: '#5a2818',
    chipBg: 'linear-gradient(135deg, #d8a090, #f0c8b8 40%, #d8a090 70%, #b87868)',
    chipRim: 'rgba(100,50,30,0.25)', shadow: '200,140,120', border: '1px solid rgba(255,255,255,0.35)',
  },
  chrome_blue: {
    base: '#1a3060',
    bg: `linear-gradient(175deg, rgba(255,255,255,0.12) 0%, transparent 30%, rgba(255,255,255,0.04) 50%, transparent 70%, rgba(255,255,255,0.08) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.05) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #4a80c0 0%, #2a5090 25%, #142850 50%, #2a5090 75%, #6090d0 100%)`,
    text: '#e0ecff', textShadow: '0 1px 2px rgba(10,20,40,0.6)', badgeBg: 'rgba(224,236,255,0.15)', badgeText: '#e0ecff',
    chipBg: 'linear-gradient(135deg, #2a5090, #4a80c0 40%, #2a5090 70%, #142850)',
    chipRim: 'rgba(10,20,40,0.4)', shadow: '40,70,120', border: '1px solid rgba(224,236,255,0.20)',
  },
  emerald: {
    base: '#1a5040',
    bg: `linear-gradient(175deg, rgba(255,255,255,0.12) 0%, transparent 30%, rgba(255,255,255,0.04) 50%, transparent 70%, rgba(255,255,255,0.08) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.05) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #40b088 0%, #208060 25%, #104030 50%, #208060 75%, #50c098 100%)`,
    text: '#e0fff4', textShadow: '0 1px 2px rgba(10,40,30,0.6)', badgeBg: 'rgba(224,255,244,0.15)', badgeText: '#e0fff4',
    chipBg: 'linear-gradient(135deg, #208060, #40b088 40%, #208060 70%, #104030)',
    chipRim: 'rgba(10,40,30,0.4)', shadow: '30,100,80', border: '1px solid rgba(224,255,244,0.20)',
  },
};

// ══════════════════════════════════════════════════════════════════════════════
// TAB STRUCTURE — Maps Part A groups into 3 tabs
// ══════════════════════════════════════════════════════════════════════════════

// Tab 1: Revenue & Cost (groups: Revenue, Bills, Payments, Cost)
// Tab 1: Revenue & Cost (groups: Revenue, Current Reports, Payments, Cost)
// Tab 2: Profit & Dues (groups: Profit, Dues, Salary, Analysis)
// Tab 3: Finance & Reports (groups: Finance, Income, Materials, Loans)
const TAB_GROUPS = {
  revenue_cost:    ['Revenue', 'Current Reports', 'Payments', 'Cost'],
  profit_dues:     ['Profit', 'Dues', 'Salary', 'Analysis'],
  finance_reports: ['Finance', 'Income', 'Materials', 'Loans'],
};

// Summary groups (first group in each tab gets metallic cards)
const SUMMARY_GROUPS = new Set(['Revenue', 'Profit', 'Finance']);

// Metal offset per tab for different color cycles
const TAB_METAL_OFFSET = { revenue_cost: 0, profit_dues: 2, finance_reports: 4 };

// Abstract card accent palette — rainbow per KPI
const ABS_ACCENTS = ['#10B981','#0EA5E9','#6366F1','#F59E0B','#EF4444','#8B5CF6','#14B8A6','#F43F5E','#D946EF','#F97316','#3B82F6','#059669','#EC4899','#64748B'];

const formatValue = (value, type) => {
  if (value === null || value === undefined) return '--';
  if (type === 'currency') return `₹${Number(value).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;
  if (type === 'percent') return `${Number(value).toFixed(1)}%`;
  if (type === 'number' || type === 'count') return Number(value).toLocaleString('en-IN');
  return String(value);
};

const SkeletonCard = ({ isMetal }) => (
  <div style={{
    background: isMetal ? 'linear-gradient(160deg,#e2e8f0,#cbd5e1,#e2e8f0)' : 'linear-gradient(145deg,#f8fafc,#f1f5f9,#e2e8f0)',
    borderRadius: isMetal ? 16 : 20, padding: isMetal ? '18px 16px 14px' : 16, minHeight: 130,
  }}>
    <div style={{ width: 32, height: 24, borderRadius: 4, background: 'rgba(148,163,184,0.2)', marginBottom: 14 }} />
    <div style={{ width: '55%', height: 22, borderRadius: 6, background: 'rgba(148,163,184,0.15)', marginBottom: 8 }} />
    <div style={{ width: '70%', height: 10, borderRadius: 4, background: 'rgba(148,163,184,0.12)' }} />
    <style>{`@keyframes shimmer { 0% { opacity: 0.6; } 50% { opacity: 1; } 100% { opacity: 0.6; } }`}</style>
    <div style={{ animation: 'shimmer 1.5s ease-in-out infinite' }} />
  </div>
);

// Rainbow metals for metallic cards — light aesthetic only
const RAINBOW_METALS = ['gold', 'rose_gold', 'champagne', 'lavender', 'peach', 'silver'];

// ── METALLIC KPI CARD (credit card style) ──
const MetallicKpiCard = React.memo(({ kpi, theme, onCardClick, cardIndex, tabOffset }) => {
  const [hov, setHov] = useState(false);
  const metalKey = RAINBOW_METALS[(cardIndex + (tabOffset || 0)) % RAINBOW_METALS.length];
  const m = CARD_METAL[metalKey] || CARD_METAL.gold;
  const displayValue = formatValue(kpi.value, kpi.type);

  return (
    <div
      data-testid={`insight-card-${kpi.no}`}
      onClick={() => onCardClick?.(kpi)}
      onMouseEnter={() => setHov(true)}
      onMouseLeave={() => setHov(false)}
      style={{
        background: m.bg, borderRadius: 16, border: m.border,
        boxShadow: hov
          ? `0 8px 20px rgba(${m.shadow},0.35), 0 20px 50px rgba(${m.shadow},0.25), inset 0 1px 0 rgba(255,255,255,0.15)`
          : `0 4px 12px rgba(${m.shadow},0.25), 0 10px 30px rgba(${m.shadow},0.15), inset 0 1px 0 rgba(255,255,255,0.12)`,
        transform: hov ? 'translateY(-3px) scale(1.01)' : 'none',
        transition: 'transform 0.25s cubic-bezier(.4,0,.2,1), box-shadow 0.25s',
        padding: '18px 16px 14px', position: 'relative', overflow: 'hidden', cursor: 'pointer', minHeight: 130,
      }}
    >
      <div style={{ position: 'absolute', top: '-20%', left: '-10%', width: '60%', height: '140%', background: 'linear-gradient(105deg, transparent 40%, rgba(255,255,255,0.08) 45%, rgba(255,255,255,0.18) 50%, rgba(255,255,255,0.08) 55%, transparent 60%)', pointerEvents: 'none', transform: hov ? 'translateX(120%)' : 'translateX(0)', transition: 'transform 0.6s ease' }} />
      <div style={{
        width: 32, height: 24, borderRadius: 4, marginBottom: 14,
        background: m.chipBg, border: `1px solid ${m.chipRim}`,
        boxShadow: `inset 0 1px 2px rgba(255,255,255,0.20), inset 0 -1px 1px rgba(0,0,0,0.15), 0 1px 3px rgba(0,0,0,0.15)`,
        position: 'relative',
      }}>
        <div style={{ position: 'absolute', top: 5, left: 5, width: 10, height: 14, borderRadius: 2, border: `0.5px solid ${m.chipRim}`, opacity: 0.5 }} />
        <div style={{ position: 'absolute', top: 10, left: 0, width: 32, height: '0.5px', background: m.chipRim, opacity: 0.4 }} />
      </div>
      <div style={{ position: 'absolute', top: 14, right: 14 }}>
        <span style={{ fontSize: 7, fontWeight: 800, padding: '2px 8px', borderRadius: 10, background: m.badgeBg, color: m.badgeText, letterSpacing: '0.08em', textTransform: 'uppercase' }}>{theme.cat}</span>
      </div>
      <p style={{ fontSize: 22, fontWeight: 900, color: m.text, margin: '0 0 4px', letterSpacing: '-0.02em', lineHeight: 1, textShadow: m.textShadow, fontVariantNumeric: 'tabular-nums' }}>{displayValue}</p>
      <p style={{ fontSize: 10, color: m.text, fontWeight: 600, margin: '0 0 6px', opacity: 0.75, textShadow: m.textShadow }}>{kpi.label}</p>
      <p style={{ fontSize: 7, color: m.text, fontWeight: 600, margin: 0, opacity: 0.45, letterSpacing: '0.05em' }}>#{kpi.no} · TAP FOR DETAILS</p>
    </div>
  );
});

// ── ABSTRACT KPI CARD ──
const InsightCard = React.memo(({ kpi, theme, onCardClick, cardIndex }) => {
  const [hov, setHov] = useState(false);
  // Rainbow accent per KPI
  const accent = ABS_ACCENTS[(cardIndex || 0) % ABS_ACCENTS.length];
  const t = theme;
  const displayValue = formatValue(kpi.value, kpi.type);
  const AbsComp = ABS_ICONS[(kpi.no - 1) % ABS_ICONS.length];
  // Derive shadow from accent
  const hexToRgb = (hex) => { const r = parseInt(hex.slice(1,3),16), g = parseInt(hex.slice(3,5),16), b = parseInt(hex.slice(5,7),16); return `${r},${g},${b}`; };
  const kpiShadow = hexToRgb(accent);

  return (
    <div
      data-testid={`insight-card-${kpi.no}`}
      onClick={() => onCardClick?.(kpi)}
      onMouseEnter={() => setHov(true)}
      onMouseLeave={() => setHov(false)}
      style={{
        background: t.bg, borderRadius: 20,
        borderTop: '1.5px solid rgba(255,255,255,0.9)',
        borderLeft: '1px solid rgba(255,255,255,0.7)',
        borderRight: '1px solid rgba(255,255,255,0.3)',
        borderBottom: `3px solid rgba(${kpiShadow},0.25)`,
        boxShadow: hov
          ? `0 6px 12px rgba(${kpiShadow},0.18), 0 18px 40px rgba(${kpiShadow},0.24)`
          : `0 2px 4px rgba(${kpiShadow},0.10), 0 8px 20px rgba(${kpiShadow},0.14), 0 1px 0 rgba(255,255,255,0.9) inset`,
        transform: hov ? 'translateY(-3px)' : 'none',
        transition: 'transform 0.22s cubic-bezier(.4,0,.2,1), box-shadow 0.22s',
        padding: 16, position: 'relative', overflow: 'hidden', cursor: 'pointer',
      }}
    >
      <div style={{ position: 'absolute', top: 0, right: 0, width: 80, height: 80, borderRadius: '50%', background: `radial-gradient(circle at top right, rgba(${kpiShadow},0.10), transparent 70%)`, pointerEvents: 'none' }} />
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 14 }}>
        <AbsComp color={accent} size={32} />
        <span style={{ fontSize: 8, fontWeight: 800, padding: '2px 8px', borderRadius: 20, background: `rgba(${kpiShadow},0.12)`, color: accent, letterSpacing: '0.04em' }}>{t.cat}</span>
      </div>
      <p style={{ fontSize: 22, fontWeight: 900, color: '#0f172a', margin: '0 0 4px', letterSpacing: '-0.03em', lineHeight: 1, fontVariantNumeric: 'tabular-nums' }}>{displayValue}</p>
      <p style={{ fontSize: 10, color: '#64748b', fontWeight: 600, margin: '0 0 8px' }}>{kpi.label}</p>
      <p style={{ fontSize: 8, color: '#94a3b8', fontWeight: 600, margin: 0, fontStyle: 'italic' }}>#{kpi.no} · Tap for details</p>
    </div>
  );
});

// ── SECTION BLOCK ──
const SectionBlock = React.memo(({ groupName, kpis, isSummary, loading, onCardClick, tabOffset }) => {
  const theme = GROUP_THEMES[groupName] || DEFAULT_THEME;
  const cols = isSummary ? 'repeat(auto-fill, minmax(200px, 1fr))' : 'repeat(auto-fill, minmax(170px, 1fr))';

  return (
    <div style={{ marginBottom: 24 }} data-testid={`insight-section-${groupName}`}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14 }}>
        <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', letterSpacing: '0.12em', textTransform: 'uppercase', margin: 0 }}>{groupName}</p>
        <span style={{ fontSize: 8, fontWeight: 700, padding: '2px 8px', borderRadius: 10, background: 'rgba(5,150,105,0.1)', color: '#059669' }}>LIVE</span>
        <span style={{ fontSize: 8, fontWeight: 700, padding: '2px 8px', borderRadius: 10, background: 'rgba(100,116,139,0.08)', color: '#94a3b8' }}>{kpis.length}</span>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: cols, gap: 14 }}>
        {loading
          ? Array.from({ length: 3 }).map((_, i) => <SkeletonCard key={i} isMetal={isSummary} />)
          : kpis.map((kpi, idx) =>
              isSummary
                ? <MetallicKpiCard key={kpi.no} kpi={kpi} theme={theme} onCardClick={onCardClick} cardIndex={idx} tabOffset={tabOffset || 0} />
                : <InsightCard key={kpi.no} kpi={kpi} theme={theme} onCardClick={onCardClick} cardIndex={idx} />
            )
        }
      </div>
    </div>
  );
});

// ── TAB ICONS ──
const TabIconRevenue = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M2 11L5 5L8 8L12 3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/></svg>
);
const TabIconProfit = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><rect x="1" y="7" width="3" height="6" rx="0.5" fill="currentColor" opacity="0.5"/><rect x="5.5" y="4" width="3" height="9" rx="0.5" fill="currentColor" opacity="0.7"/><rect x="10" y="1" width="3" height="12" rx="0.5" fill="currentColor"/></svg>
);
const TabIconFinance = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><polygon points="7,1 9,5 13,5.5 10,8.5 11,12.5 7,10.5 3,12.5 4,8.5 1,5.5 5,5" fill="currentColor" opacity="0.8"/></svg>
);

const TABS = [
  { key: 'revenue_cost',    label: 'Financials',          Icon: TabIconRevenue, color: '#10B981' },
  { key: 'profit_dues',     label: 'Status',              Icon: TabIconProfit,  color: '#F59E0B' },
  { key: 'finance_reports', label: 'Ad-Hoc',              Icon: TabIconFinance, color: '#3B82F6' },
];

// ══════════════════════════════════════════════════════════════════════════════
// KPI DETAIL MODAL — Shows Part A details (formula, data_source, site_breakdown)
// ══════════════════════════════════════════════════════════════════════════════

const sectionHeadingStyle = { fontSize: 9, fontWeight: 800, color: '#94a3b8', letterSpacing: '0.12em', textTransform: 'uppercase', margin: '0 0 6px' };
const sectionBodyStyle = { fontSize: 13, color: '#475569', lineHeight: 1.55, margin: 0 };

const KpiDetailModal = React.memo(({ kpi, isOpen, onClose }) => {
  if (!kpi) return null;
  const t = GROUP_THEMES[kpi.group] || DEFAULT_THEME;
  const displayValue = formatValue(kpi.value, kpi.type);
  const details = kpi.details || {};
  const hasDrilldown = !!kpi.drilldown_type;

  return (
    <DialogPrimitive.Root open={isOpen} onOpenChange={v => { if (!v) onClose(); }}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay data-testid="kpi-modal-overlay" style={{ position: 'fixed', inset: 0, zIndex: 100, background: 'rgba(15,23,42,0.45)', backdropFilter: 'blur(6px)', WebkitBackdropFilter: 'blur(6px)', animation: 'kpiModalFadeIn 0.18s ease-out' }} />
        <DialogPrimitive.Content data-testid="kpi-detail-modal" aria-describedby={undefined} style={{
          position: 'fixed', left: '50%', top: '50%', zIndex: 101, transform: 'translate(-50%, -50%)',
          width: 'min(480px, calc(100vw - 32px))', maxHeight: 'calc(100vh - 48px)',
          display: 'flex', flexDirection: 'column', background: '#ffffff', borderRadius: 20,
          boxShadow: `0 24px 80px rgba(${t.shadow},0.18), 0 8px 24px rgba(0,0,0,0.12)`,
          border: `1px solid rgba(${t.shadow},0.12)`, animation: 'kpiModalSlideIn 0.22s cubic-bezier(.4,0,.2,1)', outline: 'none',
        }}>
          {/* HEADER */}
          <div data-testid="kpi-modal-header" style={{ padding: '18px 20px 14px', borderBottom: '1px solid #f1f5f9', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexShrink: 0 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: 9, fontWeight: 800, padding: '3px 10px', borderRadius: 10, background: `rgba(${t.shadow},0.10)`, color: t.badge, letterSpacing: '0.06em', textTransform: 'uppercase' }}>
                <svg width="10" height="10" viewBox="0 0 10 10" fill="none"><circle cx="5" cy="5" r="3.5" fill={t.accent} opacity="0.8" /></svg>
                {t.cat}
              </span>
              <span style={{ fontSize: 9, fontWeight: 700, color: '#94a3b8' }}>#{kpi.no}</span>
              <span style={{ fontSize: 9, fontWeight: 700, color: '#cbd5e1' }}>{kpi.group}</span>
            </div>
            <DialogPrimitive.Close asChild>
              <button data-testid="kpi-modal-close-x" style={{ width: 30, height: 30, borderRadius: 8, border: '1px solid #e2e8f0', background: '#f8fafc', display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer' }}>
                <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M3.5 3.5L10.5 10.5M10.5 3.5L3.5 10.5" stroke="#64748b" strokeWidth="1.5" strokeLinecap="round" /></svg>
              </button>
            </DialogPrimitive.Close>
          </div>

          {/* TITLE + VALUE */}
          <div style={{ padding: '14px 20px 0', flexShrink: 0 }}>
            <DialogPrimitive.Title style={{ margin: 0, fontSize: 16, fontWeight: 800, color: '#0f172a', letterSpacing: '-0.01em', lineHeight: 1.3 }}>{kpi.label}</DialogPrimitive.Title>
            <div data-testid="kpi-modal-value" style={{ display: 'flex', alignItems: 'baseline', gap: 6, marginTop: 8, flexWrap: 'wrap' }}>
              <span style={{ fontSize: 22, fontWeight: 900, color: t.accent, letterSpacing: '-0.02em', fontVariantNumeric: 'tabular-nums' }}>{displayValue}</span>
            </div>
          </div>

          {/* SCROLLABLE BODY */}
          <div data-testid="kpi-modal-body" style={{ flex: 1, overflowY: 'auto', padding: '16px 20px 0', minHeight: 0 }}>
            {/* FORMULA */}
            {details.formula && (
              <div style={{ marginBottom: 20 }}>
                <p style={sectionHeadingStyle}>FORMULA</p>
                <div style={{ background: '#f8fafc', borderRadius: 10, padding: '10px 14px', border: '1px solid #e2e8f0' }}>
                  <code style={{ fontSize: 11, color: '#334155', fontFamily: '"SF Mono","Fira Code","Consolas",monospace', lineHeight: 1.6, wordBreak: 'break-all', whiteSpace: 'pre-wrap' }}>{details.formula}</code>
                </div>
              </div>
            )}

            {/* DATA SOURCE */}
            {details.data_source && (
              <div style={{ marginBottom: 20 }}>
                <p style={sectionHeadingStyle}>DATA SOURCE</p>
                <p style={{ ...sectionBodyStyle, fontWeight: 600 }}>{details.data_source}</p>
              </div>
            )}

            {/* NOTE */}
            {details.note && (
              <div style={{ marginBottom: 20 }}>
                <p style={sectionHeadingStyle}>NOTE</p>
                <p style={sectionBodyStyle}>{details.note}</p>
              </div>
            )}

            {/* SITE BREAKDOWN */}
            {details.site_breakdown && details.site_breakdown.length > 0 && (
              <div style={{ marginBottom: 20 }}>
                <p style={sectionHeadingStyle}>SITE BREAKDOWN</p>
                <div style={{ background: '#f8fafc', borderRadius: 10, padding: '10px 14px', border: '1px solid #e2e8f0' }}>
                  {details.site_breakdown.map((sb, i) => (
                    <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0', borderBottom: i < details.site_breakdown.length - 1 ? '1px solid #e2e8f0' : 'none' }}>
                      <span style={{ fontSize: 11, color: '#475569', fontWeight: 600 }}>{sb.site}</span>
                      <span style={{ fontSize: 11, color: '#0f172a', fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>{formatValue(sb.value, 'currency')}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* EXTRA SECTIONS */}
            {details.extra_sections && details.extra_sections.map((es, idx) => (
              <div key={idx} style={{ marginBottom: 20 }}>
                <p style={sectionHeadingStyle}>{es.title}</p>
                <div style={{ background: '#f8fafc', borderRadius: 10, padding: '10px 14px', border: '1px solid #e2e8f0' }}>
                  {(es.rows || []).map((row, i) => (
                    <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0', borderBottom: i < (es.rows || []).length - 1 ? '1px solid #e2e8f0' : 'none' }}>
                      <span style={{ fontSize: 11, color: '#475569', fontWeight: 600 }}>{row.label}</span>
                      <span style={{ fontSize: 11, color: '#0f172a', fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>{row.value !== '' && row.value !== 0 ? formatValue(row.value, 'currency') : ''}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}

            {/* DRILLDOWN */}
            {hasDrilldown && (
              <div style={{ marginBottom: 8 }}>
                <p style={sectionHeadingStyle}>DRILLDOWN</p>
                <div style={{ background: '#f8fafc', borderRadius: 10, padding: '10px 14px', border: '1px solid #e2e8f0' }}>
                  <p style={{ fontSize: 11, fontWeight: 700, color: '#475569', margin: '0 0 2px' }}>Report: {kpi.drilldown_type}</p>
                  <p style={{ fontSize: 10, color: '#94a3b8', margin: 0, fontStyle: 'italic' }}>Navigate to Company Report for full drilldown</p>
                </div>
              </div>
            )}
          </div>

          {/* FOOTER */}
          <div style={{ padding: '14px 20px 16px', borderTop: '1px solid #f1f5f9', flexShrink: 0 }}>
            <DialogPrimitive.Close asChild>
              <button data-testid="kpi-modal-close-btn" style={{
                width: '100%', padding: '10px 0', borderRadius: 12,
                background: `linear-gradient(135deg, ${t.accent}, ${t.accent}dd)`,
                color: '#fff', fontSize: 12, fontWeight: 700, border: 'none', cursor: 'pointer',
                boxShadow: `0 4px 12px rgba(${t.shadow},0.25)`,
              }}>Close</button>
            </DialogPrimitive.Close>
          </div>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
});

const ModalStyles = () => (
  <style>{`
    @keyframes kpiModalFadeIn { from { opacity: 0; } to { opacity: 1; } }
    @keyframes kpiModalSlideIn { from { opacity: 0; transform: translate(-50%, -48%) scale(0.96); } to { opacity: 1; transform: translate(-50%, -50%) scale(1); } }
  `}</style>
);

// ══════════════════════════════════════════════════════════════════════════════
// MAIN COMPONENT
// ══════════════════════════════════════════════════════════════════════════════

const CompanyInsightsShell = ({ onClose }) => {
  const [activeTab, setActiveTab] = useState('revenue_cost');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [kpis, setKpis] = useState([]);
  const [period, setPeriod] = useState(null);
  const [selectedKpi, setSelectedKpi] = useState(null);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) { setLoading(false); setError('Not authenticated'); return; }
    setLoading(true);
    setError(null);
    axios.get(`${API}/api/simple-reports/company/detailed-analysis`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then(res => {
      setKpis(res.data.kpis || []);
      setPeriod(res.data.period || null);
    }).catch(err => {
      setError(err.response?.data?.detail || 'Failed to load insights');
    }).finally(() => setLoading(false));
  }, []);

  // Group KPIs by their group field, then merge Bills+Suppliers+Parties+Expense → "Current Reports"
  const groupedKpis = useCallback(() => {
    const groups = {};
    kpis.forEach(k => {
      const g = k.group || 'Other';
      if (!groups[g]) groups[g] = [];
      groups[g].push(k);
    });
    // Merge: Suppliers + Parties + Expense + Bills → "Current Reports"
    // Order: 5 report KPIs first, then Total Supplier Bills last
    const reportKpis = [
      ...(groups['Suppliers'] || []),
      ...(groups['Parties'] || []),
      ...(groups['Expense'] || []),
    ];
    const billsKpis = groups['Bills'] || [];
    groups['Current Reports'] = [...reportKpis, ...billsKpis];
    delete groups['Bills'];
    delete groups['Suppliers'];
    delete groups['Parties'];
    delete groups['Expense'];
    return groups;
  }, [kpis]);

  const grouped = groupedKpis();
  const tabGroups = TAB_GROUPS[activeTab] || [];

  // Count KPIs per tab
  const tabCounts = {};
  TABS.forEach(tab => {
    const tg = TAB_GROUPS[tab.key] || [];
    tabCounts[tab.key] = tg.reduce((sum, g) => sum + (grouped[g]?.length || 0), 0);
  });

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: PAGE_BG }} data-testid="company-insights-shell">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-6">
        {/* HEADER */}
        <div style={{ background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 18, boxShadow: '0 2px 8px rgba(0,0,0,0.04)', padding: '18px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            {onClose && (
              <button onClick={onClose} data-testid="insights-close-btn" style={{ width: 36, height: 36, borderRadius: 10, display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.2)', cursor: 'pointer' }}>
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M10 4L6 8L10 12" stroke="#0d9488" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/></svg>
              </button>
            )}
            <IconATM metal="emerald" size={44} />
            <div>
              <h1 style={{ fontSize: 20, fontWeight: 900, color: '#0f172a', margin: 0, letterSpacing: '-0.02em' }} data-testid="insights-title">Company Insights</h1>
              <p style={{ fontSize: 10, color: '#94a3b8', margin: '3px 0 0' }}>
                {kpis.length} KPIs · 3 Tabs · {kpis.length > 0 ? 'Live Data' : 'Loading...'}
                {period && <span style={{ color: '#059669', fontWeight: 700 }}> · {period.from} to {period.to}</span>}
              </p>
            </div>
          </div>
          {error && <span data-testid="insights-error-badge" style={{ fontSize: 9, fontWeight: 700, padding: '3px 10px', borderRadius: 10, background: 'rgba(245,158,11,0.1)', color: '#D97706' }}>{error}</span>}
        </div>

        {/* TABS */}
        <div style={{ display: 'flex', gap: 6, background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 14, padding: 6, boxShadow: '0 2px 8px rgba(0,0,0,0.04)' }} data-testid="insights-tabs">
          {TABS.map(tab => {
            const active = activeTab === tab.key;
            return (
              <button key={tab.key} onClick={() => setActiveTab(tab.key)} data-testid={`tab-${tab.key}`}
                style={{
                  flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
                  padding: '10px 14px', borderRadius: 10, border: 'none', cursor: 'pointer',
                  background: active ? `linear-gradient(135deg,${tab.color},${tab.color}dd)` : 'transparent',
                  color: active ? '#fff' : '#64748b', fontWeight: 700, fontSize: 12,
                  transition: 'all 0.2s ease',
                  boxShadow: active ? `0 4px 12px ${tab.color}40` : 'none',
                }}>
                <tab.Icon />
                {tab.label}
                <span style={{ fontSize: 9, fontWeight: 800, padding: '1px 6px', borderRadius: 8, background: active ? 'rgba(255,255,255,0.25)' : 'rgba(100,116,139,0.1)', color: active ? '#fff' : '#94a3b8' }}>
                  {tabCounts[tab.key] || 0}
                </span>
              </button>
            );
          })}
        </div>

        {/* SECTIONS */}
        {tabGroups.map(groupName => {
          const groupKpis = grouped[groupName];
          if (!groupKpis || groupKpis.length === 0) return null;
          return (
            <SectionBlock
              key={groupName}
              groupName={groupName}
              kpis={groupKpis}
              isSummary={SUMMARY_GROUPS.has(groupName)}
              loading={loading}
              onCardClick={kpi => setSelectedKpi(kpi)}
              tabOffset={TAB_METAL_OFFSET[activeTab] || 0}
            />
          );
        })}

        {/* FOOTER */}
        <div style={{ textAlign: 'center', padding: '8px 0' }}>
          <p style={{ fontSize: 9, color: '#cbd5e1', fontWeight: 600 }}>
            {kpis.length > 0 ? `Part A · ${kpis.length} KPIs · Live` : 'Loading...'}
            {period && ` · ${period.from} → ${period.to}`}
          </p>
        </div>
      </div>

      <ModalStyles />
      <KpiDetailModal
        kpi={selectedKpi}
        isOpen={!!selectedKpi}
        onClose={() => setSelectedKpi(null)}
      />
    </div>
  );
};

export default CompanyInsightsShell;
