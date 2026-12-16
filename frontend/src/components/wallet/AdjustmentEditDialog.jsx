import React, { useState } from 'react';
import { Loader2, Pencil } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { ScopedControl } from '../access/ScopedControl';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';

// Edit of a wallet adjustment (admin): amount / date / reason. A Rejected one counts again; back to Checking.
export const AdjustmentEditDialog = ({ entry, onClose, onDone }) => {
  const [form, setForm] = useState({ amount: entry.amount, entry_date: entry.entry_date,
    reason: (entry.narration || '').replace(/^Adjustment:\s*/, ''), correction_reason: '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      const { data } = await api.put(`/api/roznamcha/adjustment/${entry.id}`, { ...form, amount: Number(form.amount) });
      toast.success(data.message); onDone();
    } catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Adjustment save nahi hua'); }
    finally { setBusy(false); }
  };
  return <Dialog open onOpenChange={open => !open && !busy && onClose()}>
    <DialogContent className="max-w-md" data-testid="adjustment-edit-dialog">
      <DialogHeader><DialogTitle className="flex items-center gap-2 pr-8 text-base"><Pencil className="h-5 w-5 text-teal-700" />Edit adjustment {entry.entry_no} ({entry.entry_type === 'CREDIT' ? 'cash in' : 'cash out'})</DialogTitle></DialogHeader>
      <ScopedControl as="form" policy={{ permission: 'finance.roznamcha.edit' }} onSubmit={submit} className="space-y-3" data-testid="adjustment-edit-form">
        {entry.source_rejected && <p className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700" data-testid="adjustment-edit-rejected-note">Rejected: yeh adjustment wallet me nahi gina jaata. Save karne par yeh phir ginega aur Checking mein jayega.</p>}
        <div className="grid grid-cols-2 gap-3">
          <label className="text-sm">Amount<ScopedControl as={Input} policy={{ action: 'local' }} type="number" min="0.01" step="0.01" required value={form.amount} onChange={e => set('amount', e.target.value)} data-testid="adjustment-edit-amount" /></label>
          <label className="text-sm">Date<ScopedControl as={Input} policy={{ action: 'local' }} type="date" entry required value={form.entry_date} onChange={e => set('entry_date', e.target.value)} data-testid="adjustment-edit-date" /></label>
        </div>
        <label className="block text-sm">Reason<ScopedControl as={Input} policy={{ action: 'local' }} required minLength={3} value={form.reason} onChange={e => set('reason', e.target.value)} data-testid="adjustment-edit-reason" /></label>
        <label className="block text-sm">Correction reason<ScopedControl as={Input} policy={{ action: 'local' }} value={form.correction_reason} onChange={e => set('correction_reason', e.target.value)} placeholder="Kya badla aur kyon" data-testid="adjustment-edit-correction" /></label>
        {error && <p role="alert" className="text-sm text-red-700" data-testid="adjustment-edit-error">{error}</p>}
        <div className="flex justify-end gap-2">
          <ScopedControl as={Button} policy={{ action: 'local' }} type="button" variant="outline" disabled={busy} onClick={onClose} data-testid="adjustment-edit-cancel">Cancel</ScopedControl>
          <ScopedControl as={Button} policy={{ permission: 'finance.roznamcha.edit' }} type="submit" disabled={busy} data-testid="adjustment-edit-save">{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Save changes</ScopedControl>
        </div>
      </ScopedControl>
    </DialogContent>
  </Dialog>;
};
