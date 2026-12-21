import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Save, Loader2, Lock, Wallet } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { useSite, siteLabel } from '../../context/SiteContext';
import { expenseAPI, formatCurrency } from '../../services/api';
import { EquipmentChargeField } from '../access/SourceFields';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Textarea } from '../ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { FormPhotos, useFormPhotos } from '../documents/FormPhotos';
import { EntryDocuments } from '../documents/EntryDocuments';
import { KharchCategoryPicker, orderCategories } from '../wallet/KharchCategoryPicker';
import { todayIST } from '../../utils/istDate';
import { goBack } from '../../hooks/useListState';

const today = () => todayIST();
const fromExpense = e => ({ wallet_id: e.wallet_id || '', paid_to: e.paid_to || '', site_id: e.site_id || '', kharch_category_id: e.kharch_category_id || '', amount: e.amount || '', expense_date: e.expense_date || today(), remarks: e.remarks || '', equipment_id: e.equipment_id || null });
const blank = () => fromExpense({});
const WTYPE = { STAFF: 'Staff', SITE: 'Site', OFFICE: 'Office' };

const useKharchOptions = () => {
  const [opts, setOpts] = useState({ wallets: [], categories: [], can_add_category: false, loading: true });
  const load = useCallback(() => axios.get('/api/daily-kharch/options').then(r => setOpts({ ...r.data, loading: false }))
    .catch(e => { setOpts(o => ({ ...o, loading: false })); toast.error(e.response?.data?.detail || 'Wallet aur categories load nahi hui'); }), []);
  useEffect(() => { load(); }, [load]);
  return { ...opts, reload: load };
};

const WalletField = ({ expense, opts, value, onChange, amount }) => {
  if (expense) return (
    <div className="space-y-2"><Label>Kiske wallet se</Label>
      <div className="flex h-10 items-center gap-2 rounded-md border border-slate-200 bg-slate-50 px-3 text-sm text-slate-700" data-testid="kharch-wallet-locked">
        <Lock className="h-3.5 w-3.5 text-slate-400" />{expense.wallet_name || expense.cash_wallet_name || '-'}
      </div></div>
  );
  const wallet = opts.wallets.find(w => w.id === value);
  const short = wallet && wallet.balance !== null && Number(amount) > Number(wallet.balance);
  return (
    <div className="space-y-2"><Label>Kiske wallet se *</Label>
      <Select value={value || undefined} onValueChange={onChange} disabled={opts.loading}>
        <SelectTrigger data-testid="kharch-wallet"><SelectValue placeholder={opts.loading ? 'Load ho raha hai...' : 'Wallet chuniye...'} /></SelectTrigger>
        <SelectContent>{opts.wallets.map(w => <SelectItem key={w.id} value={w.id} data-testid={`kharch-wallet-option-${w.id}`}>
          {w.name} · {WTYPE[w.wallet_type] || w.wallet_type}{w.balance !== null && w.balance !== undefined ? ` · ${formatCurrency(w.balance)}` : ''}
        </SelectItem>)}</SelectContent>
      </Select>
      {!opts.loading && !opts.wallets.length && <p className="text-xs text-amber-700" data-testid="kharch-no-wallet">Aapke liye koi staff ya site wallet nahi mila. Owner / Super Admin <Link to="/roznamcha/wallets" className="font-semibold underline">Roznamcha → Wallets → Wallet Access</Link> me aapko wallet dein (ya pehle wallet banayein).</p>}
      {wallet && wallet.balance !== null && <p className={`text-xs ${short ? 'font-semibold text-red-600' : 'text-slate-500'}`} data-testid="kharch-wallet-balance">
        <Wallet className="mr-1 inline h-3 w-3" />Wallet me abhi {formatCurrency(wallet.balance)}{short ? ' — itni rakam nahi hai' : ''}
      </p>}
      <p className="text-[11px] text-slate-500">Daily Kharch sirf staff / site wallet se hota hai — bank ya Factory Cash se nahi.</p>
    </div>
  );
};

// Daily Kharch: Kiske wallet se → Naam → Site → Category → Rakam → Remarks. Rakam / tareekh / wallet badalna = Reverse + nayi entry.
export const DailyKharchForm = ({ expense }) => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const photos = useFormPhotos();
  const opts = useKharchOptions();
  const [form, setForm] = useState(() => expense ? fromExpense(expense) : blank());
  const [saving, setSaving] = useState(false);
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  const locked = Boolean(expense);
  const fixing = locked && expense.checked_status === 'rejected';   // owner 2026-12-05: a Rejected Daily Kharch is fixed in full
  const frozen = locked && !fixing;   // rakam / tareekh / wallet
  const listed = orderCategories(opts.categories, false);
  const categories = expense?.kharch_category_id && !listed.some(c => c.id === expense.kharch_category_id)
    ? [...listed, { id: expense.kharch_category_id, name: expense.category }] : listed;

  if (expense && (expense.reversal_id || expense.reverses_expense_id)) return (
    <div className="glass-card p-6 text-sm text-slate-700" data-testid="kharch-reversed-locked">
      Reverse hui Daily Kharch badli nahi jaati. Sahi entry ke liye nayi Daily Kharch banaiye.
      <div className="mt-4"><Button variant="outline" onClick={() => navigate(`/expenses/${expense.reverses_expense_id || expense.id}`)} data-testid="kharch-open-original">Entry dekhiye</Button></div>
    </div>
  );

  const submit = async (e) => {
    e.preventDefault();
    if (!form.wallet_id && !locked) { toast.error('Kiske wallet se diya, chuniye'); return; }
    if (!form.paid_to.trim()) { toast.error('Naam likhiye: kisko diya / kis cheez par kharch hua'); return; }
    if (!form.site_id) { toast.error('Site chuniye'); return; }
    if (!form.kharch_category_id) { toast.error('Kharch category chuniye'); return; }
    if (!(Number(form.amount) > 0)) { toast.error('Sahi rakam likhiye'); return; }
    if (!form.remarks.trim()) { toast.error('Remarks likhiye: kya aur kyun'); return; }
    const cat = categories.find(c => c.id === form.kharch_category_id);
    const payload = { expense_date: form.expense_date, site_id: form.site_id, wallet_id: form.wallet_id || null, paid_to: form.paid_to.trim(),
      kharch_category_id: form.kharch_category_id, category: cat?.name || '', description: form.paid_to.trim(), amount: Number(form.amount),
      remarks: form.remarks.trim(), is_cash: true, bank_account_id: null, party_id: null, equipment_id: form.equipment_id || null };
    setSaving(true);
    try {
      if (locked) { await expenseAPI.updateExpense(expense.id, payload); toast.success('Daily Kharch badal gayi'); goBack(navigate, `/expenses/${expense.id}`); }
      else {
        const res = await expenseAPI.createExpense(payload);
        toast.success(`Daily Kharch ${res.data?.expense?.expense_no || ''} save ho gayi`);
        await photos.saveTo('expenses', res.data?.expense?.id); navigate('/expenses');
      }
    } catch (err) { toast.error(err.response?.data?.detail || 'Daily Kharch save nahi hui'); }
    finally { setSaving(false); }
  };

  return (
    <form onSubmit={submit} className="space-y-6" data-testid="daily-kharch-form">
      <div className="glass-card p-6">
        <h2 className="text-lg font-semibold text-slate-800 mb-4">Daily Kharch</h2>
        <div className="mb-6">{locked ? <EntryDocuments module="expenses" entityId={expense.id} compact /> : <FormPhotos photos={photos} siteId={form.site_id} compact />}</div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="md:col-span-2"><WalletField expense={frozen ? expense : null} opts={opts} value={form.wallet_id} onChange={v => set('wallet_id', v)} amount={form.amount} /></div>
          <div className="md:col-span-2 space-y-2"><Label>Naam (kisko diya / kis cheez par) *</Label>
            <Input value={form.paid_to} onChange={e => set('paid_to', e.target.value)} placeholder="Jaise: Ramesh chai wala, JCB diesel" data-testid="kharch-paid-to" /></div>
          <div className="space-y-2"><Label>Site *</Label>
            <Select value={form.site_id || undefined} onValueChange={v => set('site_id', v)}>
              <SelectTrigger data-testid="kharch-site"><SelectValue placeholder="Site chuniye" /></SelectTrigger>
              <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{siteLabel(s)}</SelectItem>)}</SelectContent>
            </Select></div>
          <div className="space-y-2"><KharchCategoryPicker categories={categories} value={form.kharch_category_id} onChange={v => set('kharch_category_id', v)} label="Category *"
            canAdd={opts.can_add_category} testId="kharch-category" labelClass="text-sm font-medium leading-none"
            onAdded={cat => opts.reload().then(() => { if (cat.show_in_daily_kharch) set('kharch_category_id', cat.id); })} /></div>
          <div className="space-y-2"><Label>Rakam *</Label>
            <div className="relative"><span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500">₹</span>
              <Input type="number" min="0" step="0.01" value={form.amount} disabled={frozen} onChange={e => set('amount', e.target.value)} className="input-glossy !pl-8 text-xl font-bold" data-testid="kharch-amount" /></div></div>
          <div className="space-y-2"><Label>Tareekh *</Label>
            <Input type="date" entry value={form.expense_date} disabled={frozen} onChange={e => set('expense_date', e.target.value)} className="input-glossy" data-testid="kharch-date" /></div>
          {frozen && <p className="md:col-span-2 -mt-3 flex items-center gap-1.5 text-xs text-slate-500" data-testid="kharch-locked-note"><Lock className="h-3 w-3" />Rakam, tareekh ya wallet badalna ho to yeh entry Reverse karke nayi banaiye.</p>}
          {fixing && <p className="md:col-span-2 -mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800" data-testid="kharch-fix-note">Yeh entry Reject hui thi, iska paisa wallet mein wapas hai. Rakam, tareekh aur wallet bhi theek kar sakte hain; save karne par paisa phir se katega aur entry dobara Checking mein jaayegi.</p>}
          <div className="md:col-span-2 space-y-2"><Label>Remarks *</Label>
            <Textarea rows={3} value={form.remarks} onChange={e => set('remarks', e.target.value)} placeholder="Kya aur kyun..." data-testid="kharch-remarks" /></div>
          <EquipmentChargeField value={form.equipment_id} onEquipmentChange={value => set('equipment_id', value)} />
        </div>
      </div>
      <div className="flex items-center justify-end gap-4">
        <Button type="button" variant="outline" onClick={() => goBack(navigate, locked ? `/expenses/${expense.id}` : '/expenses')} data-testid="cancel-expense-btn">Cancel</Button>
        <Button type="submit" className="btn-glossy-accent" disabled={saving || opts.loading} data-testid="submit-expense-btn">
          {saving ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Save className="w-5 h-5 mr-2" />{locked ? 'Badlav Save' : 'Daily Kharch Save'}</>}
        </Button>
      </div>
    </form>
  );
};
