import React, { useState } from 'react';
import { Loader2, Save } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../ui/dialog';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { FIT_DIALOG, FIT_FOOTER } from './SalaryPayParts';
import { BasicSection, MoneyField, NamedLines, Totals } from './SlipEditParts';
import { bodyOf, previewOf, problemOf, startOf } from './slipEditMath';

const errorText = e => (typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Slip badli nahi ja saki');

// Edit slip: monthly amount / leave (or days), bonus, penalty, HRA, Salary TDS and named lines. Reason always; it goes to Checking again.
export const EditSlipDialog = ({ api, slip, onClose, onDone }) => {
  const [was] = useState(() => startOf(slip));
  const [form, setForm] = useState(was);
  const [saving, setSaving] = useState(false);
  const set = patch => setForm(f => ({ ...f, ...patch }));
  const preview = previewOf(slip, was, form);
  const problem = problemOf(slip, was, form, preview.net);
  const tdsDeposited = slip.salary_tds_deposit?.status === 'Deposited';

  const save = async () => {
    if (problem) { toast.error(problem); return; }
    setSaving(true);
    try {
      const r = await api.post(`/api/salary-v2/slips/${slip.id}/edit`, bodyOf(slip, was, form));
      toast.success(r.data.message);
      onDone();
    } catch (e) { toast.error(errorText(e)); }
    finally { setSaving(false); }
  };

  return (
    <Dialog open onOpenChange={open => !open && onClose()}>
      <DialogContent data-testid="edit-slip-dialog" className={`sm:max-w-lg ${FIT_DIALOG}`} style={{ width: 'min(34rem, calc(100vw - 1rem))' }}>
        <DialogHeader><DialogTitle>Edit slip — {slip.staff_name} · {slip.month}</DialogTitle></DialogHeader>
        <div className="space-y-3">
          <BasicSection slip={slip} form={form} set={set} />
          <div className="grid grid-cols-2 gap-2">
            <MoneyField label="Bonus / Incentive" note="Jodta hai (+)" value={form.bonus} onChange={v => set({ bonus: v })} testId="edit-slip-bonus" />
            <MoneyField label="Penalty / Fine" note="Kaat-ta hai (−)" value={form.penalty} onChange={v => set({ penalty: v })} testId="edit-slip-penalty" />
            <MoneyField label="HRA" note="Jodta hai (+)" value={form.hra} onChange={v => set({ hra: v })} testId="edit-slip-hra" />
            <MoneyField label="Salary TDS" note={tdsDeposited ? 'Govt me jama: band' : 'Kaat-ta hai (−)'} value={form.salary_tds} disabled={tdsDeposited}
              onChange={v => set({ salary_tds: v })} testId="edit-slip-tds" />
          </div>
          <NamedLines lines={form.lines} onChange={lines => set({ lines })} />
          <Totals slip={slip} preview={preview} />
          <p className="text-[11px] text-slate-500" data-testid="edit-slip-paid-note">Pehle diya ja chuka: {formatLedgerMoney(slip.paid_amount || 0)}. PF / ESI aur advance recovery waise hi rehte hain. Save ke baad slip Checking me dobara jayegi.</p>
          <div><label className="text-xs text-slate-500">Wajah *</label>
            <Input value={form.reason} maxLength={500} onChange={e => set({ reason: e.target.value })} placeholder="Slip kyon badli ja rahi hai?" data-testid="edit-slip-reason" /></div>
          {problem && <p className="text-xs font-semibold text-red-600" role="alert" data-testid="edit-slip-problem">{problem}</p>}
        </div>
        <DialogFooter className={FIT_FOOTER}>
          <Button variant="outline" onClick={onClose} data-testid="edit-slip-cancel">Cancel</Button>
          <Button onClick={save} disabled={saving} className="bg-amber-600 hover:bg-amber-700" data-access-permission="finance.salary.edit" data-testid="edit-slip-save">
            {saving ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <Save className="mr-1 h-4 w-4" />}Save
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
