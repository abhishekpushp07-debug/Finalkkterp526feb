import React, { useEffect, useState } from 'react';
import axios from '../../services/managedAxios';
import { Label } from '../ui/label';

const fyList = () => { const d = new Date(Date.now() + 330 * 60000); const y = d.getUTCMonth() >= 3 ? d.getUTCFullYear() : d.getUTCFullYear() - 1;
  return [y + 1, y, y - 1, y - 2].map(v => `${v}-${String(v + 1).slice(2)}`); };
let officesCache = null;
let officesToken = null;
// The cache belongs to one signed-in company: a new sign-in (another company) reads the offices again.
const loadOffices = () => {
  const token = localStorage.getItem('token');
  if (token !== officesToken) { officesToken = token; officesCache = null; }
  return (officesCache ||= axios.get('/api/parties', { params: { party_type: 'tax_office' } }).then(r => r.data?.data || []).catch(() => { officesCache = null; return []; }));
};

// /payments/new?tax=income_tax|gst (from Tax Office): the office and the Tax Payment type come chosen.
export const useTaxPrefill = (tax, setFormData) => {
  useEffect(() => {
    if (!tax) return;
    loadOffices().then(list => { const o = list.find(x => x.tax_head === tax);
      if (o) setFormData(prev => ({ ...prev, payment_type: 'tax_payment', party_type: 'tax_office', party_id: o.id, party_name: o.name, payment_kind: 'payment' })); });
  }, [tax, setFormData]);
};

// Owner 1E.3: Income Tax = FY (2026-27); GST = month (2027-01). Challan / UTR goes in the reference box.
export const TaxPeriodField = ({ partyId, value, onChange }) => {
  const [head, setHead] = useState('');
  useEffect(() => { loadOffices().then(list => setHead(list.find(o => o.id === partyId)?.tax_head || '')); }, [partyId]);
  if (!head) return null;
  return (
    <div className="space-y-2 md:col-span-2 rounded-xl border border-emerald-200 bg-emerald-50/60 p-4" data-testid="tax-period-box">
      <Label>{head === 'gst' ? 'GST ka mahina *' : 'Income Tax ka FY *'}</Label>
      {head === 'gst'
        ? <input type="month" value={value} onChange={e => onChange(e.target.value)} className="block rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm" data-testid="tax-period-month" />
        : <select value={value} onChange={e => onChange(e.target.value)} className="block rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm" data-testid="tax-period-fy">
          <option value="">FY chuniye</option>{fyList().map(f => <option key={f} value={f}>{f}</option>)}</select>}
      <p className="text-xs text-emerald-900">Tax payment = kharcha "Tax" isi payment date par (Checking jaise har entry). Neeche Challan / UTR zaroor likhiye.</p>
    </div>
  );
};
