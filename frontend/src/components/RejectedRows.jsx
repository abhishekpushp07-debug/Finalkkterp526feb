import React, { useEffect, useState } from 'react';
import { Loader2, XCircle } from 'lucide-react';
import { Button } from './ui/button';
import { formatCurrency, formatDate, rejectedAPI } from '../services/api';

// Pages whose list has no Rejected filter of their own open this panel in the list's place (?rejected=<module> from Checking).
export const REJECTED_PANEL_ROUTES = {
  fd_master: '/fd', fd_cash_movements: '/fd', bg_master: '/bg', bg_charges: '/bg',
  loan_disbursements_v2: '/loans', loan_payments_v2: '/loans', loan_rate_events: '/loans', p2_deals: '/p2', p2_receipts: '/p2',
};

/** ?rejected=<module> once (only this page's own modules), then the address is cleaned so a reload starts from the usual list. */
export const rejectedPickFromUrl = allowed => {
  const pick = new URLSearchParams(window.location.search).get('rejected') || '';
  if (pick) setTimeout(() => window.history.replaceState(window.history.state, '', window.location.pathname), 0);
  return allowed.includes(pick) ? pick : '';
};

const kindText = k => k.replace(/_/g, ' ').toLowerCase().replace(/^\w/, c => c.toUpperCase());
const amountText = r => (r.amount_kind === 'rate' ? `${r.amount}%` : formatCurrency(r.amount));

const RejectedRow = ({ r, onOpen }) => (
  <li data-testid={`rejected-row-${r.id}`} className="flex flex-wrap items-start justify-between gap-2 px-4 py-3">
    <div className="min-w-0 flex-1">
      <p className="break-words text-sm font-bold text-slate-800">{r.no || '—'}{r.kind && <span className="ml-2 text-xs font-semibold text-slate-500">{kindText(r.kind)}</span>}</p>
      <p className="text-xs text-slate-500">{formatDate(r.date)}{r.site ? ` · ${r.site}` : ''}</p>
      {r.reason && <p className="mt-1 break-words text-xs text-rose-700" data-testid={`rejected-row-reason-${r.id}`}>Wajah: {r.reason}</p>}
    </div>
    <div className="flex items-center gap-1">
      <span className="text-sm font-black text-slate-800" data-testid={`rejected-row-amount-${r.id}`}>{amountText(r)}</span>
      {onOpen && r.parent_id && <Button type="button" size="sm" variant="outline" className="min-h-[40px]" onClick={() => onOpen(r)} data-testid={`rejected-row-open-${r.id}`}>Kholo</Button>}
    </div>
  </li>
);

/** The entries behind one Rejected pill: last 30 days (IST), own sites, newest first; the same count as the pill. */
export const RejectedRows = ({ module, onClose, onOpen }) => {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    let live = true;
    setData(null); setError('');
    rejectedAPI.rows(module).then(r => live && setData(r.data)).catch(e => live && setError(e.response?.data?.detail || 'Rejected entries load nahi huin'));
    return () => { live = false; };
  }, [module]);
  return (
    <div data-testid={`rejected-rows-${module}`} className="mb-16 overflow-hidden rounded-2xl border border-rose-200 bg-white">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-rose-100 bg-rose-50/60 px-4 py-3">
        <div className="min-w-0">
          <p className="flex items-center gap-1.5 text-sm font-black text-rose-800" data-testid="rejected-rows-title"><XCircle className="h-4 w-4" />Sirf Rejected · {data?.label || '…'}</p>
          <p className="text-xs text-slate-500" data-testid="rejected-rows-range">{data ? `${formatDate(data.from)} – ${formatDate(data.to)} · ${data.count} entries · kisi total mein nahi gine` : 'Load ho raha hai…'}</p>
          <p className="text-[11px] text-slate-400" data-testid="rejected-rows-note">Upar ke filter is list par nahi lagte: apni sab sites, pichhle 30 din</p>
        </div>
        <Button type="button" variant="outline" size="sm" className="min-h-[40px]" onClick={onClose} data-testid="rejected-rows-show-all">Sab dikhao</Button>
      </div>
      {error ? <p className="px-4 py-6 text-sm text-rose-700" data-testid="rejected-rows-error">{error}</p>
        : !data ? <div className="flex justify-center py-8"><Loader2 className="h-6 w-6 animate-spin text-rose-400" /></div>
          : !data.rows.length ? <p className="px-4 py-6 text-sm text-slate-500" data-testid="rejected-rows-empty">Pichhle 30 din mein koi Rejected entry nahi</p>
            : <ul className="divide-y divide-slate-100">{data.rows.map(r => <RejectedRow key={r.id} r={r} onOpen={onOpen} />)}</ul>}
      {data && data.count > data.rows.length && <p className="px-4 py-2 text-xs text-slate-500" data-testid="rejected-rows-more">Pehli {data.rows.length} dikh rahi hain (kul {data.count})</p>}
    </div>
  );
};
