// T5: the CA's Tally Day Book (XML) checked against every entry about to go: a look-alike stays out of the file until the CA says.
import React, { useRef, useState } from 'react';
import { CheckCircle2, Loader2, Send, Undo2, Upload } from 'lucide-react';
import { toast } from 'sonner';
import { fmt } from '../universal/bookFormat';
import { SERIF } from '../universal/BookBlocks';
import { problem } from './caApi';

const CARD = 'rounded-3xl border border-slate-200 bg-white p-4 sm:p-6';
const BTN = 'inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-[11px] font-bold transition-colors disabled:opacity-50';

const Upload1 = ({ daybook, canAct, busy, onUpload }) => {
  const input = useRef(null);
  return (
    <div className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3" data-testid="tally-daybook-status">
      <p className="text-xs text-slate-700">{daybook
        ? <>Day Book: <b>{daybook.file_name}</b> · {fmt(daybook.count, 'count')} voucher · {fmt(daybook.date_from, 'date')} – {fmt(daybook.date_to, 'date')} · {daybook.uploaded_by_name}</>
        : 'Tally me Day Book kholiye (pura period), Alt+E (Export) › XML. Ye file yahan dene se double entry ki doosri jaanch hoti hai.'}</p>
      {canAct && (
        <>
          <input ref={input} type="file" accept=".xml,text/xml" className="hidden" data-testid="tally-daybook-file"
            onChange={e => { const file = e.target.files?.[0]; e.target.value = ''; if (file) onUpload(file); }} />
          <button type="button" disabled={busy} onClick={() => input.current?.click()} data-testid="tally-daybook-upload" className={`${BTN} border border-slate-300 bg-white text-slate-800 hover:bg-slate-100`}>
            {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}{daybook ? 'Nayi Day Book upload' : 'Day Book upload'}
          </button>
        </>
      )}
    </div>
  );
};

const Match = ({ item, canAct, busy, onPick }) => (
  <li className="flex flex-wrap items-center justify-between gap-3 py-2.5" data-testid={`tally-dup-${item.entry_key}`}>
    <div className="min-w-0 text-xs">
      <p className="font-bold text-slate-900">{fmt(item.date, 'date')} · {item.number || '—'} · {item.party || '—'} · {fmt(item.amount, 'rupee')}</p>
      <p className="text-slate-600">Tally me: {item.tally.type} {item.tally.number || ''} {item.tally.party ? `· ${item.tally.party}` : ''} ({item.matched_on} mili)</p>
    </div>
    {item.send_anyway ? (
      <div className="flex items-center gap-2">
        <span className="rounded-full bg-teal-100 px-2 py-0.5 text-[10px] font-bold text-teal-900" data-testid={`tally-dup-sending-${item.entry_key}`}>Bhejne ko chuna</span>
        {canAct && <button type="button" disabled={!!busy} onClick={() => onPick(item, 'undo')} data-testid={`tally-dup-undo-${item.entry_key}`} className={`${BTN} border border-slate-300 bg-white text-slate-800`}><Undo2 className="h-3.5 w-3.5" />Wapas lo</button>}
      </div>
    ) : canAct && (
      <div className="flex flex-wrap gap-2">
        <button type="button" disabled={!!busy} onClick={() => onPick(item, 'send')} data-testid={`tally-dup-send-${item.entry_key}`} className={`${BTN} bg-[#101B3F] text-white hover:bg-[#1c2a5c]`}>
          {busy === item.entry_key ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Send className="h-3.5 w-3.5" />}Ye alag hai, bhejo
        </button>
        <button type="button" disabled={!!busy} onClick={() => onPick(item, 'in_tally')} data-testid={`tally-dup-in-tally-${item.entry_key}`} className={`${BTN} border border-emerald-300 bg-emerald-50 text-emerald-900 hover:bg-emerald-100`}>
          <CheckCircle2 className="h-3.5 w-3.5" />Haan, Tally me pehle se hai
        </button>
      </div>
    )}
  </li>
);

export const TallyDaybook = ({ register, source, query, canAct, onDone }) => {
  const [busy, setBusy] = useState('');
  const run = async (key, work, fallback) => {
    setBusy(key);
    try { await work(); onDone(); } catch (e) { toast.error(await problem(e, fallback)); } finally { setBusy(''); }
  };
  const onUpload = file => run('upload', async () => { const r = await source.uploadTallyDaybook(file); toast.success(`Day Book mili: ${r.count} voucher`); }, 'Day Book upload nahi hui');
  const onPick = (item, action) => run(item.entry_key, async () => { toast.success((await source.tallyDaybookMatch({ ...query, entry_key: item.entry_key, action })).message); }, 'Ye faisla save nahi hua');
  const waiting = register.maybe.filter(m => !m.send_anyway).length;
  return (
    <div className={CARD} data-testid="tally-daybook">
      <h3 className="text-lg font-bold text-slate-900" style={SERIF}>Day Book milaan</h3>
      <p className="mt-1 text-xs text-slate-600">Tareekh, rakam aur party se milti-julti entry <b>"Shayad CA pehle hi daal chuka"</b> me aati hai aur file se bahar rehti hai.</p>
      <Upload1 daybook={register.daybook} canAct={canAct && !!source.uploadTallyDaybook} busy={busy === 'upload'} onUpload={onUpload} />
      {register.maybe.length > 0 && (
        <div className="mt-4" data-testid="tally-maybe">
          <p className="text-sm font-bold text-amber-900" data-testid="tally-maybe-count">Shayad CA pehle hi daal chuka: {waiting} entry file se bahar</p>
          <ul className="mt-1 divide-y divide-slate-100">{register.maybe.map(item => <Match key={item.entry_key} item={item} canAct={canAct} busy={busy} onPick={onPick} />)}</ul>
        </div>
      )}
    </div>
  );
};
