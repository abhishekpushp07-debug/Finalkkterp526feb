import React from 'react';
import { formatCurrency } from '../../services/api';

const TILES = [
  ['cash_in', 'Cash aaya', '#059669'], ['cash_out', 'Cash gaya', '#e11d48'], ['net_cash', 'Net cash', '#0f766e'],
  ['cheque_in', 'Cheque / bank aaya', '#4f46e5'], ['transfers', 'Transfers', '#d97706'], ['opening', 'Opening (wallets)', '#475569'],
  ['closing', 'Closing (wallets)', '#0f172a'],
];

export const CashBookTiles = ({ summary }) => (
  <div className="gap-3" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))' }} data-testid="cash-book-tiles">
    {TILES.map(([key, label, color], i) => (
      <div key={key} className="rounded-xl border bg-white px-3 py-2.5 shadow-sm animate-slide-in" style={{ borderColor: `${color}33`, animationDelay: `${i * 40}ms` }}
        data-testid={`cash-book-tile-${key}`}>
        <p className="text-[10px] font-extrabold uppercase tracking-wider" style={{ color }}>{label}</p>
        <p className="text-base font-black tabular-nums text-slate-900 mt-0.5">{summary[key] == null ? '—' : formatCurrency(summary[key])}</p>
        {key === 'transfers' && <p className="text-[10px] text-slate-500">{summary.transfer_count} transfer · kharch nahi</p>}
        {(key === 'opening' || key === 'closing') && summary[`disabled_${key}`] != null && <p className="text-[10px] text-slate-500" data-testid={`cash-book-disabled-${key}`}>
          Disabled wallets: {formatCurrency(summary[`disabled_${key}`])} (not in total)</p>}
      </div>
    ))}
  </div>
);
