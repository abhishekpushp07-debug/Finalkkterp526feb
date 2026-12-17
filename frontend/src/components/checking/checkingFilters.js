// Checking list filters: site, search, dates and "late only". The list, the tab counts and the header all count these same
// filtered entries (R-BUG-499), and a checker can keep only the entries written days after their own day (R-BUG-545).
const REFS = ['company_challan_no', 'vehicle_no', 'company_challan_nos', 'system_challan_nos', 'vehicle_nos', 'reference_no', 'receipt_no',
  'ra_bill_no', 'cheque_no', 'supplier_invoice_no', 'advance_no'];

// R-BUG-480: the entry's own day, not the day it was typed
export const entryDay = e => (e.bill_date || e.challan_date || e.payment_date || e._date || e.advance_date || e.expense_date || e.receipt_date
  || e.salary_date || e.created_at || '').slice(0, 10);

export const isLate = e => Number(e.late_days) > 0;

const says = (e, q) => (e._ref || e.bill_no || e.challan_no || e.payment_no || e.expense_no || '').toLowerCase().includes(q)
  || REFS.some(k => String(e[k] || '').toLowerCase().includes(q))
  || ['party_name', 'site_name', 'remarks', 'flag_reason'].some(k => (e[k] || '').toLowerCase().includes(q));

export const narrow = (rows, { sites, query, from, to }) => rows.filter(e =>
  (!sites.length || sites.includes(e._site_id || e.site_id)) && (!query || says(e, query.toLowerCase()))
  && (!from || entryDay(e) >= from) && (!to || entryDay(e) <= to));

export const inTab = tab => e => e.checked_status === (tab === 'flagged' ? 'flagged' : 'unchecked');   // All Pending = strictly unchecked only
