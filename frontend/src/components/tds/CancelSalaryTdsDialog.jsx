// "Cancel deposit" (Owner / Super Admin): the whole Salary TDS deposit, with a reason. The cancel is its own minus entry; nothing is deleted.
import React, { useState } from 'react';
import { Loader2, Undo2 } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '../ui/dialog';
import { inr } from '../reports/reportFormat';
import { formatDate } from '../../services/api';
import { explain, salaryTdsApi } from '../../services/salaryTds';
import { todayIST } from '../../utils/istDate';

const LABEL = 'mb-1 block text-[11px] font-bold uppercase tracking-wider text-slate-500';

export const CancelSalaryTdsDialog = ({ deposit, onClose, onDone }) => {
  const [form, setForm] = useState({ cancel_date: todayIST(), reason: '' });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const set = patch => { setForm(f => ({ ...f, ...patch })); setError(''); };
  const problem = form.reason.trim().length < 5 ? 'Write the reason (at least 5 letters)' : !form.cancel_date ? 'Choose the cancel date'
    : form.cancel_date > todayIST() ? 'Cancel date cannot be after today'
    : form.cancel_date < deposit.date ? `Cancel date cannot be before the deposit date (${formatDate(deposit.date)})` : '';

  const save = async () => {
    if (problem) { setError(problem); return; }
    setSaving(true);
    try {
      const r = await salaryTdsApi.cancel(deposit.id, { cancel_date: form.cancel_date, reason: form.reason.trim() });
      toast.success(r.message);
      onDone();
    } catch (e) { setError(explain(e, 'Deposit cancel nahi hua. Dobara koshish karein.')); } finally { setSaving(false); }
  };

  return (
    <Dialog open onOpenChange={open => !open && !saving && onClose()}>
      <DialogContent data-testid="cancel-salary-tds-dialog" className="max-h-[90dvh] overflow-y-auto" style={{ width: 'min(30rem, calc(100vw - 2rem))' }}>
        <DialogHeader><DialogTitle className="flex items-center gap-2"><Undo2 className="h-5 w-5 text-red-600" />Cancel deposit</DialogTitle></DialogHeader>
        <div className="space-y-4">
          <dl className="grid grid-cols-2 gap-x-4 gap-y-2 rounded-2xl bg-red-50 px-4 py-4 text-sm" data-testid="cancel-salary-tds-facts">
            <div><dt className="text-[11px] text-slate-500">Deposit no</dt><dd className="font-mono font-bold text-slate-900">{deposit.deposit_no}</dd></div>
            <div><dt className="text-[11px] text-slate-500">Amount</dt><dd className="text-base font-bold tabular-nums text-red-700" data-testid="cancel-salary-tds-amount">{inr(deposit.amount)}</dd></div>
            <div><dt className="text-[11px] text-slate-500">Bank</dt><dd className="font-semibold text-slate-900">{deposit.bank || '—'}</dd></div>
            <div><dt className="text-[11px] text-slate-500">Challan · date</dt><dd className="font-semibold text-slate-900">{deposit.ref} · {formatDate(deposit.date)}</dd></div>
            <div className="col-span-2"><dt className="text-[11px] text-slate-500">Staff ({deposit.staff_count})</dt><dd className="text-xs text-slate-700">{deposit.staff}</dd></div>
          </dl>
          <p className="text-xs text-slate-500">Poora jama cancel hoga: paisa bank me wapas, aur in staff ka Salary TDS dobara "To deposit" me. Asli jama mitega nahi; cancel ki apni entry banegi aur Checking me dikhegi.</p>
          <label className="block"><span className={LABEL}>Cancel date</span>
            <Input type="date" entry min={deposit.date} max={todayIST()} value={form.cancel_date} onChange={e => set({ cancel_date: e.target.value })} data-testid="cancel-salary-tds-date" /></label>
          <label className="block"><span className={LABEL}>Reason</span>
            <Input value={form.reason} maxLength={500} onChange={e => set({ reason: e.target.value })} placeholder="Why is this deposit wrong?" data-testid="cancel-salary-tds-reason" /></label>
          {error && <p role="alert" className="rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-700" data-testid="cancel-salary-tds-error">{error}</p>}
        </div>
        <DialogFooter className="gap-2">
          <Button variant="outline" disabled={saving} onClick={onClose} data-testid="cancel-salary-tds-close">Keep deposit</Button>
          <Button onClick={save} disabled={saving} className="bg-red-600 hover:bg-red-700" data-access-permission="operations.supplier_settlements.create" data-testid="cancel-salary-tds-yes">
            {saving && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}Yes, cancel deposit</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
