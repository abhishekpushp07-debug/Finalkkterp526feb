// H2: every voucher of one old batch — date, section, number, party, amount, voucher ID and where it stands today — with an Excel copy.
import React, { useEffect, useState } from 'react';
import { Download, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { fmt } from '../universal/bookFormat';
import { problem } from './caApi';

const TONE = t => (t.includes('Sudhaar') ? 'text-rose-800' : t.startsWith('Tally me hai') ? 'text-emerald-800' : t.startsWith('File') ? 'text-amber-800' : 'text-slate-600');

const Sent = ({ r, i }) => (r.legacy ? (
  <td colSpan={5} className="px-2 py-1.5 italic text-slate-500" data-testid={`tally-batch-entry-${i}-legacy`}>Purana batch — bheja tab ki details save nahi thi</td>
) : (
  <>
    <td className="whitespace-nowrap px-2 py-1.5 tabular-nums">{fmt(r.date, 'date')}</td>
    <td className="px-2 py-1.5">{r.section}</td>
    <td className="px-2 py-1.5">{r.number || '—'}</td>
    <td className="px-2 py-1.5">{r.party || '—'}</td>
    <td className="whitespace-nowrap px-2 py-1.5 text-right tabular-nums">{fmt(r.amount, 'rupee')}</td>
  </>
));

const Row = ({ r, i }) => (
  <tr className="border-t border-slate-100 align-top" data-testid={`tally-batch-entry-${i}`}>
    <Sent r={r} i={i} />
    <td className="break-all px-2 py-1.5 font-mono text-[10px] text-slate-500">{r.voucher_id}</td>
    <td className={`px-2 py-1.5 font-semibold ${TONE(r.today)}`} data-testid={`tally-batch-entry-${i}-today`}>{r.today}</td>
  </tr>
);

export const TallyBatchEntries = ({ batch, source, canExport }) => {
  const [page, setPage] = useState(null);
  const [failed, setFailed] = useState('');
  const [turn, setTurn] = useState(0);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    setPage(null); setFailed('');
    source.tallyBatchEntries(batch.id).then(setPage).catch(async e => setFailed(await problem(e, 'Batch ki entries nahi khuli')));
  }, [batch.id, source, turn]);
  const excel = async () => {
    setBusy(true);
    try { await source.tallyBatchEntriesFile(batch); } catch (e) { toast.error(await problem(e, 'Excel nahi bani, dobara kijiye')); } finally { setBusy(false); }
  };
  if (failed) return (
    <div className="flex flex-wrap items-center gap-2 px-3 py-3 text-xs" role="alert" data-testid={`tally-batch-${batch.number}-entries-failed`}>
      <span className="font-semibold text-red-800">{failed}</span>
      <button type="button" onClick={() => setTurn(n => n + 1)} data-testid={`tally-batch-${batch.number}-entries-retry`}
        className="rounded-full border border-slate-300 bg-white px-3 py-1 font-bold text-slate-800 transition-colors hover:bg-slate-50">Dobara try kijiye</button>
    </div>
  );
  if (!page) return <p className="px-3 py-3 text-xs text-slate-500" data-testid={`tally-batch-${batch.number}-entries-loading`}><Loader2 className="mr-1 inline h-3.5 w-3.5 animate-spin" />Entries khul rahi hain…</p>;
  return (
    <div className="w-full px-1 pb-3" data-testid={`tally-batch-${batch.number}-entries`}>
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs text-slate-600" data-testid={`tally-batch-${batch.number}-entries-count`}>{page.rows.length} voucher</span>
        {canExport && page.rows.length > 0 && (
          <button type="button" disabled={busy} onClick={excel} data-testid={`tally-batch-${batch.number}-entries-excel`}
            className="inline-flex items-center gap-1.5 rounded-full border border-slate-300 bg-white px-3 py-1 text-xs font-bold text-slate-800 transition-colors hover:bg-slate-50 disabled:opacity-50">
            {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}Excel download
          </button>
        )}
      </div>
      <div className="max-h-96 overflow-auto rounded-xl border border-slate-200">
        <table className="w-full min-w-[720px] text-left text-[11px]">
          <thead className="sticky top-0 bg-slate-50 text-[10px] uppercase tracking-wide text-slate-500">
            <tr className="text-[9px] text-slate-400">
              <th colSpan={5} className="border-b border-slate-200 px-2 pt-1.5" data-testid={`tally-batch-${batch.number}-sent-head`}>Bheja gaya tab (is batch me)</th>
              <th className="px-2 pt-1.5" /><th className="border-b border-slate-200 px-2 pt-1.5" data-testid={`tally-batch-${batch.number}-today-head`}>Aaj ke data se</th>
            </tr>
            <tr>{['Tareekh', 'Section', 'Number', 'Party', 'Rakam', 'Voucher ID', 'Aaj ki haalat'].map(h => <th key={h} className={`px-2 py-1.5 ${h === 'Rakam' ? 'text-right' : ''}`}>{h}</th>)}</tr>
          </thead>
          <tbody>{page.rows.map((r, i) => <Row key={r.voucher_id} r={r} i={i} />)}</tbody>
        </table>
      </div>
    </div>
  );
};
