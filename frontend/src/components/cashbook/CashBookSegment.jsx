import React, { useState } from 'react';
import { ChevronDown, ChevronRight, ArrowDownLeft, ArrowUpRight } from 'lucide-react';
import { formatCurrency } from '../../services/api';
import { recentOrder } from '../../hooks/useRecentFirst';

const Row = ({ r, i, testId }) => (
  <tr className="border-b border-slate-100 hover:bg-teal-50/40 transition-colors" data-testid={`${testId}-row-${i}`}>
    <td className="py-2 px-3 whitespace-nowrap text-slate-600 bg-white">{r.date}</td>
    <td className="py-2 px-3 min-w-[140px]"><p className="font-medium text-slate-800">{r.wallet}</p>{r.mode !== 'Cash' && <p className="text-[11px] text-indigo-600">{r.mode}</p>}</td>
    <td className="py-2 px-3 whitespace-nowrap">
      <span className={`inline-flex items-center gap-1 text-xs font-semibold ${r.direction === 'in' ? 'text-emerald-700' : 'text-rose-700'}`}>
        {r.direction === 'in' ? <ArrowDownLeft size={13} /> : <ArrowUpRight size={13} />}{r.kind}
      </span>
    </td>
    <td className="py-2 px-3 min-w-[130px] text-slate-800" data-testid={`${testId}-row-${i}-whom`}>{r.whom}</td>
    <td className="py-2 px-3 min-w-[200px] text-slate-600 break-words" data-testid={`${testId}-row-${i}-purpose`}>{r.purpose}</td>
    <td className="py-2 px-3 text-right tabular-nums font-semibold text-emerald-700 whitespace-nowrap">{r.direction === 'in' ? formatCurrency(r.amount) : ''}</td>
    <td className="py-2 px-3 text-right tabular-nums font-semibold text-rose-700 whitespace-nowrap">{r.direction === 'out' ? formatCurrency(r.amount) : ''}</td>
    <td className="py-2 px-3 whitespace-nowrap text-xs text-slate-500">{r.ref}</td>
  </tr>
);

const Money = ({ label, value, color }) => (
  <span className="text-xs text-slate-500 whitespace-nowrap">{label} <b className="tabular-nums" style={{ color }}>{formatCurrency(value)}</b></span>
);

export const CashBookSegment = ({ seg, index, recent = false }) => {
  const [open, setOpen] = useState(true);
  const testId = `cash-book-site-${index}`;
  return (
    <section className="rounded-2xl border border-teal-100 bg-white shadow-sm overflow-hidden" data-testid={testId}>
      <button type="button" onClick={() => setOpen(o => !o)} data-testid={`${testId}-toggle`}
        className="w-full flex flex-wrap items-center gap-x-5 gap-y-1 px-4 py-3 text-left bg-gradient-to-r from-teal-50/80 to-white hover:from-teal-50 transition-colors">
        {open ? <ChevronDown size={16} className="text-teal-700" /> : <ChevronRight size={16} className="text-teal-700" />}
        <span className="font-bold text-slate-900" data-testid={`${testId}-name`}>{seg.site}</span>
        {seg.site_status === 'inactive' && <span className="text-[10px] font-bold uppercase rounded-full bg-slate-200 text-slate-600 px-2 py-0.5">Inactive</span>}
        <span className="text-xs text-slate-400">{seg.entries} entries</span>
        <span className="flex flex-wrap gap-x-4 gap-y-1 sm:ml-auto">
          <Money label="Aaya" value={seg.cash_in} color="#047857" /><Money label="Gaya" value={seg.cash_out} color="#be123c" />
          <Money label="Net" value={seg.net_cash} color="#0f766e" />{seg.cheque_in !== 0 && <Money label="Cheque" value={seg.cheque_in} color="#4338ca" />}
        </span>
      </button>
      {open && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead><tr className="border-b border-slate-200 bg-slate-50/70">
              {['Date', 'Wallet / Bank', 'Kya', 'Kisko / Kisse', 'Kis kaam ke liye', 'Aaya', 'Gaya', 'Ref'].map((h, i) => (
                <th key={h} className={`py-2 px-3 text-[10px] font-extrabold uppercase tracking-wider text-teal-800 ${i === 5 || i === 6 ? 'text-right' : 'text-left'}`}>{h}</th>
              ))}
            </tr></thead>
            <tbody>{recentOrder(seg.rows, recent, 'date').map((r, i) => <Row key={`${r.id}-${i}`} r={r} i={i} testId={testId} />)}</tbody>
          </table>
        </div>
      )}
    </section>
  );
};
