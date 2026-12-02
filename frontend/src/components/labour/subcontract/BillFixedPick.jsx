import React from 'react';
import { formatCurrency } from '../../../services/api';
import { fieldClass } from '../lrKit';

export const partKey = (thekaId, milestoneId) => `${thekaId}:${milestoneId || 'kist'}`;

const Row = ({ label, sub, left, value, onChange, testId }) => (
  <div className="grid grid-cols-[1fr_130px_auto] items-center gap-2 text-xs" data-testid={testId}>
    <span className="min-w-0"><b className="text-slate-800">{label}</b><span className="block text-slate-500">{sub}</span></span>
    <input className={fieldClass} inputMode="decimal" placeholder="₹ is bill me" value={value} onChange={e => onChange(e.target.value)} disabled={left <= 0} data-testid={`${testId}-amount`} />
    <button type="button" className="text-xs font-semibold text-amber-700 underline-offset-2 hover:underline disabled:text-slate-300" disabled={left <= 0} onClick={() => onChange(String(left))} data-testid={`${testId}-full`}>Poora</button>
  </div>
);

// Fixed of one theka: each milestone (poora ya thoda) and the kist part; never more than what is left.
export const BillFixedPick = ({ theka, parts, onChange }) => {
  const f = theka.fixed;
  if (!f) return null;
  const set = (key, v) => onChange({ ...parts, [key]: v });
  return (
    <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50/60 p-3" data-testid={`scb-fixed-${theka.id}`}>
      <p className="text-xs font-bold text-slate-700">Fixed {formatCurrency(f.amount)} · ab tak bill {formatCurrency(f.billed)}</p>
      {f.milestones.map(m => <Row key={m.id} label={`${m.name} ${m.percent}%`} sub={`${formatCurrency(m.amount)} · bill ${formatCurrency(m.billed)} · baaki ${formatCurrency(m.left)}`}
        left={m.left} value={parts[partKey(theka.id, m.id)] || ''} onChange={v => set(partKey(theka.id, m.id), v)} testId={`scb-ms-${m.id}`} />)}
      {f.kist.total > 0 && <Row label="Kist" sub={`${formatCurrency(f.kist.total)} · bill ${formatCurrency(f.kist.billed)} · baaki ${formatCurrency(f.kist.left)}`}
        left={f.kist.left} value={parts[partKey(theka.id)] || ''} onChange={v => set(partKey(theka.id), v)} testId={`scb-kist-${theka.id}`} />}
    </div>
  );
};
