// Batch12 views: bank book / reconciliation (L07 R02 F10), loans & interest (Q15 D11 R01), FD / BG (D12 G01–G06).
const money = (key, label, extra = {}) => ({ key, label, money: true, total: 'sum', ...extra });
const text = (key, label, extra = {}) => ({ key, label, ...extra });
const count = (key, label, total = 'sum') => ({ key, label, count: true, ...(total ? { total } : {}) });
const chip = (key, label) => ({ key, label, status: true });
const human = (key, label) => ({ key, label, get: r => (r[key] ? String(r[key]).replace(/_/g, ' ').replace(/^\w/, c => c.toUpperCase()) : '') });
const balance = { key: 'balance', label: 'Balance', money: true };

// ── Bank book (L07 R02) and reconciliation (F10) ──
const bankEntries = [text('date', 'Date'), text('bank', 'Bank'), text('source', 'Entry', { tdsChip: true }), text('reference', 'Ref / doc no.'), text('party', 'Party'),
  text('detail', 'Details', { wrap: true }), money('credit', 'Money in'), money('debit', 'Money out'), balance, chip('entry', 'Type')];
const bankRows = [text('bank', 'Bank'), text('account_no', 'A/c no.'), money('opening', 'Opening'), money('opening_introduced', 'Opening added'),
  money('credit', 'Money in'), money('debit', 'Money out'), money('closing', 'Closing'), count('count', 'Entries')];
const bankBook = { hero: true, sticky: true, tables: ['entries', 'by_bank', 'by_source'], tableLinks: ['entries'],
  titles: { entries: 'Bank book — every entry with running balance (minus rows = reversals / refunds)', by_bank: 'By bank', by_source: 'By entry type' },
  tableColumns: { entries: bankEntries, by_bank: bankRows, by_source: [text('source', 'Entry type'), count('count', 'Entries'), money('credit', 'Money in'), money('debit', 'Money out')] },
  tiles: [['closing_balance', 'Closing balance'], ['opening_balance', 'Opening balance'], ['opening_introduced', 'Opening added in period'], ['total_credit', 'Money in'],
    ['total_debit', 'Money out'], ['entry_count', 'Entries', 'count'], ['reversal_count', 'Reversals / refunds', 'count'], ['bank_count', 'Banks', 'count']] };
// Site viewers get only entries allocated to their sites (no company opening), so the running column is a net, not a bank balance.
const bankBookView = data => (data.bank_basis !== 'site_allocated_movements_not_bank_balance' ? bankBook : {
  ...bankBook, tiles: bankBook.tiles.map(t => (t[0] === 'closing_balance' ? ['closing_balance', 'Net (your sites)'] : t)),
  tableColumns: { ...bankBook.tableColumns, entries: bankEntries.map(c => (c.key === 'balance' ? { ...c, label: 'Net (your sites)' } : c)) } });

const reconciliation = { hero: true, sticky: true, tables: ['by_bank', 'source_movements'],
  titles: { by_bank: 'Bank-wise reconciliation (opening + in − out = closing)', source_movements: 'Entries by source' },
  tableColumns: {
    by_bank: [text('bank_name', 'Bank'), text('account_no', 'A/c no.'), money('opening', 'Opening'), money('opening_introduced', 'Opening added'), money('credits', 'Money in'),
      money('debits', 'Money out'), money('balance', 'Closing'), count('transactions', 'Entries'), human('balance_history_status', 'History')],
    source_movements: [text('bank', 'Bank'), human('source', 'Source'), money('credit', 'Money in'), money('debit', 'Money out'), count('transactions', 'Entries')] },
  tiles: [['total_balance', 'Closing balance (all banks)'], ['total_opening', 'Opening'], ['total_opening_introduced', 'Opening added'], ['total_credits', 'Money in'],
    ['total_debits', 'Money out'], ['total_banks', 'Banks', 'count'], ['inactive_balance_review_count', 'Inactive with balance', 'count']] };

const siteMovements = { hero: true, sticky: true, tables: ['by_bank'], titles: { by_bank: 'Bank entries allocated to your sites' },
  tableColumns: { by_bank: [text('bank_name', 'Bank'), money('credits', 'Money in'), money('debits', 'Money out'), money('net_movements', 'Net')] },
  tiles: [['net_movements', 'Net movement (your sites)']] };

// ── Loans (Q15 D11) ──
const loanPositions = [text('loan_no', 'Loan no.'), text('loan_name', 'Loan'), text('lender', 'Lender'), text('site', 'Site'), text('start_date', 'Start'),
  money('approved_principal', 'Approved'), money('opening_principal', 'Opening principal'), money('period_opening_introduced', 'Opening added'), money('period_draws', 'Drawn'), money('period_principal_paid', 'Principal repaid'),
  money('principal_outstanding', 'Principal outstanding'), money('period_interest_accrued', 'Interest earned'), money('period_interest_paid', 'Interest paid'),
  money('interest_accrued_unpaid', 'Interest unpaid'), money('interest_due_unpaid', 'Interest due'), money('prepaid_interest', 'Prepaid'), chip('status_as_of', 'Status')];
const loanTables = { loans: 'positions', payments: 'period_payments', disbursements: 'period_draws', schedule: 'schedule' };
const loanBase = { hero: true, sticky: true, tableLinks: ['positions', 'period_payments', 'period_draws'],
  titles: { positions: 'Loans as of the end date', period_payments: 'Repayments in the period (minus rows = reversals / refunds)', period_draws: 'Drawdowns in the period (minus rows = reversals)',
    schedule: 'Interest schedule (earned per period)', opening_sources: 'Dated loan openings' },
  tableColumns: { positions: loanPositions,
    period_payments: [text('date', 'Date'), text('loan_no', 'Loan no.'), text('lender', 'Lender'), human('event_type', 'Type'), money('allocation_principal', 'Principal'),
      money('allocation_interest', 'Interest'), money('amount_total', 'Cash'), chip('entry', 'Entry')],
    period_draws: [text('date', 'Date'), text('loan_no', 'Loan no.'), text('lender', 'Lender'), text('site', 'Site'), money('amount', 'Amount'), chip('entry', 'Entry')],
    schedule: [text('loan_no', 'Loan no.'), text('period_start_date', 'From'), text('period_end_date', 'To'), money('interest_due_final', 'Interest for period'),
      money('interest_accrued', 'Earned so far'), money('interest_earned_covered', 'Covered by cash'), money('interest_unpaid_accrued', 'Unpaid'), chip('status', 'Status')],
    opening_sources: [text('effective_date', 'Date'), human('kind', 'Kind'), text('reference', 'Reference'), money('amount', 'Amount')] },
  tiles: [['verified_principal_outstanding', 'Principal outstanding'], ['verified_period_draws', 'Drawn in period'], ['verified_period_principal_paid', 'Principal repaid'],
    ['verified_period_interest_accrued', 'Interest bana (sirf jaankari)'], ['verified_period_interest_paid', 'Interest paid (byaaj diya = kharcha)'], ['verified_period_cash_paid', 'Cash paid to lenders'],
    ['verified_interest_accrued_unpaid', 'Interest unpaid'], ['verified_interest_due_unpaid', 'Interest due now'], ['verified_accrued_not_due', 'Accrued, not yet due'],
    ['verified_prepaid_interest', 'Prepaid interest'], ['verified_opening_principal', 'Opening principal'], ['verified_period_opening_introduced', 'Opening principal added'],
    ['missing_history_count', 'Needs review', 'count']], sources: ['missing_history'] };
const loanView = data => {
  const first = loanTables[data.sections?.selected_view?.type] || 'positions';
  return { ...loanBase, tables: [first, ...['positions', 'period_payments', 'period_draws', 'schedule', 'opening_sources'].filter(t => t !== first)] };
};

// ── Loan interest (R01, page of loans) ──
const loanInterest = { hero: true, sticky: true, tables: ['rows'], tableLinks: ['rows'], titles: { rows: 'Loans on this page' },
  tableColumns: { rows: [text('loan_name', 'Loan'), chip('status', 'Status'), money('opening_principal', 'Opening principal'), money('closing_principal', 'Closing principal'),
    money('period_interest_cost', 'Interest bana (sirf jaankari)'), money('period_interest_cash', 'Interest paid (byaaj diya = kharcha)'), money('closing_prepaid', 'Prepaid'),
    money('closing_accrued_unpaid', 'Accrued unpaid'), money('closing_due', 'Due now')] },
  tiles: [['period_interest_cash', 'Interest paid (byaaj diya = kharcha)'], ['period_interest_cost', 'Interest bana (sirf jaankari)'], ['closing_principal', 'Closing principal'],
    ['closing_prepaid', 'Prepaid'], ['closing_accrued_unpaid', 'Accrued unpaid'], ['excluded_legacy_count', 'Legacy loans not included', 'count']] };

// ── FD / BG (D12 G01–G06) ──
const fdPositions = [text('fd_no', 'FD no.'), text('site', 'Site'), text('bank', 'Bank'), text('start_date', 'Start'), text('maturity_date', 'Maturity'),
  count('days_to_maturity', 'Days left', null), human('funding_basis', 'Basis'), money('recorded_principal', 'Principal'), money('opening_funded_principal', 'Opening'),
  money('period_opening_introduced', 'Opening added'), money('period_funding', 'Funded'), money('period_principal_released', 'Released'), money('funded_principal_remaining', 'Remaining'), money('held_lien', 'Under lien'),
  money('withdrawable_principal', 'Free'), money('period_cash_received', 'Cash back'), money('period_interest_received', 'Interest'), money('period_principal_loss', 'Loss'), chip('status_as_of', 'Status')];
const fdMoves = [text('date', 'Date'), text('fd_no', 'FD no.'), money('principal_released', 'Principal released'), money('interest', 'Interest'),
  money('principal_loss', 'Loss'), money('cash_received', 'Cash received'), chip('entry', 'Entry')];
const bgPositions = [text('bg_no', 'BG no.'), text('site', 'Site'), text('issue_date', 'Issued'), text('expiry_date', 'Expiry'), money('recorded_amount', 'BG amount'),
  money('active_exposure', 'Active exposure'), money('held_lien', 'FD lien'), chip('status_as_of', 'Status')];
const bgCharges = [text('date', 'Date'), text('bg_no', 'BG no.'), human('type', 'Charge'), money('charge_amount', 'Amount'), money('gst_amount', 'GST'), money('total_amount', 'Total')];
const fdTiles = [['verified_funded_principal_remaining', 'FD principal (funded)'], ['verified_held_lien', 'Under BG lien'], ['verified_withdrawable_principal', 'Free to withdraw'],
  ['verified_opening_funded_principal', 'Opening'], ['verified_period_funding', 'Funded in period'], ['verified_period_principal_released', 'Principal released'],
  ['verified_period_cash_received', 'Cash received'], ['verified_period_interest_received', 'Interest received'], ['verified_period_principal_loss', 'Principal loss'],
  ['record_only_count', 'Record-only FDs', 'count'], ['missing_history_count', 'Needs review', 'count']];
const bgTiles = [['verified_active_exposure', 'Active BG exposure'], ['period_total_charges', 'Charges (with GST)'], ['period_commission', 'Commission'],
  ['period_other_charges', 'Other charges'], ['period_gst', 'GST on charges'], ['verified_unique_linked_fd_principal', 'FD principal backing BGs'], ['missing_history_count', 'Needs review', 'count']];
const instrument = { hero: true, sticky: true, sources: ['missing_history'],
  titles: { positions: 'Positions as of the end date', fd_positions: 'Fixed deposits', bg_positions: 'Bank guarantees', period_cash_movements: 'FD releases / closures in the period (minus rows = reversals)',
    period_charges: 'BG charges in the period' },
  tableColumns: { fd_positions: fdPositions, bg_positions: bgPositions, period_cash_movements: fdMoves, period_charges: bgCharges } };
const fdView = { ...instrument, tables: ['positions', 'period_cash_movements'], tableLinks: ['positions', 'period_cash_movements'], tiles: fdTiles,
  tableColumns: { ...instrument.tableColumns, positions: fdPositions } };
const bgView = (columns, tables = ['positions', 'period_charges']) => ({ ...instrument, tables, tableLinks: ['positions', 'period_charges'], tiles: bgTiles,
  tableColumns: { ...instrument.tableColumns, positions: columns } });
const linkRows = [text('bg_no', 'BG no.'), text('fd_no', 'Backed by FD'), text('site', 'Site'), money('recorded_amount', 'BG amount'), money('active_exposure', 'Active exposure'),
  money('held_lien', 'Lien held'), { key: 'fd_principal_remaining', label: 'FD principal left', money: true }, chip('status_as_of', 'Status')];
const d12Tiles = [['fd_verified_funded_principal_remaining', 'FD principal (funded)'], ['bg_verified_active_exposure', 'Active BG exposure'], ['fd_verified_held_lien', 'FD under lien'],
  ['fd_verified_withdrawable_principal', 'FD free'], ['fd_verified_period_funding', 'FD funded'], ['fd_verified_period_principal_released', 'FD released'],
  ['fd_verified_period_cash_received', 'FD cash back'], ['fd_verified_period_interest_received', 'FD interest'], ['fd_verified_period_principal_loss', 'FD loss'],
  ['bg_period_total_charges', 'BG charges'], ['bg_period_gst', 'GST on BG charges'], ['fd_missing_history_count', 'FD needs review', 'count'], ['bg_missing_history_count', 'BG needs review', 'count']];

export const FINANCE_VIEWS = {
  'Bank Book': bankBookView,
  'Bank Reconciliation': reconciliation,
  'Site Bank Movements': siteMovements,
  'Loan Source Positions': loanView,
  'Loan Interest': loanInterest,
  'FD Funded Positions': fdView,
  'FD Maturity as of Cutoff': { ...fdView, titles: { ...fdView.titles, positions: 'Open FDs by maturity date' } },
  'FD Ledger (Principal / Cash)': { ...fdView, tables: ['period_cash_movements', 'positions'] },
  'BG Exposure as of Cutoff': bgView(bgPositions),
  'BG Dated Charges': bgView(bgPositions, ['period_charges', 'positions']),
  'FD–BG Collateral': { ...bgView(linkRows, ['positions']), titles: { ...instrument.titles, positions: 'Which FD backs which BG' } },
  'FD / BG Source Positions': { ...instrument, tiles: d12Tiles, tables: ['fd_positions', 'bg_positions', 'period_cash_movements', 'period_charges'],
    tableLinks: ['fd_positions', 'bg_positions', 'period_cash_movements', 'period_charges'] },
};
