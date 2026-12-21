import React from 'react';
import { ShieldCheck, ShieldAlert } from 'lucide-react';
import { money } from './lenderFormat';

const CARDS = [
  ['opening', 'Opening owed', t => t.opening_owed, 'text-slate-900'],
  ['drawn', 'Money received', t => t.principal_drawn, 'text-indigo-700'],
  ['repaid', 'Principal repaid', t => -t.principal_repaid || 0, 'text-emerald-700'],
  ['interest', 'Interest this month', t => t.interest_for_month, 'text-amber-700'],
  ['interest-paid', 'Interest paid', t => -t.interest_paid || 0, 'text-emerald-700'],
  ['closing', 'Closing owed', t => t.closing_owed, 'text-rose-700'],
];

export const LenderKpiStrip = ({ totals }) => (
  <section className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-7" data-testid="lender-statement-kpi-strip">
    <div className="col-span-2 rounded-xl border border-teal-200 bg-gradient-to-br from-teal-50 to-cyan-50 px-4 py-3 md:col-span-1" data-testid="lender-kpi-loans">
      <p className="text-[10px] font-bold uppercase tracking-wider text-teal-800">Loans</p>
      <p className="mt-1 text-xl font-black text-slate-900">{totals.loans}</p>
      <p className={`mt-1 flex items-center gap-1 text-[11px] font-bold ${totals.all_checks_passed ? 'text-emerald-700' : 'text-amber-700'}`}>
        {totals.all_checks_passed ? <ShieldCheck className="h-3.5 w-3.5" /> : <ShieldAlert className="h-3.5 w-3.5" />}
        {totals.verified}/{totals.loans} tie to paise
      </p>
    </div>
    {CARDS.map(([id, label, pick, tone]) => (
      <div key={id} className="min-w-0 rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-[0_1px_2px_rgba(15,23,42,0.04),0_8px_20px_rgba(15,23,42,0.04)]" data-testid={`lender-kpi-${id}`}>
        <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
        <p className={`mt-1 break-words font-mono text-sm font-bold tabular-nums tracking-tight sm:text-base ${tone}`}>{money(pick(totals))}</p>
      </div>
    ))}
  </section>
);
