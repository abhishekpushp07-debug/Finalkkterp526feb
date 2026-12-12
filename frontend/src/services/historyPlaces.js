// Plain words for History windows: what a module is called, what a record is called, and the list it lives in.
import { recordForPage } from './accessPolicy';

const NAMES = {
  units: 'Units', item_categories: 'Item Categories', expense_categories: 'Kharch Categories', vehicles: 'Vehicles', labour_categories: 'Labour',
  equipment: 'Equipment', hsn_codes: 'HSN Codes', bg_purposes: 'BG Purposes', site_works: 'Site Works', subcontracts: 'Subcontract', fd_master: 'FD', bg_master: 'BG', fd_bg_deleted: 'Deleted FD / BG',
  bg_charges: 'BG Charges', challans: 'Challans', bills: 'Bills', payments: 'Payments', expenses: 'Expenses', govt_receipts: 'Receipts',
  site_transfers_v2: 'Site Transfers', p2_deals: 'P2 Deals', p2_receipts: 'P2 Collections', salary_slips: 'Salary Slips', salary_staff: 'Salary Staff',
  salary_haazri: 'Salary Haazri', salary_bank_files: 'Salary Bank Files', salary_slip_links: 'Salary Slip Links',
  salary_payments: 'Salary Payments', loans_v2: 'Loans', staff_advances: 'Advances', other_income: 'Other Income', roznamcha_wallets: 'Wallets',
  roznamcha_entries: 'Wallet Entries', roznamcha_expenses: 'Wallet Kharch', pc_entries: 'PC Entries', pc_officers: 'PC Officers',
  labour_register: 'Labour Register', trip_register: 'Trip Register', kiraya_register: 'Kiraya Register', agreements: 'Agreement (har mahine)', monthly_budgets: 'Budget', special_expenses: 'Special Expenses', parties: 'Parties', items: 'Items',
  sites: 'Sites', projects: 'Projects', bank_accounts: 'Banks', users: 'Users', designations: 'Designations', opening_balances: 'Opening Balances',
  stock_transactions: 'Stock Entries', inventory_stock: 'Stock',
};
export const moduleName = module => NAMES[module] || String(module || '').replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());

const ACTIONS = { created: 'Created', create: 'Created', updated: 'Edited', update: 'Edited', deleted: 'Deleted', delete: 'Deleted' };
export const actionWord = action => ACTIONS[action] || String(action || '').replace(/_/g, ' ').replace(/^\w/, c => c.toUpperCase());
export const isDelete = action => action === 'deleted' || action === 'delete';

const NAME_KEYS = ['name', 'title', 'code', 'fd_number', 'bg_number', 'company_challan_no', 'challan_no', 'bill_no', 'invoice_no', 'payment_no',
  'expense_no', 'receipt_no', 'transfer_no', 'deal_no', 'loan_no', 'pc_no', 'entry_no', 'slip_no', 'staff_name', 'employee_name', 'vehicle_no', 'party_name',
  'account_name', 'bank_name'];
export const recordName = values => {
  if (!values || typeof values !== 'object') return '';
  const key = NAME_KEYS.find(k => typeof values[k] === 'string' && values[k].trim());
  const name = key ? values[key] : '';
  const symbol = typeof values.symbol === 'string' ? values.symbol : '';
  return symbol && name && name !== symbol ? `${name} (${symbol})` : name || symbol;
};

const MASTER_TABS = { units: 'units', item_categories: 'item-categories', expense_categories: 'expense-categories', vehicles: 'vehicles',
  labour_categories: 'labour', equipment: 'equipment', hsn_codes: 'hsn', bg_purposes: 'bg-purposes', site_works: 'site-works' };
const TAB_MODULE = { ...Object.fromEntries(Object.entries(MASTER_TABS).map(([module, tab]) => [tab, module])), services: 'item_categories' };
const LISTS = {
  challans: '/challans', bills: '/bills', payments: '/payments', expenses: '/expenses', govt_receipts: '/receipts', site_transfers_v2: '/site-transfers',
  p2_deals: '/p2', fd_master: '/fd', bg_master: '/bg', salary_slips: '/salary/slips', salary_staff: '/salary/staff', salary_haazri: '/salary/haazri', salary_bank_file: '/salary/bank-file', salary_bank_files: '/salary/bank-file', salary_slip_links: '/salary/send', salary_payments: '/salary/payments',
  loans_v2: '/loans', staff_advances: '/advances', other_income: '/other-income', roznamcha_wallets: '/roznamcha/wallets',
  roznamcha_expenses: '/roznamcha/expenses', pc_entries: '/pc', pc_officers: '/pc/officers', labour_register: '/labour-register', trip_register: '/trip-register', kiraya_register: '/kiraya-register',
  monthly_budgets: '/budget', special_expenses: '/budget', parties: '/settings/parties', items: '/settings/items', sites: '/settings/sites',
  projects: '/settings/projects', bank_accounts: '/settings/banks', users: '/settings/users', designations: '/settings/designations',
  opening_balances: '/settings/opening-balances', subcontracts: '/labour-register?tab=subcontract',
};
const LIST_PATHS = new Set(Object.values(LISTS));
const UUID = /^[a-f\d]{8}-[a-f\d-]{27}$/i;

const withoutJump = search => {
  const params = new URLSearchParams(search);
  params.delete('highlight'); params.delete('gone');
  const text = params.toString();
  return text ? `?${text}` : '';
};

// The list a record of this module lives in. Staying on the same list keeps its tab and filters. null = no list for it.
export const listPlace = (module, { pathname, search }, values) => {
  if (MASTER_TABS[module]) {
    const tab = new URLSearchParams(search).get('tab');
    const site = module === 'site_works' && values?.site_id ? `&site=${encodeURIComponent(values.site_id)}` : '';
    if (pathname === '/settings/masters' && TAB_MODULE[tab] === module) return `/settings/masters?tab=${tab}${site}`;
    return `/settings/masters?tab=${module === 'item_categories' && values?.kind === 'service' ? 'services' : MASTER_TABS[module]}${site}`;
  }
  if (!LISTS[module]) return null;
  if (module === 'subcontracts') return `${LISTS[module]}${values?.site_id ? `&site=${encodeURIComponent(values.site_id)}` : ''}`;
  if (recordForPage(pathname).module === module) {
    const parts = pathname.split('/').filter(Boolean);
    const cut = parts.findIndex(part => UUID.test(part));
    if (cut < 0) return pathname + withoutJump(search);
    const base = `/${parts.slice(0, cut).join('/')}`;
    if (LIST_PATHS.has(base)) return base;
  }
  return LISTS[module];
};

export const withHighlight = (place, recordId, gone) => {
  if (!recordId) return place;
  return `${place}${place.includes('?') ? '&' : '?'}highlight=${encodeURIComponent(recordId)}${gone ? '&gone=1' : ''}`;
};
