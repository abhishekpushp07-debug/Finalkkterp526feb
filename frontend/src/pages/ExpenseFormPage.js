import React, { useState, useEffect } from 'react';
import { EquipmentChargeField } from '../components/access/SourceFields';
import { useNavigate, useParams } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { expenseAPI, bankAPI } from '../services/api';
import { ArrowLeft, Save, Loader2, Banknote } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Switch } from '../components/ui/switch';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import { FactoryCashHint } from '../components/wallet/FactoryCashHint';
import { SmartPartySelector } from '../components/SmartSelectors';
import { usePartyIdentity, PartyIdentityNotice, useCategoryJodo, entryDraft } from '../components/masters/ItemIdentity';
import { useEntryCategories } from '../components/masters/EntryOrder';
import { FormPhotos, useFormPhotos } from '../components/documents/FormPhotos';

const ExpenseFormPage = () => {
  const { id } = useParams();
  const isEdit = !!id;
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [loading, setLoading] = useState(false);
  const [loadingData, setLoadingData] = useState(isEdit);
  const photos = useFormPhotos();
  const [banks, setBanks] = useState([]);
  const [savedCategory, setSavedCategory] = useState('');
  const draftKey = `expense:${id || 'new'}`;
  const [draft] = useState(() => entryDraft(draftKey));
  const [formData, setFormData] = useState(draft || {
    expense_date: new Date().toISOString().split('T')[0], site_id: '', category: '',
    description: '', party_id: '', party_name: '', bank_account_id: '', is_cash: true, amount: 0, remarks: ''
  });
  const identity = usePartyIdentity(formData.party_id);
  const jodo = useCategoryJodo({ formKey: draftKey, label: 'Expense', partyId: formData.party_id, draft: formData });
  // An old expense saved without a party opens as it was saved; every new one starts from the party.
  const legacy = isEdit && !formData.party_id;
  const blocked = Boolean(formData.party_id) && !identity.loading && !identity.categories.length;
  // Party first or category first: the form is open from the start; a party without categories still stops it.
  const ready = legacy || !blocked;
  const checking = Boolean(formData.party_id) && identity.loading;
  const { options: categoryOptions, filterCategories } = useEntryCategories({ partyId: formData.party_id, identity, chosenName: formData.category });
  const categoryNames = [...new Set([...categoryOptions.map(c => c.name), ...(savedCategory ? [savedCategory] : [])])];

  useEffect(() => {
    bankAPI.getBankAccounts().then(r => setBanks(r.data.accounts || r.data.bank_accounts || [])).catch(() => {});
    if (isEdit) loadExpense();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const loadExpense = async () => {
    try {
      const res = await expenseAPI.getExpense(id);
      const e = res.data.expense;
      setSavedCategory(e.category || '');
      if (!draft) setFormData({
        expense_date: e.expense_date || '', site_id: e.site_id || '', category: e.category || '',
        description: e.description || '', party_id: e.party_id || '', party_name: e.party_name || '',
        bank_account_id: e.bank_account_id || '', is_cash: e.is_cash !== false,
        amount: e.amount || 0, remarks: e.remarks || '', equipment_id: e.equipment_id || null
      });
    } catch { toast.error('Failed to load expense'); navigate('/expenses'); }
    finally { setLoadingData(false); }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.site_id) { toast.error('Select a site'); return; }
    if (!legacy && !formData.party_id) { toast.error('Party chuniye'); return; }
    if (blocked) { toast.error('Is party par pehle item category jodiye'); return; }
    if (!formData.category) { toast.error('Select a category'); return; }
    if (!formData.description) { toast.error('Enter a description'); return; }
    if (formData.amount <= 0) { toast.error('Enter valid amount'); return; }
    if (!formData.is_cash && !formData.bank_account_id) { toast.error('Select a bank account'); return; }
    setLoading(true);
    try {
      const { party_name, ...payload } = { ...formData, party_id: formData.party_id || null };
      if (isEdit) { await expenseAPI.updateExpense(id, payload); toast.success('Expense updated!'); }
      else { const res = await expenseAPI.createExpense(payload); toast.success('Expense created!'); await photos.saveTo('expenses', res.data?.expense?.id); }
      navigate('/expenses');
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setLoading(false); }
  };

  if (loadingData) return <div className="flex justify-center py-20"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>;

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#fff7ed 0%,#fed7aa 50%,#f8fafc 100%)' }} data-testid="expense-form-page">
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/expenses')} data-testid="back-btn"><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-2xl font-bold text-slate-800">{isEdit ? 'Edit Expense' : 'New Expense'}</h1><p className="text-slate-500">{isEdit ? 'Update expense details' : 'Record a site or office expense'}</p></div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Expense Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2"><Label>Expense Date *</Label><Input type="date" value={formData.expense_date} onChange={(e) => setFormData({ ...formData, expense_date: e.target.value })} className="input-glossy" required data-testid="expense-date" /></div>
            <div className="space-y-2"><Label>Site *</Label>
              <Select value={formData.site_id} onValueChange={(v) => setFormData({ ...formData, site_id: v })}><SelectTrigger data-testid="expense-site"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{siteLabel(s)}</SelectItem>)}</SelectContent>
              </Select></div>
            <div className="md:col-span-2 space-y-2">
              <Label>Party (kisko diya) *</Label>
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
              <p className="text-xs text-slate-500">Party ya category, jo pehle chuno: dusri list usi hisaab se chhoti ho jaayegi</p>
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
        {!isEdit && <FormPhotos photos={photos} siteId={formData.site_id} />}
        </>}

        <div className="flex items-center justify-end gap-4">
          <Button type="button" variant="outline" onClick={() => navigate('/expenses')} data-testid="cancel-expense-btn">Cancel</Button>
          <Button type="submit" className="btn-glossy-accent" disabled={loading || !ready || checking} data-testid="submit-expense-btn">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Save className="w-5 h-5 mr-2" />{isEdit ? 'Update Expense' : 'Create Expense'}</>}
          </Button>
        </div>
      </form>
      </div>
    </div>
  );
};

export default ExpenseFormPage;
