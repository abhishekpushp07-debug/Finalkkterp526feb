// Tally: what will go into the file, the ledger names it uses, what is not sent and why, then one button for the file.
import React, { useEffect, useMemo, useState } from 'react';
import { AlertTriangle, CheckCircle2, Download, Loader2, Save } from 'lucide-react';
import { toast } from 'sonner';
import { fmt } from '../universal/bookFormat';
import { SERIF } from '../universal/BookBlocks';
import { problem } from './caApi';
import { TallySettings } from './TallySettings';
import { TallyLedgers } from './TallyLedgers';
import { TallyBatches } from './TallyBatches';
import { TallyCorrections } from './TallyCorrections';
import { TallyDaybook } from './TallyDaybook';
import { MilaanCard } from './MilaanCard';

const STEP = 60;
const TH = 'px-3 py-2 text-left text-[11px] font-bold uppercase tracking-wider text-white';
const CARD = 'rounded-3xl border border-slate-200 bg-white p-4 sm:p-6';
const STEPS = [
  'Backup lein: Tally company ka backup lijiye, ya pehle copy company me import kijiye.',
  'Tally me Import › Configuration me "Overwrite voucher when a voucher with same GUID exists = Yes" rakhein (file galti se dobara import ho to voucher do baar nahi banega).',
  'Pehle Masters, phir Vouchers: TallyPrime Alt+O › Masters › 1_Tally_Masters.xml, phir Alt+O › Transactions › 2_Tally_Vouchers.xml. (Tally ERP 9: Gateway of Tally › Import of Data.)',
  'App me import pakka karein: Tally ka Created aur Errors yahan batch par likhiye.',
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
  const [backup, setBackup] = useState(false);

  useEffect(() => {
    let live = true;
    setState(now => ({ ...now, error: '' }));
    source.tally(query).then((data) => { if (live) { setState({ data, error: '' }); setNames({}); } })
      .catch(async (e) => { const error = await problem(e, 'The Tally preview could not be made. Please try again.'); if (live) setState({ data: null, error }); });
    return () => { live = false; };
  }, [source, query, turn]);

  const { data, error } = state;
  const changed = useMemo(() => (data ? data.ledgers.filter(l => names[l.key] && (names[l.key].name.trim() !== l.name || names[l.key].group !== l.group || names[l.key].decision !== (l.decision || ''))) : []), [data, names]);
  const onName = (ledger, change) => setNames(now => ({ ...now, [ledger.key]: { name: ledger.name, group: ledger.group, decision: ledger.decision || '', ...now[ledger.key], ...change } }));
  const saveNames = async () => {
    setBusy('names');
    try {
      await source.saveTallyNames(changed.map(l => ({ key: l.key, name: names[l.key].name.trim() === l.default ? '' : names[l.key].name.trim(), group: names[l.key].group, decision: names[l.key].decision || null })));
      toast.success('Tally ledger names saved');
      setTurn(n => n + 1);
    } catch (e) { toast.error(await problem(e, 'The names could not be saved')); } finally { setBusy(''); }
  };
  const saveSettings = async body => {
    setBusy('settings');
    try { await source.saveTallySettings(body); toast.success('Tally settings saved'); setTurn(n => n + 1); }
    catch (e) { toast.error(await problem(e, 'Tally settings save nahi hui')); } finally { setBusy(''); }
  };
  const uploadList = async file => {
    setBusy('list');
    try { const r = await source.uploadTallyList(file); toast.success(`Tally list mili: ${r.ledgers} ledger, ${r.voucher_types} voucher type`); setTurn(n => n + 1); }
    catch (e) { toast.error(await problem(e, 'Tally list upload nahi hui')); } finally { setBusy(''); }
  };
  const takeFile = async () => {
    setBusy('file');
    try {
      const batch = await source.newTallyBatch({ ...query, backup_ok: backup });
      await source.tallyBatchFile(batch);
      toast.success(`Batch No. ${batch.number} bana (${batch.vouchers} voucher). File ke andar 0_Read_me_first.txt padhiye.`);
    } catch (e) { toast.error(await problem(e, 'Tally batch nahi bana. Dobara kijiye.')); } finally { setBusy(''); setTurn(n => n + 1); }
  };

  if (error) return <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="tally-error">{error}</p>;
  if (!data) return <p className="flex items-center gap-2 py-12 text-sm text-slate-500" data-testid="tally-loading"><Loader2 className="h-4 w-4 animate-spin" />Checking every entry for Tally…</p>;
  const blocked = data.gate.length > 0 || data.problems.length > 0 || data.register.preflight.length > 0 || !(data.register.new || data.register.queued) || !!data.register.open_batch || data.register.other_open || !data.balanced;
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
              <label className="mb-2 flex max-w-xs items-start justify-end gap-2 text-left text-[11px] font-semibold text-slate-700">
                <input type="checkbox" checked={backup} onChange={e => setBackup(e.target.checked)} data-testid="tally-backup-ok" className="mt-0.5 h-4 w-4 accent-teal-700" />
                Maine Tally ka backup le liya hai / pehle copy company mein try karunga
              </label>
              <button type="button" disabled={blocked || !backup || !!busy || changed.length > 0} onClick={takeFile} data-testid="tally-download"
                className="inline-flex items-center gap-2 rounded-full bg-[#101B3F] px-5 py-3 text-sm font-bold text-white transition-transform duration-150 hover:-translate-y-0.5 disabled:translate-y-0 disabled:opacity-50">
                {busy === 'file' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}Naya batch banao + download
              </button>
              {changed.length > 0 && <p className="mt-1 text-[11px] font-semibold text-amber-800" data-testid="tally-unsaved">Save the ledger names first</p>}
              {data.register.open_batch && <p className="mt-1 text-[11px] font-semibold text-amber-800" data-testid="tally-batch-open-note">Batch No. {data.register.open_batch.number} khula hai: pehle use pakka ya radd kijiye</p>}
              {!data.register.open_batch && data.counts.vouchers > 0 && !data.register.new && !data.register.queued && <p className="mt-1 text-[11px] font-semibold text-slate-600" data-testid="tally-nothing-new">Is period ki sab entries pehle bheji ja chuki hain</p>}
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
        {data.register.preflight.length > 0 && (
          <ul className="mt-4 space-y-1.5 rounded-2xl border border-red-300 bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" data-testid="tally-preflight">
            {data.register.preflight.map(text => <li key={text} className="flex gap-2"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />{text}</li>)}
          </ul>
        )}
        {data.gate.length > 0 && (
          <ul className="mt-4 space-y-1.5 rounded-2xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm font-semibold text-amber-900" data-testid="tally-gate">
            {data.gate.map(text => <li key={text} className="flex gap-2"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />{text}</li>)}
          </ul>
        )}
        {!data.counts.vouchers && <p className="mt-4 rounded-2xl bg-slate-50 px-4 py-3 text-sm text-slate-600" data-testid="tally-empty">There is no entry to send to Tally in this period.</p>}
      </div>

      <MilaanCard source={source} query={query} />
      <TallyBatches register={data.register} source={source} canAct={canDownload && !!source.tallyBatchImported} backup={backup} onDone={() => setTurn(n => n + 1)} />
      <TallyCorrections register={data.register} source={source} query={query} canAct={canDownload && !!source.tallyCorrection} onDone={() => setTurn(n => n + 1)} />
      <TallyDaybook register={data.register} source={source} query={query} canAct={canDownload && !!source.tallyDaybookMatch} onDone={() => setTurn(n => n + 1)} />

      <TallySettings data={data} canEdit={canEdit && !!source.saveTallySettings} onSave={saveSettings} busy={busy === 'settings'} />

      <div className={CARD} data-testid="tally-steps">
        <h3 className="text-lg font-bold text-slate-900" style={SERIF}>How to import</h3>
        <ol className="mt-3 space-y-2 text-sm text-slate-800">
          {STEPS.map((text, index) => <li key={text} className="flex gap-3"><span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#101B3F] text-[11px] font-bold text-white">{index + 1}</span>{text}</li>)}
        </ol>
        <ul className="mt-4 space-y-1 border-t border-slate-200 pt-3 text-xs text-slate-600" data-testid="tally-notes">
          {data.notes.map(text => <li key={text} className="flex gap-2"><CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-700" />{text}</li>)}
        </ul>
      </div>

      {data.ledgers.length > 0 && <TallyLedgers data={data} names={names} canEdit={canEdit} onName={onName} onUpload={uploadList} busy={busy === 'list'} />}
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
