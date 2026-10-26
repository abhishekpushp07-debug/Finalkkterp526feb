/**
 * DashboardCharts — Lazy-loaded chart section for DashboardPage.
 * Separates recharts (403KB) from Phase 1 KPI load.
 * Loaded only when analytics data is available AND user scrolls near charts.
 */
import React from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  PieChart, Pie, Cell, AreaChart, Area
} from 'recharts';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { formatCurrency } from '../services/api';

const CHART_COLORS = ['#e11d48', '#059669', '#0284c7', '#7c3aed', '#d97706', '#0891b2', '#dc2626', '#6366f1', '#84cc16', '#f472b6', '#14b8a6', '#a855f7'];

const DashboardCharts = React.memo(({ analytics, isWidgetVisible }) => {
  if (!analytics) return null;

  return (
    <>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 420px), 1fr))', gap: 16 }}>
        {/* Monthly Trend */}
        {isWidgetVisible('monthly_trend') && analytics.monthly_trend?.length > 0 && (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
            <div style={{ padding: '16px' }} data-testid="chart-monthly">
              <p style={{ fontSize: 11, fontWeight: 800, color: '#0d9488', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 14px' }}>Monthly Trend (12 Months)</p>
              <ResponsiveContainer width="100%" height={260}>
                <AreaChart data={analytics.monthly_trend}>
                  <defs>
                    <linearGradient id="gBills" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#e11d48" stopOpacity={0.25}/><stop offset="95%" stopColor="#e11d48" stopOpacity={0}/></linearGradient>
                    <linearGradient id="gPay" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#059669" stopOpacity={0.25}/><stop offset="95%" stopColor="#059669" stopOpacity={0}/></linearGradient>
                    <linearGradient id="gRec" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#7c3aed" stopOpacity={0.25}/><stop offset="95%" stopColor="#7c3aed" stopOpacity={0}/></linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(13,148,136,0.08)" />
                  <XAxis dataKey="month" tick={{ fontSize: 9, fill: '#94a3b8' }} />
                  <YAxis tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={v => v >= 100000 ? `${(v/100000).toFixed(0)}L` : v >= 1000 ? `${(v/1000).toFixed(0)}K` : v} />
                  <Tooltip contentStyle={{ background: '#0f172a', border: 'none', borderRadius: 12, color: '#fff', fontSize: 11 }} formatter={v => formatCurrency(v)} />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Area type="monotone" dataKey="bills" name="Bills" stroke="#e11d48" fill="url(#gBills)" strokeWidth={2} />
                  <Area type="monotone" dataKey="payments" name="Payments" stroke="#059669" fill="url(#gPay)" strokeWidth={2} />
                  <Area type="monotone" dataKey="receipts" name="Receipts" stroke="#7c3aed" fill="url(#gRec)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </FloatCard>
        )}

        {/* Site Spending */}
        {isWidgetVisible('site_spending') && analytics.site_spending?.length > 0 && (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0284c7" shadow="2,132,199">
            <div style={{ padding: '16px' }} data-testid="chart-sites">
              <p style={{ fontSize: 11, fontWeight: 800, color: '#0284c7', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 14px' }}>Site-wise Spending</p>
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={analytics.site_spending} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(2,132,199,0.08)" />
                  <XAxis type="number" tick={{ fontSize: 9, fill: '#94a3b8' }} tickFormatter={v => v >= 100000 ? `${(v/100000).toFixed(0)}L` : `${(v/1000).toFixed(0)}K`} />
                  <YAxis dataKey="name" type="category" tick={{ fontSize: 9, fill: '#334155', fontWeight: 600 }} width={80} />
                  <Tooltip contentStyle={{ background: '#0f172a', border: 'none', borderRadius: 12, color: '#fff', fontSize: 11 }} formatter={v => formatCurrency(v)} />
                  <Bar dataKey="bills" name="Bills" fill="#e11d48" radius={[0, 6, 6, 0]} />
                  <Bar dataKey="payments" name="Payments" fill="#059669" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </FloatCard>
        )}

        {/* Party Distribution */}
        {isWidgetVisible('party_distribution') && analytics.party_distribution?.length > 0 && (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#7c3aed" shadow="124,58,237">
            <div style={{ padding: '16px' }} data-testid="chart-party">
              <p style={{ fontSize: 11, fontWeight: 800, color: '#7c3aed', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 14px' }}>Bills by Party Type</p>
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie data={analytics.party_distribution} cx="50%" cy="50%" innerRadius={60} outerRadius={100} paddingAngle={4} dataKey="value" label={({ name, percent }) => `${name} ${(percent*100).toFixed(0)}%`} labelLine={{ stroke: '#94a3b8' }}>
                    {analytics.party_distribution.map((_, i) => <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#0f172a', border: 'none', borderRadius: 12, color: '#fff', fontSize: 11 }} formatter={v => formatCurrency(v)} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </FloatCard>
        )}

        {/* Expense Categories */}
        {isWidgetVisible('expense_categories') && analytics.expense_categories?.length > 0 && (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#d97706" shadow="217,119,6">
            <div style={{ padding: '16px' }} data-testid="chart-expense">
              <p style={{ fontSize: 11, fontWeight: 800, color: '#d97706', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 14px' }}>Expense Categories</p>
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie data={analytics.expense_categories} cx="50%" cy="50%" outerRadius={100} paddingAngle={3} dataKey="value" label={({ name, percent }) => percent > 0.05 ? name : ''}>
                    {analytics.expense_categories.map((_, i) => <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#0f172a', border: 'none', borderRadius: 12, color: '#fff', fontSize: 11 }} formatter={v => formatCurrency(v)} />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </FloatCard>
        )}
      </div>

      {/* Top Parties */}
      {isWidgetVisible('top_parties') && analytics.top_parties?.length > 0 && (
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#0d9488" shadow="13,148,136">
          <div style={{ padding: '16px' }} data-testid="top-parties">
            <p style={{ fontSize: 11, fontWeight: 800, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 12px' }}>Top Parties by Billing</p>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 10 }}>
              {analytics.top_parties.map((p, i) => {
                const pal = PALETTE[i % PALETTE.length];
                return (
                  <div key={i} style={{ background: pal.bg, borderRadius: 12, padding: '12px 14px', borderLeft: `3px solid ${pal.accent}` }}>
                    <p style={{ fontSize: 12, fontWeight: 800, color: '#0f172a', margin: '0 0 4px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{p.name}</p>
                    <p style={{ fontSize: 16, fontWeight: 900, color: pal.accent, margin: '0 0 2px', letterSpacing: '-0.02em' }}>{formatCurrency(p.amount)}</p>
                    <p style={{ fontSize: 9, color: '#94a3b8', margin: 0 }}>{p.bills} bills</p>
                  </div>
                );
              })}
            </div>
          </div>
        </FloatCard>
      )}
    </>
  );
});

DashboardCharts.displayName = 'DashboardCharts';
export default DashboardCharts;
