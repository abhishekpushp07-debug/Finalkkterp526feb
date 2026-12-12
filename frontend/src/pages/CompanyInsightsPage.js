import React, { useState, useEffect, useCallback } from 'react';
import { createPortal } from 'react-dom';
import { reportApi } from '../components/insights/insightModalKit';
import * as DialogPrimitive from '@radix-ui/react-dialog';
import { FONT_SANS, HOME_TOKENS } from '../components/home/homeTheme';
import { DotPill, Eyebrow, HomeStyles, ModeToggle } from '../components/home/HomeKit';
import { EliteMetalCard, InsightSkeleton, SlateInsightCard } from '../components/insights/InsightCards';
import {
  SupplierAggModal,
  PartyAggModal,
  ConcurrentSupplierModal,
  ConcurrentPartyModal,
  LoanAggregateModal,
  ExpenseAggregateModal,
  TotalDuesModal,
} from '../components/KpiDrilldownModals';
import { getDrilldownModal } from '../components/DrilldownRegistry';
import { FileSpreadsheet, FileText } from 'lucide-react';
import { ExportButtons, QuickRange, exportSummaryDetail } from '../components/reports/rangeExportKit';
import { FullscreenToggle } from '../components/ui/fullscreen-toggle';
import { useDrillPage } from '../hooks/useDrillPage';
import { DrillBack, DrillStyleSwitch, drillPageProps } from '../components/DrillPageParts';
import { useAuth } from '../context/AuthContext';
import { PrintSheet } from '../components/print/PrintSheet';
import { exportScreenExcel, money } from '../utils/screenExcel';

const API = '';

// ══════════════════════════════════════════════════════════════════════════════
// Company Insights — Real Part A KPIs from detailed-analysis endpoint
// Same metallic/abstract design language, real formulas + data
// ══════════════════════════════════════════════════════════════════════════════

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
  Cumulative: { bg: 'linear-gradient(145deg,#f8fafc,#e2e8f0,#cbd5e1)', accent: '#475569', shadow: '51,65,85', badge: '#334155', cat: 'SIRF JAANKARI' },
};
const DEFAULT_THEME = { bg: 'linear-gradient(145deg,#f8fafc,#f1f5f9,#e2e8f0)', accent: '#64748B', shadow: '100,116,139', badge: '#475569', cat: 'KPI' };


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
  cumulative:      ['Cumulative'],   // Phase 3 (owner 2026-12-07 §9): sirf dikhane ke liye, kisi total mein nahi
};

// Summary groups (first group in each tab gets metallic cards)
const SUMMARY_GROUPS = new Set(['Revenue', 'Profit', 'Finance']);

// Metal offset per tab for different color cycles

const formatValue = (value, type) => {
  if (value === null || value === undefined) return '--';
  if (type === 'currency') return `${Number(value) < 0 ? '−' : ''}₹${Math.abs(Number(value)).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  if (type === 'percent') return `${Number(value) < 0 ? '−' : ''}${Math.abs(Number(value)).toFixed(1)}%`;
  if (type === 'number' || type === 'count') return Number(value).toLocaleString('en-IN');
  return String(value);
};

// ── SECTION BLOCK ──
const SectionBlock = React.memo(({ groupName, kpis, isSummary, loading, onCardClick, tk }) => {
  const theme = GROUP_THEMES[groupName] || DEFAULT_THEME;
  const cols = isSummary ? 'repeat(auto-fill, minmax(min(100%, 260px), 1fr))' : 'repeat(auto-fill, minmax(min(100%, 210px), 1fr))';
  return (
    <section style={{ marginBottom: 34 }} data-testid={`insight-section-${groupName}`}>
      <div data-print-head="" style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16, flexWrap: 'wrap' }}>
        <p style={{ fontFamily: FONT_SANS, fontSize: 11, fontWeight: 700, color: tk.muted, letterSpacing: '0.3em', textTransform: 'uppercase', margin: 0 }}>{groupName}</p>
        <DotPill color="#2BC48A" tk={tk}>Live</DotPill>
        <span style={{ fontFamily: FONT_SANS, fontSize: 11, fontWeight: 700, color: tk.faint }}>{kpis.length}</span>
        <span style={{ flex: 1, minWidth: 40, height: 1, background: `linear-gradient(90deg, ${tk.border}, transparent)` }} />
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: cols, gap: 16 }}>
        {loading
          ? Array.from({ length: 3 }).map((_, i) => <InsightSkeleton key={i} metal={isSummary} tk={tk} />)
          : kpis.map((kpi, idx) => isSummary
            ? <EliteMetalCard key={kpi.no} kpi={kpi} theme={theme} value={formatValue(kpi.value, kpi.type)} onCardClick={onCardClick} delay={idx * 60} />
            : <SlateInsightCard key={kpi.no} kpi={kpi} theme={theme} value={formatValue(kpi.value, kpi.type)} tk={tk}
                Icon={ABS_ICONS[(kpi.no - 1) % ABS_ICONS.length]} onCardClick={onCardClick} delay={idx * 50} />)}
      </div>
    </section>
  );
});

// ── TAB ICONS ──
const TabIconRevenue = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M2 11L5 5L8 8L12 3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/></svg>
);
const TabIconProfit = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><rect x="1" y="7" width="3" height="6" rx="0.5" fill="currentColor" opacity="0.5"/><rect x="5.5" y="4" width="3" height="9" rx="0.5" fill="currentColor" opacity="0.7"/><rect x="10" y="1" width="3" height="12" rx="0.5" fill="currentColor"/></svg>
);
const TabIconCumulative = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M1 12h12M3 9.5h8M5 7h4M6.2 4.5h1.6" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/></svg>
);
const TabIconFinance = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><polygon points="7,1 9,5 13,5.5 10,8.5 11,12.5 7,10.5 3,12.5 4,8.5 1,5.5 5,5" fill="currentColor" opacity="0.8"/></svg>
);

const TABS = [
  { key: 'revenue_cost',    label: 'Financials',          Icon: TabIconRevenue, color: '#10B981' },
  { key: 'profit_dues',     label: 'Status',              Icon: TabIconProfit,  color: '#F59E0B' },
  { key: 'finance_reports', label: 'Ad-Hoc',              Icon: TabIconFinance, color: '#3B82F6' },
  { key: 'cumulative',      label: 'Cumulative',          Icon: TabIconCumulative, color: '#64748B' },
];

// ══════════════════════════════════════════════════════════════════════════════
// KPI DETAIL MODAL — Rich drilldown matching Company Report quality
// ══════════════════════════════════════════════════════════════════════════════

// ── EXPORT: Summary = the KPI cards on screen; Detail = each card's breakdown lines ──
const exportValue = kpi => (kpi.type === 'percent' && kpi.value != null ? `${Number(kpi.value).toFixed(1)}%` : kpi.value ?? '');
const periodText = period => (period ? `${period.from} to ${period.to}` : '');
const kpiDetailRows = kpi => [
  ...(kpi.details?.extra_sections || []).flatMap(sec => (sec.rows || []).map(r => [kpi.no, kpi.label, sec.title, String(r.label ?? '').replace(/^= /, ''), r.value ?? ''])),
  ...(kpi.details?.site_breakdown || []).map(s => [kpi.no, kpi.label, 'Site-wise', s.site, s.value ?? 0]),
];
// Screen order: tab -> group -> card. Excel and the print page follow it card for card.
const screenCards = grouped => TABS.flatMap(tab => TAB_GROUPS[tab.key].flatMap(group => (grouped[group] || []).map(kpi => ({ tab: tab.label, group, kpi }))));
const siteRows = kpi => kpi.details?.site_breakdown || [];
const insightsExcel = (grouped, period, companyName) => {
  const cards = screenCards(grouped);
  const siteWise = cards.filter(card => siteRows(card.kpi).length > 0);
  const cell = (kpi, value) => (value == null ? '' : kpi.type === 'currency' ? money(value) : kpi.type === 'percent' ? `${Number(value).toFixed(1)}%` : value);
  const extra = cards.flatMap(({ kpi }) => (kpi.details?.extra_sections || []).flatMap(sec => (sec.rows || []).map(r => [kpi.no, kpi.label, sec.title, String(r.label ?? '').replace(/^= /, ''), r.value ?? ''])));
  return exportScreenExcel(`company_insights_${period?.from}_to_${period?.to}`, [
    { name: 'Cards', rows: [['Company Insights', companyName || ''], ['Period', periodText(period)], [],
      ['Tab', 'Group', '#', 'Card', 'Value'], ...cards.map(({ tab, group, kpi }) => [tab, group, kpi.no, kpi.label, cell(kpi, kpi.value)])] },
    { name: 'Site-wise', rows: [['Site-wise hisaab · har card, har site'], ['Period', periodText(period)], [], ['#', 'Card', 'Site', 'Value'],
      ...siteWise.flatMap(({ kpi }) => [...siteRows(kpi).map(row => [kpi.no, kpi.label, row.site, money(row.value)]),
        [kpi.no, kpi.label, 'Total', money(siteRows(kpi).reduce((sum, row) => sum + (row.value || 0), 0))], []])] },
    ...(extra.length ? [{ name: 'Card breakdown', rows: [['#', 'Card', 'Section', 'Particular', 'Value'], ...extra] }] : []),
  ]);
};
const kpiExport = (kpi, period) => ({
  filename: `kpi_${kpi.no}_${period?.from}_to_${period?.to}`, title: `KPI #${kpi.no} · ${kpi.label}`, period: periodText(period),
  summary: { head: ['Particular', 'Value'], rows: [['KPI', kpi.label], ['Value', exportValue(kpi)], ['Group', kpi.group || ''], ['What is this', kpi.details?.note || ''], ['Formula', kpi.details?.formula || ''], ['Data source', kpi.details?.data_source || '']] },
  detail: { head: ['Section', 'Particular', 'Value'], rows: kpiDetailRows(kpi).map(r => r.slice(2)) },
});

const fmtCurrency = (v) => {
  if (v === null || v === undefined) return '--';
  const n = Number(v);
  const prefix = n < 0 ? '-' : '';
  return `${prefix}₹${Math.abs(n).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
};

const ModalSection = ({ icon, title, accent, shadow, children }) => (
  <div style={{ borderRadius: 14, overflow: 'hidden', border: `1px solid rgba(${shadow},0.14)`, marginBottom: 12 }}>
    <div style={{ padding: '10px 16px', background: `rgba(${shadow},0.07)`, display: 'flex', alignItems: 'center', gap: 8 }}>
      <span style={{ fontSize: 14 }}>{icon}</span>
      <p style={{ fontSize: 11, fontWeight: 800, color: accent, textTransform: 'uppercase', letterSpacing: '0.1em', margin: 0 }}>{title}</p>
    </div>
    <div style={{ padding: '12px 16px', background: '#fff' }}>{children}</div>
  </div>
);

const KpiDetailModal = React.memo(({ kpi, isOpen, onClose, period }) => {
  const page = useDrillPage('insights', onClose, isOpen && !!kpi);   // audit item: the old KPI detail opens as a full page with ‹ Back too
  if (!kpi) return null;
  const t = GROUP_THEMES[kpi.group] || DEFAULT_THEME;
  const d = kpi.details || {};
  const isNeg = ['currency', 'percent'].includes(kpi.type) && kpi.value < 0;
  const valColor = isNeg ? '#dc2626' : t.accent;
  const displayVal = kpi.type === 'currency' ? fmtCurrency(kpi.value)
    : kpi.type === 'percent' ? formatValue(kpi.value, 'percent')
    : kpi.type === 'count' ? Number(kpi.value).toLocaleString('en-IN')
    : String(kpi.value ?? '--');

  return (
    <DialogPrimitive.Root open={isOpen} onOpenChange={v => { if (!v) onClose(); }}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay data-testid="kpi-modal-overlay" style={{
          position: 'fixed', inset: 0, zIndex: 9999, background: 'rgba(15,23,42,0.55)',
          backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'flex-end', justifyContent: 'center',
        }} />
        <DialogPrimitive.Content data-testid="kpi-detail-modal" data-fs-panel="" {...drillPageProps(page)} aria-describedby={undefined} style={{
          position: 'fixed', left: '50%', bottom: 0, zIndex: 10000,
          transform: 'translateX(-50%)',
          width: 'min(980px, 100vw)', maxHeight: '94vh',
          background: '#f8fafc', borderRadius: '24px 24px 0 0',
          overflow: 'hidden', display: 'flex', flexDirection: 'column',
          boxShadow: '0 -8px 48px rgba(0,0,0,0.18)',
          animation: 'kpiSlideUp 0.28s cubic-bezier(.4,0,.2,1)', outline: 'none',
        }}>
          <style>{`@keyframes kpiSlideUp { from { transform: translateX(-50%) translateY(60px); opacity: 0; } to { transform: translateX(-50%) translateY(0); opacity: 1; } }`}</style>

          {/* ── COLORED HEADER ── */}
          <div data-testid="kpi-modal-header" style={{
            padding: '20px 20px 16px', background: t.bg,
            borderBottom: `2px solid rgba(${t.shadow},0.12)`, flexShrink: 0,
          }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', flexWrap: 'wrap', rowGap: 10 }}>
              {page && <div style={{ marginRight: 10 }}><DrillBack page onClose={onClose} tone="dark" testId="kpi-modal-back" /></div>}
              <div style={{ flex: '1 1 160px', minWidth: 0, paddingRight: 12 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
                  <span style={{ fontSize: 13, fontWeight: 800, color: t.accent, textTransform: 'uppercase', letterSpacing: '0.12em' }}>{t.cat}</span>
                  <span style={{ fontSize: 13, color: '#94a3b8', background: '#f1f5f9', padding: '1px 7px', borderRadius: 20, fontWeight: 700 }}>#{kpi.no}</span>
                </div>
                <DialogPrimitive.Title style={{ margin: '0 0 8px', fontSize: 16, fontWeight: 900, color: '#0f172a', lineHeight: 1.3 }}>{kpi.label}</DialogPrimitive.Title>
                <p data-testid="kpi-modal-value" style={{ fontSize: 22, fontWeight: 900, color: valColor, margin: 0, letterSpacing: '-0.02em' }}>{displayVal}</p>
              </div>
              <div style={{ marginRight: 8 }}><ExportButtons testId="kpi-modal-export" onExport={format => exportSummaryDetail(format, kpiExport(kpi, period))} /></div>
              <div style={{ marginRight: 8 }}><DrillStyleSwitch area="insights" page={page} tone="dark" testId="kpi-modal-style-switch" /></div>
              <FullscreenToggle testId="kpi-modal-fullscreen" style={{ marginRight: 8 }} />
              <DialogPrimitive.Close asChild>
                <button data-testid="kpi-modal-close-x" className="drill-x" style={{ padding: 8, borderRadius: 10, background: 'rgba(0,0,0,0.06)', border: 'none', cursor: 'pointer', flexShrink: 0 }}>
                  <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M4 4L12 12M12 4L4 12" stroke="#64748b" strokeWidth="1.5" strokeLinecap="round"/></svg>
                </button>
              </DialogPrimitive.Close>
            </div>
            {/* Drag handle */}
            {!page && <div style={{ width: 36, height: 4, borderRadius: 2, background: 'rgba(0,0,0,0.12)', margin: '12px auto 0' }} />}
          </div>

          {/* ── SCROLLABLE BODY ── */}
          <div data-testid="kpi-modal-body" style={{ overflowY: 'auto', flex: 1, padding: 16, minHeight: 0 }}>

            {/* What is this? */}
            {d.note && (
              <ModalSection icon="&#128161;" title="What is this?" accent={t.accent} shadow={t.shadow}>
                <p style={{ fontSize: 15, color: '#475569', lineHeight: 1.6, margin: 0 }}>{d.note}</p>
              </ModalSection>
            )}

            {/* Formula */}
            {d.formula && (
              <ModalSection icon="&#129518;" title="Formula" accent={t.accent} shadow={t.shadow}>
                <div style={{ fontFamily: '"SF Mono","Fira Code","Consolas",monospace', fontSize: 14, color: t.accent, background: `rgba(${t.shadow},0.06)`, padding: '10px 12px', borderRadius: 8, lineHeight: 1.7 }}>
                  {d.formula}
                </div>
              </ModalSection>
            )}

            {/* Data Source */}
            {d.data_source && (
              <ModalSection icon="&#128451;" title="Data Source" accent={t.accent} shadow={t.shadow}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><ellipse cx="7" cy="4" rx="5" ry="2.5" stroke={t.accent} strokeWidth="1.2" fill="none"/><path d="M2 4v3c0 1.38 2.24 2.5 5 2.5s5-1.12 5-2.5V4" stroke={t.accent} strokeWidth="1.2" fill="none"/><path d="M2 7v3c0 1.38 2.24 2.5 5 2.5s5-1.12 5-2.5V7" stroke={t.accent} strokeWidth="1.2" fill="none"/></svg>
                  <p style={{ fontSize: 15, color: '#475569', margin: 0 }}>{d.data_source}</p>
                </div>
              </ModalSection>
            )}

            {/* Extra Sections (formula breakdown, etc.) */}
            {(d.extra_sections || []).map((sec, si) => (
              <ModalSection key={si} icon="&#128203;" title={sec.title} accent={t.accent} shadow={t.shadow}>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                  {(sec.rows || []).map((row, ri) => {
                    const isTotal = row.label?.startsWith('=') || row.label?.includes('TOTAL') || row.label?.includes('PROFIT') || row.label?.includes('EXPENSE') || row.label?.includes('COST');
                    const rVal = typeof row.value === 'number'
                      ? (Math.abs(row.value) > 0.01 || row.value === 0 ? fmtCurrency(row.value) : String(row.value))
                      : String(row.value ?? '');
                    const rColor = typeof row.value === 'number'
                      ? (row.value < 0 ? '#dc2626' : row.value > 0 ? '#059669' : '#94a3b8')
                      : t.accent;
                    return (
                      <div key={ri} style={{
                        display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                        padding: '8px 10px', borderRadius: 8,
                        background: isTotal ? `rgba(${t.shadow},0.08)` : 'transparent',
                        borderTop: isTotal ? `1px solid rgba(${t.shadow},0.15)` : 'none',
                        marginTop: isTotal ? 6 : 0,
                      }}>
                        <p style={{ fontSize: 14, color: isTotal ? '#0f172a' : '#64748b', fontWeight: isTotal ? 800 : 500, margin: 0 }}>{row.label?.replace(/^= /, '')}</p>
                        <p style={{ fontSize: 15, fontWeight: 800, color: isTotal ? t.accent : rColor, margin: 0, fontVariantNumeric: 'tabular-nums' }}>{rVal}</p>
                      </div>
                    );
                  })}
                </div>
              </ModalSection>
            ))}

            {/* Site Breakdown with progress bars */}
            {(d.site_breakdown || []).length > 0 && (
              <ModalSection icon="&#127959;" title="Site-wise Breakdown" accent={t.accent} shadow={t.shadow}>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                  {d.site_breakdown.map((s, si) => {
                    const total = d.site_breakdown.reduce((a, b) => a + Math.abs(b.value || 0), 0);
                    const pct = total !== 0 ? Math.abs(Math.round(((s.value || 0) / total) * 100)) : 0;
                    const sColor = (s.value || 0) < 0 ? '#dc2626' : t.accent;
                    return (
                      <div key={si}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                          <p style={{ fontSize: 14, fontWeight: 700, color: '#374151', margin: 0 }}>{s.site}</p>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                            <span style={{ fontSize: 13, color: '#94a3b8', fontWeight: 600 }}>{pct}%</span>
                            <p style={{ fontSize: 15, fontWeight: 900, color: sColor, margin: 0, fontVariantNumeric: 'tabular-nums' }}>{fmtCurrency(s.value || 0)}</p>
                          </div>
                        </div>
                        <div style={{ height: 5, borderRadius: 3, background: '#f1f5f9', overflow: 'hidden' }}>
                          <div style={{ height: '100%', width: `${pct}%`, borderRadius: 3, background: `rgba(${t.shadow},0.5)`, transition: 'width 0.6s' }} />
                        </div>
                      </div>
                    );
                  })}
                  {/* Grand Total */}
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 10px', borderRadius: 8, background: `rgba(${t.shadow},0.08)`, marginTop: 8, borderTop: `1px solid rgba(${t.shadow},0.15)` }}>
                    <p style={{ fontSize: 13, fontWeight: 800, color: '#0f172a', margin: 0, textTransform: 'uppercase', letterSpacing: '0.08em' }}>Total</p>
                    <p style={{ fontSize: 15, fontWeight: 900, color: t.accent, margin: 0, fontVariantNumeric: 'tabular-nums' }}>
                      {fmtCurrency(d.site_breakdown.reduce((a, b) => a + (b.value || 0), 0))}
                    </p>
                  </div>
                </div>
              </ModalSection>
            )}

            {/* Filters Applied */}
            <ModalSection icon="&#128270;" title="Filters Applied" accent={t.accent} shadow={t.shadow}>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                {['All Active Sites', period ? `${period.from} → ${period.to}` : 'Current FY Period', 'Excl: Site-Transfer Bills'].map((tag, ti) => (
                  <span key={ti} style={{ fontSize: 13, padding: '3px 9px', borderRadius: 20, background: `rgba(${t.shadow},0.10)`, color: t.accent, fontWeight: 700 }}>{tag}</span>
                ))}
              </div>
            </ModalSection>
          </div>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
});

const ModalStyles = () => null;

// ── PRINT PAGE: the three tabs one after another with the screen's own cards, then every card's site-wise figures ──
const SiteWiseCard = ({ kpi, tk }) => {
  const t = GROUP_THEMES[kpi.group] || DEFAULT_THEME;
  const rows = siteRows(kpi);
  const total = rows.reduce((sum, row) => sum + Math.abs(row.value || 0), 0);
  return (
    <article data-testid={`insights-print-sitewise-${kpi.no}`} style={{ minWidth: 0, borderRadius: 18, padding: '14px 16px', background: tk.surface, border: `1px solid rgba(${t.shadow},0.28)` }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 10, marginBottom: 10 }}>
        <p style={{ margin: 0, fontSize: 12, fontWeight: 800, color: tk.text, lineHeight: 1.35, overflowWrap: 'anywhere' }}>
          <span style={{ color: t.accent, marginRight: 6 }}>#{kpi.no}</span>{kpi.label}</p>
        <p style={{ margin: 0, fontSize: 13, fontWeight: 900, color: t.accent, whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }}>{formatValue(kpi.value, kpi.type)}</p>
      </div>
      {rows.map((row, i) => {
        const pct = total !== 0 ? Math.abs(Math.round(((row.value || 0) / total) * 100)) : 0;
        return (
          <div key={i} style={{ marginBottom: 6 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, marginBottom: 3 }}>
              <p style={{ margin: 0, fontSize: 12, fontWeight: 700, color: tk.textSoft, overflowWrap: 'anywhere' }}>{row.site}</p>
              <p style={{ margin: 0, fontSize: 12, fontWeight: 800, color: (row.value || 0) < 0 ? '#F0644F' : tk.text, whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }}>
                <span style={{ fontSize: 11, color: tk.faint, fontWeight: 600, marginRight: 6 }}>{pct}%</span>{fmtCurrency(row.value || 0)}</p>
            </div>
            <div style={{ height: 4, borderRadius: 3, background: tk.border, overflow: 'hidden' }}>
              <div style={{ height: '100%', width: `${pct}%`, borderRadius: 3, background: `rgba(${t.shadow},0.6)` }} />
            </div>
          </div>
        );
      })}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '7px 10px', borderRadius: 8, background: `rgba(${t.shadow},0.12)`, marginTop: 8 }}>
        <p style={{ margin: 0, fontSize: 11, fontWeight: 800, color: tk.text, textTransform: 'uppercase', letterSpacing: '0.08em' }}>Total</p>
        <p style={{ margin: 0, fontSize: 13, fontWeight: 900, color: t.accent, fontVariantNumeric: 'tabular-nums' }}>{fmtCurrency(rows.reduce((sum, row) => sum + (row.value || 0), 0))}</p>
      </div>
    </article>
  );
};

const InsightsPrint = ({ grouped, kpis, period, tk, companyName, onClose }) => {
  const cards = screenCards(grouped).map(card => card.kpi);
  const siteWise = cards.filter(kpi => siteRows(kpi).length > 0);
  const companyOnly = cards.filter(kpi => siteRows(kpi).length === 0);
  const heading = { fontFamily: FONT_SANS, fontSize: 11, fontWeight: 700, color: tk.muted, letterSpacing: '0.3em', textTransform: 'uppercase', margin: '0 0 16px' };
  return (
    <PrintSheet title="Company Insights" fileName={`Company_Insights_${period?.from}_to_${period?.to}`} background={tk.canvas}
      pageBg={tk.mode === 'dark' ? '#07090E' : '#F3F5F9'} onClose={onClose} testId="insights-print">
      <div className="sp-home" style={{ padding: '8px 30px 0', fontFamily: FONT_SANS, colorScheme: tk.colorScheme, color: tk.text }}>
        <header style={{ marginBottom: 26 }}>
          <Eyebrow color={tk.muted}>{companyName ? `${companyName} · ` : ''}Part A · Live KPIs</Eyebrow>
          <h1 style={{ fontSize: 44, fontWeight: 800, color: tk.text, margin: '10px 0 0', letterSpacing: '-0.045em', lineHeight: 1.02 }}>Company Insights</h1>
          <p data-testid="insights-print-subtitle" style={{ fontSize: 14, color: tk.muted, margin: '10px 0 0' }}>
            {kpis.length} KPIs · {TABS.length} Tabs · Live Data{period && <span style={{ color: tk.textSoft, fontWeight: 700 }}> · {period.from} to {period.to}</span>}
          </p>
        </header>
        {TABS.map(tab => {
          const groups = TAB_GROUPS[tab.key].filter(group => grouped[group]?.length);
          if (!groups.length) return null;
          return (
            <div key={tab.key} data-testid={`insights-print-tab-${tab.key}`}>
              <p data-print-head="" style={{ display: 'inline-flex', alignItems: 'center', gap: 8, padding: '10px 18px', borderRadius: 999, margin: '0 0 22px',
                background: tk.chipActiveBg, color: tk.chipActiveText, fontWeight: 700, fontSize: 13 }}>
                <tab.Icon />{tab.label}<span style={{ fontSize: 12, fontWeight: 600, opacity: 0.55 }}>{groups.reduce((sum, group) => sum + grouped[group].length, 0)}</span>
              </p>
              {groups.map(group => <SectionBlock key={group} groupName={group} kpis={grouped[group]} isSummary={SUMMARY_GROUPS.has(group)} loading={false} tk={tk} />)}
            </div>
          );
        })}
        {siteWise.length > 0 && (
          <section data-testid="insights-print-sitewise" style={{ marginTop: 8 }}>
            <p data-print-head="" style={heading}>Site-wise hisaab · har card, har site</p>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: 14, alignItems: 'start' }}>
              {siteWise.map(kpi => <SiteWiseCard key={kpi.no} kpi={kpi} tk={tk} />)}
            </div>
          </section>
        )}
        {companyOnly.length > 0 && (
          <p data-testid="insights-print-company-only" style={{ margin: '22px 0 0', fontSize: 11, lineHeight: 1.7, color: tk.muted }}>
            <b style={{ color: tk.textSoft }}>Sirf company level ke cards (inka site-wise hisaab nahi banta):</b> {companyOnly.map(kpi => `#${kpi.no} ${kpi.label}`).join(' · ')}
          </p>
        )}
        <p style={{ textAlign: 'center', margin: '22px 0 0', fontSize: 10, color: tk.faint, fontWeight: 600, letterSpacing: '0.2em', textTransform: 'uppercase' }}>
          {companyName ? `${companyName} · ` : ''}Part A · {kpis.length} KPIs{period && ` · ${period.from} → ${period.to}`} · {new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}
        </p>
      </div>
    </PrintSheet>
  );
};

// ══════════════════════════════════════════════════════════════════════════════
// MAIN COMPONENT
// ══════════════════════════════════════════════════════════════════════════════

const CompanyInsightsShell = ({ onClose, mode = 'dark', onToggleMode }) => {
  const tk = HOME_TOKENS[mode] || HOME_TOKENS.dark;
  const [activeTab, setActiveTab] = useState('revenue_cost');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [denied, setDenied] = useState(false);
  const [kpis, setKpis] = useState([]);
  const [period, setPeriod] = useState(null);
  const [selectedKpi, setSelectedKpi] = useState(null);
  const [specialModal, setSpecialModal] = useState(null); // { type, kpi }
  const [printing, setPrinting] = useState(false);
  const { company } = useAuth();

  // Empty range = the period the page has always opened with (decided by the server).
  const [range, setRange] = useState({ from: '', to: '' });
  const custom = Boolean(range.from && range.to);
  const badRange = custom && range.from > range.to;
  const shownFrom = range.from || period?.from || '';
  const shownTo = range.to || period?.to || '';

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) { setLoading(false); setError('Not authenticated'); return undefined; }
    if (badRange) return undefined;
    let live = true;
    setLoading(true);
    setError(null);
    setDenied(false);
    reportApi.get(`${API}/api/simple-reports/company/detailed-analysis`, {
      headers: { Authorization: `Bearer ${token}` },
      params: custom ? { date_from: range.from, date_to: range.to } : {},
    }).then(res => {
      if (!live) return;
      setKpis(res.data.kpis || []);
      setPeriod(res.data.period || null);
    }).catch(err => {
      if (!live) return;
      setKpis([]);
      const status = err.response?.status;
      setDenied(status === 403);
      // A server fault is not an access problem: say so, instead of "No access".
      setError(status === 403
        ? 'Company Insights needs company-wide access. Please use the site reports for your sites.'
        : (!status || status >= 500) ? 'Server par dikkat aayi, Insights load nahi hue. Thodi der me dobara kholiye.'
        : (err.response?.data?.detail || 'Failed to load insights'));
    }).finally(() => live && setLoading(false));
    return () => { live = false; };
  }, [range.from, range.to]); // eslint-disable-line react-hooks/exhaustive-deps

  const rangeLook = {
    on: { background: tk.chipActiveBg, color: tk.chipActiveText, borderColor: tk.chipActiveBg },
    off: { background: tk.chipBg, color: tk.textSoft, borderColor: tk.border },
  };
  const dateLabel = { display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: 11, fontWeight: 700, color: tk.muted, letterSpacing: '0.08em', textTransform: 'uppercase' };
  const dateInput = { fontFamily: FONT_SANS, fontSize: 13, fontWeight: 600, padding: '7px 10px', borderRadius: 12, border: `1px solid ${tk.border}`, background: tk.inset, color: tk.text, colorScheme: tk.colorScheme, outline: 'none' };
  const pillButton = { display: 'inline-flex', alignItems: 'center', gap: 6, padding: '8px 14px', borderRadius: 999, border: `1px solid ${tk.border}`, background: tk.chipBg, color: tk.text, fontFamily: FONT_SANS, fontWeight: 700, fontSize: 12, cursor: 'pointer' };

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
    <div className="sp-home sp-bleed min-h-screen" style={{ background: tk.canvas, colorScheme: tk.colorScheme, fontFamily: FONT_SANS }} data-testid="company-insights-shell" data-mode={mode}>
      <HomeStyles />
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 sm:py-12 space-y-8">
        {/* HEADER */}
        <header className="sp-rise" style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', flexWrap: 'wrap', gap: 18 }}>
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: 16, minWidth: 0 }}>
            {onClose && (
              <button onClick={onClose} data-testid="insights-close-btn" aria-label="Back to home" className="sp-press" style={{ width: 42, height: 42, flexShrink: 0, marginTop: 4, borderRadius: 999, display: 'flex', alignItems: 'center', justifyContent: 'center', background: tk.inset, border: `1px solid ${tk.border}`, cursor: 'pointer' }}>
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M10 4L6 8L10 12" stroke={tk.text} strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/></svg>
              </button>
            )}
            <div style={{ minWidth: 0 }}>
              <Eyebrow color={tk.muted}>Part A · Live KPIs</Eyebrow>
              <h1 style={{ fontSize: 'clamp(30px, 4.6vw, 50px)', fontWeight: 800, color: tk.text, margin: '10px 0 0', letterSpacing: '-0.045em', lineHeight: 1.02 }} data-testid="insights-title">Company Insights</h1>
              <p style={{ fontSize: 14, color: tk.muted, margin: '10px 0 0' }} data-testid="insights-subtitle">
                {loading ? 'Loading...' : error ? (denied ? 'Not available for your access' : 'Load nahi hua') : `${kpis.length} KPIs · ${TABS.length} Tabs · Live Data`}
                {period && <span style={{ color: tk.textSoft, fontWeight: 700 }}> · {period.from} to {period.to}</span>}
              </p>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            {error && <span data-testid="insights-error-badge" style={{ fontSize: 11, fontWeight: 700, padding: '6px 12px', borderRadius: 999, background: 'rgba(242,169,59,0.12)', border: '1px solid rgba(242,169,59,0.35)', color: '#F2A93B' }}>{denied ? 'No access' : 'Error'}</span>}
            {onToggleMode && <ModeToggle mode={mode} onToggle={onToggleMode} tk={tk} />}
          </div>
        </header>

        {/* PERIOD + EXPORT */}
        {!(error && !custom) && (
          <div data-testid="insights-filter-bar" style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10, padding: '12px 14px', borderRadius: 20, background: tk.surface, border: `1px solid ${tk.border}` }}>
            <QuickRange from={shownFrom} to={shownTo} onRange={(from, to) => setRange({ from, to })} look={rangeLook} testId="insights-quick-range" />
            <label style={dateLabel}>From
              <input type="date" data-testid="insights-date-from" value={shownFrom} onChange={e => setRange({ from: e.target.value, to: shownTo })} style={dateInput} />
            </label>
            <label style={dateLabel}>To
              <input type="date" data-testid="insights-date-to" value={shownTo} onChange={e => setRange({ from: shownFrom, to: e.target.value })} style={dateInput} />
            </label>
            {(range.from || range.to) && <button type="button" data-testid="insights-range-reset" onClick={() => setRange({ from: '', to: '' })} className="sp-press" style={{ ...pillButton, color: tk.textSoft }}>Default period</button>}
            <span style={{ flex: 1 }} />
            {[['excel', 'Excel', FileSpreadsheet], ['pdf', 'PDF', FileText]].map(([format, label, Icon]) => (
              <button key={format} type="button" disabled={loading || !kpis.length} data-testid={`insights-export-${format}`} onClick={() => (format === 'pdf' ? setPrinting(true) : insightsExcel(grouped, period, company?.name))}
                className="sp-press" style={{ ...pillButton, opacity: loading || !kpis.length ? 0.5 : 1 }}>
                <Icon size={14} />{label}
              </button>
            ))}
          </div>
        )}
        {badRange && <p data-testid="insights-range-error" style={{ margin: 0, fontSize: 13, fontWeight: 600, color: '#F2A93B' }}>From taarikh, To taarikh se pehle honi chahiye.</p>}

        {/* TABS */}
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }} data-testid="insights-tabs">
          {TABS.map(tab => {
            const active = activeTab === tab.key;
            return (
              <button key={tab.key} onClick={() => setActiveTab(tab.key)} data-testid={`tab-${tab.key}`} className="sp-press"
                style={{
                  display: 'inline-flex', alignItems: 'center', gap: 8, padding: '10px 18px', borderRadius: 999, cursor: 'pointer',
                  border: `1px solid ${active ? tk.chipActiveBg : tk.border}`, background: active ? tk.chipActiveBg : tk.chipBg,
                  color: active ? tk.chipActiveText : tk.textSoft, fontFamily: FONT_SANS, fontWeight: 700, fontSize: 13,
                  transition: 'background-color .25s ease, color .25s ease, border-color .25s ease',
                }}>
                <span style={{ color: active ? tk.chipActiveText : tab.color, display: 'inline-flex' }}><tab.Icon /></span>
                {tab.label}
                <span style={{ fontSize: 12, fontWeight: 600, opacity: active ? 0.55 : 0.6 }}>{tabCounts[tab.key] || 0}</span>
              </button>
            );
          })}
        </div>

        {!loading && error && (
          <div data-testid="insights-error-state" style={{ padding: '28px 24px', borderRadius: 24, background: tk.surface, border: `1px solid ${tk.border}`, color: tk.textSoft, fontSize: 14 }}>
            <p style={{ margin: 0, fontWeight: 700, color: tk.text, fontSize: 16 }}>Insights are not available</p>
            <p style={{ margin: '6px 0 0', color: tk.muted }}>{error}</p>
          </div>
        )}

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
              onCardClick={kpi => {
                const dt = kpi.drilldown_type;
                const LEGACY_TYPES = ['supplier_aggregate', 'party_individual_aggregate',
                  'concurrent_suppliers', 'concurrent_parties',
                  'loan_aggregate', 'expense_aggregate', 'total_party_dues'];
                if (LEGACY_TYPES.includes(dt)) {
                  setSpecialModal({ type: dt, kpi });
                } else if (dt && getDrilldownModal(dt)) {
                  setSpecialModal({ type: 'dedicated', kpi });
                } else {
                  setSelectedKpi(kpi);
                }
              }}
              tk={tk}
            />
          );
        })}

        {/* FOOTER */}
        <div style={{ textAlign: 'center', padding: '8px 0' }}>
          <p style={{ fontSize: 10, color: tk.faint, fontWeight: 600, letterSpacing: '0.2em', textTransform: 'uppercase' }}>
            {loading ? 'Loading...' : kpis.length > 0 ? `Part A · ${kpis.length} KPIs · Live` : ''}
            {period && ` · ${period.from} → ${period.to}`}
          </p>
        </div>
      </div>

      <ModalStyles />
      {printing && <InsightsPrint grouped={grouped} kpis={kpis} period={period} tk={tk} companyName={company?.name} onClose={() => setPrinting(false)} />}
      <KpiDetailModal
        kpi={selectedKpi}
        isOpen={!!selectedKpi}
        period={period}
        onClose={() => setSelectedKpi(null)}
      />

      {/* Specialized Drilldown Modals — portalled so mobile GPU transforms on page wrappers can't misplace position:fixed */}
      {specialModal && createPortal(<>
      {specialModal?.type === 'supplier_aggregate' && (
        <SupplierAggModal onClose={() => setSpecialModal(null)} period={period} />
      )}
      {specialModal?.type === 'party_individual_aggregate' && (
        <PartyAggModal onClose={() => setSpecialModal(null)} period={period} />
      )}
      {specialModal?.type === 'concurrent_suppliers' && (
        <ConcurrentSupplierModal onClose={() => setSpecialModal(null)} period={period} />
      )}
      {specialModal?.type === 'concurrent_parties' && (
        <ConcurrentPartyModal onClose={() => setSpecialModal(null)} period={period} />
      )}
      {specialModal?.type === 'loan_aggregate' && (
        <LoanAggregateModal kpi={specialModal.kpi} onClose={() => setSpecialModal(null)} />
      )}
      {specialModal?.type === 'expense_aggregate' && (
        <ExpenseAggregateModal kpi={specialModal.kpi} onClose={() => setSpecialModal(null)} />
      )}
      {specialModal?.type === 'total_party_dues' && (
        <TotalDuesModal kpi={specialModal.kpi} onClose={() => setSpecialModal(null)} period={period} />
      )}
      {specialModal?.type === 'dedicated' && (() => {
        const DedicatedModal = getDrilldownModal(specialModal.kpi?.drilldown_type);
        return DedicatedModal ? (
          <DedicatedModal
            kpi={specialModal.kpi}
            onClose={() => setSpecialModal(null)}
            token={localStorage.getItem('token')}
            period={period}
          />
        ) : null;
      })()}
      </>, document.body)}
    </div>
  );
};

export default CompanyInsightsShell;
