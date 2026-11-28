import React from 'react';
import { PartyStatementButton } from './PartyStatementButton';
import { INCOME_VIEWS } from './incomeReportConfig';
import { FINANCE_VIEWS } from './financeReportConfig';
import { PROFIT_VIEWS } from './companyReportConfig';
import { PROGRESS_VIEWS } from './progressReportConfig';
import { CONTROL_VIEWS } from './controlReportConfig';

// Column/tile layout of the Batch10 registers (bills, payments, challans, GRN). `total: 'sum'` adds the paise of the rows.
const money = (key, label) => ({ key, label, money: true, total: 'sum' });
const text = (key, label, extra = {}) => ({ key, label, ...extra });
const count = (key, label, total = 'sum') => ({ key, label, count: true, ...(total ? { total } : {}) });
const chip = (key, label, get) => ({ key, label, status: true, ...(get ? { get } : {}) });
const human = v => (v ? String(v).replace(/_/g, ' ').replace(/^\w/, c => c.toUpperCase()) : '');
const checking = chip('checked_status', 'Checking');

// ── Payments (Q22 Q23 Q24 Q26 F03 V42 L04) ──
const payRows = [text('payment_no', 'Payment no.'), text('party', 'Party'), text('date', 'Date'), text('site', 'Site'),
  text('bank_account', 'Bank / Cash'), { key: 'payment_type', label: 'Type', get: r => human(r.payment_type) }, text('against', 'Against bills', { wrap: true }),
  text('reversal_link', 'Linked entry'), chip('entry', 'Entry', r => (r.cancelled ? 'cancelled' : r.entry)), money('amount', 'Amount'), checking];
const payGroup = (key, name, get) => [{ key, label: name, ...(get ? { get } : {}) }, count('payment_count', 'Payments'), count('count', 'Entries'),
  money('paid_amount', 'Paid'), money('reversed_amount', 'Reversed / refund'), money('amount', 'Net paid')];
const payColumns = {
  payments: payRows, by_mode: payGroup('mode', 'Mode', r => human(r.mode)), by_bank_account: payGroup('bank_account', 'Bank / Cash'),
  by_party_type: payGroup('party_type', 'Party type', r => human(r.party_type)), by_payment_type: payGroup('payment_type', 'Payment type', r => human(r.payment_type)),
  by_party: payGroup('party', 'Party'), by_site: payGroup('site', 'Site'),
  monthly_trend: [text('month', 'Month'), count('count', 'Entries'), money('amount', 'Net paid')],
};
const payTiles = [['net_paid_amount', 'Net paid'], ['gross_paid_amount', 'Paid'], ['reversed_amount', 'Reversed'], ['refund_amount', 'Refunds'],
  ['cash_amount', 'Cash'], ['bank_amount', 'Bank'], ['payment_count', 'Payments', 'count'], ['reversal_count', 'Reversals', 'count'],
  ['allocated_amount', 'Against bills'], ['advance_amount', 'Advance / on account'], ['unchecked_amount', 'Pending check'], ['unchecked_count', 'Unchecked', 'count']];
const statement = (row, data, testId) => <PartyStatementButton partyId={row.party_id} partyName={row.party} period={data.period} siteIds={data.scope?.site_ids} testId={testId} />;
const payView = (tables, tiles = payTiles) => ({ hero: true, sticky: true, tables, tiles, tableColumns: payColumns, tableLinks: ['payments'], actions: { by_party: statement },
  titles: { payments: 'Payments (minus rows = reversals / refunds)' } });

// ── Bills (F02 L03) ──
const billRows = [text('bill_no', 'Bill no.'), text('party', 'Party'), text('date', 'Date'), text('site', 'Site'),
  { key: 'bill_type', label: 'Type', get: r => human(r.bill_type) }, text('company_challan_no', 'Company Challan No', { wrap: true }), text('challan_no', 'System Challan No'), text('vehicle_no', 'Vehicle No', { wrap: true }),
  money('taxable_amount', 'Taxable'),
  money('tax_amount', 'GST'), money('charges_amount', 'Charges'), money('amount', 'Invoice'), money('paid_amount', 'Paid'),
  money('outstanding_amount', 'Outstanding'), chip('payment_status', 'Payment'), checking];
const billGroup = (key, name, get) => [{ key, label: name, ...(get ? { get } : {}) }, count('count', 'Bills'), money('amount', 'Invoice'),
  money('paid_amount', 'Paid'), money('outstanding_amount', 'Outstanding')];
const billColumns = {
  bills: billRows, top_bills: billRows, by_type: billGroup('bill_type', 'Bill type', r => human(r.bill_type)), by_party: billGroup('party', 'Party'),
  by_site: billGroup('site', 'Site'), by_payment_status: [chip('payment_status', 'Payment'), count('count', 'Bills'), money('amount', 'Invoice')],
  monthly_trend: [text('month', 'Month'), count('count', 'Bills'), money('amount', 'Invoice')],
};
const billTiles = [['invoice_amount', 'Invoice value'], ['paid_amount', 'Paid'], ['outstanding_amount', 'Outstanding'], ['payable_now_amount', 'Payable now'],
  ['retention_held_amount', 'Retention held'], ['withholding_amount', 'Individual TDS'], ['tax_amount', 'GST'], ['bill_count', 'Bills', 'count'],
  ['unpaid_count', 'Unpaid', 'count'], ['partial_count', 'Part paid', 'count'], ['unchecked_count', 'Unchecked', 'count'], ['challan_bill_count', 'From challans', 'count']];
const billView = tables => ({ hero: true, sticky: true, tables, tiles: billTiles, tableColumns: billColumns, tableLinks: ['bills', 'top_bills'] });

// ── Challans (O49 L09) and mismatch (O59) ──
const challanNos = [text('company_challan_no', 'Company Challan No'), text('challan_no', 'System Challan No')];
const challanRows = [...challanNos, text('vehicle_no', 'Vehicle No'), text('party', 'Party'), text('date', 'Date'), text('site', 'Site'), text('bill_nos', 'Bills', { wrap: true }),
  text('last_bill_date', 'Last bill'), money('amount', 'Challan value'), money('billed_amount', 'Billed'), money('remaining_amount', 'To bill'),
  count('age_days', 'Age (days)', null), chip('billing', 'Billing'), checking];
const challanGroup = (key, name, get) => [{ key, label: name, ...(get ? { get } : {}) }, count('count', 'Challans'), money('amount', 'Challan value'),
  money('billed_amount', 'Billed'), money('remaining_amount', 'To bill')];
const challanColumns = {
  challans: challanRows, by_billing: [chip('billing', 'Billing'), ...challanGroup('billing', '').slice(1)], by_party: challanGroup('party', 'Party'),
  by_site: challanGroup('site', 'Site'), monthly_trend: [text('month', 'Month'), count('count', 'Challans'), money('amount', 'Challan value')],
};
const pairRows = [...challanNos, text('party', 'Party'), text('date', 'Date'), text('site', 'Site'), text('bill_nos', 'Bills', { wrap: true }),
  money('amount', 'Challan value'), money('billed_amount', 'Billed'), money('difference_amount', 'Difference'), text('quantity_note', 'Quantity gap', { wrap: true }),
  text('reason', 'Reason', { wrap: true })];
const openRows = [...challanNos, text('party', 'Party'), text('date', 'Date'), text('site', 'Site'), text('bill_nos', 'Bills so far', { wrap: true }),
  money('amount', 'Challan value'), money('billed_amount', 'Billed'), money('remaining_amount', 'To bill'), count('age_days', 'Age (days)', null), chip('billing', 'Billing')];

// ── GRN (I15) ──
const grnColumns = {
  register: [text('txn_no', 'GRN / doc no.'), text('company_challan_no', 'Company Challan No'), text('vehicle_no', 'Vehicle No'), text('supplier', 'Supplier'), text('date', 'Date'), text('site', 'Site'), text('kind', 'Receipt type'),
    text('items', 'Items', { wrap: true }), count('lines', 'Lines'), money('value', 'Value')],
  by_supplier: [text('supplier', 'Supplier'), count('count', 'Receipts'), money('value', 'Value')],
  by_site: [text('site', 'Site'), count('count', 'Receipts'), money('value', 'Value')],
  monthly_trend: [text('month', 'Month'), count('count', 'Receipts'), money('value', 'Value')],
};

export const REGISTER_VIEWS = {
  'Payment Summary': payView(['payments', 'by_mode', 'by_party_type', 'by_site']),
  'Payments by Bank Account': payView(['by_bank_account', 'payments']),
  'Payments by Party Type': payView(['by_party_type', 'by_party', 'payments']),
  'Recent Payments': payView(['payments'], [...payTiles.slice(0, 8), ['shown_count', 'Shown', 'count'], ['available_count', 'Available', 'count']]),
  'Payments Analysis': payView(['by_payment_type', 'by_mode', 'by_party', 'by_site', 'monthly_trend', 'payments']),
  'Payment History': payView(['monthly_trend', 'by_bank_account', 'by_party', 'payments']),
  'Payment Register': payView(['payments', 'by_mode', 'by_bank_account', 'by_party']),
  'Bills Analysis': billView(['by_type', 'by_party', 'by_site', 'by_payment_status', 'monthly_trend', 'top_bills', 'bills']),
  'Bill Register': billView(['bills', 'by_party', 'by_site']),
  'Challan Register': { hero: true, sticky: true, tables: ['challans', 'by_billing', 'by_party', 'by_site'], tableColumns: challanColumns, tableLinks: ['challans'],
    tiles: [['challan_amount', 'Challan value'], ['billed_amount', 'Billed'], ['remaining_amount', 'To bill'], ['challan_count', 'Challans', 'count'],
      ['billed_count', 'Fully billed', 'count'], ['part_billed_count', 'Part billed', 'count'], ['unbilled_count', 'Unbilled', 'count'], ['unchecked_count', 'Unchecked', 'count']] },
  'Challan-Bill Mismatch': { hero: true, sticky: true, tables: ['mismatches', 'part_billed', 'unbilled', 'matched'], tableLinks: ['mismatches', 'part_billed', 'unbilled', 'matched'],
    titles: { mismatches: 'Mismatched challan ↔ bill pairs', part_billed: 'Part billed (still to invoice)', unbilled: 'Not billed yet', matched: 'Matched pairs' },
    tableColumns: { mismatches: pairRows, matched: pairRows, part_billed: openRows, unbilled: openRows },
    tiles: [['to_bill_amount', 'Still to bill'], ['billed_pair_count', 'Billed pairs', 'count'], ['matched_pair_count', 'Matched', 'count'],
      ['mismatch_count', 'Mismatches', 'count'], ['gross_difference_amount', 'Difference'], ['part_billed_count', 'Part billed', 'count'],
      ['part_billed_remaining_amount', 'Part billed · to bill'], ['unbilled_count', 'Unbilled', 'count'], ['unbilled_amount', 'Unbilled value']] },
  'GRN Register': { hero: true, sticky: true, tables: ['register', 'by_supplier', 'by_site', 'monthly_trend'], tableColumns: grnColumns, tableLinks: ['register'],
    tiles: [['receipt_value', 'Received value'], ['grn_count', 'Receipts', 'count'], ['receipt_line_count', 'Lines', 'count'],
      ['supplier_count', 'Suppliers', 'count'], ['site_count', 'Sites', 'count']] },
};

export const registerView = data => {
  const view = data?.sections && (REGISTER_VIEWS[data.report_name] || INCOME_VIEWS[data.report_name] || FINANCE_VIEWS[data.report_name] || PROFIT_VIEWS[data.report_name] || PROGRESS_VIEWS[data.report_name] || CONTROL_VIEWS[data.report_name]);
  return (typeof view === 'function' ? view(data) : view) || null;
};
