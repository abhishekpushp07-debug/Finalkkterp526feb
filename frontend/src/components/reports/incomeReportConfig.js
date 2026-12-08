// Batch11 views: government receipts (F04 D03), tax bridge (F09), receivables (F12), other income (D08).
const money = (key, label) => ({ key, label, money: true, total: 'sum' });
const text = (key, label, extra = {}) => ({ key, label, ...extra });
const count = (key, label) => ({ key, label, count: true, total: 'sum' });
const chip = (key, label, get) => ({ key, label, status: true, ...(get ? { get } : {}) });
const human = key => ({ key, label: key === 'type' ? 'Event' : 'Type', get: r => (r[key] ? String(r[key]).replace(/_/g, ' ').replace(/^\w/, c => c.toUpperCase()) : '') });

const receiptPositions = [text('receipt_no', 'Receipt no.'), text('ra_bill_no', 'RA bill'), text('date', 'Date'), text('site', 'Site'),
  money('recorded_gross', 'Gross'), money('recorded_deductions', 'Deductions'), money('recorded_net', 'Net cheque'), money('period_cash_received', 'Cash in period'),
  money('recoverable_tds', 'TDS to recover'), money('recoverable_gst', 'GST to recover'), money('recoverable_other', 'Other to recover'),
  money('earned_retention', 'Retention due'), money('deferred_retention', 'Retention deferred'), text('retention_due_on', 'Retention date'), chip('status', 'Position'), chip('checked', 'Checking')];
const receiptMoves = [text('date', 'Date'), text('receipt_no', 'Receipt no.'), text('site', 'Site'), human('type'), text('component', 'Part'),
  text('reference', 'Reference'), money('gross', 'Gross'), money('cash', 'Cash'), money('revenue', 'Revenue'), money('deduction_expense', 'Expensed'), chip('entry', 'Entry')];
const receiptTiles = [['verified_period_cash_received', 'Cash received (period)'], ['verified_period_gross_net', 'Gross certified (net of reversals)'],
  ['verified_period_revenue_recognized', 'Revenue recognised'], ['verified_period_deduction_expense', 'Deductions expensed'], ['verified_recoverable_now', 'Recoverable now (= Retention due)'],
  ['verified_earned_receivable', 'Govt recoverable incl. opening b/f'], ['verified_recoverable_tds', 'TDS to recover'], ['verified_recoverable_gst', 'GST to recover'], ['verified_recoverable_other', 'Other to recover'],
  ['verified_earned_retention', 'Retention due'], ['verified_deferred_retention', 'Retention deferred'], ['receipt_count', 'Receipts', 'count'], ['reversed_count', 'Reversed', 'count']];

const receivableRows = [text('family_label', 'What', { wrap: true }), text('name', 'Party / staff / loan'), text('site', 'Site'), money('amount', 'Amount')];

const incomeGroup = (key, name) => [text(key, name), count('count', 'Entries'), money('cash_amount', 'Cash'), money('bank_amount', 'Bank'), money('amount', 'Total')];
const incomeTitles = { entries: 'Other income entries', by_source: 'By income source', by_site: 'By site', by_mode: 'Cash / bank received', monthly_trend: 'Monthly' };
const incomeColumns = {
  entries: [text('entry_no', 'Entry no.'), text('date', 'Date'), text('site', 'Site'), text('income_source', 'Source'), text('received_from', 'Received from'),
    text('bank_account', 'Bank'), text('reference_no', 'Reference'), money('cash_amount', 'Cash'), money('bank_amount', 'Bank amount'), money('amount', 'Total'),
    { key: 'entry_kind', label: 'Entry', get: r => (r.entry_kind === 'fd_interest_auto' ? 'FD interest (auto)' : 'Manual') }],
  by_source: incomeGroup('income_source', 'Source'), by_site: incomeGroup('site', 'Site'),
  by_mode: [text('mode', 'Received in'), count('count', 'Parts'), money('amount', 'Amount')],
  monthly_trend: [text('month', 'Month'), count('count', 'Entries'), money('amount', 'Total')] };
const incomeTiles = [['total_amount', 'Other income'], ['cash_amount', 'Cash'], ['bank_amount', 'Bank'], ['entry_count', 'Entries', 'count'], ['source_count', 'Sources', 'count'],
  ['top_source', 'Top source', 'text'], ['largest_entry_amount', 'Largest entry'], ['fd_interest_auto_amount', 'FD interest (auto)']];
const incomeView = tables => ({ hero: true, sticky: true, tables, titles: incomeTitles, tableColumns: incomeColumns, tiles: incomeTiles });

export const INCOME_VIEWS = {
  'Government Receipt Positions': { hero: true, sticky: true, tiles: receiptTiles, tables: ['positions', 'period_movements'], tableLinks: ['positions', 'period_movements'],
    titles: { positions: 'Receipt positions as of the end date', period_movements: 'Receipts, settlements & reversals in the period (minus rows = reversals)' },
    tableColumns: { positions: receiptPositions, period_movements: receiptMoves }, sources: ['missing_history'] },
  'Tax Source Bridge': { hero: true, sticky: true, tables: ['purchase_documents', 'supplier_tax_events', 'receipt_tax_events'], tableLinks: ['purchase_documents', 'receipt_tax_events'],
    titles: { purchase_documents: 'GST on purchase bills', supplier_tax_events: 'Party withholding / remittance / retention events', receipt_tax_events: 'Govt receipt deductions & settlements' },
    tableColumns: {
      purchase_documents: [text('bill_no', 'Bill no.'), text('date', 'Date'), text('party', 'Party'), text('site', 'Site'), money('document_subtotal', 'Taxable'),
        money('document_tax', 'GST'), money('document_total', 'Bill total'), text('tax_basis', 'Basis', { wrap: true })],
      supplier_tax_events: [text('date', 'Date'), text('bill_no', 'Bill no.'), human('type'), money('amount', 'Amount'), money('cash_effect', 'Cash effect')],
      receipt_tax_events: receiptMoves },
    tiles: [['recorded_purchase_tax', 'GST on purchases'], ['purchase_taxable_amount', 'Taxable purchases'], ['purchase_document_count', 'Purchase bills', 'count'],
      ['period_withholding', 'Individual TDS withheld on bills'], ['period_tax_remitted', 'Individual TDS deposited'], ['tax_due', 'Individual TDS still to deposit'], ['opening_tax_due', 'Opening Individual TDS due'],
      ['salary_tds_period_cut', 'Salary TDS cut on slips'], ['salary_tds_period_deposited', 'Salary TDS deposited'], ['salary_tds_due', 'Salary TDS still to deposit'],
      ['salary_tds_opening_due', 'Opening Salary TDS due'],
      ['verified_recoverable_tds', 'Govt TDS to recover'], ['verified_recoverable_gst', 'Govt GST to recover'], ['verified_recoverable_other', 'Govt other to recover'],
      ['verified_period_deduction_expense', 'Govt deductions expensed'], ['missing_history_count', 'Needs review', 'count']], sources: ['missing_history'] },
  'Native Outstanding Receivables': { hero: true, sticky: true, tables: ['by_family', 'receivables', 'deferred_claims'], tableLinks: ['receivables', 'deferred_claims'],
    titles: { by_family: 'Receivable by type', receivables: 'Every receivable (gross, never netted)', deferred_claims: 'Deferred retention claims (not yet earned)' },
    tableColumns: { by_family: [text('family_label', 'What', { wrap: true }), count('count', 'Entries'), money('amount', 'Amount')], receivables: receivableRows, deferred_claims: receivableRows },
    tiles: [['verified_gross_receivables', 'Receivable (earned)'], ['verified_deferred_claims', 'Deferred retention claims'], ['earned_receipt_recoverables_amount', 'Govt recoverables'],
      ['supplier_unapplied_advance_amount', 'Advances with parties'], ['staff_advance_amount', 'Staff advances'], ['salary_overpayment_amount', 'Salary overpaid'],
      ['prepaid_loan_interest_amount', 'Prepaid loan interest'], ['p2_net_receivable_amount', 'P2 receivable'], ['receivable_count', 'Entries', 'count'],
      ['missing_history_count', 'Needs review', 'count']], sources: ['missing_history'] },
  'Other Income Register': incomeView(['entries', 'by_source', 'by_site', 'by_mode', 'monthly_trend']),
  // Other Income page's own three reports: same scoped register, different first view.
  'Source-wise Income': incomeView(['by_source', 'by_mode', 'entries']),
  'All Source Income Summary': incomeView(['by_site', 'by_source', 'by_mode', 'monthly_trend']),
  'Other Income Ledger': incomeView(['entries']),
};
