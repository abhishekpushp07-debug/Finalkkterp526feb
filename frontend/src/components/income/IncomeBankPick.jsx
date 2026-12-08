import React, { useEffect, useState } from 'react';
import axios from '../../services/managedAxios';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';

// Tax Office "Refund darj karo" opens the form with these filled (owner plan 1E.4: refund = Other income, from the office).
export const REFUND_FROM = {
  income_tax: { income_source: 'Income Tax Refund', received_from: 'Income Tax (TDS)', payment_mode: 'bank' },
  gst: { income_source: 'GST Refund', received_from: 'GST', payment_mode: 'bank' },
};
export const isRefund = source => source === 'Income Tax Refund' || source === 'GST Refund';

// Bank money of an income entry lands in one company bank, so the Bank Book shows it. Only bank name + last 4 digits (no Bank Master needed).
export const IncomeBankPick = ({ value, onChange }) => {
  const [banks, setBanks] = useState([]);
  useEffect(() => { axios.get('/api/other-income/banks').then(r => setBanks(r.data?.banks || [])).catch(() => setBanks([])); }, []);
  return (
    <div className="col-span-2"><label className="text-xs text-slate-500">Company bank (paisa kis bank mein aaya) *</label>
      <Select value={value || 'none'} onValueChange={v => onChange(v === 'none' ? '' : v)}>
        <SelectTrigger data-testid="oi-bank-account"><SelectValue placeholder="Bank chuniye" /></SelectTrigger>
        <SelectContent><SelectItem value="none">Bank chuniye</SelectItem>{banks.map(b => (
          <SelectItem key={b.id} value={b.id}>{b.bank_name}{b.last4 ? ` · a/c ••${b.last4}` : ''}</SelectItem>))}</SelectContent>
      </Select></div>
  );
};

const fyList = () => { const d = new Date(Date.now() + 330 * 60000); const y = d.getUTCMonth() >= 3 ? d.getUTCFullYear() : d.getUTCFullYear() - 1;
  return [y, y - 1, y - 2, y - 3, y - 4].map(v => `${v}-${String(v + 1).slice(2)}`); };

// A refund says which FY it belongs to, so Tax Office closes that year's refund.
export const RefundFyPick = ({ value, onChange }) => (
  <div><label className="text-xs text-slate-500">Refund kis FY ka hai *</label>
    <select value={value} onChange={e => onChange(e.target.value)} className="block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm" data-testid="oi-refund-fy">
      <option value="">FY chuniye</option>{fyList().map(f => <option key={f} value={f}>{f}</option>)}</select></div>
);
