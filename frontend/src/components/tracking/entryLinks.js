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
  special_expenses: '/budget', checking_settings: '/checking', work_programme: '/work-programme',
};

export const entryLabel = module => LABELS[module] || (module || 'Entry').replace(/_/g, ' ');

export const entryLink = (module, id, parentId) => {
  if (DETAIL[module] && id) return `${DETAIL[module]}/${id}`;
  if (PARENT[module] && parentId) return `${PARENT[module]}/${parentId}`;
  if (module === 'parties' && id) return `/settings/parties?edit=${id}`;
  return LIST[module] || null;
};

export const historyLink = (module, id) => `/admin/audit-logs?module=${encodeURIComponent(module)}&record_id=${encodeURIComponent(id)}`;
