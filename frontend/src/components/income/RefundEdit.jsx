import React, { useState } from 'react';
import { Pencil } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { useAuth } from '../../context/AuthContext';
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '../ui/dialog';
import { Button } from '../ui/button';
import { IncomeBankPick, RefundFyPick, isRefund } from './IncomeBankPick';

// Owner 1L.1: a refund's FY or bank can be corrected later (amount and date stay); it goes back to Checking, old and new stay in history.
export const RefundEdit = ({ entry, onSaved }) => {
  const { hasPermission } = useAuth();
  const [form, setForm] = useState(null);
  const [busy, setBusy] = useState(false);
  if (!isRefund(entry.income_source) || !(hasPermission('operations.other_income.edit') || hasPermission('other_income_edit'))) return null;
  const bank = entry.bank_amount > 0;
  const save = async () => {
    if (!form.refund_fy) { toast.error('Refund kis FY ka hai, chuniye'); return; }
    if (bank && !form.bank_account_id) { toast.error('Paisa kis company bank mein aaya, chuniye'); return; }
    setBusy(true);
    try {
      await axios.put(`/api/other-income/entries/${entry.id}`, { refund_fy: form.refund_fy, ...(bank ? { bank_account_id: form.bank_account_id } : {}) });
      toast.success('Refund badla: dobara Checking me gaya'); setForm(null); onSaved?.();
    } catch (e) { toast.error(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Refund badla nahi'); } finally { setBusy(false); }
  };
  return <>
    <button type="button" onClick={() => setForm({ refund_fy: entry.refund_fy || '', bank_account_id: entry.bank_account_id || '' })} data-testid={`oi-refund-edit-${entry.id}`}
      className="tap-32 inline-flex items-center gap-1 p-1 text-xs font-semibold text-sky-700 hover:text-sky-900"><Pencil className="w-3.5 h-3.5" />Badlo</button>
    <Dialog open={!!form} onOpenChange={open => !open && !busy && setForm(null)}>
      <DialogContent className="sm:max-w-md" data-testid="oi-refund-edit-dialog">
        <DialogHeader><DialogTitle>Refund badlo · {entry.entry_no}</DialogTitle></DialogHeader>
        {form && <div className="grid grid-cols-2 gap-3">
          <p className="col-span-2 text-xs text-slate-500">Sirf FY aur bank badlenge; rakam ({entry.total_amount}) aur tareekh ({entry.income_date}) wahi rahenge. Entry dobara Checking me jaayegi.</p>
          <RefundFyPick value={form.refund_fy} onChange={v => setForm(f => ({ ...f, refund_fy: v }))} />
          {bank && <IncomeBankPick value={form.bank_account_id} onChange={v => setForm(f => ({ ...f, bank_account_id: v }))} />}
        </div>}
        <DialogFooter><Button variant="outline" onClick={() => setForm(null)} disabled={busy} data-testid="oi-refund-edit-cancel">Cancel</Button>
          <Button onClick={save} disabled={busy} data-testid="oi-refund-edit-save">{busy ? 'Saving…' : 'Save'}</Button></DialogFooter>
      </DialogContent>
    </Dialog>
  </>;
};
