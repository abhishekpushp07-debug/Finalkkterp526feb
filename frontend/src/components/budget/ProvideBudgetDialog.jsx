import React, { useEffect, useMemo, useState } from 'react';
import { CalendarRange, Copy, Loader2, Search } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '../ui/dialog';
import { Button } from '../ui/button';
import { money } from './budgetKit';

const firstOf = m => `${m}-01`;
const previous = m => { const d = new Date(`${m}-01T00:00:00`); d.setMonth(d.getMonth() - 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`; };
const label = m => new Date(`${m}-01T00:00:00`).toLocaleDateString('en-IN', { month: 'long', year: 'numeric' });

// Provide Budget: pick a month, the whole list of heads opens, type each head's budget, save once.
export const ProvideBudgetDialog = ({ open, onClose, initialMonth, onSaved }) => {
  const [month, setMonth] = useState(initialMonth.slice(0, 7));
  const [rows, setRows] = useState([]);
  const [values, setValues] = useState({});
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => { if (open) setMonth(initialMonth.slice(0, 7)); }, [open, initialMonth]);
  useEffect(() => {
    if (!open || !month) return undefined;
    let live = true;
    setLoading(true);
    axios.get('/api/budget/monthly', { params: { month: firstOf(month) } }).then(res => {
      if (!live) return;
      const list = res.data.rows || [];
      setRows(list);
      setValues(Object.fromEntries(list.map(r => [r.category_id, String(r.budget_amount || 0)])));
    }).catch(err => live && toast.error(err.response?.data?.detail || 'Budget load nahi hua')).finally(() => live && setLoading(false));
    return () => { live = false; };
  }, [open, month]);

  const copyLastMonth = async () => {
    try {
      const res = await axios.get('/api/budget/monthly', { params: { month: firstOf(previous(month)) } });
      const old = Object.fromEntries((res.data.rows || []).map(r => [r.category_id, r.budget_amount || 0]));
      setValues(v => Object.fromEntries(Object.keys(v).map(id => [id, String(old[id] ?? v[id])])));
      toast.success(`${label(previous(month))} ka budget bhar diya. Save dabaiye.`);
    } catch { toast.error('Pichhle mahine ka budget nahi mila'); }
  };

  const shown = useMemo(() => rows.filter(r => r.category_name.toLowerCase().includes(search.trim().toLowerCase())), [rows, search]);
  const bad = rows.some(r => !(Number(values[r.category_id]) >= 0) || values[r.category_id] === '');
  const total = rows.reduce((s, r) => s + (Number(values[r.category_id]) || 0), 0);

  const save = async () => {
    if (bad) { toast.error('Har head mein 0 ya usse zyada rakam likhiye'); return; }
    setSaving(true);
    try {
      const res = await axios.put('/api/budget/monthly/bulk', { month: firstOf(month), rows: rows.map(r => ({ category_id: r.category_id, budget_amount: Number(values[r.category_id]) })) });
      toast.success(res.data.updated_rows ? `${label(month)}: ${res.data.updated_rows} head ka budget save hua` : 'Koi badlaav nahi tha');
      onSaved(firstOf(month));
      onClose();
    } catch (err) { toast.error(err.response?.data?.detail || 'Budget save nahi hua'); }
    finally { setSaving(false); }
  };

  return (
    <Dialog open={open} onOpenChange={next => !next && onClose()}>
      <DialogContent className="flex max-h-[92vh] w-[96vw] max-w-3xl flex-col gap-0 overflow-hidden p-0" data-testid="provide-budget-dialog">
        <DialogHeader className="border-b border-slate-200 bg-slate-950 px-6 py-5 text-left text-white">
          <DialogTitle className="flex items-center gap-2 text-xl font-black"><CalendarRange className="h-5 w-5 text-emerald-400" />Provide Budget</DialogTitle>
          <DialogDescription className="text-slate-300">Mahina chuniye, har head ka budget likhiye, ek baar Save dabaiye.</DialogDescription>
        </DialogHeader>
        <div className="flex flex-wrap items-center gap-3 border-b border-slate-200 px-6 py-4">
          <input type="month" value={month} onChange={e => setMonth(e.target.value)} data-testid="provide-budget-month" className="h-10 rounded-lg border border-slate-300 px-3 text-sm font-semibold" />
          <label className="relative min-w-[200px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Head dhoondhiye..." data-testid="provide-budget-search" className="h-10 w-full rounded-lg border border-slate-300 pl-9 pr-3 text-sm" />
          </label>
          <Button type="button" variant="outline" onClick={copyLastMonth} data-testid="provide-budget-copy-last" data-access-permission="operations.budget.edit" className="rounded-full"><Copy className="mr-2 h-4 w-4" />Pichhle mahine jaisa</Button>
        </div>
        <div className="min-h-0 flex-1 overflow-y-auto px-6 py-3" data-testid="provide-budget-rows">
          {loading ? <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : shown.map(r => (
            <div key={r.category_id} className="grid grid-cols-[minmax(0,1fr)_7.5rem] items-center gap-3 border-b border-slate-100 py-2.5 last:border-0 sm:grid-cols-[minmax(0,1fr)_10rem]" data-testid={`provide-budget-row-${r.category_id}`}>
              <div className="min-w-0">
                <p className="break-words font-semibold leading-snug text-slate-900">{r.category_name}</p>
                <p className="text-xs text-slate-500">{r.manual_head ? 'Kharcha: Special Expense (haath se)' : 'Kharcha: apne feature se apne aap'} · {r.category_type}</p>
              </div>
              <input type="number" min="0" step="0.01" inputMode="decimal" value={values[r.category_id] ?? ''} data-testid={`provide-budget-input-${r.category_id}`}
                onChange={e => setValues(v => ({ ...v, [r.category_id]: e.target.value }))}
                className={`h-10 w-full rounded-lg border px-3 text-right text-sm font-bold tabular-nums ${Number(values[r.category_id]) >= 0 && values[r.category_id] !== '' ? 'border-slate-300' : 'border-red-400 bg-red-50'}`} />
            </div>
          ))}
          {!loading && !shown.length && <p className="py-8 text-center text-sm text-slate-500">Koi head nahi mila.</p>}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 bg-slate-50 px-6 py-4">
          <p className="text-sm text-slate-600">{label(month || initialMonth.slice(0, 7))} ka kul budget: <b className="text-lg tabular-nums text-slate-900" data-testid="provide-budget-total">{money(total)}</b></p>
          <div className="flex gap-2">
            <Button type="button" variant="ghost" onClick={onClose} data-testid="provide-budget-cancel">Cancel</Button>
            <Button type="button" onClick={save} disabled={saving || loading || !rows.length} data-testid="provide-budget-save" data-access-permission="operations.budget.edit" className="rounded-full bg-emerald-600 px-6 text-white hover:bg-emerald-700">
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Save budget'}
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};
