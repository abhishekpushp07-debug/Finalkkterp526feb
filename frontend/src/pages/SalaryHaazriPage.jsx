// Salary Phase 2 (B1): Haazri of Daily staff — one month, one row per staff member, one box per day. Slip pay = (P + ½ × Aadha) × daily rate.
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { ArrowLeft, CalendarCheck } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { useSite } from '../context/SiteContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { HaazriCell, HistoryDialog, Legend, NEXT, NameCell, RowTotals, weekday } from '../components/salary/HaazriParts';
import { formatLedgerMoney } from '../components/ledger/ledgerFormat';
import { todayIST } from '../utils/istDate';
import { BACKEND_URL } from '../services/backendUrl';

const api = axios.create({ baseURL: BACKEND_URL });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
const words = (e, fallback) => (typeof e?.response?.data?.detail === 'string' ? e.response.data.detail : fallback);

const Head = ({ grid }) => (
  <thead>
    <tr className="bg-slate-50 text-[10px] text-slate-500">
      <th className="sticky left-0 z-20 border-r border-slate-200 bg-slate-50 px-2 py-1 text-left font-semibold">Staff</th>
      {Array.from({ length: grid.days }, (_, i) => i + 1).map(d => (
        <th key={d} className={`!px-0.5 !py-1 font-semibold ${grid.today === d ? 'bg-violet-200 text-violet-900' : ''}`} data-testid={grid.today === d ? 'haazri-today' : undefined}>
          <div>{d}</div><div className="font-normal">{weekday(grid, d)}</div>
        </th>
      ))}
      {['P', 'A', '½', 'Din'].map(h => <th key={h} className="px-2 py-1 font-semibold">{h}</th>)}
      <th className="sticky right-0 z-20 border-l border-slate-200 bg-slate-50 px-2 py-1 font-semibold">Pay</th>
    </tr>
  </thead>
);

const Body = ({ grid, busy, onTap, onHistory }) => (
  <tbody>
    {grid.staff.map(row => (
      <tr key={row.id} className="border-t border-slate-100" data-testid={`haazri-row-${row.id}`}>
        <NameCell row={row} onHistory={onHistory} />
        {Array.from({ length: grid.days }, (_, i) => i + 1).map(d => (
          <HaazriCell key={d} staff={row} day={d} mark={row.marks[String(d)]} today={grid.today === d}
            open={!row.locked && d <= grid.last_day} busy={busy.has(`${grid.month}:${row.id}:${d}`)} onTap={onTap} />
        ))}
        <RowTotals row={row} />
      </tr>
    ))}
  </tbody>
);

export default function SalaryHaazriPage() {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [asked] = useSearchParams();
  const [month, setMonth] = useState(/^\d{4}-\d{2}$/.test(asked.get('month') || '') ? asked.get('month') : todayIST().slice(0, 7));
  const [siteId, setSiteId] = useState('all');
  const [grid, setGrid] = useState(null);
  const [failed, setFailed] = useState('');
  const [busy, setBusy] = useState(new Set());
  const [history, setHistory] = useState(null);

  // Month safety: the old month's grid goes away at once, an older answer never replaces the newer month, and every tap saves into the
  // month its own grid shows (grid.month), never into a month picked later.
  const asking = useRef(0);
  const load = useCallback(() => {
    const mine = ++asking.current;
    setFailed(''); setGrid(null); setBusy(new Set());
    api.get('/api/salary-v2/haazri', { params: { month, ...(siteId !== 'all' ? { site_id: siteId } : {}) } })
      .then(r => { if (mine === asking.current) setGrid(r.data); })
      .catch(e => { if (mine === asking.current) setFailed(words(e, 'Haazri nahi khuli. Dobara kholiye.')); });
  }, [month, siteId]);
  useEffect(() => { load(); }, [load]);

  const put = (of, id, patch) => setGrid(g => (g && g.month === of ? { ...g, staff: g.staff.map(s => (s.id === id ? { ...s, ...patch(s) } : s)) } : g));
  const tap = async (row, day) => {
    const of = grid.month, key = `${of}:${row.id}:${day}`, was = row.marks[String(day)] || '', next = NEXT[was];
    setBusy(b => new Set(b).add(key));
    put(of, row.id, s => ({ marks: { ...s.marks, [day]: next || undefined } }));
    try {
      const r = await api.put(`/api/salary-v2/haazri/${row.id}/${of}/${day}`, { mark: next });
      if (r.data.changed) put(of, row.id, () => ({ p: r.data.p, a: r.data.a, h: r.data.h, days: r.data.days, pay: r.data.pay }));
    } catch (e) {
      put(of, row.id, s => ({ marks: { ...s.marks, [day]: was || undefined } }));
      toast.error(words(e, 'Haazri nahi lagi. Dobara tap kariye.'));
    } finally { setBusy(b => { const n = new Set(b); n.delete(key); return n; }); }
  };

  return (
    <div className="mx-auto max-w-[1400px] space-y-5 px-3 py-5 sm:px-6" data-testid="salary-haazri-page">
      <header className="flex flex-wrap items-center gap-3">
        <Button variant="ghost" size="icon" onClick={() => navigate('/salary')} aria-label="Salary" data-testid="haazri-back"><ArrowLeft className="h-5 w-5" /></Button>
        <div className="rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 p-2.5"><CalendarCheck className="h-5 w-5 text-white" /></div>
        <div className="min-w-0 flex-1">
          <h1 className="text-xl font-bold text-slate-900 sm:text-2xl" data-testid="haazri-title">Haazri (Daily staff)</h1>
          <p className="text-xs text-slate-500 sm:text-sm">Slip = (P + ½ × Aadha din) × daily rate. Har badlaav ki history rehti hai.</p>
        </div>
      </header>
      <div className="flex flex-wrap items-end gap-3 rounded-xl border border-slate-200 bg-white p-3">
        <div><label className="mb-1 block text-[10px] text-slate-500">Mahina</label>
          <Input type="month" value={month} max={todayIST().slice(0, 7)} onChange={e => e.target.value && setMonth(e.target.value)} className="h-9 w-40" data-testid="haazri-month" /></div>
        <div className="w-48"><label className="mb-1 block text-[10px] text-slate-500">Site</label>
          <Select value={siteId} onValueChange={setSiteId}>
            <SelectTrigger className="h-9" data-testid="haazri-site"><SelectValue /></SelectTrigger>
            <SelectContent><SelectItem value="all">Sab sites</SelectItem>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
          </Select></div>
        <Legend />
      </div>
      {failed && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800" data-testid="haazri-error">{failed}</p>}
      {grid && !grid.staff.length && (
        <p className="rounded-xl border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-500" data-testid="haazri-empty">
          Koi Daily staff nahi. Staff Master me Salary Type &quot;Daily&quot; aur daily rate rakhiye.</p>
      )}
      {!grid && !failed && <p className="rounded-xl border border-slate-200 bg-white px-4 py-6 text-center text-sm text-slate-500" data-testid="haazri-loading">{month} ki haazri khul rahi hai…</p>}
      {grid && grid.staff.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white" data-testid={`haazri-month-${grid.month}`}>
          <div className="overflow-x-auto rounded-t-xl" data-testid="haazri-grid">
            <table className="!table w-max min-w-full border-collapse !overflow-visible"><Head grid={grid} /><Body grid={grid} busy={busy} onTap={tap} onHistory={setHistory} /></table>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 px-4 py-3 text-sm">
            <span className="text-slate-500">{grid.staff.length} Daily staff · jis mahine ki slip ka payment ho gaya, uski haazri band rehti hai</span>
            <span className="font-bold text-violet-800" data-testid="haazri-total-pay">Kul pay: {formatLedgerMoney(grid.staff.reduce((t, s) => t + (s.pay || 0), 0))}</span>
          </div>
        </div>
      )}
      <HistoryDialog api={api} row={history} month={grid?.month || month} onClose={() => setHistory(null)} />
    </div>
  );
}
