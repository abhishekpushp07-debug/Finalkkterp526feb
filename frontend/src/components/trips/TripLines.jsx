import React from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { Button } from '../ui/button';
import { formatCurrency } from '../../services/api';
import { fieldClass } from '../labour/lrKit';

const unitOf = s => s?.rate_unit || s?.units?.[0] || '';
export const lineAmount = l => (+l.quantity || 0) * (+l.rate || 0);

const Remove = ({ onClick, testId }) => (
  <button type="button" aria-label="Line hatao" onClick={onClick} data-testid={testId}
    className="col-span-2 flex justify-center text-slate-400 transition-colors hover:text-rose-600 sm:col-span-1"><Trash2 className="h-4 w-4" /></button>
);

// Bhaada lines: the transporter's own services (rate list), unit trip / ton / km / din / ghanta from Masters.
export const TripLines = ({ lines, services, onChange, prefix = 'trip', addLabel = 'Bhaada line', locked }) => {
  const byId = Object.fromEntries(services.map(s => [s.item_id, s]));
  const set = (i, patch) => onChange(lines.map((l, j) => (j === i ? { ...l, ...patch } : l)));
  const pick = (i, id) => set(i, { item_id: id, rate: byId[id]?.rate || 0, unit: unitOf(byId[id]) });
  return (
    <div className="space-y-2" data-testid={`${prefix}-lines`}>
      {lines.map((line, i) => (
        <div key={i} className="grid grid-cols-12 items-center gap-2 rounded-xl bg-slate-50 p-2" data-testid={`${prefix}-line-${i}`}>
          <select className={`${fieldClass} col-span-12 sm:col-span-3`} value={line.item_id} onChange={e => pick(i, e.target.value)} data-testid={`${prefix}-line-service-${i}`}>
            {services.map(s => <option key={s.item_id} value={s.item_id}>{s.name}</option>)}</select>
          <select className={`${fieldClass} col-span-4 sm:col-span-2`} value={line.unit} onChange={e => set(i, { unit: e.target.value })} data-testid={`${prefix}-line-unit-${i}`}>
            {(byId[line.item_id]?.units?.length ? byId[line.item_id].units : [line.unit]).map(u => <option key={u} value={u}>{u}</option>)}</select>
          <input type="number" min="0" step="any" placeholder="Matra" className={`${fieldClass} col-span-4 sm:col-span-2`} value={line.quantity}
            onChange={e => set(i, { quantity: e.target.value })} data-testid={`${prefix}-line-qty-${i}`} />
          <input type="number" min="0" step="any" placeholder="Rate" className={`${fieldClass} col-span-4 sm:col-span-2`} value={line.rate}
            onChange={e => set(i, { rate: e.target.value })} data-testid={`${prefix}-line-rate-${i}`} />
          <p className="col-span-10 whitespace-nowrap text-right text-sm font-bold tabular-nums text-slate-800 sm:col-span-2" data-testid={`${prefix}-line-amount-${i}`}>{formatCurrency(lineAmount(line))}</p>
          {!locked && <Remove onClick={() => onChange(lines.filter((_, j) => j !== i))} testId={`${prefix}-line-remove-${i}`} />}
        </div>
      ))}
      {!locked && <Button type="button" variant="outline" size="sm" disabled={!services.length} data-testid={`${prefix}-line-add`}
        onClick={() => onChange([...lines, { item_id: services[0].item_id, unit: unitOf(services[0]), quantity: '', rate: services[0].rate || 0 }])}>
        <Plus className="mr-1 h-3.5 w-3.5" />{addLabel}</Button>}
    </div>
  );
};

// Katauti: diesel / maal humne diya, nuksaan. It lowers his baaki (our diesel was already kharcha).
export const CutLines = ({ cuts, onChange, prefix = 'trip', locked }) => {
  const set = (i, patch) => onChange(cuts.map((c, j) => (j === i ? { ...c, ...patch } : c)));
  return (
    <div className="space-y-2" data-testid={`${prefix}-cuts`}>
      {cuts.map((cut, i) => (
        <div key={i} className="grid grid-cols-12 items-center gap-2 rounded-xl bg-rose-50/60 p-2" data-testid={`${prefix}-cut-${i}`}>
          <input className={`${fieldClass} col-span-12 sm:col-span-7`} maxLength={80} placeholder="Jaise: Diesel humne diya" value={cut.label}
            onChange={e => set(i, { label: e.target.value })} data-testid={`${prefix}-cut-label-${i}`} />
          <input type="number" min="0" step="any" placeholder="Rakam" className={`${fieldClass} col-span-10 sm:col-span-4`} value={cut.amount}
            onChange={e => set(i, { amount: e.target.value })} data-testid={`${prefix}-cut-amount-${i}`} />
          {!locked && <Remove onClick={() => onChange(cuts.filter((_, j) => j !== i))} testId={`${prefix}-cut-remove-${i}`} />}
        </div>
      ))}
      {!locked && <Button type="button" variant="outline" size="sm" onClick={() => onChange([...cuts, { label: '', amount: '' }])} data-testid={`${prefix}-cut-add`}>
        <Plus className="mr-1 h-3.5 w-3.5" />Katauti line</Button>}
    </div>
  );
};
