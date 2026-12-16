import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Save, Loader2, Banknote } from 'lucide-react';
import { toast } from 'sonner';
import { useSite, siteLabel } from '../../context/SiteContext';
import { useAuth } from '../../context/AuthContext';
import { expenseAPI, bankAPI } from '../../services/api';
import { EquipmentChargeField } from '../access/SourceFields';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Textarea } from '../ui/textarea';
import { Switch } from '../ui/switch';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { FactoryCashHint } from '../wallet/FactoryCashHint';
import { SmartPartySelector } from '../SmartSelectors';
import { usePartyIdentity, PartyIdentityNotice, useCategoryJodo, entryDraft } from '../masters/ItemIdentity';
import { useEntryCategories } from '../masters/EntryOrder';

// An old expense (made before Daily Kharch moved to wallets) is corrected here exactly as it was saved: party, bank or cash.
export const LegacyExpenseForm = ({ expense }) => {
  const id = expense.id;
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [loading, setLoading] = useState(false);
  const [banks, setBanks] = useState([]);
  const savedCategory = expense.category || '';
  const draftKey = `expense:${id}`;
  const [draft] = useState(() => entryDraft(draftKey));
  const [formData, setFormData] = useState(draft || {
    expense_date: expense.expense_date || '', site_id: expense.site_id || '', category: expense.category || '',
    description: expense.description || '', party_id: expense.party_id || '', party_name: expense.party_name || '',
    bank_account_id: expense.bank_account_id || '', is_cash: expense.is_cash !== false,
    amount: expense.amount || 0, remarks: expense.remarks || '', equipment_id: expense.equipment_id || null
  });
  const identity = usePartyIdentity(formData.party_id);
  const jodo = useCategoryJodo({ formKey: draftKey, label: 'Expense', partyId: formData.party_id, draft: formData });
  const legacy = !formData.party_id;
  const blocked = Boolean(formData.party_id) && !identity.loading && !identity.categories.length;
  const ready = legacy || !blocked;
  const checking = Boolean(formData.party_id) && identity.loading;
  const { options: categoryOptions, filterCategories } = useEntryCategories({ partyId: formData.party_id, identity, chosenName: formData.category });
  const categoryNames = [...new Set([...categoryOptions.map(c => c.name), ...(savedCategory ? [savedCategory] : [])])];

  useEffect(() => {
    bankAPI.getBankAccounts().then(r => setBanks(r.data.accounts || r.data.bank_accounts || [])).catch(() => {});
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.site_id) { toast.error('Select a site'); return; }
    if (blocked) { toast.error('Is party par pehle item category jodiye'); return; }
    if (!formData.category) { toast.error('Select a category'); return; }
    if (!formData.description) { toast.error('Enter a description'); return; }
    if (formData.amount <= 0) { toast.error('Enter valid amount'); return; }
    if (!formData.is_cash && !formData.bank_account_id) { toast.error('Select a bank account'); return; }
    setLoading(true);
    try {
      const { party_name, ...payload } = { ...formData, party_id: formData.party_id || null };
      await expenseAPI.updateExpense(id, payload); toast.success('Expense updated!');
      navigate('/expenses');
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setLoading(false); }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6" data-testid="legacy-expense-form">
      <div className="glass-card p-6">
        <h2 className="text-lg font-semibold text-slate-800 mb-1">Expense Details</h2>
        <p className="text-xs text-amber-700 mb-4" data-testid="legacy-expense-note">Yeh purana expense hai (wallet se pehle ka). Jaise save hua tha waise hi badliye.</p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="space-y-2"><Label>Expense Date *</Label><Input type="date" entry value={formData.expense_date} onChange={(e) => setFormData({ ...formData, expense_date: e.target.value })} className="input-glossy" required data-testid="expense-date" /></div>
          <div className="space-y-2"><Label>Site *</Label>
            <Select value={formData.site_id} onValueChange={(v) => setFormData({ ...formData, site_id: v })}><SelectTrigger data-testid="expense-site"><SelectValue placeholder="Select site" /></SelectTrigger>
              <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{siteLabel(s)}</SelectItem>)}</SelectContent>
            </Select></div>
          <div className="md:col-span-2 space-y-2">
            <Label>Party (kisko diya)</Label>
            <SmartPartySelector
              value={formData.party_id}
              initialLabel={formData.party_name}
              onChange={(partyId) => setFormData(prev => ({ ...prev, party_id: partyId || '', party_name: '' }))}
              onPartySelect={party => setFormData(prev => ({ ...prev, party_name: party?.name ?? '' }))}
              placeholder="Party chuniye..."
              flagNoCategories
              filterCategories={filterCategories}
              testId="expense-party"
            />
          </div>
          {identity.loading && <p className="md:col-span-2 flex items-center gap-2 text-xs text-slate-500" data-testid="expense-party-loading"><Loader2 className="h-3.5 w-3.5 animate-spin" />Party ki categories check ho rahi hain...</p>}
          {blocked && <div className="md:col-span-2"><PartyIdentityNotice reason="party_has_no_categories" canEdit={hasPermission('masters.party.edit')} onAttach={jodo} testId="expense-party-identity-notice" /></div>}
          {ready && <>
            <div className="space-y-2"><Label>Category *</Label>
              <Select value={formData.category} onValueChange={(v) => setFormData({ ...formData, category: v })}><SelectTrigger data-testid="expense-category"><SelectValue placeholder="Select category" /></SelectTrigger>
                <SelectContent>{categoryNames.map(c => <SelectItem key={c} value={c} data-testid={`expense-category-option-${categoryOptions.find(o => o.name === c)?.id || c}`}>{c}</SelectItem>)}</SelectContent>
              </Select></div>
            <div className="space-y-2"><Label>Amount *</Label><div className="relative"><span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500">₹</span><Input type="number" step="0.01" value={formData.amount} onChange={(e) => setFormData({ ...formData, amount: parseFloat(e.target.value) || 0 })} className="input-glossy !pl-8 text-xl font-bold" required data-testid="expense-amount" /></div></div>
            <div className="md:col-span-2 space-y-2"><Label>Description *</Label><Input value={formData.description} onChange={(e) => setFormData({ ...formData, description: e.target.value })} placeholder="Describe the expense" required data-testid="expense-description" /></div>
            <EquipmentChargeField value={formData.equipment_id} onEquipmentChange={value => setFormData(f => ({ ...f, equipment_id: value }))} />
          </>}
        </div>
      </div>

      {ready && <>
      <div className="glass-card p-6">
        <h2 className="text-lg font-semibold text-slate-800 mb-4">Payment Mode</h2>
        <div className="flex items-center justify-between p-4 bg-slate-50 rounded-xl mb-4">
          <div className="flex items-center gap-3"><Banknote className={`w-5 h-5 ${formData.is_cash ? 'text-emerald-600' : 'text-slate-400'}`} /><div><p className="font-medium text-slate-800">Cash Payment</p><p className="text-sm text-slate-500">Mark if paid in cash</p></div></div>
          <Switch checked={formData.is_cash} onCheckedChange={(v) => setFormData({ ...formData, is_cash: v, bank_account_id: v ? '' : formData.bank_account_id })} data-testid="is-cash-switch" />
        </div>
        {formData.is_cash && <FactoryCashHint amount={formData.amount} testId="expense-factory-cash" />}
        {!formData.is_cash && (
          <div className="space-y-2"><Label>Bank Account</Label>
            <Select value={formData.bank_account_id} onValueChange={(v) => setFormData({ ...formData, bank_account_id: v })}><SelectTrigger data-testid="expense-bank"><SelectValue placeholder="Select bank" /></SelectTrigger>
              <SelectContent>{banks.map(b => <SelectItem key={b.id} value={b.id}>{b.bank_name} - {b.account_no.slice(-4)}</SelectItem>)}</SelectContent>
            </Select></div>
        )}
      </div>

      <div className="glass-card p-6"><Label>Remarks</Label><Textarea value={formData.remarks} onChange={(e) => setFormData({ ...formData, remarks: e.target.value })} placeholder="Notes..." rows={3} className="mt-2" data-testid="expense-remarks" /></div>
      </>}

      <div className="flex items-center justify-end gap-4">
        <Button type="button" variant="outline" onClick={() => navigate('/expenses')} data-testid="cancel-expense-btn">Cancel</Button>
        <Button type="submit" className="btn-glossy-accent" disabled={loading || !ready || checking} data-testid="submit-expense-btn">
          {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Save className="w-5 h-5 mr-2" />Update Expense</>}
        </Button>
      </div>
    </form>
  );
};
