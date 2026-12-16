import React, { useState } from 'react';
import { Loader2, Pencil } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { formatReportMoney as money } from '../../services/reportMoney';
import { ScopedControl } from '../access/ScopedControl';
import { SmartPartySelector } from '../SmartSelectors';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';

const EDIT = { permission: 'finance.p2.edit' };
const LOCAL = { action: 'local' };

// Edit of a P2 deal: date / supplier / gross / commission / notes; its commission posting follows; back to Checking.
export const P2DealEditDialog = ({ deal, onClose, onDone }) => {
  const [form, setForm] = useState({ deal_date: deal.deal_date, counterparty_party_id: deal.counterparty_party_id, bill_amount: deal.bill_amount,
    commission_type: deal.commission_type || 'PERCENT', commission_rate_or_amount: deal.commission_rate_or_amount, notes: deal.notes || '', correction_reason: '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  const gross = Number(form.bill_amount) || 0, rate = Number(form.commission_rate_or_amount) || 0;
  const commission = form.commission_type === 'PERCENT' ? Math.round((gross * rate / 100 + Number.EPSILON) * 100) / 100 : rate;
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      const { data } = await api.put(`/api/p2/deals/${deal.id}`, { ...form, bill_amount: gross, commission_rate_or_amount: rate });
      toast.success(data.message); onDone();
    } catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Deal save nahi hui'); }
    finally { setBusy(false); }
  };
  return <Dialog open onOpenChange={open => !open && !busy && onClose()}>
    <DialogContent className="max-w-lg max-h-[90dvh] overflow-y-auto" data-testid="p2-deal-edit-dialog">
      <DialogHeader><DialogTitle className="flex items-center gap-2 pr-8 text-base sm:text-lg break-all"><Pencil className="h-5 w-5 text-rose-700" />Edit deal {deal.deal_no}</DialogTitle></DialogHeader>
      <ScopedControl as="form" policy={EDIT} onSubmit={submit} className="space-y-3" data-testid="p2-deal-edit-form">
        <div className="grid grid-cols-2 gap-3">
          <label className="text-sm">Deal date<ScopedControl as={Input} policy={LOCAL} type="date" entry required value={form.deal_date} onChange={e => set('deal_date', e.target.value)} data-testid="p2-deal-edit-date" /></label>
          <label className="text-sm">Gross amount<ScopedControl as={Input} policy={LOCAL} type="number" min="0.01" step="0.01" required value={form.bill_amount} onChange={e => set('bill_amount', e.target.value)} data-testid="p2-deal-edit-gross" /></label>
        </div>
        <div className="text-sm">Supplier
          <ScopedControl as={SmartPartySelector} policy={LOCAL} partyType="supplier" value={form.counterparty_party_id} initialLabel={deal.counterparty_name || ''} onChange={v => set('counterparty_party_id', v || '')} placeholder="Search supplier..." testId="p2-deal-edit-party" />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-sm">Commission type
            <ScopedControl as="select" policy={LOCAL} className="w-full rounded border p-2 bg-white" value={form.commission_type} onChange={e => set('commission_type', e.target.value)} data-testid="p2-deal-edit-commission-type">
              <option value="PERCENT">Percentage (%)</option><option value="FLAT">Flat amount</option>
            </ScopedControl></label>
          <label className="text-sm">{form.commission_type === 'PERCENT' ? 'Rate (%)' : 'Amount'}<ScopedControl as={Input} policy={LOCAL} type="number" min="0" step="0.01" required value={form.commission_rate_or_amount} onChange={e => set('commission_rate_or_amount', e.target.value)} data-testid="p2-deal-edit-rate" /></label>
        </div>
        <p className="text-sm text-slate-600" data-testid="p2-deal-edit-preview">Commission {money(commission)} · Net receivable {money(Math.round((gross - commission) * 100) / 100)}</p>
        <label className="block text-sm">Notes<ScopedControl as={Input} policy={LOCAL} value={form.notes} onChange={e => set('notes', e.target.value)} data-testid="p2-deal-edit-notes" /></label>
        <label className="block text-sm">Correction reason<ScopedControl as={Input} policy={LOCAL} value={form.correction_reason} onChange={e => set('correction_reason', e.target.value)} placeholder="Kya badla aur kyon" data-testid="p2-deal-edit-reason" /></label>
        <p className="text-xs text-slate-500">Commission ki entry saath badlegi; deal dobara Checking mein. Reject hui deal Edit par phir ginti mein aayegi (pass hone par pakki).</p>
        {error && <p role="alert" className="text-sm text-red-700" data-testid="p2-deal-edit-error">{error}</p>}
        <div className="flex justify-end gap-2">
          <ScopedControl as={Button} policy={LOCAL} type="button" variant="outline" disabled={busy} onClick={onClose} data-testid="p2-deal-edit-cancel">Cancel</ScopedControl>
          <ScopedControl as={Button} policy={EDIT} type="submit" disabled={busy} className="bg-rose-600 hover:bg-rose-700" data-testid="p2-deal-edit-save">{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Save changes</ScopedControl>
        </div>
      </ScopedControl>
    </DialogContent>
  </Dialog>;
};
