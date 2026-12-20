import React, { useState, useEffect, useCallback, useRef, lazy, Suspense } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import { Receipt, CreditCard, Wallet, CheckCircle, Filter, X, Settings, Landmark } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { WhenVisible } from '../components/WhenVisible';
import { Droplet } from '../components/ui/droplet';
import { ACCENT, FONT_SANS, HOME_TOKENS, useHomeMode } from '../components/home/homeTheme';
import { Eyebrow, GhostButton, HomeStyles, ModeToggle, SectionHead } from '../components/home/HomeKit';
import { HomeKpiCard } from '../components/home/HomeKpiCard';
import { RoyalShowcase } from '../components/home/RoyalShowcase';
import { RoyalBlackStyles } from '../components/home/RoyalBlack';
import { AlertBar, FiltersDrawer, HomeSkeleton, QuickActions, RecentActivity, WidgetSettings } from '../components/home/HomePanels';
import { keepRange, RANGES, rangeFrom, savedRange } from '../components/home/homeRange';
import { LowStockAlertCard } from '../components/home/LowStockAlertCard';
import { RetentionDueCard } from '../components/home/RetentionDueCard';
import { JamaOverdueCard } from '../components/home/JamaOverdueCard';
import { canVisitPage } from '../services/pagePolicies';
import { useDirectBill } from '../hooks/useDirectBill';
import { useRevisionWatch } from '../hooks/useRevisionWatch';
import { daysAgoIST, todayIST } from '../utils/istDate';

// Phase 2: Charts lazy-loaded (recharts 403KB chunk deferred until needed)
const DashboardCharts = lazy(() => import(/* webpackChunkName: "dashboard-charts" */ '../components/DashboardCharts'));
const CompanyInsightsShell = lazy(() => import(/* webpackChunkName: "insights-shell" */ './CompanyInsightsPage'));

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const greeting = () => { const h = new Date().getHours(); return h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening'; };
const checkedPct = k => (k?.total ? Math.round(((k.total - (k.unchecked || 0)) / k.total) * 100) : 0);

const DashboardPage = () => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const showInsights = searchParams.get('insights') === '1';
  const { user, hasPermission, company } = useAuth();
  const directBill = useDirectBill(hasPermission('bill_create'));
  const { sites } = useSite();
  const [stats, setStats] = useState(null);
  const [updating, setUpdating] = useState(0);   // R-BUG-176: a save is still being written: old figures are taken off, asked again shortly
  const [activities, setActivities] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [mode, toggleMode] = useHomeMode();
  const tk = HOME_TOKENS[mode];
  const dark = mode === 'dark';
  const shell = `sp-home sp-bleed min-h-screen ${dark ? 'sp-royal-black' : 'sp-royal-ivory'}`;
  const [visibleWidgets, setVisibleWidgets] = useState(["kpi_cards", "monthly_trend", "site_spending", "party_distribution", "expense_categories", "top_parties", "quick_actions", "recent_activity"]);
  const [widgetSettingsOpen, setWidgetSettingsOpen] = useState(false);

  // CEO users should be on /ceo dashboard, not here
  useEffect(() => {
    if (user?.is_ceo) {
      navigate('/ceo', { replace: true });
    }
  }, [user, navigate]);

  const [filters, setFilters] = useState({ site_ids: [], from_date: daysAgoIST(savedRange()), to_date: todayIST() });   // last period chip, this device

  const busy = useRef(false);
  const waiting = useRef(false);
  const loadSeq = useRef(0);
  const [fresh, setFresh] = useState(0);
  const readAt = useRef(null);   // the company revision the KPI figures on screen were read at   // Pocket 5: moves when another user's save is seen; the showcase and alert cards read again
  const loadDashboard = useCallback(async (quiet = false) => {
    const seq = ++loadSeq.current;   // only the newest read may paint
    busy.current = true;
    if (quiet !== true) setLoading(true);
    try {
      const params = {};
      if (filters.site_ids.length) params.site_ids = filters.site_ids.join(',');
      if (filters.from_date) params.from_date = filters.from_date;
      if (filters.to_date) params.to_date = filters.to_date;

      // Phase 1: Single KPI Pack call (replaces 3 separate calls)
      const [packRes, widgetRes] = await Promise.all([
        api.get('/api/kpi/pack', { params, fresh: quiet === true }),
        api.get('/api/user/widget-settings').catch(() => ({ data: {} }))
      ]);
      const pack = packRes.data;
      if (seq !== loadSeq.current) return;
      const rev = Number(packRes.headers?.['x-company-revision']);
      if (Number.isFinite(rev) && packRes.headers?.['x-company-revision'] !== undefined) readAt.current = rev;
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
        period: pack.period, sites: filters.site_ids,   // the sites these figures were read for (top-party ledger links)
      });
      if (widgetRes.data.widgets) setVisibleWidgets(widgetRes.data.widgets);
      waiting.current = false;
      setUpdating(0);
    } catch (error) {
      if (seq !== loadSeq.current) return;
      setStats(null);   // R-BUG-176: a failed refresh never leaves the earlier figures on screen as if current
      if (error?.response?.status === 423) setUpdating(n => n + 1);
      else { setUpdating(-1); toast.error('Failed to load dashboard'); }
    } finally {
      if (seq === loadSeq.current) { busy.current = false; setLoading(false); }
    }
  }, [filters]);
  useRevisionWatch(() => { loadDashboard(true); setFresh(n => n + 1); }, 5000, readAt);

  useEffect(() => { loadDashboard(); }, [loadDashboard]);
  useEffect(() => {   // R-BUG-176: the moment any read waits for a save, the earlier figures leave the screen; when it is done, fresh ones load
    const onStatus = ({ detail }) => {
      if (detail?.state === 'pending' && String(detail.message || '').startsWith('Figure')) { waiting.current = true; setStats(null); setUpdating(n => (n > 0 ? n : 1)); }
      if (detail?.state === 'ready' && waiting.current && !busy.current) loadDashboard();
    };
    window.addEventListener('sitepe-save-status', onStatus);
    return () => window.removeEventListener('sitepe-save-status', onStatus);
  }, [loadDashboard]);
  useEffect(() => {
    if (updating <= 0 || updating > 6) return undefined;
    const timer = setTimeout(() => { if (!busy.current) loadDashboard(); }, 2500);
    return () => clearTimeout(timer);
  }, [updating, loadDashboard]);

  const toggleSite = (id) => {
    setFilters(f => ({
      ...f,
      site_ids: f.site_ids.includes(id) ? f.site_ids.filter(s => s !== id) : [...f.site_ids, id]
    }));
  };

  const selectAllSites = () => setFilters(f => ({ ...f, site_ids: [] }));

  const isWidgetVisible = (w) => visibleWidgets.includes(w);
  const toggleWidget = async (w) => {
    const next = visibleWidgets.includes(w) ? visibleWidgets.filter(x => x !== w) : [...visibleWidgets, w];
    setVisibleWidgets(next);
    try { await api.put('/api/user/widget-settings', { visible_widgets: next }); } catch {}
  };

  // ── Insights shell: gated by ?insights=1 URL param (FE-I2, renders BEFORE dashboard loading) ──
  if (showInsights) {
    return (
      <Suspense fallback={<div style={{ padding: 40, textAlign: 'center', color: '#94a3b8' }}>Loading Insights...</div>}>
        <CompanyInsightsShell onClose={() => setSearchParams({})} mode={mode} onToggleMode={toggleMode} />
      </Suspense>
    );
  }

  if (updating && !stats) {
    return (
      <div className={shell} style={{ colorScheme: tk.colorScheme }} data-testid="dashboard-page" data-mode={mode}>
        <HomeStyles /><RoyalBlackStyles />
        <div role="status" className="mx-auto mt-16 max-w-md rounded-3xl border border-amber-300 bg-amber-50 p-6 text-center text-amber-950" data-testid="dashboard-updating">
          <p className="text-base font-bold" data-testid="dashboard-updating-title">{updating < 0 ? 'Dashboard ke figure load nahi hue' : 'Figure update ho rahe hain…'}</p>
          <p className="mt-1 text-sm">{updating < 0 ? 'Purane figure nahi dikhaye ja rahe. Dobara dekhein dabaiye.' : 'Abhi koi save chal raha hai. Purane figure nahi dikhaye ja rahe; kuch second me naye figure aa jayenge.'}</p>
          <button type="button" onClick={loadDashboard} disabled={loading} className="mt-4 rounded-full bg-amber-900 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-amber-800 disabled:opacity-60" data-testid="dashboard-updating-retry">Dobara dekhein</button>
        </div>
      </div>
    );
  }

  if (loading && !stats) return (<div className={shell} style={{ colorScheme: tk.colorScheme }} data-testid="dashboard-page" data-mode={mode}>
    <HomeStyles /><RoyalBlackStyles /><HomeSkeleton tk={tk} /></div>);

  const siteLimited = !(user?.is_owner || user?.is_admin || user?.is_super_admin) && user?.assigned_site_ids?.length > 0;
  const scope = filters.site_ids.length === 0 ? (siteLimited ? 'Your sites' : 'All Sites') : `${filters.site_ids.length} site(s)`;
  const days = Math.round((new Date(filters.to_date) - new Date(filters.from_date)) / 86400000);
  const footnote = `${scope} · past ${days} days`;
  const canCheck = hasPermission('checking_view');
  const status = k => (k?.unchecked > 0 ? [`${k.unchecked} of ${k.total} unchecked`, null] : k?.total ? ['All checked', ACCENT.emerald[0]] : ['No entries yet', tk.muted]);
  const chip = (k, testId) => (k?.unchecked > 0
    ? (canCheck ? { text: `Verify ${k.unchecked}`, onClick: () => navigate('/checking'), testId } : { text: `${k.unchecked} pending`, testId })
    : { text: k?.total ? 'All clear' : 'Nothing yet', color: ACCENT.emerald[0], testId });
  const cells = (k, word) => [[formatCurrency(k?.total_amount || 0), word], [(k?.total || 0).toLocaleString('en-IN'), 'entries'],
    [(k?.unchecked || 0).toLocaleString('en-IN'), 'unchecked', k?.unchecked > 0 ? ACCENT.ember[0] : undefined]];
  const modules = [
    { testId: 'kpi-challans', name: 'Challans', accent: ACCENT.teal, k: stats?.challans, value: stats?.challans?.total || 0, label: 'Challans', word: 'value', path: '/challans', cta: 'Open challans' },
    { testId: 'kpi-bills', name: 'Bills', accent: ACCENT.ember, k: stats?.bills, value: formatCurrency(stats?.bills?.total_amount || 0), label: `Bills (${stats?.bills?.total || 0})`, word: 'billed', path: '/bills', cta: 'Open bills' },
    { testId: 'kpi-payments', name: 'Payments', accent: ACCENT.emerald, k: stats?.payments, value: formatCurrency(stats?.payments?.total_amount || 0), label: `Payments (${stats?.payments?.total || 0})`, word: 'paid', path: '/payments', cta: 'Open payments' },
    { testId: 'kpi-expenses', name: 'Daily Kharch', accent: ACCENT.amber, k: stats?.expenses, value: formatCurrency(stats?.expenses?.total_amount || 0), label: `Daily Kharch (${stats?.expenses?.total || 0})`, word: 'spent', path: '/other-expenses', cta: 'Open daily kharch' },
  ];
  const actions = [
    hasPermission('bill_create') && directBill?.direct_bill && { testId: 'qa-new-bill', label: 'New Bill', icon: Receipt, accent: ACCENT.ember, path: '/bills/new' },
    hasPermission('payment_create') && { testId: 'qa-new-payment', label: 'New Payment', icon: CreditCard, accent: ACCENT.emerald, path: '/payments/new' },
    hasPermission('expense_create') && { testId: 'qa-new-expense', label: 'New Expense', icon: Wallet, accent: ACCENT.amber, path: '/expenses/new' },
    canCheck && { testId: 'qa-checking', label: 'Checking', icon: CheckCircle, accent: ACCENT.violet, path: '/checking' },
  ].filter(Boolean);
  const showQa = isWidgetVisible('quick_actions'), showActivity = isWidgetVisible('recent_activity');

  return (
    <div className={shell} style={{ colorScheme: tk.colorScheme, transition: 'background-color .4s ease' }} data-testid="dashboard-page" data-mode={mode}>
      <HomeStyles /><RoyalBlackStyles />
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 sm:py-12 space-y-10" style={{ fontFamily: FONT_SANS }}>
        {/* ── HERO ── */}
        <header className="sp-rise">
          <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', flexWrap: 'wrap', gap: 20 }}>
            <div style={{ minWidth: 0, maxWidth: '100%' }}>
              <Eyebrow color={tk.muted} testId="dashboard-hello">{greeting()}{company?.name ? ` · ${company.name}` : ''}</Eyebrow>
              <h1 data-testid="dashboard-greeting" style={{ margin: '12px 0 0', fontSize: 'clamp(32px, 5vw, 54px)', fontWeight: 800, letterSpacing: '-0.045em', lineHeight: 1.02, color: tk.text, overflowWrap: 'anywhere' }}>
                Welcome, {user?.name}.
              </h1>
              <p data-testid="dashboard-period-label" style={{ margin: '12px 0 0', fontSize: 15, color: tk.muted, overflowWrap: 'anywhere' }}>
                {siteLimited ? 'Overview' : 'Company-level overview'} · {scope} · Past {days} days
              </p>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
              <ModeToggle mode={mode} onToggle={toggleMode} tk={tk} />
              <GhostButton tk={tk} active={widgetSettingsOpen} onClick={() => setWidgetSettingsOpen(!widgetSettingsOpen)} data-testid="widget-settings-btn">
                <Settings style={{ width: 14, height: 14 }} />Widgets</GhostButton>
              <GhostButton tk={tk} active={filtersOpen} onClick={() => setFiltersOpen(!filtersOpen)} data-testid="toggle-filters-btn">
                {filtersOpen ? <X style={{ width: 14, height: 14 }} /> : <Filter style={{ width: 14, height: 14 }} />}{filtersOpen ? 'Close' : 'Filters'}</GhostButton>
            </div>
          </div>
          <div className="lg-drop-host lg-round" style={{ display: 'flex', gap: 4, flexWrap: 'wrap', marginTop: 24, width: 'fit-content', maxWidth: '100%', padding: 4, borderRadius: 24, border: `1px solid ${tk.border}`, background: tk.chipBg, backdropFilter: tk.blur, WebkitBackdropFilter: tk.blur }} data-testid="home-range-chips">
            {RANGES.map(([label, d]) => { const fd = rangeFrom(d); return <GhostButton key={label} tk={tk} drop active={filters.from_date === fd}
              onClick={() => { keepRange(d); setFilters(f => ({ ...f, from_date: fd, to_date: todayIST() })); }} data-testid={`home-range-${label}`}>{label === 'All' ? 'All time' : label}</GhostButton>; })}<Droplet active={filters.from_date} testId="home-range-droplet" />
          </div>
        </header>

        {widgetSettingsOpen && <WidgetSettings tk={tk} isVisible={isWidgetVisible} onToggle={toggleWidget} />}

        {(stats?.total_unchecked > 0 || stats?.pending_users > 0) && (
          <AlertBar tk={tk} unchecked={stats.total_unchecked} pendingUsers={stats.pending_users} canView={canCheck} navigate={navigate} />
        )}

        {canVisitPage(user, '/insights/low-stock') && <LowStockAlertCard key={`low-${fresh}`} tk={tk} siteIds={filters.site_ids} navigate={navigate} />}
        {canVisitPage(user, '/outstanding/receivables') && <RetentionDueCard key={`ret-${fresh}`} tk={tk} siteIds={filters.site_ids} navigate={navigate} />}
        {canVisitPage(user, '/company-report') && <JamaOverdueCard key={`jama-${fresh}`} tk={tk} siteIds={filters.site_ids} navigate={navigate} />}

        <RoyalShowcase tk={tk} user={user} navigate={navigate} companyName={company?.name} siteCount={(sites || []).length} onInsights={() => setSearchParams({ insights: '1' })} ready={!loading} refresh={fresh} />

        {/* ── KPI CARDS ── */}
        {isWidgetVisible('kpi_cards') && (
          <section data-testid="kpi-cards">
            <SectionHead tk={tk} right={footnote}>Overview · {modules.length + 1}</SectionHead>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 400px), 1fr))', gap: 18 }}>
              {modules.map((m, i) => { const [eyebrow, color] = status(m.k); return <HomeKpiCard key={m.testId} tk={tk} accent={m.accent} testId={m.testId} name={m.name}
                index={`0${i + 1} / 05`} eyebrow={eyebrow} eyebrowColor={color} value={m.value} label={m.label} ring={{ pct: checkedPct(m.k) }}
                cells={cells(m.k, m.word)} footnote={footnote} chip={chip(m.k, `${m.testId}-chip`)} cta={m.cta} onClick={() => navigate(m.path)} flip={i % 2 === 1} delay={i * 70} />; })}
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 280px), 1fr))', gap: 18, marginTop: 18 }}>
              <HomeKpiCard tk={tk} accent={ACCENT.royal} testId="kpi-receipts" name="Govt Receipts" index="05 / 05" eyebrow="Received in period"
                value={formatCurrency(stats?.receipts?.total_amount || 0)} label="Govt Receipts" icon={Landmark}
                cells={[[formatCurrency(stats?.receipts?.total_amount || 0), 'received'], [`${days} days`, 'period'], [scope, 'scope']]}
                footnote="Government receipts" chip={null} cta="Open receipts" onClick={() => navigate('/receipts')} delay={280} />
            </div>
          </section>
        )}

        {/* ── ANALYTICS (Phase 2: Lazy Charts) ── */}
        {analytics && (
          <section>
            <SectionHead tk={tk}>Analytics</SectionHead>
            <WhenVisible fallback={<div style={{ height: 300, borderRadius: 24, background: tk.surface, border: `1px solid ${tk.border}` }} />}>
              <Suspense fallback={<div style={{ height: 300, borderRadius: 24, background: tk.surface, border: `1px solid ${tk.border}` }} />}>
                <DashboardCharts analytics={analytics} isWidgetVisible={isWidgetVisible} tk={tk} />
              </Suspense>
            </WhenVisible>
          </section>
        )}

        {/* ── QUICK ACTIONS + RECENT ACTIVITY ── */}
        {(showQa || showActivity) && (
          <div data-testid="dashboard-actions-activity" className={`grid min-w-0 items-start gap-[18px] ${showQa && showActivity ? 'lg:grid-cols-[300px_minmax(0,1fr)]' : 'grid-cols-1'}`}>
            {showQa && <QuickActions tk={tk} actions={actions} navigate={navigate} />}
            {showActivity && <RecentActivity tk={tk} activities={activities} />}
          </div>
        )}
      </div>

      {filtersOpen && <FiltersDrawer tk={tk} filters={filters} setFilters={setFilters} sites={sites}
        onClose={() => setFiltersOpen(false)} onToggleSite={toggleSite} onAllSites={selectAllSites}
        onReset={() => { keepRange(365); setFilters({ site_ids: [], from_date: rangeFrom(365), to_date: todayIST() }); }} />}
    </div>
  );
};

export default DashboardPage;
