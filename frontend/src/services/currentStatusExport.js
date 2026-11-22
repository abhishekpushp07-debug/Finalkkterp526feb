const escapeCell = value => {
  const string = typeof value === 'string' && /^[=+@\-]/.test(value) ? `'${value}` : String(value ?? '');
  return `"${string.replace(/"/g, '""')}"`;
};

export const currentStatusCSV = data => {
  const columns = [['Site', 'site_name'], ['Site Status', 'site_status'], ['Bill Value', 'total_bill_value'], ['Non-supplier payments', 'non_supplier_cost'],
    ['Other cost', 'other_cost'], ['PC', 'pc_cost'], ['Total expense excl suppl', 'total_cost'],
    ['Total Expense', 'total_expense'], ['Transfer Net', 'transfer_net_effect'], ['Gross Received', 'gross_received'], ['Cheque Received', 'cheque_received'],
    ['Recognised Govt Revenue', 'effective_revenue'], ['Other Income', 'income_from_source'], ['Retention', 'retention_money'],
    ['Current Status (earned-source)', 'status_value'], ['Salary Earned', 'salary_earned'], ['Salary Paid', 'salary_paid'],
    ['Legacy Cash Salary', 'salary_legacy_cash'], ['Salary Basis Difference', 'salary_basis_difference'],
    ['Status (cash-salary comparison)', 'cash_salary_status_value'],
    ['Supplier payment (sirf jaankari)', 'supplier_payment'], ['Advance to Supplier (sirf jaankari)', 'advance_to_supplier']];
  const segments = data.grand_totals?.status_segments;
  const rows = [...(data.site_table || []),
    ...(segments?.inactive_sites ? [{ ...segments.active, site_name: 'SUBTOTAL · active sites' }, { ...segments.inactive, site_name: 'SUBTOTAL · inactive sites' }] : []),
    { ...data.grand_totals, site_name: 'TOTAL · selected sites (active + inactive)' }];
  return [['Current Status', data.grand_totals?.calculation_basis || 'Declared source basis'],
    ['From', data.period?.from, 'To', data.period?.to], ['Scope', 'Full selected-site result · inactive sites are counted'],
    columns.map(([label]) => label), ...rows.map(row => columns.map(([, key]) => row[key]))]
    .map(row => row.map(escapeCell).join(',')).join('\r\n');
};