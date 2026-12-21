import React, { useEffect, useState } from 'react';
import { Loader2, User, Tag } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import PreSubmitAttachments, { uploadQueuedFiles } from '../PreSubmitAttachments';
import { SmartPartySelector } from '../SmartSelectors';
import { entryDraft } from '../masters/ItemIdentity';
import { KharchCategoryPicker, orderCategories, useWalletKharchCategories } from './KharchCategoryPicker';
import { todayIST } from '../../utils/istDate';
import { DealPick } from '../labour/subcontract/DealPick';
import { PaymentPurposePick, purposeApplies, purposePayload, needsReturnDate } from '../payments/PaymentPurposePick';

const today = () => todayIST();
const blank = () => ({ spend_type: 'individual', amount: '', entry_date: today(), site_id: '', party_id: '', party_name: '', paid_to_name: '',
  kharch_category_id: '', remarks: '', bill_ref: '', challan_ref: '', sc_deal_id: '', party_type: '', payment_purpose: 'payment', deposit_kind: '', expected_return_date: '' });
const label = 'text-xs text-slate-500 block mb-1';
export const walletExpenseDraftKey = walletId => `wallet-expense:${walletId}`;
const TYPES = [
  { key: 'individual', title: 'Individual', note: 'Party ko diya · Payment banega', icon: User },
  { key: 'category', title: 'Category', note: 'Kharch · naam likhiye', icon: Tag },
];

const SpendType = ({ value, onChange }) => (
  <div>
    <label className={label}>Kharch ka type *</label>
    <div className="grid grid-cols-2 gap-2" role="radiogroup" data-testid="spend-type">
      {TYPES.map(t => (
        <button key={t.key} type="button" role="radio" aria-checked={value === t.key} onClick={() => onChange(t.key)} data-testid={`spend-type-${t.key}`}
          className={`flex items-start gap-2 rounded-xl border px-3 py-2.5 text-left transition-[border-color,background-color,box-shadow] duration-150 ${value === t.key ? 'border-red-400 bg-red-50 shadow-sm ring-1 ring-red-200' : 'border-slate-200 bg-white hover:border-slate-300'}`}>
          <t.icon className={`mt-0.5 h-4 w-4 shrink-0 ${value === t.key ? 'text-red-600' : 'text-slate-400'}`} />
          <span className="min-w-0"><span className="block text-sm font-semibold text-slate-800">{t.title}</span><span className="block text-[11px] text-slate-500">{t.note}</span></span>
        </button>
      ))}
    </div>
  </div>
);

// Cash spent from a wallet: Individual = a party of the Parties master (a real Payment in its ledger), Category = a Kharch Category.
export const WalletExpenseForm = ({ walletId, sites, onSaved, onCancel }) => {
  const [form, setForm] = useState(() => ({ ...blank(), ...(entryDraft(walletExpenseDraftKey(walletId)) || {}) }));
  const [photos, setPhotos] = useState([]);
  const [saving, setSaving] = useState(false);
  const kharch = useWalletKharchCategories();
  const individual = form.spend_type === 'individual';
  const options = orderCategories(kharch.categories, individual);
  const paymentId = kharch.categories.find(c => c.individual_only)?.id || '';
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));

  // Owner rule: Payment is the first and pre-selected category for an Individual spend.
  useEffect(() => {
    if (individual && !form.kharch_category_id && paymentId) set('kharch_category_id', paymentId);
  }, [individual, paymentId]); // eslint-disable-line react-hooks/exhaustive-deps

  const changeType = type => setForm(f => ({ ...f, spend_type: type, kharch_category_id: type === 'individual' ? paymentId : '',
    party_id: type === 'individual' ? f.party_id : '', party_name: type === 'individual' ? f.party_name : '' }));

  const submit = async (e) => {
    e.preventDefault();
    if (individual && !form.party_id) { toast.error('Party chuniye'); return; }
    if (!individual && !form.paid_to_name.trim()) { toast.error('Naam likhiye: kisko diya / kis cheez par kharch hua'); return; }
    if (!individual && !form.kharch_category_id) { toast.error('Kharch category chuniye'); return; }
    if (!individual && !form.remarks.trim()) { toast.error('Remarks likhiye: kya aur kyun'); return; }
    if (!form.amount || Number(form.amount) <= 0 || !form.site_id) { toast.error('Site aur rakam bhariye'); return; }
    if (individual && purposeApplies(form.party_type) && form.payment_purpose === 'deposit' && !form.deposit_kind) { toast.error('Jama kis cheez ka hai chuniye'); return; }
    if (individual && purposeApplies(form.party_type) && needsReturnDate(form)) { toast.error('EMD / Security jama par wapsi ki ummeed ki tareekh bhariye'); return; }
    setSaving(true);
    try {
      const res = await axios.post('/api/roznamcha/expense', {
        wallet_id: walletId, amount: parseFloat(form.amount), entry_date: form.entry_date, site_id: form.site_id, spend_type: form.spend_type,
        kharch_category_id: form.kharch_category_id || null, linked_party_id: individual ? form.party_id : null,
        paid_to_name: individual ? form.party_name : form.paid_to_name.trim(), payment_mode: 'cash', remarks: form.remarks.trim(),
        bill_ref: form.bill_ref, challan_ref: form.challan_ref, sc_deal_id: individual ? (form.sc_deal_id || null) : null,
        ...(individual && form.party_type ? purposePayload(form.party_type, form) : {}),
      });
      toast.success(res.data.message);
      if (photos.length && res.data.expense_id) {
        const sent = await uploadQueuedFiles('roznamcha_expenses', res.data.expense_id, photos);
        if (sent.failed) toast.warning(`${sent.success} photos saved, ${sent.failed} failed — add them again from Expense Review`);
        else toast.success(`${sent.success} photo${sent.success === 1 ? '' : 's'} attached`);
      }
      onSaved();
    } catch (err) { toast.error(err.response?.data?.detail || 'Kharch save nahi hua'); }
    finally { setSaving(false); }
  };

  return (
    <form onSubmit={submit} className="space-y-3" data-testid="wallet-expense-form">
      <SpendType value={form.spend_type} onChange={changeType} />
      <PreSubmitAttachments files={photos} setFiles={setPhotos} siteId={form.site_id} compact />
      {individual ? (
        <div>
          <label className={label}>Party (Parties master se) *</label>
          <SmartPartySelector value={form.party_id} initialLabel={form.party_name}
            onChange={(partyId) => setForm(f => ({ ...f, party_id: partyId || '', party_name: '', party_type: '', payment_purpose: 'payment', deposit_kind: '' }))}
            onPartySelect={party => setForm(f => ({ ...f, party_name: party?.name ?? '', party_type: party?.party_type ?? '' }))}
            placeholder="Party chuniye..." testId="expense-party" />
          <p className="mt-1 text-[11px] text-slate-500" data-testid="individual-payment-note">Is party ke ledger, Payments list aur Checking me Payment ban jaayega</p>
        </div>
      ) : (
        <div>
          <label className={label}>Naam (kisko diya / kis cheez par) *</label>
          <Input value={form.paid_to_name} onChange={e => set('paid_to_name', e.target.value)} placeholder="Jaise: Ramesh chai wala, JCB diesel" data-testid="expense-paid-to" />
        </div>
      )}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div>
          <label className={label}>Site *</label>
          <Select value={form.site_id || undefined} onValueChange={v => set('site_id', v)}>
            <SelectTrigger data-testid="expense-site"><SelectValue placeholder="Site chuniye..." /></SelectTrigger>
            <SelectContent>{(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
          </Select>
        </div>
        <KharchCategoryPicker categories={options} value={form.kharch_category_id} onChange={v => set('kharch_category_id', v)}
          label={individual ? 'Category' : 'Category *'} hint={individual ? 'Payment pehle se chuna hai' : undefined} canAdd={kharch.canAdd} testId="expense-category"
          onAdded={cat => kharch.reload().then(() => { if (cat.show_in_wallet) set('kharch_category_id', cat.id); })} />
      </div>
      {individual && <DealPick siteId={form.site_id} partyId={form.party_id} value={form.sc_deal_id} onChange={v => set('sc_deal_id', v)} testId="expense-deal" />}
      {individual && purposeApplies(form.party_type) && <PaymentPurposePick value={form.payment_purpose} depositKind={form.deposit_kind}
        returnDate={form.expected_return_date} minDate={form.entry_date} onChange={v => setForm(f => ({ ...f, ...v }))} testId="expense-purpose" />}
      <div className="grid grid-cols-2 gap-3">
        <div><label className={label}>Rakam *</label><Input type="number" min="0" step="0.01" value={form.amount} onChange={e => set('amount', e.target.value)} data-testid="expense-amount" /></div>
        <div><label className={label}>Tareekh *</label><Input type="date" entry value={form.entry_date} onChange={e => set('entry_date', e.target.value)} data-testid="expense-date" /></div>
      </div>
      <div><label className={label}>Remarks {individual ? '' : '*'}</label><Input value={form.remarks} onChange={e => set('remarks', e.target.value)} placeholder="Kya aur kyun..." data-testid="expense-remarks" /></div>
      <div className="grid grid-cols-2 gap-3">
        <div><label className={label}>Bill Ref</label><Input value={form.bill_ref} onChange={e => set('bill_ref', e.target.value)} placeholder="Optional" data-testid="expense-bill-ref" /></div>
        <div><label className={label}>Challan Ref</label><Input value={form.challan_ref} onChange={e => set('challan_ref', e.target.value)} placeholder="Optional" data-testid="expense-challan-ref" /></div>
      </div>
      <div className="flex justify-end gap-3 pt-2">
        <Button type="button" variant="outline" onClick={onCancel} data-testid="cancel-expense-btn">Cancel</Button>
        <Button type="submit" className="bg-red-600 hover:bg-red-700" disabled={saving || kharch.loading} data-testid="submit-expense-btn">
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : individual ? 'Payment Save' : 'Kharch Save'}
        </Button>
      </div>
    </form>
  );
};
