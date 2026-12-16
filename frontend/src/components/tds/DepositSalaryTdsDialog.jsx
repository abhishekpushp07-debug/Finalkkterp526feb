// "Deposit Salary TDS": tick staff lines (each in full), choose the bank, date and challan reference, confirm. Bank only; it goes to Checking.
import React, { useEffect, useMemo, useState } from 'react';
import { Landmark, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '../ui/dialog';
import { inr } from '../reports/reportFormat';
import { formatDate } from '../../services/api';
import { explain, salaryTdsApi } from '../../services/salaryTds';
import { todayIST } from '../../utils/istDate';
import { SalaryTdsPendingList } from './SalaryTdsPendingList';

const FIELD = 'h-10 w-full min-w-0 rounded-md border border-slate-200 bg-white px-3 text-sm text-slate-900 outline-none focus:border-cyan-600';
const LABEL = 'mb-1 block text-[11px] font-bold uppercase tracking-wider text-slate-500';
const bankLabel = b => [b.bank_name || b.name, (b.account_no || '').slice(-4)].filter(Boolean).join(' · ');

export const DepositSalaryTdsDialog = ({ month: firstMonth = '', onClose, onDone }) => {
  const [month, setMonth] = useState(firstMonth);
  const [data, setData] = useState(null);
  const [banks, setBanks] = useState([]);
  const [picked, setPicked] = useState(() => new Set());
  const [form, setForm] = useState({ deposit_date: todayIST(), bank_account_id: '', reference: '', remarks: '' });
  const [confirming, setConfirming] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const set = patch => { setForm(f => ({ ...f, ...patch })); setError(''); };

  useEffect(() => { salaryTdsApi.banks().then(setBanks).catch(e => setError(explain(e, 'Bank list nahi khuli.'))); }, []);
  useEffect(() => {
    let live = true;
    setData(null); setPicked(new Set());
    salaryTdsApi.pending(month).then(d => live && setData(d)).catch(e => live && setError(explain(e, 'List nahi khuli. Dobara koshish karein.')));
    return () => { live = false; };
  }, [month]);

  const chosen = useMemo(() => (data?.lines || []).filter(l => picked.has(l.slip_id)), [data, picked]);
  const total = Math.round(chosen.reduce((sum, l) => sum + l.amount, 0) * 100) / 100;
  const staff = new Set(chosen.map(l => l.staff_name)).size;
  const earliest = chosen.reduce((max, l) => (l.cut_on > max ? l.cut_on : max), '');
  const summary = `${staff} staff${chosen.length > staff ? ` (${chosen.length} lines)` : ''} · ${inr(total)}`;
  const problem = !chosen.length ? 'Tick at least one staff line' : !form.bank_account_id ? 'Choose the company bank account'
    : form.reference.trim().length < 3 ? 'Enter the challan reference' : !form.deposit_date ? 'Choose the deposit date'
    : form.deposit_date > todayIST() ? 'Deposit date cannot be after today'
    : form.deposit_date < earliest ? `Deposit date cannot be before ${formatDate(earliest)} (last day of the salary month)` : '';
  const toggle = id => setPicked(old => { const next = new Set(old); if (next.has(id)) next.delete(id); else next.add(id); return next; });
  const tickAll = on => setPicked(new Set(on ? (data?.lines || []).filter(l => !l.blocked).map(l => l.slip_id) : []));

  const save = async () => {
    setSaving(true); setError('');
    try {
      const r = await salaryTdsApi.deposit({ ...form, reference: form.reference.trim(), remarks: form.remarks.trim(), slip_ids: chosen.map(l => l.slip_id) });
      toast.success(`${r.deposit.deposit_no}: ${r.message}`);
      onDone();
    } catch (e) { setError(explain(e, 'Salary TDS jama nahi hua. Dobara koshish karein.')); setConfirming(false); } finally { setSaving(false); }
  };

  return (
    <Dialog open onOpenChange={open => !open && !saving && onClose()}>
      <DialogContent data-testid="deposit-salary-tds-dialog" className="max-h-[90dvh] overflow-y-auto" style={{ width: 'min(36rem, calc(100vw - 2rem))' }}>
        <DialogHeader><DialogTitle className="flex items-center gap-2"><Landmark className="h-5 w-5 text-[#0B3B4A]" />Deposit Salary TDS</DialogTitle></DialogHeader>
        {confirming ? (
          <div className="space-y-3" data-testid="deposit-salary-tds-confirm">
            <p className="rounded-2xl bg-cyan-50 px-4 py-4 text-sm text-slate-800">
              <b className="block text-lg text-[#0B3B4A]" data-testid="deposit-salary-tds-confirm-total">{summary}</b>
              {bankLabel(banks.find(b => b.id === form.bank_account_id) || {})} se, {formatDate(form.deposit_date)} ko, challan <b>{form.reference.trim()}</b>.
            </p>
            <ul className="max-h-40 space-y-1 overflow-y-auto text-xs text-slate-600">{chosen.map(l => <li key={l.slip_id} className="flex justify-between gap-3"><span className="truncate">{l.staff_name} · {l.month_label}</span><b className="tabular-nums">{inr(l.amount)}</b></li>)}</ul>
            <p className="text-xs text-slate-500">Har line poori jama hogi. Jama Checking me jaayega; baad me sudhaar nahi hota, galat ho to Owner cancel karke naya jama karega.</p>
          </div>
        ) : (
          <div className="space-y-4">
            <label className="block"><span className={LABEL}>Salary month</span>
              <select value={month} onChange={e => setMonth(e.target.value)} className={FIELD} data-testid="deposit-salary-tds-month">
                <option value="">All pending</option>
                {month && !(data?.months || []).some(m => m.month === month) && <option value={month}>{month}</option>}
                {(data?.months || []).map(m => <option key={m.month} value={m.month}>{m.label}</option>)}
              </select></label>
            {!data ? <p className="flex items-center gap-2 py-6 text-sm text-slate-500"><Loader2 className="h-4 w-4 animate-spin" />List khul rahi hai…</p>
              : <SalaryTdsPendingList lines={data.lines} picked={picked} onToggle={toggle} onAll={tickAll} />}
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block"><span className={LABEL}>Deposit date</span>
                <Input type="date" entry max={todayIST()} value={form.deposit_date} onChange={e => set({ deposit_date: e.target.value })} data-testid="deposit-salary-tds-date" /></label>
              <label className="block"><span className={LABEL}>Company bank account</span>
                <select value={form.bank_account_id} onChange={e => set({ bank_account_id: e.target.value })} className={FIELD} data-testid="deposit-salary-tds-bank">
                  <option value="">Choose bank</option>{banks.map(b => <option key={b.id} value={b.id}>{bankLabel(b)}</option>)}
                </select></label>
              <label className="block"><span className={LABEL}>Challan reference</span>
                <Input value={form.reference} maxLength={150} onChange={e => set({ reference: e.target.value })} placeholder="Challan / CIN no." data-testid="deposit-salary-tds-reference" /></label>
              <label className="block"><span className={LABEL}>Remarks</span>
                <Input value={form.remarks} maxLength={500} onChange={e => set({ remarks: e.target.value })} placeholder="Optional" data-testid="deposit-salary-tds-remarks" /></label>
            </div>
            <p className="flex items-center justify-between rounded-2xl bg-slate-900 px-4 py-3 text-sm text-white"><span>Total to deposit</span><b className="text-base tabular-nums" data-testid="deposit-salary-tds-total">{summary}</b></p>
          </div>
        )}
        {error && <p role="alert" className="rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-700" data-testid="deposit-salary-tds-error">{error}</p>}
        <DialogFooter className="gap-2">
          <Button variant="outline" disabled={saving} onClick={() => (confirming ? setConfirming(false) : onClose())} data-testid="deposit-salary-tds-back">{confirming ? 'Back' : 'Close'}</Button>
          {confirming
            ? <Button onClick={save} disabled={saving} className="bg-[#0B3B4A] hover:bg-[#0d4a5c]" data-access-permission="operations.supplier_settlements.create" data-testid="deposit-salary-tds-yes">
              {saving && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}Yes, deposit</Button>
            : <Button onClick={() => (problem ? setError(problem) : setConfirming(true))} className="bg-[#0B3B4A] hover:bg-[#0d4a5c]" data-testid="deposit-salary-tds-next">Deposit Salary TDS</Button>}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
