import React, { useState } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../../services/managedAxios';
import { Button } from '../../ui/button';
import { errText, fieldClass } from '../lrKit';

const data = promise => promise.then(r => r.data);
const BASE = '/api/labour-register/subcontracts';

export const scApi = {
  site: siteId => data(axios.get(`${BASE}/site/${siteId}`)),
  party: partyId => data(axios.get(BASE, { params: { party_id: partyId } })),
  create: body => data(axios.post(BASE, body)),
  edit: (id, body) => data(axios.put(`${BASE}/${id}`, body)),
  remove: (id, reason) => data(axios.post(`${BASE}/${id}/delete`, { reason })),
  addLine: (id, body) => data(axios.post(`${BASE}/${id}/lines`, body)),
  changeLine: (id, lineId, body) => data(axios.put(`${BASE}/${id}/lines/${lineId}`, body)),
  removeLine: (id, lineId, reason) => data(axios.post(`${BASE}/${id}/lines/${lineId}/remove`, { reason })),
  createDeal: body => data(axios.post(`${BASE}/deals`, body)),
  editDeal: (id, body) => data(axios.put(`${BASE}/deals/${id}`, body)),
  removeDeal: (id, reason) => data(axios.post(`${BASE}/deals/${id}/delete`, { reason })),
  moveEntries: (id, body) => data(axios.post(`${BASE}/deals/${id}/move-entries`, body)),
  wpPlan: siteId => data(axios.get('/api/masters/site-works/wp-sync', { params: { site_id: siteId } })),
};

const BILLS = '/api/labour-register/subcontract-bills';
export const billApi = {
  billable: (siteId, partyId, billId, dealId) => data(axios.get(`${BILLS}/billable`, { params: { site_id: siteId, party_id: partyId, bill_id: billId || undefined, deal_id: dealId || undefined } })),
  preview: (body, billId) => data(axios.post(`${BILLS}/preview`, body, { params: { bill_id: billId || undefined } })),
  save: (body, billId) => data(billId ? axios.put(`${BILLS}/${billId}`, body) : axios.post(BILLS, body)),
  bill: billId => data(axios.get(`/api/bills/${billId}`)).then(d => d.bill),
  release: (billId, body) => data(axios.post(`/api/supplier-settlements/bills/${billId}/retention`, body)),
  repricePreview: (thekaId, fromDate) => data(axios.get(`${BASE}/${thekaId}/reprice`, { params: { from_date: fromDate || undefined } })),
  reprice: (thekaId, body) => data(axios.post(`${BASE}/${thekaId}/reprice`, body)),
};

export const KIND_LABEL = { work: 'Kaam rate', attendance: 'Haazri rate' };
export const OVER_LABEL = { warn: 'Chetavni', block: 'Rokna', none: 'Kuch nahi' };
export const today = () => new Date(Date.now() + 5.5 * 3600 * 1000).toISOString().slice(0, 10);
export const isRate = text => text !== '' && /^\d+(\.\d{1,2})?$/.test(String(text).trim());

// A confirm box with a required reason (Band / Chalu / Hatao / Delete). run(reason) returns the API promise.
export const ReasonBox = ({ text, confirm, run, onDone, onClose, testId, tone = 'amber' }) => {
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const go = async () => {
    setBusy(true);
    try { const res = await run(reason.trim()); toast.success(res.message || 'Ho gaya'); onDone(); }
    catch (e) { toast.error(errText(e, 'Nahi hua')); } finally { setBusy(false); }
  };
  const box = tone === 'rose' ? 'border-rose-200 bg-rose-50 text-rose-900' : 'border-amber-200 bg-amber-50 text-amber-900';
  return (
    <div className={`flex flex-wrap items-center gap-2 rounded-xl border p-3 ${box}`} data-testid={testId}>
      <p className="w-full text-xs">{text}</p>
      <input className={`${fieldClass} min-w-[200px] flex-1`} maxLength={300} placeholder="Wajah (zaroori)" value={reason} onChange={e => setReason(e.target.value)} data-testid={`${testId}-reason`} />
      <Button type="button" disabled={busy || reason.trim().length < 3} onClick={go} className={tone === 'rose' ? 'bg-rose-600 text-white hover:bg-rose-700' : 'bg-amber-600 text-white hover:bg-amber-700'} data-testid={`${testId}-confirm`}>
        {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : confirm}</Button>
      <Button type="button" variant="outline" onClick={onClose} data-testid={`${testId}-cancel`}>Rehne do</Button>
    </div>
  );
};
