// Owner 9 Dec: a Time Extension cut is a penalty (kharcha, never back) or held back by the department (like retention).
import React from 'react';
import { Input } from '../ui/input';

const CHOICES = [['penalty', 'Penalty (wapas nahi aayega)', 'Kharcha isi tareekh par'], ['held', 'Rok liya (wapas aayega)', 'Kharcha nahi; wapas aaye us din income']];

export const TimeExtensionChoice = ({ form, set }) => {
  if (!(Number(form.time_extension_charge) > 0)) return null;
  const basis = form.time_extension_basis || 'penalty';
  return (
    <section className="mb-5 rounded-xl border border-slate-200 bg-white/70 p-4 space-y-3" data-testid="receipt-te-choice">
      <h3 className="text-sm font-bold text-slate-700">Time Extension: kaisa kata?</h3>
      <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Time Extension">
        {CHOICES.map(([key, label, note]) => (
          <button key={key} type="button" role="radio" aria-checked={basis === key} onClick={() => set({ time_extension_basis: key, ...(key === 'penalty' ? { time_extension_due_date: '' } : {}) })}
            data-testid={`receipt-te-${key}`}
            className={`rounded-xl border px-3 py-2 text-left text-xs transition-colors duration-150 ${basis === key ? 'border-emerald-600 bg-emerald-600 text-white' : 'border-slate-300 bg-white text-slate-800 hover:bg-slate-50'}`}>
            <span className="block font-bold">{label}</span><span className="block opacity-80">{note}</span>
          </button>
        ))}
      </div>
      {basis === 'held' && (
        <label className="block max-w-xs space-y-1 text-xs text-slate-600">Wapsi ki tareekh (pata nahi to khaali chhodiye)
          <Input type="date" value={form.time_extension_due_date || ''} onChange={e => set({ time_extension_due_date: e.target.value })} data-testid="receipt-te-due-date" />
        </label>
      )}
    </section>
  );
};
