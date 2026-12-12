import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Sparkles } from 'lucide-react';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { CheckStatusText } from '../checking/CheckStatusBadge';
import { todayIST } from '../../utils/istDate';
import { SlipEditButton } from './SlipEditButton';

const lastMonth = () => { const d = new Date(`${todayIST().slice(0, 7)}-01T00:00:00`); d.setMonth(d.getMonth() - 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`; };
const SHOWN = 8;

const AutoRow = ({ s, onDone }) => (
  <li className="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2.5" data-testid={`auto-slip-${s.id}`}>
    <span className="min-w-0 flex-1 basis-full text-sm font-medium text-slate-900 sm:basis-0">{s.staff_name}
      {s.cancelled && <span className="ml-2 text-[10px] font-semibold text-red-600">Cancelled</span>}</span>
    <span className="text-sm font-semibold tabular-nums text-slate-800" data-testid={`auto-slip-net-${s.id}`}>{formatLedgerMoney(s.net_salary)}</span>
    <CheckStatusText status={s.checked_status} testId={`auto-slip-check-${s.id}`} />
    <SlipEditButton slipId={s.id} testId={`auto-slip-edit-${s.id}`} onDone={onDone} className="ml-auto" />
  </li>
);

// Salary home: slips the system made by itself (the 1st-night run or "Abhi banaiye"). Each one waits in Checking; Edit sends it there again.
export const AutoSlipsCard = ({ api, version }) => {
  const month = lastMonth();
  const [data, setData] = useState(null);
  const asking = useRef(0);
  const load = useCallback(() => {
    const mine = ++asking.current;
    api.get('/api/salary-v2/slips', { params: { month, auto: true, limit: SHOWN } })
      .then(r => { if (mine === asking.current) setData(r.data); }).catch(() => { if (mine === asking.current) setData(null); });
  }, [api, month]);
  useEffect(() => { load(); }, [load, version]);
  if (!data?.total) return null;
  return (
    <section className="mt-4 overflow-hidden rounded-xl border border-violet-200 bg-white" data-testid="auto-slips-card">
      <header className="flex flex-wrap items-center gap-2 border-b border-violet-100 bg-violet-50/70 px-4 py-3">
        <Sparkles className="h-4 w-4 text-violet-700" />
        <h2 className="text-sm font-bold text-violet-900" data-testid="auto-slips-title">Apne aap bani slips · {month} ({data.total})</h2>
        <p className="basis-full text-[11px] text-violet-800">Har slip Checking me jaati hai. Kuch badalna ho to Edit: save ke baad slip Checking me dobara jayegi, history me sab rehta hai.</p>
      </header>
      <ul className="divide-y divide-slate-100">{data.slips.map(s => <AutoRow key={s.id} s={s} onDone={load} />)}</ul>
      <Link to={`/salary/slips?month=${month}&auto=1`} className="block border-t border-slate-100 px-4 py-2.5 text-xs font-semibold text-violet-700 transition-colors hover:bg-violet-50" data-testid="auto-slips-all">
        {data.total > SHOWN ? `Sab ${data.total} slips dekhiye` : 'Salary Slips me dekhiye'} →</Link>
    </section>
  );
};
