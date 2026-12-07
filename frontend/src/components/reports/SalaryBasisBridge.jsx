import React from 'react';
import { formatReportMoney as formatCurrency } from '../../services/reportMoney';

export const SalaryBasisBridge = ({ totals, testId = 'salary-basis' }) => {
  if (totals?.calculation_basis !== 'earned_source_cost_v162' && totals?.salary_earned === undefined) return null;
  const facts = [
    ['earned', 'Salary earned (sirf baaki)', totals.salary_earned],
    ['paid', 'Salary paid', totals.salary_paid],
    ['difference', 'Salary TDS jama (kharcha − paid)', totals.salary_basis_difference],
    ['cash-status', 'Status · cash-salary comparison', totals.cash_salary_status_value],
  ];
  return <section className="border-y border-teal-200 bg-teal-50/60 p-3 my-3 min-w-0" data-testid={testId}>
    <p className="text-xs font-semibold text-teal-900" data-testid={`${testId}-label`}>Current Status · salary kharcha = paid + TDS jama</p>
    <dl className="grid grid-cols-2 md:grid-cols-4 gap-x-4 gap-y-3 mt-2">
      {facts.map(([key, label, value]) => <div className="min-w-0" key={key}>
        <dt className="text-xs text-slate-600">{label}</dt>
        <dd className="text-sm font-semibold text-slate-900 break-words" data-testid={`${testId}-${key}`}>{formatCurrency(value ?? 0)}</dd>
      </div>)}
    </dl>
    {!!totals.salary_legacy_cash && <p className="text-xs text-amber-900 mt-2" data-testid={`${testId}-legacy`}>Included legacy cash-basis payroll: {formatCurrency(totals.salary_legacy_cash)}</p>}
    {!!totals.salary_coverage?.unresolved_source_count && <p role="status" className="text-xs text-amber-900 mt-2" data-testid={`${testId}-coverage`}>Payroll source coverage incomplete · {totals.salary_coverage.unresolved_source_count} unresolved record(s)</p>}
  </section>;
};