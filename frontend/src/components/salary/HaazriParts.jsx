// Salary Phase 2 (B1): the Haazri grid's small parts. P green, A red, Aadha amber; a tap moves P → A → Aadha → khaali.
import React, { useEffect, useState } from 'react';
import { History, Lock } from 'lucide-react';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { formatLedgerMoney } from '../ledger/ledgerFormat';

export const NEXT = { '': 'P', P: 'A', A: 'H', H: '' };
const LOOK = {
  P: 'bg-emerald-500 text-white border-emerald-600',
  A: 'bg-rose-500 text-white border-rose-600',
  H: 'bg-amber-400 text-amber-950 border-amber-500',
  '': 'bg-white text-slate-300 border-slate-200 hover:border-violet-400',
};
const WORD = { P: 'P', A: 'A', H: '½' };
const WEEK = ['M', 'T', 'W', 'T', 'F', 'S', 'S'];

export const weekday = (grid, day) => WEEK[(grid.first_weekday + day - 1) % 7];

export const Legend = () => (
  <div className="flex flex-wrap items-center gap-3 text-xs text-slate-600" data-testid="haazri-legend">
    {[['P', 'Present'], ['A', 'Absent'], ['H', 'Aadha din (½ rate)']].map(([k, label]) => (
      <span key={k} className="inline-flex items-center gap-1.5"><span className={`inline-flex h-5 w-5 items-center justify-center rounded border text-[10px] font-bold ${LOOK[k]}`}>{WORD[k]}</span>{label}</span>
    ))}
    <span className="text-slate-400">Box par tap = badlo (P → A → ½ → khaali)</span>
  </div>
);

export const HaazriCell = ({ staff, day, mark, open, today, busy, onTap }) => (
  <td className={`!p-0.5 text-center ${today ? 'bg-violet-100' : ''}`}>
    <button type="button" disabled={!open || busy} onClick={() => onTap(staff, day)} data-access-permission="finance.salary.create"
      aria-label={`${staff.name} ${day}: ${mark || 'khaali'}`} data-testid={`haazri-cell-${staff.id}-${day}`}
      className={`h-8 w-8 rounded-md border lg:w-7 text-xs font-bold transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-40 ${LOOK[mark || '']}`}>
      {WORD[mark] || '·'}
    </button>
  </td>
);

export const RowTotals = ({ row }) => (
  <>
    <td className="px-2 text-center text-xs font-semibold text-emerald-700" data-testid={`haazri-p-${row.id}`}>{row.p}</td>
    <td className="px-2 text-center text-xs font-semibold text-rose-700">{row.a}</td>
    <td className="px-2 text-center text-xs font-semibold text-amber-700">{row.h}</td>
    <td className="px-2 text-center text-xs font-bold text-slate-900" data-testid={`haazri-days-${row.id}`}>{row.days}</td>
    <td className="sticky right-0 z-10 whitespace-nowrap border-l border-slate-200 bg-white px-2 text-right text-xs font-bold text-violet-800" data-testid={`haazri-pay-${row.id}`}>{formatLedgerMoney(row.pay)}</td>
  </>
);

export const NameCell = ({ row, onHistory }) => (
  <td className="sticky left-0 z-10 min-w-[150px] max-w-[190px] border-r border-slate-200 bg-white px-2 py-1">
    <div className="flex items-center gap-1.5">
      <div className="min-w-0 flex-1">
        <p className="truncate text-xs font-semibold text-slate-900" data-testid={`haazri-name-${row.id}`}>{row.name}</p>
        <p className="truncate text-[10px] text-slate-500">{formatLedgerMoney(row.rate)}/din{row.designation ? ` · ${row.designation}` : ''}</p>
      </div>
      {row.locked && <Lock className="h-3.5 w-3.5 shrink-0 text-slate-400" aria-label="Slip paid: haazri band" data-testid={`haazri-locked-${row.id}`} />}
      <button type="button" onClick={() => onHistory(row)} className="shrink-0 rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-violet-700"
        aria-label={`${row.name} ki haazri history`} data-testid={`haazri-history-${row.id}`}><History className="h-3.5 w-3.5" /></button>
    </div>
  </td>
);

const markWord = m => ({ P: 'Present', A: 'Absent', H: 'Aadha din' }[m] || 'khaali');

export const HistoryDialog = ({ api, row, month, onClose }) => {
  const [data, setData] = useState(null);
  useEffect(() => {
    if (!row) return;
    setData(null);
    api.get(`/api/salary-v2/haazri/${row.id}/${month}/history`).then(r => setData(r.data)).catch(() => setData({ changes: [], failed: true }));
  }, [api, row, month]);
  return (
    <Dialog open={!!row} onOpenChange={v => !v && onClose()}>
      <DialogContent className="max-h-[85dvh] overflow-y-auto sm:max-w-md" style={{ width: 'min(28rem, calc(100vw - 2rem))' }} data-testid="haazri-history-dialog">
        <DialogHeader><DialogTitle>{row?.name} · {month} ki haazri history</DialogTitle></DialogHeader>
        {!data ? <p className="text-sm text-slate-500">Load ho raha hai…</p> : data.failed ? <p className="text-sm text-rose-700">History nahi khuli. Dobara kholiye.</p> :
          !data.changes.length ? <p className="text-sm text-slate-500" data-testid="haazri-history-empty">Is mahine abhi koi haazri nahi lagi.</p> : (
            <ul className="divide-y divide-slate-100 text-sm" data-testid="haazri-history-list">
              {data.changes.map((c, i) => (
                <li key={i} className="py-2">
                  <p className="font-medium text-slate-900">{c.date}: {markWord(c.from)} → {markWord(c.to)}</p>
                  <p className="text-xs text-slate-500">{c.by || '—'} · {c.at ? new Date(c.at).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata', day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', hour12: true }) : ''}</p>
                </li>
              ))}
            </ul>
          )}
      </DialogContent>
    </Dialog>
  );
};
