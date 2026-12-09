import React from 'react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';

// Phase 2.1: a payment to a non-supplier individual says what it is. Supplier, lender and staff keep their own flows.
export const purposeApplies = partyType => !!partyType && !['supplier', 'lender', 'staff', 'tax_office'].includes(partyType);
const PURPOSES = [
  { key: 'payment', title: 'Payment', note: 'Kaam / bill ke liye' },
  { key: 'advance', title: 'Advance', note: 'Bill se pehle diya' },
  { key: 'deposit', title: 'Jama', note: 'Wapas milega' },
];
export const DEPOSIT_KINDS = [['security', 'Security'], ['emd', 'EMD'], ['rent_deposit', 'Kiraye ka jama'], ['other', 'Doosra jama']];

// Plan 10 Dec pocket 4: EMD / Security need their expected return date; Kiraya / Doosra may leave it empty.
export const needsReturnDate = form => form.payment_purpose === 'deposit' && ['security', 'emd'].includes(form.deposit_kind) && !form.expected_return_date;

export const PaymentPurposePick = ({ value = 'payment', depositKind = '', returnDate, minDate, onChange, testId = 'payment-purpose', className = '' }) => (
  <div className={className} data-testid={testId}>
    <p className="text-xs text-slate-500 mb-1">Payment ka prakar *</p>
    <div className="grid grid-cols-3 gap-2" role="radiogroup">
      {PURPOSES.map(p => (
        <button key={p.key} type="button" role="radio" aria-checked={value === p.key} data-testid={`${testId}-${p.key}`}
          onClick={() => onChange({ payment_purpose: p.key, deposit_kind: p.key === 'deposit' ? depositKind : '' })}
          className={`rounded-xl border px-3 py-2 text-left transition-[border-color,background-color] duration-150 ${value === p.key ? 'border-emerald-600 bg-emerald-50 ring-1 ring-emerald-200' : 'border-slate-200 bg-white hover:border-slate-300'}`}>
          <span className="block text-sm font-semibold text-slate-800">{p.title}</span>
          <span className="block text-[11px] text-slate-500">{p.note}</span>
        </button>
      ))}
    </div>
    {value === 'deposit' && (
      <div className="mt-2">
        <p className="text-xs text-slate-500 mb-1">Jama kis cheez ka *</p>
        <Select value={depositKind} onValueChange={v => onChange({ payment_purpose: 'deposit', deposit_kind: v })}>
          <SelectTrigger data-testid={`${testId}-deposit-kind`}><SelectValue placeholder="Chuniye..." /></SelectTrigger>
          <SelectContent>{DEPOSIT_KINDS.map(([k, label]) => <SelectItem key={k} value={k} data-testid={`${testId}-deposit-kind-option-${k}`}>{label}</SelectItem>)}</SelectContent>
        </Select>
        {returnDate !== undefined && (
          <div className="mt-2">
            <p className="text-xs text-slate-500 mb-1">Wapsi ki ummeed ki tareekh{['security', 'emd'].includes(depositKind) ? ' *' : ' (optional)'}</p>
            <input type="date" min={minDate || undefined} value={returnDate || ''} onChange={e => onChange({ expected_return_date: e.target.value })}
              className="h-9 w-full rounded-md border border-slate-200 px-3 text-sm" data-testid={`${testId}-return-date`} />
            <p className="mt-0.5 text-[11px] text-slate-500">Sirf jaankari: tareekh nikalne par Jama Book aur Dashboard par overdue dikhega; kharcha nahi badalta.</p>
          </div>
        )}
      </div>
    )}
    <p className="mt-1 text-[11px] text-slate-500" data-testid={`${testId}-note`}>
      Teeno usi din kharcha hain. Advance aur Jama alag list mein bhi dikhte hain{value === 'deposit' ? '; Jama wapas aane par usi din minus hoga' : ''}.
    </p>
  </div>
);

// Fields to send: a plain payment for types that keep their own flows.
export const purposePayload = (partyType, form) => purposeApplies(partyType)
  ? { payment_purpose: form.payment_purpose || 'payment', deposit_kind: form.payment_purpose === 'deposit' ? (form.deposit_kind || null) : null,
    ...(form.expected_return_date !== undefined && form.payment_purpose === 'deposit' ? { expected_return_date: form.expected_return_date || null } : {}) }
  : { payment_purpose: 'payment', deposit_kind: null };

export const purposeText = p => p.source_module === 'deposit_refund' ? 'Jama wapas'
  : p.payment_purpose === 'advance' ? 'Advance'
  : p.payment_purpose === 'deposit' ? `Jama · ${(DEPOSIT_KINDS.find(([k]) => k === p.deposit_kind) || [null, 'wapas milega'])[1]}` : '';

// Payments list: only the Advance or only the Jama payments.
export const PaymentPurposeFilter = ({ value = '', onChange }) => (
  <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Payment ka prakar" data-testid="filter-payment-purpose">
    {[['', 'Sab prakar'], ['advance', 'Advance'], ['deposit', 'Jama (wapas milega)']].map(([key, label]) => (
      <button key={key || 'all'} type="button" onClick={() => onChange(key)} aria-pressed={value === key} data-testid={`filter-purpose-${key || 'all'}`}
        className={`rounded-full px-3 py-1 text-[11px] font-bold transition-[background-color,color] duration-150 ${value === key ? 'bg-emerald-700 text-white' : 'bg-slate-100 text-slate-600 hover:bg-emerald-50 hover:text-emerald-800'}`}>
        {label}
      </button>
    ))}
  </div>
);
