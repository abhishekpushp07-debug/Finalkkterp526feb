import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { formatCurrency } from '../services/api';
import {
  ArrowLeft, TrendingUp, TrendingDown, Scale, AlertCircle, Inbox, Wallet,
  FileText, CreditCard, Calculator, Percent, PieChart, Repeat, PlusCircle,
  MapPin, MapPinOff, Users, Clipboard, Clock, AlertTriangle, Activity,
  Hourglass, BarChart2, Building, Package, AlertOctagon, CheckCircle,
  Lock, Shield, ArrowUpCircle, Key, Flame, Folder, Grid, Loader2
} from 'lucide-react';
import { FloatCard, SectionLabel, PAGE_BG } from '../components/Theme.jsx';
import { toast } from 'sonner';
import axios from '../services/managedAxios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

// ── ICON MAP: kpi_key → lucide icon component ──
const ICON_MAP = {
  total_revenue: TrendingUp, total_expenditure: TrendingDown, net_position: Scale,
  outstanding_payables: AlertCircle, outstanding_receivables: Inbox, cash_in_hand: Wallet,
  total_bills_count: FileText, total_payments_count: CreditCard, avg_bill_value: Calculator,
  collection_efficiency_pct: Percent, cost_ratio_pct: PieChart, transfer_net_effect: Repeat,
  other_cost_total: PlusCircle, active_sites: MapPin, inactive_sites: MapPinOff,
  total_parties: Users, total_challans: Clipboard, pending_challans: Clock,
  unchecked_bills: AlertTriangle, unchecked_expenses: AlertTriangle, last_activity_days: Activity,
  avg_payment_days: Hourglass, bills_per_month_avg: BarChart2, payments_per_month_avg: BarChart2,
  expenses_per_month_avg: BarChart2, top_party_outstanding: AlertCircle, top_site_expenditure: Building,
  stock_items_count: Package, low_stock_alerts: AlertOctagon, challan_conversion_rate: CheckCircle,
  retention_money: Lock, bg_amount: Shield, advance_balance: ArrowUpCircle, security_deposit: Key,
  overdue_bills_count: Clock, interest_accrued: Percent, overdue_amount: AlertCircle,
  cash_burn_rate: Flame, highest_expense_category: Folder, expense_category_count: Grid,
  month_on_month_change: TrendingUp,
};

// ── THEME MAP: kpi_key → gradient card colors ──
const THEME_MAP = {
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

// ── TAB CONFIG ──
const TABS = [
  { key: 'financial', label: 'Financial', icon: TrendingUp, color: '#10B981' },
  { key: 'operational', label: 'Operational', icon: Activity, color: '#3B82F6' },
  { key: 'adhoc', label: 'Ad-Hoc', icon: Flame, color: '#F59E0B' },
];

// ── FORMAT VALUE ──
function formatKpiValue(value, unit, format) {
  if (value === null || value === undefined) return '--';
  if (format === 'money' || unit === 'INR') return formatCurrency(value);
  if (format === 'percent' || unit === '%') return `${value}%`;
  if (format === 'days' || unit === 'days') return `${value} days`;
  if (format === 'count' || unit === 'count' || unit === '#') return Number(value).toLocaleString('en-IN');
  if (format === 'text' || unit === 'text') return String(value);
  return String(value);
}

// ── KPI CARD ──
const InsightKpiCard = React.memo(({ kpi, index }) => {
  const [hovered, setHovered] = useState(false);
  const theme = THEME_MAP[kpi.kpi_key] || DEFAULT_THEME;
  const Icon = ICON_MAP[kpi.kpi_key] || BarChart2;
  const isPlaceholder = kpi.value === null || kpi.value === undefined;
  const meta = kpi.meta || {};
  const label = kpi.label || kpi.kpi_key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());

  return (
    <div
      data-testid={`insight-kpi-${kpi.kpi_key}`}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        background: theme.bg,
        borderRadius: 16,
        borderTop: '1.5px solid rgba(255,255,255,0.9)',
        borderLeft: '1px solid rgba(255,255,255,0.7)',
        borderRight: '1px solid rgba(255,255,255,0.3)',
        borderBottom: `3px solid rgba(${theme.shadow},0.25)`,
        boxShadow: hovered
          ? `0 4px 8px rgba(${theme.shadow},0.15),0 16px 36px rgba(${theme.shadow},0.22)`
          : `0 2px 4px rgba(${theme.shadow},0.10),0 8px 20px rgba(${theme.shadow},0.14),0 1px 0 rgba(255,255,255,0.9) inset`,
        transform: hovered ? 'translateY(-2px)' : 'none',
        transition: 'transform 0.22s cubic-bezier(.4,0,.2,1), box-shadow 0.22s',
        padding: 16, position: 'relative', overflow: 'hidden',
        opacity: isPlaceholder ? 0.55 : 1,
      }}
    >
      {/* Radial glow */}
      <div style={{ position: 'absolute', top: 0, right: 0, width: 80, height: 80, borderRadius: '50%', background: `radial-gradient(circle at top right, rgba(${theme.shadow},0.12), transparent 70%)`, pointerEvents: 'none' }} />
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 12 }}>
        <div style={{ width: 36, height: 36, borderRadius: 10, background: `linear-gradient(135deg,${theme.accent},rgba(${theme.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 4px 10px rgba(${theme.shadow},0.3)` }}>
          <Icon style={{ width: 16, height: 16, color: '#fff' }} />
        </div>
        <span style={{ fontSize: 8, fontWeight: 800, padding: '2px 8px', borderRadius: 20, background: `rgba(${theme.shadow},0.12)`, color: theme.badge }}>{theme.cat}</span>
      </div>
      <p style={{ fontSize: 22, fontWeight: 900, color: '#0f172a', margin: '0 0 4px', letterSpacing: '-0.03em', lineHeight: 1 }}>
        {isPlaceholder ? '--' : formatKpiValue(kpi.value, kpi.unit, kpi.format)}
      </p>
      <p style={{ fontSize: 10, color: '#64748b', fontWeight: 600, margin: 0 }}>{label}</p>
      {isPlaceholder && meta.source === 'placeholder' && (
        <p style={{ fontSize: 8, color: '#94a3b8', margin: '4px 0 0', fontWeight: 600, fontStyle: 'italic' }}>Coming soon</p>
      )}
    </div>
  );
});

// ── SKELETON ──
const KpiSkeleton = () => (
  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(170px, 1fr))', gap: 14 }}>
    {Array.from({ length: 8 }).map((_, i) => (
      <div key={i} style={{ background: 'linear-gradient(145deg,#f0fdf4,#dcfce7)', borderRadius: 16, padding: 16, height: 110 }}>
        <div style={{ width: 36, height: 36, borderRadius: 10, background: 'linear-gradient(90deg, rgba(5,150,105,0.2) 25%, rgba(5,150,105,0.3) 50%, rgba(5,150,105,0.2) 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite', marginBottom: 12 }} />
        <div style={{ width: '70%', height: 24, borderRadius: 6, background: 'linear-gradient(90deg, rgba(5,150,105,0.15) 25%, rgba(5,150,105,0.25) 50%, rgba(5,150,105,0.15) 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite', marginBottom: 6 }} />
        <div style={{ width: '50%', height: 12, borderRadius: 4, background: 'linear-gradient(90deg, rgba(5,150,105,0.1) 25%, rgba(5,150,105,0.2) 50%, rgba(5,150,105,0.1) 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
      </div>
    ))}
    <style>{`@keyframes shimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }`}</style>
  </div>
);

// ── SECTION RENDERER ──
const SectionBlock = ({ section }) => {
  if (!section) return null;
  const isAllPlaceholder = section.kpis.every(k => k.value === null || k.value === undefined);
  return (
    <div style={{ marginBottom: 24 }} data-testid={`insight-section-${section.key}`}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14 }}>
        <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', letterSpacing: '0.12em', textTransform: 'uppercase', margin: 0 }}>
          {section.title}
        </p>
        {section.status === 'ready' && (
          <span style={{ fontSize: 8, fontWeight: 700, padding: '2px 8px', borderRadius: 10, background: 'rgba(16,185,129,0.1)', color: '#059669' }}>LIVE</span>
        )}
        {section.status === 'placeholder' && (
          <span style={{ fontSize: 8, fontWeight: 700, padding: '2px 8px', borderRadius: 10, background: 'rgba(245,158,11,0.1)', color: '#D97706' }}>COMING SOON</span>
        )}
        {section.status === 'degraded' && (
          <span style={{ fontSize: 8, fontWeight: 700, padding: '2px 8px', borderRadius: 10, background: 'rgba(239,68,68,0.1)', color: '#DC2626' }}>DEGRADED</span>
        )}
      </div>
      {isAllPlaceholder ? (
        <div style={{ background: 'linear-gradient(145deg,#f8fafc,#f1f5f9)', borderRadius: 16, padding: '32px 20px', textAlign: 'center', border: '1px dashed #e2e8f0' }}>
          <Clock style={{ width: 28, height: 28, color: '#cbd5e1', margin: '0 auto 8px' }} />
          <p style={{ fontSize: 12, color: '#94a3b8', fontWeight: 600, margin: 0 }}>This section is under development</p>
          <p style={{ fontSize: 10, color: '#cbd5e1', margin: '4px 0 0' }}>KPIs will appear here once backend is ready</p>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(170px, 1fr))', gap: 14 }}>
          {section.kpis.map((kpi, idx) => (
            <InsightKpiCard key={kpi.kpi_key} kpi={kpi} index={idx} />
          ))}
        </div>
      )}
    </div>
  );
};

// ── MAIN PAGE ──
const CompanyInsightsPage = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('financial');

  const loadInsights = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get('/api/dashboard/company-insights/insights_v1');
      if (res.data.error) {
        setError(res.data.error);
        return;
      }
      setData(res.data);
    } catch (err) {
      const msg = err.response?.data?.error || err.message || 'Failed to load insights';
      setError(msg);
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadInsights(); }, [loadInsights]);

  const sectionsForTab = data?.sections?.filter(s => s.tab === activeTab) || [];
  const meta = data?.meta || {};

  // Loading state
  if (loading) {
    return (
      <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: PAGE_BG }} data-testid="company-insights-page">
        <div className="max-w-6xl mx-auto px-4 py-6 space-y-6">
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
            <div style={{ padding: '18px 20px', display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(90deg,#e2e8f0 25%,#f1f5f9 50%,#e2e8f0 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
              <div>
                <div style={{ width: 200, height: 20, borderRadius: 8, background: 'linear-gradient(90deg,#e2e8f0 25%,#f1f5f9 50%,#e2e8f0 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite', marginBottom: 6 }} />
                <div style={{ width: 140, height: 12, borderRadius: 6, background: 'linear-gradient(90deg,#e2e8f0 25%,#f1f5f9 50%,#e2e8f0 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
              </div>
            </div>
          </FloatCard>
          <KpiSkeleton />
        </div>
        <style>{`@keyframes shimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }`}</style>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: PAGE_BG }} data-testid="company-insights-page">
        <div className="max-w-6xl mx-auto px-4 py-6 space-y-6">
          <FloatCard bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" accent="#e11d48" shadow="225,29,72">
            <div style={{ padding: '24px 20px', textAlign: 'center' }}>
              <AlertCircle style={{ width: 32, height: 32, color: '#e11d48', margin: '0 auto 10px' }} />
              <p style={{ fontSize: 14, fontWeight: 700, color: '#be123c', margin: '0 0 6px' }}>Unable to load Company Insights</p>
              <p style={{ fontSize: 11, color: '#fb7185', margin: '0 0 16px' }}>{error}</p>
              <div style={{ display: 'flex', gap: 8, justifyContent: 'center' }}>
                <button onClick={loadInsights} data-testid="retry-btn" style={{ padding: '8px 16px', borderRadius: 10, background: '#e11d48', color: '#fff', border: 'none', cursor: 'pointer', fontSize: 11, fontWeight: 700 }}>Retry</button>
                <button onClick={() => navigate('/dashboard')} data-testid="back-to-dashboard-btn" style={{ padding: '8px 16px', borderRadius: 10, background: '#f1f5f9', color: '#64748b', border: '1px solid #e2e8f0', cursor: 'pointer', fontSize: 11, fontWeight: 700 }}>Back to Dashboard</button>
              </div>
            </div>
          </FloatCard>
        </div>
      </div>
    );
  }

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: PAGE_BG }} data-testid="company-insights-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-6">

        {/* ── HEADER ── */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
          <div style={{ padding: '18px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <button onClick={() => navigate('/dashboard')} data-testid="insights-back-btn"
                style={{ width: 36, height: 36, borderRadius: 10, display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.2)', cursor: 'pointer' }}>
                <ArrowLeft style={{ width: 16, height: 16, color: '#0d9488' }} />
              </button>
              <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(135deg,#14b8a6,#0891b2)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(20,184,166,0.35)' }}>
                <TrendingUp style={{ width: 20, height: 20, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 20, fontWeight: 900, color: '#0f172a', margin: 0, letterSpacing: '-0.02em' }} data-testid="insights-title">
                  Company Insights
                </h1>
                <p style={{ fontSize: 10, color: '#94a3b8', margin: '3px 0 0' }}>
                  {data?.sections?.reduce((n, s) => n + (s.kpis?.filter(k => k.value !== null && k.value !== undefined).length || 0), 0)} of 41 KPIs live
                  {meta.perf_ms ? ` · ${meta.perf_ms}ms` : ''}
                </p>
              </div>
            </div>
          </div>
        </FloatCard>

        {/* ── TABS ── */}
        <div style={{ display: 'flex', gap: 6, background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 14, padding: 6, boxShadow: '0 2px 8px rgba(0,0,0,0.04)' }} data-testid="insights-tabs">
          {TABS.map(tab => {
            const isActive = activeTab === tab.key;
            const TabIcon = tab.icon;
            const kpiCount = data?.sections?.filter(s => s.tab === tab.key).reduce((n, s) => n + (s.kpis?.length || 0), 0) || 0;
            const liveCount = data?.sections?.filter(s => s.tab === tab.key).reduce((n, s) => n + (s.kpis?.filter(k => k.value !== null && k.value !== undefined).length || 0), 0) || 0;
            return (
              <button key={tab.key} onClick={() => setActiveTab(tab.key)} data-testid={`tab-${tab.key}`}
                style={{
                  flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
                  padding: '10px 14px', borderRadius: 10, border: 'none', cursor: 'pointer',
                  background: isActive ? `linear-gradient(135deg,${tab.color},${tab.color}dd)` : 'transparent',
                  color: isActive ? '#fff' : '#64748b',
                  fontWeight: 700, fontSize: 12,
                  transition: 'all 0.2s ease',
                  boxShadow: isActive ? `0 4px 12px ${tab.color}40` : 'none',
                }}>
                <TabIcon style={{ width: 14, height: 14 }} />
                {tab.label}
                <span style={{
                  fontSize: 9, fontWeight: 800, padding: '1px 6px', borderRadius: 8,
                  background: isActive ? 'rgba(255,255,255,0.25)' : 'rgba(100,116,139,0.1)',
                  color: isActive ? '#fff' : '#94a3b8',
                }}>{liveCount}/{kpiCount}</span>
              </button>
            );
          })}
        </div>

        {/* ── SECTIONS ── */}
        {sectionsForTab.length > 0 ? (
          sectionsForTab.map(section => <SectionBlock key={section.key} section={section} />)
        ) : (
          <div style={{ textAlign: 'center', padding: '48px 20px' }}>
            <Clock style={{ width: 36, height: 36, color: '#cbd5e1', margin: '0 auto 8px' }} />
            <p style={{ fontSize: 13, color: '#94a3b8', fontWeight: 600 }}>No sections available for this tab</p>
          </div>
        )}

        {/* ── FOOTER META ── */}
        <div style={{ textAlign: 'center', padding: '8px 0' }}>
          <p style={{ fontSize: 9, color: '#cbd5e1', fontWeight: 600 }}>
            v{data?.version || '1'} · {meta.db_queries || 0} DB queries · Computed {meta.computed_at ? new Date(meta.computed_at).toLocaleTimeString() : 'just now'}
          </p>
        </div>
      </div>
    </div>
  );
};

export default CompanyInsightsPage;
