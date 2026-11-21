// Module name + the screen where that entry opens. Photos are never copied here: only a link to their entry.
const LABELS = {
  bills: 'Bill', challans: 'Challan', payments: 'Payment', expenses: 'Daily Kharch', other_expenses: 'Other Expense',
  roznamcha_expenses: 'Roznamcha kharch', roznamcha_entries: 'Roznamcha entry', roznamcha_wallets: 'Roznamcha wallet',
  govt_receipts: 'Govt Receipt', p2_deals: 'P2 deal', p2_receipts: 'P2 receipt', salary_payments: 'Salary payment',
  salary_slips: 'Salary slip', salary_staff: 'Salary staff', staff_advances: 'Staff advance', loans_v2: 'Loan',
  loan_disbursements_v2: 'Loan drawdown', loan_payments_v2: 'Loan repayment', fd_master: 'FD', fd_cash_movements: 'FD movement',
  bg_master: 'BG', bg_charges: 'BG charge', other_income: 'Other Income', site_transfers_v2: 'Site Transfer',
  stock_transactions: 'Stock entry', stock_counts: 'Stock count', opening_balances: 'Opening balance', parties: 'Party',
  items: 'Item', item_categories: 'Item category', units: 'Unit', sites: 'Site', projects: 'Project', bank_accounts: 'Bank',
  users: 'Employee', user_has_roles: 'Employee role', user_has_direct_permissions: 'Employee permission', roles: 'Role',
  role_has_permissions: 'Role permission', designations: 'Designation', monthly_budgets: 'Budget', budget_categories: 'Budget head',
  special_expenses: 'Special Expense', wp_stage: 'Work Programme stage', checking_settings: 'Checking setting',
  bg_expenses: 'BG expense', bg_lien_events: 'BG lien', fd_income: 'FD income', p2_expenses: 'P2 expense', loans: 'Loan (old)',
  staff_advance_settlements: 'Advance settlement', bill_types: 'Bill type', party_types: 'Party type', payment_types: 'Payment type',
  bill_retention_events: 'Bill retention', bill_withholding_remittances: 'Withholding remittance', govt_receipt_events: 'Govt Receipt event',
  loan_rate_events: 'Loan rate change', wp_site_config: 'Work Programme setup', wp_stage_achieved_monthly: 'Work Programme progress',
  wp_stage_material_exec: 'Work Programme material', wp_stage_material_plan: 'Work Programme material plan', wp_stage_plan_monthly: 'Work Programme plan',
};
const DETAIL = { bills: '/bills', challans: '/challans', payments: '/payments', expenses: '/expenses', govt_receipts: '/receipts',
  p2_deals: '/p2', site_transfers_v2: '/site-transfers', roznamcha_wallets: '/roznamcha/ledger', wp_stage: '/work-programme/stage' };
const PARENT = { p2_receipts: '/p2', roznamcha_entries: '/roznamcha/ledger' };
const LIST = {
  roznamcha_expenses: '/roznamcha/expenses', roznamcha_entries: '/roznamcha/wallets', p2_receipts: '/p2', salary_payments: '/salary/payments',
  salary_slips: '/salary/slips', salary_staff: '/salary/staff', staff_advances: '/advances', loans_v2: '/loans', loan_disbursements_v2: '/loans',
  loan_payments_v2: '/loans', fd_master: '/fd', fd_cash_movements: '/fd', bg_master: '/bg', bg_charges: '/bg', other_income: '/other-income',
  other_expenses: '/other-expenses', stock_transactions: '/inventory/ledger', stock_counts: '/inventory/stock-count',
  opening_balances: '/settings/opening-balances', parties: '/settings/parties', items: '/settings/items', item_categories: '/settings/masters',
  units: '/settings/masters', sites: '/settings/sites', projects: '/settings/projects', bank_accounts: '/settings/banks', users: '/settings/users',
  user_has_roles: '/settings/users', user_has_direct_permissions: '/settings/users', roles: '/admin/access-control',
  role_has_permissions: '/admin/access-control', designations: '/settings/designations', monthly_budgets: '/budget', budget_categories: '/budget',
  special_expenses: '/budget', checking_settings: '/checking', bg_expenses: '/bg', bg_lien_events: '/bg', fd_income: '/fd', p2_expenses: '/p2',
  loans: '/loans', loan_rate_events: '/loans', staff_advance_settlements: '/advances', bill_types: '/settings/masters', party_types: '/settings/masters',
  payment_types: '/settings/masters', bill_retention_events: '/bills', bill_withholding_remittances: '/bills', govt_receipt_events: '/receipts',
  wp_site_config: '/work-programme', wp_stage_achieved_monthly: '/work-programme', wp_stage_material_exec: '/work-programme',
  wp_stage_material_plan: '/work-programme', wp_stage_plan_monthly: '/work-programme',
};

export const entryLabel = module => LABELS[module] || (module || 'Entry').replace(/_/g, ' ');

export const entryLink = (module, id, parentId) => {
  if (DETAIL[module] && id) return `${DETAIL[module]}/${id}`;
  if (PARENT[module] && parentId) return `${PARENT[module]}/${parentId}`;
  if (module === 'parties' && id) return `/settings/parties?edit=${id}`;
  return LIST[module] || null;
};

export const historyLink = (module, id) => `/admin/audit-logs?module=${encodeURIComponent(module)}&record_id=${encodeURIComponent(id)}`;
