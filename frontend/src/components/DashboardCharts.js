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
import { formatCurrency } from '../services/api';
import { Panel, PanelTitle } from './home/HomeKit';
import { ACCENT, FONT_SANS, HOME_TOKENS } from './home/homeTheme';

const CHART_COLORS = ['#e11d48', '#059669', '#0284c7', '#7c3aed', '#d97706', '#0891b2', '#dc2626', '#6366f1', '#84cc16', '#f472b6', '#14b8a6', '#a855f7'];

const TOP = [ACCENT.teal, ACCENT.royal, ACCENT.violet, ACCENT.amber, ACCENT.ember, ACCENT.emerald];

const DashboardCharts = React.memo(({ analytics, isWidgetVisible, tk = HOME_TOKENS.dark }) => {
  if (!analytics) return null;
  const tip = { background: tk.tooltipBg, border: `1px solid ${tk.tooltipBorder}`, borderRadius: 12, color: '#fff', fontSize: 11, fontFamily: FONT_SANS };
  const tick = { fontSize: 10, fill: tk.axis, fontFamily: FONT_SANS };

  return (
    <div style={{ display: 'grid', gap: 18, minWidth: 0 }}>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 420px), 1fr))', gap: 18 }}>
        {/* Monthly Trend */}
        {isWidgetVisible('monthly_trend') && analytics.monthly_trend?.length > 0 && (
          <Panel tk={tk}>
            <div style={{ padding: '20px' }} data-testid="chart-monthly">
              <PanelTitle tk={tk} color={ACCENT.teal[0]}>Monthly trend · 12 months</PanelTitle>
              <ResponsiveContainer width="100%" height={260}>
                <AreaChart data={analytics.monthly_trend}>
                  <defs>
                    <linearGradient id="gBills" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#e11d48" stopOpacity={0.25}/><stop offset="95%" stopColor="#e11d48" stopOpacity={0}/></linearGradient>
                    <linearGradient id="gPay" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#059669" stopOpacity={0.25}/><stop offset="95%" stopColor="#059669" stopOpacity={0}/></linearGradient>
                    <linearGradient id="gRec" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#7c3aed" stopOpacity={0.25}/><stop offset="95%" stopColor="#7c3aed" stopOpacity={0}/></linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke={tk.grid} vertical={false} />
                  <XAxis dataKey="month" tick={tick} axisLine={{ stroke: tk.grid }} tickLine={false} />
                  <YAxis tick={tick} axisLine={{ stroke: tk.grid }} tickLine={false} tickFormatter={v => v >= 100000 ? `${(v/100000).toFixed(0)}L` : v >= 1000 ? `${(v/1000).toFixed(0)}K` : v} />
                  <Tooltip contentStyle={tip} cursor={{ fill: tk.inset }} formatter={v => formatCurrency(v)} />
                  <Legend wrapperStyle={{ fontSize: 11, fontFamily: FONT_SANS, color: tk.muted }} />
                  <Area type="monotone" dataKey="bills" name="Bills" stroke="#e11d48" fill="url(#gBills)" strokeWidth={2} />
                  <Area type="monotone" dataKey="payments" name="Payments" stroke="#059669" fill="url(#gPay)" strokeWidth={2} />
                  <Area type="monotone" dataKey="receipts" name="Receipts" stroke="#7c3aed" fill="url(#gRec)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </Panel>
        )}

        {/* Site Spending */}
        {isWidgetVisible('site_spending') && analytics.site_spending?.length > 0 && (
          <Panel tk={tk}>
            <div style={{ padding: '20px' }} data-testid="chart-sites">
              <PanelTitle tk={tk} color={ACCENT.royal[0]}>Site-wise spending</PanelTitle>
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={analytics.site_spending} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke={tk.grid} horizontal={false} />
                  <XAxis type="number" tick={tick} axisLine={{ stroke: tk.grid }} tickLine={false} tickFormatter={v => v >= 100000 ? `${(v/100000).toFixed(0)}L` : `${(v/1000).toFixed(0)}K`} />
                  <YAxis dataKey="name" type="category" tick={{ ...tick, fill: tk.textSoft, fontWeight: 600 }} axisLine={false} tickLine={false} width={80} />
                  <Tooltip contentStyle={tip} cursor={{ fill: tk.inset }} formatter={v => formatCurrency(v)} />
                  <Bar dataKey="bills" name="Bills" fill="#e11d48" radius={[0, 6, 6, 0]} />
                  <Bar dataKey="payments" name="Payments" fill="#059669" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Panel>
        )}

        {/* Party Distribution */}
        {isWidgetVisible('party_distribution') && analytics.party_distribution?.length > 0 && (
          <Panel tk={tk}>
            <div style={{ padding: '20px' }} data-testid="chart-party">
              <PanelTitle tk={tk} color={ACCENT.violet[0]}>Bills by party type</PanelTitle>
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie data={analytics.party_distribution} cx="50%" cy="50%" innerRadius={60} outerRadius={100} paddingAngle={4} dataKey="value" label={({ name, percent }) => `${name} ${(percent*100).toFixed(0)}%`} labelLine={{ stroke: tk.faint }} stroke={tk.surface}>
                    {analytics.party_distribution.map((_, i) => <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={tip} cursor={{ fill: tk.inset }} formatter={v => formatCurrency(v)} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </Panel>
        )}

        {/* Expense Categories */}
        {isWidgetVisible('expense_categories') && analytics.expense_categories?.length > 0 && (
          <Panel tk={tk}>
            <div style={{ padding: '20px' }} data-testid="chart-expense">
              <PanelTitle tk={tk} color={ACCENT.amber[0]}>Expense categories</PanelTitle>
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie data={analytics.expense_categories} cx="50%" cy="50%" outerRadius={100} paddingAngle={3} stroke={tk.surface} dataKey="value" label={({ name, percent }) => percent > 0.05 ? name : ''}>
                    {analytics.expense_categories.map((_, i) => <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={tip} cursor={{ fill: tk.inset }} formatter={v => formatCurrency(v)} />
                  <Legend wrapperStyle={{ fontSize: 11, fontFamily: FONT_SANS, color: tk.muted }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </Panel>
        )}
      </div>

      {/* Top Parties */}
      {isWidgetVisible('top_parties') && analytics.top_parties?.length > 0 && (
        <Panel tk={tk}>
          <div style={{ padding: '20px' }} data-testid="top-parties">
            <PanelTitle tk={tk} color={ACCENT.teal[0]}>Top parties by billing</PanelTitle>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 10 }}>
              {analytics.top_parties.map((p, i) => {
                const [hex, rgb] = TOP[i % TOP.length];
                return (
                  <div key={i} data-testid={`top-party-${i}`} style={{ background: `linear-gradient(140deg, rgba(${rgb},0.14), rgba(${rgb},0) 60%), ${tk.inset}`, borderRadius: 16, padding: '14px 16px', border: `1px solid ${tk.border}`, fontFamily: FONT_SANS, minWidth: 0 }}>
                    <p style={{ fontSize: 12, fontWeight: 700, color: tk.textSoft, margin: '0 0 6px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{p.name}</p>
                    <p style={{ fontSize: 18, fontWeight: 800, color: tk.text, margin: '0 0 2px', letterSpacing: '-0.02em', fontVariantNumeric: 'tabular-nums' }}>{formatCurrency(p.amount)}</p>
                    <p style={{ fontSize: 10, color: hex, margin: 0, fontWeight: 700, letterSpacing: '0.12em', textTransform: 'uppercase' }}>{p.bills} bills</p>
                  </div>
                );
              })}
            </div>
          </div>
        </Panel>
      )}
    </div>
  );
});

DashboardCharts.displayName = 'DashboardCharts';
export default DashboardCharts;
