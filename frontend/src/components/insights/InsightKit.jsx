import { BACKEND_URL } from '../../services/backendUrl';
import React from 'react';
import axios from '../../services/managedAxios';
import { useAuth } from '../../context/AuthContext';
import { useSite } from '../../context/SiteContext';
import { STATUS } from '../reports/reportFormat';

// Only sites this user may read, so a site-scoped user is never offered a site that would be refused.
export const useScopedSites = () => {
  const { sites } = useSite();
  const { canAccessSite } = useAuth();
  return (sites || []).filter(s => canAccessSite(s.id));
};

export const insightApi = axios.create({ baseURL: BACKEND_URL });
insightApi.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

export const today = () => new Date().toISOString().slice(0, 10);
export const daysAgo = n => new Date(Date.now() - n * 86400000).toISOString().slice(0, 10);
export const fyStart = () => { const d = new Date(); const y = d.getMonth() >= 3 ? d.getFullYear() : d.getFullYear() - 1; return `${y}-04-01`; };

export const InsightStyles = () => <style>{`
  @keyframes insightRise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
  .insight-rise { animation: insightRise .55s cubic-bezier(.2,.7,.2,1) both; }
  .insight-stats { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
  @media (min-width: 1024px) { .insight-stats { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
  @media (prefers-reduced-motion: reduce) { .insight-rise { animation: none; } }
`}</style>;

export const Stat = ({ label, value, hint, tone = '#0f172a', testId, delay = 0 }) => (
  <div data-testid={testId} className="insight-rise min-w-0 rounded-2xl border border-slate-200 bg-white px-4 py-3.5 shadow-sm" style={{ animationDelay: `${delay}ms` }}>
    <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-500">{label}</p>
    <p className="mt-1 text-lg sm:text-xl font-extrabold tabular-nums tracking-tight [overflow-wrap:anywhere]" style={{ color: tone }} data-testid={testId && `${testId}-value`}>{value}</p>
    {hint && <p className="mt-0.5 text-xs text-slate-500">{hint}</p>}
  </div>
);

// Own class: global mobile.css collapses .grid-cols-2 to one column below 640px.
export const StatGrid = ({ children }) => <div className="insight-stats">{children}</div>;

export const StatusPill = ({ status, testId }) => {
  const s = STATUS[status];
  return <span data-testid={testId} className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-0.5 text-[11px] font-bold" style={{ color: s.color, background: s.bg }}>
    <span className="h-1.5 w-1.5 rounded-full" style={{ background: s.color }} />{s.label}</span>;
};

export const Chip = ({ active, children, count, ...rest }) => <button type="button" aria-pressed={!!active} {...rest}
  className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-3.5 py-1.5 text-xs font-semibold transition-colors ${active ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:text-slate-900'}`}>
  {children}{count != null && <span className={`rounded-full px-1.5 text-[10px] ${active ? 'bg-white/20' : 'bg-slate-100'}`}>{count}</span>}
</button>;

export const Toolbar = ({ children }) => <div className="flex flex-wrap items-end gap-3 rounded-2xl border border-slate-200 bg-white/80 p-3 shadow-sm backdrop-blur">{children}</div>;

export const FieldLabel = ({ children }) => <span className="mb-1 block text-[10px] font-bold uppercase tracking-[0.14em] text-slate-400">{children}</span>;

export const ErrorState = ({ onRetry, testId }) => <div data-testid={testId} className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-center">
  <p className="text-sm font-semibold text-rose-800">This insight could not be loaded.</p>
  <button type="button" onClick={onRetry} data-testid={`${testId}-retry`} className="mt-3 rounded-full bg-rose-700 px-4 py-2 text-xs font-bold text-white transition-colors hover:bg-rose-800">Try again</button>
</div>;

// Excel/PDF of exactly the rows on screen, with human column names (no internal ids).
export const exportRows = async (name, rows, format = 'excel') => {
  const res = await insightApi.post('/api/export/report', { report_name: name, data: { report_name: name, data: rows }, format }, { responseType: 'blob' });
  const url = URL.createObjectURL(res.data);
  const a = document.createElement('a');
  a.href = url; a.download = `${name.replace(/[^a-zA-Z0-9_-]+/g, '_')}_${today()}.${format === 'excel' ? 'xlsx' : 'pdf'}`;
  a.click(); URL.revokeObjectURL(url);
};
