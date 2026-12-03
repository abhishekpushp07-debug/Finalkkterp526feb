import React from 'react';
import { fieldClass } from '../lrKit';
import { isRate, KIND_LABEL } from './scKit';

export const blankLine = kind => ({ kind, item_id: '', unit: '', rate: '', from_date: '' });
export const lineReady = l => l.item_id && isRate(l.rate) && (l.kind !== 'work' || l.unit);
export const lineBody = l => ({ kind: l.kind, item_id: l.item_id, unit: l.kind === 'work' ? l.unit : '', rate: Number(l.rate), ...(l.from_date ? { from_date: l.from_date } : {}) });

// One rate line: Kaam rate = service x unit x rate; Haazri rate = service x Rs / din. Service = this contractor's services.
export const RateLineFields = ({ line, services, onChange, testId }) => {
  const service = services.find(s => s.item_id === line.item_id);
  const units = service?.units?.length ? service.units : service?.rate_unit ? [service.rate_unit] : [];
  const set = patch => onChange({ ...line, ...patch });
  const pick = id => {
    const s = services.find(x => x.item_id === id);
    set({ item_id: id, unit: line.kind === 'work' ? (s?.units?.[0] || s?.rate_unit || '') : '' });
  };
  return (
    <div className="grid gap-2 sm:grid-cols-[150px_1fr_110px_120px_150px]" data-testid={testId}>
      <select className={fieldClass} value={line.kind} onChange={e => onChange({ ...blankLine(e.target.value), item_id: line.item_id, rate: line.rate, from_date: line.from_date, unit: e.target.value === 'work' ? (units[0] || '') : '' })} data-testid={`${testId}-kind`}>
        {Object.entries(KIND_LABEL).map(([k, label]) => <option key={k} value={k}>{label}</option>)}</select>
      <select className={fieldClass} value={line.item_id} onChange={e => pick(e.target.value)} data-testid={`${testId}-service`}>
        <option value="">Service chuniye</option>{services.map(s => <option key={s.item_id} value={s.item_id}>{s.name}</option>)}</select>
      {line.kind === 'work'
        ? <select className={fieldClass} value={line.unit} onChange={e => set({ unit: e.target.value })} disabled={!units.length} data-testid={`${testId}-unit`}>
            {!units.length && <option value="">Unit</option>}{units.map(u => <option key={u} value={u}>{u}</option>)}</select>
        : <span className="flex h-10 items-center rounded-lg bg-slate-100 px-3 text-sm text-slate-600" data-testid={`${testId}-unit`}>/ din</span>}
      <input className={fieldClass} inputMode="decimal" placeholder="Rate ₹" value={line.rate} onChange={e => set({ rate: e.target.value })} data-testid={`${testId}-rate`} />
      <input type="date" className={fieldClass} title="Rate kab se (khali = subcontract ki shuruaat)" value={line.from_date} onChange={e => set({ from_date: e.target.value })} data-testid={`${testId}-from`} />
    </div>
  );
};
