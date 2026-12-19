// MADE BY frontend/scripts/export-report-views.cjs — do not edit. Website report configs for the phone pipeline.
var Intl = { NumberFormat: function (_, o) { return { format: function (v) { return __inr(v, o || {}); } }; } };
function __group(s) { var last = s.slice(-3), head = s.slice(0, -3); return head ? head.replace(/\B(?=(\d{2})+(?!\d))/g, ',') + ',' + last : last; }
function __inr(v, o) { var n = Number(v), neg = n < 0, d = o.maximumFractionDigits == null ? 2 : o.maximumFractionDigits;
  var t = Math.abs(n).toFixed(d).split('.'), s = __group(t[0]) + (t[1] && Number(t[1]) || (o.minimumFractionDigits || 0) ? '.' + t[1] : '');
  return (neg ? '-' : '') + (o.style === 'currency' ? '\u20b9' : '') + s; }
Number.prototype.toLocaleString = function (_, o) { return __inr(this, { maximumFractionDigits: (o && o.maximumFractionDigits) != null ? o.maximumFractionDigits : 3 }); };
var __defs = {}, __done = {};
function __req(id) { if (__done[id]) return __done[id].exports; var m = { exports: {} }; __done[id] = m;
  if (id.indexOf('stub:') === 0) { m.exports = new Proxy({}, { get: function () { return function () { return null; }; } }); return m.exports; }
  __defs[id](m, m.exports); return m.exports; }
__defs["react"] = function (module, exports) { module.exports = { createElement: function () { return null; }, Fragment: "f" }; };
__defs["components/reports/registerReportConfig"] = function (module, exports) {
"use strict";

Object.defineProperty(exports, "__esModule", {
  value: true
});
exports.registerView = exports.REGISTER_VIEWS = void 0;
var _react = _interopRequireDefault(__req("react"));
var _PartyStatementButton = __req("stub:components/reports/PartyStatementButton");
var _incomeReportConfig = __req("components/reports/incomeReportConfig");
var _financeReportConfig = __req("components/reports/financeReportConfig");
var _companyReportConfig = __req("components/reports/companyReportConfig");
var _progressReportConfig = __req("components/reports/progressReportConfig");
var _controlReportConfig = __req("components/reports/controlReportConfig");
function _interopRequireDefault(e) { return e && e.__esModule ? e : { default: e }; }
// Column/tile layout of the Batch10 registers (bills, payments, challans, GRN). `total: 'sum'` adds the paise of the rows.
const money = (key, label) => ({
  key,
  label,
  money: true,
  total: 'sum'
});
const text = (key, label, extra = {}) => ({
  key,
  label,
  ...extra
});
const count = (key, label, total = 'sum') => ({
  key,
  label,
  count: true,
  ...(total ? {
    total
  } : {})
});
const chip = (key, label, get) => ({
  key,
  label,
  status: true,
  ...(get ? {
    get
  } : {})
});
const human = v => v ? String(v).replace(/_/g, ' ').replace(/^\w/, c => c.toUpperCase()) : '';
const checking = chip('checked_status', 'Checking');

// ── Payments (Q22 Q23 Q24 Q26 F03 V42 L04) ──
const payRows = [text('payment_no', 'Payment no.'), text('party', 'Party'), text('date', 'Date'), text('site', 'Site'), text('bank_account', 'Bank / Cash'), {
  key: 'payment_type',
  label: 'Type',
  get: r => human(r.payment_type)
}, text('against', 'Against bills', {
  wrap: true
}), text('reversal_link', 'Linked entry'), chip('entry', 'Entry', r => r.cancelled ? 'cancelled' : r.entry), money('amount', 'Amount'), checking];
const payGroup = (key, name, get) => [{
  key,
  label: name,
  ...(get ? {
    get
  } : {})
}, count('payment_count', 'Payments'), count('count', 'Entries'), money('paid_amount', 'Paid'), money('reversed_amount', 'Reversed / refund'), money('amount', 'Net paid')];
const payColumns = {
  payments: payRows,
  by_mode: payGroup('mode', 'Mode', r => human(r.mode)),
  by_bank_account: payGroup('bank_account', 'Bank / Cash'),
  by_party_type: payGroup('party_type', 'Party type', r => human(r.party_type)),
  by_payment_type: payGroup('payment_type', 'Payment type', r => human(r.payment_type)),
  by_party: payGroup('party', 'Party'),
  by_site: payGroup('site', 'Site'),
  monthly_trend: [text('month', 'Month'), count('count', 'Entries'), money('amount', 'Net paid')]
};
const payTiles = [['net_paid_amount', 'Net paid'], ['gross_paid_amount', 'Paid'], ['reversed_amount', 'Reversed'], ['refund_amount', 'Refunds'], ['cash_amount', 'Cash'], ['bank_amount', 'Bank'], ['payment_count', 'Payments', 'count'], ['reversal_count', 'Reversals', 'count'], ['allocated_amount', 'Against bills'], ['advance_amount', 'Advance / on account'], ['unchecked_amount', 'Pending check'], ['unchecked_count', 'Unchecked', 'count']];
const statement = (row, data, testId) => /*#__PURE__*/_react.default.createElement(_PartyStatementButton.PartyStatementButton, {
  partyId: row.party_id,
  partyName: row.party,
  period: data.period,
  siteIds: data.scope?.site_ids,
  testId: testId
});
const payView = (tables, tiles = payTiles) => ({
  hero: true,
  sticky: true,
  tables,
  tiles,
  tableColumns: payColumns,
  tableLinks: ['payments'],
  actions: {
    by_party: statement
  },
  titles: {
    payments: 'Payments (minus rows = reversals / refunds)'
  }
});

// ── Bills (F02 L03) ──
const billRows = [text('bill_no', 'Bill no.'), text('party', 'Party'), text('date', 'Date'), text('site', 'Site'), {
  key: 'bill_type',
  label: 'Type',
  get: r => human(r.bill_type)
}, text('company_challan_no', 'Company Challan No', {
  wrap: true
}), text('challan_no', 'System Challan No'), text('vehicle_no', 'Vehicle No', {
  wrap: true
}), money('taxable_amount', 'Taxable'), money('tax_amount', 'GST'), money('charges_amount', 'Charges'), money('amount', 'Invoice'), money('paid_amount', 'Paid'), money('outstanding_amount', 'Outstanding'), chip('payment_status', 'Payment'), checking];
const billGroup = (key, name, get) => [{
  key,
  label: name,
  ...(get ? {
    get
  } : {})
}, count('count', 'Bills'), money('amount', 'Invoice'), money('paid_amount', 'Paid'), money('outstanding_amount', 'Outstanding')];
const billColumns = {
  bills: billRows,
  top_bills: billRows,
  by_type: billGroup('bill_type', 'Bill type', r => human(r.bill_type)),
  by_party: billGroup('party', 'Party'),
  by_site: billGroup('site', 'Site'),
  by_payment_status: [chip('payment_status', 'Payment'), count('count', 'Bills'), money('amount', 'Invoice')],
  monthly_trend: [text('month', 'Month'), count('count', 'Bills'), money('amount', 'Invoice')]
};
const billTiles = [['invoice_amount', 'Invoice value'], ['paid_amount', 'Paid'], ['outstanding_amount', 'Outstanding'], ['payable_now_amount', 'Payable now'], ['retention_held_amount', 'Retention held'], ['withholding_amount', 'Individual TDS'], ['tax_amount', 'GST'], ['bill_count', 'Bills', 'count'], ['unpaid_count', 'Unpaid', 'count'], ['partial_count', 'Part paid', 'count'], ['unchecked_count', 'Unchecked', 'count'], ['challan_bill_count', 'From challans', 'count']];
const billView = tables => ({
  hero: true,
  sticky: true,
  tables,
  tiles: billTiles,
  tableColumns: billColumns,
  tableLinks: ['bills', 'top_bills']
});

// ── Challans (O49 L09) and mismatch (O59) ──
const challanNos = [text('company_challan_no', 'Company Challan No'), text('challan_no', 'System Challan No')];
const challanRows = [...challanNos, text('vehicle_no', 'Vehicle No'), text('party', 'Party'), text('date', 'Date'), text('site', 'Site'), text('bill_nos', 'Bills', {
  wrap: true
}), text('last_bill_date', 'Last bill'), money('amount', 'Challan value'), money('billed_amount', 'Billed'), money('remaining_amount', 'To bill'), count('age_days', 'Age (days)', null), chip('billing', 'Billing'), checking];
const challanGroup = (key, name, get) => [{
  key,
  label: name,
  ...(get ? {
    get
  } : {})
}, count('count', 'Challans'), money('amount', 'Challan value'), money('billed_amount', 'Billed'), money('remaining_amount', 'To bill')];
const challanColumns = {
  challans: challanRows,
  by_billing: [chip('billing', 'Billing'), ...challanGroup('billing', '').slice(1)],
  by_party: challanGroup('party', 'Party'),
  by_site: challanGroup('site', 'Site'),
  monthly_trend: [text('month', 'Month'), count('count', 'Challans'), money('amount', 'Challan value')]
};
const pairRows = [...challanNos, text('party', 'Party'), text('date', 'Date'), text('site', 'Site'), text('bill_nos', 'Bills', {
  wrap: true
}), money('amount', 'Challan value'), money('billed_amount', 'Billed'), money('difference_amount', 'Difference'), text('quantity_note', 'Quantity gap', {
  wrap: true
}), text('reason', 'Reason', {
  wrap: true
})];
const openRows = [...challanNos, text('party', 'Party'), text('date', 'Date'), text('site', 'Site'), text('bill_nos', 'Bills so far', {
  wrap: true
}), money('amount', 'Challan value'), money('billed_amount', 'Billed'), money('remaining_amount', 'To bill'), count('age_days', 'Age (days)', null), chip('billing', 'Billing')];

// ── GRN (I15) ──
const grnColumns = {
  register: [text('txn_no', 'GRN / doc no.'), text('company_challan_no', 'Company Challan No'), text('vehicle_no', 'Vehicle No'), text('supplier', 'Supplier'), text('date', 'Date'), text('site', 'Site'), text('kind', 'Receipt type'), text('items', 'Items', {
    wrap: true
  }), count('lines', 'Lines'), money('value', 'Value')],
  by_supplier: [text('supplier', 'Supplier'), count('count', 'Receipts'), money('value', 'Value')],
  by_site: [text('site', 'Site'), count('count', 'Receipts'), money('value', 'Value')],
  monthly_trend: [text('month', 'Month'), count('count', 'Receipts'), money('value', 'Value')]
};
const REGISTER_VIEWS = exports.REGISTER_VIEWS = {
  'Payment Summary': payView(['payments', 'by_mode', 'by_party_type', 'by_site']),
  'Payments by Bank Account': payView(['by_bank_account', 'payments']),
  'Payments by Party Type': payView(['by_party_type', 'by_party', 'payments']),
  'Recent Payments': payView(['payments'], [...payTiles.slice(0, 8), ['shown_count', 'Shown', 'count'], ['available_count', 'Available', 'count']]),
  'Payments Analysis': payView(['by_payment_type', 'by_mode', 'by_party', 'by_site', 'monthly_trend', 'payments']),
  'Payment History': payView(['monthly_trend', 'by_bank_account', 'by_party', 'payments']),
  'Payment Register': payView(['payments', 'by_mode', 'by_bank_account', 'by_party']),
  'Bills Analysis': billView(['by_type', 'by_party', 'by_site', 'by_payment_status', 'monthly_trend', 'top_bills', 'bills']),
  'Bill Register': billView(['bills', 'by_party', 'by_site']),
  'Challan Register': {
    hero: true,
    sticky: true,
    tables: ['challans', 'by_billing', 'by_party', 'by_site'],
    tableColumns: challanColumns,
    tableLinks: ['challans'],
    tiles: [['challan_amount', 'Challan value'], ['billed_amount', 'Billed'], ['remaining_amount', 'To bill'], ['challan_count', 'Challans', 'count'], ['billed_count', 'Fully billed', 'count'], ['part_billed_count', 'Part billed', 'count'], ['unbilled_count', 'Unbilled', 'count'], ['unchecked_count', 'Unchecked', 'count']]
  },
  'Challan-Bill Mismatch': {
    hero: true,
    sticky: true,
    tables: ['mismatches', 'part_billed', 'unbilled', 'matched'],
    tableLinks: ['mismatches', 'part_billed', 'unbilled', 'matched'],
    titles: {
      mismatches: 'Mismatched challan ↔ bill pairs',
      part_billed: 'Part billed (still to invoice)',
      unbilled: 'Not billed yet',
      matched: 'Matched pairs'
    },
    tableColumns: {
      mismatches: pairRows,
      matched: pairRows,
      part_billed: openRows,
      unbilled: openRows
    },
    tiles: [['to_bill_amount', 'Still to bill'], ['billed_pair_count', 'Billed pairs', 'count'], ['matched_pair_count', 'Matched', 'count'], ['mismatch_count', 'Mismatches', 'count'], ['gross_difference_amount', 'Difference'], ['part_billed_count', 'Part billed', 'count'], ['part_billed_remaining_amount', 'Part billed · to bill'], ['unbilled_count', 'Unbilled', 'count'], ['unbilled_amount', 'Unbilled value']]
  },
  'GRN Register': {
    hero: true,
    sticky: true,
    tables: ['register', 'by_supplier', 'by_site', 'monthly_trend'],
    tableColumns: grnColumns,
    tableLinks: ['register'],
    tiles: [['receipt_value', 'Received value'], ['grn_count', 'Receipts', 'count'], ['receipt_line_count', 'Lines', 'count'], ['supplier_count', 'Suppliers', 'count'], ['site_count', 'Sites', 'count']]
  }
};
const registerView = data => {
  const view = data?.sections && (REGISTER_VIEWS[data.report_name] || _incomeReportConfig.INCOME_VIEWS[data.report_name] || _financeReportConfig.FINANCE_VIEWS[data.report_name] || _companyReportConfig.PROFIT_VIEWS[data.report_name] || _progressReportConfig.PROGRESS_VIEWS[data.report_name] || _controlReportConfig.CONTROL_VIEWS[data.report_name]);
  return (typeof view === 'function' ? view(data) : view) || null;
};
exports.registerView = registerView;
};
__defs["components/reports/incomeReportConfig"] = function (module, exports) {
"use strict";

Object.defineProperty(exports, "__esModule", {
  value: true
});
exports.INCOME_VIEWS = void 0;
// Batch11 views: government receipts (F04 D03), tax bridge (F09), receivables (F12), other income (D08).
const money = (key, label) => ({
  key,
  label,
  money: true,
  total: 'sum'
});
const text = (key, label, extra = {}) => ({
  key,
  label,
  ...extra
});
const count = (key, label) => ({
  key,
  label,
  count: true,
  total: 'sum'
});
const chip = (key, label, get) => ({
  key,
  label,
  status: true,
  ...(get ? {
    get
  } : {})
});
const human = key => ({
  key,
  label: key === 'type' ? 'Event' : 'Type',
  get: r => r[key] ? String(r[key]).replace(/_/g, ' ').replace(/^\w/, c => c.toUpperCase()) : ''
});
const receiptPositions = [text('receipt_no', 'Receipt no.'), text('ra_bill_no', 'RA bill'), text('date', 'Date'), text('site', 'Site'), money('recorded_gross', 'Gross'), money('recorded_deductions', 'Deductions'), money('recorded_net', 'Net cheque'), money('period_cash_received', 'Cash in period'), money('recoverable_tds', 'TDS to recover'), money('recoverable_gst', 'GST to recover'), money('recoverable_other', 'Other to recover'), money('earned_retention', 'Retention due'), money('deferred_retention', 'Retention deferred'), text('retention_due_on', 'Retention date'), chip('status', 'Position'), chip('checked', 'Checking')];
const receiptMoves = [text('date', 'Date'), text('receipt_no', 'Receipt no.'), text('site', 'Site'), human('type'), text('component', 'Part'), text('reference', 'Reference'), money('gross', 'Gross'), money('cash', 'Cash'), money('revenue', 'Revenue'), money('deduction_expense', 'Expensed'), chip('entry', 'Entry')];
const receiptTiles = [['verified_period_cash_received', 'Cash received (period)'], ['verified_period_gross_net', 'Gross certified (net of reversals)'], ['verified_period_revenue_recognized', 'Revenue recognised'], ['verified_period_deduction_expense', 'Deductions expensed'], ['verified_recoverable_now', 'Recoverable now (= Retention due)'], ['verified_earned_receivable', 'Govt recoverable incl. opening b/f'], ['verified_recoverable_tds', 'TDS to recover'], ['verified_recoverable_gst', 'GST to recover'], ['verified_recoverable_other', 'Other to recover'], ['verified_earned_retention', 'Retention due'], ['verified_deferred_retention', 'Retention deferred'], ['receipt_count', 'Receipts', 'count'], ['reversed_count', 'Reversed', 'count']];
const receivableRows = [text('family_label', 'What', {
  wrap: true
}), text('name', 'Party / staff / loan'), text('site', 'Site'), money('amount', 'Amount')];
const incomeGroup = (key, name) => [text(key, name), count('count', 'Entries'), money('cash_amount', 'Cash'), money('bank_amount', 'Bank'), money('amount', 'Total')];
const incomeTitles = {
  entries: 'Other income entries',
  by_source: 'By income source',
  by_site: 'By site',
  by_mode: 'Cash / bank received',
  monthly_trend: 'Monthly'
};
const incomeColumns = {
  entries: [text('entry_no', 'Entry no.'), text('date', 'Date'), text('site', 'Site'), text('income_source', 'Source'), text('received_from', 'Received from'), text('bank_account', 'Bank'), text('reference_no', 'Reference'), money('cash_amount', 'Cash'), money('bank_amount', 'Bank amount'), money('amount', 'Total'), {
    key: 'entry_kind',
    label: 'Entry',
    get: r => r.entry_kind === 'fd_interest_auto' ? 'FD interest (auto)' : 'Manual'
  }],
  by_source: incomeGroup('income_source', 'Source'),
  by_site: incomeGroup('site', 'Site'),
  by_mode: [text('mode', 'Received in'), count('count', 'Parts'), money('amount', 'Amount')],
  monthly_trend: [text('month', 'Month'), count('count', 'Entries'), money('amount', 'Total')]
};
const incomeTiles = [['total_amount', 'Other income'], ['cash_amount', 'Cash'], ['bank_amount', 'Bank'], ['entry_count', 'Entries', 'count'], ['source_count', 'Sources', 'count'], ['top_source', 'Top source', 'text'], ['largest_entry_amount', 'Largest entry'], ['fd_interest_auto_amount', 'FD interest (auto)']];
const incomeView = tables => ({
  hero: true,
  sticky: true,
  tables,
  titles: incomeTitles,
  tableColumns: incomeColumns,
  tiles: incomeTiles
});
const INCOME_VIEWS = exports.INCOME_VIEWS = {
  'Government Receipt Positions': {
    hero: true,
    sticky: true,
    tiles: receiptTiles,
    tables: ['positions', 'period_movements'],
    tableLinks: ['positions', 'period_movements'],
    titles: {
      positions: 'Receipt positions as of the end date',
      period_movements: 'Receipts, settlements & reversals in the period (minus rows = reversals)'
    },
    tableColumns: {
      positions: receiptPositions,
      period_movements: receiptMoves
    },
    sources: ['missing_history']
  },
  'Tax Source Bridge': {
    hero: true,
    sticky: true,
    tables: ['purchase_documents', 'supplier_tax_events', 'receipt_tax_events'],
    tableLinks: ['purchase_documents', 'receipt_tax_events'],
    titles: {
      purchase_documents: 'GST on purchase bills',
      supplier_tax_events: 'Party withholding / remittance / retention events',
      receipt_tax_events: 'Govt receipt deductions & settlements'
    },
    tableColumns: {
      purchase_documents: [text('bill_no', 'Bill no.'), text('date', 'Date'), text('party', 'Party'), text('site', 'Site'), money('document_subtotal', 'Taxable'), money('document_tax', 'GST'), money('document_total', 'Bill total'), text('tax_basis', 'Basis', {
        wrap: true
      })],
      supplier_tax_events: [text('date', 'Date'), text('bill_no', 'Bill no.'), human('type'), money('amount', 'Amount'), money('cash_effect', 'Cash effect')],
      receipt_tax_events: receiptMoves
    },
    tiles: [['recorded_purchase_tax', 'GST on purchases'], ['purchase_taxable_amount', 'Taxable purchases'], ['purchase_document_count', 'Purchase bills', 'count'], ['period_withholding', 'Individual TDS withheld on bills'], ['period_tax_remitted', 'Individual TDS deposited'], ['tax_due', 'Individual TDS still to deposit'], ['opening_tax_due', 'Opening Individual TDS due'], ['salary_tds_period_cut', 'Salary TDS cut on slips'], ['salary_tds_period_deposited', 'Salary TDS deposited'], ['salary_tds_due', 'Salary TDS still to deposit'], ['salary_tds_opening_due', 'Opening Salary TDS due'], ['verified_recoverable_tds', 'Govt TDS to recover'], ['verified_recoverable_gst', 'Govt GST to recover'], ['verified_recoverable_other', 'Govt other to recover'], ['verified_period_deduction_expense', 'Govt deductions expensed'], ['missing_history_count', 'Needs review', 'count']],
    sources: ['missing_history']
  },
  'Native Outstanding Receivables': {
    hero: true,
    sticky: true,
    tables: ['by_family', 'receivables', 'deferred_claims'],
    tableLinks: ['receivables', 'deferred_claims'],
    titles: {
      by_family: 'Receivable by type',
      receivables: 'Every receivable (gross, never netted)',
      deferred_claims: 'Deferred retention claims (not yet earned)'
    },
    tableColumns: {
      by_family: [text('family_label', 'What', {
        wrap: true
      }), count('count', 'Entries'), money('amount', 'Amount')],
      receivables: receivableRows,
      deferred_claims: receivableRows
    },
    tiles: [['verified_gross_receivables', 'Receivable (earned)'], ['verified_deferred_claims', 'Deferred retention claims'], ['earned_receipt_recoverables_amount', 'Govt recoverables'], ['supplier_unapplied_advance_amount', 'Advances with parties'], ['staff_advance_amount', 'Staff advances'], ['salary_overpayment_amount', 'Salary overpaid'], ['prepaid_loan_interest_amount', 'Prepaid loan interest'], ['p2_net_receivable_amount', 'P2 receivable'], ['receivable_count', 'Entries', 'count'], ['missing_history_count', 'Needs review', 'count']],
    sources: ['missing_history']
  },
  'Other Income Register': incomeView(['entries', 'by_source', 'by_site', 'by_mode', 'monthly_trend']),
  // Other Income page's own three reports: same scoped register, different first view.
  'Source-wise Income': incomeView(['by_source', 'by_mode', 'entries']),
  'All Source Income Summary': incomeView(['by_site', 'by_source', 'by_mode', 'monthly_trend']),
  'Other Income Ledger': incomeView(['entries'])
};
};
__defs["components/reports/financeReportConfig"] = function (module, exports) {
"use strict";

Object.defineProperty(exports, "__esModule", {
  value: true
});
exports.FINANCE_VIEWS = void 0;
// Batch12 views: bank book / reconciliation (L07 R02 F10), loans & interest (Q15 D11 R01), FD / BG (D12 G01–G06).
const money = (key, label, extra = {}) => ({
  key,
  label,
  money: true,
  total: 'sum',
  ...extra
});
const text = (key, label, extra = {}) => ({
  key,
  label,
  ...extra
});
const count = (key, label, total = 'sum') => ({
  key,
  label,
  count: true,
  ...(total ? {
    total
  } : {})
});
const chip = (key, label) => ({
  key,
  label,
  status: true
});
const human = (key, label) => ({
  key,
  label,
  get: r => r[key] ? String(r[key]).replace(/_/g, ' ').replace(/^\w/, c => c.toUpperCase()) : ''
});
const balance = {
  key: 'balance',
  label: 'Balance',
  money: true
};

// ── Bank book (L07 R02) and reconciliation (F10) ──
const bankEntries = [text('date', 'Date'), text('bank', 'Bank'), text('source', 'Entry', {
  tdsChip: true
}), text('reference', 'Ref / doc no.'), text('party', 'Party'), text('detail', 'Details', {
  wrap: true
}), money('credit', 'Money in'), money('debit', 'Money out'), balance, chip('entry', 'Type')];
const bankRows = [text('bank', 'Bank'), text('account_no', 'A/c no.'), money('opening', 'Opening'), money('opening_introduced', 'Opening added'), money('credit', 'Money in'), money('debit', 'Money out'), money('closing', 'Closing'), count('count', 'Entries')];
const bankBook = {
  hero: true,
  sticky: true,
  tables: ['entries', 'by_bank', 'by_source'],
  tableLinks: ['entries'],
  titles: {
    entries: 'Bank book — every entry with running balance (minus rows = reversals / refunds)',
    by_bank: 'By bank',
    by_source: 'By entry type'
  },
  tableColumns: {
    entries: bankEntries,
    by_bank: bankRows,
    by_source: [text('source', 'Entry type'), count('count', 'Entries'), money('credit', 'Money in'), money('debit', 'Money out')]
  },
  tiles: [['closing_balance', 'Closing balance'], ['opening_balance', 'Opening balance'], ['opening_introduced', 'Opening added in period'], ['total_credit', 'Money in'], ['total_debit', 'Money out'], ['entry_count', 'Entries', 'count'], ['reversal_count', 'Reversals / refunds', 'count'], ['bank_count', 'Banks', 'count']]
};
// Site viewers get only entries allocated to their sites (no company opening), so the running column is a net, not a bank balance.
const bankBookView = data => data.bank_basis !== 'site_allocated_movements_not_bank_balance' ? bankBook : {
  ...bankBook,
  tiles: bankBook.tiles.map(t => t[0] === 'closing_balance' ? ['closing_balance', 'Net (your sites)'] : t),
  tableColumns: {
    ...bankBook.tableColumns,
    entries: bankEntries.map(c => c.key === 'balance' ? {
      ...c,
      label: 'Net (your sites)'
    } : c)
  }
};
const reconciliation = {
  hero: true,
  sticky: true,
  tables: ['by_bank', 'source_movements'],
  titles: {
    by_bank: 'Bank-wise reconciliation (opening + in − out = closing)',
    source_movements: 'Entries by source'
  },
  tableColumns: {
    by_bank: [text('bank_name', 'Bank'), text('account_no', 'A/c no.'), money('opening', 'Opening'), money('opening_introduced', 'Opening added'), money('credits', 'Money in'), money('debits', 'Money out'), money('balance', 'Closing'), count('transactions', 'Entries'), human('balance_history_status', 'History')],
    source_movements: [text('bank', 'Bank'), human('source', 'Source'), money('credit', 'Money in'), money('debit', 'Money out'), count('transactions', 'Entries')]
  },
  tiles: [['total_balance', 'Closing balance (all banks)'], ['total_opening', 'Opening'], ['total_opening_introduced', 'Opening added'], ['total_credits', 'Money in'], ['total_debits', 'Money out'], ['total_banks', 'Banks', 'count'], ['inactive_balance_review_count', 'Inactive with balance', 'count']]
};
const siteMovements = {
  hero: true,
  sticky: true,
  tables: ['by_bank'],
  titles: {
    by_bank: 'Bank entries allocated to your sites'
  },
  tableColumns: {
    by_bank: [text('bank_name', 'Bank'), money('credits', 'Money in'), money('debits', 'Money out'), money('net_movements', 'Net')]
  },
  tiles: [['net_movements', 'Net movement (your sites)']]
};

// ── Loans (Q15 D11) ──
const loanPositions = [text('loan_no', 'Loan no.'), text('loan_name', 'Loan'), text('lender', 'Lender'), text('site', 'Site'), text('start_date', 'Start'), money('approved_principal', 'Approved'), money('opening_principal', 'Opening principal'), money('period_opening_introduced', 'Opening added'), money('period_draws', 'Drawn'), money('period_principal_paid', 'Principal repaid'), money('principal_outstanding', 'Principal outstanding'), money('period_interest_accrued', 'Interest earned'), money('period_interest_paid', 'Interest paid'), money('interest_accrued_unpaid', 'Interest unpaid'), money('interest_due_unpaid', 'Interest due'), money('prepaid_interest', 'Prepaid'), chip('status_as_of', 'Status')];
const loanTables = {
  loans: 'positions',
  payments: 'period_payments',
  disbursements: 'period_draws',
  schedule: 'schedule'
};
const loanBase = {
  hero: true,
  sticky: true,
  tableLinks: ['positions', 'period_payments', 'period_draws'],
  titles: {
    positions: 'Loans as of the end date',
    period_payments: 'Repayments in the period (minus rows = reversals / refunds)',
    period_draws: 'Drawdowns in the period (minus rows = reversals)',
    schedule: 'Interest schedule (earned per period)',
    opening_sources: 'Dated loan openings'
  },
  tableColumns: {
    positions: loanPositions,
    period_payments: [text('date', 'Date'), text('loan_no', 'Loan no.'), text('lender', 'Lender'), human('event_type', 'Type'), money('allocation_principal', 'Principal'), money('allocation_interest', 'Interest'), money('amount_total', 'Cash'), chip('entry', 'Entry')],
    period_draws: [text('date', 'Date'), text('loan_no', 'Loan no.'), text('lender', 'Lender'), text('site', 'Site'), money('amount', 'Amount'), chip('entry', 'Entry')],
    schedule: [text('loan_no', 'Loan no.'), text('period_start_date', 'From'), text('period_end_date', 'To'), money('interest_due_final', 'Interest for period'), money('interest_accrued', 'Earned so far'), money('interest_earned_covered', 'Covered by cash'), money('interest_unpaid_accrued', 'Unpaid'), chip('status', 'Status')],
    opening_sources: [text('effective_date', 'Date'), human('kind', 'Kind'), text('reference', 'Reference'), money('amount', 'Amount')]
  },
  tiles: [['verified_principal_outstanding', 'Principal outstanding'], ['verified_period_draws', 'Drawn in period'], ['verified_period_principal_paid', 'Principal repaid'], ['verified_period_interest_accrued', 'Interest bana (sirf jaankari)'], ['verified_period_interest_paid', 'Interest paid (byaaj diya = kharcha)'], ['verified_period_cash_paid', 'Cash paid to lenders'], ['verified_interest_accrued_unpaid', 'Interest unpaid'], ['verified_interest_due_unpaid', 'Interest due now'], ['verified_accrued_not_due', 'Accrued, not yet due'], ['verified_prepaid_interest', 'Prepaid interest'], ['verified_opening_principal', 'Opening principal'], ['verified_period_opening_introduced', 'Opening principal added'], ['missing_history_count', 'Needs review', 'count']],
  sources: ['missing_history']
};
const loanView = data => {
  const first = loanTables[data.sections?.selected_view?.type] || 'positions';
  return {
    ...loanBase,
    tables: [first, ...['positions', 'period_payments', 'period_draws', 'schedule', 'opening_sources'].filter(t => t !== first)]
  };
};

// ── Loan interest (R01, page of loans) ──
const loanInterest = {
  hero: true,
  sticky: true,
  tables: ['rows'],
  tableLinks: ['rows'],
  titles: {
    rows: 'Loans on this page'
  },
  tableColumns: {
    rows: [text('loan_name', 'Loan'), chip('status', 'Status'), money('opening_principal', 'Opening principal'), money('closing_principal', 'Closing principal'), money('period_interest_cost', 'Interest bana (sirf jaankari)'), money('period_interest_cash', 'Interest paid (byaaj diya = kharcha)'), money('closing_prepaid', 'Prepaid'), money('closing_accrued_unpaid', 'Accrued unpaid'), money('closing_due', 'Due now')]
  },
  tiles: [['period_interest_cash', 'Interest paid (byaaj diya = kharcha)'], ['period_interest_cost', 'Interest bana (sirf jaankari)'], ['closing_principal', 'Closing principal'], ['closing_prepaid', 'Prepaid'], ['closing_accrued_unpaid', 'Accrued unpaid'], ['excluded_legacy_count', 'Legacy loans not included', 'count']]
};

// ── FD / BG (D12 G01–G06) ──
const fdPositions = [text('fd_no', 'FD no.'), text('site', 'Site'), text('bank', 'Bank'), text('start_date', 'Start'), text('maturity_date', 'Maturity'), count('days_to_maturity', 'Days left', null), human('funding_basis', 'Basis'), money('recorded_principal', 'Principal'), money('opening_funded_principal', 'Opening'), money('period_opening_introduced', 'Opening added'), money('period_funding', 'Funded'), money('period_principal_released', 'Released'), money('funded_principal_remaining', 'Remaining'), money('held_lien', 'Under lien'), money('withdrawable_principal', 'Free'), money('period_cash_received', 'Cash back'), money('period_interest_received', 'Interest'), money('period_principal_loss', 'Loss'), chip('status_as_of', 'Status')];
const fdMoves = [text('date', 'Date'), text('fd_no', 'FD no.'), money('principal_released', 'Principal released'), money('interest', 'Interest'), money('principal_loss', 'Loss'), money('cash_received', 'Cash received'), chip('entry', 'Entry')];
const bgPositions = [text('bg_no', 'BG no.'), text('site', 'Site'), text('issue_date', 'Issued'), text('expiry_date', 'Expiry'), money('recorded_amount', 'BG amount'), money('active_exposure', 'Active exposure'), money('held_lien', 'FD lien'), chip('status_as_of', 'Status')];
const bgCharges = [text('date', 'Date'), text('bg_no', 'BG no.'), human('type', 'Charge'), money('charge_amount', 'Amount'), money('gst_amount', 'GST'), money('total_amount', 'Total')];
const fdTiles = [['verified_funded_principal_remaining', 'FD principal (funded)'], ['verified_held_lien', 'Under BG lien'], ['verified_withdrawable_principal', 'Free to withdraw'], ['verified_opening_funded_principal', 'Opening'], ['verified_period_funding', 'Funded in period'], ['verified_period_principal_released', 'Principal released'], ['verified_period_cash_received', 'Cash received'], ['verified_period_interest_received', 'Interest received'], ['verified_period_principal_loss', 'Principal loss'], ['record_only_count', 'Record-only FDs', 'count'], ['missing_history_count', 'Needs review', 'count']];
const bgTiles = [['verified_active_exposure', 'Active BG exposure'], ['period_total_charges', 'Charges (with GST)'], ['period_commission', 'Commission'], ['period_other_charges', 'Other charges'], ['period_gst', 'GST on charges'], ['verified_unique_linked_fd_principal', 'FD principal backing BGs'], ['missing_history_count', 'Needs review', 'count']];
const instrument = {
  hero: true,
  sticky: true,
  sources: ['missing_history'],
  titles: {
    positions: 'Positions as of the end date',
    fd_positions: 'Fixed deposits',
    bg_positions: 'Bank guarantees',
    period_cash_movements: 'FD releases / closures in the period (minus rows = reversals)',
    period_charges: 'BG charges in the period'
  },
  tableColumns: {
    fd_positions: fdPositions,
    bg_positions: bgPositions,
    period_cash_movements: fdMoves,
    period_charges: bgCharges
  }
};
const fdView = {
  ...instrument,
  tables: ['positions', 'period_cash_movements'],
  tableLinks: ['positions', 'period_cash_movements'],
  tiles: fdTiles,
  tableColumns: {
    ...instrument.tableColumns,
    positions: fdPositions
  }
};
const bgView = (columns, tables = ['positions', 'period_charges']) => ({
  ...instrument,
  tables,
  tableLinks: ['positions', 'period_charges'],
  tiles: bgTiles,
  tableColumns: {
    ...instrument.tableColumns,
    positions: columns
  }
});
const linkRows = [text('bg_no', 'BG no.'), text('fd_no', 'Backed by FD'), text('site', 'Site'), money('recorded_amount', 'BG amount'), money('active_exposure', 'Active exposure'), money('held_lien', 'Lien held'), {
  key: 'fd_principal_remaining',
  label: 'FD principal left',
  money: true
}, chip('status_as_of', 'Status')];
const d12Tiles = [['fd_verified_funded_principal_remaining', 'FD principal (funded)'], ['bg_verified_active_exposure', 'Active BG exposure'], ['fd_verified_held_lien', 'FD under lien'], ['fd_verified_withdrawable_principal', 'FD free'], ['fd_verified_period_funding', 'FD funded'], ['fd_verified_period_principal_released', 'FD released'], ['fd_verified_period_cash_received', 'FD cash back'], ['fd_verified_period_interest_received', 'FD interest'], ['fd_verified_period_principal_loss', 'FD loss'], ['bg_period_total_charges', 'BG charges'], ['bg_period_gst', 'GST on BG charges'], ['fd_missing_history_count', 'FD needs review', 'count'], ['bg_missing_history_count', 'BG needs review', 'count']];
const FINANCE_VIEWS = exports.FINANCE_VIEWS = {
  'Bank Book': bankBookView,
  'Bank Reconciliation': reconciliation,
  'Site Bank Movements': siteMovements,
  'Loan Source Positions': loanView,
  'Loan Interest': loanInterest,
  'FD Funded Positions': fdView,
  'FD Maturity as of Cutoff': {
    ...fdView,
    titles: {
      ...fdView.titles,
      positions: 'Open FDs by maturity date'
    }
  },
  'FD Ledger (Principal / Cash)': {
    ...fdView,
    tables: ['period_cash_movements', 'positions']
  },
  'BG Exposure as of Cutoff': bgView(bgPositions),
  'BG Dated Charges': bgView(bgPositions, ['period_charges', 'positions']),
  'FD–BG Collateral': {
    ...bgView(linkRows, ['positions']),
    titles: {
      ...instrument.titles,
      positions: 'Which FD backs which BG'
    }
  },
  'FD / BG Source Positions': {
    ...instrument,
    tiles: d12Tiles,
    tables: ['fd_positions', 'bg_positions', 'period_cash_movements', 'period_charges'],
    tableLinks: ['fd_positions', 'bg_positions', 'period_cash_movements', 'period_charges']
  }
};
};
__defs["components/reports/companyReportConfig"] = function (module, exports) {
"use strict";

Object.defineProperty(exports, "__esModule", {
  value: true
});
exports.PROFIT_VIEWS = void 0;
var _ledgerFormat = __req("components/ledger/ledgerFormat");
// Batch13 views: company money / cash flow (Q16 Q19 Q20 F06), profit (Q17 Q18 Q21 F01 F07), expenses (E01–E09 F05 D05 L05).

const money = (key, label, extra = {}) => ({
  key,
  label,
  money: true,
  total: 'sum',
  ...extra
});
const amount = (key, label) => ({
  key,
  label,
  money: true
}); // never summed: the rows are unlike things
const text = (key, label, extra = {}) => ({
  key,
  label,
  ...extra
});
const count = (key, label) => ({
  key,
  label,
  count: true,
  total: 'sum'
});
const chip = (key, label) => ({
  key,
  label,
  status: true
});
const pct = key => ({
  key,
  label: 'Margin',
  signed: true,
  get: r => r[key] == null ? 'No revenue' : `${Number(r[key]).toFixed(2)}%`
});

// ── Expense families (one exclusive cost population: E01 = sum of these) ──
const FAMILIES = [['supplier_bills', 'Bills'], ['payments', 'Independent payments'], ['daily_kharch', 'Daily kharch'], ['salary', 'Salary (earned)'], ['wallet', 'Wallet spend'], ['commission', 'P2 commission'], ['bg_charges', 'BG charges'], ['government', 'Govt deductions'], ['fd_loss', 'FD loss'], ['interest', 'Loan interest'], ['advance', 'Staff advance (diya − wapsi)'], ['site_transfer', 'Site transfer kharcha'], ['pc', 'PC']]; // NC-15: every cost type of the total
const familyCols = FAMILIES.map(([k, l]) => money(k, l));
const costRows = [text('date', 'Date'), text('ref', 'Ref / doc no.'), text('family_label', 'Cost type'), text('category', 'Category'), text('party', 'Party'), text('site', 'Site'), money('amount', 'Amount'), chip('checked_status', 'Checking')];
const expenseColumns = {
  sources: costRows,
  top_expenses: costRows,
  supplier_advance_info: [0, 1, 4, 5].map(i => costRows[i]).concat([money('amount', 'Advance baaki'), {
    key: 'age_days',
    label: 'Din se pending',
    count: true,
    over: 29
  }, chip('checked_status', 'Checking')]),
  by_family: [text('family_label', 'Cost type'), count('count', 'Entries'), money('corrections', 'Minus rows'), money('amount', 'Amount')],
  by_site: [text('site', 'Site'), ...familyCols, count('count', 'Entries'), money('total', 'Total')],
  by_party: [text('party', 'Party'), ...familyCols, count('count', 'Entries'), money('total', 'Total')],
  monthly: [text('month', 'Month'), ...familyCols, count('count', 'Entries'), money('total', 'Total')],
  daily: [text('date', 'Date'), ...familyCols, count('count', 'Entries'), money('total', 'Total')],
  by_category: [text('category', 'Category'), text('family_label', 'Cost type'), count('count', 'Entries'), money('amount', 'Amount')],
  by_status: [chip('checked_status', 'Checking'), count('count', 'Entries'), money('amount', 'Amount')],
  family_bridge: [text('family_label', 'Cost type'), money('cost', 'Cost (accrual)'), money('cash', 'Money out (cash)'), money('difference', 'Cost − cash'), text('note', 'Why they differ', {
    wrap: true
  })],
  cash_not_cost: [text('purpose', 'Money out that is not cost'), count('count', 'Entries'), money('amount', 'Amount')]
};
const expenseTitles = {
  sources: 'Every cost entry (minus rows = reversals / corrections)',
  by_family: 'By cost type',
  by_site: 'By site (original site)',
  by_party: 'By party (unlinked = no party on the entry)',
  monthly: 'By month',
  daily: 'By day (monthly salary / interest sit on their period date)',
  by_category: 'By category',
  by_status: 'By checking status',
  top_expenses: 'Largest cost entries',
  supplier_advance_info: 'Supplier advance — total me nahi (bill aane par kharcha banega)',
  family_bridge: 'Cost vs money out, type by type',
  cash_not_cost: 'Money out that is not cost',
  cash_lines: 'Every money-out entry (bank + cash)'
};
const cashLine = [text('date', 'Date'), text('account', 'Bank / wallet'), text('purpose', 'Purpose'), text('party', 'Party'), text('reference', 'Ref / doc no.'), text('detail', 'Details', {
  wrap: true
}), money('amount', 'Amount'), chip('entry', 'Entry')];
const familyKeys = new Set([...FAMILIES.map(([k]) => k), 'supplier_advance_info', 'supplier_advance_old']);
const expenseTiles = [['total_expense', 'Total cost'], ...FAMILIES, ['entry_count', 'Cost entries', 'count'], ['correction_amount', 'Minus rows (corrections)'], ['unchecked_amount', 'Not yet checked'], ['missing_history_count', 'Needs review', 'count']];
// Zero families are hidden from the tiles (still in every table).
const expense = (tables, extra = [], lead = expenseTiles) => data => ({
  hero: true,
  sticky: true,
  tables,
  titles: expenseTitles,
  sources: ['missing_history'],
  tableColumns: {
    ...expenseColumns,
    cash_lines: cashLine
  },
  tableLinks: ['sources', 'top_expenses', 'cash_lines', 'supplier_advance_info'],
  tiles: [...lead, ...extra].filter(([k]) => !familyKeys.has(k) || Number(data.sections?.summary?.[k]))
});

// ── Profit (Q17 Q18 F07 F01) ──
const siteProfit = [text('site', 'Site'), money('recognised_revenue', 'Revenue'), money('other_income', 'Other income'), money('non_interest_cost', 'Cost (excl. interest)'), money('interest_cost', 'Interest'), money('gross_profit', 'Gross profit'), money('net_profit', 'Net profit'), pct('net_margin_pct')];
const profitColumns = {
  by_site: siteProfit,
  monthly: [text('month', 'Month'), ...siteProfit.slice(1)],
  cost_families: [text('family', 'Cost type'), count('count', 'Entries'), money('amount', 'Amount')],
  bridge: [text('line', 'Line'), amount('amount', 'Amount'), chip('kind', 'Kind')],
  profit_bridge: [text('line', 'Line'), amount('amount', 'Amount'), chip('kind', 'Kind')],
  cash_statement: [text('group', 'Group'), text('purpose', 'Purpose'), count('count', 'Entries'), money('money_in', 'Money in'), money('money_out', 'Money out'), money('net', 'Net')],
  positions: [text('block', 'Block'), text('label', 'Position'), amount('amount', 'Amount'), text('as_of', 'As of'), text('basis', 'Basis', {
    wrap: true
  })]
};
const profitTitles = {
  by_site: 'By original site (company-only items are their own row)',
  monthly: 'By month',
  cost_families: 'Cost by type',
  bridge: 'Revenue to net profit',
  profit_bridge: 'Profit — revenue to net profit',
  cash_statement: 'Actual money — by purpose',
  positions: 'Positions at the end date (each its own block, never added)'
};
const profit = (tables, tiles) => ({
  hero: true,
  sticky: true,
  tables,
  tiles,
  tableColumns: profitColumns,
  titles: profitTitles,
  sources: ['missing_history']
});
const grossProfit = {
  ...profit(['by_site', 'cost_families'], [['gross_profit', 'Gross profit'], ['recognised_revenue', 'Recognised revenue'], ['non_interest_cost', 'Cost (excl. interest)'], ['gross_margin', 'Gross margin', 'text'], ['missing_history_count', 'Needs review', 'count']]),
  tableColumns: {
    ...profitColumns,
    by_site: [text('site', 'Site'), money('recognised_revenue', 'Revenue'), money('non_interest_cost', 'Cost (excl. interest)'), money('gross_profit', 'Gross profit'), pct('gross_margin_pct')]
  }
};
const netTiles = [['net_profit', 'Net profit'], ['total_income', 'Total income'], ['recognised_revenue', 'Recognised revenue'], ['other_income', 'Other income + FD interest'], ['non_interest_cost', 'Cost (excl. interest)'], ['interest_cost', 'Loan interest (earned)'], ['total_cost', 'Total cost'], ['gross_profit', 'Gross profit'], ['net_margin', 'Net margin', 'text'], ['missing_history_count', 'Needs review', 'count']];

// ── Money (Q16 Q19 Q20 F06) ──
const account = [text('account', 'Bank / wallet'), text('account_type', 'Type'), money('opening', 'Opening'), money('opening_introduced', 'Opening added'), money('money_in', 'Money in'), money('money_out', 'Money out'), money('transfers_in', 'Transfer in'), money('transfers_out', 'Transfer out'), money('closing', 'Closing'), money('difference', 'Check (0 = ties)')];
const purpose = [text('group', 'Group'), text('purpose', 'Purpose'), count('count', 'Entries'), money('bank', 'Bank'), money('cash', 'Cash'), money('amount', 'Total')];
const moneyColumns = {
  accounts: account,
  by_account: account,
  by_purpose: purpose,
  money_in: purpose,
  money_out: purpose,
  lines: cashLine,
  transfers: cashLine,
  statement: profitColumns.cash_statement,
  monthly: [text('month', 'Month'), money('money_in', 'Money in'), money('money_out', 'Money out'), money('net', 'Net')],
  blocks: profitColumns.positions,
  payables: [text('family_label', 'What'), text('name', 'Party / staff / loan'), text('site', 'Site'), money('amount', 'Amount')],
  fd_positions: [text('fd_no', 'FD no.'), text('bank', 'Bank'), text('maturity_date', 'Maturity'), money('funded_principal_remaining', 'Principal'), money('held_lien', 'Under lien'), money('withdrawable_principal', 'Free'), chip('status_as_of', 'Status')],
  bg_positions: [text('bg_no', 'BG no.'), text('site', 'Site'), text('expiry_date', 'Expiry'), money('active_exposure', 'Active exposure'), money('held_lien', 'FD lien'), chip('status_as_of', 'Status')]
};
moneyColumns.receivables = moneyColumns.payables;
moneyColumns.deferred_claims = moneyColumns.payables;
const moneyTitles = {
  accounts: 'Every bank and cash wallet (opening + in − out ± transfers = closing)',
  by_account: 'Every bank and cash wallet (opening + in − out ± transfers = closing)',
  by_purpose: 'Money out by purpose',
  money_in: 'Money in by purpose',
  money_out: 'Money out by purpose',
  lines: 'Every entry (minus rows = reversals / refunds)',
  transfers: 'Wallet transfers (custody moves, not spend)',
  statement: 'Cash flow by group and purpose',
  monthly: 'By month',
  blocks: 'Money blocks at the end date (each its own block, never added together)',
  payables: 'You owe',
  receivables: 'Owed to you',
  deferred_claims: 'Retention claims not yet earned',
  fd_positions: 'Fixed deposits',
  bg_positions: 'Bank guarantees'
};
moneyColumns.disabled_wallets = account;
moneyTitles.disabled_wallets = 'Disabled wallets (not in total): listed here, never inside opening / closing';
// The disabled-wallets table follows the accounts table, and only when the company has a disabled wallet.
const withDisabled = (tables, data) => data?.sections?.disabled_wallets?.length ? tables.flatMap(name => name === 'accounts' || name === 'by_account' ? [name, 'disabled_wallets'] : [name]) : tables;
const cash = (tables, tiles, links = ['lines', 'transfers', 'fd_positions', 'bg_positions']) => data => ({
  hero: true,
  sticky: true,
  tables: withDisabled(tables, data),
  tiles,
  tableColumns: moneyColumns,
  titles: moneyTitles,
  tableLinks: links,
  sources: ['missing_history']
});

// ── Q21: Insights figures + itemised difference to source profit ──
const cardValue = r => r.type === 'currency' ? (0, _ledgerFormat.formatLedgerMoney)(r.value) : r.type === 'percent' ? `${Number(r.value || 0).toFixed(2)}%` : r.value == null ? '—' : String(r.value);
const analysis = {
  hero: true,
  sticky: true,
  tables: ['bridge', 'cards', 'sites'],
  sources: ['missing_history'],
  titles: {
    bridge: 'Insights vs source profit, line by line (same rule; any line that differs is highlighted amber)',
    cards: 'Company Insights cards',
    sites: 'Insights site summary (profit = revenue + other income + site transfers − total expense; last row = kharcha on no site)'
  },
  tableColumns: {
    bridge: [text('line', 'Line'), amount('insights', 'In Insights'), amount('source', 'In source profit'), money('effect', 'Effect on profit'), chip('entry', 'Result'), text('why', 'Why', {
      wrap: true
    })],
    cards: [text('group', 'Group'), text('label', 'Card', {
      wrap: true
    }), {
      key: 'value',
      label: 'Value',
      get: cardValue
    }],
    sites: [text('site', 'Site'), money('revenue', 'Revenue'), money('other_income', 'Other income'), money('bills', 'Bills'), money('payments', 'Payments'), money('other_cost', 'Other cost'), money('total_expense', 'Total expense'), money('transfers', 'Site transfers (net)'), money('status_value', 'Profit / loss'), chip('status', 'Result')]
  },
  tiles: [['insights_net_profit', 'Insights net profit'], ['source_net_profit', 'Source net profit'], ['difference', 'Difference (source − Insights)'], ['differing_lines', 'Lines that differ', 'count'], ['insights_total_expense', 'Insights total expense'], ['source_total_cost', 'Source total cost'], ['insights_revenue', 'Insights income'], ['source_revenue', 'Source income'], ['site_count', 'Sites', 'count'], ['kpi_count', 'Insights cards', 'count']]
};
const PROFIT_VIEWS = exports.PROFIT_VIEWS = {
  'Company Money Summary': cash(['blocks', 'accounts', 'payables', 'receivables', 'deferred_claims', 'fd_positions', 'bg_positions'], [['liquid_money', 'Bank + cash'], ['bank_balance', 'Bank'], ['cash_balance', 'Cash in wallets'], ['disabled_wallet_cash', 'Disabled wallets (not in total)'], ['total_payables', 'You owe'], ['total_receivables', 'Owed to you'], ['deferred_claims', 'Retention not yet earned'], ['fd_funded_principal', 'FD principal'], ['fd_under_lien', 'FD under lien'], ['fd_free_principal', 'FD free'], ['bg_active_exposure', 'BG exposure'], ['period_money_in', 'Money in (period)'], ['period_money_out', 'Money out (period)'], ['recognised_revenue', 'Income (period)'], ['source_cost', 'Cost (period)'], ['missing_history_count', 'Needs review', 'count']], ['payables', 'receivables', 'deferred_claims', 'fd_positions', 'bg_positions']),
  'Where Money Went': cash(['by_purpose', 'lines', 'by_account'], [['total_out', 'Money out'], ['bank_out', 'From bank'], ['cash_out', 'From cash'], ['internal_transfers', 'Wallet transfers (not spend)'], ['purpose_count', 'Purposes', 'count'], ['reversal_count', 'Reversals / refunds', 'count']]),
  'Cashflow Simple': cash(['by_account', 'money_in', 'money_out', 'lines', 'transfers'], [['closing', 'Closing (bank + cash)'], ['disabled_wallets_closing', 'Disabled wallets (not in total)'], ['opening', 'Opening'], ['disabled_wallets_opening', 'Disabled wallets at opening (not in total)'], ['opening_introduced', 'Opening added'], ['money_in', 'Money in'], ['money_out', 'Money out'], ['net_external', 'Net (in − out)'], ['transfers_in', 'Wallet transfers (custody)'], ['account_count', 'Banks + wallets', 'count']]),
  'Cash Flow Statement': cash(['statement', 'monthly', 'by_account', 'lines'], [['closing_liquid', 'Closing (bank + cash)'], ['disabled_wallets_closing', 'Disabled wallets (not in total)'], ['opening_liquid', 'Opening'], ['disabled_wallets_opening', 'Disabled wallets at opening (not in total)'], ['opening_introduced', 'Opening added'], ['net_operating', 'Operating'], ['net_investing', 'Investing (FD)'], ['net_financing', 'Financing (loans)'], ['net_other', 'Other / adjustments'], ['money_in', 'Money in'], ['money_out', 'Money out']]),
  'Gross Profit': grossProfit,
  'Net Profit': profit(['bridge', 'by_site', 'cost_families'], netTiles),
  'Profitability Analysis': profit(['by_site', 'monthly', 'cost_families'], netTiles),
  'Financial Summary': profit(['profit_bridge', 'cash_statement', 'positions', 'by_site'], [['net_profit', 'Net profit'], ['recognised_revenue', 'Recognised revenue'], ['other_income', 'Other income + FD interest'], ['total_cost', 'Total cost'], ['net_margin', 'Net margin', 'text'], ['money_in', 'Money in'], ['money_out', 'Money out'], ['net_cash', 'Net money (in − out)'], ['closing_liquid', 'Bank + cash at end'], ['disabled_wallet_cash', 'Disabled wallets (not in total)'], ['total_payables', 'You owe'], ['total_receivables', 'Owed to you'], ['fd_funded_principal', 'FD principal'], ['bg_active_exposure', 'BG exposure'], ['missing_history_count', 'Needs review', 'count']]),
  'Detailed Company Analysis': analysis,
  'Total Expense Summary': expense(['by_family', 'by_site', 'sources', 'supplier_advance_info'], [['supplier_advance_info', 'Supplier advance (total me nahi)'], ['supplier_advance_old', 'Supplier advance 30+ din purana']]),
  // owner 2026-12-20
  'Site-wise Comparison': expense(['by_site', 'by_family', 'sources']),
  'Category Breakdown': expense(['by_category', 'by_family', 'sources']),
  'Monthly Trend': expense(['monthly', 'by_family', 'sources']),
  'Cash vs Accrual Split': expense(['family_bridge', 'cash_not_cost', 'cash_lines', 'sources'], [], [['total_expense', 'Total cost (accrual)'], ['cash_for_costs', 'Money out for costs'], ['cost_minus_cash', 'Cost − cash'], ['noncash_cost', 'Cost with no cash (P2, govt, FD loss)'], ['cash_not_cost', 'Money out that is not cost'], ['total_money_out', 'Total money out'], ['missing_history_count', 'Needs review', 'count']]),
  'Top Expenses': expense(['top_expenses', 'by_family'], [], [['total_expense', 'Total cost'], ['top_amount', 'Largest entries (by size)'], ['remaining_amount', 'All other entries (incl. minus rows)'], ['shown_count', 'Shown', 'count'], ['entry_count', 'Cost entries', 'count']]),
  'Party-wise Expense': expense(['by_party', 'by_family', 'sources'], [['party_count', 'Parties', 'count'], ['unlinked_amount', 'Not linked to a party']]),
  'Verification Status': expense(['by_status', 'sources'], [], [['total_expense', 'Total cost'], ['checked_amount', 'Checked'], ['unchecked_amount', 'Not yet checked'], ['rejected_amount', 'Rejected (still cost)'], ['entry_count', 'Cost entries', 'count']]),
  'Daily Report': expense(['daily', 'sources'], [], expenseTiles.map(t => t[0] === 'entry_count' ? ['entry_count', 'Day rows (interest split per day)', 'count'] : t)),
  'Expenses Analysis': expense(['by_family', 'by_site', 'monthly', 'top_expenses', 'sources']),
  'Other Expenses': expense(['sources', 'by_family', 'by_site']),
  'Expense Register': expense(['sources', 'by_family', 'by_site'])
};
};
__defs["components/reports/progressReportConfig"] = function (module, exports) {
"use strict";

Object.defineProperty(exports, "__esModule", {
  value: true
});
exports.PROGRESS_VIEWS = void 0;
// Batch14 views: work programme progress (J28 WPT1 WPT2), material vs plan (J30 WPM1–3 WPS1–5), resources & activity (J29 J31–J36).
const money = (key, label, extra = {}) => ({
  key,
  label,
  money: true,
  total: 'sum',
  ...extra
});
const text = (key, label, extra = {}) => ({
  key,
  label,
  ...extra
});
const count = (key, label, total = 'sum') => ({
  key,
  label,
  count: true,
  ...(total ? {
    total
  } : {})
});
const qty = (key, label, total = 'sum') => ({
  key,
  label,
  qty: true,
  ...(total ? {
    total
  } : {})
});
const pct = (key, label) => ({
  key,
  label,
  pct: true
});
const chip = (key, label) => ({
  key,
  label,
  status: true
});
// Fark columns are highlighted (see SectionReportView DIFF): up = more is good, down = more is bad, any = every gap needs a look.
const diff = (col, dir) => ({
  ...col,
  diff: dir
});
const missing = ['missing_programme'];
const base = (tables, titles, tableColumns, tiles, extra = {}) => ({
  hero: true,
  sticky: true,
  tables,
  titles,
  tableColumns,
  tiles,
  sources: missing,
  ...extra
});

// ── Progress ──
const site = text('site', 'Site');
const stageRows = [site, text('stage', 'Stage'), text('month', 'As-of month'), pct('planned_month', 'Planned (month)'), pct('achieved_month', 'Achieved (month)'), pct('planned_cum', 'Planned (cum.)'), pct('achieved_cum', 'Achieved (cum.)'), diff(pct('gap', 'Gap (pts)'), 'up'), pct('remaining', 'Left to do'), chip('status', 'Status')];
const siteRows = [site, text('project', 'Project'), count('stages', 'Stages'), count('behind', 'Behind'), pct('planned_cum', 'Planned %'), pct('achieved_cum', 'Work done % (WP)'), diff(pct('gap', 'Gap (pts)'), 'up'), money('work_order', 'Work order'), money('billed', 'Govt billed (gross)'), pct('billing_pct', 'Billed %'), diff(pct('physical_vs_billing', 'Work done − billed (pts)'), 'any'), text('billing_basis', 'Billing basis', {
  wrap: true
}), chip('status', 'Status')];
const progressTiles = [['achieved_cum', 'Work done % (WP)', 'pct'], ['planned_cum', 'Planned %', 'pct'], ['gap', 'Gap (pts)', 'pct'], ['billing_pct', 'Govt billed %', 'pct'], ['physical_vs_billing', 'Work done − billed (pts)', 'pct'], ['billed_to_date', 'Govt billed to date'], ['stage_count', 'Stages', 'count'], ['behind_count', 'Behind', 'count'], ['ahead_count', 'Ahead', 'count'], ['complete_count', 'Complete', 'count'], ['site_count', 'Sites', 'count'], ['missing_programme_count', 'No programme date', 'count']];
const monthRows = [site, text('stage', 'Stage'), text('month', 'Month'), pct('planned', 'Planned'), pct('achieved', 'Achieved'), pct('planned_cum', 'Planned (cum.)'), pct('achieved_cum', 'Achieved (cum.)'), diff(pct('gap', 'Gap (pts)'), 'up')];
const projectRows = [text('project', 'Project'), money('work_order', 'Work order'), count('sites_in_project', 'Sites in project'), count('sites_here', 'Sites shown'), money('billed', 'Govt billed (gross)'), pct('billing_pct', 'Billed %'), chip('status', 'Basis')];
const slipRows = [site, text('stage', 'Stage'), pct('planned_cum', 'Planned (cum.)'), pct('achieved_cum', 'Achieved (cum.)'), diff(pct('gap', 'Slip (pts)'), 'up'), pct('remaining', 'Left to do'), pct('next_target', 'Next month target'), text('last_month', 'Plan ends'), count('months_left', 'Months left', null), pct('needed_per_month', 'Needed / month'), chip('slip_level', 'Level'), text('plan_note', 'Note')];

// ── Material vs plan ──
const item = [site, text('item_name', 'Item'), text('unit', 'Unit')];
const twoExec = [qty('wp_qty', 'WP executed'), qty('stock_qty', 'Stock used'), diff(qty('wp_vs_stock_qty', 'WP − stock'), 'any')];
// Target vs executed and WP vs stock: each fark in its own column, qty block then value block.
const execBlock = [qty('target_qty', 'Target qty'), qty('wp_qty', 'Executed qty (WP)'), diff(qty('var_qty', 'Executed − target (qty)'), 'down'), qty('stock_qty', 'Stock used qty'), diff(qty('wp_vs_stock_qty', 'WP − stock (qty)'), 'any'), money('target_amt', 'Target value'), money('wp_amt', 'Executed value (WP)'), diff(money('var_amt', 'Executed − target (value)'), 'down'), money('stock_amt', 'Stock used value'), diff(money('wp_vs_stock_amt', 'WP − stock (value)'), 'any'), money('qty_effect', 'Qty effect'), money('price_effect', 'Price effect')];
const stageItemRows = [site, text('stage', 'Stage'), text('item_name', 'Item'), text('unit', 'Unit'), ...execBlock, chip('wp_source', 'WP from'), chip('qty_status', 'Qty'), chip('amt_status', 'Value')];
const itemRows = [...item, count('stages', 'Stages'), ...execBlock, chip('qty_status', 'Qty'), chip('amt_status', 'Value')];
const materialTiles = [['wp_executed_value', 'WP executed value'], ['target_value', 'Target value'], ['variance_value', 'Executed − target (value)'], ['stock_used_value', 'Stock used value'], ['wp_vs_stock_value', 'WP − stock (value)'], ['bought_value', 'Material bought (bills)'], ['differing_rows', 'Rows where WP ≠ stock', 'count'], ['unplanned_rows', 'Unplanned rows', 'count'], ['row_count', 'Rows', 'count'], ['item_count', 'Items', 'count'], ['stage_count', 'Stages', 'count']];
const pivotView = data => base(['pivot'], {
  pivot: 'Material by stage — WP executed qty per stage (highlighted = WP ≠ stock used)'
}, {
  pivot: [...item, ...(data.sections?.stage_columns || []).map(c => qty(c.key, c.label)), qty('wp_qty', 'WP executed (all)'), qty('stock_qty', 'Stock used'), diff(qty('wp_vs_stock_qty', 'WP − stock'), 'any'), money('wp_amt', 'WP value'), money('stock_amt', 'Stock value')]
}, materialTiles);
const trendRows = [site, text('month', 'Month'), money('target_value', 'Target'), money('actual_value', 'Actual use'), diff(money('variance', 'Variance'), 'down'), money('cum_target', 'Target (cum.)', {
  total: null
}), money('cum_actual', 'Actual (cum.)', {
  total: null
}), diff(money('cum_variance', 'Variance (cum.)', {
  total: null
}), 'down'), chip('status', 'Status'), chip('coverage', 'Coverage')];
const trendTiles = [['actual_value', 'Actual use (value)'], ['target_value', 'Target (value)'], ['variance_value', 'Variance'], ['var_value', 'Variance'], ['month_count', 'Months', 'count'], ['no_use_months', 'Months with no use', 'count']];
const stockTiles = [['item_count', 'Items', 'count'], ['short_count', 'Short now', 'count'], ['differing_rows', 'Rows where WP ≠ stock', 'count'], ['short_30_count', 'Short in 30 days', 'count'], ['short_90_count', 'Short in 90 days', 'count'], ['blocked_value', 'Blocked in excess stock'], ['excess_count', 'Items in excess', 'count'], ['high_risk_stages', 'High-risk stages', 'count'], ['medium_risk_stages', 'Medium-risk stages', 'count'], ['short_item_count', 'Items jointly short', 'count']];

// ── Resources, contractors and activity ──
const partyRows = [text('party', 'Party'), site, text('type', 'Type'), money('billed', 'Billed (kharcha)'), money('paid', 'Paid'), money('retention_held', 'Retention held'), money('payable_now', 'Payable now'), money('advance', 'Advance (not adjusted)'), money('net_position', 'Net position')];
const partyTiles = [['billed', 'Billed (kharcha) in period'], ['paid', 'Paid in period'], ['payable_now', 'Payable now'], ['retention_held', 'Retention held'], ['advance', 'Advance not adjusted'], ['liability', 'Total liability'], ['party_count', 'Parties', 'count']];
const partyView = name => base(['parties', 'monthly', 'bills'], {
  parties: `${name} — by party and site`,
  monthly: 'Month by month: billed vs paid',
  bills: 'Bills and their settlement'
}, {
  parties: partyRows,
  monthly: [text('month', 'Month'), money('billed', 'Billed'), money('paid', 'Paid'), money('gap', 'Billed − paid')],
  bills: [text('bill_no', 'Bill no.'), text('bill_date', 'Date'), text('supplier', 'Party'), site, money('invoice_amount', 'Bill'), money('allocated_amount', 'Settled'), money('retention_held', 'Retention held'), money('payable_now', 'Payable now'), chip('checked', 'Checking')]
}, partyTiles, {
  tableLinks: ['bills']
});
const activityRows = [text('group', 'Group'), text('line', 'Line'), count('entries', 'Entries'), money('amount', 'Amount', {
  total: null
})];
const entryRows = [text('date', 'Date'), text('family', 'Kharcha type'), site, text('party', 'Party'), text('ref', 'Ref', {
  wrap: true
}), money('amount', 'Kharcha')];
const materialRows = [text('item_name', 'Item'), text('unit', 'Unit'), qty('qty', 'Qty used'), money('value', 'Value')];
const flowTiles = [['profit_effect', 'Profit effect (income − kharcha)'], ['income', 'Income'], ['kharcha', 'Kharcha'], ['paid_out', 'Paid out'], ['govt_cash_in', 'Govt money in'], ['material_used_value', 'Material used'], ['missing_history_count', 'Needs review', 'count']];
const lineRows = [text('line', 'Line'), money('this_month', 'This month', {
  total: null
}), money('previous_month', 'Previous month', {
  total: null
}), money('change', 'Change', {
  total: null
})];
const progressShort = [site, pct('planned_cum', 'Planned %'), pct('achieved_cum', 'Work done % (WP)'), diff(pct('gap', 'Gap (pts)'), 'up'), pct('billing_pct', 'Billed %'), chip('status', 'Status')];
const PROGRESS_VIEWS = exports.PROGRESS_VIEWS = {
  'Progress Tracking': base(['sites', 'stages', 'projects'], {
    sites: 'Work done (WP) beside govt billing — highlighted where they differ',
    stages: 'Stages as of the month',
    projects: 'Project work order and billing'
  }, {
    sites: siteRows,
    stages: stageRows,
    projects: projectRows
  }, progressTiles),
  'Planned vs Achieved': base(['stages', 'months', 'sites'], {
    stages: 'Stages: this month and cumulative',
    months: 'Stage × month (cumulative; highlighted = behind or ahead)',
    sites: 'Site overall with govt billing beside it'
  }, {
    stages: stageRows,
    months: monthRows,
    sites: siteRows
  }, progressTiles),
  'Slippage & Critical Stages': base(['slipping', 'stages'], {
    slipping: 'Stages behind plan (worst first)',
    stages: 'All planned stages'
  }, {
    slipping: slipRows,
    stages: slipRows
  }, [['slipping_count', 'Stages slipping', 'count'], ['critical_count', 'Critical (> 20 pts)', 'count'], ['worst_slip', 'Worst slip (pts)', 'pct'], ...progressTiles]),
  'Target vs Executed': base(['stage_items', 'items'], {
    stage_items: 'Stage × item: target vs executed vs stock used (red = above target, amber = below target; amber row = WP ≠ stock)',
    items: 'Item totals across stages'
  }, {
    stage_items: stageItemRows,
    items: itemRows
  }, materialTiles),
  'Material by Stage': pivotView,
  'Monthly Trend vs Target': base(['months', 'stage_months'], {
    months: 'Month by month (site total)',
    stage_months: 'Stage by month'
  }, {
    months: trendRows,
    stage_months: [site, text('month', 'Month'), text('stage', 'Stage'), money('target_value', 'Target'), money('actual_value', 'Actual use'), diff(money('variance', 'Variance'), 'down'), chip('status', 'Status')]
  }, trendTiles),
  'Monthly Movement vs Plan': base(['months', 'items'], {
    months: 'Month totals (value)',
    items: 'Item by month: target vs actual use'
  }, {
    months: [site, text('month', 'Month'), money('target_value', 'Target'), money('actual_value', 'Actual use'), diff(money('var_value', 'Variance'), 'down'), chip('status', 'Status'), chip('coverage', 'Coverage')],
    items: [site, text('month', 'Month'), text('item_name', 'Item'), text('unit', 'Unit'), qty('target_qty', 'Target qty'), qty('actual_qty', 'Actual qty'), diff(qty('var_qty', 'Qty variance'), 'down'), money('target_value', 'Target value'), money('actual_value', 'Actual value'), diff(money('var_value', 'Value variance'), 'down'), chip('status', 'Status')]
  }, trendTiles),
  'Stock vs Planned Requirement': base(['items'], {
    items: 'Item: remaining need vs usable stock (minus gap = short; highlighted = WP ≠ stock used)'
  }, {
    items: [...item, qty('planned_qty', 'Planned'), qty('target_qty', 'Target'), ...twoExec, qty('remaining_qty', 'Remaining need'), qty('on_hand', 'On hand now'), diff(qty('gap_qty', 'Gap (on hand − remaining)'), 'up'), diff(qty('baseline_gap_qty', 'On hand − full target'), 'up'), chip('status', 'Status')]
  }, stockTiles),
  'Next 30/60/90 Day Need': base(['items'], {
    items: 'Planned need in the next 30 / 60 / 90 days (cumulative) vs stock on hand'
  }, {
    items: [...item, qty('need_30', 'Need 30 d'), qty('need_60', 'Need 60 d'), qty('need_90', 'Need 90 d'), qty('on_hand', 'On hand now', null), qty('short_30', 'Short 30 d'), qty('short_60', 'Short 60 d'), qty('short_90', 'Short 90 d'), chip('status', 'Status')]
  }, stockTiles),
  'Stage Availability Risk': base(['stages', 'items'], {
    stages: 'Stage risk (worst first)',
    items: 'Item: all stages’ need vs one shared stock'
  }, {
    stages: [site, text('stage', 'Stage'), count('items_needed', 'Items needed'), count('items_short', 'Items short'), pct('worst_short_pct', 'Worst short %'), chip('risk', 'Risk')],
    items: [...item, qty('joint_need', 'Need (all stages)'), qty('on_hand', 'On hand (shared)'), qty('joint_short', 'Joint short'), pct('short_pct', 'Short %'), count('stages_needing', 'Stages needing', null), chip('risk', 'Risk')]
  }, stockTiles),
  'Excess / Dead Stock vs Plan': base(['items'], {
    items: 'Stock beyond the unfinished plan'
  }, {
    items: [...item, qty('on_hand', 'On hand'), qty('future_need', 'Unfinished need'), qty('excess_qty', 'Excess'), money('rate', 'Rate', {
      total: null
    }), money('blocked_value', 'Blocked value'), text('last_used', 'Last used'), count('days_idle', 'Days idle', null), chip('status', 'Status')]
  }, stockTiles),
  'Material vs Budget': base(['sites', 'items'], {
    sites: 'Site: budget (target) vs WP executed vs stock used',
    items: 'Item totals'
  }, {
    sites: [site, money('target_value', 'Budget (target)'), money('wp_executed_value', 'WP executed'), diff(money('variance_value', 'Executed − target'), 'down'), money('stock_used_value', 'Stock used'), diff(money('wp_vs_stock_value', 'WP − stock'), 'any'), money('bought_value', 'Material bought (bills)')],
    items: itemRows
  }, materialTiles),
  'Resource Utilization': base(['resources', 'parties'], {
    resources: 'Resource type: kharcha vs paid vs due',
    parties: 'Parties'
  }, {
    resources: [text('resource', 'Resource'), count('entries', 'Entries'), money('kharcha', 'Kharcha'), money('paid', 'Paid'), money('payable_now', 'Payable now'), money('advance', 'Advance')],
    parties: partyRows
  }, [['kharcha', 'Kharcha in period'], ['paid', 'Paid in period'], ['payable_now', 'Payable now'], ['utilisation', 'Utilisation %', 'text']]),
  'Labour Analysis': partyView('Labour contractors'),
  'Subcontractor Performance': partyView('Subcontractors'),
  'Equipment Utilization': base(['equipment', 'charges', 'assignments'], {
    equipment: 'Equipment',
    charges: 'Charges (kharcha) in the period',
    assignments: 'Assignment history'
  }, {
    equipment: [text('equipment', 'Equipment'), text('code', 'Code'), text('type', 'Type'), text('owner', 'Owner'), text('current_site', 'Current site'), money('daily_rate', 'Daily rate', {
      total: null
    }), money('charges', 'Charges'), count('charge_count', 'Entries'), count('moves', 'Moves'), text('usage_hours', 'Usage hours'), chip('status', 'Status')],
    charges: [text('date', 'Date'), text('equipment', 'Equipment'), site, text('ref', 'Expense no.'), money('amount', 'Amount'), text('basis', 'Site basis')],
    assignments: [text('date', 'Date'), text('equipment', 'Equipment'), text('from_site', 'From'), text('to_site', 'To'), text('reason', 'Reason', {
      wrap: true
    })]
  }, [['charges', 'Charges in period'], ['equipment_count', 'Equipment', 'count'], ['move_count', 'Moves', 'count'], ['utilisation', 'Utilisation %', 'text']], {
    tableLinks: ['charges']
  }),
  'Daily Progress': base(['activity', 'entries', 'material'], {
    activity: 'The day at a glance',
    entries: 'Every kharcha entry of the day',
    material: 'Material used'
  }, {
    activity: activityRows,
    entries: entryRows,
    material: materialRows
  }, flowTiles, {
    tableLinks: ['entries']
  }),
  'Weekly Summary': base(['by_day', 'activity', 'progress', 'material'], {
    by_day: 'Day by day',
    activity: 'The week by type',
    progress: 'Work programme at week end',
    material: 'Material used'
  }, {
    by_day: [text('date', 'Date'), money('income', 'Income'), money('kharcha', 'Kharcha'), money('profit_effect', 'Profit effect'), money('paid_out', 'Paid out'), money('material_used_value', 'Material used')],
    activity: activityRows,
    progress: progressShort,
    material: materialRows
  }, flowTiles),
  'Monthly Review': base(['review', 'families', 'progress', 'sites', 'activity'], {
    review: 'This month vs previous month',
    families: 'Kharcha by type',
    progress: 'Stages this month',
    sites: 'Work programme at month end',
    activity: 'The month by type'
  }, {
    review: lineRows,
    families: [text('family', 'Kharcha type'), ...lineRows.slice(1)],
    progress: stageRows,
    sites: progressShort,
    activity: activityRows
  }, [['net_profit', 'Net profit (month)'], ['income', 'Income'], ['kharcha', 'Kharcha'], ['previous_net_profit', 'Previous month net profit'], ['change', 'Change'], ['net_margin_pct', 'Net margin', 'pct'], ['paid_out', 'Paid out'], ['stages_behind', 'Stages behind', 'count'], ['missing_history_count', 'Needs review', 'count']])
};
};
__defs["components/reports/controlReportConfig"] = function (module, exports) {
"use strict";

Object.defineProperty(exports, "__esModule", {
  value: true
});
exports.CONTROL_VIEWS = void 0;
var _CheckFromReport = __req("stub:components/reports/CheckFromReport");
// Batch15 views: checking (Q05 L08 O50 O55), approvals & exceptions (O51 O56), audit & users (O52 O53), control desk (O58 O60),
// party & data controls (V43 V44 V45 V47 O54 O57). Linked rows open the original entry in a new tab.
const money = (key, label, extra = {}) => ({
  key,
  label,
  money: true,
  total: 'sum',
  ...extra
});
const text = (key, label, extra = {}) => ({
  key,
  label,
  ...extra
});
const count = (key, label, total = 'sum', extra = {}) => ({
  key,
  label,
  count: true,
  ...(total ? {
    total
  } : {}),
  ...extra
});
const pct = (key, label) => ({
  key,
  label,
  pct: true
});
const chip = (key, label) => ({
  key,
  label,
  status: true
});
// Day counts are never added up; `over` paints the cell red above that many days.
const days = (key, label, over) => count(key, label, null, over == null ? {} : {
  over
});
const loose = {
  total: null
};
// Approval Workflow: bill / challan / payment / expense / govt receipt rows waiting for the checker get a Check button.
const checkAction = (row, data, testId, onRefresh) => /*#__PURE__*/React.createElement(_CheckFromReport.CheckFromReport, {
  row: row,
  testId: testId,
  onDone: onRefresh
});
// Hero (first) tile is never alert-toned; phones show 50 cards at a time.
const base = (tables, titles, tableColumns, tiles, extra = {}) => ({
  hero: true,
  sticky: true,
  mobilePage: 50,
  tables,
  titles,
  tableColumns,
  tiles,
  ...extra
});
const severity = (label, words) => ({
  key: 'severity',
  label,
  status: true,
  get: r => words[r.severity] || r.severity
});
const ALERT_WORDS = {
    high: 'act now',
    medium: 'look today',
    low: 'for info'
  },
  PRIORITY = {
    high: 'high',
    medium: 'medium',
    low: 'good to have'
  };

// ── Checking ──
const statusCols = (key, name) => [text(key, name), count('count', 'Entries'), count('checked', 'Passed'), count('unchecked', 'Unchecked'), count('flagged', '2nd opinion'), count('rejected', 'Rejected'), pct('checked_pct', 'Checked %'), money('amount', 'Value'), money('checked_amount', 'Passed value'), money('pending_amount', 'Waiting value')];
const pendingCols = (key, name) => [text(key, name), count('count', 'Entries'), count('unchecked', 'Unchecked'), count('flagged', '2nd opinion'), count('rejected', 'Rejected'), money('amount', 'Value'), money('pending_amount', 'Waiting value'), days('oldest_days', 'Oldest (days)', 30)];
const checkTiles = [['checked_pct', 'Checked', 'pct'], ['entry_count', 'Entries', 'count'], ['checked_count', 'Passed', 'count'], ['unchecked_count', 'Unchecked', 'count', 'warn'], ['flagged_count', '2nd opinion', 'count', 'warn'], ['rejected_count', 'Rejected', 'count', 'bad'], ['total_amount', 'Value of entries'], ['checked_amount', 'Passed value'], ['pending_amount', 'Waiting value'], ['module_count', 'Entry types', 'count'], ['site_count', 'Sites', 'count']];
const entryCols = [text('ref', 'Ref'), text('company_challan_no', 'Company Challan No'), text('party', 'Party'), text('kind', 'Type'), text('date', 'Date'), text('site', 'Site'), text('entered_on', 'Entered on'), text('entered_by', 'Entered by')];
const ageCols = (key, name) => [text(key, name), count('count', 'Entries'), money('amount', 'Value'), count('b0', '0–7 d'), count('b1', '8–15 d'), count('b2', '16–30 d'), count('b3', '31–60 d'), count('b4', '61–90 d'), count('b5', '90+ d'), days('oldest_days', 'Oldest (days)', 30), text('avg_days', 'Avg (days)')];
const stageCols = [text('step', 'Next step'), text('decider', 'Who decides', {
  wrap: true
}), chip('stage', 'Stage'), count('count', 'Items'), money('amount', 'Value'), days('oldest_days', 'Oldest (days)', 30)];
const ruleCols = [chip('rule', 'Rule'), count('count', 'Hits', null), count('entries', 'Entries', null), money('amount', 'Value', loose)];
const groupCols = (key, name) => [text(key, name), count('count', 'Hits'), count('entries', 'Entries'), money('amount', 'Value')];

// ── Money KPIs (owner's rule) ──
const kpiCols = (key, name) => [text(key, name), money('total_income', 'Income'), money('total_cost', 'Kharcha'), money('net_profit', 'Net profit'), pct('net_margin_pct', 'Margin'), money('paid_out', 'Paid out'), money('cash_in', 'Govt cash in'), count('entries', 'Entries'), pct('checked_pct', 'Checked %')];
const CONTROL_VIEWS = exports.CONTROL_VIEWS = {
  'Supplier Unchecked List': base(['entries', 'by_supplier', 'by_kind', 'by_site'], {
    entries: 'Not passed by the checker yet — tap a row to open the entry',
    by_supplier: 'By supplier',
    by_kind: 'By entry type',
    by_site: 'By site'
  }, {
    entries: [...entryCols, days('age_days', 'Age (days)', 30), money('amount', 'Amount'), chip('checked_status', 'Checking')],
    by_supplier: pendingCols('party', 'Supplier'),
    by_kind: pendingCols('kind', 'Type'),
    by_site: pendingCols('site', 'Site')
  }, [['total_amount', 'Not passed (value)'], ['entry_count', 'Entries', 'count'], ['unchecked_count', 'Unchecked', 'count', 'warn'], ['flagged_count', '2nd opinion', 'count', 'warn'], ['rejected_count', 'Rejected', 'count', 'bad'], ['pending_amount', 'Waiting for checker'], ['supplier_count', 'Suppliers', 'count'], ['oldest_days', 'Oldest (days)', 'count'], ['bills_count', 'Bills', 'count'], ['challans_count', 'Challans', 'count'], ['payments_count', 'Payments', 'count']], {
    tableLinks: ['entries']
  }),
  'Checking Summary': base(['by_module', 'by_site'], {
    by_module: 'All recorded history — by entry type',
    by_site: 'By site'
  }, {
    by_module: statusCols('kind', 'Type'),
    by_site: statusCols('site', 'Site')
  }, checkTiles),
  'Checking Status': base(['by_module', 'by_site', 'by_checker', 'by_month', 'recent_checks'], {
    by_module: 'By entry type',
    by_site: 'By site',
    by_checker: 'Checkers — decisions and time spent',
    by_month: 'Month by month',
    recent_checks: 'Latest checking decisions — tap to open the entry'
  }, {
    by_module: statusCols('kind', 'Type'),
    by_site: statusCols('site', 'Site'),
    by_month: statusCols('month', 'Month'),
    by_checker: [text('checker', 'Checker'), count('decisions', 'Decisions'), count('checked', 'Passed'), count('rejected', 'Rejected'), count('flagged', '2nd opinion'), count('blocked', 'Blocked (too fast)'), text('avg_seconds', 'Avg seconds'), text('last_check', 'Last check')],
    recent_checks: [text('ref', 'Ref'), text('party', 'Party'), text('when', 'When'), text('checker', 'Checker'), text('kind', 'Type'), text('site', 'Site'), money('amount', 'Amount', loose), text('seconds', 'Seconds'), text('comment', 'Comment', {
      wrap: true
    }), chip('result', 'Result')]
  }, [...checkTiles, ['checker_count', 'Checkers', 'count'], ['avg_check_seconds', 'Avg check time (sec)', 'text'], ['blocked_count', 'Too-fast passes blocked', 'count', 'warn']], {
    tableLinks: ['recent_checks']
  }),
  'Document Aging': base(['buckets', 'pending', 'by_module', 'by_site'], {
    buckets: 'How long entries have waited',
    pending: 'Waiting for the checker — oldest first, tap to open',
    by_module: 'By entry type',
    by_site: 'By site'
  }, {
    buckets: [text('bucket', 'Waiting'), count('count', 'Entries'), money('amount', 'Value')],
    by_module: ageCols('kind', 'Type'),
    by_site: ageCols('site', 'Site'),
    pending: [...entryCols, days('age_days', 'Waiting (days)', 30), text('bucket', 'Age band'), money('amount', 'Amount'), chip('waiting', 'Waiting')]
  }, [['pending_count', 'Waiting for checker', 'count'], ['pending_amount', 'Waiting value'], ['avg_days', 'Average wait (days)', 'text'], ['oldest_days', 'Oldest (days)', 'count'], ['over_30_count', 'Over 30 days', 'count', 'warn'], ['over_30_amount', 'Over 30 days (value)'], ['over_90_count', 'Over 90 days', 'count', 'bad'], ['flagged_count', '2nd opinion', 'count', 'warn']], {
    tableLinks: ['pending']
  }),
  // ── Approvals & exceptions ──
  'Approval Workflow': base(['by_stage', 'waiting'], {
    by_stage: 'Where things are stuck',
    waiting: 'Waiting for a decision — oldest first, tap a row to open the entry'
  }, {
    by_stage: stageCols,
    waiting: [text('ref', 'Entry'), text('party', 'Party / route'), text('site', 'Site'), text('date', 'Date'), text('step', 'Next step'), text('decider', 'Who decides', {
      wrap: true
    }), days('waiting_days', 'Waiting (days)', 30), money('amount', 'Value'), chip('stage', 'Stage')]
  }, [['waiting_count', 'Waiting for a decision', 'count'], ['oldest_days', 'Oldest wait (days)', 'count'], ['over_7_count', 'Waiting 7+ days', 'count', 'warn'], ['checking_count', 'To check', 'count', 'warn'], ['flagged_count', '2nd opinion', 'count', 'warn'], ['rejected_count', 'Back for correction', 'count', 'bad'], ['billing_count', 'Challans to bill', 'count'], ['to_bill_amount', 'Value to bill (bill-correction wale alag)'], ['transfer_count', 'Transfers mid-way', 'count'], ['stock_count_count', 'Stock counts', 'count'], ['opening_count', 'Openings to verify', 'count'], ['new_user_count', 'New users waiting', 'count', 'warn']], {
    tableLinks: ['waiting'],
    actions: {
      waiting: checkAction
    },
    actionLabels: {
      waiting: 'Check'
    }
  }),
  'Exception Report': base(['by_rule', 'exceptions', 'by_kind', 'by_site'], {
    by_rule: 'By rule (an entry can hit two rules)',
    exceptions: 'Every exception — tap a row to open the entry',
    by_kind: 'By entry type',
    by_site: 'By site'
  }, {
    by_rule: ruleCols,
    by_kind: groupCols('kind', 'Type'),
    by_site: groupCols('site', 'Site'),
    exceptions: [text('ref', 'Ref'), text('party', 'Party'), text('kind', 'Type'), text('date', 'Date'), text('site', 'Site'), text('entered_on', 'Entered on'), days('days_late', 'Days late', 30), money('amount', 'Amount', loose), text('reason', 'Why caught', {
      wrap: true
    }), chip('rule', 'Rule'), chip('checked_status', 'Checking')]
  }, [['exception_count', 'Exceptions', 'count'], ['entry_count', 'Entries caught', 'count'], ['exception_amount', 'Value of caught entries'], ['duplicate_count', 'Possible duplicates', 'count', 'bad'], ['late_count', 'Late entries', 'count', 'warn'], ['biggest_count', 'Biggest 5% (entries)', 'count'], ['rejected_count', 'Rejected', 'count', 'bad'], ['flagged_count', '2nd opinion', 'count', 'warn'], ['reversal_count', 'Cancelled / reversed', 'count', 'warn'], ['deleted_count', 'Deleted', 'count', 'bad'], ['checked_entry_count', 'Entries looked at', 'count']], {
    tableLinks: ['exceptions']
  }),
  // ── Audit & users ──
  'Audit Trail': base(['events', 'by_user', 'by_action', 'by_module'], {
    events: 'Every saved change, newest first — tap a row to open the record',
    by_user: 'By person',
    by_action: 'By action',
    by_module: 'By record type'
  }, {
    events: [text('when', 'When'), text('user', 'Who'), chip('action', 'Action'), text('module', 'What'), text('ref', 'Ref'), text('site', 'Site'), text('fields', 'Fields changed', {
      wrap: true
    }), money('amount', 'Amount', loose)],
    by_user: [text('user', 'Who'), count('actions', 'Changes'), count('created', 'Created'), count('edited', 'Edited'), count('deleted', 'Deleted'), count('checked', 'Checking'), text('last_action', 'Last action')],
    by_action: [chip('action', 'Action'), count('count', 'Changes')],
    by_module: [text('module', 'Record type'), count('count', 'Changes')]
  }, [['action_count', 'Changes', 'count'], ['user_count', 'People', 'count'], ['created_count', 'Created', 'count'], ['edited_count', 'Edited', 'count'], ['deleted_count', 'Deleted', 'count', 'bad'], ['checking_count', 'Checking decisions', 'count'], ['reversed_count', 'Cancelled / reversed', 'count', 'warn'], ['shown_count', 'Listed', 'count'], ['hidden_count', 'Automatic writes (not listed)', 'count']], {
    tableLinks: ['events']
  }),
  'User Activity': base(['users', 'by_day'], {
    users: 'Per user — logins, entries and checking',
    by_day: 'Day by day'
  }, {
    users: [text('user', 'User'), text('role', 'Role'), text('phone', 'Phone'), text('sites', 'Sites', {
      wrap: true
    }), count('logins', 'Logins'), text('last_login', 'Last login'), count('created', 'Created'), count('edited', 'Edited'), count('deleted', 'Deleted'), count('checks', 'Checks'), text('last_action', 'Last action'), chip('activity', 'Activity'), chip('access', 'Access')],
    by_day: [text('day', 'Day'), count('changes', 'Changes'), count('active_users', 'Active users', null)]
  }, [['user_count', 'Users', 'count'], ['active_count', 'Active', 'count'], ['login_count', 'Logins', 'count'], ['change_count', 'Changes', 'count'], ['check_count', 'Checking decisions', 'count'], ['idle_count', 'No activity', 'count', 'warn'], ['pending_access_count', 'Waiting for access', 'count', 'warn']]),
  // ── Control desk ──
  'Operations Summary': base(['alerts', 'approvals', 'exceptions', 'by_module', 'by_site'], {
    alerts: 'Alerts — red = act now, amber = look today',
    approvals: 'Waiting for a decision',
    exceptions: 'Exceptions by rule',
    by_module: 'Entries by type (period)',
    by_site: 'By site'
  }, {
    alerts: [text('alert', 'Alert', {
      wrap: true
    }), text('area', 'Area'), count('count', 'Items', null), severity('Severity', ALERT_WORDS)],
    approvals: stageCols,
    exceptions: [chip('rule', 'Rule'), count('count', 'Hits', null)],
    by_module: statusCols('kind', 'Type'),
    by_site: [...statusCols('site', 'Site'), days('oldest_pending_days', 'Oldest waiting (days)', 30)]
  }, [['alert_count', 'Alerts', 'count'], ['waiting_count', 'Waiting for a decision', 'count', 'warn'], ['pending_count', 'Waiting for checker', 'count', 'warn'], ['pending_amount', 'Waiting value'], ['checked_pct', 'Checked (period)', 'pct'], ['over_30_count', 'Waiting 30+ days', 'count', 'bad'], ['oldest_waiting_days', 'Oldest wait (days)', 'count'], ['exception_count', 'Exceptions', 'count', 'warn'], ['rejected_count', 'Rejected', 'count', 'bad'], ['to_bill_amount', 'Challans to bill'], ['entry_count', 'Entries (period)', 'count'], ['total_amount', 'Value (period)']]),
  'KPI Dashboard': base(['by_month', 'by_site'], {
    by_month: 'Month by month',
    by_site: 'By site'
  }, {
    by_month: kpiCols('month', 'Month'),
    by_site: [...kpiCols('site', 'Site'), count('pending', 'Waiting')]
  }, [['net_profit', 'Net profit'], ['total_income', 'Income'], ['total_cost', 'Kharcha'], ['gross_profit', 'Gross profit'], ['net_margin_pct', 'Net margin', 'pct'], ['paid_out', 'Paid out'], ['cash_in', 'Govt cash in'], ['entry_count', 'Entries', 'count'], ['checked_pct', 'Checked', 'pct'], ['pending_count', 'Waiting for checker', 'count', 'warn'], ['rejected_count', 'Rejected', 'count', 'bad'], ['exception_count', 'Exceptions', 'count', 'warn'], ['missing_history_count', 'Needs review', 'count', 'warn']]),
  // ── Party & data controls ──
  'Credit Analysis': base(['parties', 'families'], {
    parties: 'Per party on the date — biggest exposure first',
    families: 'By position type'
  }, {
    parties: [text('party', 'Party'), text('type', 'Type'), money('we_owe', 'We owe'), money('retention_held', 'of which retention'), money('tds_held', 'of which Individual TDS'), money('they_owe', 'They owe us'), money('advance', 'of which advance'), money('net', 'Net'), text('last_activity', 'Last entry'), days('idle_days', 'Idle (days)', 90), chip('risk', 'Risk')],
    families: [text('family', 'Position'), text('side', 'Side'), count('count', 'Rows', null), money('amount', 'Amount', loose)]
  }, [['they_owe_amount', 'They owe us'], ['we_owe_amount', 'We owe'], ['net_amount', 'Net (they owe − we owe)'], ['advance_amount', 'Advances not adjusted'], ['deferred_amount', 'Deferred retention claims'], ['largest_exposure', 'Largest single exposure'], ['exposed_party_count', 'Parties holding our money', 'count'], ['high_risk_count', 'High risk', 'count', 'bad'], ['party_count', 'Parties', 'count'], ['missing_history_count', 'Needs review', 'count', 'warn']], {
    sources: ['deferred_claims', 'missing_history']
  }),
  'New Parties': base(['parties', 'by_type'], {
    parties: 'Added in the period — newest first',
    by_type: 'By party type'
  }, {
    parties: [text('party', 'Party'), text('type', 'Type'), text('added_on', 'Added on'), text('first_entry', 'First entry'), count('entries', 'Entries'), text('phone', 'Phone'), text('gstin', 'GSTIN'), text('pan', 'PAN'), money('billed', 'Billed'), money('paid', 'Paid'), chip('use', 'Use')],
    by_type: [text('type', 'Type'), count('count', 'New'), count('in_use', 'In use'), money('billed', 'Billed'), money('paid', 'Paid')]
  }, [['new_count', 'New parties', 'count'], ['in_use_count', 'In use', 'count'], ['unused_count', 'No entry yet', 'count', 'warn'], ['gstin_count', 'With GSTIN', 'count'], ['pan_count', 'With PAN', 'count'], ['billed_amount', 'Billed'], ['paid_amount', 'Paid']]),
  'Inactive Parties': base(['parties'], {
    parties: 'No entry for 1800+ days or never used — longest idle first'
  }, {
    parties: [text('party', 'Party'), text('type', 'Type'), text('last_activity', 'Last entry'), text('last_kind', 'Last entry type'), days('idle_days', 'Idle (days)'), count('entries', 'Entries'), text('added_on', 'Added on'), text('phone', 'Phone'), money('we_owe', 'We owe'), money('they_owe', 'They owe us'), chip('state', 'State'), chip('master', 'Master')]
  }, [['inactive_count', 'Inactive (1800+ days)', 'count'], ['never_used_count', 'Never used', 'count'], ['open_money_count', 'Still with money open', 'count', 'bad'], ['we_owe_amount', 'We still owe them'], ['they_owe_amount', 'They still owe us'], ['active_count', 'Active parties', 'count'], ['party_count', 'All parties', 'count'], ['threshold_days', 'Inactive after (days)', 'count']]),
  'Party Compliance Status': base(['parties'], {
    parties: 'Per party — problems first'
  }, {
    parties: [text('party', 'Party'), text('type', 'Type'), chip('result', 'Result'), text('gstin', 'GSTIN'), chip('gstin_status', 'GSTIN check'), text('pan', 'PAN'), chip('pan_status', 'PAN check'), chip('pan_match', 'GSTIN ↔ PAN'), text('phone', 'Phone'), text('bank', 'Bank'), money('gst_charged', 'GST charged'), text('issues', 'Issues', {
      wrap: true
    })]
  }, [['attention_count', 'Need attention', 'count'], ['gst_risk_count', 'GST at risk', 'count', 'bad'], ['gst_at_risk_amount', 'GST credit at risk'], ['ok_count', 'All in order', 'count'], ['party_count', 'Parties', 'count'], ['gstin_missing_count', 'GSTIN missing', 'count', 'warn'], ['gstin_invalid_count', 'GSTIN wrong format', 'count', 'bad'], ['pan_missing_count', 'PAN missing', 'count', 'warn'], ['pan_invalid_count', 'PAN wrong format', 'count', 'bad'], ['mismatch_count', 'GSTIN–PAN mismatch', 'count', 'bad']]),
  'Data Quality': base(['checks', 'problems'], {
    checks: 'Checks — red = high, amber = medium',
    problems: 'Every problem — tap a row to open the entry'
  }, {
    checks: [text('check', 'Check'), severity('Priority', PRIORITY), count('count', 'Problems'), text('fix', 'How to fix', {
      wrap: true
    }), chip('result', 'Result')],
    problems: [text('what', 'Where'), text('check', 'Problem'), text('detail', 'Detail', {
      wrap: true
    }), money('amount', 'Amount', loose), severity('Priority', PRIORITY)]
  }, [['issue_count', 'Problems found', 'count'], ['high_count', 'High', 'count', 'bad'], ['medium_count', 'Medium', 'count', 'warn'], ['low_count', 'Low', 'count'], ['check_count', 'Checks run', 'count'], ['clean_count', 'Checks clean', 'count'], ['party_count', 'Parties checked', 'count'], ['entry_count', 'Entries checked', 'count']], {
    tableLinks: ['problems']
  }),
  'Compliance Checklist': base(['checklist', 'details'], {
    checklist: 'GST / TDS duties and internal controls',
    details: 'What needs action — tap a row to open the entry'
  }, {
    checklist: [text('check', 'Check', {
      wrap: true
    }), count('count', 'Items', null), money('amount', 'Amount', loose), text('detail', 'What to do', {
      wrap: true
    }), chip('result', 'Result')],
    details: [text('what', 'Where'), text('check', 'Check', {
      wrap: true
    }), text('detail', 'Detail', {
      wrap: true
    }), money('amount', 'Amount', loose)]
  }, [['attention_count', 'Need action', 'count'], ['ok_count', 'In order', 'count'], ['info_count', 'For your filing', 'count'], ['check_count', 'Checks', 'count'], ['gst_at_risk_amount', 'GST credit at risk'], ['tds_to_deposit_amount', 'Individual TDS to deposit'], ['govt_tds_amount', 'Govt TDS (26AS)'], ['govt_gst_tds_amount', 'GST TDS by govt']], {
    tableLinks: ['details']
  })
};
};
__defs["components/ledger/ledgerFormat"] = function (module, exports) {
"use strict";

Object.defineProperty(exports, "__esModule", {
  value: true
});
exports.formatLedgerMoney = void 0;
const formatLedgerMoney = value => value == null || !Number.isFinite(Number(value)) ? '—' : new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2
}).format(Math.abs(Number(value)) < 0.005 ? 0 : Number(value));
exports.formatLedgerMoney = formatLedgerMoney;
};
__defs["components/salary/salaryReportConfig"] = function (module, exports) {
"use strict";

Object.defineProperty(exports, "__esModule", {
  value: true
});
exports.filterLabels = exports.SALARY_REPORT_VIEWS = void 0;
// Column/tile layout of the 10 Batch7 salary reports. `total` = summary key for the footer, 'sum' = add the paise of the rows.
const money = (key, label, total = key) => ({
  key,
  label,
  money: true,
  total
});
const text = (key, label) => ({
  key,
  label
});
const count = (key, label, total = 'sum') => ({
  key,
  label,
  count: true,
  total
});
const status = {
  key: 'status',
  label: 'Status',
  status: true
};
const slipMoney = [money('gross', 'Gross'), money('employee_deductions', 'Employee deductions'), money('entitlement_before_recovery', 'Entitlement'), money('advance_recovered', 'Advance recovered'), money('net_payable', 'Net payable'), money('paid_through_cutoff', 'Paid'), money('residual_due', 'Due')];
const employer = [money('employer_pf', 'Employer PF'), money('employer_esi', 'Employer ESI'), money('ctc', 'CTC')];
const ctcColumns = first => [first, count('staff_count', 'Headcount', null), money('gross', 'Gross', 'total_gross'), money('employer_pf', 'Employer PF', 'total_employer_pf'), money('employer_esi', 'Employer ESI', 'total_employer_esi'), money('ctc', 'CTC', 'total_ctc'), count('missing_history_count', 'Missing history', 'missing_history_count')];
const ctcTiles = [['total_gross', 'Gross salary'], ['total_employer_pf', 'Employer PF'], ['total_employer_esi', 'Employer ESI'], ['total_ctc', 'Total CTC'], ['staff_count', 'Staff', 'count'], ['missing_history_count', 'Missing history', 'count']];
const staffBridge = [text('staff_name', 'Staff'), text('designation', 'Designation'), money('opening_salary_balance', 'Opening due', 'sum'), money('opening_arrears_introduced', 'Arrears opening', 'sum'), money('period_salary_entitlement_change', 'Net earned', 'sum'), money('period_salary_paid', 'Paid in period', 'sum'), money('balance', 'Closing due', 'total_balance'), money('advance_outstanding', 'Advance', 'total_advance'), money('combined_balance', 'Net (due − advance)', 'sum')];
const balanceTiles = [['total_staff', 'Staff', 'count'], ['total_salary_due', 'Salary due (cumulative)'], ['total_salary_paid', 'Salary paid'], ['total_balance', 'Closing due'], ['total_advance', 'Advance outstanding'], ['period_salary_cost', 'Gross cost (period)'], ['total_ctc', 'CTC (period)'], ['missing_history_count', 'Missing history', 'count'], ['advance_outside_staff_list', 'Advance (Individuals not in Salary)']]; // NC-17

const SALARY_REPORT_VIEWS = exports.SALARY_REPORT_VIEWS = {
  S01: {
    tables: ['salary_slips'],
    link: true,
    columns: [text('month', 'Month'), text('staff_name', 'Staff'), text('designation', 'Designation'), text('sites', 'Sites'), {
      key: 'earnings',
      label: 'Earnings',
      components: true
    }, {
      key: 'employee_deduction_components',
      label: 'Deductions',
      components: true
    }, ...slipMoney.slice(0, 2), money('salary_tds', 'Salary TDS'), text('salary_tds_status', 'Salary TDS deposit'), ...slipMoney.slice(2), status, ...employer],
    tiles: [['total_slips', 'Payslips', 'count'], ['staff_count', 'Staff', 'count'], ['gross', 'Gross'], ['employee_deductions', 'Employee deductions'], ['salary_tds', 'Salary TDS cut'], ['salary_tds_deposited', 'Salary TDS deposited'], ['salary_tds_to_deposit', 'Salary TDS to deposit'], ['advance_recovered', 'Advance recovered'], ['net_payable', 'Net payable'], ['paid_through_cutoff', 'Paid'], ['residual_due', 'Due'], ['ctc', 'CTC'], ['paid_count', 'Paid slips', 'count'], ['partial_count', 'Partial slips', 'count'], ['unpaid_count', 'Unpaid slips', 'count']]
  },
  S02: {
    tables: ['sites'],
    columns: [text('site', 'Site'), count('staff_count', 'Staff', null), count('slip_count', 'Slips'), money('gross_salary_cost', 'Gross cost'), ...employer, money('entitlement', 'Entitlement'), money('advance_recovered', 'Advance recovered'), money('paid_through_cutoff', 'Paid'), money('salary_due', 'Due')],
    tiles: [['total_sites', 'Sites', 'count'], ['staff_count', 'Staff', 'count'], ['gross_salary_cost', 'Gross cost'], ['ctc', 'CTC'], ['paid_through_cutoff', 'Paid (payslips)'], ['salary_due', 'Due (payslips; arrears not here)']] // NC-16 / NC-22: opening arrears are not site cost
  },
  S03: {
    tables: ['staff'],
    columns: [...staffBridge, status],
    tiles: balanceTiles,
    sources: ['salary_sources', 'advance_sources', 'missing_history']
  },
  S04: {
    tables: ['salary_slips', 'opening_arrears'],
    link: true,
    columns: [text('month', 'Month'), text('staff_name', 'Staff'), money('net_salary', 'Net payable', 'sum'), money('paid', 'Paid', 'sum'), money('balance', 'Due', 'sum'), status],
    tiles: [['total_slips', 'Payslips', 'count'], ['paid_count', 'Paid slips', 'count'], ['partial_count', 'Partial slips', 'count'], ['unpaid_count', 'Unpaid slips', 'count'], ['opening_arrears_count', 'Arrears openings', 'count'], ['opening_arrears_due', 'Arrears due']],
    sources: ['missing_history']
  },
  S05: {
    tables: ['earnings', 'employee_deductions', 'employer_contributions'],
    bridge: true,
    columns: [text('component', 'Component'), money('amount', 'Amount', 'sum')],
    tiles: [['total_slips', 'Payslips', 'count'], ['gross', 'Gross'], ['employee_deductions', 'Employee deductions'], ['salary_tds', 'Salary TDS cut'], ['salary_tds_deposited', 'Salary TDS deposited'], ['salary_tds_to_deposit', 'Salary TDS to deposit'], ['net_payable', 'Net payable'], ['ctc', 'CTC']]
  },
  S06: {
    tables: ['designations'],
    columns: [text('designation', 'Designation'), count('headcount', 'Headcount'), count('slip_count', 'Slips'), ...slipMoney, ...employer],
    tiles: [['total_designations', 'Designations', 'count'], ['staff_count', 'Staff', 'count'], ['gross', 'Gross'], ['net_payable', 'Net payable'], ['paid_through_cutoff', 'Paid'], ['residual_due', 'Due'], ['ctc', 'CTC']]
  },
  S07: {
    tables: ['staff'],
    columns: [text('staff_name', 'Staff'), text('designation', 'Designation'), money('total_salary_due', 'Salary due (cumulative)'), money('total_salary_paid', 'Salary paid'), money('balance', 'Closing due', 'total_balance'), money('advance_outstanding', 'Advance', 'total_advance'), money('combined_balance', 'Net (due − advance)', 'sum'), money('period_earned_salary_cost', 'Gross cost (period)', 'period_salary_cost'), money('ctc', 'CTC (period)', 'total_ctc'), status],
    tiles: balanceTiles,
    sources: ['salary_sources', 'advance_sources', 'missing_history']
  },
  CTC01: {
    tables: ['breakdown'],
    columns: ctcColumns(text('site', 'Site')),
    tiles: ctcTiles,
    sources: ['sources']
  },
  CTC02: {
    tables: ['breakdown'],
    columns: ctcColumns(text('month', 'Earning month')),
    tiles: ctcTiles,
    sources: ['sources']
  },
  CTC03: {
    tables: ['breakdown'],
    columns: ctcColumns(text('staff', 'Staff')),
    tiles: ctcTiles,
    sources: ['sources']
  }
};

// Filter labels depend on what the date means for that report.
const filterLabels = code => ({
  month: code === 'S03' ? 'Position at end of month' : code === 'S04' ? 'Status at end of month' : 'Earning month',
  date_from: code === 'S03' ? 'From' : 'Earned from',
  date_to: code === 'S03' ? 'Position as at' : code === 'S04' ? 'Status as at' : code.startsWith('CTC') ? 'Earned up to' : 'Up to (cash too)'
});
exports.filterLabels = filterLabels;
};

var __views = __req('components/reports/registerReportConfig');
// One answer of the website -> the view the website's screen would use, plus the cells its 'get' functions write. null = no config view.
function __shape(data, view) {
  if (!view) return 'null';
  var tables = {}, cells = {};
  (view.tables || []).forEach(function (t) {
    var cols = (view.tableColumns && view.tableColumns[t]) || view.columns || [];
    tables[t] = cols.map(function (c) { return { key: c.key, label: c.label, money: !!c.money, count: !!c.count, status: !!c.status, pct: !!c.pct, signed: !!c.signed,
      qty: !!c.qty, components: !!c.components, total: c.total == null ? null : c.total, made: typeof c.get === 'function' }; });
    var made = cols.filter(function (c) { return typeof c.get === 'function'; });
    if (made.length) cells[t] = ((data.sections || {})[t] || []).map(function (r) { var o = {};
      made.forEach(function (c) { var v = c.get(r, data); o[c.key] = (v == null || typeof v === 'object') ? null : v; }); return o; });
  });
  return JSON.stringify({ hero: !!view.hero, bridge: !!view.bridge, sources: view.sources || [], tiles: view.tiles || [], tables: view.tables || [],
    titles: view.titles || {}, columns: tables, cells: cells, links: view.tableLinks || [] });
}
function sitepeView(text) { var data = JSON.parse(text); return __shape(data, __views.registerView(data)); }
// Salary Reports (S01-S07, CTC01-03): the website picks the view by the report's code (SalaryReportView).
function sitepeSalaryView(code, text) { var data = JSON.parse(text), views = __req('components/salary/salaryReportConfig').SALARY_REPORT_VIEWS;
  return data.sections && views[code] ? __shape(data, views[code]) : 'null'; }
