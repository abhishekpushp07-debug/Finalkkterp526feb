import React from 'react';
import { Input } from './ui/input';
import { Label } from './ui/label';

export const LoanPaymentSplit = ({ value, onChange }) => {
  const setPart = (field, text) => {
    const next = { ...value, [field]: text === '' ? '' : Number(text) };
    next.amount = Math.round(((Number(next.loan_allocation_principal) || 0)
      + (Number(next.loan_allocation_interest) || 0)) * 100) / 100;
    onChange(next);
  };
  return (
    <div data-testid="loan-payment-split" className="grid min-w-0 grid-cols-1 sm:grid-cols-2 gap-4 mb-5">
      <div className="space-y-2 min-w-0">
        <Label htmlFor="loan-principal-part">Principal repayment</Label>
        <Input id="loan-principal-part" data-testid="loan-payment-principal" type="number" min="0" step="0.01" required
          value={value.loan_allocation_principal ?? ''} onChange={e => setPart('loan_allocation_principal', e.target.value)} />
      </div>
      <div className="space-y-2 min-w-0">
        <Label htmlFor="loan-interest-part">Interest payment</Label>
        <Input id="loan-interest-part" data-testid="loan-payment-interest" type="number" min="0" step="0.01" required
          value={value.loan_allocation_interest ?? ''} onChange={e => setPart('loan_allocation_interest', e.target.value)} />
      </div>
    </div>
  );
};