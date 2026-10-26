import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, Download, Filter, Landmark, Percent, Package } from 'lucide-react';
import api from '../services/managedAxios';
import { useAuth } from '../context/AuthContext';
import { ServerSelect } from '../components/ServerSelect';
import { Input } from '../components/ui/input';
import { Button } from '../components/ui/button';

const config = {
  'loan-interest': { title: 'Earned loan interest', icon: Percent, key: 'loan_id', label: 'Loan', response: 'loans', labelKey: 'loan_name', permission: 'loan_interest' },
  'bank-book': { title: 'Company bank book', icon: Landmark, key: 'bank_account_id', label: 'Bank account', response: 'banks', labelKey: 'bank_name', permission: 'bank_book' },
  'site-cost': { title: 'Purchase & fuel allocation', icon: Package, key: 'site_id', label: 'Site', response: 'sites', labelKey: 'name', permission: 'site_cost' },
};
const money = value => Number(value || 0).toLocaleString('en-IN', { style: 'currency', currency: 'INR' });
const labels = { opening_principal: 'Opening principal', closing_principal: 'Closing principal', period_interest_cost: 'Earned interest cost', period_interest_cash: 'Net interest cash paid', closing_prepaid: 'Prepaid credit', closing_accrued_unpaid: 'Accrued unpaid', opening_balance: 'Opening bank', total_credit: 'Cash credits', total_debit: 'Cash debits', closing_balance: 'Closing bank', purchase_cost: 'External bill purchase cost', closing_stock_value: 'Closing stock value', fuel_allocation: 'Fuel allocation · already included', fuel_net_litres: 'Net fuel litres' };

export default function SourceReportsPage({ kind }) {
  const c = config[kind]; const Icon = c.icon; const { hasPermission } = useAuth();
  const [filters, setFilters] = useState({ from_date: `${new Date().getFullYear()}-01-01`, to_date: new Date().toISOString().slice(0, 10), [c.key]: '' });
  const [applied, setApplied] = useState(null); const [data, setData] = useState(null); const [error, setError] = useState('');
  const [busy, setBusy] = useState(false); const [stack, setStack] = useState([null]); const sequence = useRef(0);
  useEffect(() => { setData(null); setApplied(null); setFilters({ from_date: `${new Date().getFullYear()}-01-01`, to_date: new Date().toISOString().slice(0, 10), [c.key]: '' }); setStack([null]); }, [kind, c.key]);
  const load = async (params = filters, cursors = [null]) => {
    if (kind !== 'loan-interest' && !params[c.key]) { setError(`Select ${c.label.toLowerCase()}`); return; }
    const seq = ++sequence.current; setBusy(true); setError('');
    try { const query = Object.fromEntries(Object.entries({ ...params, after: cursors[cursors.length - 1] }).filter(([,v]) => v)); const r = await api.get(`/api/source-reports/${kind}`, { params: query }); if (seq === sequence.current) { setData(r.data); setApplied(query); setStack(cursors); } }
    catch (e) { if (seq === sequence.current) { setData(null); setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Report could not be calculated'); } } finally { if (seq === sequence.current) setBusy(false); }
  };
  const download = async () => { try { const r = await api.get(`/api/source-reports/${kind}/export`, { params: applied, responseType: 'blob' }); const url = URL.createObjectURL(r.data); const a = document.createElement('a'); a.href = url; const filename = r.headers['content-disposition']?.match(/filename="([a-zA-Z0-9._-]+)"/)?.[1]; a.download = filename || `${kind}${kind === 'loan-interest' ? '-current-page' : ''}.csv`; a.click(); URL.revokeObjectURL(url); } catch { setError('Export could not be completed'); } };
  const stats = kind === 'loan-interest' ? data?.page_totals : kind === 'bank-book' ? data?.banks?.[0] : data;
  const metricKeys = kind === 'loan-interest' ? ['period_interest_cost','period_interest_cash','closing_principal','closing_prepaid','closing_accrued_unpaid'] : kind === 'bank-book' ? ['opening_balance','total_credit','total_debit','closing_balance'] : ['purchase_cost','closing_stock_value','fuel_allocation','fuel_net_litres'];
  return <div className="space-y-6 max-w-6xl mx-auto min-w-0" data-testid={`source-report-${kind}`}>
    <header className="flex flex-wrap justify-between gap-3 items-center"><div className="flex gap-3 items-center"><Link to="/reports" data-testid="source-report-back" aria-label="Back to reports"><ArrowLeft size={20} /></Link><h1 className="text-xl sm:text-2xl font-bold flex gap-2 items-center"><Icon size={22} />{c.title}</h1></div>{data && hasPermission(`reports.${c.permission}.export`) && <Button variant="outline" data-testid="source-report-export" onClick={download}><Download size={14} className="mr-1" />{kind === 'loan-interest' ? 'CSV · current page' : 'CSV'}</Button>}</header>
    <form className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 items-end" onSubmit={e => { e.preventDefault(); load(); }}><label className="text-sm">{c.label}<ServerSelect endpoint={`/api/source-reports/${kind}/options`} responseKey={c.response} labelKey={c.labelKey} testId="source-report-selection" value={filters[c.key] || ''} onValueChange={v => setFilters(p => ({ ...p, [c.key]: v }))} placeholder={kind === 'loan-interest' ? 'All dated-source loans' : `Select ${c.label.toLowerCase()}`} /></label><label className="text-sm">From<Input required type="date" data-testid="source-report-from" value={filters.from_date} onChange={e => setFilters(p => ({ ...p, from_date: e.target.value }))} /></label><label className="text-sm">To<Input required type="date" data-testid="source-report-to" value={filters.to_date} onChange={e => setFilters(p => ({ ...p, to_date: e.target.value }))} /></label><Button data-testid="source-report-apply" type="submit" disabled={busy}><Filter size={14} className="mr-1" />{busy ? 'Calculating…' : 'Apply'}</Button></form>
    {error && <p role="alert" className="text-red-700 text-sm break-words" data-testid="source-report-error">{error}</p>}
    {data && <>
      <p className="text-xs text-slate-500" data-testid="source-report-applied-period">{data.from_date} → {data.to_date}</p>
      {kind === 'loan-interest' && <p className="text-xs text-slate-500" data-testid="source-report-coverage">Dated-source contracts · totals on current page · legacy loans awaiting reconciliation: {data.excluded_legacy_count}</p>}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-5 py-5 border-y">{metricKeys.map(key => <div className="min-w-0" key={key}><p className="text-xs text-slate-500">{labels[key]}</p><p className="text-lg font-bold break-words" data-testid={`source-report-${key}`}>{key.endsWith('litres') ? Number(stats?.[key] || 0).toLocaleString('en-IN') : money(stats?.[key])}</p></div>)}</div>
      {kind === 'bank-book' && <section className="space-y-3"><h2 className="text-lg font-semibold">Posted source families</h2><div className="divide-y">{Object.entries(stats?.source_totals || {}).map(([source, values]) => <div key={source} data-testid={`bank-source-${source}`} className="flex flex-wrap gap-3 justify-between py-3 text-sm"><span className="capitalize">{source.replaceAll('_',' ')}</span><span>{values.transactions} entries · {values.credit !== undefined ? 'Credit' : 'Debit'} {money(values.credit ?? values.debit)}</span></div>)}</div></section>}
      {kind === 'site-cost' && <p className="text-sm text-slate-500" data-testid="source-report-cost-basis">{data.site.name} · Purchase recognition; usage allocation is not an additional expense.</p>}
      {kind === 'loan-interest' && <><div className="divide-y">{data.rows.map(row => <article key={row.id} className="py-4 space-y-3" data-testid={`interest-report-row-${row.id}`}><p className="font-semibold break-words">{row.loan_name} · {row.status}</p><div className="grid grid-cols-2 md:grid-cols-4 gap-3">{['opening_principal','closing_principal','period_interest_cost','period_interest_cash','closing_prepaid','closing_accrued_unpaid'].map(key => <div key={key}><p className="text-xs text-slate-500">{labels[key]}</p><p className="text-sm" data-testid={`interest-${row.id}-${key}`}>{money(row[key])}</p></div>)}</div></article>)}</div>{!data.rows.length && <p className="text-sm text-slate-500" data-testid="source-report-empty">No dated-source loans match this period.</p>}<div className="flex gap-3 items-center"><Button variant="outline" data-testid="source-report-previous" disabled={busy || stack.length === 1} onClick={() => load(applied, stack.slice(0,-1))}>Previous</Button><span className="text-xs" data-testid="source-report-page">Page {stack.length}</span><Button variant="outline" data-testid="source-report-next" disabled={busy || !data.has_more} onClick={() => load(applied, [...stack, data.next_cursor])}>Next</Button></div></>}
    </>}
  </div>;
}