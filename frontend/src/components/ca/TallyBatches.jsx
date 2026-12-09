// T3: the Tally register (what went, what is in a file, what is new) and the one open batch: re-download, confirm with Tally's count, or cancel.
import React, { useState } from 'react';
import { Ban, CheckCircle2, ChevronDown, Download, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { fmt } from '../universal/bookFormat';
import { SERIF } from '../universal/BookBlocks';
import { problem } from './caApi';
import { TallyBatchEntries } from './TallyBatchEntries';

const CARD = 'rounded-3xl border border-slate-200 bg-white p-4 sm:p-6';
const STATES = { open: ['Khula', 'bg-amber-100 text-amber-900'], imported: ['Tally me gaya', 'bg-emerald-100 text-emerald-900'], cancelled: ['Radd', 'bg-slate-200 text-slate-700'] };
const INPUT = 'w-24 rounded-lg border border-slate-300 px-2 py-1.5 text-sm tabular-nums focus:border-teal-600 focus:outline-none';

const Count = ({ label, value, tone, testId }) => (
  <div className={`rounded-2xl border px-4 py-3 ${tone}`} data-testid={testId}>
    <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-slate-500">{label}</p>
    <p className="mt-1 text-xl font-extrabold tabular-nums text-slate-900" data-testid={`${testId}-value`}>{fmt(value, 'count')}</p>
  </div>
);

const Confirm = ({ batch, busy, onConfirm }) => {
  const [form, setForm] = useState({ created: '', altered: '0', errors: '0' });
  const ready = form.created !== '' && form.altered !== '' && form.errors !== '';
  return (
    <div className="mt-4 flex flex-wrap items-end gap-3" data-testid="tally-batch-confirm">
      <label className="text-xs font-semibold text-slate-700">Tally: Created
        <input type="number" min="0" value={form.created} onChange={e => setForm(f => ({ ...f, created: e.target.value }))} className={`${INPUT} mt-1 block`} data-testid="tally-batch-created" />
      </label>
      <label className="text-xs font-semibold text-slate-700">Altered
        <input type="number" min="0" value={form.altered} onChange={e => setForm(f => ({ ...f, altered: e.target.value }))} className={`${INPUT} mt-1 block`} data-testid="tally-batch-altered" />
      </label>
      <label className="text-xs font-semibold text-slate-700">Errors
        <input type="number" min="0" value={form.errors} onChange={e => setForm(f => ({ ...f, errors: e.target.value }))} className={`${INPUT} mt-1 block`} data-testid="tally-batch-errors" />
      </label>
      <button type="button" disabled={!ready || !!busy} onClick={() => onConfirm(batch, Number(form.created), Number(form.errors), Number(form.altered))} data-testid="tally-batch-imported"
        className="inline-flex items-center gap-2 rounded-full bg-emerald-700 px-4 py-2 text-xs font-bold text-white transition-colors hover:bg-emerald-800 disabled:opacity-50">
        {busy === 'confirm' ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}Tally me import ho gaya
      </button>
    </div>
  );
};

const OpenBatch = ({ batch, busy, backup, onFile, onConfirm, onCancel }) => {
  const [sure, setSure] = useState(false);
  const last = (batch.attempts || []).slice(-1)[0];
  return (
    <div className="mt-4 rounded-2xl border border-amber-300 bg-amber-50/60 p-4" data-testid="tally-open-batch">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-sm font-bold text-slate-900" data-testid="tally-open-batch-title">Batch No. {batch.number} khula hai · {batch.vouchers} voucher · {batch.masters} naya ledger</p>
          <p className="mt-0.5 text-xs text-slate-600">{fmt(batch.date_from, 'date')} – {fmt(batch.date_to, 'date')} · {batch.by} · {fmt(batch.created_at, 'date')}. Debit {fmt(batch.debit, 'rupee')} = Credit {fmt(batch.credit, 'rupee')}</p>
        </div>
        <button type="button" disabled={!!busy || !backup} title={backup ? '' : 'Upar backup wala tick lagaiye'} onClick={() => onFile(batch)} data-testid="tally-batch-download"
          className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2 text-xs font-bold text-slate-800 transition-colors hover:bg-slate-50 disabled:opacity-50">
          {busy === 'file' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}Yahi file dobara download
        </button>
      </div>
      <p className="mt-3 text-xs text-slate-700">Tally me import ke baad Tally jo <b>Created</b>, <b>Altered</b> aur <b>Errors</b> dikhaye, wahi yahan likhiye (aadha import hua tha aur dobara import kiya to pehle wale Altered me aate hain). Created + Altered = batch ke voucher aur Errors 0 hone par hi entries "Tally mein gayi" hongi.</p>
      {last && <p className="mt-2 rounded-xl bg-red-50 px-3 py-2 text-xs font-semibold text-red-800" data-testid="tally-batch-mismatch">Pichhli baar: Created {last.created}, Errors {last.errors} (batch me {batch.vouchers}). Batch abhi khula hai.</p>}
      <Confirm batch={batch} busy={busy} onConfirm={onConfirm} />
      <div className="mt-4 border-t border-amber-200 pt-3">
        {!sure ? (
          <button type="button" disabled={!!busy} onClick={() => setSure(true)} data-testid="tally-batch-cancel"
            className="inline-flex items-center gap-1.5 text-xs font-bold text-red-700 hover:underline disabled:opacity-50"><Ban className="h-3.5 w-3.5" />Import nahi kiya, batch radd karo</button>
        ) : (
          <div className="flex flex-wrap items-center gap-2 text-xs" data-testid="tally-batch-cancel-confirm">
            <span className="font-semibold text-red-800">Pakka? Ye file Tally me import nahi honi chahiye.</span>
            <button type="button" disabled={!!busy} onClick={() => onCancel(batch)} data-testid="tally-batch-cancel-yes" className="rounded-full bg-red-700 px-3 py-1 font-bold text-white hover:bg-red-800 disabled:opacity-50">Haan, radd karo</button>
            <button type="button" onClick={() => setSure(false)} data-testid="tally-batch-cancel-no" className="rounded-full border border-slate-300 bg-white px-3 py-1 font-bold text-slate-700">Nahi</button>
          </div>
        )}
      </div>
    </div>
  );
};

export const TallyBatches = ({ register, source, canAct, backup, onDone }) => {
  const [busy, setBusy] = useState('');
  const [shown, setShown] = useState('');
  const run = async (kind, work) => {
    setBusy(kind);
    try { await work(); } catch (e) { toast.error(await problem(e, 'Ye kaam nahi hua, dobara kijiye')); } finally { setBusy(''); }
  };
  const onFile = batch => run('file', async () => { await source.tallyBatchFile(batch); toast.success(`Batch No. ${batch.number} ki file download hui`); });
  const onConfirm = (batch, created, errors, altered) => run('confirm', async () => {
    const r = await source.tallyBatchImported(batch.id, { created, errors, altered });
    if (r.ok) toast.success(r.message); else toast.error(r.message);
    onDone();
  });
  const onCancel = batch => run('cancel', async () => { toast.success((await source.tallyBatchCancel(batch.id)).message); onDone(); });
  const open = register.open_batch;
  return (
    <div className={CARD} data-testid="tally-register">
      <h3 className="text-lg font-bold text-slate-900" style={SERIF}>Tally register</h3>
      <p className="mt-1 text-xs text-slate-600">Har voucher jo file me gaya, yahan likha hai. Ek entry do baar Tally me nahi jaati.</p>
      <div className="mt-3 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Count label="Nahi bheji" value={register.new} tone="border-slate-200 bg-white" testId="tally-reg-new" />
        <Count label="File mein hai" value={register.in_file} tone="border-amber-200 bg-amber-50" testId="tally-reg-in-file" />
        <Count label="Tally mein gayi" value={register.in_tally} tone="border-emerald-200 bg-emerald-50" testId="tally-reg-in-tally" />
        <Count label="Sudhaar baaki (badli / hati)" value={register.changed} tone={register.changed ? 'border-red-300 bg-red-50' : 'border-slate-200 bg-white'} testId="tally-reg-changed" />
      </div>
      {open && canAct && <OpenBatch batch={open} busy={busy} backup={backup} onFile={onFile} onConfirm={onConfirm} onCancel={onCancel} />}
      {register.other_open && <p className="mt-4 rounded-xl bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-900" data-testid="tally-other-open">Kisi aur period / site ka ek batch khula hai: Owner use pakka ya radd karega, tab naya batch banega.</p>}
      {open && !canAct && <p className="mt-4 rounded-xl bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-900" data-testid="tally-open-batch-readonly">Batch No. {open.number} khula hai ({open.vouchers} voucher).</p>}
      {register.batches.length > 0 && (
        <ul className="mt-4 divide-y divide-slate-100 rounded-2xl border border-slate-200 text-xs" data-testid="tally-batches">
          {register.batches.map(b => (
            <li key={b.id} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2" data-testid={`tally-batch-${b.number}`}>
              <span className="font-bold text-slate-900">Batch No. {b.number}</span>
              <span className="text-slate-600">{fmt(b.date_from, 'date')} – {fmt(b.date_to, 'date')} · {b.vouchers} voucher · {b.by}</span>
              <span className="flex items-center gap-2">
                <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${(STATES[b.state] || STATES.open)[1]}`}>{(STATES[b.state] || STATES.open)[0]}</span>
                {source.tallyBatchEntries && (
                  <button type="button" onClick={() => setShown(s => (s === b.id ? '' : b.id))} aria-expanded={shown === b.id} data-testid={`tally-batch-${b.number}-entries-toggle`}
                    className="inline-flex items-center gap-1 rounded-full border border-slate-300 px-2 py-0.5 text-[10px] font-bold text-slate-700 transition-colors hover:bg-slate-50">
                    Entries dekho<ChevronDown className={`h-3 w-3 transition-transform ${shown === b.id ? 'rotate-180' : ''}`} />
                  </button>
                )}
              </span>
              {shown === b.id && <TallyBatchEntries batch={b} source={source} canExport={canAct} />}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};
