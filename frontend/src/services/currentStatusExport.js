const escapeCell = value => {
  const string = typeof value === 'string' && /^[=+@\-]/.test(value) ? `'${value}` : String(value ?? '');
  return `"${string.replace(/"/g, '""')}"`;
};

export const currentStatusCSV = data => {
  const columns = [['Site', 'site_name'], ['Bill Value', 'total_bill_value'], ['Independent Cost', 'non_supplier_cost'],
    ['Other Cost', 'other_cost'], ['Transfer Net', 'transfer_net_effect'], ['Total Cost (non-bill)', 'total_cost'],
    ['Total Expense', 'total_expense'], ['Gross Received', 'gross_received'], ['Cheque Received', 'cheque_received'],
    ['Recognised Govt Revenue', 'effective_revenue'], ['Other Income', 'income_from_source'], ['Retention', 'retention_money'],
    ['Current Status (earned-source)', 'status_value'], ['Salary Earned', 'salary_earned'], ['Salary Paid', 'salary_paid'],
    ['Legacy Cash Salary', 'salary_legacy_cash'], ['Salary Basis Difference', 'salary_basis_difference'],
    ['Status (cash-salary comparison)', 'cash_salary_status_value']];
  const rows = [...(data.site_table || []), { ...data.grand_totals, site_name: 'TOTAL · selected active sites' }];
  return [['Current Status', data.grand_totals?.calculation_basis || 'Declared source basis'],
    ['From', data.period?.from, 'To', data.period?.to], ['Scope', 'Full selected active-site result'],
    columns.map(([label]) => label), ...rows.map(row => columns.map(([, key]) => row[key]))]
    .map(row => row.map(escapeCell).join(',')).join('\r\n');
};