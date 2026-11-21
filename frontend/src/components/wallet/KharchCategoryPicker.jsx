import React, { useCallback, useEffect, useState } from 'react';
import { Plus, Loader2, Check, X } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { Input } from '../ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';

// Payment (only for Individual spends) always first, then the rest A→Z.
export const orderCategories = (rows, individual) => (individual ? rows : rows.filter(c => !c.individual_only))
  .slice().sort((a, b) => Number(Boolean(b.individual_only)) - Number(Boolean(a.individual_only)) || a.name.localeCompare(b.name));

// Wallet Spend list of the Kharch Category master (/api/roznamcha/kharch-categories).
export const useWalletKharchCategories = () => {
  const [state, setState] = useState({ categories: [], canAdd: false, loading: true });
  const load = useCallback(() => axios.get('/api/roznamcha/kharch-categories')
    .then(r => setState({ categories: r.data.categories || [], canAdd: Boolean(r.data.can_add_category), loading: false }))
    .catch(() => { setState(s => ({ ...s, loading: false })); toast.error('Kharch categories load nahi hui'); }), []);
  useEffect(() => { load(); }, [load]);
  return { ...state, reload: load };
};

const QuickAdd = ({ onSaved, onCancel, testId }) => {
  const [form, setForm] = useState({ name: '', show_in_wallet: true, show_in_daily_kharch: true });
  const [saving, setSaving] = useState(false);
  const save = async () => {
    if (!form.name.trim()) { toast.error('Category ka naam likhiye'); return; }
    if (!form.show_in_wallet && !form.show_in_daily_kharch) { toast.error('Kam se kam ek jagah tick kijiye'); return; }
    setSaving(true);
    try {
      const res = await axios.post('/api/masters/expense-categories', { ...form, name: form.name.trim() });
      toast.success(`'${res.data.category.name}' Kharch Category master me jud gayi`);
      onSaved(res.data.category);
    } catch (e) { toast.error(e.response?.data?.detail || 'Category save nahi hui'); }
    finally { setSaving(false); }
  };
  const tick = key => <label className="flex items-center gap-1.5 text-[11px] text-slate-600">
    <input type="checkbox" checked={form[key]} onChange={e => setForm(f => ({ ...f, [key]: e.target.checked }))} data-testid={`${testId}-new-${key}`} />
    {key === 'show_in_wallet' ? 'Wallet Spend me dikhe' : 'Daily Kharch me dikhe'}
  </label>;
  return (
    <div className="mt-2 space-y-2 rounded-lg border border-teal-200 bg-teal-50/60 p-2.5" data-testid={`${testId}-new-form`}>
      <div className="flex gap-2">
        <Input autoFocus value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} placeholder="Nayi category ka naam" className="h-9" data-testid={`${testId}-new-name`} />
        <button type="button" onClick={save} disabled={saving} className="inline-flex h-9 shrink-0 items-center gap-1 rounded-md bg-teal-600 px-3 text-xs font-semibold text-white transition-colors hover:bg-teal-700 disabled:opacity-60" data-testid={`${testId}-new-save`}>
          {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Check className="h-3.5 w-3.5" />}Jodo
        </button>
        <button type="button" onClick={onCancel} aria-label="Band kijiye" className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-md text-slate-500 transition-colors hover:bg-white" data-testid={`${testId}-new-cancel`}><X className="h-4 w-4" /></button>
      </div>
      <div className="flex flex-wrap gap-3">{tick('show_in_wallet')}{tick('show_in_daily_kharch')}</div>
      <p className="text-[10px] text-slate-500">Yeh seedha Masters → Kharch Categories me banegi; wahin se badal sakte hain.</p>
    </div>
  );
};

// Kharch Category from the master; "Nayi category" saves straight into the master and comes back chosen.
export const KharchCategoryPicker = ({ categories, value, onChange, canAdd, onAdded, label, testId = 'kharch-category', hint, labelClass = 'block text-xs text-slate-500' }) => {
  const [adding, setAdding] = useState(false);
  return (
    <div data-testid={`${testId}-field`}>
      <div className="mb-1 flex items-center justify-between gap-2">
        <label className={`${labelClass} min-w-0 truncate`}>{label}</label>
        {canAdd && !adding && <button type="button" onClick={() => setAdding(true)} className="inline-flex shrink-0 items-center gap-0.5 whitespace-nowrap text-[11px] font-semibold text-teal-700 transition-colors hover:text-teal-900" data-testid={`${testId}-add-btn`}><Plus className="h-3 w-3" />Nayi category</button>}
      </div>
      {/* Radix Select inside a form reports '' while a just-added value is not yet in the list; ignore that. */}
      <Select value={value || undefined} onValueChange={v => { if (v) onChange(v); }}>
        <SelectTrigger data-testid={testId}><SelectValue placeholder="Category chuniye..." /></SelectTrigger>
        <SelectContent>
          {categories.map(c => <SelectItem key={c.id} value={c.id} data-testid={`${testId}-option-${c.id}`}>
            {c.name}{c.individual_only ? ' · sirf Individual' : ''}
          </SelectItem>)}
        </SelectContent>
      </Select>
      {hint && <p className="mt-1 text-[11px] text-slate-500">{hint}</p>}
      {adding && <QuickAdd testId={testId} onCancel={() => setAdding(false)} onSaved={cat => { setAdding(false); onAdded(cat); }} />}
    </div>
  );
};
