import React, { useState } from 'react';
import { Loader2, Pencil } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { formatReportMoney as money } from '../../services/reportMoney';
import { ScopedControl } from '../access/ScopedControl';
import { P2BankField } from '../access/SourceFields';
import { P2CashField } from '../access/P2CashField';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';

const EDIT = { permission: 'finance.p2.edit' };
const LOCAL = { action: 'local' };

// Edit of a P2 collection (date / amount / account / reference) or of its cancel entry (date / reason); back to Checking.
// Cash stays cash and bank stays bank (cancel and enter again to switch). A Rejected cancel Edited cancels its collection again.
export const P2ReceiptEditDialog = ({ receipt, banks, onClose, onDone }) => {
  const isCancel = Boolean(receipt.reverses_receipt_id);
  const cash = receipt.mode === 'cash';
  const [form, setForm] = useState({ receipt_date: receipt.receipt_date, amount_received: receipt.amount_received, mode: receipt.mode || 'bank',
    bank_account_id: receipt.bank_account_id || '', cash_wallet_id: receipt.cash_wallet_id || '', reference_no: receipt.reference_no || '',
    remarks: receipt.remarks || '', correction_reason: '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    const body = isCancel ? { receipt_date: form.receipt_date, mode: form.mode, remarks: form.remarks, correction_reason: form.correction_reason }
      : { ...form, amount_received: Number(form.amount_received), bank_account_id: cash ? null : form.bank_account_id, cash_wallet_id: cash ? form.cash_wallet_id : null };
    try {
      const { data } = await api.put(`/api/p2/receipts/${receipt.id}`, body);
      toast.success(data.message); onDone();
    } catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Collection save nahi hui'); }
    finally { setBusy(false); }
  };
  return <Dialog open onOpenChange={open => !open && !busy && onClose()}>
    <DialogContent className="max-w-lg max-h-[90dvh] overflow-y-auto" data-testid="p2-receipt-edit-dialog">
      <DialogHeader><DialogTitle className="flex items-center gap-2 pr-8 text-base sm:text-lg break-all"><Pencil className="h-5 w-5 text-emerald-700" />{isCancel ? 'Edit cancel entry' : 'Edit collection'} {receipt.receipt_no}</DialogTitle></DialogHeader>
      <ScopedControl as="form" policy={EDIT} onSubmit={submit} className="space-y-3" data-testid="p2-receipt-edit-form">
        <div className="grid grid-cols-2 gap-3">
          <label className="text-sm">{isCancel ? 'Cancel date' : 'Date'}<ScopedControl as={Input} policy={LOCAL} type="date" entry required value={form.receipt_date} onChange={e => set('receipt_date', e.target.value)} data-testid="p2-receipt-edit-date" /></label>
          {isCancel ? <p className="text-sm pt-6" data-testid="p2-receipt-edit-cancel-amount">Amount {money(receipt.amount_received)} (collection ki rakam)</p>
            : <label className="text-sm">Amount<ScopedControl as={Input} policy={LOCAL} type="number" min="0.01" step="0.01" required value={form.amount_received} onChange={e => set('amount_received', e.target.value)} data-testid="p2-receipt-edit-amount" /></label>}
        </div>
        {!isCancel && !cash && <>
          <label className="block text-sm">Mode
            <ScopedControl as="select" policy={LOCAL} className="w-full rounded border p-2 bg-white" value={form.mode} onChange={e => set('mode', e.target.value)} data-testid="p2-receipt-edit-mode">
              <option value="bank">Bank</option><option value="upi">UPI</option>
            </ScopedControl></label>
          <P2BankField banks={banks} value={form.bank_account_id} onBankChange={value => set('bank_account_id', value)} />
        </>}
        {!isCancel && cash && <ScopedControl as={P2CashField} policy={LOCAL} value={form.cash_wallet_id} disabled={busy} onChange={value => set('cash_wallet_id', value)} />}
        {!isCancel && <label className="block text-sm">Reference No.<ScopedControl as={Input} policy={LOCAL} value={form.reference_no} onChange={e => set('reference_no', e.target.value)} data-testid="p2-receipt-edit-ref" /></label>}
        <label className="block text-sm">{isCancel ? 'Cancel ki wajah' : 'Remarks'}<ScopedControl as={Input} policy={LOCAL} value={form.remarks} onChange={e => set('remarks', e.target.value)} data-testid="p2-receipt-edit-remarks" /></label>
        <label className="block text-sm">Correction reason<ScopedControl as={Input} policy={LOCAL} value={form.correction_reason} onChange={e => set('correction_reason', e.target.value)} placeholder="Kya badla aur kyon" data-testid="p2-receipt-edit-reason" /></label>
        <p className="text-xs text-slate-500" data-testid="p2-receipt-edit-note">{isCancel
          ? 'Save karne par collection phir cancel hogi aur yeh cancel entry dobara Checking mein jayegi.'
          : `${cash ? 'Cash wallet ki line' : 'Bank ki entry'} saath badlegi; collection dobara Checking mein. Cash se bank badalna ho to cancel karke nayi entry banaiye.`}</p>
        {error && <p role="alert" className="text-sm text-red-700" data-testid="p2-receipt-edit-error">{error}</p>}
        <div className="flex justify-end gap-2">
          <ScopedControl as={Button} policy={LOCAL} type="button" variant="outline" disabled={busy} onClick={onClose} data-testid="p2-receipt-edit-cancel">Cancel</ScopedControl>
          <ScopedControl as={Button} policy={EDIT} type="submit" disabled={busy} className="bg-emerald-600 hover:bg-emerald-700" data-testid="p2-receipt-edit-save">{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Save changes</ScopedControl>
        </div>
      </ScopedControl>
    </DialogContent>
  </Dialog>;
};

// Row button: a live or Rejected collection, or a cancel entry whose collection still counts. Not on a cancelled collection / deal.
export const P2ReceiptEditButton = ({ receipt, receipts, deal, banks, onDone }) => {
  const [open, setOpen] = useState(false);
  const original = receipt.reverses_receipt_id && receipts.find(r => r.id === receipt.reverses_receipt_id);
  if (deal.status === 'CANCELLED' || receipt.reversal_id || (original && original.checked_status === 'rejected')) return null;
  const resend = receipt.reverses_receipt_id && receipt.checked_status === 'rejected';
  return <>
    <ScopedControl as={Button} policy={EDIT} type="button" variant="outline" size="sm" className="h-8" onClick={() => setOpen(true)} data-testid={`p2-receipt-edit-btn-${receipt.id}`}>
      <Pencil className="mr-1 h-3.5 w-3.5" />{resend ? 'Edit & resend' : 'Edit'}
    </ScopedControl>
    {open && <P2ReceiptEditDialog receipt={receipt} banks={banks} onClose={() => setOpen(false)} onDone={() => { setOpen(false); onDone(); }} />}
  </>;
};
