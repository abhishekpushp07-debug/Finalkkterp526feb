import React, { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../../services/managedAxios';
import { formatCurrency, formatDate } from '../../../services/api';
import { ReportModal } from '../../ReportModal';
import { errText } from '../lrKit';

const due = n => (n > 0 ? `${formatCurrency(n)} dena hai` : n < 0 ? `${formatCurrency(-n)} advance` : 'Barabar');

const Book = ({ book }) => (
  <div className="overflow-x-auto rounded-xl border border-slate-200" data-testid={`sc-ledger-book-${book.id || 'common'}`}>
    <table className="w-full min-w-[560px] text-xs">
      <thead className="bg-slate-50 text-left text-slate-500"><tr><th className="px-3 py-2">Tareekh</th><th className="px-3 py-2">No.</th><th className="px-3 py-2">Kya</th>
        <th className="px-3 py-2 text-right">Bill (+)</th><th className="px-3 py-2 text-right">Diya (−)</th><th className="px-3 py-2 text-right">Baaki</th></tr></thead>
      <tbody>{book.rows.length ? book.rows.map(r => (
        <tr key={r.row_id} className="border-t border-slate-100" data-testid={`sc-ledger-row-${r.row_id}`}>
          <td className="px-3 py-1.5">{formatDate(r.date)}</td><td className="px-3 py-1.5 font-semibold">{r.ref_no}</td><td className="px-3 py-1.5 text-slate-600">{r.description}</td>
          <td className="px-3 py-1.5 text-right tabular-nums">{r.debit ? formatCurrency(r.debit) : ''}</td><td className="px-3 py-1.5 text-right tabular-nums">{r.credit ? formatCurrency(r.credit) : ''}</td>
          <td className="px-3 py-1.5 text-right tabular-nums font-bold">{formatCurrency(r.balance)}</td></tr>))
        : <tr><td colSpan={6} className="px-3 py-6 text-center text-slate-400">Abhi koi bill ya payment nahi</td></tr>}</tbody>
    </table>
  </div>
);

// C5: one contractor's ledgers: every deal separately + Common (no deal) + the combined total (= his party ledger).
export const DealLedgerModal = ({ target, onClose }) => {
  const [data, setData] = useState(null);
  const [pick, setPick] = useState(null);
  useEffect(() => {
    if (!target) { setData(null); return undefined; }
    let live = true;
    setData(null); setPick(target.focus || null);
    axios.get('/api/labour-register/subcontracts/deal-ledgers', { params: { party_id: target.partyId, site_id: target.siteId || undefined } })
      .then(r => live && setData(r.data)).catch(e => { if (live) { toast.error(errText(e, 'Ledger nahi khula')); onClose(); } });
    return () => { live = false; };
  }, [target, onClose]);
  const books = data ? [...data.deals.filter(b => b.status === 'active' || b.rows.length || b.id === target?.focus), data.common] : [];     // a Band deal with no rows adds nothing
  const shown = books.find(b => (b.id || 'common') === (pick || books[0]?.id || 'common')) || books[0];
  return (
    <ReportModal open={Boolean(target)} onClose={onClose} title={`Ledger · ${target?.partyName || ''}`} subtitle={target?.siteName ? `Site: ${target.siteName}` : 'Sab sites'} size="xl" testId="sc-ledger-modal">
      {!data ? <p className="flex items-center gap-2 p-6 text-sm text-slate-500" data-testid="sc-ledger-loading"><Loader2 className="h-4 w-4 animate-spin" />Ledger aa raha hai…</p> : (
        <div className="space-y-4 p-5">
          <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">{books.map(b => {
            const key = b.id || 'common';
            return (
              <button key={key} type="button" onClick={() => setPick(key)} aria-pressed={shown === b} data-testid={`sc-ledger-pick-${key}`}
                className={`rounded-xl border px-3 py-2 text-left transition-[border-color,background-color] ${shown === b ? 'border-amber-500 bg-amber-50' : 'border-slate-200 bg-white hover:border-slate-300'}`}>
                <span className="block text-sm font-bold text-slate-900">{b.name}{b.status === 'closed' ? ' (Band)' : ''}</span>
                <span className="block text-[11px] text-slate-500">Bill {formatCurrency(b.billed)} · Diya {formatCurrency(b.paid)}</span>
                <span className={`block text-xs font-bold ${b.balance > 0 ? 'text-rose-700' : b.balance < 0 ? 'text-emerald-700' : 'text-slate-600'}`}>{due(b.balance)}</span>
              </button>);
          })}</div>
          <p className="rounded-xl bg-slate-900 px-4 py-3 text-sm font-bold text-white" data-testid="sc-ledger-combined">Poora contractor ledger (sab deal + Common): {due(data.combined.closing_balance)}</p>
          {shown && <Book book={shown} />}
          <p className="text-[11px] text-slate-500">{data.basis}</p>
        </div>)}
    </ReportModal>
  );
};
