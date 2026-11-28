import React from 'react';
import { Banknote, Landmark, Split } from 'lucide-react';

const KINDS = [
  { key: 'payment', label: 'Payment', line: 'Poora paisa party ko', icon: Banknote },
  { key: 'payment_tds', label: 'Payment + Individual TDS', line: 'Party ko paisa, aur Individual TDS usi din Govt ko', icon: Split },
  { key: 'tds_only', label: 'Only Individual TDS', line: 'Sirf Individual TDS Govt ko, party ke khate me', icon: Landmark },
];

// Three big choices at the top of the payment form; `locked` = { kind: reason } for kinds this payment cannot take.
export const PaymentKindPicker = ({ value, onChange, locked = {} }) => (
  <div className="glass-card p-4 sm:p-5" data-testid="payment-kind-picker">
    <p className="text-sm font-semibold text-slate-800">Payment kind *</p>
    <p className="text-xs text-slate-500 mb-3">Pehle chuniye paisa kahan gaya; save se pehle badal sakte hain.</p>
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
      {KINDS.map(({ key, label, line, icon: Icon }) => {
        const chosen = value === key;
        const reason = locked[key];
        return (
          <button key={key} type="button" disabled={!!reason} onClick={() => onChange(key)} data-testid={`payment-kind-${key}`} aria-pressed={chosen}
            className={`text-left rounded-xl border-2 p-4 transition-[background-color,border-color,box-shadow,transform] duration-200 ${chosen
              ? 'border-emerald-700 bg-emerald-700 text-white shadow-lg shadow-emerald-900/20'
              : reason ? 'border-slate-200 bg-slate-50 text-slate-400 cursor-not-allowed'
                : 'border-emerald-100 bg-white/80 text-slate-700 hover:border-emerald-400 hover:-translate-y-0.5'}`}>
            <span className={`mb-2 flex h-9 w-9 items-center justify-center rounded-lg ${chosen ? 'bg-white/20' : 'bg-emerald-50 text-emerald-700'}`}>
              <Icon className="h-5 w-5" />
            </span>
            <span className="block font-bold">{label}</span>
            <span className={`block text-xs mt-0.5 ${chosen ? 'text-emerald-50' : 'text-slate-500'}`}>{reason || line}</span>
          </button>
        );
      })}
    </div>
  </div>
);
