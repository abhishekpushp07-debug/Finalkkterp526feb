import React, { useState } from 'react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { useAuth } from '../../context/AuthContext';
import { rupee } from './receiptMath';
import { RaBillGst } from './RaBillGst';

const MODE_TEXT = { inside: 'GST gross ke andar', added: 'GST alag se joda' };

// Receipt page: RA bill GST can be filled any time (even on a checked receipt); it is a small change, Checking stays as it is.
export const RaBillGstCard = ({ receipt, onSaved }) => {
  const { hasPermission } = useAuth();
  const [value, setValue] = useState(null);
  const [rate, setRate] = useState(null);   // R-BUG-185: the % picked here is saved with the GST, so the edit form re-works at this %
  const [busy, setBusy] = useState(false);
  const canEdit = hasPermission('finance.receipt.edit') || hasPermission('receipt_edit');
  const saved = receipt.ra_bill_gst;
  const save = async () => {
    setBusy(true);
    try {
      const same = Number(value) === Number(saved) && (rate ?? null) === (receipt.ra_gst_rate ?? null);   // R-BUG-202: unchanged = keeps its own way
      await axios.put(`/api/govt-receipts/${receipt.id}/ra-bill-gst`, { ra_bill_gst: value === '' ? null : Number(value), ra_gst_rate: value === '' ? null : rate,
        ra_gst_mode: same ? (receipt.ra_gst_mode || 'inside') : 'inside' });
      toast.success('RA bill ka GST save hua (Checking wahi)'); setValue(null); onSaved?.();
    } catch (e) { toast.error(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'GST save nahi hua'); } finally { setBusy(false); }
  };
  return (
    <section className="rounded-2xl border border-sky-200 bg-sky-50/50 p-4 space-y-3" data-testid="ra-bill-gst-card">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="text-sm font-bold text-slate-900">RA bill ka GST <span className="font-normal text-xs text-slate-500">· sirf GST Return Sheet ke liye</span></h2>
        <span className="text-sm font-bold tabular-nums" data-testid="ra-bill-gst-value">{saved === null || saved === undefined ? 'Nahi bhara' : rupee(saved)}</span>
        {saved !== null && saved !== undefined && <span className="text-xs text-slate-600" data-testid="ra-bill-gst-way">{MODE_TEXT[receipt.ra_gst_mode || 'inside']}{receipt.ra_gst_rate ? ` · ${receipt.ra_gst_rate}%` : ''}</span>}
        {canEdit && value === null && <button type="button" onClick={() => { setValue(saved ?? ''); setRate(receipt.ra_gst_rate ?? null); }} data-testid="ra-bill-gst-edit"
          className="ml-auto rounded-full border border-sky-300 px-3 py-1 text-xs font-bold text-sky-800 transition-colors hover:bg-sky-100">{saved === null || saved === undefined ? 'Bharo' : 'Badlo'}</button>}
      </div>
      {value !== null && <div className="space-y-2">
        <RaBillGst gross={receipt.gross_amount} value={value} rate={rate} onChange={(v, r = null) => { setValue(v); setRate(r); }} testId="ra-bill-gst-input" />
        <div className="flex gap-2"><button type="button" onClick={save} disabled={busy} data-testid="ra-bill-gst-save" className="rounded-lg bg-emerald-600 px-3 py-1.5 text-sm font-bold text-white transition-colors hover:bg-emerald-700 disabled:opacity-50">{busy ? 'Saving…' : 'Save'}</button>
          <button type="button" onClick={() => setValue(null)} disabled={busy} data-testid="ra-bill-gst-cancel" className="rounded-lg border px-3 py-1.5 text-sm">Cancel</button></div>
      </div>}
    </section>
  );
};
