// Batch13 views: company money / cash flow (Q16 Q19 Q20 F06), profit (Q17 Q18 Q21 F01 F07), expenses (E01–E09 F05 D05 L05).
import { formatLedgerMoney } from '../ledger/ledgerFormat';

const money = (key, label, extra = {}) => ({ key, label, money: true, total: 'sum', ...extra });
const amount = (key, label) => ({ key, label, money: true }); // never summed: the rows are unlike things
const text = (key, label, extra = {}) => ({ key, label, ...extra });
const count = (key, label) => ({ key, label, count: true, total: 'sum' });
const chip = (key, label) => ({ key, label, status: true });
const pct = key => ({ key, label: 'Margin', signed: true, get: r => (r[key] == null ? 'No revenue' : `${Number(r[key]).toFixed(2)}%`) });

// ── Expense families (one exclusive cost population: E01 = sum of these) ──
const FAMILIES = [['supplier_bills', 'Bills'], ['payments', 'Independent payments'], ['daily_kharch', 'Daily kharch'], ['salary', 'Salary (earned)'],
  ['wallet', 'Wallet spend'], ['commission', 'P2 commission'], ['bg_charges', 'BG charges'], ['government', 'Govt deductions'], ['fd_loss', 'FD loss'],
  ['interest', 'Loan interest'], ['advance', 'Staff advance (diya − wapsi)'], ['site_transfer', 'Site transfer kharcha'], ['pc', 'PC']];   // NC-15: every cost type of the total
const familyCols = FAMILIES.map(([k, l]) => money(k, l));
const costRows = [text('date', 'Date'), text('ref', 'Ref / doc no.'), text('family_label', 'Cost type'), text('category', 'Category'),
  text('party', 'Party'), text('site', 'Site'), money('amount', 'Amount'), chip('checked_status', 'Checking')];
const expenseColumns = {
  sources: costRows, top_expenses: costRows, supplier_advance_info: [0, 1, 4, 5].map(i => costRows[i]).concat([money('amount', 'Advance baaki'), { key: 'age_days', label: 'Din se pending', count: true, over: 30 }, chip('checked_status', 'Checking')]),
  by_family: [text('family_label', 'Cost type'), count('count', 'Entries'), money('corrections', 'Minus rows'), money('amount', 'Amount')],
  by_site: [text('site', 'Site'), ...familyCols, count('count', 'Entries'), money('total', 'Total')],
  by_party: [text('party', 'Party'), ...familyCols, count('count', 'Entries'), money('total', 'Total')],
  monthly: [text('month', 'Month'), ...familyCols, count('count', 'Entries'), money('total', 'Total')],
  daily: [text('date', 'Date'), ...familyCols, count('count', 'Entries'), money('total', 'Total')],
  by_category: [text('category', 'Category'), text('family_label', 'Cost type'), count('count', 'Entries'), money('amount', 'Amount')],
  by_status: [chip('checked_status', 'Checking'), count('count', 'Entries'), money('amount', 'Amount')],
  family_bridge: [text('family_label', 'Cost type'), money('cost', 'Cost (accrual)'), money('cash', 'Money out (cash)'), money('difference', 'Cost − cash'),
    text('note', 'Why they differ', { wrap: true })],
  cash_not_cost: [text('purpose', 'Money out that is not cost'), count('count', 'Entries'), money('amount', 'Amount')],
};
const expenseTitles = { sources: 'Every cost entry (minus rows = reversals / corrections)', by_family: 'By cost type', by_site: 'By site (original site)',
  by_party: 'By party (unlinked = no party on the entry)', monthly: 'By month', daily: 'By day (monthly salary / interest sit on their period date)',
  by_category: 'By category', by_status: 'By checking status', top_expenses: 'Largest cost entries', supplier_advance_info: 'Supplier advance — total me nahi (bill aane par kharcha banega)',
  family_bridge: 'Cost vs money out, type by type', cash_not_cost: 'Money out that is not cost', cash_lines: 'Every money-out entry (bank + cash)' };
const cashLine = [text('date', 'Date'), text('account', 'Bank / wallet'), text('purpose', 'Purpose'), text('party', 'Party'), text('reference', 'Ref / doc no.'),
  text('detail', 'Details', { wrap: true }), money('amount', 'Amount'), chip('entry', 'Entry')];
const familyKeys = new Set([...FAMILIES.map(([k]) => k), 'supplier_advance_info', 'supplier_advance_old']);
const expenseTiles = [['total_expense', 'Total cost'], ...FAMILIES, ['entry_count', 'Cost entries', 'count'], ['correction_amount', 'Minus rows (corrections)'],
  ['unchecked_amount', 'Not yet checked'], ['missing_history_count', 'Needs review', 'count']];
// Zero families are hidden from the tiles (still in every table).
const expense = (tables, extra = [], lead = expenseTiles) => data => ({
  hero: true, sticky: true, tables, titles: expenseTitles, sources: ['missing_history'],
  tableColumns: { ...expenseColumns, cash_lines: cashLine }, tableLinks: ['sources', 'top_expenses', 'cash_lines', 'supplier_advance_info'],
  tiles: [...lead, ...extra].filter(([k]) => !familyKeys.has(k) || Number(data.sections?.summary?.[k])) });

// ── Profit (Q17 Q18 F07 F01) ──
const siteProfit = [text('site', 'Site'), money('recognised_revenue', 'Revenue'), money('other_income', 'Other income'), money('non_interest_cost', 'Cost (excl. interest)'),
  money('interest_cost', 'Interest'), money('gross_profit', 'Gross profit'), money('net_profit', 'Net profit'), pct('net_margin_pct')];
const profitColumns = {
  by_site: siteProfit, monthly: [text('month', 'Month'), ...siteProfit.slice(1)],
  cost_families: [text('family', 'Cost type'), count('count', 'Entries'), money('amount', 'Amount')],
  bridge: [text('line', 'Line'), amount('amount', 'Amount'), chip('kind', 'Kind')],
  profit_bridge: [text('line', 'Line'), amount('amount', 'Amount'), chip('kind', 'Kind')],
  cash_statement: [text('group', 'Group'), text('purpose', 'Purpose'), count('count', 'Entries'), money('money_in', 'Money in'), money('money_out', 'Money out'), money('net', 'Net')],
  positions: [text('block', 'Block'), text('label', 'Position'), amount('amount', 'Amount'), text('as_of', 'As of'), text('basis', 'Basis', { wrap: true })],
};
const profitTitles = { by_site: 'By original site (company-only items are their own row)', monthly: 'By month', cost_families: 'Cost by type',
  bridge: 'Revenue to net profit', profit_bridge: 'Profit — revenue to net profit', cash_statement: 'Actual money — by purpose',
  positions: 'Positions at the end date (each its own block, never added)' };
const profit = (tables, tiles) => ({ hero: true, sticky: true, tables, tiles, tableColumns: profitColumns, titles: profitTitles, sources: ['missing_history'] });
const grossProfit = { ...profit(['by_site', 'cost_families'], [['gross_profit', 'Gross profit'], ['recognised_revenue', 'Recognised revenue'],
  ['non_interest_cost', 'Cost (excl. interest)'], ['gross_margin', 'Gross margin', 'text'], ['missing_history_count', 'Needs review', 'count']]),
  tableColumns: { ...profitColumns, by_site: [text('site', 'Site'), money('recognised_revenue', 'Revenue'), money('non_interest_cost', 'Cost (excl. interest)'),
    money('gross_profit', 'Gross profit'), pct('gross_margin_pct')] } };
const netTiles = [['net_profit', 'Net profit'], ['total_income', 'Total income'], ['recognised_revenue', 'Recognised revenue'], ['other_income', 'Other income + FD interest'],
  ['non_interest_cost', 'Cost (excl. interest)'], ['interest_cost', 'Loan interest (earned)'], ['total_cost', 'Total cost'], ['gross_profit', 'Gross profit'],
  ['net_margin', 'Net margin', 'text'], ['missing_history_count', 'Needs review', 'count']];

// ── Money (Q16 Q19 Q20 F06) ──
const account = [text('account', 'Bank / wallet'), text('account_type', 'Type'), money('opening', 'Opening'), money('opening_introduced', 'Opening added'),
  money('money_in', 'Money in'), money('money_out', 'Money out'), money('transfers_in', 'Transfer in'), money('transfers_out', 'Transfer out'),
  money('closing', 'Closing'), money('difference', 'Check (0 = ties)')];
const purpose = [text('group', 'Group'), text('purpose', 'Purpose'), count('count', 'Entries'), money('bank', 'Bank'), money('cash', 'Cash'), money('amount', 'Total')];
const moneyColumns = {
  accounts: account, by_account: account, by_purpose: purpose, money_in: purpose, money_out: purpose, lines: cashLine, transfers: cashLine,
  statement: profitColumns.cash_statement, monthly: [text('month', 'Month'), money('money_in', 'Money in'), money('money_out', 'Money out'), money('net', 'Net')],
  blocks: profitColumns.positions,
  payables: [text('family_label', 'What'), text('name', 'Party / staff / loan'), text('site', 'Site'), money('amount', 'Amount')],
  fd_positions: [text('fd_no', 'FD no.'), text('bank', 'Bank'), text('maturity_date', 'Maturity'), money('funded_principal_remaining', 'Principal'),
    money('held_lien', 'Under lien'), money('withdrawable_principal', 'Free'), chip('status_as_of', 'Status')],
  bg_positions: [text('bg_no', 'BG no.'), text('site', 'Site'), text('expiry_date', 'Expiry'), money('active_exposure', 'Active exposure'), money('held_lien', 'FD lien'),
    chip('status_as_of', 'Status')],
};
moneyColumns.receivables = moneyColumns.payables;
moneyColumns.deferred_claims = moneyColumns.payables;
const moneyTitles = { accounts: 'Every bank and cash wallet (opening + in − out ± transfers = closing)', by_account: 'Every bank and cash wallet (opening + in − out ± transfers = closing)',
  by_purpose: 'Money out by purpose', money_in: 'Money in by purpose', money_out: 'Money out by purpose', lines: 'Every entry (minus rows = reversals / refunds)',
  transfers: 'Wallet transfers (custody moves, not spend)', statement: 'Cash flow by group and purpose', monthly: 'By month',
  blocks: 'Money blocks at the end date (each its own block, never added together)', payables: 'You owe', receivables: 'Owed to you',
  deferred_claims: 'Retention claims not yet earned', fd_positions: 'Fixed deposits', bg_positions: 'Bank guarantees' };
moneyColumns.disabled_wallets = account;
moneyTitles.disabled_wallets = 'Disabled wallets (not in total): listed here, never inside opening / closing';
// The disabled-wallets table follows the accounts table, and only when the company has a disabled wallet.
const withDisabled = (tables, data) => (data?.sections?.disabled_wallets?.length
  ? tables.flatMap(name => (name === 'accounts' || name === 'by_account' ? [name, 'disabled_wallets'] : [name])) : tables);
const cash = (tables, tiles, links = ['lines', 'transfers', 'fd_positions', 'bg_positions']) => data => ({ hero: true, sticky: true, tables: withDisabled(tables, data), tiles,
  tableColumns: moneyColumns, titles: moneyTitles, tableLinks: links, sources: ['missing_history'] });

// ── Q21: Insights figures + itemised difference to source profit ──
const cardValue = r => (r.type === 'currency' ? formatLedgerMoney(r.value) : r.type === 'percent' ? `${Number(r.value || 0).toFixed(2)}%` : r.value == null ? '—' : String(r.value));
const analysis = { hero: true, sticky: true, tables: ['bridge', 'cards', 'sites'], sources: ['missing_history'],
  titles: { bridge: 'Insights vs source profit, line by line (same rule; any line that differs is highlighted amber)', cards: 'Company Insights cards', sites: 'Insights site summary (profit = revenue + other income + site transfers − total expense; last row = kharcha on no site)' },
  tableColumns: {
    bridge: [text('line', 'Line'), amount('insights', 'In Insights'), amount('source', 'In source profit'), money('effect', 'Effect on profit'), chip('entry', 'Result'),
      text('why', 'Why', { wrap: true })],
    cards: [text('group', 'Group'), text('label', 'Card', { wrap: true }), { key: 'value', label: 'Value', get: cardValue }],
    sites: [text('site', 'Site'), money('revenue', 'Revenue'), money('other_income', 'Other income'), money('bills', 'Bills'), money('payments', 'Payments'),
      money('other_cost', 'Other cost'), money('total_expense', 'Total expense'), money('transfers', 'Site transfers (net)'),
      money('status_value', 'Profit / loss'), chip('status', 'Result')] },
  tiles: [['insights_net_profit', 'Insights net profit'], ['source_net_profit', 'Source net profit'], ['difference', 'Difference (source − Insights)'],
    ['differing_lines', 'Lines that differ', 'count'],
    ['insights_total_expense', 'Insights total expense'], ['source_total_cost', 'Source total cost'], ['insights_revenue', 'Insights income'],
    ['source_revenue', 'Source income'], ['site_count', 'Sites', 'count'], ['kpi_count', 'Insights cards', 'count']] };

export const PROFIT_VIEWS = {
  'Company Money Summary': cash(['blocks', 'accounts', 'payables', 'receivables', 'deferred_claims', 'fd_positions', 'bg_positions'],
    [['liquid_money', 'Bank + cash'], ['bank_balance', 'Bank'], ['cash_balance', 'Cash in wallets'], ['disabled_wallet_cash', 'Disabled wallets (not in total)'], ['total_payables', 'You owe'], ['total_receivables', 'Owed to you'],
      ['deferred_claims', 'Retention not yet earned'], ['fd_funded_principal', 'FD principal'], ['fd_under_lien', 'FD under lien'], ['fd_free_principal', 'FD free'],
      ['bg_active_exposure', 'BG exposure'], ['period_money_in', 'Money in (period)'], ['period_money_out', 'Money out (period)'],
      ['recognised_revenue', 'Income (period)'], ['source_cost', 'Cost (period)'], ['missing_history_count', 'Needs review', 'count']],
    ['payables', 'receivables', 'deferred_claims', 'fd_positions', 'bg_positions']),
  'Where Money Went': cash(['by_purpose', 'lines', 'by_account'], [['total_out', 'Money out'], ['bank_out', 'From bank'], ['cash_out', 'From cash'],
    ['internal_transfers', 'Wallet transfers (not spend)'], ['purpose_count', 'Purposes', 'count'], ['reversal_count', 'Reversals / refunds', 'count']]),
  'Cashflow Simple': cash(['by_account', 'money_in', 'money_out', 'lines', 'transfers'], [['closing', 'Closing (bank + cash)'], ['disabled_wallets_closing', 'Disabled wallets (not in total)'],
    ['opening', 'Opening'], ['disabled_wallets_opening', 'Disabled wallets at opening (not in total)'],
    ['opening_introduced', 'Opening added'], ['money_in', 'Money in'], ['money_out', 'Money out'], ['net_external', 'Net (in − out)'],
    ['transfers_in', 'Wallet transfers (custody)'], ['account_count', 'Banks + wallets', 'count']]),
  'Cash Flow Statement': cash(['statement', 'monthly', 'by_account', 'lines'], [['closing_liquid', 'Closing (bank + cash)'], ['disabled_wallets_closing', 'Disabled wallets (not in total)'],
    ['opening_liquid', 'Opening'], ['disabled_wallets_opening', 'Disabled wallets at opening (not in total)'],
    ['opening_introduced', 'Opening added'], ['net_operating', 'Operating'], ['net_investing', 'Investing (FD)'], ['net_financing', 'Financing (loans)'],
    ['net_other', 'Other / adjustments'], ['money_in', 'Money in'], ['money_out', 'Money out']]),
  'Gross Profit': grossProfit,
  'Net Profit': profit(['bridge', 'by_site', 'cost_families'], netTiles),
  'Profitability Analysis': profit(['by_site', 'monthly', 'cost_families'], netTiles),
  'Financial Summary': profit(['profit_bridge', 'cash_statement', 'positions', 'by_site'], [['net_profit', 'Net profit'], ['recognised_revenue', 'Recognised revenue'],
    ['other_income', 'Other income + FD interest'], ['total_cost', 'Total cost'], ['net_margin', 'Net margin', 'text'], ['money_in', 'Money in'], ['money_out', 'Money out'],
    ['net_cash', 'Net money (in − out)'], ['closing_liquid', 'Bank + cash at end'], ['disabled_wallet_cash', 'Disabled wallets (not in total)'], ['total_payables', 'You owe'], ['total_receivables', 'Owed to you'],
    ['fd_funded_principal', 'FD principal'], ['bg_active_exposure', 'BG exposure'], ['missing_history_count', 'Needs review', 'count']]),
  'Detailed Company Analysis': analysis,
  'Total Expense Summary': expense(['by_family', 'by_site', 'sources', 'supplier_advance_info'], [['supplier_advance_info', 'Supplier advance (total me nahi)'], ['supplier_advance_old', 'Supplier advance 30+ din purana']]),   // owner 2026-12-20
  'Site-wise Comparison': expense(['by_site', 'by_family', 'sources']),
  'Category Breakdown': expense(['by_category', 'by_family', 'sources']),
  'Monthly Trend': expense(['monthly', 'by_family', 'sources']),
  'Cash vs Accrual Split': expense(['family_bridge', 'cash_not_cost', 'cash_lines', 'sources'], [], [['total_expense', 'Total cost (accrual)'],
    ['cash_for_costs', 'Money out for costs'], ['cost_minus_cash', 'Cost − cash'], ['noncash_cost', 'Cost with no cash (P2, govt, FD loss)'],
    ['cash_not_cost', 'Money out that is not cost'], ['total_money_out', 'Total money out'], ['missing_history_count', 'Needs review', 'count']]),
  'Top Expenses': expense(['top_expenses', 'by_family'], [], [['total_expense', 'Total cost'], ['top_amount', 'Largest entries (by size)'],
    ['remaining_amount', 'All other entries (incl. minus rows)'],
    ['shown_count', 'Shown', 'count'], ['entry_count', 'Cost entries', 'count']]),
  'Party-wise Expense': expense(['by_party', 'by_family', 'sources'], [['party_count', 'Parties', 'count'], ['unlinked_amount', 'Not linked to a party']]),
  'Verification Status': expense(['by_status', 'sources'], [], [['total_expense', 'Total cost'], ['checked_amount', 'Checked'], ['unchecked_amount', 'Not yet checked'],
    ['rejected_amount', 'Rejected (still cost)'], ['entry_count', 'Cost entries', 'count']]),
  'Daily Report': expense(['daily', 'sources'], [], expenseTiles.map(t => (t[0] === 'entry_count' ? ['entry_count', 'Day rows (interest split per day)', 'count'] : t))),
  'Expenses Analysis': expense(['by_family', 'by_site', 'monthly', 'top_expenses', 'sources']),
  'Other Expenses': expense(['sources', 'by_family', 'by_site']),
  'Expense Register': expense(['sources', 'by_family', 'by_site']),
};
