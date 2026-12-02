import React, { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { formatCurrency } from '../../../services/api';
import { ReportModal } from '../../ReportModal';
import { Button } from '../../ui/button';
import { errText, fieldClass } from '../lrKit';
import { billApi, isRate, today } from './scKit';

// "Retention chhodo": the existing bill retention release (poora ya thoda), only on a checked bill; the bill goes back to Checking.
export const RetentionReleaseDialog = ({ bill, onClose, onDone }) => {
  const [form, setForm] = useState({ amount: '', effective_date: today(), reason: '' });
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (bill) setForm({ amount: String(bill.retention_held), effective_date: today(), reason: '' }); }, [bill]);
  if (!bill) return null;
  const checked = bill.checked_status === 'checked';
  const ok = checked && isRate(form.amount) && Number(form.amount) > 0 && Number(form.amount) <= bill.retention_held && form.reason.trim().length >= 5;
  const save = async () => {
    setBusy(true);
    try { await billApi.release(bill.id, { ...form, amount: Number(form.amount), reason: form.reason.trim() }); toast.success('Retention chhoot gaya · Checking me gaya'); onDone(); }
    catch (e) { toast.error(errText(e, 'Retention nahi chhoota')); } finally { setBusy(false); }
  };
  return (
    <ReportModal open onClose={onClose} title="Retention chhodo" subtitle={`${bill.bill_no} · roka ${formatCurrency(bill.retention_held)}`} size="md" testId="sc-release-modal">
      <div className="space-y-3 p-5">
        {!checked && <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-900" data-testid="sc-release-unchecked">Pehle yeh bill Checking me check ho; uske baad retention chhoot sakta hai.</p>}
        <label className="block text-xs font-bold text-slate-600">Kitna chhodna hai (poora ya thoda)<input className={fieldClass} inputMode="decimal" value={form.amount} onChange={e => setForm({ ...form, amount: e.target.value })} data-testid="sc-release-amount" /></label>
        <label className="block text-xs font-bold text-slate-600">Kis tareekh se<input type="date" className={fieldClass} value={form.effective_date} onChange={e => setForm({ ...form, effective_date: e.target.value })} data-testid="sc-release-date" /></label>
        <label className="block text-xs font-bold text-slate-600">Wajah / approval (zaroori, kam se kam 5 akshar)<input className={fieldClass} maxLength={500} value={form.reason} onChange={e => setForm({ ...form, reason: e.target.value })} data-testid="sc-release-reason" /></label>
        <p className="text-xs text-slate-500">Chhoota hua retention payment me dena ban jaata hai. Galti ho to bill ke page par "Reverse" hota hai.</p>
        <div className="flex justify-end gap-2 border-t border-slate-200 pt-3">
          <Button type="button" variant="outline" onClick={onClose} data-testid="sc-release-close">Wapas</Button>
          <Button type="button" disabled={busy || !ok} onClick={save} className="bg-violet-700 text-white hover:bg-violet-800" data-testid="sc-release-save">{busy ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Retention chhodo'}</Button>
        </div>
      </div>
    </ReportModal>
  );
};
