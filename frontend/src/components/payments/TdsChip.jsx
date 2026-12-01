import React from 'react';
import { Landmark } from 'lucide-react';

export const KIND_LABEL = { payment: 'Payment', payment_tds: 'Payment + Individual TDS', tds_only: 'Only Individual TDS' };
export const kindOf = entry => entry?.payment_kind || 'payment';
export const hasTds = entry => kindOf(entry) !== 'payment';
export const rupees = value => { const n = Number(value || 0); return `${n < 0 ? '-' : ''}₹${Math.abs(n).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`; };

// The one TDS identity used in the list, ledger, Bank Book and Checking.
export const TdsChip = ({ kind = 'payment_tds', label, testId, className = '' }) => (
  <span data-testid={testId} className={`inline-flex items-center gap-1 rounded-full border border-cyan-300 bg-cyan-50 px-2 py-0.5 text-[10px] font-bold text-cyan-800 whitespace-nowrap ${className}`}>
    <Landmark className="h-3 w-3" />{label || KIND_LABEL[kind] || 'Individual TDS'}
  </span>
);
