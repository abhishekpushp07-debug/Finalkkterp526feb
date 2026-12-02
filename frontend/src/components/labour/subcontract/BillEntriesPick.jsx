import React from 'react';
import { formatCurrency, formatDate } from '../../../services/api';

const lineText = e => [...(e.attendance || []).map(l => `${l.item_name} ${l.count}${l.day_type === 'half' ? ' (aadha)' : ''}`),
  ...(e.work || []).map(l => `${l.item_name} ${l.quantity} ${l.unit || ''}`)].join(' · ');

// One theka's open entries on the bill screen (tick to bill). Entries already on this bill (edit) come ticked.
export const BillEntriesPick = ({ theka, picked, onToggle, onAll }) => {
  const all = theka.entries.length > 0 && theka.entries.every(e => picked.has(e.id));
  if (!theka.entries.length) return <p className="text-xs text-slate-500" data-testid={`scb-no-entries-${theka.id}`}>Bina bill ki koi entry nahi.</p>;
  return (
    <div className="space-y-1" data-testid={`scb-entries-${theka.id}`}>
      <button type="button" className="text-xs font-semibold text-amber-700 underline-offset-2 hover:underline" onClick={() => onAll(theka.entries.map(e => e.id), !all)} data-testid={`scb-entries-all-${theka.id}`}>
        {all ? 'Sab hatao' : `Sab chuno (${theka.entries.length})`}</button>
      <div className="max-h-56 divide-y divide-slate-100 overflow-y-auto rounded-lg border border-slate-200">
        {theka.entries.map(e => (
          <label key={e.id} className="flex cursor-pointer items-start gap-2 px-3 py-2 text-xs transition-colors hover:bg-amber-50/60" data-testid={`scb-entry-${e.id}`}>
            <input type="checkbox" className="mt-0.5 h-4 w-4 accent-amber-600" checked={picked.has(e.id)} onChange={() => onToggle(e.id)} data-testid={`scb-entry-check-${e.id}`} />
            <span className="min-w-0 flex-1"><b className="text-slate-800">{e.entry_no}</b> · {formatDate(e.entry_date)}<span className="block truncate text-slate-500">{lineText(e)}</span></span>
            <span className="whitespace-nowrap font-bold tabular-nums text-slate-900">{formatCurrency(e.total_amount)}</span>
          </label>
        ))}
      </div>
    </div>
  );
};
