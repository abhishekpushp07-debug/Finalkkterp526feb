import React from 'react';
import { fieldClass, METHOD_LABEL } from './lrKit';

// One part (hissa) of a deal: its name, its method, and what that method needs.
export const blankPart = () => ({ name: '', method: 'fixed', fixed_amount: '', rates: {} });
export const fromPart = p => ({ name: p.name, method: p.method, fixed_amount: p.fixed_amount ?? '',
  rates: Object.fromEntries((p.rates || []).map(r => [r.item_id, { rate: r.rate, unit: r.unit }])) });
export const partBody = (p, reason) => ({ name: p.name, method: p.method, fixed_amount: p.method === 'fixed' ? +p.fixed_amount || 0 : 0, reason: reason || '',
  rates: p.method === 'fixed' ? [] : Object.entries(p.rates).filter(([, r]) => +r.rate > 0).map(([item_id, r]) => ({ item_id, rate: +r.rate, unit: r.unit || '' })) });
export const partReady = p => p.name.trim().length >= 2 && (p.method !== 'fixed' || +p.fixed_amount > 0);

const label = 'text-xs font-bold text-slate-600';

export const PartFields = ({ part, services, onChange, lockMethod, testId }) => {
  const set = patch => onChange({ ...part, ...patch });
  const setRate = (id, patch) => set({ rates: { ...part.rates, [id]: { ...(part.rates[id] || {}), ...patch } } });
  return (
    <div className="space-y-3 rounded-xl bg-slate-50 p-3" data-testid={testId}>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
        <label className={label}>Hisse ka naam<input className={fieldClass} maxLength={60} placeholder="Plinth tak" value={part.name} onChange={e => set({ name: e.target.value })} data-testid={`${testId}-name`} /></label>
        <label className={label}>Tareeka<select className={fieldClass} disabled={lockMethod} value={part.method} onChange={e => set({ method: e.target.value })} data-testid={`${testId}-method`}>
          {Object.entries(METHOD_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        {part.method === 'fixed' && <label className={label}>Fixed rakam (is hisse ki kul)<input type="number" min="0" step="any" className={fieldClass} value={part.fixed_amount} onChange={e => set({ fixed_amount: e.target.value })} data-testid={`${testId}-fixed`} /></label>}
      </div>
      {lockMethod && <p className="text-xs text-amber-800" data-testid={`${testId}-locked`}>Is hisse me entry ya bill ban chuka hai, isliye tareeka nahi badalta. Naya tareeka chahiye to ise Band karke naya hissa jodiye.</p>}
      {part.method === 'fixed'
        ? <p className="text-xs text-slate-500">Fixed hisse ki entry ₹0 ki hoti hai (haazri aur kaam sirf record). Bill &quot;Fixed deal ki kist&quot; se banta hai, kul Fixed rakam tak.</p>
        : services.length > 0 && (
          <div className="space-y-1.5" data-testid={`${testId}-rates`}>
            <p className="text-xs text-slate-500">Is hisse ke apne rate (zaroori nahi). Khaali chhodne par contractor ki rate list ka rate lagega.</p>
            {services.map(s => (
              <div key={s.item_id} className="grid grid-cols-12 items-center gap-2">
                <span className="col-span-12 truncate text-sm font-semibold text-slate-800 sm:col-span-5">{s.name}</span>
                <input type="number" min="0" step="any" className={`${fieldClass} col-span-7 sm:col-span-4`} placeholder={`Rate list: ${s.rate || 0}`} value={part.rates[s.item_id]?.rate ?? ''}
                  onChange={e => setRate(s.item_id, { rate: e.target.value })} data-testid={`${testId}-rate-${s.item_id}`} />
                {part.method === 'work'
                  ? <select className={`${fieldClass} col-span-5 sm:col-span-3`} value={part.rates[s.item_id]?.unit || s.rate_unit || ''} onChange={e => setRate(s.item_id, { unit: e.target.value })} data-testid={`${testId}-unit-${s.item_id}`}>
                      {(s.units?.length ? s.units : [s.rate_unit || '']).map(u => <option key={u} value={u}>{u}</option>)}</select>
                  : <span className="col-span-5 text-xs text-slate-500 sm:col-span-3">per din</span>}
              </div>
            ))}
          </div>
        )}
    </div>
  );
};
