// Tally: what will go into the file, the ledger names it uses, what is not sent and why, then one button for the file.
import React, { useEffect, useMemo, useState } from 'react';
import { AlertTriangle, CheckCircle2, Download, Loader2, Save, Search } from 'lucide-react';
import { toast } from 'sonner';
import { fmt } from '../universal/bookFormat';
import { SERIF } from '../universal/BookBlocks';
import { problem } from './caApi';

const STEP = 60;
const TH = 'px-3 py-2 text-left text-[11px] font-bold uppercase tracking-wider text-white';
const CARD = 'rounded-3xl border border-slate-200 bg-white p-4 sm:p-6';
const STEPS = [
  'Take a backup of the Tally company, or open a copy of it.',
  'TallyPrime: Alt+O (Import) › Masters › choose 1_Tally_Masters.xml. A ledger that already exists with the same name is kept as it is.',
  'TallyPrime: Alt+O (Import) › Transactions › choose 2_Tally_Vouchers.xml. (Tally ERP 9: Gateway of Tally › Import of Data.)',
  'Open the Day Book in Tally for the period and tick it against the CA Master Book.',
];

const Seal = ({ label, value, sub, tone = 'slate', testId }) => {
  const tones = { slate: 'border-slate-200 bg-white', good: 'border-emerald-200 bg-emerald-50', warn: 'border-amber-300 bg-amber-50', bad: 'border-red-300 bg-red-50' };
  return (
    <div className={`rounded-2xl border px-4 py-3 ${tones[tone]}`} data-testid={testId}>
      <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-slate-500">{label}</p>
      <p className="mt-1 text-xl font-extrabold tabular-nums text-slate-900" data-testid={`${testId}-value`}>{value}</p>
      {sub && <p className="mt-0.5 text-[11px] text-slate-600">{sub}</p>}
    </div>
  );
};

const Ledgers = ({ data, names, canEdit, onName }) => {
  const [find, setFind] = useState('');
  const [shown, setShown] = useState(STEP);
  const rows = useMemo(() => {
    const q = find.trim().toLowerCase();
    return q ? data.ledgers.filter(l => `${l.source} ${l.name} ${l.group}`.toLowerCase().includes(q)) : data.ledgers;
  }, [data, find]);
  return (
    <div className={CARD} data-testid="tally-ledgers">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0">
          <h3 className="text-lg font-bold text-slate-900" style={SERIF}>Ledger names in Tally</h3>
          <p className="mt-1 max-w-2xl text-xs text-slate-600">
            If Tally already has this ledger under another name, {canEdit ? 'type that exact name here' : 'ask the Owner to write that exact name here'}, so Tally does not make a second ledger.
          </p>
        </div>
        <label className="relative block w-full sm:w-64">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input value={find} onChange={e => { setFind(e.target.value); setShown(STEP); }} placeholder="Search a ledger" data-testid="tally-ledger-search"
            className="h-9 w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-sm outline-none transition-colors focus:border-teal-600" />
        </label>
      </div>
      <div className="mt-3 overflow-x-auto rounded-xl border border-[#5CC6D6]">
        <table className="w-full min-w-[720px] text-sm">
          <thead><tr className="bg-[#0E6B6B]"><th className={TH}>In SitePe</th><th className={TH}>Ledger name in Tally</th><th className={TH}>Under group</th><th className={`${TH} text-right`}>Vouchers</th></tr></thead>
          <tbody>
            {rows.slice(0, shown).map((l, index) => {
              const now = names[l.key] || l;
              return (
                <tr key={l.key} className={index % 2 ? 'bg-[#F3F6FA]' : 'bg-white'} data-testid={`tally-ledger-${index}`}>
                  <td className="border-t border-slate-200 px-3 py-1.5 text-slate-700">{l.source}</td>
                  <td className="border-t border-slate-200 px-3 py-1.5">
                    {canEdit ? <input value={now.name} maxLength={90} onChange={e => onName(l, { name: e.target.value })} data-testid={`tally-ledger-name-${index}`}
                      className="h-8 w-full min-w-[200px] rounded-md border border-slate-300 bg-white px-2 text-sm font-semibold text-slate-900 outline-none transition-colors focus:border-teal-600" />
                      : <span className="font-semibold text-slate-900">{l.name}</span>}
                  </td>
                  <td className="border-t border-slate-200 px-3 py-1.5">
                    {canEdit ? <select value={now.group} onChange={e => onName(l, { group: e.target.value })} data-testid={`tally-ledger-group-${index}`}
                      className="h-8 rounded-md border border-slate-300 bg-white px-2 text-sm text-slate-800">{data.groups.map(g => <option key={g} value={g}>{g}</option>)}</select>
                      : <span className="text-slate-700">{l.group}</span>}
                  </td>
                  <td className="border-t border-slate-200 px-3 py-1.5 text-right tabular-nums text-slate-700">{l.uses}</td>
                </tr>
              );
            })}
            {!rows.length && <tr><td colSpan={4} className="px-4 py-6 text-center text-slate-500">No ledger matches.</td></tr>}
          </tbody>
        </table>
      </div>
      {rows.length > shown && <button type="button" onClick={() => setShown(n => n + STEP * 3)} data-testid="tally-ledger-more"
        className="mt-3 rounded-full border border-slate-300 bg-white px-4 py-1.5 text-xs font-bold text-slate-800 transition-colors hover:bg-slate-50">Show more ledgers ({rows.length - shown} left)</button>}
    </div>
  );
};

const Skipped = ({ data }) => {
  const [shown, setShown] = useState(STEP);
  if (!data.counts.skipped) return null;
  return (
    <div className={`${CARD} border-amber-200`} data-testid="tally-skipped">
      <h3 className="text-lg font-bold text-slate-900" style={SERIF}>Not sent to Tally</h3>
      <p className="mt-1 text-xs text-slate-600">An entry that cannot be posted with certainty is never guessed. Enter these in Tally by hand, or put the reason right in SitePe and download again.</p>
      <ul className="mt-3 flex flex-wrap gap-1.5" data-testid="tally-skipped-reasons">
        {data.skipped_by_reason.map(r => <li key={r.reason} className="rounded-full border border-amber-300 bg-amber-50 px-3 py-1 text-[11px] font-bold text-amber-900">{r.count} × {r.reason} · {fmt(r.amount, 'rupee')}</li>)}
      </ul>
      <div className="mt-3 overflow-x-auto rounded-xl border border-amber-200">
        <table className="w-full min-w-[720px] text-xs">
          <thead><tr className="bg-amber-700">{['Date', 'Section', 'No', 'Party', 'Amount', 'Why not sent'].map(h => <th key={h} className={`${TH} ${h === 'Amount' ? 'text-right' : ''}`}>{h}</th>)}</tr></thead>
          <tbody>
            {data.skipped.slice(0, shown).map((s, index) => (
              <tr key={index} className={index % 2 ? 'bg-amber-50/50' : 'bg-white'} data-testid={`tally-skipped-${index}`}>
                <td className="whitespace-nowrap border-t border-amber-100 px-3 py-1.5">{fmt(s.date, 'date')}</td>
                <td className="border-t border-amber-100 px-3 py-1.5">{s.section}</td>
                <td className="border-t border-amber-100 px-3 py-1.5">{s.ref || '—'}</td>
                <td className="border-t border-amber-100 px-3 py-1.5">{s.party || '—'}</td>
                <td className="whitespace-nowrap border-t border-amber-100 px-3 py-1.5 text-right tabular-nums">{fmt(s.amount, 'rupee')}</td>
                <td className="border-t border-amber-100 px-3 py-1.5 font-semibold text-amber-900">{s.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {data.skipped.length > shown && <button type="button" onClick={() => setShown(n => n + STEP * 3)} data-testid="tally-skipped-more"
        className="mt-3 rounded-full border border-slate-300 bg-white px-4 py-1.5 text-xs font-bold text-slate-800 transition-colors hover:bg-slate-50">Show more ({data.skipped.length - shown} left)</button>}
    </div>
  );
};

export const TallyPanel = ({ source, query, canDownload, canEdit }) => {
  const [state, setState] = useState({ data: null, error: '' });
  const [names, setNames] = useState({});
  const [busy, setBusy] = useState('');
  const [turn, setTurn] = useState(0);

  useEffect(() => {
    let live = true;
    setState(now => ({ ...now, error: '' }));
    source.tally(query).then((data) => { if (live) { setState({ data, error: '' }); setNames({}); } })
      .catch(async (e) => { const error = await problem(e, 'The Tally preview could not be made. Please try again.'); if (live) setState({ data: null, error }); });
    return () => { live = false; };
  }, [source, query, turn]);

  const { data, error } = state;
  const changed = useMemo(() => (data ? data.ledgers.filter(l => names[l.key] && (names[l.key].name.trim() !== l.name || names[l.key].group !== l.group)) : []), [data, names]);
  const onName = (ledger, change) => setNames(now => ({ ...now, [ledger.key]: { name: ledger.name, group: ledger.group, ...now[ledger.key], ...change } }));
  const saveNames = async () => {
    setBusy('names');
    try {
      await source.saveTallyNames(changed.map(l => ({ key: l.key, name: names[l.key].name.trim() === l.default ? '' : names[l.key].name.trim(), group: names[l.key].group })));
      toast.success('Tally ledger names saved');
      setTurn(n => n + 1);
    } catch (e) { toast.error(await problem(e, 'The names could not be saved')); } finally { setBusy(''); }
  };
  const takeFile = async () => {
    setBusy('file');
    try { await source.tallyFile(query); toast.success('Tally file downloaded. Read 0_Read_me_first.txt inside it.'); }
    catch (e) { toast.error(await problem(e, 'The Tally file could not be made. Please try again.')); } finally { setBusy(''); }
  };

  if (error) return <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="tally-error">{error}</p>;
  if (!data) return <p className="flex items-center gap-2 py-12 text-sm text-slate-500" data-testid="tally-loading"><Loader2 className="h-4 w-4 animate-spin" />Checking every entry for Tally…</p>;
  const blocked = data.problems.length > 0 || !data.counts.vouchers || !data.balanced;
  return (
    <section className="space-y-5" data-testid="tally-panel">
      <div className={CARD}>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-[#9A7A32]">Tally · import file</p>
            <h2 className="mt-1 text-2xl font-bold text-slate-900" style={SERIF}>Send the Audit entries to Tally</h2>
            <p className="mt-2 max-w-2xl text-sm text-slate-600">
              One file for TallyPrime and Tally ERP 9. It only adds new vouchers: nothing already in Tally is changed or deleted. Every voucher is checked here so that its debit equals its credit before it is written.
            </p>
          </div>
          {canDownload && (
            <div className="text-right" data-access-permission="finance.audit_book.export">
              <button type="button" disabled={blocked || !!busy || changed.length > 0} onClick={takeFile} data-testid="tally-download"
                className="inline-flex items-center gap-2 rounded-full bg-[#101B3F] px-5 py-3 text-sm font-bold text-white transition-transform duration-150 hover:-translate-y-0.5 disabled:translate-y-0 disabled:opacity-50">
                {busy === 'file' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}Download Tally file
              </button>
              {changed.length > 0 && <p className="mt-1 text-[11px] font-semibold text-amber-800" data-testid="tally-unsaved">Save the ledger names first</p>}
            </div>
          )}
        </div>
        <div className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
          <Seal label="Vouchers ready" value={fmt(data.counts.vouchers, 'count')} sub={data.by_type.map(t => `${t.type} ${t.count}`).join(' · ')} testId="tally-vouchers" />
          <Seal label="Ledgers used" value={fmt(data.counts.ledgers, 'count')} testId="tally-ledger-count" />
          <Seal label="Not sent" value={fmt(data.counts.skipped, 'count')} sub={data.counts.skipped ? 'listed below with the reason' : 'every entry is in the file'} tone={data.counts.skipped ? 'warn' : 'good'} testId="tally-skipped-count" />
          <Seal label="Debit = Credit" value={data.balanced ? 'Balanced' : 'Not balanced'} sub={`${fmt(data.debit, 'rupee')} = ${fmt(data.credit, 'rupee')}`} tone={data.balanced ? 'good' : 'bad'} testId="tally-balance" />
        </div>
        {data.problems.length > 0 && (
          <ul className="mt-4 space-y-1.5 rounded-2xl border border-red-300 bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" data-testid="tally-problems">
            {data.problems.map(text => <li key={text} className="flex gap-2"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />{text}</li>)}
          </ul>
        )}
        {!data.counts.vouchers && <p className="mt-4 rounded-2xl bg-slate-50 px-4 py-3 text-sm text-slate-600" data-testid="tally-empty">There is no entry to send to Tally in this period.</p>}
      </div>

      <div className={CARD} data-testid="tally-steps">
        <h3 className="text-lg font-bold text-slate-900" style={SERIF}>How to import</h3>
        <ol className="mt-3 space-y-2 text-sm text-slate-800">
          {STEPS.map((text, index) => <li key={text} className="flex gap-3"><span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#101B3F] text-[11px] font-bold text-white">{index + 1}</span>{text}</li>)}
        </ol>
        <ul className="mt-4 space-y-1 border-t border-slate-200 pt-3 text-xs text-slate-600" data-testid="tally-notes">
          {data.notes.map(text => <li key={text} className="flex gap-2"><CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-700" />{text}</li>)}
        </ul>
      </div>

      {data.ledgers.length > 0 && <Ledgers data={data} names={names} canEdit={canEdit} onName={onName} />}
      {canEdit && changed.length > 0 && (
        <div className="sticky bottom-4 z-10 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-teal-300 bg-teal-50 px-4 py-3 shadow-lg" data-testid="tally-save-bar">
          <p className="text-sm font-semibold text-teal-900">{changed.length} ledger {changed.length === 1 ? 'name' : 'names'} changed</p>
          <button type="button" disabled={!!busy} onClick={saveNames} data-testid="tally-save-names"
            className="inline-flex items-center gap-2 rounded-full bg-teal-700 px-4 py-2 text-xs font-bold text-white transition-colors hover:bg-teal-800 disabled:opacity-50">
            {busy === 'names' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}Save names
          </button>
        </div>
      )}
      <Skipped data={data} />
    </section>
  );
};
