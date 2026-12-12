// Salary Phase 2 (B3): "Slips bhejiye" — one tap per staff member opens WhatsApp with a ready message and a private 30-day slip link.
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Loader2, MessageCircle, Send } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { formatLedgerMoney } from '../components/ledger/ledgerFormat';
import { todayIST } from '../utils/istDate';
import { BACKEND_URL } from '../services/backendUrl';

const api = axios.create({ baseURL: BACKEND_URL });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
const words = (e, fallback) => (typeof e?.response?.data?.detail === 'string' ? e.response.data.detail : fallback);
const lastMonth = () => { const d = new Date(`${todayIST().slice(0, 7)}-01T00:00:00`); d.setMonth(d.getMonth() - 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`; };
const shownPhone = p => `+${p.slice(0, 2)} ${p.slice(2, 7)} ${p.slice(7)}`;
const when = at => new Date(at).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });

const SendRow = ({ row, next, busy, onTap }) => (
  <li id={`send-${row.slip_id}`} className={`flex flex-wrap items-center gap-3 px-4 py-3 transition-colors duration-200 ${next ? 'bg-emerald-50/70 ring-2 ring-inset ring-emerald-400' : ''}`} data-testid={`send-row-${row.slip_id}`}>
    <div className="min-w-0 flex-1 basis-full sm:basis-0">
      <p className="break-words text-sm font-semibold text-slate-900">{row.staff_name}{next && <span className="ml-2 rounded-full bg-emerald-600 px-2 py-0.5 text-[10px] font-semibold text-white">Agla</span>}</p>
      <p className="text-[11px] text-slate-500">{shownPhone(row.phone)} · Net {formatLedgerMoney(row.net)}{!row.checked && ' · Checking baaki'}</p>
    </div>
    {row.sent_at
      ? <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-800" data-testid={`send-done-${row.slip_id}`}>Bheja · {when(row.sent_at)}</span>
      : <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600">Baaki</span>}
    <Button size="sm" onClick={() => onTap(row)} disabled={busy} className="ml-auto h-9 bg-emerald-600 hover:bg-emerald-700" data-access-permission="finance.salary.create" data-testid={`send-tap-${row.slip_id}`}>
      {busy ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <MessageCircle className="mr-1 h-4 w-4" />}{row.sent_at ? 'Dobara' : 'WhatsApp'}
    </Button>
  </li>
);

export default function SalarySlipSendPage() {
  const navigate = useNavigate();
  const [month, setMonth] = useState(lastMonth());
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState('');
  const listRef = useRef(null);
  const asking = useRef(0);
  // Month safety: the old month's list goes away at once and an older answer never replaces the month now picked.
  const load = useCallback(() => {
    const mine = ++asking.current;
    setError(''); setData(null);
    api.get('/api/salary-v2/slip-send', { params: { month } })
      .then(r => { if (mine === asking.current) setData(r.data); })
      .catch(e => { if (mine === asking.current) setError(words(e, 'List nahi khuli')); });
  }, [month]);
  useEffect(() => { load(); }, [load]);
  const nextId = useMemo(() => (data?.rows || []).find(r => !r.sent_at)?.slip_id, [data]);
  useEffect(() => { if (nextId) document.getElementById(`send-${nextId}`)?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }, [nextId]);

  const tap = async row => {
    const shown = data.month;
    const win = window.open('', '_blank');
    setBusy(row.slip_id);
    try {
      const r = await api.post(`/api/salary-v2/slip-send/${row.slip_id}/link`);
      const text = `${r.data.text}\n${BACKEND_URL}${r.data.path}${r.data.sign ? `\n— ${r.data.sign}` : ''}`;
      const wa = `https://wa.me/${row.phone}?text=${encodeURIComponent(text)}`;
      if (win) win.location.href = wa; else window.location.href = wa;
      setData(d => (d && d.month === shown ? { ...d, rows: d.rows.map(x => (x.slip_id === row.slip_id ? { ...x, sent_at: r.data.sent_at, link_live: true } : x)) } : d));
    } catch (e) { if (win) win.close(); toast.error(words(e, 'Link nahi bani')); } finally { setBusy(''); }
  };

  const rows = data?.rows || [];
  const sent = rows.filter(r => r.sent_at).length;
  return (
    <div className="mx-auto max-w-3xl space-y-5 px-3 py-5 sm:px-6" data-testid="salary-slip-send-page">
      <header className="flex flex-wrap items-center gap-3">
        <Button variant="ghost" size="icon" onClick={() => navigate('/salary')} aria-label="Salary" data-testid="send-back"><ArrowLeft className="h-5 w-5" /></Button>
        <div className="rounded-xl bg-gradient-to-br from-emerald-500 to-green-600 p-2.5"><Send className="h-5 w-5 text-white" /></div>
        <div className="min-w-0 flex-1">
          <h1 className="text-xl font-bold text-slate-900 sm:text-2xl" data-testid="send-title">Slips bhejiye</h1>
          <p className="text-xs text-slate-500 sm:text-sm">Har staff par ek tap: WhatsApp khulega, aap Send dabaiye. Free — koi WhatsApp account ya paid service nahi.</p>
        </div>
      </header>
      <div className="flex flex-wrap items-end justify-between gap-3 rounded-xl border border-slate-200 bg-white p-3">
        <div><label className="mb-1 block text-[10px] font-semibold uppercase tracking-wide text-slate-500">Mahina</label>
          <Input type="month" value={month} onChange={e => e.target.value && setMonth(e.target.value)} className="h-9 w-40" data-testid="send-month" /></div>
        {!data && !error && <p className="text-sm text-slate-500" data-testid="send-loading">{month} ki list khul rahi hai…</p>}
        {data && <p className="text-sm text-slate-700" data-testid="send-count"><span className="font-bold text-emerald-700">{sent}</span> / {rows.length} bheje</p>}
      </div>
      {error && <p role="alert" className="text-sm text-rose-700" data-testid="send-error">{error}</p>}
      {data && (
        <ul ref={listRef} className="divide-y divide-slate-100 overflow-hidden rounded-xl border border-slate-200 bg-white" data-testid="send-list" data-month={data.month}>
          {rows.map(r => <SendRow key={r.slip_id} row={r} next={r.slip_id === nextId} busy={busy === r.slip_id} onTap={tap} />)}
          {!rows.length && <li className="px-4 py-8 text-center text-sm text-slate-500" data-testid="send-empty">Is mahine ki koi slip phone number ke saath nahi.</li>}
        </ul>
      )}
      {data?.no_phone?.length > 0 && (
        <section className="rounded-xl border border-amber-200 bg-amber-50/60 p-4" data-testid="send-no-phone">
          <p className="text-sm font-semibold text-amber-900">{data.no_phone.length} staff ka phone number nahi (Staff Master me bhariye)</p>
          <p className="mt-1 text-xs text-amber-800">{data.no_phone.map(r => r.staff_name).join(', ')}</p>
        </section>
      )}
      <p className="text-[11px] text-slate-500">Link sirf us ek slip ki PDF kholti hai, bina login, 30 din tak. Dobara bhejne par nayi link banti hai aur purani band ho jaati hai; slip cancel ho to link band.</p>
    </div>
  );
}
