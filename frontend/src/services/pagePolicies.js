// Explicit screen -> API permission mapping. Unknown screens are denied.
// Group pages enumerate their supported resources; they are not wildcard grants.
const specs = [
  ['dashboard', 'reports.kpi'],
  ['challans|challans/:id', 'operations.challan'],
  ['challans/new', 'operations.challan', 'create'],
  ['challans/:id/edit', 'operations.challan', 'edit'],
  ['labour-register|labour-register/subcontract-report', 'operations.labour_register'],
  ['trip-register', 'operations.trip_register'],
  ['kiraya-register', 'operations.kiraya_register'],
  ['fee-register', 'operations.fee_register'],
  ['govt-demand', 'operations.govt_demand'],
  ['bills|bills/:id', 'finance.bill'], ['bills/new', 'finance.bill', 'create'], ['bills/:id/edit', 'finance.bill', 'edit'],
  ['payments|payments/:id', 'finance.payment'], ['payments/new', 'finance.payment', 'create'], ['payments/:id/edit', 'finance.payment', 'edit'],
  ['expenses|expenses/:id', 'finance.expense'], ['expenses/new', 'finance.expense', 'create'], ['expenses/:id/edit', 'finance.expense', 'edit'],
  ['receipts|receipts/:id', 'finance.receipt'], ['receipts/new', 'finance.receipt', 'create'], ['receipts/:id/edit', 'finance.receipt', 'edit'],
  ['checking', 'workflow.checking'], ['ledgers', 'operations.ledgers'],
  ['loans|loans/statements', 'finance.loan'], ['advances', 'finance.advance'], ['audit-trail', 'operations.audit_logs'],
  ['employee-tracking', 'admin.employee_tracking'],
  ['drive', 'operations.drive'], ['owner-alerts', 'admin.owner_alerts'], ['universal-report', 'reports.dashboard'], ['settings/storage', 'operations.admin'],
  ['pc|pc/officers|pc/reports', 'finance.pc'], ['pc/new', 'finance.pc', 'create'], ['pc/:id/edit', 'finance.pc', 'edit'],
  ['audit-book', 'finance.audit_book'],
  ['reports/tds-register', 'reports.financial'],
  ['dues-advance-book', 'reports.dues_advance_book'],
  ['category-kharch-report', 'finance.expense'],
  ['site-transfers|site-transfers/:id', 'operations.site_transfer'], ['site-transfers/new', 'operations.site_transfer', 'create'],
  ['site-transfers/kpi', 'operations.site_transfer_kpi'],
  ['outstanding/payables|outstanding/receivables', 'operations.outstanding'],
  ['roznamcha/wallets|roznamcha/ledger/:walletId|roznamcha/expenses', 'finance.roznamcha'],
  ['roznamcha/transfer', 'finance.roznamcha', 'create'],
  ['p2|p2/:dealId', 'finance.p2'], ['p2/new', 'finance.p2', 'create'],
  ['fd|bg', 'finance.fd_bg'],
  ['salary|salary/staff|salary/haazri|salary/bank-file|salary/send|salary/slips|salary/payments|salary/ledger|salary/reports', 'finance.salary'],
  ['salary/payroll', 'finance.salary', 'create'],
  ['other-income', 'operations.other_income'], ['other-expenses', 'operations.other_expenses'], ['tax-office', 'finance.receipt'],
  ['company-report', 'reports.dashboard'], ['budget', 'operations.budget'], ['market-rates', 'operations.market'],
  ['inventory|inventory/stock|inventory/ledger|inventory/ledger/:itemId|inventory/reports|inventory/vehicle-fuel', 'operations.inventory'],
  ['inventory/grn/new|inventory/consumption/new|inventory/transfer/new|inventory/adjustment/new|inventory/consumptions/:id/return', 'operations.inventory', 'create'],
  ['inventory/entries/:id/edit', 'operations.inventory', 'edit'],
  ['inventory/stock-count', 'operations.stock_count'],
  ['admin/access-control', 'admin.access_control'], ['admin/audit-logs', 'admin.audit'], ['admin/company-reset', 'admin.access_control', 'delete'],
  ['settings/opening-balances', 'masters.opening_balance'],
  ['settings/projects', 'masters.project'], ['settings/sites', 'masters.site'], ['settings/parties', 'masters.party'],
  ['settings/inactive-sites', 'masters.site', 'edit'],
  ['settings/items', 'masters.item'], ['settings/banks', 'masters.bank'], ['settings/users', 'admin.user'],
  ['settings/designations', 'masters.designation'],
  ['settings/masters', ['masters.unit', 'masters.item_category', 'masters.expense_category', 'masters.vehicle', 'masters.labour_category', 'masters.equipment', 'masters.cost_center', 'masters.hsn_code', 'masters.department', 'masters.party_type', 'masters.payment_type', 'masters.bill_type']],
  ['settings/backups', 'operations.admin'], ['settings/seed-center', 'operations.seed'], ['settings/ci-pipeline', 'operations.ci'],
  // Owner only (the page and the server both refuse anyone else): phones of the Android app, and the Emergency Lock codes.
  ['settings/android-app|settings/security', 'admin.access_control'],
  // Owner / Super Admin only (owner plan 2026-12-03): the Client Portal (the page and the server both refuse anyone else).
  ['settings/client-portal', 'admin.access_control'],
  ['work-programme|work-programme/matrix/:siteId|work-programme/stage/:stageId|work-programme/boq/:siteId|work-programme/materials/:siteId|work-programme/approvals|work-programme/templates', 'operations.work_programme'],
  ['work-programme/reports|work-programme/reports/real-stock-status', 'reports.wp_reports'],
  ['reports', 'reports.simple_reports'], ['reports/expenses', 'reports.expense_reports'], ['reports/inventory', 'reports.inventory_reports'],
  ['reports/detailed', 'reports.detailed_reports'], ['reports/site-transfers', 'operations.site_transfer'],
  ['reports/roznamcha', 'reports.roznamcha_reports'], ['reports/cash-day-book', 'reports.cash_day_book'], ['reports/fd-bg', 'reports.fd_bg_reports'], ['reports/p2', 'reports.p2_reports'],
  ['reports/loan-interest', 'reports.loan_interest'], ['reports/bank-book', 'reports.bank_book'], ['reports/site-cost', 'reports.site_cost'],
  ['reports/advanced', ['reports.financial', 'reports.inventory', 'reports.projects', 'reports.parties', 'reports.operations']],
  ['insights/material-rates', 'reports.parties'], ['insights/low-stock|insights/stock-table', 'reports.inventory_reports'],
  ['reports/old', ['reports.dues_summary', 'reports.bill_register', 'reports.payment_register', 'reports.bank_book', 'reports.site_profit', 'reports.expense_register', 'reports.party_outstanding', 'reports.checking_summary', 'reports.challan_register']],
];

export const PAGE_POLICIES = specs.flatMap(([paths, resources, action = 'view']) => paths.split('|').map(path => ({
  path: `/${path}`, resources: [].concat(resources), action,
})));
const reportResources = [...new Set(PAGE_POLICIES.filter(p => p.path.startsWith('/reports')).flatMap(p => p.resources))];
PAGE_POLICIES.push({ path: '/reports/hub', resources: reportResources, action: 'view' });

export const pagePolicy = path => {
  const clean = path.split(/[?#]/)[0].replace(/\/$/, '') || '/';
  // Literal routes win over IDs (e.g. /new and /kpi).
  return PAGE_POLICIES.find(p => p.path === clean) || PAGE_POLICIES.find(p => p.path.includes(':') &&
    new RegExp(`^${p.path.replace(/:[^/]+/g, '[^/]+')}$`).test(clean));
};

export const canPermission = (user, key) => !!user && !!key &&
  (!!user.is_owner || !!user.is_super_admin || (user.permission_keys || []).includes(key));

// Every signed-in person may open these; the page shows only what that person may see
// (Employee Tracking: own time for everyone, the whole team only with admin.employee_tracking.view).
const SELF_PAGES = new Set(['/employee-tracking', '/settings/account']);   // Account: everyone's own sign out / account closing

export const canVisitPage = (user, path) => {
  if (user && SELF_PAGES.has(path.split(/[?#]/)[0].replace(/\/$/, ''))) return true;
  const policy = pagePolicy(path);
  if (!policy) return false;
  if (path.startsWith('/admin/') && !user?.is_owner && !user?.is_super_admin) return false;
  return policy.resources.some(resource => canPermission(user, `${resource}.${policy.action}`));
};