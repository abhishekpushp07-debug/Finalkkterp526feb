// T4: entries that changed / were cancelled / left Audit after going to Tally. The CA picks: ulta + naya voucher, or fixed in Tally by hand.
import React, { useState } from 'react';
import { Loader2, RotateCcw, Undo2, Wrench } from 'lucide-react';
import { toast } from 'sonner';
import { fmt } from '../universal/bookFormat';
import { SERIF } from '../universal/BookBlocks';
import { problem } from './caApi';

const CARD = 'rounded-3xl border border-red-200 bg-white p-4 sm:p-6';
const BTN = 'inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-[11px] font-bold transition-colors disabled:opacity-50';

const Lines = ({ title, side }) => (
  <div className="min-w-0 flex-1 rounded-xl bg-slate-50 px-3 py-2">
    <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">{title}</p>
    {side ? (
      <>
        <p className="text-xs font-semibold text-slate-900">{fmt(side.date, 'date')} · {fmt(side.amount, 'rupee')}</p>
        <ul className="mt-1 space-y-0.5 text-[11px] text-slate-600">
          {side.entries.map(([name, value], index) => <li key={index} className="flex justify-between gap-3"><span className="truncate">{name}</span><span className="tabular-nums">{value > 0 ? 'Dr' : 'Cr'} {fmt(Math.abs(value), 'rupee')}</span></li>)}
        </ul>
      </>
    ) : <p className="text-xs font-semibold text-red-800">Ab koi voucher nahi</p>}
  </div>
);

const Item = ({ item, canAct, busy, onPick }) => (
  <li className="py-3" data-testid={`tally-fix-${item.voucher_id}`}>
    <div className="flex flex-wrap items-center justify-between gap-2">
      <p className="text-sm font-bold text-slate-900">{item.section} · {item.number || '—'} · {item.party || '—'}</p>
      <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${item.why === 'queued' ? 'bg-teal-100 text-teal-900' : 'bg-red-100 text-red-900'}`} data-testid={`tally-fix-why-${item.voucher_id}`}>{item.why_text}</span>
    </div>
    <p className="text-[11px] text-slate-500">{item.batch_no ? `Batch No. ${item.batch_no} me gayi thi` : 'Day Book me pehle se thi'}{item.reason ? ` · ${item.reason}` : ''}</p>
    <div className="mt-2 flex flex-col gap-2 sm:flex-row">
      <Lines title="Tally me gaya tha" side={item.sent} />
      <Lines title="SitePe me ab" side={item.now} />
    </div>
    {canAct && (
      <div className="mt-2 flex flex-wrap gap-2">
        {item.why === 'queued' ? (
          <button type="button" disabled={!!busy || item.in_open_batch} onClick={() => onPick(item, 'undo')} data-testid={`tally-fix-undo-${item.voucher_id}`} className={`${BTN} border border-slate-300 bg-white text-slate-800 hover:bg-slate-50`}>
            {busy === item.voucher_id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Undo2 className="h-3.5 w-3.5" />}Wapas lo
          </button>
        ) : (
          <>
            <button type="button" disabled={!!busy} onClick={() => onPick(item, 'reverse')} data-testid={`tally-fix-reverse-${item.voucher_id}`} className={`${BTN} bg-[#101B3F] text-white hover:bg-[#1c2a5c]`}>
              {busy === item.voucher_id ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RotateCcw className="h-3.5 w-3.5" />}{item.now ? 'Ulta + naya voucher banao' : 'Ulta voucher banao'}
            </button>
            <button type="button" disabled={!!busy} onClick={() => onPick(item, 'manual')} data-testid={`tally-fix-manual-${item.voucher_id}`} className={`${BTN} border border-slate-300 bg-white text-slate-800 hover:bg-slate-50`}>
              <Wrench className="h-3.5 w-3.5" />Maine Tally me khud theek kar diya
            </button>
          </>
        )}
      </div>
    )}
  </li>
);

export const TallyCorrections = ({ register, source, query, canAct, onDone }) => {
  const [busy, setBusy] = useState('');
  if (!register.corrections.length) return null;
  const onPick = async (item, action) => {
    setBusy(item.voucher_id);
    try { toast.success((await source.tallyCorrection({ ...query, voucher_id: item.voucher_id, action })).message); onDone(); }
    catch (e) { toast.error(await problem(e, 'Sudhaar save nahi hua')); } finally { setBusy(''); }
  };
  return (
    <div className={CARD} data-testid="tally-corrections">
      <h3 className="text-lg font-bold text-slate-900" style={SERIF}>Tally sudhaar list</h3>
      <p className="mt-1 text-xs text-slate-600">Ye entries Tally me jaane ke baad badli, cancel hui ya In Audit se hatayi gayi. Tally ka voucher yahan se kabhi badla ya mitaya nahi jaata: ulta voucher nayi GUID ke saath agle batch me jaata hai.</p>
      <ul className="mt-2 divide-y divide-slate-100">{register.corrections.map(item => <Item key={item.voucher_id} item={item} canAct={canAct} busy={busy} onPick={onPick} />)}</ul>
    </div>
  );
};
