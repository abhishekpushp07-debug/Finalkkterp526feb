import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { formatCurrency } from '../../services/api';
import { RetentionGot } from './RetentionGot';

const RETENTION_KEYS = ['refundable', 'retention_due', 'retention_deferred', 'recoverable_now'];

// Owner note 8 Dec: Govt cuts in three boxes; Recoverable Now = Retention Due only.
const BOXES = [['tax_credit', 'Tax Credit', 'TDS + GST cut: kharcha, and your tax credit'], ['refundable', 'Refundable', 'Security Deposit / Retention not yet back'],
  ['non_refundable', 'Non-refundable', 'Labour Cess, Royalty, Penalty, Other: kharcha'], ['recoverable_now', 'Recoverable Now', '= Retention Due'],
  ['retention_due', 'Retention Due', 'Return date has passed'], ['retention_deferred', 'Retention Deferred', 'Return date later or not set'],
  ['te_held', 'Time Extension rok', 'Rok liya, wapas aana baaki (aa bhi sakta hai, nahi bhi)']];

export const GovtBoxes = ({ boxes, onPick }) => (boxes ? (
  <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3" data-testid="govt-boxes">{BOXES.map(([key, title, hint]) => (
    <button key={key} type="button" onClick={() => onPick({ key, title: `Govt · ${title}` })} data-testid={`govt-box-${key}`}
      className="rounded-xl border border-emerald-100 bg-white/80 p-3 text-left transition-colors hover:border-emerald-400">
      <p className="text-[10px] font-extrabold uppercase text-slate-500">Govt · {title}</p>
      <p className="text-base font-black tabular-nums text-emerald-700" data-testid={`govt-box-${key}-value`}>{formatCurrency(boxes[key])}</p>
      <p className="text-[10px] text-slate-400">{hint}</p>
    </button>))}</div>) : null);

// Any Govt amount opens its RA bill-wise list; a receipt row opens that receipt.
export const GovtBillsDialog = ({ pick, bills, onClose, onSaved }) => {
  const navigate = useNavigate();
  const key = pick?.key === 'recoverable_now' ? 'retention_due' : pick?.key;
  const retention = RETENTION_KEYS.includes(pick?.key);
  const rows = (bills || []).filter(b => (!pick?.siteId || b.site_id === pick.siteId) && Math.abs(b[key] || 0) > 0.004);
  return (
    <Dialog open={!!pick} onOpenChange={open => !open && onClose()}>
      <DialogContent className="max-w-3xl" data-testid="govt-bills-dialog">
        <DialogHeader><DialogTitle>{pick?.title} · RA bill-wise ({rows.length})</DialogTitle></DialogHeader>
        <div className="max-h-[60vh] overflow-auto"><table className="w-full text-xs" data-testid="govt-bills-table">
          <thead><tr className="text-left text-slate-500">{['RA bill', 'Receipt', 'Date', 'Site', key === 'te_held' ? 'Wapsi date' : 'Retention date', 'Amount', ...(retention ? [''] : [])].map(h => <th key={h} className="p-2">{h}</th>)}</tr></thead>
          <tbody>{rows.map(b => (
            <tr key={b.id} data-testid={`govt-bill-${b.id}`} onClick={() => b.source_type === 'receipt' && navigate(`/receipts/${b.id}`)}
              className={`border-t ${b.source_type === 'receipt' ? 'cursor-pointer hover:bg-emerald-50' : ''}`}>
              <td className="p-2 font-semibold">{b.ra_bill_no || '-'}</td><td className="p-2">{b.receipt_no}{b.source_type === 'opening' ? ' (opening)' : ''}</td>
              <td className="p-2">{b.date}</td><td className="p-2">{b.site}</td><td className="p-2">{key === 'te_held' ? b.te_due_on || 'pata nahi' : b.retention_due_on || '-'}</td>
              <td className="p-2 text-right font-bold tabular-nums">{formatCurrency(b[key])}</td>
              {retention && <td className="p-2 text-right"><RetentionGot bill={b} onSaved={onSaved} /></td>}
            </tr>))}</tbody>
          <tfoot><tr className="border-t font-bold"><td className="p-2" colSpan={5}>Total</td>
            <td className="p-2 text-right tabular-nums" data-testid="govt-bills-total">{formatCurrency(rows.reduce((s, b) => s + (b[key] || 0), 0))}</td>{retention && <td />}</tr></tfoot>
        </table></div>
      </DialogContent>
    </Dialog>
  );
};
