// Column/tile layout of the 10 Batch7 salary reports. `total` = summary key for the footer, 'sum' = add the paise of the rows.
const money = (key, label, total = key) => ({ key, label, money: true, total });
const text = (key, label) => ({ key, label });
const count = (key, label, total = 'sum') => ({ key, label, count: true, total });
const status = { key: 'status', label: 'Status', status: true };

const slipMoney = [
  money('gross', 'Gross'), money('employee_deductions', 'Employee deductions'), money('entitlement_before_recovery', 'Entitlement'),
  money('advance_recovered', 'Advance recovered'), money('net_payable', 'Net payable'), money('paid_through_cutoff', 'Paid'),
  money('residual_due', 'Due'),
];
const employer = [money('employer_pf', 'Employer PF'), money('employer_esi', 'Employer ESI'), money('ctc', 'CTC')];
const ctcColumns = first => [first, count('staff_count', 'Headcount', null), money('gross', 'Gross', 'total_gross'),
  money('employer_pf', 'Employer PF', 'total_employer_pf'), money('employer_esi', 'Employer ESI', 'total_employer_esi'),
  money('ctc', 'CTC', 'total_ctc'), count('missing_history_count', 'Missing history', 'missing_history_count')];
const ctcTiles = [['total_gross', 'Gross salary'], ['total_employer_pf', 'Employer PF'], ['total_employer_esi', 'Employer ESI'],
  ['total_ctc', 'Total CTC'], ['staff_count', 'Staff', 'count'], ['missing_history_count', 'Missing history', 'count']];
const staffBridge = [text('staff_name', 'Staff'), text('designation', 'Designation'),
  money('opening_salary_balance', 'Opening due', 'sum'), money('opening_arrears_introduced', 'Arrears opening', 'sum'),
  money('period_salary_entitlement_change', 'Net earned', 'sum'), money('period_salary_paid', 'Paid in period', 'sum'),
  money('balance', 'Closing due', 'total_balance'), money('advance_outstanding', 'Advance', 'total_advance'),
  money('combined_balance', 'Net (due − advance)', 'sum')];
const balanceTiles = [['total_staff', 'Staff', 'count'], ['total_salary_due', 'Salary due (cumulative)'], ['total_salary_paid', 'Salary paid'],
  ['total_balance', 'Closing due'], ['total_advance', 'Advance outstanding'], ['period_salary_cost', 'Gross cost (period)'],
  ['total_ctc', 'CTC (period)'], ['missing_history_count', 'Missing history', 'count'], ['advance_outside_staff_list', 'Advance (Individuals not in Salary)']];   // NC-17

export const SALARY_REPORT_VIEWS = {
  S01: {
    tables: ['salary_slips'], link: true,
    columns: [text('month', 'Month'), text('staff_name', 'Staff'), text('designation', 'Designation'), text('sites', 'Sites'),
      { key: 'earnings', label: 'Earnings', components: true }, { key: 'employee_deduction_components', label: 'Deductions', components: true },
      ...slipMoney.slice(0, 2), money('salary_tds', 'Salary TDS'), text('salary_tds_status', 'Salary TDS deposit'), ...slipMoney.slice(2), status, ...employer],
    tiles: [['total_slips', 'Payslips', 'count'], ['staff_count', 'Staff', 'count'], ['gross', 'Gross'], ['employee_deductions', 'Employee deductions'], ['salary_tds', 'Salary TDS cut'],
      ['salary_tds_deposited', 'Salary TDS deposited'], ['salary_tds_to_deposit', 'Salary TDS to deposit'],
      ['advance_recovered', 'Advance recovered'], ['net_payable', 'Net payable'], ['paid_through_cutoff', 'Paid'], ['residual_due', 'Due'],
      ['ctc', 'CTC'], ['paid_count', 'Paid slips', 'count'], ['partial_count', 'Partial slips', 'count'], ['unpaid_count', 'Unpaid slips', 'count']],
  },
  S02: {
    tables: ['sites'],
    columns: [text('site', 'Site'), count('staff_count', 'Staff', null), count('slip_count', 'Slips'), money('gross_salary_cost', 'Gross cost'),
      ...employer, money('entitlement', 'Entitlement'), money('advance_recovered', 'Advance recovered'),
      money('paid_through_cutoff', 'Paid'), money('salary_due', 'Due')],
    tiles: [['total_sites', 'Sites', 'count'], ['staff_count', 'Staff', 'count'], ['gross_salary_cost', 'Gross cost'], ['ctc', 'CTC'],
      ['paid_through_cutoff', 'Paid (payslips)'], ['salary_due', 'Due (payslips; arrears not here)']],   // NC-16 / NC-22: opening arrears are not site cost
  },
  S03: { tables: ['staff'], columns: [...staffBridge, status], tiles: balanceTiles, sources: ['salary_sources', 'advance_sources', 'missing_history'] },
  S04: {
    tables: ['salary_slips', 'opening_arrears'], link: true,
    columns: [text('month', 'Month'), text('staff_name', 'Staff'), money('net_salary', 'Net payable', 'sum'), money('paid', 'Paid', 'sum'),
      money('balance', 'Due', 'sum'), status],
    tiles: [['total_slips', 'Payslips', 'count'], ['paid_count', 'Paid slips', 'count'], ['partial_count', 'Partial slips', 'count'], ['unpaid_count', 'Unpaid slips', 'count'],
      ['opening_arrears_count', 'Arrears openings', 'count'], ['opening_arrears_due', 'Arrears due']],
    sources: ['missing_history'],
  },
  S05: {
    tables: ['earnings', 'employee_deductions', 'employer_contributions'], bridge: true,
    columns: [text('component', 'Component'), money('amount', 'Amount', 'sum')],
    tiles: [['total_slips', 'Payslips', 'count'], ['gross', 'Gross'], ['employee_deductions', 'Employee deductions'], ['salary_tds', 'Salary TDS cut'],
      ['salary_tds_deposited', 'Salary TDS deposited'], ['salary_tds_to_deposit', 'Salary TDS to deposit'], ['net_payable', 'Net payable'], ['ctc', 'CTC']],
  },
  S06: {
    tables: ['designations'],
    columns: [text('designation', 'Designation'), count('headcount', 'Headcount'), count('slip_count', 'Slips'), ...slipMoney, ...employer],
    tiles: [['total_designations', 'Designations', 'count'], ['staff_count', 'Staff', 'count'], ['gross', 'Gross'], ['net_payable', 'Net payable'],
      ['paid_through_cutoff', 'Paid'], ['residual_due', 'Due'], ['ctc', 'CTC']],
  },
  S07: {
    tables: ['staff'],
    columns: [text('staff_name', 'Staff'), text('designation', 'Designation'), money('total_salary_due', 'Salary due (cumulative)'),
      money('total_salary_paid', 'Salary paid'), money('balance', 'Closing due', 'total_balance'), money('advance_outstanding', 'Advance', 'total_advance'),
      money('combined_balance', 'Net (due − advance)', 'sum'), money('period_earned_salary_cost', 'Gross cost (period)', 'period_salary_cost'),
      money('ctc', 'CTC (period)', 'total_ctc'), status],
    tiles: balanceTiles, sources: ['salary_sources', 'advance_sources', 'missing_history'],
  },
  CTC01: { tables: ['breakdown'], columns: ctcColumns(text('site', 'Site')), tiles: ctcTiles, sources: ['sources'] },
  CTC02: { tables: ['breakdown'], columns: ctcColumns(text('month', 'Earning month')), tiles: ctcTiles, sources: ['sources'] },
  CTC03: { tables: ['breakdown'], columns: ctcColumns(text('staff', 'Staff')), tiles: ctcTiles, sources: ['sources'] },
};

// Filter labels depend on what the date means for that report.
export const filterLabels = code => ({
  month: code === 'S03' ? 'Position at end of month' : code === 'S04' ? 'Status at end of month' : 'Earning month',
  date_from: code === 'S03' ? 'From' : 'Earned from',
  date_to: code === 'S03' ? 'Position as at' : code === 'S04' ? 'Status as at' : code.startsWith('CTC') ? 'Earned up to' : 'Up to (cash too)',
});
