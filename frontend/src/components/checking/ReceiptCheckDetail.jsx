import React from 'react';
import { formatCurrency, formatDate } from '../../services/api';
import { OTHER_PARTS } from '../receipts/receiptMath';

const KIND = { original: 'Govt receipt', receipt_reversal: 'Receipt reversed', collection: 'Deduction received back', collection_reversal: 'Received-back reversed',
  writeoff: 'Deduction closed', writeoff_reversal: 'Closed deduction reopened' };
const CUTS = [['tds_deduction', 'TDS cut'], ['gst_deduction', 'GST TDS cut'], ['retention_deduction', 'Retention (held by govt)'], ['other_deduction', 'Other deduction']];

const Cell = ({ id, label, value }) => (
  <div className="min-w-0 rounded-lg bg-slate-50 px-3 py-2" data-testid={`receipt-check-${id}`}>
    <p className="text-[9px] font-bold uppercase tracking-wide text-slate-400">{label}</p>
    <p className="break-words text-xs font-semibold text-slate-900">{value}</p>
  </div>
);

// The whole govt receipt for the checker: bill, every cut, the cheque that reached the bank, and where it came in.
export const ReceiptCheckDetail = ({ detail: r }) => {
  const cells = [
    ['type', 'Entry type', KIND[r.record_type] || 'Govt receipt'],
    ['no', 'Receipt no', r.receipt_no || '—'],
    ['date', 'Receipt date', formatDate(r.receipt_date)],
    ['site', 'Site', r.site_name || '—'],
    ['ra', 'RA bill no', r.ra_bill_no || '—'],
    r.expected_amount ? ['expected', 'Expected gross', formatCurrency(r.expected_amount)] : null,
    ['gross', 'Gross (govt bill)', formatCurrency(r.gross_amount)],
    ...CUTS.filter(([k]) => Number(r[k])).map(([k, l]) => [k, l, formatCurrency(r[k])]),
    ...OTHER_PARTS.filter(([k]) => Number(r[k])).map(([k, l]) => [k, `${l} (in Other)`, formatCurrency(r[k])]),
    ['mode', 'Mode', r.payment_mode === 'neft' ? 'NEFT / RTGS' : 'Cheque'],
    ['ref', 'Cheque / ref no', r.cheque_no || '—'],
    ['bank', 'Received in bank', r.bank_label || '—'],
  ].filter(Boolean);
  return (
    <div className="space-y-2" data-testid="receipt-check-detail">
      <div className="grid grid-cols-2 gap-2">{cells.map(([id, l, v]) => <Cell key={id} id={id} label={l} value={v} />)}</div>
      <div className="flex items-center justify-between rounded-lg border border-emerald-100 bg-emerald-50 px-3 py-2" data-testid="receipt-check-net">
        <span className="text-[10px] font-bold uppercase text-emerald-700">Cheque amount (to bank)</span>
        <span className="text-base font-extrabold tabular-nums text-emerald-700">{formatCurrency(r.net_amount)}</span>
      </div>
    </div>
  );
};
