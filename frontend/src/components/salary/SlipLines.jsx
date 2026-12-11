import React from 'react';
import { formatLedgerMoney } from '../ledger/ledgerFormat';

const how = row => row.type === 'pct_of_basic' && row.name !== 'Basic' ? ` (${row.value}% of Base Salary)` : '';

const Block = ({ title, rows, total, totalLabel, tone, testId, mark }) => (
  <div className="min-w-0" data-testid={testId}>
    <p className="text-[10px] font-bold uppercase tracking-wide text-slate-400">{title}</p>
    {rows.length ? rows.map((row, i) => (
      <div key={`${row.name}-${i}`} className="flex justify-between gap-3 border-b border-slate-100 py-1" data-testid={`${testId}-line-${i}`}>
        <span className="min-w-0 break-words text-slate-700">{row.name}<span className="text-slate-400">{how(row)}</span>
          {row.working && <span className="block text-[10px] text-slate-500" data-testid={`${testId}-working-${i}`}>{row.working}</span>}
          {mark && row.code === 'salary_tds' && <span data-testid={`${testId}-tds-deposit`}
            className={`ml-2 inline-block rounded-full px-2 py-0.5 text-[10px] font-bold ${mark.status === 'Deposited' ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'}`}>{mark.text}</span>}
        </span>
        <span className={`shrink-0 tabular-nums ${tone}`}>{formatLedgerMoney(row.amount)}</span>
      </div>
    )) : <p className="py-1 text-slate-400">None</p>}
    <div className="flex justify-between gap-3 py-1 font-bold text-slate-900">
      <span>{totalLabel}</span><span className="tabular-nums" data-testid={`${testId}-total`}>{formatLedgerMoney(total)}</span>
    </div>
  </div>
);

// Every line of a salary slip exactly as payroll saved it.
export const SlipLines = ({ slip, prefix = '' }) => (
  <div className="grid gap-x-10 gap-y-3 text-xs sm:grid-cols-2" data-testid={`${prefix}slip-lines-${slip.id}`}>
    <Block title="Earnings" rows={slip.earnings || []} total={slip.gross} totalLabel="Gross" tone="text-slate-900" testId={`${prefix}slip-earnings-${slip.id}`} />
    <Block title="Deductions" rows={slip.deductions || []} total={slip.total_deductions} totalLabel="Total deductions" tone="text-red-600" testId={`${prefix}slip-deductions-${slip.id}`} mark={slip.salary_tds_deposit} />
  </div>
);
