import React from 'react';
import { formatCurrency } from '../../services/api';

const TILES = [
  ['cash_in', 'Cash aaya', '#059669'], ['cash_out', 'Cash gaya', '#e11d48'], ['net_cash', 'Net cash', '#0f766e'],
  ['cheque_in', 'Cheque / bank aaya', '#4f46e5'], ['transfers', 'Transfers', '#d97706'], ['opening', 'Opening (wallets)', '#475569'],
  ['closing', 'Closing (wallets)', '#0f172a'],
];

export const CashBookTiles = ({ summary }) => (
  <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3" data-testid="cash-book-tiles">
    {TILES.map(([key, label, color], i) => (
      <div key={key} className="rounded-xl border bg-white px-3 py-2.5 shadow-sm animate-slide-in" style={{ borderColor: `${color}33`, animationDelay: `${i * 40}ms` }}
        data-testid={`cash-book-tile-${key}`}>
        <p className="text-[10px] font-extrabold uppercase tracking-wider" style={{ color }}>{label}</p>
        <p className="text-base font-black tabular-nums text-slate-900 mt-0.5">{summary[key] == null ? '—' : formatCurrency(summary[key])}</p>
        {key === 'transfers' && <p className="text-[10px] text-slate-500">{summary.transfer_count} transfer · kharch nahi</p>}
      </div>
    ))}
  </div>
);
