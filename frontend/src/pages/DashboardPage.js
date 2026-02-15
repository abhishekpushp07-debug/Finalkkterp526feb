import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { dashboardAPI, formatCurrency } from '../services/api';
import { 
  FileText, Receipt, CreditCard, Wallet, AlertCircle, 
  TrendingUp, ArrowRight, Plus, CheckCircle, Clock, BarChart3
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  PieChart, Pie, Cell, LineChart, Line, Area, AreaChart
} from 'recharts';

const CHART_COLORS = ['#0ea5e9', '#ec4899', '#10b981', '#f59e0b', '#8b5cf6', '#ef4444', '#06b6d4', '#f97316'];

const DashboardPage = () => {
  const navigate = useNavigate();
  const { user, hasPermission } = useAuth();
  const { selectedSite, sites } = useSite();
  const [stats, setStats] = useState(null);
  const [activities, setActivities] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => { loadDashboard(); }, []);

  const loadDashboard = async () => {
    try {
      const [statsRes, activityRes, analyticsRes] = await Promise.all([
        dashboardAPI.getStats(),
        dashboardAPI.getRecentActivity(10),
        dashboardAPI.getAnalytics()
      ]);
      setStats(statsRes.data);
      setActivities(activityRes.data.activities || []);
      setAnalytics(analyticsRes.data);
    } catch (error) {
      console.error('Failed to load dashboard:', error);
      toast.error('Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  const StatCard = ({ title, value, subValue, icon: Icon, color, onClick }) => (
    <div onClick={onClick} className={`glass-card p-6 cursor-pointer hover:-translate-y-1 transition-all duration-300`} data-testid={`stat-${title.toLowerCase().replace(/\s/g, '-')}`}>
      <div className="flex items-start justify-between mb-4">
        <div className={`w-12 h-12 rounded-xl ${color} flex items-center justify-center`}>
          <Icon className="w-6 h-6 text-white" />
        </div>
        {subValue !== undefined && subValue > 0 && (
          <span className="unchecked-badge flex items-center gap-1">
            <AlertCircle className="w-3 h-3" />{subValue} unchecked
          </span>
        )}
      </div>
      <h3 className="text-3xl font-bold text-slate-800">{value}</h3>
      <p className="text-slate-500 mt-1">{title}</p>
    </div>
  );

  const QuickAction = ({ title, icon: Icon, color, onClick }) => (
    <button onClick={onClick} className={`flex items-center gap-3 p-4 rounded-xl border border-slate-200 hover:border-transparent hover:shadow-lg transition-all duration-300 ${color}`} data-testid={`quick-action-${title.toLowerCase().replace(/\s/g, '-')}`}>
      <Icon className="w-5 h-5" /><span className="font-medium">{title}</span><ArrowRight className="w-4 h-4 ml-auto" />
    </button>
  );

  const getActivityIcon = (type) => {
    switch (type) { case 'challan': return FileText; case 'bill': return Receipt; case 'payment': return CreditCard; default: return Clock; }
  };

  const CustomTooltip = ({ active, payload, label }) => {
    if (!active || !payload?.length) return null;
    return (
      <div className="bg-white/95 backdrop-blur-sm border border-slate-200 rounded-xl p-3 shadow-lg">
        <p className="font-medium text-slate-800 mb-1">{label}</p>
        {payload.map((entry, i) => (
          <p key={i} className="text-sm" style={{ color: entry.color }}>
            {entry.name}: {formatCurrency(entry.value)}
          </p>
        ))}
      </div>
    );
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  return (
    <div className="space-y-8 animate-slide-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-slate-800">Welcome, {user?.name}!</h1>
          <p className="text-slate-500 mt-1">{selectedSite ? `Currently viewing: ${selectedSite.name}` : 'Select a site to get started'}</p>
        </div>
        {!selectedSite && sites.length > 0 && (
          <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-4 flex items-center gap-3">
            <AlertCircle className="w-5 h-5 text-yellow-600 flex-shrink-0" />
            <p className="text-sm text-yellow-800">Please select a site from the sidebar to create entries</p>
          </div>
        )}
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard title="Challans" value={stats?.challans?.total || 0} subValue={stats?.challans?.unchecked || 0} icon={FileText} color="bg-gradient-to-br from-sky-400 to-sky-600" onClick={() => navigate('/challans')} />
        <StatCard title="Bills" value={formatCurrency(stats?.bills?.total_amount || 0)} subValue={stats?.bills?.unchecked || 0} icon={Receipt} color="bg-gradient-to-br from-pink-400 to-pink-600" onClick={() => navigate('/bills')} />
        <StatCard title="Payments" value={formatCurrency(stats?.payments?.total_amount || 0)} subValue={stats?.payments?.unchecked || 0} icon={CreditCard} color="bg-gradient-to-br from-emerald-400 to-emerald-600" onClick={() => navigate('/payments')} />
        <StatCard title="Receipts" value={formatCurrency(stats?.receipts?.total_amount || 0)} icon={TrendingUp} color="bg-gradient-to-br from-yellow-400 to-yellow-500" onClick={() => navigate('/receipts')} />
      </div>

      {/* Alert Bar */}
      {(stats?.total_unchecked > 0 || stats?.pending_users > 0) && (
        <div className="glass-card p-4 border-l-4 border-red-500 bg-red-50/50">
          <div className="flex flex-wrap items-center gap-4">
            <AlertCircle className="w-6 h-6 text-red-500" />
            <div className="flex-1">
              <p className="font-medium text-slate-800">Attention Required</p>
              <p className="text-sm text-slate-600">
                {stats?.total_unchecked > 0 && `${stats.total_unchecked} unchecked entries pending verification. `}
                {stats?.pending_users > 0 && `${stats.pending_users} users awaiting approval.`}
              </p>
            </div>
            <div className="flex gap-2">
              {stats?.total_unchecked > 0 && hasPermission('checking_view') && (
                <Button onClick={() => navigate('/checking')} variant="outline" className="text-red-600 border-red-200 hover:bg-red-50" data-testid="view-unchecked-btn">View Unchecked</Button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Analytics Charts */}
      {analytics && (
        <>
          <div className="flex items-center gap-3">
            <BarChart3 className="w-6 h-6 text-sky-600" />
            <h2 className="text-xl font-bold text-slate-800">Analytics Overview</h2>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Monthly Trend - Area Chart */}
            {analytics.monthly_trend?.length > 0 && (
              <div className="glass-card p-6" data-testid="chart-monthly-trend">
                <h3 className="text-base font-semibold text-slate-700 mb-4">Monthly Bills vs Payments</h3>
                <ResponsiveContainer width="100%" height={280}>
                  <AreaChart data={analytics.monthly_trend}>
                    <defs>
                      <linearGradient id="billGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#ec4899" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="#ec4899" stopOpacity={0}/>
                      </linearGradient>
                      <linearGradient id="payGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#10b981" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="#10b981" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="month" tick={{ fontSize: 12, fill: '#64748b' }} />
                    <YAxis tick={{ fontSize: 12, fill: '#64748b' }} tickFormatter={(v) => `₹${(v/100000).toFixed(0)}L`} />
                    <Tooltip content={<CustomTooltip />} />
                    <Legend />
                    <Area type="monotone" dataKey="bills" name="Bills" stroke="#ec4899" fill="url(#billGrad)" strokeWidth={2} />
                    <Area type="monotone" dataKey="payments" name="Payments" stroke="#10b981" fill="url(#payGrad)" strokeWidth={2} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}

            {/* Site-wise Spending - Bar Chart */}
            {analytics.site_spending?.length > 0 && (
              <div className="glass-card p-6" data-testid="chart-site-spending">
                <h3 className="text-base font-semibold text-slate-700 mb-4">Site-wise Spending</h3>
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={analytics.site_spending} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" tick={{ fontSize: 11, fill: '#64748b' }} tickFormatter={(v) => `₹${(v/100000).toFixed(0)}L`} />
                    <YAxis dataKey="name" type="category" tick={{ fontSize: 11, fill: '#64748b' }} width={100} />
                    <Tooltip content={<CustomTooltip />} />
                    <Legend />
                    <Bar dataKey="bills" name="Bills" fill="#ec4899" radius={[0, 4, 4, 0]} />
                    <Bar dataKey="payments" name="Payments" fill="#10b981" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}

            {/* Party Distribution - Pie Chart */}
            {analytics.party_distribution?.length > 0 && (
              <div className="glass-card p-6" data-testid="chart-party-dist">
                <h3 className="text-base font-semibold text-slate-700 mb-4">Bills by Party Type</h3>
                <ResponsiveContainer width="100%" height={280}>
                  <PieChart>
                    <Pie data={analytics.party_distribution} cx="50%" cy="50%" innerRadius={60} outerRadius={100} paddingAngle={4} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}>
                      {analytics.party_distribution.map((_, i) => (
                        <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(value) => formatCurrency(value)} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            )}

            {/* Expense Categories - Pie Chart */}
            {analytics.expense_categories?.length > 0 && (
              <div className="glass-card p-6" data-testid="chart-expense-cats">
                <h3 className="text-base font-semibold text-slate-700 mb-4">Expense Categories</h3>
                <ResponsiveContainer width="100%" height={280}>
                  <PieChart>
                    <Pie data={analytics.expense_categories} cx="50%" cy="50%" outerRadius={100} paddingAngle={2} dataKey="value" label={({ name, percent }) => percent > 0.05 ? `${name} ${(percent * 100).toFixed(0)}%` : ''}>
                      {analytics.expense_categories.map((_, i) => (
                        <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(value) => formatCurrency(value)} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        </>
      )}

      {/* Quick Actions & Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="glass-card p-6">
          <h2 className="text-lg font-bold text-slate-800 mb-4">Quick Actions</h2>
          <div className="space-y-3">
            {hasPermission('challan_create') && selectedSite && (
              <QuickAction title="New Challan" icon={Plus} color="hover:bg-sky-50 hover:text-sky-700" onClick={() => navigate('/challans/new')} />
            )}
            {hasPermission('bill_create') && (
              <QuickAction title="New Bill" icon={Receipt} color="hover:bg-pink-50 hover:text-pink-700" onClick={() => navigate('/bills/new')} />
            )}
            {hasPermission('payment_create') && (
              <QuickAction title="New Payment" icon={CreditCard} color="hover:bg-emerald-50 hover:text-emerald-700" onClick={() => navigate('/payments/new')} />
            )}
            {hasPermission('expense_create') && (
              <QuickAction title="New Expense" icon={Wallet} color="hover:bg-yellow-50 hover:text-yellow-700" onClick={() => navigate('/expenses/new')} />
            )}
            {hasPermission('checking_view') && (
              <QuickAction title="Checking Dashboard" icon={CheckCircle} color="hover:bg-teal-50 hover:text-teal-700" onClick={() => navigate('/checking')} />
            )}
          </div>
        </div>

        <div className="lg:col-span-2 glass-card p-6">
          <h2 className="text-lg font-bold text-slate-800 mb-4">Recent Activity</h2>
          {activities.length === 0 ? (
            <div className="text-center py-8 text-slate-500">
              <Clock className="w-12 h-12 mx-auto mb-3 text-slate-300" /><p>No recent activity</p>
            </div>
          ) : (
            <div className="space-y-3">
              {activities.map((activity, index) => {
                const Icon = getActivityIcon(activity.type);
                return (
                  <div key={index} className="flex items-center gap-4 p-3 rounded-xl hover:bg-slate-50 transition-colors">
                    <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                      activity.type === 'challan' ? 'bg-sky-100 text-sky-600' : activity.type === 'bill' ? 'bg-pink-100 text-pink-600' : 'bg-emerald-100 text-emerald-600'
                    }`}><Icon className="w-5 h-5" /></div>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-slate-800 truncate">{activity.title}</p>
                      <p className="text-sm text-slate-500">{activity.amount ? formatCurrency(activity.amount) : activity.status}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;
