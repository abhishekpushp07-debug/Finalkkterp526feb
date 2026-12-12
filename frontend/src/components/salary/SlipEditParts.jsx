import React from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { basicOf } from './slipEditMath';

const Chip = ({ on, onClick, testId, children }) => (
  <button type="button" onClick={onClick} aria-pressed={on} data-testid={testId}
    className={`h-9 rounded-md border px-2.5 text-[11px] font-semibold transition-colors ${on ? 'border-amber-600 bg-amber-600 text-white' : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'}`}>{children}</button>
);

export const MoneyField = ({ label, note, value, onChange, testId, disabled, step = '0.01' }) => (
  <div className="min-w-0 rounded-lg border border-slate-200 p-2.5">
    <div className="flex items-center justify-between gap-2"><p className="text-xs font-semibold text-slate-800">{label}</p><span className="text-[10px] text-slate-500">{note}</span></div>
    <Input type="number" min="0" step={step} className="mt-2 h-9 text-sm" placeholder="0" value={value} disabled={disabled} onChange={e => onChange(e.target.value)} data-testid={testId} />
  </div>
);

// Monthly: this month's amount less leave; daily-rate: rate x days. The working is shown as it will sit on the slip.
export const BasicSection = ({ slip, form, set }) => {
  const daily = slip.salary_type === 'daily';
  const { amount, cut, total } = basicOf(slip, form);
  const working = daily ? `${parseFloat(form.days) || 0} din × ${formatLedgerMoney(form.month_amount)} = ${formatLedgerMoney(amount)}`
    : `${formatLedgerMoney(form.month_amount)} ÷ ${total} din × ${parseFloat(form.absent_days) || 0} din chhutti = ${formatLedgerMoney(cut)} kategi → Basic ${formatLedgerMoney(amount)}`;
  return (
    <div className="space-y-2 rounded-xl border border-amber-200 bg-amber-50/50 p-3" data-testid="edit-slip-basic">
      <p className="text-xs font-bold text-amber-900">{daily ? 'Din ke hisaab se (daily rate)' : `Is mahine ki salary (${total} din ka mahina)`}</p>
      <div className="grid grid-cols-2 gap-2">
        <MoneyField label={daily ? 'Rate per din' : 'Is mahine ka amount'} note="Sirf is slip ke liye" value={form.month_amount} onChange={v => set({ month_amount: v })} testId="edit-slip-month-amount" />
        {daily
          ? <MoneyField label="Din" note={slip.haazri ? 'Haazri se' : `0 se ${total}`} step="0.5" value={form.days} disabled={!!slip.haazri} onChange={v => set({ days: v })} testId="edit-slip-days" />
          : <MoneyField label="Chhutti ke din" note={`0 se ${total}`} step="0.5" value={form.absent_days} onChange={v => set({ absent_days: v })} testId="edit-slip-absent-days" />}
      </div>
      <p className="break-words text-[11px] text-amber-900" data-testid="edit-slip-working">{working}</p>
    </div>
  );
};

const LineRow = ({ line, i, onLine, onRemove }) => (
  <div className="flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 p-2" data-testid={`edit-slip-line-${i}`}>
    <Input className="h-9 min-w-0 flex-1 text-sm" placeholder="Line ka naam" maxLength={40} value={line.name} onChange={e => onLine(i, { name: e.target.value })} data-testid={`edit-slip-line-name-${i}`} />
    <Chip on={line.effect !== 'cut'} onClick={() => onLine(i, { effect: 'add' })} testId={`edit-slip-line-add-${i}`}>Jodo (+)</Chip>
    <Chip on={line.effect === 'cut'} onClick={() => onLine(i, { effect: 'cut' })} testId={`edit-slip-line-cut-${i}`}>Kaato (−)</Chip>
    <Input type="number" min="0" step="0.01" className="h-9 w-28 text-sm" placeholder="₹" value={line.amount} onChange={e => onLine(i, { amount: e.target.value })} data-testid={`edit-slip-line-amount-${i}`} />
    <button type="button" onClick={() => onRemove(i)} aria-label="Line hatao" className="rounded-lg p-2 text-slate-400 transition-colors hover:bg-red-50 hover:text-red-600" data-testid={`edit-slip-line-remove-${i}`}><Trash2 className="h-4 w-4" /></button>
  </div>
);

// Any number of named lines that add to or cut from the salary.
export const NamedLines = ({ lines, onChange }) => {
  const onLine = (i, patch) => onChange(lines.map((l, idx) => (idx === i ? { ...l, ...patch } : l)));
  return (
    <div className="space-y-2" data-testid="edit-slip-lines">
      <p className="text-xs font-semibold text-slate-800">Aur lines <span className="font-normal text-slate-500">(jaise Mobile allowance, Canteen)</span></p>
      {lines.map((line, i) => <LineRow key={i} line={line} i={i} onLine={onLine} onRemove={idx => onChange(lines.filter((_, j) => j !== idx))} />)}
      <Button type="button" variant="outline" onClick={() => onChange([...lines, { name: '', effect: 'add', amount: '' }])} disabled={lines.length >= 30}
        className="h-9 w-full border-dashed text-xs" data-testid="edit-slip-line-new"><Plus className="mr-1 h-4 w-4" />Line jodo</Button>
    </div>
  );
};

export const Totals = ({ slip, preview }) => {
  const cell = (label, before, after, testId) => (
    <div className="flex-1 rounded bg-slate-50 p-2"><p className="text-slate-500">{label}</p>
      <p className="font-bold tabular-nums" data-testid={testId}>{formatLedgerMoney(after)}</p>
      {Math.abs(before - after) > 0.004 && <p className="text-[10px] text-slate-400 line-through tabular-nums">{formatLedgerMoney(before)}</p>}</div>
  );
  return (
    <div className="flex gap-2 text-xs">
      {cell('Gross', slip.gross, preview.gross, 'edit-slip-new-gross')}
      {cell('Net', slip.net_salary, preview.net, 'edit-slip-new-net')}
      {cell('Staff ka baaki', slip.balance, preview.net - (slip.paid_amount || 0), 'edit-slip-new-balance')}
    </div>
  );
};
