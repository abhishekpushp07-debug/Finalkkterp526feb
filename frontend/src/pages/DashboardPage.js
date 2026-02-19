import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import {
  FileText, Receipt, CreditCard, Wallet, AlertCircle, TrendingUp, ArrowRight,
  Plus, CheckCircle, Clock, BarChart3, Filter, X, ChevronRight, Package, Settings,
  Landmark
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { toast } from 'sonner';
import axios from 'axios';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  PieChart, Pie, Cell, AreaChart, Area
} from 'recharts';
import { FloatCard, SectionLabel, PALETTE } from '../components/Theme.jsx';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const CHART_COLORS = ['#0d9488','#7c3aed','#e11d48','#d97706','#0284c7','#059669','#9333ea','#ea580c'];

// ── Premium KPI Card ──
const KpiCard = ({ icon: Icon, value, label, sub, pal, onClick, testId }) => {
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
        cursor: 'pointer', padding: 16, position: 'relative', overflow: 'hidden',
      }}>
      {/* Radial glow */}
      <div style={{ position: 'absolute', top: 0, right: 0, width: 80, height: 80, borderRadius: '50%', background: `radial-gradient(circle at top right, rgba(${pal.shadow},0.12), transparent 70%)`, pointerEvents: 'none' }} />
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 12 }}>
        <div style={{ width: 36, height: 36, borderRadius: 10, background: `linear-gradient(135deg,${pal.accent},rgba(${pal.shadow},0.7))`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 4px 10px rgba(${pal.shadow},0.3)` }}>
          <Icon style={{ width: 16, height: 16, color: '#fff' }} />
        </div>
        {sub && <span style={{ fontSize: 9, fontWeight: 800, padding: '2px 8px', borderRadius: 20, background: `rgba(${pal.shadow},0.12)`, color: pal.accent }}>{sub}</span>}
      </div>
      <p style={{ fontSize: 22, fontWeight: 900, color: '#0f172a', margin: '0 0 4px', letterSpacing: '-0.03em', lineHeight: 1 }}>{value}</p>
      <p style={{ fontSize: 10, color: '#64748b', fontWeight: 600, margin: 0 }}>{label}</p>
    </div>
  );
};

const DashboardPage = () => {
  const navigate = useNavigate();
  const { user, hasPermission } = useAuth();
  const { sites } = useSite();
  const [stats, setStats] = useState(null);
  const [activities, setActivities] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [visibleWidgets, setVisibleWidgets] = useState(["kpi_cards", "monthly_trend", "site_spending", "party_distribution", "expense_categories", "top_parties", "quick_actions", "recent_activity"]);
  const [widgetSettingsOpen, setWidgetSettingsOpen] = useState(false);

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
      if (filters.party_types.length) params.party_types = filters.party_types.join(',');
      if (filters.bill_types.length) params.bill_types = filters.bill_types.join(',');
      if (filters.checked_status !== 'all') params.checked_status = filters.checked_status;

      const [statsRes, activityRes, analyticsRes, widgetRes] = await Promise.all([
        api.get('/api/dashboard/stats', { params }),
        api.get('/api/dashboard/recent-activity'),
        api.get('/api/dashboard/analytics', { params }),
        api.get('/api/user/widget-settings').catch(() => ({ data: {} }))
      ]);
      setStats(statsRes.data);
      setActivities(activityRes.data.activities || []);
      setAnalytics(analyticsRes.data);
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
      <div className="bg-slate-900/95 border border-slate-700 rounded-xl p-3 shadow-xl">
        <p className="font-semibold text-white mb-1 text-xs">{label}</p>
        {payload.map((entry, i) => (
          <p key={i} className="text-xs" style={{ color: entry.color }}>{entry.name}: {formatCurrency(entry.value)}</p>
        ))}
      </div>
    );
  };

  if (loading && !stats) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: 400 }}>
        <div style={{ width: 40, height: 40, borderRadius: '50%', border: '4px solid rgba(13,148,136,0.2)', borderTopColor: '#0d9488', animation: 'spin 0.8s linear infinite' }} />
      </div>
    );
  }

  const partyTypeOpts = [
    { value: 'supplier', label: 'Supplier', color: 'bg-blue-500' },
    { value: 'subcontractor', label: 'Subcontractor', color: 'bg-violet-500' },
    { value: 'labour_contractor', label: 'Labour', color: 'bg-amber-500' },
  ];

  return (
    <div className="flex gap-0">
      {/* Main Dashboard */}
      <div className={`flex-1 space-y-6 animate-slide-in transition-all ${filtersOpen ? 'mr-72' : ''}`}>
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-black text-slate-900">Welcome, {user?.name}!</h1>
            <p className="text-slate-500 mt-1">
              Company-level overview &middot; {filters.site_ids.length === 0 ? 'All Sites' : `${filters.site_ids.length} site(s)`} &middot; Past {Math.round((new Date(filters.to_date) - new Date(filters.from_date)) / 86400000)} days
            </p>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={() => setWidgetSettingsOpen(!widgetSettingsOpen)} data-testid="widget-settings-btn">
              <Settings className="w-4 h-4 mr-1" />Widgets
            </Button>
            <Button variant={filtersOpen ? 'default' : 'outline'} onClick={() => setFiltersOpen(!filtersOpen)} className={filtersOpen ? 'bg-rose-500 hover:bg-rose-600 text-white' : ''} data-testid="toggle-filters-btn">
              {filtersOpen ? <X className="w-4 h-4 mr-2" /> : <Filter className="w-4 h-4 mr-2" />}
              {filtersOpen ? 'Close' : 'Filters'}
            </Button>
          </div>
        </div>

        {/* Widget Settings Panel */}
        {widgetSettingsOpen && (
          <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm" data-testid="widget-settings-panel">
            <h3 className="font-bold text-slate-800 text-sm mb-3">Toggle Dashboard Widgets</h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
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
                <label key={w.key} className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-50 cursor-pointer text-sm">
                  <input type="checkbox" checked={isWidgetVisible(w.key)} onChange={() => toggleWidget(w.key)} className="rounded border-slate-300 text-rose-500" />
                  <span className="font-medium text-slate-700">{w.label}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        {/* KPI Cards — Jewel Diamond Style */}
        {isWidgetVisible('kpi_cards') && (() => {
          const DCLIP = 'polygon(16px 0%, calc(100% - 16px) 0%, 100% 16px, 100% calc(100% - 16px), calc(100% - 16px) 100%, 16px 100%, 0% calc(100% - 16px), 0% 16px)';
          const kpiDefs = [
            { path:'/challans', icon:<FileText className="w-6 h-6" />, val: stats?.challans?.total || 0, label:'Challans', sub:(stats?.challans?.unchecked||0)>0?`${stats.challans.unchecked} unchecked`:null, hue:220, testId:'kpi-challans' },
            { path:'/bills',    icon:<Receipt className="w-6 h-6" />,  val: formatCurrency(stats?.bills?.total_amount||0), label:`Bills (${stats?.bills?.total||0})`, sub:(stats?.bills?.unchecked||0)>0?`${stats.bills.unchecked} unchecked`:null, hue:350, testId:'kpi-bills' },
            { path:'/payments', icon:<CreditCard className="w-6 h-6" />, val: formatCurrency(stats?.payments?.total_amount||0), label:`Payments (${stats?.payments?.total||0})`, sub:null, hue:152, testId:'kpi-payments' },
            { path:'/expenses', icon:<Wallet className="w-6 h-6" />,    val: formatCurrency(stats?.expenses?.total_amount||0),  label:`Expenses (${stats?.expenses?.total||0})`,  sub:null, hue:38,  testId:'kpi-expenses' },
            { path:'/receipts', icon:<TrendingUp className="w-6 h-6" />, val: formatCurrency(stats?.receipts?.total_amount||0), label:'Govt Receipts', sub:null, hue:272, testId:'kpi-receipts' },
            { path:'/company-report', icon:<BarChart3 className="w-6 h-6" />, val:'40', label:'Company Report', sub:'40-Point Analysis', hue:174, testId:'kpi-company-report' },
          ];
          return (
            <div className="grid grid-cols-2 lg:grid-cols-6 gap-5 py-1" data-testid="kpi-cards">
              {kpiDefs.map((k) => (
                <div key={k.testId} onClick={() => navigate(k.path)} className="relative cursor-pointer group" data-testid={k.testId}
                  style={{filter:`drop-shadow(0 12px 20px hsla(${k.hue},80%,40%,0.45)) drop-shadow(0 3px 6px rgba(0,0,0,0.5))`}}>
                  <div className="relative overflow-hidden transition-transform duration-200 group-hover:-translate-y-1"
                    style={{
                      clipPath: DCLIP,
                      background:`linear-gradient(145deg, hsl(${k.hue},75%,22%) 0%, hsl(${k.hue},65%,13%) 100%)`,
                    }}>
                    {/* Gloss */}
                    <div className="absolute inset-0 pointer-events-none" style={{background:`linear-gradient(175deg, hsla(${k.hue},100%,90%,0.13) 0%, transparent 55%)`}} />
                    {/* Scanline */}
                    <div className="absolute inset-0 pointer-events-none opacity-[0.03]" style={{backgroundImage:'repeating-linear-gradient(0deg,transparent,transparent 2px,rgba(255,255,255,.5) 2px,rgba(255,255,255,.5) 3px)'}} />

                    <div className="relative p-4">
                      <div className="mb-2" style={{color:`hsl(${k.hue},80%,70%)`, filter:`drop-shadow(0 0 6px hsla(${k.hue},80%,60%,0.6))`}}>{k.icon}</div>
                      <p className="text-xl font-black text-white leading-none" style={{textShadow:`0 0 16px hsla(${k.hue},80%,60%,0.4)`}}>{k.val}</p>
                      <p className="text-[11px] mt-1.5" style={{color:`hsla(${k.hue},60%,75%,0.8)`}}>{k.label}</p>
                      {k.sub && <span className="mt-1.5 inline-block text-[9px] px-2 py-0.5 rounded-sm font-bold" style={{background:'rgba(255,255,255,0.1)', color:`hsl(${k.hue},80%,80%)`}}>{k.sub}</span>}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          );
        })()}

        {/* Alert */}
        {(stats?.total_unchecked > 0 || stats?.pending_users > 0) && (
          <div className="rounded-xl p-4 border-l-4 border-red-500 bg-red-50" data-testid="alert-bar">
            <div className="flex items-center gap-3">
              <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0" />
              <p className="text-sm text-red-800 flex-1">
                {stats?.total_unchecked > 0 && <strong>{stats.total_unchecked} entries</strong>}{stats?.total_unchecked > 0 && ' pending verification. '}
                {stats?.pending_users > 0 && <strong>{stats.pending_users} users</strong>}{stats?.pending_users > 0 && ' awaiting approval.'}
              </p>
              {hasPermission('checking_view') && <Button size="sm" variant="outline" className="border-red-300 text-red-700 hover:bg-red-100" onClick={() => navigate('/checking')} data-testid="view-unchecked-btn">View</Button>}
            </div>
          </div>
        )}

        {/* Charts */}
        {analytics && (
          <div className="space-y-6">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-rose-500 to-violet-500 flex items-center justify-center"><BarChart3 className="w-4 h-4 text-white" /></div>
              <h2 className="text-xl font-bold text-slate-900">Analytics</h2>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Monthly Trend */}
              {isWidgetVisible('monthly_trend') && analytics.monthly_trend?.length > 0 && (
                <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm" data-testid="chart-monthly">
                  <h3 className="text-sm font-bold text-slate-700 mb-4 uppercase tracking-wide">Monthly Trend (12 months)</h3>
                  <ResponsiveContainer width="100%" height={280}>
                    <AreaChart data={analytics.monthly_trend}>
                      <defs>
                        <linearGradient id="gBills" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#f43f5e" stopOpacity={0.3}/><stop offset="95%" stopColor="#f43f5e" stopOpacity={0}/></linearGradient>
                        <linearGradient id="gPay" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#10b981" stopOpacity={0.3}/><stop offset="95%" stopColor="#10b981" stopOpacity={0}/></linearGradient>
                        <linearGradient id="gRec" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.3}/><stop offset="95%" stopColor="#8b5cf6" stopOpacity={0}/></linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                      <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#64748b' }} />
                      <YAxis tick={{ fontSize: 11, fill: '#64748b' }} tickFormatter={v => v >= 100000 ? `${(v/100000).toFixed(0)}L` : v >= 1000 ? `${(v/1000).toFixed(0)}K` : v} />
                      <Tooltip content={<CustomTooltip />} />
                      <Legend />
                      <Area type="monotone" dataKey="bills" name="Bills" stroke="#f43f5e" fill="url(#gBills)" strokeWidth={2.5} />
                      <Area type="monotone" dataKey="payments" name="Payments" stroke="#10b981" fill="url(#gPay)" strokeWidth={2.5} />
                      <Area type="monotone" dataKey="receipts" name="Receipts" stroke="#8b5cf6" fill="url(#gRec)" strokeWidth={2.5} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}

              {/* Site Spending */}
              {isWidgetVisible('site_spending') && analytics.site_spending?.length > 0 && (
                <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm" data-testid="chart-sites">
                  <h3 className="text-sm font-bold text-slate-700 mb-4 uppercase tracking-wide">Site-wise Spending</h3>
                  <ResponsiveContainer width="100%" height={280}>
                    <BarChart data={analytics.site_spending} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                      <XAxis type="number" tick={{ fontSize: 10, fill: '#64748b' }} tickFormatter={v => v >= 100000 ? `${(v/100000).toFixed(0)}L` : `${(v/1000).toFixed(0)}K`} />
                      <YAxis dataKey="name" type="category" tick={{ fontSize: 10, fill: '#334155', fontWeight: 600 }} width={90} />
                      <Tooltip content={<CustomTooltip />} />
                      <Bar dataKey="bills" name="Bills" fill="#f43f5e" radius={[0, 6, 6, 0]} />
                      <Bar dataKey="payments" name="Payments" fill="#10b981" radius={[0, 6, 6, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}

              {/* Party Distribution */}
              {isWidgetVisible('party_distribution') && analytics.party_distribution?.length > 0 && (
                <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm" data-testid="chart-party">
                  <h3 className="text-sm font-bold text-slate-700 mb-4 uppercase tracking-wide">Bills by Party Type</h3>
                  <ResponsiveContainer width="100%" height={280}>
                    <PieChart>
                      <Pie data={analytics.party_distribution} cx="50%" cy="50%" innerRadius={65} outerRadius={105} paddingAngle={4} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`} labelLine={{ stroke: '#94a3b8' }}>
                        {analytics.party_distribution.map((_, i) => <Cell key={i} fill={BOLD_COLORS[i % BOLD_COLORS.length]} />)}
                      </Pie>
                      <Tooltip formatter={v => formatCurrency(v)} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              )}

              {/* Expense Categories */}
              {isWidgetVisible('expense_categories') && analytics.expense_categories?.length > 0 && (
                <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm" data-testid="chart-expense">
                  <h3 className="text-sm font-bold text-slate-700 mb-4 uppercase tracking-wide">Expense Categories</h3>
                  <ResponsiveContainer width="100%" height={280}>
                    <PieChart>
                      <Pie data={analytics.expense_categories} cx="50%" cy="50%" outerRadius={105} paddingAngle={3} dataKey="value" label={({ name, percent }) => percent > 0.05 ? `${name}` : ''}>
                        {analytics.expense_categories.map((_, i) => <Cell key={i} fill={BOLD_COLORS[i % BOLD_COLORS.length]} />)}
                      </Pie>
                      <Tooltip formatter={v => formatCurrency(v)} />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            {/* Top Parties */}
            {isWidgetVisible('top_parties') && analytics.top_parties?.length > 0 && (
              <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm" data-testid="top-parties">
                <h3 className="text-sm font-bold text-slate-700 mb-4 uppercase tracking-wide">Top Parties by Billing</h3>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  {analytics.top_parties.map((p, i) => (
                    <div key={i} className="rounded-xl p-4" style={{ backgroundColor: `${BOLD_COLORS[i % BOLD_COLORS.length]}10`, borderLeft: `4px solid ${BOLD_COLORS[i % BOLD_COLORS.length]}` }}>
                      <p className="font-bold text-slate-800 text-sm truncate">{p.name}</p>
                      <p className="text-lg font-black text-slate-900 mt-1">{formatCurrency(p.amount)}</p>
                      <p className="text-xs text-slate-500">{p.bills} bills</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Quick Actions & Activity */}
        {(isWidgetVisible('quick_actions') || isWidgetVisible('recent_activity')) && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {isWidgetVisible('quick_actions') && (
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
            <h2 className="text-sm font-bold text-slate-700 mb-4 uppercase tracking-wide">Quick Actions</h2>
            <div className="space-y-2">
              {hasPermission('bill_create') && <button onClick={() => navigate('/bills/new')} className="w-full flex items-center gap-3 p-3 rounded-xl hover:bg-rose-50 text-left transition-colors" data-testid="qa-new-bill"><div className="w-9 h-9 rounded-lg bg-rose-500 flex items-center justify-center"><Receipt className="w-4 h-4 text-white" /></div><span className="font-medium text-slate-700 text-sm">New Bill</span><ArrowRight className="w-4 h-4 ml-auto text-slate-400" /></button>}
              {hasPermission('payment_create') && <button onClick={() => navigate('/payments/new')} className="w-full flex items-center gap-3 p-3 rounded-xl hover:bg-emerald-50 text-left transition-colors" data-testid="qa-new-payment"><div className="w-9 h-9 rounded-lg bg-emerald-500 flex items-center justify-center"><CreditCard className="w-4 h-4 text-white" /></div><span className="font-medium text-slate-700 text-sm">New Payment</span><ArrowRight className="w-4 h-4 ml-auto text-slate-400" /></button>}
              {hasPermission('expense_create') && <button onClick={() => navigate('/expenses/new')} className="w-full flex items-center gap-3 p-3 rounded-xl hover:bg-amber-50 text-left transition-colors" data-testid="qa-new-expense"><div className="w-9 h-9 rounded-lg bg-amber-500 flex items-center justify-center"><Wallet className="w-4 h-4 text-white" /></div><span className="font-medium text-slate-700 text-sm">New Expense</span><ArrowRight className="w-4 h-4 ml-auto text-slate-400" /></button>}
              {hasPermission('checking_view') && <button onClick={() => navigate('/checking')} className="w-full flex items-center gap-3 p-3 rounded-xl hover:bg-violet-50 text-left transition-colors" data-testid="qa-checking"><div className="w-9 h-9 rounded-lg bg-violet-500 flex items-center justify-center"><CheckCircle className="w-4 h-4 text-white" /></div><span className="font-medium text-slate-700 text-sm">Checking</span><ArrowRight className="w-4 h-4 ml-auto text-slate-400" /></button>}
            </div>
          </div>
          )}

          {isWidgetVisible('recent_activity') && (
          <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
            <h2 className="text-sm font-bold text-slate-700 mb-4 uppercase tracking-wide">Recent Activity</h2>
            {activities.length === 0 ? (
              <div className="text-center py-8 text-slate-400"><Clock className="w-10 h-10 mx-auto mb-2 opacity-50" /><p>No recent activity</p></div>
            ) : (
              <div className="space-y-2">
                {activities.map((a, i) => (
                  <div key={i} className="flex items-center gap-3 p-3 rounded-xl hover:bg-slate-50 transition-colors">
                    <div className={`w-9 h-9 rounded-lg flex items-center justify-center ${a.type === 'challan' ? 'bg-blue-100 text-blue-600' : a.type === 'bill' ? 'bg-rose-100 text-rose-600' : 'bg-emerald-100 text-emerald-600'}`}>
                      {a.type === 'challan' ? <FileText className="w-4 h-4" /> : a.type === 'bill' ? <Receipt className="w-4 h-4" /> : <CreditCard className="w-4 h-4" />}
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-slate-800 text-sm truncate">{a.title}</p>
                      <p className="text-xs text-slate-500">{a.amount ? formatCurrency(a.amount) : a.status}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
          )}
        </div>
        )}
      </div>

      {/* Side Filters Panel */}
      {filtersOpen && (
        <div className="fixed right-0 top-0 bottom-0 w-72 bg-white border-l border-slate-200 shadow-2xl z-40 overflow-y-auto p-5 space-y-5" data-testid="filters-panel">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-slate-900">Filters</h3>
            <button onClick={() => setFiltersOpen(false)} className="p-1 hover:bg-slate-100 rounded"><X className="w-5 h-5 text-slate-500" /></button>
          </div>

          {/* Time Frame */}
          <div className="space-y-2">
            <Label className="text-xs font-bold text-slate-600 uppercase tracking-wide">Time Frame</Label>
            <div className="flex flex-wrap gap-1.5">
              {[
                { label: '1M', days: 30 }, { label: '3M', days: 90 }, { label: '6M', days: 180 },
                { label: '1Y', days: 365 }, { label: '2Y', days: 730 }, { label: 'All', days: 3650 }
              ].map(p => {
                const fd = new Date(Date.now() - p.days * 86400000).toISOString().slice(0, 10);
                const active = filters.from_date === fd;
                return (
                  <button key={p.label} onClick={() => setFilters(f => ({ ...f, from_date: fd }))}
                    className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-colors ${active ? 'bg-rose-500 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`} data-testid={`filter-${p.label}`}>
                    {p.label}
                  </button>
                );
              })}
            </div>
            <div className="grid grid-cols-2 gap-2 mt-2">
              <div><label className="text-xs text-slate-500">From</label><Input type="date" className="h-8 text-xs" value={filters.from_date} onChange={e => setFilters(f => ({ ...f, from_date: e.target.value }))} /></div>
              <div><label className="text-xs text-slate-500">To</label><Input type="date" className="h-8 text-xs" value={filters.to_date} onChange={e => setFilters(f => ({ ...f, to_date: e.target.value }))} /></div>
            </div>
          </div>

          {/* Sites */}
          <div className="space-y-2">
            <Label className="text-xs font-bold text-slate-600 uppercase tracking-wide">Sites</Label>
            <button onClick={selectAllSites} className={`w-full text-left px-3 py-2 rounded-lg text-xs font-semibold transition-colors ${filters.site_ids.length === 0 ? 'bg-blue-500 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`} data-testid="filter-all-sites">
              All Sites
            </button>
            <div className="space-y-1 max-h-48 overflow-y-auto">
              {(sites || []).map(s => (
                <label key={s.id} className="flex items-center gap-2 px-3 py-1.5 rounded-lg hover:bg-slate-50 cursor-pointer text-xs">
                  <input type="checkbox" checked={filters.site_ids.includes(s.id)} onChange={() => toggleSite(s.id)} className="rounded border-slate-300 text-blue-500" />
                  <span className="truncate font-medium text-slate-700">{s.name}</span>
                </label>
              ))}
            </div>
          </div>

          {/* Party Types */}
          <div className="space-y-2">
            <Label className="text-xs font-bold text-slate-600 uppercase tracking-wide">Party Types</Label>
            <div className="space-y-1">
              {partyTypeOpts.map(pt => (
                <label key={pt.value} className="flex items-center gap-2 px-3 py-1.5 rounded-lg hover:bg-slate-50 cursor-pointer text-xs">
                  <input type="checkbox" checked={filters.party_types.includes(pt.value)} onChange={() => togglePartyType(pt.value)} className="rounded border-slate-300" />
                  <span className="font-medium text-slate-700">{pt.label}</span>
                </label>
              ))}
            </div>
          </div>

          {/* Checked Status */}
          <div className="space-y-2">
            <Label className="text-xs font-bold text-slate-600 uppercase tracking-wide">Verification</Label>
            <div className="flex flex-wrap gap-1.5">
              {['all', 'checked', 'unchecked'].map(s => (
                <button key={s} onClick={() => setFilters(f => ({ ...f, checked_status: s }))}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold capitalize transition-colors ${filters.checked_status === s ? 'bg-violet-500 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}>
                  {s}
                </button>
              ))}
            </div>
          </div>

          {/* Reset */}
          <Button variant="outline" size="sm" className="w-full" onClick={() => setFilters({ site_ids: [], from_date: new Date(Date.now() - 365 * 86400000).toISOString().slice(0, 10), to_date: new Date().toISOString().slice(0, 10), party_types: [], bill_types: [], checked_status: 'all' })} data-testid="reset-filters-btn">
            Reset to Default (1 Year)
          </Button>
        </div>
      )}
    </div>
  );
};

export default DashboardPage;
