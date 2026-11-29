import React, { useState } from 'react';
import { Loader2, Save } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../ui/dialog';
import { formatLedgerMoney } from '../ledger/ledgerFormat';

const codeOf = row => row.code || (row.name === 'HRA' ? 'hra' : null);
const lineOf = (slip, codes) => [...(slip.earnings || []), ...(slip.deductions || [])].find(row => codes.includes(codeOf(row)));
const num = value => Math.round((parseFloat(value) || 0) * 100) / 100;

const startOf = slip => {
  const other = lineOf(slip, ['other_add', 'other_cut']);
  return { hra: lineOf(slip, ['hra'])?.amount || '', salary_tds: lineOf(slip, ['salary_tds'])?.amount || '',
    other_amount: other?.amount || '', other_name: other?.name || '', other_effect: other && codeOf(other) === 'other_cut' ? 'cut' : 'add', reason: '' };
};

const Chip = ({ on, onClick, testId, children }) => (
  <button type="button" onClick={onClick} aria-pressed={on} data-testid={testId}
    className={`h-8 rounded-md border px-2.5 text-[11px] font-semibold transition-colors ${on ? 'border-amber-600 bg-amber-600 text-white' : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'}`}>{children}</button>
);

const Line = ({ label, note, children }) => (
  <div className="rounded-lg border border-slate-200 p-2.5">
    <div className="flex items-center justify-between gap-2"><p className="text-xs font-semibold text-slate-800">{label}</p><span className="text-[10px] text-slate-500">{note}</span></div>
    <div className="mt-2 flex flex-wrap items-center gap-2">{children}</div>
  </div>
);

// Hand correction of the HRA / Salary TDS / Others lines of a slip that is not fully paid.
export const CorrectSlipDialog = ({ api, slip, onClose, onDone }) => {
  const [was] = useState(() => startOf(slip));
  const [form, setForm] = useState(was);
  const [saving, setSaving] = useState(false);
  const set = patch => setForm(f => ({ ...f, ...patch }));
  const sign = (state, effect) => (state.other_effect === effect ? num(state.other_amount) : 0);
  const gross = num(slip.gross - num(was.hra) + num(form.hra) - sign(was, 'add') + sign(form, 'add'));
  const cut = num(slip.total_deductions - num(was.salary_tds) + num(form.salary_tds) - sign(was, 'cut') + sign(form, 'cut'));
  const net = num(gross - cut), paid = num(slip.paid_amount), balance = num(net - paid);
  const otherChanged = num(form.other_amount) !== num(was.other_amount) || form.other_name.trim() !== was.other_name || form.other_effect !== was.other_effect;
  const tdsDeposited = slip.salary_tds_deposit?.status === 'Deposited';   // that line is closed until the deposit is cancelled
  const changed = num(form.hra) !== num(was.hra) || num(form.salary_tds) !== num(was.salary_tds) || otherChanged;
  const problem = !changed ? 'Change at least one line' : net < paid ? `Net cannot go below what is already paid (${formatLedgerMoney(paid)})`
    : num(form.other_amount) > 0 && !form.other_name.trim() ? 'Others: give it a name' : form.reason.trim().length < 3 ? 'Write the reason' : null;

  const save = async () => {
    if (problem) { toast.error(problem); return; }
    setSaving(true);
    try {
      const body = { reason: form.reason.trim() };
      if (num(form.hra) !== num(was.hra)) body.hra = num(form.hra);
      if (num(form.salary_tds) !== num(was.salary_tds)) body.salary_tds = num(form.salary_tds);
      if (otherChanged) Object.assign(body, { other_amount: num(form.other_amount), other_name: form.other_name.trim(), other_effect: form.other_effect });
      const r = await api.post(`/api/salary-v2/slips/${slip.id}/correct-options`, body);
      toast.success(r.data.message);
      onDone();
    } catch (e) { toast.error(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Slip could not be corrected'); }
    finally { setSaving(false); }
  };

  const money = (label, before, after, testId) => (
    <div className="flex-1 rounded bg-slate-50 p-2"><p className="text-slate-500">{label}</p>
      <p className="font-bold tabular-nums" data-testid={testId}>{formatLedgerMoney(after)}</p>
      {before !== after && <p className="text-[10px] text-slate-400 line-through tabular-nums">{formatLedgerMoney(before)}</p>}</div>
  );

  return (
    <Dialog open onOpenChange={open => !open && onClose()}>
      <DialogContent data-testid="correct-slip-dialog" className="max-h-[88vh] overflow-y-auto sm:max-w-md" style={{ width: 'min(28rem, calc(100vw - 2rem))' }}>
        <DialogHeader><DialogTitle>Correct slip — {slip.staff_name} · {slip.month}</DialogTitle></DialogHeader>
        <div className="space-y-3">
          <p className="text-xs text-slate-500">Only HRA, Salary TDS and Others can be changed here. Empty or 0 takes the line off. PF, ESI and advance recovery stay as they are.</p>
          <Line label="HRA" note="Added to salary">
            <Input type="number" min="0" step="0.01" className="h-8 w-32 text-xs" placeholder="₹" value={form.hra} onChange={e => set({ hra: e.target.value })} data-testid="correct-slip-hra" />
          </Line>
          <Line label="Salary TDS" note={tdsDeposited ? 'Deposited with Govt: closed' : 'Cut from salary'}>
            <Input type="number" min="0" step="0.01" className="h-8 w-32 text-xs" placeholder="₹" value={form.salary_tds} disabled={tdsDeposited}
              onChange={e => set({ salary_tds: e.target.value })} data-testid="correct-slip-tds" />
            {tdsDeposited && <p className="w-full text-[11px] font-semibold text-amber-700" data-testid="correct-slip-tds-locked">{slip.salary_tds_deposit.text}. Is line ko badalne ke liye pehle jama cancel hoga.</p>}
          </Line>
          <Line label="Others" note={form.other_effect === 'cut' ? 'Cut from salary' : 'Added to salary'}>
            <Input className="h-8 w-full text-xs sm:w-40" placeholder="Name" maxLength={40} value={form.other_name} onChange={e => set({ other_name: e.target.value })} data-testid="correct-slip-other-name" />
            <div className="flex w-full gap-2 sm:w-auto">
              <Chip on={form.other_effect !== 'cut'} onClick={() => set({ other_effect: 'add' })} testId="correct-slip-other-add">Add to salary</Chip>
              <Chip on={form.other_effect === 'cut'} onClick={() => set({ other_effect: 'cut' })} testId="correct-slip-other-cut">Cut from salary</Chip>
            </div>
            <Input type="number" min="0" step="0.01" className="h-8 w-32 text-xs" placeholder="₹" value={form.other_amount} onChange={e => set({ other_amount: e.target.value })} data-testid="correct-slip-other-amount" />
          </Line>
          <div className="flex gap-2 text-xs">
            {money('Gross', slip.gross, gross, 'correct-slip-new-gross')}
            {money('Net', slip.net_salary, net, 'correct-slip-new-net')}
            {money('Staff ka baaki', slip.balance, balance, 'correct-slip-new-balance')}
          </div>
          <p className="text-[11px] text-slate-500" data-testid="correct-slip-paid-note">Already paid {formatLedgerMoney(paid)}. After saving, this slip goes to Checking again.</p>
          <div><label className="text-xs text-slate-500">Reason *</label>
            <Input value={form.reason} maxLength={500} onChange={e => set({ reason: e.target.value })} placeholder="Why is this slip being corrected?" data-testid="correct-slip-reason" /></div>
          {changed && problem && <p className="text-xs font-semibold text-red-600" data-testid="correct-slip-problem">{problem}</p>}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose} data-testid="correct-slip-cancel">Cancel</Button>
          <Button onClick={save} disabled={saving} className="bg-amber-600 hover:bg-amber-700" data-access-permission="finance.salary.edit" data-testid="correct-slip-save">
            {saving ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <Save className="mr-1 h-4 w-4" />}Save correction
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
