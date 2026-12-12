import React from 'react';
import { SectionReportView } from '../reports/SectionReportView';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { SALARY_REPORT_VIEWS } from './salaryReportConfig';
import { SlipEditButton } from './SlipEditButton';

const Bridge = ({ summary }) => {
  const line = (key, name, sign = '') => <div className="flex justify-between gap-4 py-1.5 border-b border-slate-100 last:border-0">
    <span className="text-slate-600">{sign} {name}</span><span className="font-semibold tabular-nums" data-testid={`salary-bridge-${key}`}>{formatLedgerMoney(summary[key])}</span></div>;
  return <section className="bg-white border border-slate-200 rounded-xl p-4 text-sm grid md:grid-cols-2 gap-6" data-testid="salary-bridge">
    <div>{line('total_earnings', 'Earnings (= gross)')}{line('employee_deductions', 'Employee deductions', '−')}{line('entitlement_before_recovery', 'Entitlement', '=')}
      {line('advance_recovered', 'Advance recovered', '−')}{line('net_payable', 'Net payable to staff', '=')}</div>
    <div>{line('gross', 'Gross')}{line('employer_pf', 'Employer PF', '+')}{line('employer_esi', 'Employer ESI', '+')}{line('ctc', 'Cost to company', '=')}</div>
  </section>;
};

// Salary Register (S01) and Payment Status (S04): each slip row has Edit; the save sends the slip to Checking again and the report reloads.
const editSlip = (row, data, testId, onRefresh) => (row.source_type === 'salary_slip' && row.source_id
  ? <SlipEditButton slipId={row.source_id} testId={testId} onDone={onRefresh} /> : null);
const WITH_EDIT = { actions: { salary_slips: editSlip }, actionLabels: { salary_slips: 'Edit' } };

export const SalaryReportView = ({ code, data, onRefresh }) => {
  const base = SALARY_REPORT_VIEWS[code];
  const view = ['S01', 'S04'].includes(code) ? { ...base, ...WITH_EDIT } : base;
  return <SectionReportView view={view} data={data} prefix="salary" onRefresh={onRefresh}
    bridge={view.bridge ? <Bridge summary={data.sections?.summary || {}} /> : null} />;
};
