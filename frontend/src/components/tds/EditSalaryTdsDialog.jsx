// "Edit" of a Salary TDS deposit: date, bank, challan reference, remarks (the ticked lines stay; a wrong line = Cancel deposit + new).
// The deposit goes back to Checking.
import React, { useEffect, useState } from 'react';
import { Loader2, Pencil } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '../ui/dialog';
import { inr } from '../reports/reportFormat';
import { explain, salaryTdsApi } from '../../services/salaryTds';
import { todayIST } from '../../utils/istDate';

const FIELD = 'h-10 w-full min-w-0 rounded-md border border-slate-200 bg-white px-3 text-sm text-slate-900 outline-none focus:border-cyan-600';
const LABEL = 'mb-1 block text-[11px] font-bold uppercase tracking-wider text-slate-500';
const bankLabel = b => [b.bank_name || b.name, (b.account_no || '').slice(-4)].filter(Boolean).join(' · ');

export const EditSalaryTdsDialog = ({ deposit, onClose, onDone }) => {
  const [form, setForm] = useState({ deposit_date: deposit.date, bank_account_id: deposit.bank_account_id || '', reference: deposit.ref || '',
    remarks: (deposit.kind === 'Cancel' ? deposit.reason : deposit.remarks) || '', correction_reason: '' });
  const cancel = deposit.kind === 'Cancel';
  const [banks, setBanks] = useState([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const checked = deposit.checking === 'checked';
  const set = patch => { setForm(f => ({ ...f, ...patch })); setError(''); };
  useEffect(() => { salaryTdsApi.banks().then(setBanks).catch(e => setError(explain(e, 'Bank list nahi khuli'))); }, []);
  const problem = cancel ? (!form.deposit_date ? 'Choose the cancel date' : form.deposit_date > todayIST() ? 'Cancel date cannot be after today'
    : form.remarks.trim().length < 5 ? 'Write the cancel reason (at least 5 letters)' : '')
    : !form.deposit_date ? 'Choose the deposit date' : form.deposit_date > todayIST() ? 'Deposit date cannot be after today'
    : !form.bank_account_id ? 'Choose the bank' : form.reference.trim().length < 3 ? 'Enter the challan reference (at least 3 letters)'
    : checked && form.correction_reason.trim().length < 3 ? 'Write the correction reason' : '';

  const save = async () => {
    if (problem) { setError(problem); return; }
    setSaving(true);
    try {
      const r = await salaryTdsApi.edit(deposit.id, { ...form, reference: form.reference.trim(), remarks: form.remarks.trim(), correction_reason: form.correction_reason.trim() });
      toast.success(r.message);
      onDone();
    } catch (e) { setError(explain(e, 'Deposit edit nahi hua. Dobara koshish karein.')); } finally { setSaving(false); }
  };

  return (
    <Dialog open onOpenChange={open => !open && !saving && onClose()}>
      <DialogContent data-testid="edit-salary-tds-dialog" className="max-h-[90dvh] overflow-y-auto" style={{ width: 'min(30rem, calc(100vw - 2rem))' }}>
        <DialogHeader><DialogTitle className="flex items-center gap-2"><Pencil className="h-5 w-5 text-[#0B3B4A]" />{cancel ? 'Edit cancel' : 'Edit deposit'} {deposit.deposit_no}</DialogTitle></DialogHeader>
        <div className="space-y-4">
          <p className="rounded-2xl bg-slate-50 px-4 py-3 text-sm" data-testid="edit-salary-tds-facts"><b className="tabular-nums">{inr(Math.abs(deposit.amount))}</b> · {deposit.staff_count} staff · {deposit.staff}</p>
          <label className="block"><span className={LABEL}>{cancel ? 'Cancel date' : 'Deposit date'}</span>
            <Input type="date" entry max={todayIST()} value={form.deposit_date} onChange={e => set({ deposit_date: e.target.value })} data-testid="edit-salary-tds-date" /></label>
          {!cancel && <>
          <label className="block"><span className={LABEL}>Company bank account</span>
            <select value={form.bank_account_id} onChange={e => set({ bank_account_id: e.target.value })} className={FIELD} data-testid="edit-salary-tds-bank">
              <option value="">Choose bank</option>{banks.map(b => <option key={b.id} value={b.id}>{bankLabel(b)}</option>)}
            </select></label>
          <label className="block"><span className={LABEL}>Challan reference</span>
            <Input value={form.reference} maxLength={150} onChange={e => set({ reference: e.target.value })} data-testid="edit-salary-tds-reference" /></label>
          </>}
          <label className="block"><span className={LABEL}>{cancel ? 'Cancel reason *' : 'Remarks'}</span>
            <Input value={form.remarks} maxLength={500} onChange={e => set({ remarks: e.target.value })} placeholder={cancel ? 'Cancel kyon' : 'Optional'} data-testid="edit-salary-tds-remarks" /></label>
          {!cancel && <label className="block"><span className={LABEL}>Correction reason{checked ? ' *' : ''}</span>
            <Input value={form.correction_reason} maxLength={500} onChange={e => set({ correction_reason: e.target.value })} placeholder="Kya badla aur kyon" data-testid="edit-salary-tds-reason" /></label>}
          <p className="text-xs text-slate-500" data-testid="edit-salary-tds-note">{cancel ? 'Cancel dobara bheja jayega: deposit phir se cancel hoga aur yeh cancel entry Checking mein jayegi.'
            : deposit.kind ? 'Rejected deposit: Edit ke baad yeh wahi staff lines dobara pakdega aur Checking mein jayega.'
            : 'Staff lines wahi rahengi. Galat line ho to "Cancel deposit" karke naya jama kariye. Edit ke baad deposit dobara Checking mein jayega.'}</p>
          {error && <p role="alert" className="rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-700" data-testid="edit-salary-tds-error">{error}</p>}
        </div>
        <DialogFooter className="gap-2">
          <Button variant="outline" disabled={saving} onClick={onClose} data-testid="edit-salary-tds-close">Close</Button>
          <Button onClick={save} disabled={saving} className="bg-[#0B3B4A] hover:bg-[#0d4a5c]" data-access-permission="operations.supplier_settlements.create" data-testid="edit-salary-tds-save">
            {saving && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}Save changes</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
