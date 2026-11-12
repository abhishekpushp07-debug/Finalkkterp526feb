import React from 'react';
import { LedgerEntries } from '../ledger/LedgerEntries';
import { formatLedgerMoney as formatCurrency } from '../ledger/ledgerFormat';

const CARDS = [
  ['salary_entitled', 'Salary entitlement', 'text-blue-700'], ['salary_recovered_net', 'Recovered from salary', 'text-violet-700'],
  ['salary_paid_net', 'Salary paid', 'text-emerald-700'],
  ['salary_payable', 'Salary payable', 'text-amber-700'], ['advance_outstanding', 'Advance outstanding', 'text-rose-700'],
  ['closing_balance', 'Net balance', 'text-slate-900'],
];

export const StaffLedgerView = ({ ledger }) => <div className="space-y-4 min-w-0" data-testid="staff-ledger-view">
  <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-6 gap-3">
    {CARDS.map(([key, label, tone]) => <div key={key} className="p-3 bg-white border border-slate-200 rounded-lg min-w-0">
      <p className="text-xs text-slate-500">{label}</p>
      <p className={`text-lg font-bold ${tone} [overflow-wrap:anywhere]`} data-testid={`staff-ledger-${key.replace(/_/g, '-')}`}>{formatCurrency(ledger.summary?.[key] ?? 0)}</p>
    </div>)}
  </div>
  <p className="text-xs text-slate-500" data-testid="staff-ledger-basis">{ledger.basis}</p>
  {(ledger.missing_history || []).map((warning, index) => <p key={index} role="alert" className="text-sm text-amber-800" data-testid={`staff-ledger-warning-${index}`}>{warning.reason}</p>)}
  <div className="bg-white border border-slate-200 rounded-xl overflow-hidden min-w-0">
    {ledger.entries?.length ? <LedgerEntries entries={ledger.entries} /> : <p className="p-8 text-center text-slate-400" data-testid="staff-ledger-empty">No salary, advance or opening entries yet.</p>}
  </div>
</div>;
