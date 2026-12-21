import React, { useEffect, useState } from 'react';
import { Loader2, Pencil } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { useSite, siteLabel } from '../../context/SiteContext';
import { ScopedControl } from '../access/ScopedControl';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { DealPick } from '../labour/subcontract/DealPick';
import { PaymentPurposePick, purposeApplies, purposePayload } from '../payments/PaymentPurposePick';
import { EntryDocuments } from '../documents/EntryDocuments';

// Edit of a wallet spend: amount / date / wallet / site / note; the wallet line and the party's payment follow; back to Checking.
export const WalletSpendEditDialog = ({ entry, onClose, onDone }) => {
  const { sites } = useSite();
  const [wallets, setWallets] = useState([]);
  const [form, setForm] = useState({ wallet_id: entry.wallet_id, amount: entry.amount, entry_date: entry.entry_date, site_id: entry.site_id || '',
    paid_to_name: entry.paid_to_name || '', purpose: entry.purpose || '', bill_ref: entry.bill_ref || '', challan_ref: entry.challan_ref || '',
    remarks: (entry.narration || '').startsWith('Expense:') ? '' : (entry.narration || ''), correction_reason: '', sc_deal_id: entry.sc_deal_id || '',
    payment_purpose: entry.payment_purpose || 'payment', deposit_kind: entry.deposit_kind || '' });
  const showPurpose = !!entry.linked_party_id && purposeApplies(entry.linked_party_type);
  const [busy, setBusy] = useState(false), [error, setError] = useState('');
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  useEffect(() => { api.get('/api/roznamcha/wallets').then(r => setWallets(r.data.wallets || [])).catch(() => setError('Wallets could not be loaded')); }, []);
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      const { sc_deal_id: deal, payment_purpose: _purpose, deposit_kind: _kind, ...rest } = form;
      const { data } = await api.put(`/api/roznamcha/expenses/${entry.expense_id}`, { ...rest, amount: Number(form.amount), ...(entry.linked_party_id ? { sc_deal_id: deal || null } : {}),
        ...(showPurpose ? purposePayload(entry.linked_party_type, form) : {}) });
      toast.success(data.message); onDone();
    } catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Kharch save nahi hua'); }
    finally { setBusy(false); }
  };
  return <Dialog open onOpenChange={open => !open && !busy && onClose()}>
    <DialogContent className="max-w-lg max-h-[90dvh] overflow-y-auto" data-testid="wallet-spend-edit-dialog">
      <DialogHeader><DialogTitle className="flex items-center gap-2 pr-8 text-base sm:text-lg break-all"><Pencil className="h-5 w-5 text-teal-700" />Edit wallet kharch {entry.entry_no}</DialogTitle></DialogHeader>
      <ScopedControl as="form" policy={{ permission: 'finance.roznamcha.edit' }} onSubmit={submit} className="space-y-3" data-testid="wallet-spend-edit-form">
        <div className="grid grid-cols-2 gap-3">
          <label className="text-sm">Amount<ScopedControl as={Input} policy={{ action: 'local' }} type="number" min="0.01" step="0.01" required value={form.amount} onChange={e => set('amount', e.target.value)} data-testid="wallet-spend-edit-amount" /></label>
          <label className="text-sm">Date<ScopedControl as={Input} policy={{ action: 'local' }} type="date" entry required value={form.entry_date} onChange={e => set('entry_date', e.target.value)} data-testid="wallet-spend-edit-date" /></label>
        </div>
        <label className="block text-sm">Wallet
          <ScopedControl as="select" policy={{ action: 'local' }} className="w-full rounded border p-2 bg-white" value={form.wallet_id} onChange={e => set('wallet_id', e.target.value)} data-testid="wallet-spend-edit-wallet">
            {!wallets.length && <option value={entry.wallet_id}>{entry.wallet_name || 'Loading wallets…'}</option>}
            {wallets.filter(w => w.active || w.id === entry.wallet_id).map(w => <option key={w.id} value={w.id}>{w.name} ({w.wallet_type})</option>)}
          </ScopedControl></label>
        <label className="block text-sm">Site
          <ScopedControl as="select" policy={{ action: 'local' }} className="w-full rounded border p-2 bg-white" required value={form.site_id} onChange={e => set('site_id', e.target.value)} data-testid="wallet-spend-edit-site">
            <option value="">Choose site</option>{(sites || []).map(s => <option key={s.id} value={s.id}>{siteLabel(s)}</option>)}
          </ScopedControl></label>
        {entry.linked_party_id && <DealPick siteId={form.site_id} partyId={entry.linked_party_id} value={form.sc_deal_id} onChange={v => set('sc_deal_id', v)} testId="wallet-spend-edit-deal" />}
        {showPurpose && <PaymentPurposePick value={form.payment_purpose} depositKind={form.deposit_kind} onChange={v => setForm(f => ({ ...f, ...v }))} testId="wallet-spend-edit-purpose" />}
        <label className="block text-sm">Paid to<ScopedControl as={Input} policy={{ action: 'local' }} value={form.paid_to_name} onChange={e => set('paid_to_name', e.target.value)} data-testid="wallet-spend-edit-paid-to" /></label>
        <label className="block text-sm">Remarks<ScopedControl as={Input} policy={{ action: 'local' }} value={form.remarks} onChange={e => set('remarks', e.target.value)} data-testid="wallet-spend-edit-remarks" /></label>
        <label className="block text-sm">Correction reason<ScopedControl as={Input} policy={{ action: 'local' }} value={form.correction_reason} onChange={e => set('correction_reason', e.target.value)} placeholder="Kya badla aur kyon" data-testid="wallet-spend-edit-reason" /></label>
        {entry.expense_id && <EntryDocuments module="roznamcha_expenses" entityId={entry.expense_id} compact />}<p className="text-xs text-slate-500">Wallet line aur party ka payment saath badlenge; sab dobara Checking mein. Reject hua kharch Edit par wallet se phir nikalega (agar paisa hai).</p>
        {error && <p role="alert" className="text-sm text-red-700" data-testid="wallet-spend-edit-error">{error}</p>}
        <div className="flex justify-end gap-2">
          <ScopedControl as={Button} policy={{ action: 'local' }} type="button" variant="outline" disabled={busy} onClick={onClose} data-testid="wallet-spend-edit-cancel">Cancel</ScopedControl>
          <ScopedControl as={Button} policy={{ permission: 'finance.roznamcha.edit' }} type="submit" disabled={busy} data-testid="wallet-spend-edit-save">{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Save changes</ScopedControl>
        </div>
      </ScopedControl>
    </DialogContent>
  </Dialog>;
};
