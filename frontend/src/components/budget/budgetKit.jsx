import React from 'react';
import { QuickRange, presetRange, RANGE_PRESETS } from '../reports/rangeExportKit';

export const money = v => { const n = Number(v) || 0; return `${n < 0 ? '-' : ''}₹${Math.abs(n).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`; };
export const monthRange = () => presetRange(RANGE_PRESETS.find(p => p.key === 'month'));
export const todayIso = () => presetRange(RANGE_PRESETS.find(p => p.key === 'today'))[0];

const LIGHT = {
  on: { background: '#0f172a', color: '#fff', borderColor: '#0f172a' },
  off: { background: '#fff', color: '#334155', borderColor: '#cbd5e1' },
};

export const BudgetPeriod = ({ from, to, onChange, testId }) => (
  <div className="flex flex-wrap items-center gap-3" data-testid={testId}>
    <QuickRange from={from} to={to} onRange={onChange} look={LIGHT} testId={`${testId}-quick`} />
    <div className="flex flex-wrap items-center gap-2 text-sm font-medium text-slate-600">
      <span>From</span>
      <input type="date" value={from} onChange={e => onChange(e.target.value, to)} data-testid={`${testId}-from`} className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm" />
      <span>To</span>
      <input type="date" value={to} onChange={e => onChange(from, e.target.value)} data-testid={`${testId}-to`} className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm" />
    </div>
    {from > to && <p className="w-full text-sm font-semibold text-red-700" data-testid={`${testId}-error`}>From taarikh, To taarikh se pehle honi chahiye.</p>}
  </div>
);

export const SumTile = ({ label, value, tone = 'slate', sub, testId }) => {
  const tones = { slate: 'border-slate-200 bg-white text-slate-900', amber: 'border-amber-300 bg-amber-50 text-amber-800', teal: 'border-teal-200 bg-teal-50 text-teal-800', red: 'border-red-200 bg-red-50 text-red-700', green: 'border-emerald-200 bg-emerald-50 text-emerald-700' };
  return (
    <div className={`rounded-2xl border px-5 py-4 ${tones[tone]}`} data-testid={testId}>
      <p className="text-xs font-bold uppercase tracking-wider text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-black tabular-nums" data-testid={testId && `${testId}-value`}>{value}</p>
      {sub && <p className="mt-1 text-xs text-slate-500">{sub}</p>}
    </div>
  );
};
