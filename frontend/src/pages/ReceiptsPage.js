import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Plus, Download } from 'lucide-react';
import { useSite, siteLabel } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { receiptAPI } from '../services/api';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { CheckStatusText } from '../components/checking/CheckStatusBadge';
import { RejectedBadge, rejectedFromUrl } from '../components/RejectedBadge';
import { useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';

const money = value => Number(value || 0).toLocaleString('en-IN', { style: 'currency', currency: 'INR' });
export default function ReceiptsPage() {
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [filters, setFilters] = useState(() => ({ site_id: '', from_date: '', to_date: '', checked_status: '', ...rejectedFromUrl() }));
  const [stack, setStack] = useState([{}]);
  const [rows, setRows] = useState([]);
  const [next, setNext] = useState(null);
  const [summary, setSummary] = useState({});
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const sequence = useRef(0);
  // Receipts already open newest first (server pages); Recent First off = the same pages from the oldest.
  const [newest, toggleNewest] = useRecentFirst('receipts', true);
  const setFilter = (key, value) => { setFilters(p => ({ ...p, [key]: value })); setStack([{}]); };
  const showRejected = (from, to) => { setFilters(p => ({ ...p, checked_status: 'rejected', from_date: from, to_date: to })); setStack([{}]); };
  useEffect(() => {
    const seq = ++sequence.current; setLoading(true); setError('');
    const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v));
    Promise.all([receiptAPI.getReceipts({ ...params, ...stack[stack.length - 1], limit: 25, include_total: false, ...(newest ? {} : { oldest_first: true }) }), receiptAPI.summary(params)])
      .then(([r, s]) => { if (seq === sequence.current) { setRows(r.data.receipts); setNext(r.data.has_more ? r.data.next_cursor : null); setSummary(s.data.summary); } })
      .catch(e => { if (seq === sequence.current) { setRows([]); setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Receipts could not be loaded'); } })
      .finally(() => { if (seq === sequence.current) setLoading(false); });
  }, [filters, stack, newest]);
  const csv = () => {
    const safe = v => `"${String(v ?? '').replace(/^[=+@-]/, "'$&").replaceAll('"', '""')}"`;
    const data = [['Receipt', 'Date', 'Site', 'Type', 'Gross', 'Cash'], ...(newest ? rows : [...rows].reverse()).map(r => [r.receipt_no, r.receipt_date, r.site_name, r.record_type || 'legacy', r.gross_amount, r.net_amount])];
    const url = URL.createObjectURL(new Blob([data.map(r => r.map(safe).join(',')).join('\n')], { type: 'text/csv' }));
    const a = document.createElement('a'); a.href = url; a.download = 'receipts-current-page.csv'; a.click(); URL.revokeObjectURL(url);
  };
  return <div className="max-w-6xl mx-auto min-w-0 space-y-6" data-testid="receipts-page">
    <header className="flex flex-wrap gap-3 justify-between items-center"><h1 className="text-2xl font-bold" data-testid="receipts-title">Government receipts<RejectedBadge module="govt_receipts" onShow={showRejected} /></h1><div className="flex flex-wrap gap-2"><Button variant="outline" size="sm" data-testid="export-csv-btn" onClick={csv} disabled={!rows.length}><Download size={15} className="mr-1" />CSV · current page</Button>{hasPermission('receipt_create') && <Button asChild size="sm"><Link data-testid="new-receipt-btn" to="/receipts/new"><Plus size={15} className="mr-1" />New receipt</Link></Button>}</div></header>
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
      <label className="text-sm">Site<select className="block border rounded bg-white p-2 w-full" data-testid="filter-site" value={filters.site_id} onChange={e => setFilter('site_id', e.target.value)}><option value="">All permitted sites</option>{sites.map(s => <option key={s.id} value={s.id}>{siteLabel(s)}</option>)}</select></label>
      <label className="text-sm">Status<select className="block border rounded bg-white p-2 w-full" data-testid="filter-checked" value={filters.checked_status} onChange={e => setFilter('checked_status', e.target.value)}><option value="">All</option>{['unchecked', 'checked', 'flagged', 'rejected'].map(k => <option key={k} value={k}>{k === 'flagged' ? '2nd opinion' : k}</option>)}</select></label>
      <label className="text-sm">From<Input type="date" value={filters.from_date} data-testid="filter-from-date" onChange={e => setFilter('from_date', e.target.value)} /></label><label className="text-sm">To<Input type="date" value={filters.to_date} data-testid="filter-to-date" onChange={e => setFilter('to_date', e.target.value)} /></label>
    </div>
    {error && <p className="text-red-700 text-sm" role="alert" data-testid="receipts-error">{error}</p>}
    <div className="grid grid-cols-2 md:grid-cols-3 gap-4 border-y py-5" data-testid="receipts-period-summary">{[['gross', 'Govt bills (gross)'], ['cash', 'Cheque / bank received'], ['revenue', 'Income (gross − retention + returns)'], ['tax_credit', 'Tax Credit (Income Tax TDS + GST)'], ['retention_held', 'Refundable: Security Deposit / Retention (held)'], ['non_refundable', 'Non-refundable (Labour Cess, Royalty, Penalty, Other)'], ['expense', 'Kharcha (Tax Credit + Non-refundable)'], ['retention_received', 'Retention received']].map(([key, title]) => <div className="min-w-0" key={key}><p className="text-xs text-slate-500">{title}</p><p className="font-bold break-words" data-testid={`receipts-total-${key}`}>{money(summary[key])}</p></div>)}</div>
    {filters.checked_status === 'rejected' && <p className="text-sm text-red-700" data-testid="receipts-rejected-summary-note">Yeh Rejected receipts ka jod hai: yeh rakam kisi total, report ya bank book mein nahi judti.</p>}
    {loading && <p data-testid="receipts-loading">Loading…</p>}
    <div className="flex justify-end"><RecentFirstButton on={newest} onToggle={() => { setStack([{}]); toggleNewest(); }} testId="receipts-recent-first" /></div>
    {!loading && !rows.length && <p data-testid="receipts-empty" className="text-sm text-slate-500">No receipts in this period</p>}
    <div className="divide-y">{rows.map(r => <Link to={`/receipts/${r.id}`} key={r.id} data-testid={`receipt-row-${r.id}`} className="py-4 flex gap-3 flex-wrap justify-between hover:bg-slate-50 transition-colors"><div className="min-w-0 flex-1"><p className="font-semibold text-teal-800 break-words">{[r.receipt_no, r.ra_bill_no].filter(Boolean).join(' · ')}</p><p className="text-sm text-slate-500 break-words">{[r.receipt_date, r.site_name, (r.record_type || 'legacy').replaceAll('_', ' ')].filter(Boolean).join(' · ')}</p></div><div className="text-right"><p data-testid={`receipt-cash-${r.id}`} className="font-semibold">{money(r.net_amount)}</p>{Number(r.retention_deduction) > 0 && <p className="text-xs text-amber-700" data-testid={`receipt-retention-${r.id}`}>Retention {money(r.retention_deduction)}</p>}<p className="text-xs"><CheckStatusText status={r.checked_status} testId={`receipt-check-${r.id}`} /></p></div></Link>)}</div>
    <footer className="flex items-center gap-3 flex-wrap"><Button variant="outline" disabled={loading || stack.length === 1} data-testid="receipts-previous" onClick={() => setStack(s => s.slice(0, -1))}>Previous</Button><p className="text-xs" data-testid="receipts-page-number">Page {stack.length} · {summary.count || 0} entries</p><Button variant="outline" disabled={loading || !next} data-testid="receipts-next" onClick={() => setStack(s => [...s, next])}>Next</Button></footer>
  </div>;
}