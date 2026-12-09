// T2: every SitePe ledger matched to the CA's Tally: found in the uploaded Tally list (exact spelling), ticked "Tally me hai",
// or "Naya ledger banao" with its group. The file waits until each one is decided; only new ledgers go in the masters file.
import React, { useMemo, useRef, useState } from 'react';
import { Loader2, Search, Upload } from 'lucide-react';
import { fmt } from '../universal/bookFormat';
import { SERIF } from '../universal/BookBlocks';

const STEP = 60;
const TH = 'px-3 py-2 text-left text-[11px] font-bold uppercase tracking-wider text-white';
const OPEN = ['undecided', 'not_found'];
const BADGE = {
  in_tally: ['Tally me hai', 'border-emerald-300 bg-emerald-50 text-emerald-800'], new: ['Naya banega', 'border-sky-300 bg-sky-50 text-sky-800'],
  undecided: ['Faisla baaki', 'border-amber-300 bg-amber-50 text-amber-900'], not_found: ['Tally list me nahi mila', 'border-red-300 bg-red-50 text-red-800'],
};

const ListBox = ({ list, canEdit, onUpload, busy }) => {
  const pick = useRef(null);
  return (
    <div className={`mt-3 flex flex-wrap items-center gap-3 rounded-2xl border px-4 py-3 text-xs ${list ? 'border-emerald-200 bg-emerald-50/60 text-emerald-900' : 'border-amber-300 bg-amber-50 text-amber-900'}`} data-testid="tally-list-box">
      <p className="min-w-0 flex-1" data-testid="tally-list-status">{list
        ? <>Tally list: <b>{list.file_name || 'file'}</b> · {list.ledgers.length} ledger · {list.voucher_types.length} voucher type · {fmt(list.uploaded_at?.slice(0, 10), 'date')}{list.by ? ` · ${list.by}` : ''}</>
        : <>Tally ki ledger list upload kijiye (Tally: Alt+E Export › Masters › XML). Na ho to har ledger ke aage &quot;Tally me hai&quot; chun kar naam bilkul Tally jaisa likhiye.</>}</p>
      {canEdit && <>
        <input ref={pick} type="file" accept=".xml,text/xml,application/xml" className="hidden" onChange={e => { const f = e.target.files?.[0]; e.target.value = ''; if (f) onUpload(f); }} data-testid="tally-list-file" />
        <button type="button" disabled={busy} onClick={() => pick.current?.click()} data-testid="tally-list-upload"
          className="inline-flex items-center gap-1.5 rounded-full border border-slate-400 bg-white px-3 py-1.5 font-bold text-slate-800 transition-colors hover:bg-slate-50 disabled:opacity-50">
          {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}{list ? 'Nayi list upload' : 'Tally list upload'}
        </button></>}
    </div>
  );
};

const Row = ({ l, now, index, groups, canEdit, onName }) => {
  const [label, tone] = BADGE[l.state] || BADGE.undecided;
  return (
    <tr className={index % 2 ? 'bg-[#F3F6FA]' : 'bg-white'} data-testid={`tally-ledger-${index}`}>
      <td className="border-t border-slate-200 px-3 py-1.5 text-slate-700">{l.source}</td>
      <td className="border-t border-slate-200 px-3 py-1.5">
        {canEdit ? <input value={now.name} maxLength={90} list="tally-ledger-names" onChange={e => onName(l, { name: e.target.value })} data-testid={`tally-ledger-name-${index}`}
          className="h-8 w-full min-w-[200px] rounded-md border border-slate-300 bg-white px-2 text-sm font-semibold text-slate-900 outline-none transition-colors focus:border-teal-600" />
          : <span className="font-semibold text-slate-900">{l.name}</span>}
      </td>
      <td className="border-t border-slate-200 px-3 py-1.5">
        {canEdit && l.state !== 'in_tally' ? <select value={now.decision} onChange={e => onName(l, { decision: e.target.value })} data-testid={`tally-ledger-decision-${index}`}
          className="h-8 rounded-md border border-slate-300 bg-white px-2 text-sm text-slate-800">
          <option value="">— chuniye —</option><option value="tally">Tally me hai (yahi naam)</option><option value="new">Naya ledger banao</option></select>
          : <span className={`inline-block rounded-full border px-2 py-0.5 text-[11px] font-bold ${tone}`} data-testid={`tally-ledger-state-${index}`}>{label}</span>}
      </td>
      <td className="border-t border-slate-200 px-3 py-1.5">
        {canEdit && now.decision === 'new' && l.state !== 'in_tally' ? <select value={now.group} onChange={e => onName(l, { group: e.target.value })} data-testid={`tally-ledger-group-${index}`}
          className="h-8 rounded-md border border-slate-300 bg-white px-2 text-sm text-slate-800">{groups.map(g => <option key={g} value={g}>{g}</option>)}</select>
          : <span className="text-slate-700">{l.state === 'new' ? l.group : '—'}</span>}
      </td>
      <td className="border-t border-slate-200 px-3 py-1.5">{canEdit && l.state !== 'in_tally' && <span className={`inline-block rounded-full border px-2 py-0.5 text-[11px] font-bold ${tone}`}>{label}</span>}</td>
      <td className="border-t border-slate-200 px-3 py-1.5 text-right tabular-nums text-slate-700">{l.uses}</td>
    </tr>
  );
};

export const TallyLedgers = ({ data, names, canEdit, onName, onUpload, busy }) => {
  const [find, setFind] = useState('');
  const [onlyOpen, setOnlyOpen] = useState(false);
  const [shown, setShown] = useState(STEP);
  const open = data.ledgers.filter(l => OPEN.includes(l.state)).length;
  const rows = useMemo(() => {
    const q = find.trim().toLowerCase();
    return data.ledgers.filter(l => (!onlyOpen || OPEN.includes(l.state)) && (!q || `${l.source} ${l.name} ${l.group}`.toLowerCase().includes(q)));
  }, [data, find, onlyOpen]);
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-4 sm:p-6" data-testid="tally-ledgers">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0">
          <h3 className="text-lg font-bold text-slate-900" style={SERIF}>Ledger milaan (Tally ke naam)</h3>
          <p className="mt-1 max-w-2xl text-xs text-slate-600" data-testid="tally-ledger-summary">
            {data.ledgers.length - open} tay · <b className={open ? 'text-amber-800' : 'text-emerald-800'}>{open} faisla baaki</b>. Masters file me sirf &quot;Naya banega&quot; wale ledger jaate hain.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" aria-pressed={onlyOpen} onClick={() => { setOnlyOpen(v => !v); setShown(STEP); }} data-testid="tally-ledger-only-open"
            className={`rounded-full border px-3 py-1.5 text-xs font-bold transition-colors ${onlyOpen ? 'border-amber-600 bg-amber-600 text-white' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'}`}>Sirf baaki</button>
          <label className="relative block w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input value={find} onChange={e => { setFind(e.target.value); setShown(STEP); }} placeholder="Search a ledger" data-testid="tally-ledger-search"
              className="h-9 w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-sm outline-none transition-colors focus:border-teal-600" />
          </label>
        </div>
      </div>
      <ListBox list={data.tally_list} canEdit={canEdit} onUpload={onUpload} busy={busy} />
      {canEdit && data.tally_list && <datalist id="tally-ledger-names">{data.tally_list.ledgers.map(n => <option key={n} value={n} />)}</datalist>}
      <div className="mt-3 overflow-x-auto rounded-xl border border-[#5CC6D6]">
        <table className="w-full min-w-[860px] text-sm">
          <thead><tr className="bg-[#0E6B6B]"><th className={TH}>In SitePe</th><th className={TH}>Ledger name in Tally</th><th className={TH}>Faisla</th><th className={TH}>Naye ka group</th><th className={TH}>Haalat</th><th className={`${TH} text-right`}>Vouchers</th></tr></thead>
          <tbody>
            {rows.slice(0, shown).map((l, index) => <Row key={l.key} l={l} now={names[l.key] || { name: l.name, group: l.group, decision: l.decision || '' }} index={index} groups={data.groups} canEdit={canEdit} onName={onName} />)}
            {!rows.length && <tr><td colSpan={6} className="px-4 py-6 text-center text-slate-500">No ledger matches.</td></tr>}
          </tbody>
        </table>
      </div>
      {rows.length > shown && <button type="button" onClick={() => setShown(n => n + STEP * 3)} data-testid="tally-ledger-more"
        className="mt-3 rounded-full border border-slate-300 bg-white px-4 py-1.5 text-xs font-bold text-slate-800 transition-colors hover:bg-slate-50">Show more ledgers ({rows.length - shown} left)</button>}
    </div>
  );
};
