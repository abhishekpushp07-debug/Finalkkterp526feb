import React, { useState } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { useAuth } from '../../context/AuthContext';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import PreSubmitAttachments, { uploadQueuedFiles } from '../PreSubmitAttachments';
import { SmartPartySelector } from '../SmartSelectors';
import { usePartyIdentity, PartyIdentityNotice, useCategoryJodo, entryDraft } from '../masters/ItemIdentity';

const today = () => new Date().toISOString().slice(0, 10);
const blank = () => ({ amount: '', entry_date: today(), site_id: '', party_id: '', party_name: '', party_type: '', category: '', remarks: '', bill_ref: '', challan_ref: '' });
const label = 'text-xs text-slate-500 block mb-1';
export const walletExpenseDraftKey = walletId => `wallet-expense:${walletId}`;

// Cash spent from a wallet: paid to a party of the Parties master, under one of that party's categories.
export const WalletExpenseForm = ({ walletId, sites, onSaved, onCancel }) => {
  const { hasPermission } = useAuth();
  const [form, setForm] = useState(() => entryDraft(walletExpenseDraftKey(walletId)) || blank());
  const [photos, setPhotos] = useState([]);
  const [saving, setSaving] = useState(false);
  const identity = usePartyIdentity(form.party_id);
  const jodo = useCategoryJodo({ formKey: walletExpenseDraftKey(walletId), label: 'Wallet kharcha', partyId: form.party_id, draft: form, photos: photos.length });
  const blocked = Boolean(form.party_id) && !identity.loading && !identity.categories.length;
  const ready = Boolean(form.party_id) && identity.categories.length > 0;
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));

  const submit = async (e) => {
    e.preventDefault();
    if (!form.party_id) { toast.error('Party chuniye'); return; }
    if (!form.amount || !form.site_id || !form.category) { toast.error('Fill all required fields'); return; }
    setSaving(true);
    try {
      const res = await axios.post('/api/roznamcha/expense', {
        wallet_id: walletId, amount: parseFloat(form.amount), entry_date: form.entry_date, site_id: form.site_id,
        paid_to_name: form.party_name, linked_party_id: form.party_id, linked_party_type: form.party_type,
        category: form.category, payment_mode: 'cash', remarks: form.remarks, bill_ref: form.bill_ref, challan_ref: form.challan_ref,
      });
      toast.success(res.data.message);
      if (photos.length && res.data.expense_id) {
        const sent = await uploadQueuedFiles('roznamcha_expenses', res.data.expense_id, photos);
        if (sent.failed) toast.warning(`${sent.success} photos saved, ${sent.failed} failed — add them again from Expense Review`);
        else toast.success(`${sent.success} photo${sent.success === 1 ? '' : 's'} attached`);
      }
      onSaved();
    } catch (err) { toast.error(err.response?.data?.detail || 'Expense failed'); }
    finally { setSaving(false); }
  };

  return (
    <form onSubmit={submit} className="space-y-3" data-testid="wallet-expense-form">
      <div>
        <label className={label}>Paid To (Party) *</label>
        <SmartPartySelector
          value={form.party_id}
          initialLabel={form.party_name}
          onChange={(partyId) => setForm(f => ({ ...f, party_id: partyId || '', party_name: '', party_type: '', category: '' }))}
          onPartySelect={party => setForm(f => ({ ...f, party_name: party?.name ?? '', party_type: party?.party_type ?? '' }))}
          placeholder="Party chuniye..."
          flagNoCategories
          testId="expense-party"
        />
      </div>
      {identity.loading && <div className="flex justify-center py-4" data-testid="expense-party-loading"><Loader2 className="h-5 w-5 animate-spin text-slate-400" /></div>}
      {!form.party_id && <p className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 px-5 py-6 text-center text-sm font-medium text-slate-600" data-testid="expense-choose-party-first">Pehle party chuniye. Uski categories yahan dikhengi.</p>}
      {blocked && <PartyIdentityNotice reason="party_has_no_categories" canEdit={hasPermission('masters.party.edit')} onAttach={jodo} testId="expense-party-identity-notice" />}
      {ready && <>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className={label}>Category *</label>
            <Select value={form.category} onValueChange={v => set('category', v)}>
              <SelectTrigger data-testid="expense-category"><SelectValue placeholder="Select..." /></SelectTrigger>
              <SelectContent>{identity.categories.map(c => <SelectItem key={c.id} value={c.name} data-testid={`expense-category-option-${c.id}`}>{c.name}</SelectItem>)}</SelectContent>
            </Select>
          </div>
          <div>
            <label className={label}>Allocate to Site *</label>
            <Select value={form.site_id} onValueChange={v => set('site_id', v)}>
              <SelectTrigger data-testid="expense-site"><SelectValue placeholder="Select site..." /></SelectTrigger>
              <SelectContent>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
            </Select>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div><label className={label}>Amount *</label><Input type="number" value={form.amount} onChange={e => set('amount', e.target.value)} data-testid="expense-amount" /></div>
          <div><label className={label}>Date *</label><Input type="date" value={form.entry_date} onChange={e => set('entry_date', e.target.value)} data-testid="expense-date" /></div>
        </div>
        <div><label className={label}>Purpose / Remarks</label><Input value={form.remarks} onChange={e => set('remarks', e.target.value)} placeholder="Details..." data-testid="expense-remarks" /></div>
        <div className="grid grid-cols-2 gap-3">
          <div><label className={label}>Bill Ref</label><Input value={form.bill_ref} onChange={e => set('bill_ref', e.target.value)} placeholder="Optional" data-testid="expense-bill-ref" /></div>
          <div><label className={label}>Challan Ref</label><Input value={form.challan_ref} onChange={e => set('challan_ref', e.target.value)} placeholder="Optional" data-testid="expense-challan-ref" /></div>
        </div>
        <PreSubmitAttachments files={photos} setFiles={setPhotos} siteId={form.site_id} />
      </>}
      <div className="flex justify-end gap-3 pt-2">
        <Button type="button" variant="outline" onClick={onCancel} data-testid="cancel-expense-btn">Cancel</Button>
        <Button type="submit" className="bg-red-600 hover:bg-red-700" disabled={saving || !ready} data-testid="submit-expense-btn">{saving ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Record Expense'}</Button>
      </div>
    </form>
  );
};
