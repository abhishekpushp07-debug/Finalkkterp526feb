import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import {
  FileText, Receipt, CreditCard, Wallet, AlertCircle, TrendingUp, ArrowRight,
  Plus, CheckCircle, Clock, BarChart3, Filter, X, ChevronRight, Package, Settings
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

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const BOLD_COLORS = ['#f43f5e', '#3b82f6', '#10b981', '#f59e0b', '#8b5cf6', '#06b6d4', '#ec4899', '#ef4444'];

// ═══ COMPANY REPORT CARD (expands inline on dashboard) ═══
const CompanyReportCard = () => {
  const [expanded, setExpanded] = useState(false);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showAllKpis, setShowAllKpis] = useState(false);

  const load = () => {
    if (data) { setExpanded(!expanded); return; }
    setLoading(true); setExpanded(true);
    api.get('/api/simple-reports/company/detailed-analysis').then(r => setData(r.data)).catch(() => {}).finally(() => setLoading(false));
  };

  return (
    <>
      <div onClick={load} className="cursor-pointer rounded-2xl bg-gradient-to-br from-teal-500 to-cyan-700 p-5 text-white hover:scale-[1.02] transition-transform shadow-lg shadow-teal-500/20" data-testid="kpi-company-report">
        <BarChart3 className="w-7 h-7 mb-2 opacity-80" />
        <p className="text-3xl font-black">40</p>
        <p className="text-teal-100 text-sm mt-1">Company Report</p>
        <span className="mt-2 inline-block text-xs bg-white/20 rounded-full px-2 py-0.5">{expanded ? 'Click to collapse' : '40-Point Analysis'}</span>
      </div>
      {expanded && (
        <div className="col-span-2 lg:col-span-6 space-y-4 mt-1" data-testid="company-report-expanded">
          {loading ? <div className="bg-white rounded-2xl border p-8 text-center"><div className="w-6 h-6 border-2 border-teal-500 border-t-transparent rounded-full animate-spin mx-auto" /></div> : data ? (
            <>
              <div className="flex items-center justify-between px-1">
                <h2 className="text-lg font-bold text-slate-900">Company Report — 40-Point Analysis + Site Summary</h2>
                <span className="text-xs text-slate-400">{data.period?.from} → {data.period?.to}</span>
              </div>
              {/* Part A: KPIs */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                {(showAllKpis ? data.kpis : data.kpis?.slice(0, 8))?.map(k => (
                  <div key={k.no} className="bg-white rounded-xl border border-slate-200 p-3 hover:shadow-sm">
                    <div className="flex items-center gap-1.5 mb-1"><span className="text-[10px] font-bold text-slate-300">#{k.no}</span><p className="text-[10px] text-slate-500 truncate">{k.label}</p></div>
                    <p className={`text-sm font-bold ${k.type==='currency'&&k.value<0?'text-red-600':k.color==='green'?'text-emerald-600':k.color==='red'?'text-red-600':'text-slate-900'}`}>
                      {k.type==='currency'?formatCurrency(k.value):k.type==='percent'?`${k.value}%`:String(k.value)}
                    </p>
                  </div>
                ))}
              </div>
              {data.kpis?.length > 8 && <button onClick={() => setShowAllKpis(!showAllKpis)} className="w-full text-center py-2 text-sm font-medium text-teal-700 bg-teal-50 hover:bg-teal-100 rounded-lg">{showAllKpis ? 'Show Less' : `View All ${data.kpis.length} KPIs`}</button>}
              {/* Part B: Site Summary */}
              {data.site_table?.length > 0 && (
                <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
                  <div className="px-4 py-2.5 bg-slate-50 border-b"><h3 className="text-sm font-bold text-slate-700">Site Summary</h3></div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs">
                      <thead><tr className="bg-slate-800 text-white">
                        <th className="p-2 text-left">#</th><th className="p-2 text-left">Site</th><th className="p-2 text-right">Bills</th><th className="p-2 text-right">Payments</th><th className="p-2 text-right">Other Cost</th><th className="p-2 text-right">Transfer Net</th><th className="p-2 text-right font-bold">Total Cost</th><th className="p-2 text-right">Gross Recv</th><th className="p-2 text-right">Income Src</th><th className="p-2 text-right">Cheque</th><th className="p-2 text-right">Retention</th><th className="p-2 text-center">Status</th>
                      </tr></thead>
                      <tbody>
                        {data.site_table.map((s,i) => {
                          const tn=s.transfer_net_effect||0; const tc=(s.non_supplier_cost||0)+(s.other_cost||0);
                          const tnG=tn>0; const tnR=tn<0;
                          const inc=(s.cheque_received||0)+(s.income_from_source||0)+(tnG?tn:0);
                          const exp=tc+(tnR?Math.abs(tn):0);
                          const st=inc-exp;
                          return(
                          <tr key={s.site_id} className={`border-b ${i%2===0?'bg-white':'bg-slate-50/50'}`}>
                            <td className="p-2 text-slate-400">{s.sl_no}</td>
                            <td className="p-2 font-medium">{s.site_name}</td>
                            <td className="p-2 text-right font-mono">{formatCurrency(s.total_bill_value)}</td>
                            <td className="p-2 text-right font-mono">{formatCurrency(s.non_supplier_cost)}</td>
                            <td className="p-2 text-right font-mono text-orange-700">{formatCurrency(s.other_cost)}</td>
                            <td className={`p-2 text-right font-mono font-semibold ${tnG?'text-emerald-600':tnR?'text-red-600':''}`}>{formatCurrency(tn)}</td>
                            <td className="p-2 text-right font-mono font-bold">{formatCurrency(tc)}</td>
                            <td className="p-2 text-right font-mono">{formatCurrency(s.gross_received)}</td>
                            <td className="p-2 text-right font-mono text-emerald-700">{formatCurrency(s.income_from_source)}</td>
                            <td className="p-2 text-right font-mono">{formatCurrency(s.cheque_received)}</td>
                            <td className="p-2 text-right font-mono">{formatCurrency(s.retention_money||0)}</td>
                            <td className="p-2 text-center"><span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${st>=0?'bg-emerald-100 text-emerald-700':'bg-red-100 text-red-700'}`}>{formatCurrency(st)}</span></td>
                          </tr>);
                        })}
                      </tbody>
                    </table>
                  </div>
                  <div className="px-4 py-3 bg-slate-50 border-t text-[10px] text-slate-500 space-y-1">
                    <p className="font-semibold text-slate-600">Status Formula:</p>
                    <p>If Transfer Net GREEN: Status = (Cheque + Income from Source + Transfer Net) - Total Cost</p>
                    <p>If Transfer Net RED: Status = (Cheque + Income from Source) - (Total Cost + |Transfer Net|)</p>
                    <p>Total Cost = Payment to Parties + Other Cost</p>
                  </div>
                </div>
              )}
            </>
          ) : null}
        </div>
      )}
    </>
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
    return <div className="flex items-center justify-center h-96"><div className="animate-spin w-10 h-10 border-4 border-rose-500 border-t-transparent rounded-full" /></div>;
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

        {/* KPI Cards */}
        {isWidgetVisible('kpi_cards') && (
        <div className="grid grid-cols-2 lg:grid-cols-6 gap-4" data-testid="kpi-cards">
          <div onClick={() => navigate('/challans')} className="cursor-pointer rounded-2xl bg-gradient-to-br from-blue-500 to-blue-700 p-5 text-white hover:scale-[1.02] transition-transform shadow-lg shadow-blue-500/20" data-testid="kpi-challans">
            <FileText className="w-7 h-7 mb-2 opacity-80" />
            <p className="text-3xl font-black">{stats?.challans?.total || 0}</p>
            <p className="text-blue-100 text-sm mt-1">Challans</p>
            {(stats?.challans?.unchecked || 0) > 0 && <span className="mt-2 inline-block text-xs bg-white/20 rounded-full px-2 py-0.5">{stats.challans.unchecked} unchecked</span>}
          </div>
          <div onClick={() => navigate('/bills')} className="cursor-pointer rounded-2xl bg-gradient-to-br from-rose-500 to-rose-700 p-5 text-white hover:scale-[1.02] transition-transform shadow-lg shadow-rose-500/20" data-testid="kpi-bills">
            <Receipt className="w-7 h-7 mb-2 opacity-80" />
            <p className="text-3xl font-black">{formatCurrency(stats?.bills?.total_amount || 0)}</p>
            <p className="text-rose-100 text-sm mt-1">Bills ({stats?.bills?.total || 0})</p>
            {(stats?.bills?.unchecked || 0) > 0 && <span className="mt-2 inline-block text-xs bg-white/20 rounded-full px-2 py-0.5">{stats.bills.unchecked} unchecked</span>}
          </div>
          <div onClick={() => navigate('/payments')} className="cursor-pointer rounded-2xl bg-gradient-to-br from-emerald-500 to-emerald-700 p-5 text-white hover:scale-[1.02] transition-transform shadow-lg shadow-emerald-500/20" data-testid="kpi-payments">
            <CreditCard className="w-7 h-7 mb-2 opacity-80" />
            <p className="text-3xl font-black">{formatCurrency(stats?.payments?.total_amount || 0)}</p>
            <p className="text-emerald-100 text-sm mt-1">Payments ({stats?.payments?.total || 0})</p>
          </div>
          <div onClick={() => navigate('/expenses')} className="cursor-pointer rounded-2xl bg-gradient-to-br from-amber-500 to-amber-700 p-5 text-white hover:scale-[1.02] transition-transform shadow-lg shadow-amber-500/20" data-testid="kpi-expenses">
            <Wallet className="w-7 h-7 mb-2 opacity-80" />
            <p className="text-3xl font-black">{formatCurrency(stats?.expenses?.total_amount || 0)}</p>
            <p className="text-amber-100 text-sm mt-1">Expenses ({stats?.expenses?.total || 0})</p>
          </div>
          <div onClick={() => navigate('/receipts')} className="cursor-pointer rounded-2xl bg-gradient-to-br from-violet-500 to-violet-700 p-5 text-white hover:scale-[1.02] transition-transform shadow-lg shadow-violet-500/20" data-testid="kpi-receipts">
            <TrendingUp className="w-7 h-7 mb-2 opacity-80" />
            <p className="text-3xl font-black">{formatCurrency(stats?.receipts?.total_amount || 0)}</p>
            <p className="text-violet-100 text-sm mt-1">Govt Receipts</p>
          </div>
          <div onClick={() => navigate('/company-report')} className="cursor-pointer rounded-2xl bg-gradient-to-br from-teal-500 to-cyan-700 p-5 text-white hover:scale-[1.02] transition-transform shadow-lg shadow-teal-500/20" data-testid="kpi-company-report">
            <BarChart3 className="w-7 h-7 mb-2 opacity-80" />
            <p className="text-3xl font-black">40</p>
            <p className="text-teal-100 text-sm mt-1">Company Report</p>
            <span className="mt-2 inline-block text-xs bg-white/20 rounded-full px-2 py-0.5">40-Point Analysis</span>
          </div>
        </div>
        )}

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
