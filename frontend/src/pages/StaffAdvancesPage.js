import React, { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Plus, ArrowDownLeft, ExternalLink, Loader2, ChevronLeft, ChevronRight, History } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import axios from '../services/managedAxios';
import { formatCurrency, formatDate } from '../services/api';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../components/ui/dialog';
import { AdvanceDialogs } from '../components/AdvanceDialogs';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { RejectedBadges } from '../components/RejectedBadge';
import { CheckStatusText } from '../components/checking/CheckStatusBadge';
import { FormPhotos, useFormPhotos } from '../components/documents/FormPhotos';
import { toast } from 'sonner';
import { todayIST } from '../utils/istDate';

const API = process.env.REACT_APP_BACKEND_URL;
const today = () => todayIST();
const errorMessage = e => typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Could not complete this request';

export default function StaffAdvancesPage() {
  const { hasPermission, token } = useAuth();
  const { sites } = useSite();
  const [data, setData] = useState({ advances: [], summary: {}, total: 0 });
  const [filters, setFilters] = useState({ search: '', status: '', date_from: '', date_to: '' });
  const [cursor, setCursor] = useState({});
  const [trail, setTrail] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [banks, setBanks] = useState([]);
  const [mode, setMode] = useState(null);
  const [selected, setSelected] = useState(null);
  const [form, setForm] = useState({});
  const [saving, setSaving] = useState(false);
  const [actionError, setActionError] = useState('');
  const [slips, setSlips] = useState([]);
  const [history, setHistory] = useState(null);
  const photos = useFormPhotos();
  const headers = { Authorization: `Bearer ${token}` };
  const [sourceParams] = useSearchParams();
  const sourceId = sourceParams.get('source');
  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const params = Object.fromEntries(Object.entries({ ...filters, ...cursor, limit: 25 }).filter(([, v]) => v !== ''));
      const result = await axios.get(`${API}/api/staff-advances`, { params, headers: { Authorization: `Bearer ${token}` } });
      setData(result.data);
    } catch (e) { setError(errorMessage(e)); }
    finally { setLoading(false); }
  }, [filters, cursor, token]);
  useEffect(() => { const timer = setTimeout(load, 250); return () => clearTimeout(timer); }, [load]);
  useEffect(() => {
    axios.get(`${API}/api/bank-accounts`, { headers: { Authorization: `Bearer ${token}` } }).then(r => setBanks(r.data.bank_accounts || r.data.accounts || [])).catch(() => setError('Bank accounts could not be loaded'));
  }, [token]);
  const filter = (key, value) => { setFilters(f => ({ ...f, [key]: value })); setCursor({}); setTrail([]); };
  const create = () => {
    setSelected(null); setActionError(''); setMode('create');
    setForm({ advance_date: today(), staff_party_id: '', site_id: '', amount: '', is_cash: false, bank_account_id: '', remarks: '' });
  };
  const settle = async advance => {
    setSelected(advance); setActionError(''); setSlips([]); setMode('settle');
    setForm({ settlement_date: today(), amount: advance.remaining_amount, settlement_type: 'bank_refund', bank_account_id: '', salary_slip_id: '', remarks: '' });
    if (hasPermission('salary_view')) {
      try { const r = await axios.get(`${API}/api/salary-v2/pending-slips-by-party/${advance.staff_party_id}`, { headers }); setSlips(r.data.slips || []); }
      catch (e) { setActionError(errorMessage(e)); }
    }
  };
  const submit = async e => {
    e.preventDefault(); setSaving(true); setActionError('');
    try {
      const payload = { ...form, amount: Number(form.amount), bank_account_id: form.bank_account_id || null, salary_slip_id: form.salary_slip_id || null };
      if (mode === 'create') payload.pay_from_wallet_id = form.is_cash ? (form.pay_from_wallet_id || null) : null;
      const path = mode === 'create' ? '/api/staff-advances' : `/api/staff-advances/${selected.id}/settle`;
      const result = await axios.post(`${API}${path}`, payload, { headers });
      toast.success(result.data.message);
      if (mode === 'create') await photos.saveTo('staff_advances', result.data.advance?.id);
      setMode(null);
      load();
    } catch (e) { setActionError(errorMessage(e)); }
    finally { setSaving(false); }
  };
  const showHistory = async advance => {
    try { const r = await axios.get(`${API}/api/staff-advances/${advance.id}`, { headers }); setHistory(r.data); }
    catch (e) { setError(errorMessage(e)); }
  };
  useEffect(() => {
    if (!sourceId) return;
    axios.get(`${API}/api/staff-advances/${encodeURIComponent(sourceId)}`, { headers: { Authorization: `Bearer ${token}` } })
      .then(r => setHistory(r.data)).catch(e => setError(errorMessage(e)));
  }, [sourceId, token]);
  return <section className="min-w-0 space-y-6 max-w-6xl mx-auto" data-testid="staff-advances-page">
    <header className="flex flex-wrap items-center justify-between gap-4"><div><h1 className="text-3xl font-bold" data-testid="advances-title">Staff advances<RejectedBadges modules={['staff_advances']} /></h1><p className="text-sm text-slate-500" data-testid="advances-count">{data.total} advances</p></div>{hasPermission('advance_create') && <Button data-testid="new-advance-btn" onClick={create}><Plus className="w-4 h-4 mr-2" />New advance</Button>}</header>
    <dl className="grid grid-cols-1 sm:grid-cols-3 gap-4 border-y py-5">
      {[['Issued', 'amount'], ['Recovered / refunded', 'settled'], ['Outstanding', 'remaining']].map(([label, key]) => <div key={key}><dt className="text-xs text-slate-500">{label}</dt><dd className="text-2xl font-semibold" data-testid={`advance-summary-${key}`}>{formatCurrency(data.summary?.[key] || 0)}</dd></div>)}
    </dl>
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
      <Input data-testid="advance-search" aria-label="Staff name starts with" placeholder="Staff name starts with…" value={filters.search} onChange={e => filter('search', e.target.value)} />
      <select data-testid="advance-status-filter" aria-label="Advance status" className="h-10 rounded-md border bg-white px-2" value={filters.status} onChange={e => filter('status', e.target.value)}><option value="">All statuses</option><option value="outstanding">Outstanding</option><option value="partially_settled">Partially settled</option><option value="settled">Settled</option></select>
      <Input data-testid="advance-date-from" aria-label="From date" type="date" value={filters.date_from} onChange={e => filter('date_from', e.target.value)} /><Input data-testid="advance-date-to" aria-label="To date" type="date" value={filters.date_to} onChange={e => filter('date_to', e.target.value)} />
    </div>
    {error && <p role="alert" className="text-sm text-red-700" data-testid="advances-error">{error}</p>}
    {loading ? <div data-testid="advances-loading" className="p-8"><Loader2 className="animate-spin" /></div> : data.advances.length === 0 ? <p data-testid="advances-empty">No advances in this scope.</p> : <div className="divide-y border-y">
      {data.advances.map(a => <article key={a.id} data-testid={`advance-row-${a.id}`} className="py-5 grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_auto_auto] items-center gap-4">
        <div className="min-w-0"><h2 className="font-semibold break-words" data-testid={`advance-staff-name-${a.id}`}>{a.staff_name}</h2><p className="text-xs text-slate-500 break-words" data-testid={`advance-reference-${a.id}`}>{a.advance_no} · {formatDate(a.advance_date)} · {a.site_name || 'Legacy site unassigned'}</p><p className="text-sm mt-1 break-words" data-testid={`advance-purpose-${a.id}`}>{a.purpose || a.remarks}</p>{a.checked_status !== 'rejected' && <span data-testid={`advance-status-${a.id}`} className="text-xs text-teal-700">{a.status?.replaceAll('_', ' ')}</span>} <CheckStatusText status={a.checked_status} testId={`advance-check-${a.id}`} />{a.checked_status === 'rejected' && <p data-testid={`advance-rejected-${a.id}`} className="text-xs text-red-600">Rejected: counts nowhere (cash back in the books). Sahi advance nayi entry se kariye.</p>}{a.requires_reconciliation && <p data-testid={`advance-legacy-warning-${a.id}`} className="text-xs text-amber-700">Legacy entry · source reconciliation required</p>}</div>
        <div className="grid grid-cols-3 gap-4 text-sm"><div>Issued<strong className="block" data-testid={`advance-issued-${a.id}`}>{formatCurrency(a.amount)}</strong></div><div>Settled<strong className="block" data-testid={`advance-settled-${a.id}`}>{formatCurrency(a.settled_amount)}</strong></div><div>Remaining<strong className="block" data-testid={`advance-remaining-${a.id}`}>{a.checked_status === 'rejected' ? <span className="text-red-600 text-xs">Rejected</span> : formatCurrency(a.remaining_amount)}</strong></div></div>
        <div className="flex flex-wrap items-center gap-2"><AttachmentHeartBadge entityType="staff_advances" entityId={a.id} count={a.attachments?.length || 0} title={`Advance ${a.advance_no} photos`} /><Button variant="outline" size="sm" data-testid={`advance-history-${a.id}`} onClick={() => showHistory(a)}><History className="w-4 h-4 mr-1" />History</Button>{a.source_payment_id && <Button asChild variant="ghost" size="sm"><Link data-testid={`advance-payment-${a.id}`} to={`/payments/${a.source_payment_id}`}><ExternalLink className="w-4 h-4 mr-1" />Payment</Link></Button>}{a.remaining_amount > 0 && !a.requires_reconciliation && a.checked_status !== 'rejected' && hasPermission('advance_create') && <Button size="sm" data-testid={`settle-${a.id}`} onClick={() => settle(a)}><ArrowDownLeft className="w-4 h-4 mr-1" />Settle</Button>}</div>
      </article>)}
    </div>}
    <nav className="flex justify-end gap-3" aria-label="Advance pages"><Button data-testid="advances-previous-page" variant="outline" disabled={!trail.length || loading} onClick={() => { setCursor(trail[trail.length - 1]); setTrail(t => t.slice(0, -1)); }}><ChevronLeft className="w-4 h-4" />Previous</Button><Button data-testid="advances-next-page" variant="outline" disabled={!data.has_more || loading} onClick={() => { setTrail(t => [...t, cursor]); setCursor(data.next_cursor); }}>Next<ChevronRight className="w-4 h-4" /></Button></nav>
    <AdvanceDialogs mode={mode} onClose={() => setMode(null)} form={form} setForm={setForm} advance={selected} sites={sites || []} banks={banks} slips={slips} saving={saving} error={actionError} onSubmit={submit} photos={photos} />
    <Dialog open={!!history} onOpenChange={v => !v && setHistory(null)}><DialogContent style={{ transform: 'translate(-50%, -50%)', width: 'min(32rem, calc(100vw - 2rem))' }} className="max-h-[85dvh] overflow-y-auto" data-testid="advance-history-dialog"><DialogHeader><DialogTitle>Advance history</DialogTitle></DialogHeader><p data-testid="advance-history-reference" className="font-mono text-sm">{history?.advance?.advance_no}</p>{history?.settlements?.length ? history.settlements.map(row => <div key={row.id} className="border-t py-3 space-y-1" data-testid={`advance-settlement-${row.id}`}><p className="font-semibold">{row.settlement_type.replaceAll('_', ' ')} · {formatCurrency(row.amount)} <CheckStatusText status={row.checked_status} testId={`advance-settlement-check-${row.id}`} /></p>{row.checked_status === 'rejected' && <p className="text-xs text-red-600" data-testid={`advance-settlement-rejected-${row.id}`}>Rejected: counts nowhere.</p>}<p className="text-xs">{formatDate(row.settlement_date)} · {row.remarks}</p>{row.source_payment_id && <Link className="text-sm text-teal-700 underline" data-testid={`settlement-payment-${row.id}`} to={`/payments/${row.source_payment_id}`}>Refund payment</Link>}{row.salary_slip_id && <Link className="text-sm text-teal-700 underline" data-testid={`settlement-salary-${row.id}`} to="/salary/slips">Salary {row.salary_slip_id.slice(0, 8)}</Link>}</div>) : <p data-testid="advance-no-settlements">No settlements yet.</p>}{history?.has_more_settlements && <p data-testid="advance-history-more">Showing latest 50 settlements.</p>}</DialogContent></Dialog>
  </section>;
}