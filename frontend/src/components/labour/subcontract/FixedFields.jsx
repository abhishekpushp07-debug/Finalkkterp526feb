import React from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { formatCurrency } from '../../../services/api';
import { Button } from '../../ui/button';
import { fieldClass } from '../lrKit';
import { isRate } from './scKit';

export const blankFixed = () => ({ on: false, amount: '', milestones: [] });
export const fromFixed = fixed => (fixed ? { on: true, amount: String(fixed.amount || ''), milestones: (fixed.milestones || []).map(m => ({ id: m.id, name: m.name, percent: String(m.percent) })) } : blankFixed());
export const fixedBody = f => (f.on ? { amount: Number(f.amount || 0), milestones: f.milestones.map(m => ({ ...(m.id ? { id: m.id } : {}), name: m.name.trim(), percent: Number(m.percent) })) } : null);
const total = f => f.milestones.reduce((sum, m) => sum + (Number(m.percent) || 0), 0);
export const fixedProblem = f => {
  if (!f.on) return '';
  if (!(Number(f.amount) > 0)) return 'Fixed rakam likhiye';
  if (!isRate(f.amount)) return 'Fixed rakam paise tak likhiye (point ke baad 2 ank)';
  if (f.milestones.some(m => m.name.trim().length < 2 || !(Number(m.percent) > 0) || Number(m.percent) > 100)) return 'Har milestone ka naam aur % (0 se 100) likhiye';
  if (total(f) > 100.0001) return 'Milestones ka jod 100% se zyada hai';
  return '';
};

// Fixed rakam + milestones (naam + %). Sab optional: Fixed bina milestone bhi chalta hai (bill kist se).
export const FixedFields = ({ value, onChange }) => {
  const set = patch => onChange({ ...value, ...patch });
  const setRow = (i, patch) => set({ milestones: value.milestones.map((m, j) => (j === i ? { ...m, ...patch } : m)) });
  const sum = total(value);
  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-3" data-testid="sc-fixed-fields">
      <label className="flex items-center gap-2 text-sm font-bold text-slate-800">
        <input type="checkbox" className="h-4 w-4 accent-amber-600" checked={value.on} onChange={e => set({ on: e.target.checked })} data-testid="sc-fixed-on" />Fixed rakam
      </label>
      {value.on && <div className="mt-3 space-y-3">
        <label className="block text-xs font-bold text-slate-600">Kul Fixed rakam (₹)
          <input className={fieldClass} inputMode="decimal" value={value.amount} onChange={e => set({ amount: e.target.value })} data-testid="sc-fixed-amount" /></label>
        <div className="space-y-2">
          <p className="text-xs font-bold text-slate-600">Milestones (optional) · jod {sum.toLocaleString('en-IN', { maximumFractionDigits: 2 })}%</p>
          {value.milestones.map((m, i) => (
            <div key={m.id || i} className="grid grid-cols-[1fr_90px_auto] items-center gap-2 sm:grid-cols-[1fr_100px_150px_auto]">
              <input className={fieldClass} maxLength={60} placeholder="Jaise Khudai" value={m.name} onChange={e => setRow(i, { name: e.target.value })} data-testid={`sc-ms-name-${i}`} />
              <input className={fieldClass} inputMode="decimal" placeholder="%" value={m.percent} onChange={e => setRow(i, { percent: e.target.value })} data-testid={`sc-ms-percent-${i}`} />
              <span className="hidden text-right text-xs font-semibold text-slate-600 sm:block" data-testid={`sc-ms-amount-${i}`}>{formatCurrency((Number(value.amount) || 0) * (Number(m.percent) || 0) / 100)}</span>
              <button type="button" aria-label="Milestone hatao" className="text-slate-400 transition-colors hover:text-rose-600" onClick={() => set({ milestones: value.milestones.filter((_, j) => j !== i) })} data-testid={`sc-ms-remove-${i}`}><Trash2 className="h-4 w-4" /></button>
            </div>
          ))}
          <Button type="button" variant="outline" size="sm" onClick={() => set({ milestones: [...value.milestones, { name: '', percent: '' }] })} data-testid="sc-ms-add"><Plus className="mr-1 h-3.5 w-3.5" />Milestone jodo</Button>
        </div>
      </div>}
    </div>
  );
};
