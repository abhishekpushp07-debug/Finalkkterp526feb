// Pocket 10: every old Tally batch (not only the last 10), a page at a time, with search by number or name; each opens its entries.
import React, { useEffect, useState } from 'react';
import { ChevronDown, Loader2, Search } from 'lucide-react';
import { fmt } from '../universal/bookFormat';
import { problem } from './caApi';
import { TallyBatchEntries } from './TallyBatchEntries';

const STATES = { open: ['Khula', 'bg-amber-100 text-amber-900'], imported: ['Tally me gaya', 'bg-emerald-100 text-emerald-900'], cancelled: ['Radd', 'bg-slate-200 text-slate-700'] };
const PILL = 'inline-flex items-center gap-1 rounded-full border border-slate-300 px-2 py-0.5 text-[10px] font-bold text-slate-700 transition-colors hover:bg-slate-50 disabled:opacity-40';

const BatchRow = ({ b, source, canAct, shown, setShown }) => (
  <li className="flex flex-wrap items-center justify-between gap-2 px-3 py-2" data-testid={`tally-batch-${b.number}`}>
    <span className="font-bold text-slate-900">Batch No. {b.number}</span>
    <span className="text-slate-600">{fmt(b.date_from, 'date')} – {fmt(b.date_to, 'date')} · {b.vouchers} voucher · {b.by}</span>
    <span className="flex items-center gap-2">
      <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${(STATES[b.state] || STATES.open)[1]}`}>{(STATES[b.state] || STATES.open)[0]}</span>
      {source.tallyBatchEntries && (
        <button type="button" onClick={() => setShown(s => (s === b.id ? '' : b.id))} aria-expanded={shown === b.id} data-testid={`tally-batch-${b.number}-entries-toggle`} className={PILL}>
          Entries dekho<ChevronDown className={`h-3 w-3 transition-transform ${shown === b.id ? 'rotate-180' : ''}`} />
        </button>
      )}
    </span>
    {shown === b.id && <TallyBatchEntries batch={b} source={source} canExport={canAct} />}
  </li>
);

const Pager = ({ page, setPage }) => (page.pages > 1 ? (
  <div className="mt-2 flex items-center justify-end gap-2 text-[11px] text-slate-600" data-testid="tally-history-pager">
    <button type="button" disabled={page.page <= 1} onClick={() => setPage(page.page - 1)} data-testid="tally-history-prev" className={PILL}>Naye</button>
    <span data-testid="tally-history-page">Page {page.page} / {page.pages} · {page.total} batch</span>
    <button type="button" disabled={page.page >= page.pages} onClick={() => setPage(page.page + 1)} data-testid="tally-history-next" className={PILL}>Purane</button>
  </div>
) : null);

export const TallyHistory = ({ first, source, canAct, turn }) => {
  const [want, setWant] = useState({ page: 1, q: '' });
  const [typed, setTyped] = useState('');
  const [page, setPage] = useState(null);
  const [failed, setFailed] = useState('');
  const [shown, setShown] = useState('');
  useEffect(() => {
    if (!source.tallyBatchHistory) return;
    setFailed('');
    source.tallyBatchHistory(want).then(setPage).catch(async e => setFailed(await problem(e, 'Purane batch nahi khule')));
  }, [source, want, turn]);
  const rows = page ? page.rows : first;
  if (!rows.length && !want.q && !failed) return null;
  return (
    <div className="mt-4" data-testid="tally-history">
      {source.tallyBatchHistory && (
        <form className="mb-2 flex items-center gap-2" onSubmit={e => { e.preventDefault(); setWant({ page: 1, q: typed.trim() }); }} data-testid="tally-history-search-form">
          <Search className="h-3.5 w-3.5 text-slate-400" />
          <input value={typed} maxLength={40} onChange={e => setTyped(e.target.value)} placeholder="Batch number ya naam" data-testid="tally-history-search"
            className="h-8 w-48 rounded-lg border border-slate-300 px-2 text-xs focus:border-teal-600 focus:outline-none" />
          <button type="submit" data-testid="tally-history-search-go" className={PILL}>Dhoondo</button>
          {!page && !failed && <Loader2 className="h-3.5 w-3.5 animate-spin text-slate-400" />}
        </form>
      )}
      {failed && (
        <p className="mb-2 flex flex-wrap items-center gap-2 text-xs font-semibold text-red-800" role="alert" data-testid="tally-history-failed">{failed}
          <button type="button" onClick={() => setWant(w => ({ ...w }))} data-testid="tally-history-retry" className={PILL}>Dobara try kijiye</button>
        </p>
      )}
      {rows.length ? (
        <ul className="divide-y divide-slate-100 rounded-2xl border border-slate-200 text-xs" data-testid="tally-batches">
          {rows.map(b => <BatchRow key={b.id} b={b} source={source} canAct={canAct} shown={shown} setShown={setShown} />)}
        </ul>
      ) : <p className="text-xs text-slate-500" data-testid="tally-history-none">Is khoj se koi batch nahi mila</p>}
      {page && <Pager page={page} setPage={p => setWant(w => ({ ...w, page: p }))} />}
    </div>
  );
};
