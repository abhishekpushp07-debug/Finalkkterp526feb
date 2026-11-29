// Lines of the "Deposit Salary TDS" box: one row per staff slip, ticked whole. A slip still in Checking is shown but cannot be ticked.
import React from 'react';
import { inr } from '../reports/reportFormat';

export const SalaryTdsPendingList = ({ lines, picked, onToggle, onAll }) => {
  const free = lines.filter(l => !l.blocked);
  const all = free.length > 0 && free.every(l => picked.has(l.slip_id));
  if (!lines.length) return <p className="rounded-2xl bg-slate-50 px-4 py-6 text-center text-sm text-slate-500" data-testid="salary-tds-none">Is mahine ka koi Salary TDS jama karna baaki nahi.</p>;
  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200" data-testid="salary-tds-lines">
      <label className="flex cursor-pointer items-center gap-3 border-b border-slate-200 bg-slate-50 px-3 py-2.5 text-xs font-bold text-slate-700">
        <input type="checkbox" className="h-4 w-4 accent-[#0B3B4A]" checked={all} disabled={!free.length} onChange={() => onAll(!all)} data-testid="salary-tds-select-all" />
        Select all <span className="font-normal text-slate-500">({free.length} of {lines.length} can be deposited)</span>
      </label>
      <ul className="max-h-[32dvh] divide-y divide-slate-100 overflow-y-auto">
        {lines.map(l => (
          <li key={l.slip_id}>
            <label className={`flex items-center gap-3 px-3 py-2.5 ${l.blocked ? 'cursor-not-allowed bg-amber-50/60' : 'cursor-pointer hover:bg-cyan-50/50'}`}>
              <input type="checkbox" className="h-4 w-4 shrink-0 accent-[#0B3B4A]" checked={picked.has(l.slip_id)} disabled={!!l.blocked}
                onChange={() => onToggle(l.slip_id)} data-testid={`salary-tds-line-${l.slip_id}`} />
              <span className="min-w-0 flex-1">
                <b className="block truncate text-sm text-slate-900">{l.staff_name}</b>
                <span className="block truncate text-[11px] text-slate-500">{l.month_label}{l.site ? ` · ${l.site}` : ''}{l.designation ? ` · ${l.designation}` : ''}</span>
                {l.blocked && <span className="block text-[11px] font-semibold text-amber-700" data-testid={`salary-tds-blocked-${l.slip_id}`}>{l.blocked}</span>}
              </span>
              <span className="shrink-0 text-sm font-bold tabular-nums text-slate-900">{inr(l.amount)}</span>
            </label>
          </li>
        ))}
      </ul>
    </div>
  );
};
