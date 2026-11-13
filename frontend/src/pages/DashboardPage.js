import React, { useState, useEffect, useCallback, lazy, Suspense, useRef } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import { usePartyTypes } from '../hooks/useMasterTypes';
import {
  FileText, Receipt, CreditCard, Wallet, AlertCircle, TrendingUp, ArrowRight,
  Plus, CheckCircle, Clock, BarChart3, Filter, X, ChevronRight, Package, Settings,
  Landmark, LineChart
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, SectionLabel, PALETTE } from '../components/Theme.jsx';
import { WhenVisible } from '../components/WhenVisible';
import { FF_THEME_DASHBOARD_V1 } from '../utils/featureFlags';

// Phase 2: Charts lazy-loaded (recharts 403KB chunk deferred until needed)
const DashboardCharts = lazy(() => import(/* webpackChunkName: "dashboard-charts" */ '../components/DashboardCharts'));
const CompanyInsightsShell = lazy(() => import(/* webpackChunkName: "insights-shell" */ './CompanyInsightsPage'));

// Chart skeleton — shows while recharts loads
const ChartsSkeleton = () => (
  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 420px), 1fr))', gap: 16 }}>
    {[1, 2, 3, 4].map(i => (
      <div key={i} style={{ background: '#fff', borderRadius: 16, padding: 16, height: 300, border: '1px solid #f1f5f9' }}>
        <div style={{ width: 140, height: 12, background: '#f1f5f9', borderRadius: 6, marginBottom: 14 }} />
        <div style={{ width: '100%', height: 240, background: 'linear-gradient(180deg,#f8fafc,#f1f5f9)', borderRadius: 12, animation: 'pulse 2s ease-in-out infinite' }} />
      </div>
    ))}
  </div>
);

// When FF_THEME_DASHBOARD_V1 is ON, CSS token variables drive all theme values.
// When OFF, existing hardcoded inline styles are used unchanged.
const T = FF_THEME_DASHBOARD_V1 ? {
  pageBg:       'var(--sp-page-bg)',
  cardBg:       'var(--sp-card-bg)',
  primary:      'var(--sp-color-primary)',
  textPrimary:  'var(--sp-text-primary)',
  textMuted:    'var(--sp-text-muted)',
  textSecondary:'var(--sp-text-secondary)',
  surfaceBg:    'var(--sp-surface-bg)',
  surfaceMuted: 'var(--sp-surface-muted)',
  border:       'var(--sp-surface-border)',
} : {
  pageBg:       'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)',
  cardBg:       'linear-gradient(145deg,#ffffff,#f8fafc)',
  primary:      '#0d9488',
  textPrimary:  '#0f172a',
  textMuted:    '#94a3b8',
  textSecondary:'#64748b',
  surfaceBg:    '#f8fafc',
  surfaceMuted: '#f1f5f9',
  border:       '#e2e8f0',
};

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

// ── Premium KPI Card (memoized) ──
const KpiCard = React.memo(({ icon: Icon, value, label, sub, pal, onClick, testId }) => {
  const [hovered, setHovered] = useState(false);
  return (
    <div onClick={onClick} onMouseEnter={() => setHovered(true)} onMouseLeave={() => setHovered(false)}
      data-testid={testId}
      style={{
        background: pal.bg,
        borderRadius: 16,
        borderTop: '1.5px solid rgba(255,255,255,0.9)',
        borderLeft: '1px solid rgba(255,255,255,0.7)',
        borderRight: '1px solid rgba(255,255,255,0.3)',
        borderBottom: `3px solid rgba(${pal.shadow},0.25)`,
        boxShadow: hovered
          ? `0 4px 8px rgba(${pal.shadow},0.15),0 16px 36px rgba(${pal.shadow},0.22),0 32px 64px rgba(${pal.shadow},0.12)`
          : `0 2px 4px rgba(${pal.shadow},0.10),0 8px 20px rgba(${pal.shadow},0.14),0 1px 0 rgba(255,255,255,0.9) inset`,
        transform: hovered ? 'translateY(-2px)' : 'none',
        transition: 'transform 0.22s cubic-bezier(.4,0,.2,1), box-shadow 0.22s',
        cursor: 'pointer', padding: 16, position: 'relative', overflow: 'hidden', minWidth: 0,
      }}>
      {/* Radial glow */}
      <div style={{ position: 'absolute', top: 0, right: 0, width: 80, height: 80, borderRadius: '50%', background: `radial-gradient(circle at top right, rgba(${pal.shadow},0.12), transparent 70%)`, pointerEvents: 'none' }} />
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 12 }}>
        <div style={{ width: 36, height: 36, borderRadius: 10, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 4px 10px rgba(${pal.shadow},0.3)` }}>
          <Icon style={{ width: 16, height: 16, color: '#fff' }} />
        </div>
        {sub && <span style={{ fontSize: 9, fontWeight: 800, padding: '2px 8px', borderRadius: 20, background: `rgba(${pal.shadow},0.12)`, color: pal.accent }}>{sub}</span>}
      </div>
      <p data-testid={`${testId}-value`} style={{ fontSize: 22, fontWeight: 900, color: '#0f172a', margin: '0 0 4px', letterSpacing: 0, lineHeight: 1.1, overflowWrap: 'anywhere' }}>{value}</p>
      <p data-testid={`${testId}-label`} style={{ fontSize: 10, color: '#64748b', fontWeight: 600, margin: 0 }}>{label}</p>
    </div>
  );
});

const DashboardPage = () => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const showInsights = searchParams.get('insights') === '1';
  const { user, hasPermission, company } = useAuth();
  const { sites } = useSite();
  // FIX CM-C002: Dynamic party types from API hook (must be before any conditionals)
  const { partyTypes: dynPT } = usePartyTypes();
  const [stats, setStats] = useState(null);
  const [activities, setActivities] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [visibleWidgets, setVisibleWidgets] = useState(["kpi_cards", "monthly_trend", "site_spending", "party_distribution", "expense_categories", "top_parties", "quick_actions", "recent_activity"]);
  const [widgetSettingsOpen, setWidgetSettingsOpen] = useState(false);

  // CEO users should be on /ceo dashboard, not here
  useEffect(() => {
    if (user?.is_ceo) {
      navigate('/ceo', { replace: true });
    }
  }, [user, navigate]);

  // Filter state - defaults to 1 year
  const [filters, setFilters] = useState({
    site_ids: [],
    from_date: new Date(Date.now() - 365 * 86400000).toISOString().slice(0, 10),
    to_date: new Date().toISOString().slice(0, 10),
    party_types: [],
    bill_types: [],
    checked_status: 'all'
  });

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.site_ids.length) params.site_ids = filters.site_ids.join(',');
      if (filters.from_date) params.from_date = filters.from_date;
      if (filters.to_date) params.to_date = filters.to_date;

      // Phase 1: Single KPI Pack call (replaces 3 separate calls)
      const [packRes, widgetRes] = await Promise.all([
        api.get('/api/kpi/pack', { params }),
        api.get('/api/user/widget-settings').catch(() => ({ data: {} }))
      ]);
      const pack = packRes.data;
      // Extract stats from pack
      setStats({
        challans: pack.challans, bills: pack.bills, payments: pack.payments,
        expenses: pack.expenses, receipts: pack.receipts,
        pending_users: pack.pending_users, total_unchecked: pack.total_unchecked,
        period: pack.period,
      });
      setActivities(pack.activities || []);
      // Analytics data is already in the pack
      setAnalytics({
        site_spending: pack.site_spending || [],
        monthly_trend: pack.monthly_trend || [],
        expense_categories: pack.expense_categories || [],
        party_distribution: pack.party_distribution || [],
        top_parties: pack.top_parties || [],
        period: pack.period,
      });
      if (widgetRes.data.widgets) setVisibleWidgets(widgetRes.data.widgets);
    } catch {
      toast.error('Failed to load dashboard');
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => { loadDashboard(); }, [loadDashboard]);

  const toggleSite = (id) => {
    setFilters(f => ({
      ...f,
      site_ids: f.site_ids.includes(id) ? f.site_ids.filter(s => s !== id) : [...f.site_ids, id]
    }));
  };

  const selectAllSites = () => setFilters(f => ({ ...f, site_ids: [] }));

  const togglePartyType = (pt) => {
    setFilters(f => ({
      ...f,
      party_types: f.party_types.includes(pt) ? f.party_types.filter(p => p !== pt) : [...f.party_types, pt]
    }));
  };

  const isWidgetVisible = (w) => visibleWidgets.includes(w);
  const toggleWidget = async (w) => {
    const next = visibleWidgets.includes(w) ? visibleWidgets.filter(x => x !== w) : [...visibleWidgets, w];
    setVisibleWidgets(next);
    try { await api.put('/api/user/widget-settings', { visible_widgets: next }); } catch {}
  };

  const CustomTooltip = ({ active, payload, label }) => {
    if (!active || !payload?.length) return null;
    return (
      <div style={{ background: '#0f172a', borderRadius: 12, padding: '10px 14px', fontSize: 11, color: '#fff' }}>
        <p style={{ fontWeight: 700, marginBottom: 4 }}>{label}</p>
        {payload.map((entry, i) => (
          <p key={i} style={{ color: entry.color }}>{entry.name}: {formatCurrency(entry.value)}</p>
        ))}
      </div>
    );
  };

  // ── Insights shell: gated by ?insights=1 URL param (FE-I2, renders BEFORE dashboard loading) ──
  if (showInsights) {
    return (
      <Suspense fallback={<div style={{ padding: 40, textAlign: 'center', color: '#94a3b8' }}>Loading Insights...</div>}>
        <CompanyInsightsShell onClose={() => setSearchParams({})} />
      </Suspense>
    );
  }

  if (loading && !stats) {
    // ── SKELETON UI: Show instantly while data loads ──
    return (
      <div className="min-w-0 min-h-screen" style={{ background: T.pageBg }} data-testid="dashboard-page">
        <div className="max-w-6xl mx-auto px-4 py-6 space-y-6">
          {/* Header Skeleton */}
          <div style={{ background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 18, padding: '18px 20px', boxShadow: '0 2px 4px rgba(0,0,0,0.05)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
              <div>
                <div style={{ width: 180, height: 20, borderRadius: 8, background: 'linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite', marginBottom: 6 }} />
                <div style={{ width: 120, height: 12, borderRadius: 6, background: 'linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
              </div>
            </div>
          </div>
          
          {/* KPI Cards Skeleton */}
          <p style={{ fontSize: 10, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em' }}>OVERVIEW</p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 14 }}>
            {[1,2,3,4,5,6].map(i => (
              <div key={i} style={{ background: 'linear-gradient(145deg,#f0fdf4,#dcfce7)', borderRadius: 16, padding: 16, height: 110 }}>
                <div style={{ width: 36, height: 36, borderRadius: 10, background: 'linear-gradient(90deg, rgba(5,150,105,0.2) 25%, rgba(5,150,105,0.3) 50%, rgba(5,150,105,0.2) 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite', marginBottom: 12 }} />
                <div style={{ width: '70%', height: 24, borderRadius: 6, background: 'linear-gradient(90deg, rgba(5,150,105,0.15) 25%, rgba(5,150,105,0.25) 50%, rgba(5,150,105,0.15) 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite', marginBottom: 6 }} />
                <div style={{ width: '50%', height: 12, borderRadius: 4, background: 'linear-gradient(90deg, rgba(5,150,105,0.1) 25%, rgba(5,150,105,0.2) 50%, rgba(5,150,105,0.1) 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
              </div>
            ))}
          </div>
          
          {/* Chart Skeleton */}
          <p style={{ fontSize: 10, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em', marginTop: 24 }}>ANALYTICS</p>
          <div style={{ background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 18, padding: 20, height: 260 }}>
            <div style={{ width: '100%', height: '100%', borderRadius: 12, background: 'linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
          </div>
        </div>
        <style>{`@keyframes shimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }`}</style>
      </div>
    );
  }

  // FIX CM-C002: Dynamic party types from API hook (already called at top)
  const partyTypeOpts = dynPT.filter(pt => ['supplier', 'subcontractor', 'labour_contractor'].includes(pt.code)).map(pt => ({ value: pt.code, label: pt.label, color: pt.code === 'supplier' ? 'bg-blue-500' : pt.code === 'subcontractor' ? 'bg-violet-500' : 'bg-amber-500' }));

  return (
    <div className="min-w-0 min-h-screen" style={{ background: T.pageBg }} data-testid="dashboard-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-6">
        {/* ── HEADER ── */}
        <FloatCard bg={T.cardBg} accent={T.primary} shadow="13,148,136">
          <div style={{ padding: '18px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, minWidth: 0, maxWidth: '100%' }}>
              <div style={{ width: 44, height: 44, flexShrink: 0, borderRadius: 12, background: 'linear-gradient(135deg,#14b8a6,#0891b2)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(20,184,166,0.35)' }}>
                <BarChart3 style={{ width: 20, height: 20, color: '#fff' }} />
              </div>
              <div style={{ minWidth: 0 }}>
                <h1 data-testid="dashboard-greeting" style={{ fontSize: 20, fontWeight: 900, color: T.textPrimary, margin: 0, letterSpacing: 0, overflowWrap: 'anywhere' }}>
                  Welcome, {user?.name}!
                </h1>
                <p data-testid="dashboard-period-label" style={{ fontSize: 10, color: T.textMuted, margin: '3px 0 0', overflowWrap: 'anywhere' }}>
                  Company-level overview · {filters.site_ids.length === 0 ? 'All Sites' : `${filters.site_ids.length} site(s)`} · Past {Math.round((new Date(filters.to_date) - new Date(filters.from_date)) / 86400000)} days
                </p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button onClick={() => setWidgetSettingsOpen(!widgetSettingsOpen)} data-testid="widget-settings-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: T.textSecondary, borderRadius: 10, cursor: 'pointer', background: `rgba(100,116,139,0.08)`, border: '1px solid rgba(100,116,139,0.2)' }}>
                <Settings style={{ width: 13, height: 13 }} />Widgets
              </button>
              <button onClick={() => setFiltersOpen(!filtersOpen)} data-testid="toggle-filters-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, borderRadius: 10, cursor: 'pointer', background: filtersOpen ? T.primary : `rgba(13,148,136,0.08)`, color: filtersOpen ? '#fff' : T.primary, border: `1px solid rgba(13,148,136,${filtersOpen ? 1 : 0.2})` }}>
                {filtersOpen ? <X style={{ width: 13, height: 13 }} /> : <Filter style={{ width: 13, height: 13 }} />}
                {filtersOpen ? 'Close' : 'Filters'}
              </button>
            </div>
          </div>
        </FloatCard>

        {/* Widget Settings */}
        {widgetSettingsOpen && (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
            <div style={{ padding: '16px' }} data-testid="widget-settings-panel">
              <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 12px' }}>Toggle Dashboard Widgets</p>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 8 }}>
                {[
                  { key: 'kpi_cards', label: 'KPI Cards' },
                  { key: 'monthly_trend', label: 'Monthly Trend' },
                  { key: 'site_spending', label: 'Site Spending' },
                  { key: 'party_distribution', label: 'Party Distribution' },
                  { key: 'expense_categories', label: 'Expense Categories' },
                  { key: 'top_parties', label: 'Top Parties' },
                  { key: 'quick_actions', label: 'Quick Actions' },
                  { key: 'recent_activity', label: 'Recent Activity' },
                ].map(w => (
                  <label key={w.key} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '8px 12px', borderRadius: 10, cursor: 'pointer', background: isWidgetVisible(w.key) ? 'rgba(13,148,136,0.07)' : '#f8fafc', border: `1px solid ${isWidgetVisible(w.key) ? 'rgba(13,148,136,0.2)' : '#e2e8f0'}` }}>
                    <input type="checkbox" data-testid={`dashboard-widget-${w.key.replaceAll('_', '-')}`} checked={isWidgetVisible(w.key)} onChange={() => toggleWidget(w.key)} style={{ accentColor: '#0d9488' }} />
                    <span style={{ fontSize: 11, fontWeight: 600, color: isWidgetVisible(w.key) ? '#0d9488' : '#64748b' }}>{w.label}</span>
                  </label>
                ))}
              </div>
            </div>
          </FloatCard>
        )}

        {/* ── KPI CARDS ── */}
        {isWidgetVisible('kpi_cards') && (
          <>
            <SectionLabel text="Overview" />
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 14 }} data-testid="kpi-cards">
              <KpiCard icon={FileText} value={stats?.challans?.total || 0} label="Challans"
                sub={(stats?.challans?.unchecked||0) > 0 ? `${stats.challans.unchecked} unchecked` : null}
                pal={PALETTE[6]} onClick={() => navigate('/challans')} testId="kpi-challans" />
              <KpiCard icon={Receipt} value={formatCurrency(stats?.bills?.total_amount||0)} label={`Bills (${stats?.bills?.total||0})`}
                sub={(stats?.bills?.unchecked||0) > 0 ? `${stats.bills.unchecked} unchecked` : null}
                pal={PALETTE[4]} onClick={() => navigate('/bills')} testId="kpi-bills" />
              <KpiCard icon={CreditCard} value={formatCurrency(stats?.payments?.total_amount||0)} label={`Payments (${stats?.payments?.total||0})`}
                sub={null} pal={PALETTE[3]} onClick={() => navigate('/payments')} testId="kpi-payments" />
              <KpiCard icon={Wallet} value={formatCurrency(stats?.expenses?.total_amount||0)} label={`Daily Kharch (${stats?.expenses?.total||0})`}
                sub={null} pal={PALETTE[2]} onClick={() => navigate('/other-expenses')} testId="kpi-expenses" />
              <KpiCard icon={Landmark} value={formatCurrency(stats?.receipts?.total_amount||0)} label="Govt Receipts"
                sub={null} pal={PALETTE[1]} onClick={() => navigate('/receipts')} testId="kpi-receipts" />
              <KpiCard icon={BarChart3} value="40" label="Current Status"
                sub="Site Summary · Drilldown" pal={PALETTE[0]} onClick={() => navigate('/company-report')} testId="kpi-company-report" />
              <KpiCard icon={LineChart} value={company?.name || 'Company'} label="Company Insights"
                sub="38 KPIs · Live Data" pal={PALETTE[7]} onClick={() => setSearchParams({ insights: '1' })} testId="company-insights-btn" />
            </div>
          </>
        )}

        {/* ── ALERT ── */}
        {(stats?.total_unchecked > 0 || stats?.pending_users > 0) && (
          <FloatCard bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" accent="#e11d48" shadow="225,29,72">
            <div style={{ padding: '14px 16px', display: 'flex', alignItems: 'center', gap: 12 }} data-testid="alert-bar">
              <AlertCircle style={{ width: 18, height: 18, color: '#e11d48', flexShrink: 0 }} />
              <p style={{ fontSize: 12, color: '#be123c', flex: 1, margin: 0, fontWeight: 600 }}>
                {stats?.total_unchecked > 0 && <><strong>{stats.total_unchecked} entries</strong> pending verification. </>}
                {stats?.pending_users > 0 && <><strong>{stats.pending_users} users</strong> awaiting approval.</>}
              </p>
              {hasPermission('checking_view') && (
                <button onClick={() => navigate('/checking')} data-testid="view-unchecked-btn"
                  style={{ fontSize: 11, fontWeight: 700, color: '#e11d48', padding: '5px 12px', borderRadius: 8, background: 'rgba(225,29,72,0.1)', border: '1px solid rgba(225,29,72,0.25)', cursor: 'pointer' }}>
                  View
                </button>
              )}
            </div>
          </FloatCard>
        )}

        {/* ── ANALYTICS (Phase 2: Lazy Charts) ── */}
        {analytics && (
          <>
            <SectionLabel text="Analytics" />
            <WhenVisible fallback={<ChartsSkeleton />}>
              <Suspense fallback={<ChartsSkeleton />}>
                <DashboardCharts analytics={analytics} isWidgetVisible={isWidgetVisible} />
              </Suspense>
            </WhenVisible>
          </>
        )}

        {/* ── QUICK ACTIONS + RECENT ACTIVITY ── */}
        {(isWidgetVisible('quick_actions') || isWidgetVisible('recent_activity')) && (
          <div data-testid="dashboard-actions-activity" className={`grid min-w-0 gap-4 ${isWidgetVisible('recent_activity') && isWidgetVisible('quick_actions') ? 'lg:grid-cols-[240px_minmax(0,1fr)]' : 'grid-cols-1'}`}>
            {isWidgetVisible('quick_actions') && (
              <FloatCard bg="linear-gradient(145deg,#f0fdfa,#ccfbf1)" accent="#0d9488" shadow="13,148,136">
                <div style={{ padding: '16px' }}>
                  <p style={{ fontSize: 11, fontWeight: 800, color: '#0d9488', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 12px' }}>Quick Actions</p>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                    {hasPermission('bill_create') && (
                      <button onClick={() => navigate('/bills/new')} data-testid="qa-new-bill"
                        style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '10px 12px', borderRadius: 10, background: '#fff', border: '1px solid rgba(225,29,72,0.15)', cursor: 'pointer', textAlign: 'left' }}>
                        <div style={{ width: 32, height: 32, borderRadius: 8, background: 'linear-gradient(135deg,#e11d48,#be123c)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}><Receipt style={{ width: 14, height: 14, color: '#fff' }} /></div>
                        <span style={{ fontSize: 12, fontWeight: 700, color: '#0f172a', flex: 1 }}>New Bill</span>
                        <ArrowRight style={{ width: 12, height: 12, color: '#94a3b8' }} />
                      </button>
                    )}
                    {hasPermission('payment_create') && (
                      <button onClick={() => navigate('/payments/new')} data-testid="qa-new-payment"
                        style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '10px 12px', borderRadius: 10, background: '#fff', border: '1px solid rgba(5,150,105,0.15)', cursor: 'pointer', textAlign: 'left' }}>
                        <div style={{ width: 32, height: 32, borderRadius: 8, background: 'linear-gradient(135deg,#059669,#16a34a)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}><CreditCard style={{ width: 14, height: 14, color: '#fff' }} /></div>
                        <span style={{ fontSize: 12, fontWeight: 700, color: '#0f172a', flex: 1 }}>New Payment</span>
                        <ArrowRight style={{ width: 12, height: 12, color: '#94a3b8' }} />
                      </button>
                    )}
                    {hasPermission('expense_create') && (
                      <button onClick={() => navigate('/expenses/new')} data-testid="qa-new-expense"
                        style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '10px 12px', borderRadius: 10, background: '#fff', border: '1px solid rgba(217,119,6,0.15)', cursor: 'pointer', textAlign: 'left' }}>
                        <div style={{ width: 32, height: 32, borderRadius: 8, background: 'linear-gradient(135deg,#d97706,#b45309)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}><Wallet style={{ width: 14, height: 14, color: '#fff' }} /></div>
                        <span style={{ fontSize: 12, fontWeight: 700, color: '#0f172a', flex: 1 }}>New Expense</span>
                        <ArrowRight style={{ width: 12, height: 12, color: '#94a3b8' }} />
                      </button>
                    )}
                    {hasPermission('checking_view') && (
                      <button onClick={() => navigate('/checking')} data-testid="qa-checking"
                        style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '10px 12px', borderRadius: 10, background: '#fff', border: '1px solid rgba(124,58,237,0.15)', cursor: 'pointer', textAlign: 'left' }}>
                        <div style={{ width: 32, height: 32, borderRadius: 8, background: 'linear-gradient(135deg,#7c3aed,#6d28d9)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}><CheckCircle style={{ width: 14, height: 14, color: '#fff' }} /></div>
                        <span style={{ fontSize: 12, fontWeight: 700, color: '#0f172a', flex: 1 }}>Checking</span>
                        <ArrowRight style={{ width: 12, height: 12, color: '#94a3b8' }} />
                      </button>
                    )}
                  </div>
                </div>
              </FloatCard>
            )}

            {isWidgetVisible('recent_activity') && (
              <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
                <div style={{ padding: '16px' }}>
                  <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 12px' }}>Recent Activity</p>
                  {activities.length === 0 ? (
                    <div style={{ textAlign: 'center', padding: '32px 0' }}>
                      <Clock style={{ width: 36, height: 36, color: '#cbd5e1', margin: '0 auto 8px' }} />
                      <p style={{ color: '#94a3b8', fontSize: 12 }}>No recent activity</p>
                    </div>
                  ) : (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                      {activities.map((a, i) => {
                        const actPal = a.type === 'bill' ? PALETTE[4] : a.type === 'payment' ? PALETTE[3] : PALETTE[6];
                        return (
                          <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '9px 12px', borderRadius: 10, background: actPal.bg }}>
                            <div style={{ width: 30, height: 30, borderRadius: 8, background: `linear-gradient(135deg,${actPal.accent},rgba(${actPal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                              {a.type === 'challan' ? <FileText style={{ width: 13, height: 13, color: '#fff' }} /> : a.type === 'bill' ? <Receipt style={{ width: 13, height: 13, color: '#fff' }} /> : <CreditCard style={{ width: 13, height: 13, color: '#fff' }} />}
                            </div>
                            <div style={{ flex: 1, minWidth: 0 }}>
                              <p style={{ fontSize: 11, fontWeight: 700, color: '#0f172a', margin: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{a.title}</p>
                              <p style={{ fontSize: 9, color: '#94a3b8', margin: 0 }}>{a.amount ? formatCurrency(a.amount) : a.status}</p>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </FloatCard>
            )}
          </div>
        )}
      </div>

      {/* ── FILTER SIDE PANEL ── */}
      {filtersOpen && (
        <div style={{ position: 'fixed', right: 0, top: 0, bottom: 0, width: 280, background: T.cardBg, borderLeft: `1px solid rgba(13,148,136,0.15)`, boxShadow: '-8px 0 32px rgba(13,148,136,0.1)', zIndex: 40, overflowY: 'auto', padding: 20 }} data-testid="filters-panel">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20 }}>
            <p style={{ fontSize: 13, fontWeight: 900, color: T.textPrimary, margin: 0 }}>Filters</p>
            <button onClick={() => setFiltersOpen(false)} style={{ padding: 6, borderRadius: 8, background: T.surfaceMuted, border: 'none', cursor: 'pointer' }}><X style={{ width: 14, height: 14, color: T.textSecondary }} /></button>
          </div>

          {/* Time Frame */}
          <div style={{ marginBottom: 20 }}>
            <p style={{ fontSize: 9, fontWeight: 800, color: T.textMuted, textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 10px' }}>Time Frame</p>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 10 }}>
              {[{ label: '1M', days: 30 }, { label: '3M', days: 90 }, { label: '6M', days: 180 }, { label: '1Y', days: 365 }, { label: '2Y', days: 730 }, { label: 'All', days: 3650 }].map(p => {
                const fd = new Date(Date.now() - p.days * 86400000).toISOString().slice(0, 10);
                const active = filters.from_date === fd;
                return (
                  <button key={p.label} onClick={() => setFilters(f => ({ ...f, from_date: fd }))} data-testid={`filter-${p.label}`}
                    style={{ padding: '5px 12px', borderRadius: 8, fontSize: 10, fontWeight: 800, cursor: 'pointer', background: active ? T.primary : T.surfaceMuted, color: active ? '#fff' : T.textSecondary, border: `1px solid ${active ? T.primary : T.border}` }}>
                    {p.label}
                  </button>
                );
              })}
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
              <div><label style={{ fontSize: 9, color: T.textMuted }}>From</label><Input type="date" className="h-8 text-xs mt-1" value={filters.from_date} onChange={e => setFilters(f => ({ ...f, from_date: e.target.value }))} /></div>
              <div><label style={{ fontSize: 9, color: T.textMuted }}>To</label><Input type="date" className="h-8 text-xs mt-1" value={filters.to_date} onChange={e => setFilters(f => ({ ...f, to_date: e.target.value }))} /></div>
            </div>
          </div>

          {/* Sites */}
          <div style={{ marginBottom: 20 }}>
            <p style={{ fontSize: 9, fontWeight: 800, color: T.textMuted, textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 10px' }}>Sites</p>
            <button onClick={selectAllSites} data-testid="filter-all-sites"
              style={{ width: '100%', textAlign: 'left', padding: '8px 12px', borderRadius: 8, fontSize: 11, fontWeight: 700, marginBottom: 6, cursor: 'pointer', background: filters.site_ids.length === 0 ? T.primary : T.surfaceMuted, color: filters.site_ids.length === 0 ? '#fff' : T.textSecondary, border: 'none' }}>
              All Sites
            </button>
            {(sites || []).map(s => (
              <label key={s.id} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '6px 10px', borderRadius: 8, cursor: 'pointer', marginBottom: 2 }}>
                <input type="checkbox" checked={filters.site_ids.includes(s.id)} onChange={() => toggleSite(s.id)} style={{ accentColor: T.primary }} />
                <span style={{ fontSize: 11, fontWeight: 600, color: '#334155' }}>{s.name}</span>
              </label>
            ))}
          </div>

          {/* Party Types */}
          <div style={{ marginBottom: 20 }}>
            <p style={{ fontSize: 9, fontWeight: 800, color: T.textMuted, textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 10px' }}>Party Types</p>
            {partyTypeOpts.map(pt => (
              <label key={pt.value} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '6px 10px', borderRadius: 8, cursor: 'pointer', marginBottom: 2 }}>
                <input type="checkbox" checked={filters.party_types.includes(pt.value)} onChange={() => togglePartyType(pt.value)} style={{ accentColor: T.primary }} />
                <span style={{ fontSize: 11, fontWeight: 600, color: '#334155' }}>{pt.label}</span>
              </label>
            ))}
          </div>

          {/* Verification */}
          <div style={{ marginBottom: 20 }}>
            <p style={{ fontSize: 9, fontWeight: 800, color: T.textMuted, textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 10px' }}>Verification</p>
            <div style={{ display: 'flex', gap: 6 }}>
              {['all', 'checked', 'unchecked'].map(s => (
                <button key={s} onClick={() => setFilters(f => ({ ...f, checked_status: s }))}
                  style={{ padding: '5px 12px', borderRadius: 8, fontSize: 10, fontWeight: 800, cursor: 'pointer', textTransform: 'capitalize', background: filters.checked_status === s ? '#7c3aed' : T.surfaceMuted, color: filters.checked_status === s ? '#fff' : T.textSecondary, border: 'none' }}>
                  {s}
                </button>
              ))}
            </div>
          </div>

          <button onClick={() => setFilters({ site_ids: [], from_date: new Date(Date.now() - 365 * 86400000).toISOString().slice(0, 10), to_date: new Date().toISOString().slice(0, 10), party_types: [], bill_types: [], checked_status: 'all' })} data-testid="reset-filters-btn"
            style={{ width: '100%', padding: '9px', borderRadius: 10, fontSize: 11, fontWeight: 700, color: '#64748b', background: '#f1f5f9', border: '1px solid #e2e8f0', cursor: 'pointer' }}>
            Reset to Default (1 Year)
          </button>
        </div>
      )}
    </div>
  );
};

export default DashboardPage;
