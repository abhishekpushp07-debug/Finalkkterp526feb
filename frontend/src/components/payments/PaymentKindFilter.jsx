import React from 'react';
import { KIND_LABEL } from './TdsChip';

const CHOICES = [['', 'All kinds'], ...Object.entries(KIND_LABEL)];

// One-tap kind filter on the Payments list; '' = every kind.
export const PaymentKindFilter = ({ value = '', onChange }) => (
  <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Payment kind" data-testid="filter-payment-kind">
    {CHOICES.map(([key, label]) => {
      const on = value === key;
      return (
        <button key={key || 'all'} type="button" onClick={() => onChange(key)} aria-pressed={on} data-testid={`filter-kind-${key || 'all'}`}
          className={`rounded-full px-3 py-1 text-[11px] font-bold transition-[background-color,color,box-shadow] duration-150 ${on
            ? 'bg-cyan-700 text-white shadow-sm shadow-cyan-900/20' : 'bg-slate-100 text-slate-600 hover:bg-cyan-50 hover:text-cyan-800'}`}>
          {label}
        </button>
      );
    })}
  </div>
);
