import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import * as DialogPrimitive from '@radix-ui/react-dialog';
import { PAGE_BG } from '../components/Theme.jsx';

const API = process.env.REACT_APP_BACKEND_URL;

// ══════════════════════════════════════════════════════════════════════════════
// FE-I2: Company Insights — Live Data Wired
// Metallic = summary sections ONLY. Abstract = KPI sections.
// Helmet BANNED. API data with graceful fallback.
// ══════════════════════════════════════════════════════════════════════════════

// ── METALLIC PALETTES (locked, used ONLY for summary section cards) ──
const METAL = {
  gold:        { stops: ['#4b3700','#7a5c00','#d6b35a','#fff2c6','#d6b35a','#c89a2b','#4b3700'], rim: '#c89a2b', spec: 'rgba(255,242,198,0.22)' },
  silver:      { stops: ['#2b2b2b','#3c3c3c','#bfc6cf','#ffffff','#bfc6cf','#9aa3ad','#2b2b2b'], rim: '#9aa3ad', spec: 'rgba(255,255,255,0.25)' },
  rose:        { stops: ['#3a171b','#5a2b2f','#d7a0a6','#fff1f2','#d7a0a6','#b97b83','#3a171b'], rim: '#b97b83', spec: 'rgba(255,241,242,0.22)' },
  steel:       { stops: ['#0f141a','#1f2a33','#7f93a3','#f5fbff','#7f93a3','#556a79','#0f141a'], rim: '#556a79', spec: 'rgba(245,251,255,0.22)' },
  chrome_blue: { stops: ['#050a14','#0b1a3d','#3c7bd9','#e9f2ff','#3c7bd9','#1f4ea3','#050a14'], rim: '#1f4ea3', spec: 'rgba(233,242,255,0.22)' },
  emerald:     { stops: ['#02140c','#05311f','#2bbf87','#eafff6','#2bbf87','#159a68','#02140c'], rim: '#159a68', spec: 'rgba(234,255,246,0.22)' },
};

// ── METALLIC SVG helpers (summary cards only) ──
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

const IconWarehouse = ({ metal, size = 36 }) => {
  const p = METAL[metal] || METAL.emerald;
  const uid = `wh-${metal}`;
  return (
    <svg width={size} height={size} viewBox="0 0 36 36" fill="none">
      <MetallicDefs id={uid} palette={p} />
      <path d="M4 16 L18 5 L32 16 L32 31 L4 31 Z" fill={`url(#mg-${uid})`} stroke={p.rim} strokeWidth="0.8" />
      <path d="M4 16 L18 5 L32 16 L32 31 L4 31 Z" fill={`url(#ms-${uid})`} />
      <rect x="13" y="20" width="10" height="11" rx="1" fill={p.rim} opacity="0.3" />
      <rect x="15" y="22" width="6" height="6" rx="0.5" fill={p.spec} />
      <circle cx="28" cy="12" r="1.2" fill="#fff" opacity="0.15" />
    </svg>
  );
};

const IconClipboard = ({ metal, size = 36 }) => {
  const p = METAL[metal] || METAL.silver;
  const uid = `clip-${metal}`;
  return (
    <svg width={size} height={size} viewBox="0 0 36 36" fill="none">
      <MetallicDefs id={uid} palette={p} />
      <rect x="7" y="6" width="22" height="26" rx="3" fill={`url(#mg-${uid})`} stroke={p.rim} strokeWidth="0.8" />
      <rect x="7" y="6" width="22" height="26" rx="3" fill={`url(#ms-${uid})`} />
      <rect x="13" y="3" width="10" height="5" rx="2" fill={p.rim} opacity="0.6" />
      {[14, 18, 22, 26].map((y, i) =>
        <rect key={i} x="11" y={y} width="14" height="1.5" rx="0.75" fill={p.rim} opacity="0.3" />
      )}
      <circle cx="25" cy="8" r="1" fill="#fff" opacity="0.18" />
    </svg>
  );
};

const IconTarget = ({ metal, size = 36 }) => {
  const p = METAL[metal] || METAL.chrome_blue;
  const uid = `tgt-${metal}`;
  return (
    <svg width={size} height={size} viewBox="0 0 36 36" fill="none">
      <MetallicDefs id={uid} palette={p} />
      <circle cx="18" cy="18" r="14" fill={`url(#mg-${uid})`} stroke={p.rim} strokeWidth="0.8" />
      <circle cx="18" cy="18" r="14" fill={`url(#ms-${uid})`} />
      <circle cx="18" cy="18" r="9" fill="none" stroke={p.rim} strokeWidth="1.2" opacity="0.4" />
      <circle cx="18" cy="18" r="4" fill={p.rim} opacity="0.5" />
      <circle cx="14" cy="12" r="2" fill="#fff" opacity="0.15" />
    </svg>
  );
};

const IconAlert = ({ metal, size = 36 }) => {
  const p = METAL[metal] || METAL.rose;
  const uid = `alt-${metal}`;
  return (
    <svg width={size} height={size} viewBox="0 0 36 36" fill="none">
      <MetallicDefs id={uid} palette={p} />
      <path d="M18 4 L33 30 L3 30 Z" fill={`url(#mg-${uid})`} stroke={p.rim} strokeWidth="0.8" />
      <path d="M18 4 L33 30 L3 30 Z" fill={`url(#ms-${uid})`} />
      <rect x="16.5" y="14" width="3" height="8" rx="1.5" fill={p.rim} opacity="0.5" />
      <circle cx="18" cy="26" r="1.8" fill={p.rim} opacity="0.5" />
      <circle cx="14" cy="10" r="1" fill="#fff" opacity="0.12" />
    </svg>
  );
};

// ══════════════════════════════════════════════════════════════════════════════
// ABSTRACT ICONS — Bold, minimal, geometric. For KPI section cards.
// No metallic gradient. Uses accent color from card theme.
// ══════════════════════════════════════════════════════════════════════════════

const AbsSolidRing = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <circle cx="16" cy="16" r="12" stroke={color} strokeWidth="4" opacity="0.85" />
    <circle cx="16" cy="16" r="5" fill={color} opacity="0.35" />
    <circle cx="12" cy="10" r="1.5" fill="#fff" opacity="0.20" />
  </svg>
);

const AbsStar5 = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <path d="M16 3 L19.5 12 L29 12.5 L22 19 L24 29 L16 24 L8 29 L10 19 L3 12.5 L12.5 12 Z" fill={color} opacity="0.82" stroke={color} strokeWidth="0.5" strokeLinejoin="round" />
    <circle cx="13" cy="11" r="1.2" fill="#fff" opacity="0.18" />
  </svg>
);

const AbsRhombus = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <rect x="16" y="3" width="18" height="18" rx="2" transform="rotate(45 16 3)" fill={color} opacity="0.80" />
    <rect x="16" y="8" width="10" height="10" rx="1" transform="rotate(45 16 8)" fill="#fff" opacity="0.12" />
    <circle cx="13" cy="14" r="1" fill="#fff" opacity="0.15" />
  </svg>
);

const AbsCube = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <path d="M16 4 L28 10 L28 22 L16 28 L4 22 L4 10 Z" fill={color} opacity="0.75" stroke={color} strokeWidth="0.5" />
    <path d="M4 10 L16 16 L28 10" stroke="#fff" strokeWidth="0.8" opacity="0.20" />
    <path d="M16 16 L16 28" stroke="#fff" strokeWidth="0.8" opacity="0.15" />
    <path d="M16 4 L28 10 L28 22 L16 28" fill="#fff" opacity="0.08" />
    <circle cx="20" cy="8" r="1" fill="#fff" opacity="0.18" />
  </svg>
);

const AbsInfinity = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <path d="M10 16 C10 12 4 8 4 16 C4 24 10 20 16 16 C22 12 28 8 28 16 C28 24 22 20 16 16" stroke={color} strokeWidth="3.5" strokeLinecap="round" fill="none" opacity="0.82" />
    <circle cx="8" cy="14" r="1" fill="#fff" opacity="0.15" />
    <circle cx="24" cy="14" r="1" fill="#fff" opacity="0.15" />
  </svg>
);

const AbsSpark = ({ color, size = 32 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" fill="none">
    <path d="M16 2 L18 13 L29 16 L18 19 L16 30 L14 19 L3 16 L14 13 Z" fill={color} opacity="0.82" />
    <path d="M16 7 L17 13.5 L23 16 L17 18.5 L16 25 L15 18.5 L9 16 L15 13.5 Z" fill="#fff" opacity="0.12" />
    <circle cx="14" cy="11" r="0.8" fill="#fff" opacity="0.20" />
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
    <circle cx="14" cy="10" r="1" fill="#fff" opacity="0.18" />
  </svg>
);

// ── Abstract icon set array (for deterministic pick by index) ──
const ABS_ICONS = [AbsSolidRing, AbsStar5, AbsRhombus, AbsCube, AbsInfinity, AbsSpark, AbsWave, AbsTriStack];

// ══════════════════════════════════════════════════════════════════════════════
// ICON REGISTRY — Deterministic mapping per KPI
// Summary sections → metallic icons
// KPI sections → abstract icons (picked by stable index)
// ══════════════════════════════════════════════════════════════════════════════

// Summary KPIs → metallic
const ICON_REG_METALLIC = {
  // financial_summary (3)
  total_revenue:       { Comp: IconATM, metal: 'gold' },
  total_expenditure:   { Comp: IconATM, metal: 'rose' },
  net_position:        { Comp: IconATM, metal: 'chrome_blue' },
  // operational_summary (8)
  active_sites:        { Comp: IconWarehouse, metal: 'emerald' },
  inactive_sites:      { Comp: IconWarehouse, metal: 'silver' },
  total_parties:       { Comp: IconTarget, metal: 'chrome_blue' },
  total_challans:      { Comp: IconClipboard, metal: 'gold' },
  pending_challans:    { Comp: IconClipboard, metal: 'rose' },
  unchecked_bills:     { Comp: IconAlert, metal: 'rose' },
  unchecked_expenses:  { Comp: IconAlert, metal: 'steel' },
  last_activity_days:  { Comp: IconTarget, metal: 'emerald' },
  // adhoc_summary (5)
  retention_money:     { Comp: IconATM, metal: 'chrome_blue' },
  bg_amount:           { Comp: IconATM, metal: 'silver' },
  advance_balance:     { Comp: IconATM, metal: 'gold' },
  security_deposit:    { Comp: IconATM, metal: 'steel' },
  overdue_bills_count: { Comp: IconAlert, metal: 'gold' },
};

// KPI section cards → abstract icons (deterministic by key hash)
const KPI_SECTION_KEYS = [
  'outstanding_payables', 'outstanding_receivables', 'cash_in_hand',
  'total_bills_count', 'total_payments_count', 'avg_bill_value',
  'collection_efficiency_pct', 'cost_ratio_pct', 'transfer_net_effect', 'other_cost_total',
  'avg_payment_days', 'bills_per_month_avg', 'payments_per_month_avg',
  'expenses_per_month_avg', 'top_party_outstanding', 'top_site_expenditure',
  'stock_items_count', 'low_stock_alerts', 'challan_conversion_rate',
  'interest_accrued', 'overdue_amount', 'cash_burn_rate',
  'highest_expense_category', 'expense_category_count', 'month_on_month_change',
];
const ICON_REG_ABSTRACT = {};
KPI_SECTION_KEYS.forEach((key, idx) => {
  ICON_REG_ABSTRACT[key] = { AbsComp: ABS_ICONS[idx % ABS_ICONS.length] };
});

// ── CARD THEME MAP ──
const THEME = {
  total_revenue:            { bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7,#d1fae5)', accent: '#10B981', shadow: '5,150,105',   badge: '#059669', cat: 'REVENUE' },
  total_expenditure:        { bg: 'linear-gradient(145deg,#fef2f2,#fecaca,#fecdd3)', accent: '#EF4444', shadow: '220,38,38',   badge: '#DC2626', cat: 'EXPENSE' },
  net_position:             { bg: 'linear-gradient(145deg,#eff6ff,#dbeafe,#bfdbfe)', accent: '#3B82F6', shadow: '37,99,235',   badge: '#2563EB', cat: 'NET' },
  outstanding_payables:     { bg: 'linear-gradient(145deg,#fffbeb,#fef3c7,#fde68a)', accent: '#F59E0B', shadow: '217,119,6',   badge: '#D97706', cat: 'PAYABLES' },
  outstanding_receivables:  { bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe,#ddd6fe)', accent: '#8B5CF6', shadow: '124,58,237',  badge: '#7C3AED', cat: 'RECEIVABLES' },
  cash_in_hand:             { bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1,#99f6e4)', accent: '#14B8A6', shadow: '13,148,136',  badge: '#0D9488', cat: 'CASH' },
  total_bills_count:        { bg: 'linear-gradient(145deg,#f0f9ff,#e0f2fe,#bae6fd)', accent: '#0EA5E9', shadow: '2,132,199',   badge: '#0284C7', cat: 'BILLS' },
  total_payments_count:     { bg: 'linear-gradient(145deg,#eef2ff,#e0e7ff,#c7d2fe)', accent: '#6366F1', shadow: '79,70,229',   badge: '#4F46E5', cat: 'PAYMENTS' },
  avg_bill_value:           { bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7,#a7f3d0)', accent: '#34D399', shadow: '5,150,105',   badge: '#059669', cat: 'AVG BILL' },
  collection_efficiency_pct:{ bg: 'linear-gradient(145deg,#ecfdf5,#d1fae5,#a7f3d0)', accent: '#10B981', shadow: '4,120,87',    badge: '#047857', cat: 'EFFICIENCY' },
  cost_ratio_pct:           { bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6,#fecdd3)', accent: '#F43F5E', shadow: '190,18,60',   badge: '#BE123C', cat: 'COST RATIO' },
  transfer_net_effect:      { bg: 'linear-gradient(145deg,#f8fafc,#f1f5f9,#e2e8f0)', accent: '#64748B', shadow: '71,85,105',   badge: '#475569', cat: 'TRANSFERS' },
  other_cost_total:         { bg: 'linear-gradient(145deg,#fff7ed,#fed7aa,#fdba74)', accent: '#F97316', shadow: '194,65,12',   badge: '#C2410C', cat: 'OTHER COST' },
  active_sites:             { bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7,#d1fae5)', accent: '#10B981', shadow: '5,150,105',   badge: '#059669', cat: 'SITES' },
  inactive_sites:           { bg: 'linear-gradient(145deg,#f9fafb,#f3f4f6,#e5e7eb)', accent: '#9CA3AF', shadow: '107,114,128', badge: '#6B7280', cat: 'SITES' },
  total_parties:            { bg: 'linear-gradient(145deg,#eff6ff,#dbeafe,#bfdbfe)', accent: '#3B82F6', shadow: '37,99,235',   badge: '#2563EB', cat: 'PARTIES' },
  total_challans:           { bg: 'linear-gradient(145deg,#fffbeb,#fef3c7,#fde68a)', accent: '#F59E0B', shadow: '217,119,6',   badge: '#D97706', cat: 'CHALLANS' },
  pending_challans:         { bg: 'linear-gradient(145deg,#fff7ed,#fed7aa,#fdba74)', accent: '#F97316', shadow: '194,65,12',   badge: '#C2410C', cat: 'CHALLANS' },
  unchecked_bills:          { bg: 'linear-gradient(145deg,#fef2f2,#fecaca,#fecdd3)', accent: '#EF4444', shadow: '220,38,38',   badge: '#DC2626', cat: 'UNCHECKED' },
  unchecked_expenses:       { bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6,#fecdd3)', accent: '#F43F5E', shadow: '190,18,60',   badge: '#BE123C', cat: 'UNCHECKED' },
  last_activity_days:       { bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe,#ddd6fe)', accent: '#8B5CF6', shadow: '124,58,237',  badge: '#7C3AED', cat: 'ACTIVITY' },
  avg_payment_days:         { bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1,#99f6e4)', accent: '#14B8A6', shadow: '13,148,136',  badge: '#0D9488', cat: 'PAYMENTS' },
  bills_per_month_avg:      { bg: 'linear-gradient(145deg,#f0f9ff,#e0f2fe,#bae6fd)', accent: '#0EA5E9', shadow: '2,132,199',   badge: '#0284C7', cat: 'VOLUME' },
  payments_per_month_avg:   { bg: 'linear-gradient(145deg,#eef2ff,#e0e7ff,#c7d2fe)', accent: '#6366F1', shadow: '79,70,229',   badge: '#4F46E5', cat: 'VOLUME' },
  expenses_per_month_avg:   { bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7,#a7f3d0)', accent: '#34D399', shadow: '5,150,105',   badge: '#059669', cat: 'VOLUME' },
  top_party_outstanding:    { bg: 'linear-gradient(145deg,#fef2f2,#fecaca,#fecdd3)', accent: '#EF4444', shadow: '220,38,38',   badge: '#DC2626', cat: 'OUTSTANDING' },
  top_site_expenditure:     { bg: 'linear-gradient(145deg,#fffbeb,#fef3c7,#fde68a)', accent: '#F59E0B', shadow: '217,119,6',   badge: '#D97706', cat: 'SITES' },
  stock_items_count:        { bg: 'linear-gradient(145deg,#eff6ff,#dbeafe,#bfdbfe)', accent: '#3B82F6', shadow: '37,99,235',   badge: '#2563EB', cat: 'STOCK' },
  low_stock_alerts:         { bg: 'linear-gradient(145deg,#fef2f2,#fecaca,#fecdd3)', accent: '#EF4444', shadow: '220,38,38',   badge: '#DC2626', cat: 'STOCK ALERT' },
  challan_conversion_rate:  { bg: 'linear-gradient(145deg,#ecfdf5,#d1fae5,#a7f3d0)', accent: '#10B981', shadow: '4,120,87',    badge: '#047857', cat: 'CONVERSION' },
  retention_money:          { bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe,#ddd6fe)', accent: '#8B5CF6', shadow: '124,58,237',  badge: '#7C3AED', cat: 'RETENTION' },
  bg_amount:                { bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1,#99f6e4)', accent: '#14B8A6', shadow: '13,148,136',  badge: '#0D9488', cat: 'GUARANTEE' },
  advance_balance:          { bg: 'linear-gradient(145deg,#eff6ff,#dbeafe,#bfdbfe)', accent: '#3B82F6', shadow: '37,99,235',   badge: '#2563EB', cat: 'ADVANCE' },
  security_deposit:         { bg: 'linear-gradient(145deg,#eef2ff,#e0e7ff,#c7d2fe)', accent: '#6366F1', shadow: '79,70,229',   badge: '#4F46E5', cat: 'DEPOSIT' },
  overdue_bills_count:      { bg: 'linear-gradient(145deg,#fff7ed,#fed7aa,#fdba74)', accent: '#F97316', shadow: '194,65,12',   badge: '#C2410C', cat: 'OVERDUE' },
  interest_accrued:         { bg: 'linear-gradient(145deg,#fffbeb,#fef3c7,#fde68a)', accent: '#F59E0B', shadow: '217,119,6',   badge: '#D97706', cat: 'INTEREST' },
  overdue_amount:           { bg: 'linear-gradient(145deg,#fef2f2,#fecaca,#fecdd3)', accent: '#EF4444', shadow: '220,38,38',   badge: '#DC2626', cat: 'OVERDUE' },
  cash_burn_rate:           { bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6,#fecdd3)', accent: '#F43F5E', shadow: '190,18,60',   badge: '#BE123C', cat: 'BURN RATE' },
  highest_expense_category: { bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7,#d1fae5)', accent: '#10B981', shadow: '5,150,105',   badge: '#059669', cat: 'EXPENSE CAT' },
  expense_category_count:   { bg: 'linear-gradient(145deg,#f0f9ff,#e0f2fe,#bae6fd)', accent: '#0EA5E9', shadow: '2,132,199',   badge: '#0284C7', cat: 'CATEGORIES' },
  month_on_month_change:    { bg: 'linear-gradient(145deg,#ecfdf5,#d1fae5,#a7f3d0)', accent: '#10B981', shadow: '4,120,87',    badge: '#047857', cat: 'MOM CHANGE' },
};
const DEFAULT_THEME = { bg: 'linear-gradient(145deg,#f8fafc,#f1f5f9,#e2e8f0)', accent: '#64748B', shadow: '100,116,139', badge: '#475569', cat: 'KPI' };

// ── STATIC PLACEHOLDER DATA (hardcoded, zero API) ──
const SECTIONS = {
  financial: [
    { key: 'financial_summary', title: 'Financial Summary', status: 'shell',
      kpis: [
        { kpi_key: 'total_revenue', label: 'Total Revenue' },
        { kpi_key: 'total_expenditure', label: 'Total Expenditure' },
        { kpi_key: 'net_position', label: 'Net Position' },
      ]},
    { key: 'financial_kpis', title: 'Financial KPIs', status: 'shell',
      kpis: [
        { kpi_key: 'outstanding_payables', label: 'Outstanding Payables' },
        { kpi_key: 'outstanding_receivables', label: 'Outstanding Receivables' },
        { kpi_key: 'cash_in_hand', label: 'Cash in Hand' },
        { kpi_key: 'total_bills_count', label: 'Total Bills' },
        { kpi_key: 'total_payments_count', label: 'Total Payments' },
        { kpi_key: 'avg_bill_value', label: 'Avg Bill Value' },
        { kpi_key: 'collection_efficiency_pct', label: 'Collection Efficiency' },
        { kpi_key: 'cost_ratio_pct', label: 'Cost to Revenue Ratio' },
        { kpi_key: 'transfer_net_effect', label: 'Transfer Net Effect' },
        { kpi_key: 'other_cost_total', label: 'Other Costs' },
      ]},
  ],
  operational: [
    { key: 'operational_summary', title: 'Operational Summary', status: 'shell',
      kpis: [
        { kpi_key: 'active_sites', label: 'Active Sites' },
        { kpi_key: 'inactive_sites', label: 'Inactive Sites' },
        { kpi_key: 'total_parties', label: 'Total Parties' },
        { kpi_key: 'total_challans', label: 'Total Challans' },
        { kpi_key: 'pending_challans', label: 'Pending Challans' },
        { kpi_key: 'unchecked_bills', label: 'Unchecked Bills' },
        { kpi_key: 'unchecked_expenses', label: 'Unchecked Expenses' },
        { kpi_key: 'last_activity_days', label: 'Days Since Last Activity' },
      ]},
    { key: 'operational_kpis', title: 'Operational KPIs', status: 'coming_soon',
      kpis: [
        { kpi_key: 'avg_payment_days', label: 'Avg Payment Days' },
        { kpi_key: 'bills_per_month_avg', label: 'Bills per Month' },
        { kpi_key: 'payments_per_month_avg', label: 'Payments per Month' },
        { kpi_key: 'expenses_per_month_avg', label: 'Expenses per Month' },
        { kpi_key: 'top_party_outstanding', label: 'Top Party Outstanding' },
        { kpi_key: 'top_site_expenditure', label: 'Top Site Expenditure' },
        { kpi_key: 'stock_items_count', label: 'Stock Items' },
        { kpi_key: 'low_stock_alerts', label: 'Low Stock Alerts' },
        { kpi_key: 'challan_conversion_rate', label: 'Challan Conversion' },
      ]},
  ],
  adhoc: [
    { key: 'adhoc_summary', title: 'Ad-Hoc Insights', status: 'coming_soon',
      kpis: [
        { kpi_key: 'retention_money', label: 'Retention Money' },
        { kpi_key: 'bg_amount', label: 'Bank Guarantee' },
        { kpi_key: 'advance_balance', label: 'Advance Balance' },
        { kpi_key: 'security_deposit', label: 'Security Deposit' },
        { kpi_key: 'overdue_bills_count', label: 'Overdue Bills' },
      ]},
    { key: 'adhoc_kpis', title: 'Ad-Hoc KPIs', status: 'coming_soon',
      kpis: [
        { kpi_key: 'interest_accrued', label: 'Interest Accrued' },
        { kpi_key: 'overdue_amount', label: 'Overdue Amount' },
        { kpi_key: 'cash_burn_rate', label: 'Cash Burn Rate' },
        { kpi_key: 'highest_expense_category', label: 'Highest Expense Cat.' },
        { kpi_key: 'expense_category_count', label: 'Expense Categories' },
        { kpi_key: 'month_on_month_change', label: 'MoM Change' },
      ]},
  ],
};

// ══════════════════════════════════════════════════════════════════════════════
// FE-I2: Value Formatting + Loading Skeleton
// ══════════════════════════════════════════════════════════════════════════════

const formatValue = (value, unit) => {
  if (value === null || value === undefined) return '--';
  if (unit === 'INR') return `₹${Number(value).toLocaleString('en-IN')}`;
  if (unit === '%') return `${value}%`;
  if (unit === 'days') return `${value}d`;
  if (unit === 'count') return Number(value).toLocaleString('en-IN');
  if (unit === 'text') return String(value);
  return String(value);
};

const SkeletonCard = ({ isMetal }) => (
  <div style={{
    background: isMetal ? 'linear-gradient(160deg,#e2e8f0,#cbd5e1,#e2e8f0)' : 'linear-gradient(145deg,#f8fafc,#f1f5f9,#e2e8f0)',
    borderRadius: isMetal ? 16 : 20, padding: isMetal ? '18px 16px 14px' : 16,
    minHeight: 130,
  }}>
    <div style={{ width: 32, height: 24, borderRadius: 4, background: 'rgba(148,163,184,0.2)', marginBottom: 14 }} />
    <div style={{ width: '55%', height: 22, borderRadius: 6, background: 'rgba(148,163,184,0.15)', marginBottom: 8 }} />
    <div style={{ width: '70%', height: 10, borderRadius: 4, background: 'rgba(148,163,184,0.12)' }} />
    <style>{`@keyframes shimmer { 0% { opacity: 0.6; } 50% { opacity: 1; } 100% { opacity: 0.6; } }`}</style>
    <div style={{ animation: 'shimmer 1.5s ease-in-out infinite' }} />
  </div>
);

// ══════════════════════════════════════════════════════════════════════════════
// METALLIC CREDIT CARD SURFACE — for summary section cards ONLY
// Inspired by brushed gold, rose gold, matte black, silver metal cards
// Pure CSS: layered gradients + pseudo-element chip + embossed text
// ══════════════════════════════════════════════════════════════════════════════

const CARD_METAL = {
  gold: {
    base: '#c5a028',
    bg: `
      linear-gradient(175deg, rgba(255,255,255,0.18) 0%, transparent 35%, rgba(255,255,255,0.06) 50%, transparent 65%, rgba(255,255,255,0.12) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.08) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #e8c84a 0%, #d4a821 25%, #a37b10 50%, #d4a821 75%, #f0d860 100%)
    `,
    text: '#fff9e0', textShadow: '0 1px 2px rgba(120,80,0,0.6)', badgeBg: 'rgba(255,249,224,0.18)', badgeText: '#fff9e0',
    chipBg: 'linear-gradient(135deg, #d4a821 0%, #f0d860 40%, #d4a821 70%, #a37b10 100%)',
    chipRim: 'rgba(120,80,0,0.4)', shadow: '160,120,20',
    border: '1px solid rgba(255,249,224,0.25)',
  },
  rose_gold: {
    base: '#b07060',
    bg: `
      linear-gradient(175deg, rgba(255,255,255,0.15) 0%, transparent 30%, rgba(255,255,255,0.05) 50%, transparent 70%, rgba(255,255,255,0.10) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.06) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #e8b4a0 0%, #c07860 25%, #8b4835 50%, #c07860 75%, #e8c0b0 100%)
    `,
    text: '#fff1ee', textShadow: '0 1px 2px rgba(80,30,20,0.5)', badgeBg: 'rgba(255,241,238,0.18)', badgeText: '#fff1ee',
    chipBg: 'linear-gradient(135deg, #c07860, #e8b4a0 40%, #c07860 70%, #8b4835)',
    chipRim: 'rgba(80,30,20,0.4)', shadow: '180,100,80',
    border: '1px solid rgba(255,241,238,0.25)',
  },
  champagne: {
    base: '#d4b896',
    bg: `
      linear-gradient(175deg, rgba(255,255,255,0.28) 0%, transparent 30%, rgba(255,255,255,0.10) 50%, transparent 70%, rgba(255,255,255,0.20) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.09) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #f0dcc0 0%, #d4b896 25%, #b89870 50%, #d4b896 75%, #f0e4d0 100%)
    `,
    text: '#3a2800', textShadow: '0 1px 1px rgba(255,220,170,0.4)', badgeBg: 'rgba(60,40,0,0.12)', badgeText: '#5a3800',
    chipBg: 'linear-gradient(135deg, #d4b896, #f0dcc0 40%, #d4b896 70%, #b89870)',
    chipRim: 'rgba(120,80,40,0.25)', shadow: '180,150,110',
    border: '1px solid rgba(255,255,255,0.35)',
  },
  lavender: {
    base: '#a090c0',
    bg: `
      linear-gradient(175deg, rgba(255,255,255,0.22) 0%, transparent 30%, rgba(255,255,255,0.08) 50%, transparent 70%, rgba(255,255,255,0.16) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.07) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #c8b8e0 0%, #a090c0 25%, #7868a0 50%, #a090c0 75%, #d8c8f0 100%)
    `,
    text: '#1a1030', textShadow: '0 1px 1px rgba(200,180,230,0.4)', badgeBg: 'rgba(30,20,50,0.12)', badgeText: '#3a2860',
    chipBg: 'linear-gradient(135deg, #a090c0, #c8b8e0 40%, #a090c0 70%, #7868a0)',
    chipRim: 'rgba(60,40,80,0.25)', shadow: '140,120,180',
    border: '1px solid rgba(255,255,255,0.35)',
  },
  peach: {
    base: '#d8a090',
    bg: `
      linear-gradient(175deg, rgba(255,255,255,0.25) 0%, transparent 30%, rgba(255,255,255,0.08) 50%, transparent 70%, rgba(255,255,255,0.18) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.08) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #f0c8b8 0%, #d8a090 25%, #b87868 50%, #d8a090 75%, #f0d8c8 100%)
    `,
    text: '#301810', textShadow: '0 1px 1px rgba(240,190,170,0.4)', badgeBg: 'rgba(48,24,16,0.12)', badgeText: '#5a2818',
    chipBg: 'linear-gradient(135deg, #d8a090, #f0c8b8 40%, #d8a090 70%, #b87868)',
    chipRim: 'rgba(100,50,30,0.25)', shadow: '200,140,120',
    border: '1px solid rgba(255,255,255,0.35)',
  },
  silver: {
    base: '#a0a8b0',
    bg: `
      linear-gradient(175deg, rgba(255,255,255,0.25) 0%, transparent 30%, rgba(255,255,255,0.08) 50%, transparent 70%, rgba(255,255,255,0.15) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.07) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #d8dde3 0%, #b8c0c8 25%, #8a9098 50%, #b8c0c8 75%, #e0e5ea 100%)
    `,
    text: '#ffffff', textShadow: '0 1px 2px rgba(50,55,60,0.5)', badgeBg: 'rgba(255,255,255,0.20)', badgeText: '#ffffff',
    chipBg: 'linear-gradient(135deg, #b8c0c8, #e0e5ea 40%, #b8c0c8 70%, #8a9098)',
    chipRim: 'rgba(50,55,60,0.3)', shadow: '120,128,136',
    border: '1px solid rgba(255,255,255,0.30)',
  },
  chrome_blue: {
    base: '#1a3060',
    bg: `
      linear-gradient(175deg, rgba(255,255,255,0.12) 0%, transparent 30%, rgba(255,255,255,0.04) 50%, transparent 70%, rgba(255,255,255,0.08) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.05) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #4a80c0 0%, #2a5090 25%, #142850 50%, #2a5090 75%, #6090d0 100%)
    `,
    text: '#e0ecff', textShadow: '0 1px 2px rgba(10,20,40,0.6)', badgeBg: 'rgba(224,236,255,0.15)', badgeText: '#e0ecff',
    chipBg: 'linear-gradient(135deg, #2a5090, #4a80c0 40%, #2a5090 70%, #142850)',
    chipRim: 'rgba(10,20,40,0.4)', shadow: '40,70,120',
    border: '1px solid rgba(224,236,255,0.20)',
  },
  emerald: {
    base: '#1a5040',
    bg: `
      linear-gradient(175deg, rgba(255,255,255,0.12) 0%, transparent 30%, rgba(255,255,255,0.04) 50%, transparent 70%, rgba(255,255,255,0.08) 100%),
      repeating-linear-gradient(90deg, rgba(255,255,255,0) 0px, rgba(255,255,255,0.05) 2px, rgba(255,255,255,0) 4px),
      linear-gradient(160deg, #40b088 0%, #208060 25%, #104030 50%, #208060 75%, #50c098 100%)
    `,
    text: '#e0fff4', textShadow: '0 1px 2px rgba(10,40,30,0.6)', badgeBg: 'rgba(224,255,244,0.15)', badgeText: '#e0fff4',
    chipBg: 'linear-gradient(135deg, #208060, #40b088 40%, #208060 70%, #104030)',
    chipRim: 'rgba(10,40,30,0.4)', shadow: '30,100,80',
    border: '1px solid rgba(224,255,244,0.20)',
  },
};

// Deterministic metal assignment for summary KPIs (unique per section, NO black)
const SUMMARY_METAL_MAP = {
  // financial_summary (3 unique)
  total_revenue: 'gold', total_expenditure: 'rose_gold', net_position: 'chrome_blue',
  // operational_summary (8 unique)
  active_sites: 'emerald', inactive_sites: 'silver', total_parties: 'chrome_blue',
  total_challans: 'gold', pending_challans: 'rose_gold', unchecked_bills: 'champagne',
  unchecked_expenses: 'lavender', last_activity_days: 'peach',
  // adhoc_summary (5 unique)
  retention_money: 'chrome_blue', bg_amount: 'silver', advance_balance: 'gold',
  security_deposit: 'lavender', overdue_bills_count: 'rose_gold',
};

// ── METALLIC KPI CARD (credit card style) — shows real value from API ──
const MetallicKpiCard = React.memo(({ kpi, onCardClick }) => {
  const [hov, setHov] = useState(false);
  const metalKey = SUMMARY_METAL_MAP[kpi.kpi_key] || 'gold';
  const m = CARD_METAL[metalKey];
  const t = THEME[kpi.kpi_key] || DEFAULT_THEME;
  const displayValue = formatValue(kpi.value, kpi.unit);

  return (
    <div
      data-testid={`insight-card-${kpi.kpi_key}`}
      onClick={() => onCardClick?.(kpi)}
      onMouseEnter={() => setHov(true)}
      onMouseLeave={() => setHov(false)}
      style={{
        background: m.bg,
        borderRadius: 16,
        border: m.border,
        boxShadow: hov
          ? `0 8px 20px rgba(${m.shadow},0.35), 0 20px 50px rgba(${m.shadow},0.25), inset 0 1px 0 rgba(255,255,255,0.15)`
          : `0 4px 12px rgba(${m.shadow},0.25), 0 10px 30px rgba(${m.shadow},0.15), inset 0 1px 0 rgba(255,255,255,0.12)`,
        transform: hov ? 'translateY(-3px) scale(1.01)' : 'none',
        transition: 'transform 0.25s cubic-bezier(.4,0,.2,1), box-shadow 0.25s',
        padding: '18px 16px 14px',
        position: 'relative', overflow: 'hidden', cursor: 'pointer',
        minHeight: 130,
      }}
    >
      {/* Brushed highlight sweep */}
      <div style={{ position: 'absolute', top: '-20%', left: '-10%', width: '60%', height: '140%', background: 'linear-gradient(105deg, transparent 40%, rgba(255,255,255,0.08) 45%, rgba(255,255,255,0.18) 50%, rgba(255,255,255,0.08) 55%, transparent 60%)', pointerEvents: 'none', transform: hov ? 'translateX(120%)' : 'translateX(0)', transition: 'transform 0.6s ease' }} />

      {/* Chip (credit card style) */}
      <div style={{
        width: 32, height: 24, borderRadius: 4, marginBottom: 14,
        background: m.chipBg,
        border: `1px solid ${m.chipRim}`,
        boxShadow: `inset 0 1px 2px rgba(255,255,255,0.20), inset 0 -1px 1px rgba(0,0,0,0.15), 0 1px 3px rgba(0,0,0,0.15)`,
        position: 'relative',
      }}>
        {/* Chip inner lines */}
        <div style={{ position: 'absolute', top: 5, left: 5, width: 10, height: 14, borderRadius: 2, border: `0.5px solid ${m.chipRim}`, opacity: 0.5 }} />
        <div style={{ position: 'absolute', top: 10, left: 0, width: 32, height: '0.5px', background: m.chipRim, opacity: 0.4 }} />
        <div style={{ position: 'absolute', top: 0, left: 15, width: '0.5px', height: 24, background: m.chipRim, opacity: 0.3 }} />
      </div>

      {/* Category badge */}
      <div style={{ position: 'absolute', top: 14, right: 14 }}>
        <span style={{ fontSize: 7, fontWeight: 800, padding: '2px 8px', borderRadius: 10, background: m.badgeBg, color: m.badgeText, letterSpacing: '0.08em', textTransform: 'uppercase' }}>{t.cat}</span>
      </div>

      {/* Value */}
      <p style={{
        fontSize: 26, fontWeight: 900, color: m.text, margin: '0 0 4px',
        letterSpacing: '-0.02em', lineHeight: 1,
        textShadow: m.textShadow,
        fontVariantNumeric: 'tabular-nums',
      }}>{displayValue}</p>

      {/* Label */}
      <p style={{ fontSize: 10, color: m.text, fontWeight: 600, margin: '0 0 6px', opacity: 0.75, textShadow: m.textShadow }}>{kpi.label}</p>

      {/* Tap label */}
      <p style={{ fontSize: 7, color: m.text, fontWeight: 600, margin: 0, opacity: 0.45, letterSpacing: '0.05em' }}>TAP FOR DETAILS</p>
    </div>
  );
});

// ── KPI CARD (memoized) — uses metallic OR abstract icon, shows real value ──
const InsightCard = React.memo(({ kpi, isSummarySection, onCardClick }) => {
  const [hov, setHov] = useState(false);
  const t = THEME[kpi.kpi_key] || DEFAULT_THEME;
  const displayValue = formatValue(kpi.value, kpi.unit);

  // Metallic icon for summary sections, abstract for KPI sections
  const metallicEntry = ICON_REG_METALLIC[kpi.kpi_key];
  const abstractEntry = ICON_REG_ABSTRACT[kpi.kpi_key];

  const renderIcon = () => {
    if (isSummarySection && metallicEntry) {
      const { Comp, metal } = metallicEntry;
      return <Comp metal={metal} size={36} />;
    }
    if (abstractEntry) {
      const { AbsComp } = abstractEntry;
      return <AbsComp color={t.accent} size={32} />;
    }
    return <AbsSolidRing color={t.accent} size={32} />;
  };

  return (
    <div
      data-testid={`insight-card-${kpi.kpi_key}`}
      onClick={() => onCardClick?.(kpi)}
      onMouseEnter={() => setHov(true)}
      onMouseLeave={() => setHov(false)}
      style={{
        background: t.bg, borderRadius: 20,
        borderTop: '1.5px solid rgba(255,255,255,0.9)',
        borderLeft: '1px solid rgba(255,255,255,0.7)',
        borderRight: '1px solid rgba(255,255,255,0.3)',
        borderBottom: `3px solid rgba(${t.shadow},0.25)`,
        boxShadow: hov
          ? `0 6px 12px rgba(${t.shadow},0.18), 0 18px 40px rgba(${t.shadow},0.24)`
          : `0 2px 4px rgba(${t.shadow},0.10), 0 8px 20px rgba(${t.shadow},0.14), 0 1px 0 rgba(255,255,255,0.9) inset`,
        transform: hov ? 'translateY(-3px)' : 'none',
        transition: 'transform 0.22s cubic-bezier(.4,0,.2,1), box-shadow 0.22s',
        padding: 16, position: 'relative', overflow: 'hidden', cursor: 'pointer',
      }}
    >
      <div style={{ position: 'absolute', top: 0, right: 0, width: 80, height: 80, borderRadius: '50%', background: `radial-gradient(circle at top right, rgba(${t.shadow},0.10), transparent 70%)`, pointerEvents: 'none' }} />
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 14 }}>
        {renderIcon()}
        <span style={{ fontSize: 8, fontWeight: 800, padding: '2px 8px', borderRadius: 20, background: `rgba(${t.shadow},0.12)`, color: t.badge, letterSpacing: '0.04em' }}>{t.cat}</span>
      </div>
      <p style={{ fontSize: 24, fontWeight: 900, color: '#0f172a', margin: '0 0 4px', letterSpacing: '-0.03em', lineHeight: 1, fontVariantNumeric: 'tabular-nums' }}>
        {displayValue}
      </p>
      <p style={{ fontSize: 10, color: '#64748b', fontWeight: 600, margin: '0 0 8px' }}>{kpi.label}</p>
      <p style={{ fontSize: 8, color: '#94a3b8', fontWeight: 600, margin: 0, fontStyle: 'italic' }}>Tap for details</p>
    </div>
  );
});

// ── SECTION BLOCK ──
const SUMMARY_SECTIONS = new Set(['financial_summary', 'operational_summary', 'adhoc_summary']);

const SectionBlock = React.memo(({ section, loading, onCardClick }) => {
  const isSummary = SUMMARY_SECTIONS.has(section.key);
  const cols = isSummary ? 'repeat(auto-fill, minmax(200px, 1fr))' : 'repeat(auto-fill, minmax(170px, 1fr))';
  const statusLabel = section.status === 'ready' ? 'LIVE' : section.status === 'placeholder' ? 'COMING SOON' : section.status === 'degraded' ? 'PARTIAL' : section.status === 'shell' ? 'SHELL' : 'COMING SOON';
  const statusColor = section.status === 'ready' ? '#059669' : section.status === 'degraded' ? '#D97706' : '#64748b';
  const statusBg = section.status === 'ready' ? 'rgba(5,150,105,0.1)' : section.status === 'degraded' ? 'rgba(245,158,11,0.1)' : 'rgba(100,116,139,0.1)';

  return (
  <div style={{ marginBottom: 24 }} data-testid={`insight-section-${section.key}`}>
    <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14 }}>
      <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', letterSpacing: '0.12em', textTransform: 'uppercase', margin: 0 }}>
        {section.title}
      </p>
      <span style={{ fontSize: 8, fontWeight: 700, padding: '2px 8px', borderRadius: 10, background: statusBg, color: statusColor }}>{statusLabel}</span>
    </div>
    <div style={{ display: 'grid', gridTemplateColumns: cols, gap: 14 }}>
      {loading
        ? Array.from({ length: section.kpis?.length || 3 }).map((_, i) => <SkeletonCard key={i} isMetal={isSummary} />)
        : section.kpis.map(kpi =>
            isSummary
              ? <MetallicKpiCard key={kpi.kpi_key} kpi={kpi} onCardClick={onCardClick} />
              : <InsightCard key={kpi.kpi_key} kpi={kpi} isSummarySection={false} onCardClick={onCardClick} />
          )
      }
    </div>
  </div>
  );
});

// ── TAB ICONS (inline SVG, no deps) ──
const TabIconFinancial = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M2 11L5 5L8 8L12 3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/></svg>
);
const TabIconOperational = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><rect x="1" y="7" width="3" height="6" rx="0.5" fill="currentColor" opacity="0.5"/><rect x="5.5" y="4" width="3" height="9" rx="0.5" fill="currentColor" opacity="0.7"/><rect x="10" y="1" width="3" height="12" rx="0.5" fill="currentColor"/></svg>
);
const TabIconAdhoc = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><polygon points="7,1 9,5 13,5.5 10,8.5 11,12.5 7,10.5 3,12.5 4,8.5 1,5.5 5,5" fill="currentColor" opacity="0.8"/></svg>
);

const TABS = [
  { key: 'financial', label: 'Financial', Icon: TabIconFinancial, color: '#10B981', count: 13 },
  { key: 'operational', label: 'Operational', Icon: TabIconOperational, color: '#3B82F6', count: 17 },
  { key: 'adhoc', label: 'Ad-Hoc', Icon: TabIconAdhoc, color: '#F59E0B', count: 11 },
];

// ══════════════════════════════════════════════════════════════════════════════
// FE-I3.1 + FE-I3.2 + FE-I3.3: KPI Detail Modal — Full Content + Breakdown + Null UX
// Uses Radix Dialog for ESC/backdrop/scroll-lock. No extra API calls.
// ══════════════════════════════════════════════════════════════════════════════

const SOURCE_LABELS = {
  partb_wrapper: 'Current Status (Part-B) canonical',
  s10a_endpoint: 'Company Report v1 section endpoint',
  insights_own_query: 'Insights v1 compute',
  derived_only: 'Derived from other KPIs',
};

const FILTER_CHIP_LABELS = { from_to: 'Date Range', site_id: 'Site', party_type: 'Party Type' };

const FilterChip = ({ filterKey, filterVal }) => {
  const label = FILTER_CHIP_LABELS[filterKey] || filterKey;
  const isActive = filterVal === 'apply';
  const isMuted = filterVal === 'ignore' || filterVal === 'na' || filterVal === 'tbd' || filterVal === 'derived';
  const displayVal = filterVal === 'apply' ? 'Active'
    : filterVal === 'ignore' ? 'Ignored'
    : filterVal === 'na' ? 'N/A'
    : filterVal === 'tbd' ? 'TBD'
    : filterVal === 'derived' ? 'Derived'
    : filterVal;
  return (
    <span data-testid={`filter-chip-${filterKey}`} style={{
      display: 'inline-flex', alignItems: 'center', gap: 4,
      fontSize: 10, fontWeight: 700, padding: '3px 10px', borderRadius: 8,
      background: isActive ? '#ecfdf5' : '#f8fafc',
      color: isActive ? '#059669' : '#94a3b8',
      border: `1px solid ${isActive ? '#a7f3d0' : '#e2e8f0'}`,
      opacity: isMuted ? 0.7 : 1,
    }}>
      <span style={{ width: 5, height: 5, borderRadius: '50%', background: isActive ? '#10b981' : '#cbd5e1' }} />
      {label}: {displayVal}
    </span>
  );
};

const KpiDetailModal = React.memo(({ kpi, catalogEntry, isOpen, onClose }) => {
  if (!kpi) return null;
  const t = THEME[kpi.kpi_key] || DEFAULT_THEME;
  const kpiId = catalogEntry?.id ?? '?';
  const kpiLabel = catalogEntry?.label || kpi.label || kpi.kpi_key;
  const displayValue = formatValue(kpi.value, kpi.unit);
  const isSchemaPending = kpi.meta?.source === 'schema_pending' || catalogEntry?.formula_text?.startsWith('TBD');
  const isNull = kpi.value === null || kpi.value === undefined;
  const schemaPendingNote = kpi.meta?.note || (catalogEntry?.formula_text?.startsWith('TBD') ? catalogEntry.formula_text.replace('TBD — ', '') : null);
  const nullReason = isNull
    ? (isSchemaPending ? 'Pending schema' : 'Insufficient data')
    : null;
  const sourceLabel = SOURCE_LABELS[catalogEntry?.compute_source] || catalogEntry?.compute_source || '—';
  const sourceRaw = catalogEntry?.compute_source || null;
  const hasDrilldown = !!catalogEntry?.drilldown;

  return (
    <DialogPrimitive.Root open={isOpen} onOpenChange={v => { if (!v) onClose(); }}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay
          data-testid="kpi-modal-overlay"
          style={{
            position: 'fixed', inset: 0, zIndex: 100,
            background: 'rgba(15,23,42,0.45)',
            backdropFilter: 'blur(6px)', WebkitBackdropFilter: 'blur(6px)',
            animation: 'kpiModalFadeIn 0.18s ease-out',
          }}
        />
        <DialogPrimitive.Content
          data-testid="kpi-detail-modal"
          aria-describedby={undefined}
          style={{
            position: 'fixed', left: '50%', top: '50%', zIndex: 101,
            transform: 'translate(-50%, -50%)',
            width: 'min(440px, calc(100vw - 32px))',
            maxHeight: 'calc(100vh - 48px)',
            display: 'flex', flexDirection: 'column',
            background: '#ffffff',
            borderRadius: 20,
            boxShadow: `0 24px 80px rgba(${t.shadow},0.18), 0 8px 24px rgba(0,0,0,0.12)`,
            border: `1px solid rgba(${t.shadow},0.12)`,
            animation: 'kpiModalSlideIn 0.22s cubic-bezier(.4,0,.2,1)',
            outline: 'none',
          }}
        >
          {/* ── HEADER ── */}
          <div data-testid="kpi-modal-header" style={{
            padding: '18px 20px 14px',
            borderBottom: '1px solid #f1f5f9',
            display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            flexShrink: 0,
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{
                display: 'inline-flex', alignItems: 'center', gap: 4,
                fontSize: 9, fontWeight: 800, padding: '3px 10px', borderRadius: 10,
                background: `rgba(${t.shadow},0.10)`, color: t.badge,
                letterSpacing: '0.06em', textTransform: 'uppercase',
              }}>
                <svg width="10" height="10" viewBox="0 0 10 10" fill="none">
                  <circle cx="5" cy="5" r="3.5" fill={t.accent} opacity="0.8" />
                </svg>
                {t.cat}
              </span>
              <span style={{ fontSize: 9, fontWeight: 700, color: '#94a3b8' }}>#{kpiId}</span>
            </div>
            <DialogPrimitive.Close asChild>
              <button
                data-testid="kpi-modal-close-x"
                style={{
                  width: 30, height: 30, borderRadius: 8, border: '1px solid #e2e8f0',
                  background: '#f8fafc', display: 'flex', alignItems: 'center', justifyContent: 'center',
                  cursor: 'pointer', transition: 'background 0.15s',
                }}
                onMouseEnter={e => { e.currentTarget.style.background = '#f1f5f9'; }}
                onMouseLeave={e => { e.currentTarget.style.background = '#f8fafc'; }}
              >
                <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
                  <path d="M3.5 3.5L10.5 10.5M10.5 3.5L3.5 10.5" stroke="#64748b" strokeWidth="1.5" strokeLinecap="round" />
                </svg>
              </button>
            </DialogPrimitive.Close>
          </div>

          {/* ── TITLE + VALUE BAR ── */}
          <div style={{ padding: '14px 20px 0', flexShrink: 0 }}>
            <DialogPrimitive.Title style={{
              margin: 0, fontSize: 16, fontWeight: 800, color: '#0f172a',
              letterSpacing: '-0.01em', lineHeight: 1.3,
            }}>
              {kpiLabel}
            </DialogPrimitive.Title>
            {/* Current Value display */}
            <div data-testid="kpi-modal-value" style={{
              display: 'flex', alignItems: 'baseline', gap: 6, marginTop: 8, flexWrap: 'wrap',
            }}>
              <span style={{
                fontSize: 22, fontWeight: 900, color: isNull ? '#94a3b8' : t.accent,
                letterSpacing: '-0.02em', fontVariantNumeric: 'tabular-nums',
              }}>
                {isNull ? '—' : displayValue}
              </span>
              {isNull && nullReason && (
                <span data-testid="kpi-modal-null-reason" style={{
                  fontSize: 10, fontWeight: 700, color: isSchemaPending ? '#d97706' : '#64748b',
                  background: isSchemaPending ? '#fffbeb' : '#f1f5f9',
                  padding: '2px 8px', borderRadius: 6,
                  border: `1px solid ${isSchemaPending ? '#fef3c7' : '#e2e8f0'}`,
                }}>{nullReason}</span>
              )}
              {!isNull && kpi.unit && (
                <span style={{ fontSize: 10, fontWeight: 600, color: '#94a3b8' }}>{kpi.unit}</span>
              )}
            </div>
            {/* Schema-pending field note + action hint */}
            {isNull && isSchemaPending && (
              <div data-testid="kpi-modal-schema-hint" style={{ marginTop: 6 }}>
                {schemaPendingNote && (
                  <p style={{ fontSize: 11, color: '#92400e', margin: '0 0 2px', lineHeight: 1.4 }}>
                    {schemaPendingNote}
                  </p>
                )}
                <p style={{ fontSize: 10, color: '#94a3b8', margin: 0, fontStyle: 'italic' }}>
                  Will be enabled after schema update (vNext)
                </p>
              </div>
            )}
          </div>

          {/* ── SCROLLABLE BODY ── */}
          <div data-testid="kpi-modal-body" style={{
            flex: 1, overflowY: 'auto', padding: '16px 20px 0',
            minHeight: 0,
          }}>
            {/* WHAT IS THIS? */}
            <div style={{ marginBottom: 20 }}>
              <p data-testid="kpi-modal-section-what" style={sectionHeadingStyle}>WHAT IS THIS?</p>
              <p style={sectionBodyStyle}>
                {catalogEntry?.definition || '—'}
              </p>
            </div>

            {/* FORMULA */}
            <div style={{ marginBottom: 20 }}>
              <p data-testid="kpi-modal-section-formula" style={sectionHeadingStyle}>FORMULA</p>
              <div data-testid="kpi-modal-formula-block" style={{
                background: '#f8fafc', borderRadius: 10, padding: '10px 14px',
                border: '1px solid #e2e8f0', userSelect: 'text',
              }}>
                <code style={{ fontSize: 11, color: '#334155', fontFamily: '"SF Mono", "Fira Code", "Consolas", monospace', lineHeight: 1.6, wordBreak: 'break-all', whiteSpace: 'pre-wrap' }}>
                  {catalogEntry?.formula_text || '—'}
                </code>
              </div>
            </div>

            {/* DATA SOURCE */}
            <div style={{ marginBottom: 20 }}>
              <p data-testid="kpi-modal-section-source" style={sectionHeadingStyle}>DATA SOURCE</p>
              <p data-testid="kpi-modal-source-label" style={{ ...sectionBodyStyle, fontWeight: 600, marginBottom: 2 }}>
                {sourceLabel}
              </p>
              {sourceRaw && sourceRaw !== sourceLabel && (
                <p data-testid="kpi-modal-source-raw" style={{ fontSize: 10, color: '#94a3b8', margin: 0, fontFamily: 'monospace' }}>
                  {sourceRaw}
                </p>
              )}
            </div>

            {/* FILTERS APPLIED */}
            <div style={{ marginBottom: 16 }}>
              <p data-testid="kpi-modal-section-filters" style={sectionHeadingStyle}>FILTERS APPLIED</p>
              {catalogEntry?.filter_matrix ? (
                <div data-testid="kpi-modal-filter-chips" style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                  {Object.entries(catalogEntry.filter_matrix).map(([k, v]) => (
                    <FilterChip key={k} filterKey={k} filterVal={v} />
                  ))}
                </div>
              ) : (
                <p style={sectionBodyStyle}>—</p>
              )}
            </div>

            {/* BREAKDOWN (FE-I3.3) */}
            <div data-testid="kpi-modal-section-breakdown" style={{ marginBottom: 8 }}>
              <p style={sectionHeadingStyle}>BREAKDOWN</p>
              {hasDrilldown ? (
                <div style={{
                  background: '#f8fafc', borderRadius: 10, padding: '10px 14px',
                  border: '1px solid #e2e8f0',
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
                    <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
                      <rect x="1" y="1" width="10" height="10" rx="2" stroke="#94a3b8" strokeWidth="1.2" fill="none" />
                      <line x1="4" y1="4" x2="8" y2="4" stroke="#94a3b8" strokeWidth="1" />
                      <line x1="4" y1="6" x2="7" y2="6" stroke="#94a3b8" strokeWidth="1" />
                      <line x1="4" y1="8" x2="6" y2="8" stroke="#94a3b8" strokeWidth="1" />
                    </svg>
                    <span style={{ fontSize: 11, fontWeight: 700, color: '#475569' }}>
                      Drilldown available
                    </span>
                  </div>
                  <p style={{ fontSize: 10, color: '#94a3b8', margin: '0 0 2px', fontFamily: 'monospace' }}>
                    source: {catalogEntry.drilldown.source}
                  </p>
                  <p style={{ fontSize: 10, color: '#94a3b8', margin: 0, fontStyle: 'italic' }}>
                    Breakdown coming soon
                  </p>
                </div>
              ) : (
                <p data-testid="kpi-modal-breakdown-coming-soon" style={{ ...sectionBodyStyle, color: '#94a3b8', fontStyle: 'italic' }}>
                  Breakdown coming soon
                </p>
              )}
            </div>
          </div>

          {/* ── FOOTER ── */}
          <div data-testid="kpi-modal-footer" style={{
            padding: '14px 20px 16px',
            borderTop: '1px solid #f1f5f9',
            flexShrink: 0,
          }}>
            <DialogPrimitive.Close asChild>
              <button
                data-testid="kpi-modal-close-btn"
                style={{
                  width: '100%', padding: '10px 0', borderRadius: 12,
                  background: `linear-gradient(135deg, ${t.accent}, ${t.accent}dd)`,
                  color: '#fff', fontSize: 12, fontWeight: 700,
                  border: 'none', cursor: 'pointer',
                  boxShadow: `0 4px 12px rgba(${t.shadow},0.25)`,
                  transition: 'opacity 0.15s',
                }}
                onMouseEnter={e => { e.currentTarget.style.opacity = '0.9'; }}
                onMouseLeave={e => { e.currentTarget.style.opacity = '1'; }}
              >
                Close
              </button>
            </DialogPrimitive.Close>
          </div>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
});

/* Shared styles for modal section headings/body */
const sectionHeadingStyle = {
  fontSize: 9, fontWeight: 800, color: '#94a3b8',
  letterSpacing: '0.12em', textTransform: 'uppercase', margin: '0 0 6px',
};
const sectionBodyStyle = { fontSize: 13, color: '#475569', lineHeight: 1.55, margin: 0 };

/* Modal animation keyframes (injected once) */
const ModalStyles = () => (
  <style>{`
    @keyframes kpiModalFadeIn { from { opacity: 0; } to { opacity: 1; } }
    @keyframes kpiModalSlideIn { from { opacity: 0; transform: translate(-50%, -48%) scale(0.96); } to { opacity: 1; transform: translate(-50%, -50%) scale(1); } }
  `}</style>
);

// ── MAIN COMPONENT (with API wiring) ──
const CompanyInsightsShell = ({ onClose }) => {
  const [activeTab, setActiveTab] = useState('financial');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [liveData, setLiveData] = useState(null);
  const [registry, setRegistry] = useState(null);
  const [meta, setMeta] = useState(null);
  const [selectedKpi, setSelectedKpi] = useState(null);

  // Build catalog lookup from registry (for modal)
  const catalogMap = {};
  if (registry?.catalog_v1) {
    registry.catalog_v1.forEach(r => { catalogMap[r.kpi_key] = r; });
  }

  // Build label map from registry
  const registryLabelMap = {};
  if (registry?.catalog) {
    registry.catalog.forEach(r => { registryLabelMap[r.kpi_key] = r.display_name || r.kpi_key; });
  }

  // Merge API data with static shell (fallback-first)
  const mergedSections = useCallback(() => {
    const staticSections = SECTIONS[activeTab] || [];
    if (!liveData?.sections) return staticSections;

    const apiMap = {};
    liveData.sections.forEach(s => { apiMap[s.key] = s; });

    return staticSections.map(ss => {
      const apiSection = apiMap[ss.key];
      if (!apiSection) return ss;

      // Merge KPIs: use API values, fallback to static label
      const mergedKpis = ss.kpis.map(staticKpi => {
        const apiKpi = apiSection.kpis?.find(k => k.kpi_key === staticKpi.kpi_key);
        return {
          kpi_key: staticKpi.kpi_key,
          label: registryLabelMap[staticKpi.kpi_key] || staticKpi.label,
          value: apiKpi?.value ?? null,
          unit: apiKpi?.unit || '',
          meta: apiKpi?.meta || {},
        };
      });

      return {
        ...ss,
        status: apiSection.status || ss.status,
        title: apiSection.title || ss.title,
        kpis: mergedKpis,
      };
    });
  }, [activeTab, liveData, registryLabelMap]);

  // Fetch data on mount
  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) { setLoading(false); setError('Not authenticated'); return; }
    const headers = { Authorization: `Bearer ${token}` };

    setLoading(true);
    setError(null);

    Promise.allSettled([
      axios.get(`${API}/api/dashboard/company-insights/insights_v1`, { headers }),
      axios.get(`${API}/api/dashboard/company-insights/insights_registry_v1`, { headers }),
    ]).then(([insightsRes, registryRes]) => {
      if (insightsRes.status === 'fulfilled') {
        setLiveData(insightsRes.value.data);
        setMeta(insightsRes.value.data.meta);
      }
      if (registryRes.status === 'fulfilled') {
        setRegistry(registryRes.value.data);
      }
      // If insights failed but registry worked, still show shell
      if (insightsRes.status === 'rejected' && registryRes.status === 'rejected') {
        setError('APIs unavailable — showing shell');
      }
    }).catch(() => {
      setError('Network error — showing shell');
    }).finally(() => {
      setLoading(false);
    });
  }, []);

  const sections = mergedSections();

  // Dynamic tab counts from live data
  const tabCounts = { financial: 13, operational: 17, adhoc: 11 };
  if (liveData?.sections) {
    const countByTab = {};
    liveData.sections.forEach(s => {
      countByTab[s.tab] = (countByTab[s.tab] || 0) + (s.kpis?.length || 0);
    });
    Object.keys(countByTab).forEach(t => { tabCounts[t] = countByTab[t]; });
  }

  const isLive = !!liveData?.sections;
  const dbQueries = meta?.db_queries ?? 0;

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: PAGE_BG }} data-testid="company-insights-shell">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-6">
        {/* ── HEADER ── */}
        <div style={{ background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 18, boxShadow: '0 2px 8px rgba(0,0,0,0.04)', padding: '18px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            {onClose && (
              <button onClick={onClose} data-testid="insights-close-btn"
                style={{ width: 36, height: 36, borderRadius: 10, display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.2)', cursor: 'pointer' }}>
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M10 4L6 8L10 12" stroke="#0d9488" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/></svg>
              </button>
            )}
            <IconATM metal="emerald" size={44} />
            <div>
              <h1 style={{ fontSize: 20, fontWeight: 900, color: '#0f172a', margin: 0, letterSpacing: '-0.02em' }} data-testid="insights-title">Company Insights</h1>
              <p style={{ fontSize: 10, color: '#94a3b8', margin: '3px 0 0' }}>
                41 KPIs · 3 Tabs · {isLive ? 'Live Data' : 'UI Shell'}
                {isLive && <span style={{ color: '#059669', fontWeight: 700 }}> · {dbQueries} DB queries</span>}
              </p>
            </div>
          </div>
          {error && (
            <span data-testid="insights-error-badge" style={{ fontSize: 9, fontWeight: 700, padding: '3px 10px', borderRadius: 10, background: 'rgba(245,158,11,0.1)', color: '#D97706' }}>{error}</span>
          )}
        </div>

        {/* ── TABS ── */}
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
                <span style={{
                  fontSize: 9, fontWeight: 800, padding: '1px 6px', borderRadius: 8,
                  background: active ? 'rgba(255,255,255,0.25)' : 'rgba(100,116,139,0.1)',
                  color: active ? '#fff' : '#94a3b8',
                }}>{tabCounts[tab.key]}</span>
              </button>
            );
          })}
        </div>

        {/* ── SECTIONS ── */}
        {sections.map(s => <SectionBlock key={s.key} section={s} loading={loading} onCardClick={kpi => setSelectedKpi(kpi)} />)}

        {/* ── FOOTER ── */}
        <div style={{ textAlign: 'center', padding: '8px 0' }}>
          <p style={{ fontSize: 9, color: '#cbd5e1', fontWeight: 600 }}>
            {isLive
              ? `v1 live · ${dbQueries} DB queries · ${meta?.perf_ms ?? '?'}ms`
              : 'v1 shell · 0 DB queries · Static UI'
            }
          </p>
        </div>
      </div>

      {/* ── KPI DETAIL MODAL (FE-I3.1) ── */}
      <ModalStyles />
      <KpiDetailModal
        kpi={selectedKpi}
        catalogEntry={selectedKpi ? catalogMap[selectedKpi.kpi_key] : null}
        isOpen={!!selectedKpi}
        onClose={() => setSelectedKpi(null)}
      />
    </div>
  );
};

export default CompanyInsightsShell;
