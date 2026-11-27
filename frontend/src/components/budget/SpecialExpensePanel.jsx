import React, { useCallback, useEffect, useState } from 'react';
import { Loader2, Pencil, Plus, Trash2, X } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { Button } from '../ui/button';
import { Select, SelectContent, SelectGroup, SelectItem, SelectLabel, SelectTrigger, SelectValue } from '../ui/select';
import { ExportButtons, exportSummaryDetail } from '../reports/rangeExportKit';
import { BudgetPeriod, money, monthRange, SumTile, todayIso } from './budgetKit';

const blank = () => ({ expense_date: todayIso(), category_id: '', amount: '', note: '' });
const PERM = 'operations.budget.view'; // owner rule: whoever opens Budget may add, correct or remove a Special Expense

const GROUPS = [[false, 'Haath wale heads'], [true, 'Apne aap wale heads']];

// Every head, in two groups; an automatic head takes old spend only with a note and a clear warning.
const HeadPicker = ({ heads, value, onPick }) => (
  <Select value={value} onValueChange={onPick}>
    <SelectTrigger data-testid="special-expense-head" className="h-10 bg-white"><SelectValue placeholder="Head chuniye" /></SelectTrigger>
    <SelectContent>
      {GROUPS.map(([auto, label]) => heads.some(h => !!h.auto === auto) && (
        <SelectGroup key={label} data-testid={`special-expense-group-${auto ? 'auto' : 'manual'}`}>
          <SelectLabel className={auto ? 'text-teal-800' : 'text-amber-800'}>{label}</SelectLabel>
          {heads.filter(h => !!h.auto === auto).map(h => <SelectItem key={h.id} value={h.id} data-testid={`special-expense-head-option-${h.id}`}>{h.name}</SelectItem>)}
        </SelectGroup>
      ))}
    </SelectContent>
  </Select>
);

const EntryForm = ({ heads, editing, onSaved, onCancel }) => {
  const [form, setForm] = useState(blank);
  const [saving, setSaving] = useState(false);
  useEffect(() => { setForm(editing ? { expense_date: editing.expense_date, category_id: editing.category_id, amount: String(editing.amount), note: editing.note || '' } : blank()); }, [editing]);
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  const autoHead = !!heads.find(h => h.id === form.category_id)?.auto;
  const submit = async (e) => {
    e.preventDefault();
    if (!form.category_id) { toast.error('Budget head chuniye'); return; }
    if (!(Number(form.amount) > 0)) { toast.error('Rakam 0 se zyada likhiye'); return; }
    if (autoHead && !form.note.trim()) { toast.error('Apne aap wale head par note zaroori hai'); return; }
    setSaving(true);
    const body = { ...form, amount: Number(form.amount), note: form.note.trim() || null };
    try {
      if (editing) await axios.put(`/api/budget/special-expenses/${editing.id}`, body);
      else await axios.post('/api/budget/special-expenses', body);
      toast.success(editing ? 'Special Expense badal diya' : 'Special Expense jud gaya');
      setForm(blank());
      onSaved();
    } catch (err) { toast.error(err.response?.data?.detail || 'Save nahi hua'); }
    finally { setSaving(false); }
  };
  return (
    <form onSubmit={submit} data-access-permission={PERM} data-testid="special-expense-form" className="space-y-4 rounded-2xl border border-amber-300 bg-amber-50/70 p-5">
      <div className="flex items-center justify-between">
        <p className="text-base font-black text-amber-950">{editing ? 'Special Expense badliye' : 'Naya Special Expense'}</p>
        {editing && <button type="button" onClick={onCancel} aria-label="Cancel edit" data-testid="special-expense-cancel-edit" className="rounded-full p-1 text-amber-900 hover:bg-amber-100"><X className="h-4 w-4" /></button>}
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="space-y-1 text-sm font-semibold text-slate-700">Taarikh
          <input type="date" max={todayIso()} value={form.expense_date} onChange={e => set('expense_date', e.target.value)} data-testid="special-expense-date" className="h-10 w-full rounded-lg border border-slate-300 bg-white px-3 font-normal" required />
        </label>
        <label className="space-y-1 text-sm font-semibold text-slate-700">Rakam (₹)
          <input type="number" min="0.01" step="0.01" inputMode="decimal" value={form.amount} onChange={e => set('amount', e.target.value)} data-testid="special-expense-amount" className="h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-right font-bold tabular-nums" required />
        </label>
      </div>
      <div className="space-y-1 text-sm font-semibold text-slate-700">Budget head
        <HeadPicker heads={heads} value={form.category_id} onPick={v => set('category_id', v)} />
      </div>
      {autoHead && (
        <p role="alert" data-testid="special-expense-auto-warning" className="rounded-lg border border-red-300 bg-red-50 px-3 py-2 text-sm font-semibold text-red-800">
          Is head ka kharcha app se apne aap aata hai. Yahan sirf woh kharcha likhiye jo app me kahin aur nahi bhara, warna budget me do baar ginega.
        </p>
      )}
      <label className="block space-y-1 text-sm font-semibold text-slate-700">{autoHead ? 'Note (zaroori)' : 'Note (optional)'}
        <input value={form.note} maxLength={500} required={autoHead} onChange={e => set('note', e.target.value)} placeholder={autoHead ? 'Jaise: app se pehle ka purana kharcha, March 2026' : 'Jaise: zameen ka bayana, agreement fees'} data-testid="special-expense-note" className="h-10 w-full rounded-lg border border-slate-300 bg-white px-3 font-normal" />
      </label>
      <Button type="submit" disabled={saving} data-testid="special-expense-save" className="w-full rounded-full bg-amber-600 text-white hover:bg-amber-700">
        {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <><Plus className="mr-2 h-4 w-4" />{editing ? 'Update karo' : 'Special Expense jodo'}</>}
      </Button>
      <p className="text-xs text-amber-900">Sirf company level. Total Expense aur profit mein nahi judta; reports mein alag column mein dikhta hai.</p>
    </form>
  );
};

const EntryRow = ({ entry, onEdit, onRemoved }) => {
  const [confirm, setConfirm] = useState(false);
  const remove = async () => {
    try { await axios.delete(`/api/budget/special-expenses/${entry.id}`); toast.success('Entry hata di (history mein rahegi)'); onRemoved(); }
    catch (err) { toast.error(err.response?.data?.detail || 'Hata nahi paye'); }
  };
  return (
    <tr className="border-b border-slate-100 last:border-0" data-testid={`special-expense-row-${entry.id}`}>
      <td className="whitespace-nowrap px-4 py-3 tabular-nums text-slate-700">{entry.expense_date}</td>
      <td className="px-4 py-3 font-semibold text-slate-900">{entry.category_name}{entry.history?.length ? <span className="ml-2 rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-bold text-slate-600">{entry.history.length}x badla</span> : null}</td>
      <td className="px-4 py-3 text-right font-black tabular-nums text-amber-800">{money(entry.amount)}</td>
      <td className="max-w-[240px] truncate px-4 py-3 text-slate-600" title={entry.note || ''}>{entry.note || '—'}</td>
      <td className="whitespace-nowrap px-4 py-3 text-slate-500">{entry.updated_by_name || entry.created_by_name}</td>
      <td className="whitespace-nowrap px-4 py-3 text-right">
        <button type="button" onClick={() => onEdit(entry)} data-access-permission={PERM} data-testid={`special-expense-edit-${entry.id}`} aria-label="Edit" className="rounded-full p-2 text-slate-600 hover:bg-slate-100"><Pencil className="h-4 w-4" /></button>
        {confirm
          ? <button type="button" onClick={remove} data-access-permission={PERM} data-testid={`special-expense-confirm-remove-${entry.id}`} className="rounded-full bg-red-600 px-3 py-1 text-xs font-bold text-white">Pakka hatao?</button>
          : <button type="button" onClick={() => setConfirm(true)} data-access-permission={PERM} data-testid={`special-expense-remove-${entry.id}`} aria-label="Remove" className="rounded-full p-2 text-red-600 hover:bg-red-50"><Trash2 className="h-4 w-4" /></button>}
      </td>
    </tr>
  );
};

const exportSpecial = (format, data) => exportSummaryDetail(format, {
  filename: `special_expense_${data.date_from}_to_${data.date_to}`, title: 'Special Expense (Budget, company level)', period: `${data.date_from} to ${data.date_to}`,
  summary: { totals: [['Special Expense total', data.total], ['Entries', data.entries.length]], head: ['Budget head', 'Entries', 'Amount'],
    rows: [...data.by_head.map(h => [h.category_name, h.entries, h.amount]), ['TOTAL', data.entries.length, data.total]], bold: new Set([data.by_head.length]) },
  detail: { head: ['Date', 'Budget head', 'Amount', 'Note', 'Added / changed by'], rows: data.entries.map(e => [e.expense_date, e.category_name, e.amount, e.note || '', e.updated_by_name || e.created_by_name || '']) },
});

export const SpecialExpensePanel = ({ companyWide }) => {
  const [[from, to], setRange] = useState(monthRange);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [editing, setEditing] = useState(null);
  const load = useCallback(async () => {
    if (!companyWide || from > to) return;
    setLoading(true);
    try { setData((await axios.get('/api/budget/special-expenses', { params: { date_from: from, date_to: to } })).data); }
    catch (err) { toast.error(err.response?.data?.detail || 'Special Expense load nahi hua'); }
    finally { setLoading(false); }
  }, [companyWide, from, to]);
  useEffect(() => { load(); }, [load]);
  if (!companyWide) return <p className="rounded-2xl bg-slate-100 px-5 py-8 text-center text-sm text-slate-700" data-testid="special-expense-company-only">Special Expense company level ka hai. Site wale user ise nahi dekh sakte.</p>;
  return (
    <div className="space-y-5" data-testid="special-expense-panel">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4">
        <BudgetPeriod from={from} to={to} onChange={(a, b) => setRange([a, b])} testId="special-expense-period" />
        <ExportButtons testId="special-expense-export" disabled={!data?.entries?.length} onExport={format => exportSpecial(format, data)} />
      </div>
      <div className="grid gap-5 lg:grid-cols-[360px_minmax(0,1fr)]">
        <EntryForm heads={data?.heads || []} editing={editing} onCancel={() => setEditing(null)} onSaved={() => { setEditing(null); load(); }} />
        <div className="min-w-0 space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <SumTile label="Special Expense" value={money(data?.total)} tone="amber" sub={`${from} se ${to}`} testId="special-expense-total" />
            <SumTile label="Entries" value={data?.entries?.length ?? '—'} testId="special-expense-count" />
          </div>
          {!!data?.by_head?.length && (
            <div className="flex flex-wrap gap-2" data-testid="special-expense-by-head">
              {data.by_head.map(h => <span key={h.category_id} className="rounded-full bg-amber-100 px-3 py-1.5 text-sm font-bold text-amber-900">{h.category_name}: {money(h.amount)}</span>)}
            </div>
          )}
          <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
            {loading ? <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : (
              <table className="w-full min-w-[720px] text-sm" data-testid="special-expense-table">
                <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
                  <tr><th className="px-4 py-3">Date</th><th className="px-4 py-3">Head</th><th className="px-4 py-3 text-right">Amount</th><th className="px-4 py-3">Note</th><th className="px-4 py-3">By</th><th className="px-4 py-3" /></tr>
                </thead>
                <tbody>
                  {(data?.entries || []).map(entry => <EntryRow key={entry.id} entry={entry} onEdit={setEditing} onRemoved={load} />)}
                  {!data?.entries?.length && <tr><td colSpan={6} className="px-4 py-10 text-center text-slate-500" data-testid="special-expense-empty">Is period mein koi Special Expense nahi.</td></tr>}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
