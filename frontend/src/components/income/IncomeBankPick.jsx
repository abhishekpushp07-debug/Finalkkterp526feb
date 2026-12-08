import React, { useEffect, useState } from 'react';
import { bankAPI } from '../../services/api';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';

// Tax Office "Refund darj karo" opens the form with these filled (owner plan 1E.4: refund = Other income, from the office).
export const REFUND_FROM = {
  income_tax: { income_source: 'Income Tax Refund', received_from: 'Income Tax (TDS)', payment_mode: 'bank' },
  gst: { income_source: 'GST Refund', received_from: 'GST', payment_mode: 'bank' },
};

// Bank money of an income entry lands in one company bank, so the Bank Book shows it.
export const IncomeBankPick = ({ value, onChange }) => {
  const [banks, setBanks] = useState([]);
  useEffect(() => { bankAPI.getBankAccounts().then(r => setBanks((r.data?.accounts || []).filter(b => b.status === 'active'))).catch(() => setBanks([])); }, []);
  return (
    <div className="col-span-2"><label className="text-xs text-slate-500">Company bank (paisa kis bank mein aaya) *</label>
      <Select value={value || 'none'} onValueChange={v => onChange(v === 'none' ? '' : v)}>
        <SelectTrigger data-testid="oi-bank-account"><SelectValue placeholder="Bank chuniye" /></SelectTrigger>
        <SelectContent><SelectItem value="none">Bank chuniye</SelectItem>{banks.map(b => (
          <SelectItem key={b.id} value={b.id}>{b.bank_name}{b.account_no ? ` · a/c ••${String(b.account_no).slice(-4)}` : ''}</SelectItem>))}</SelectContent>
      </Select></div>
  );
};
