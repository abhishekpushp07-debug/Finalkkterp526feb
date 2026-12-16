import React, { useEffect, useMemo, useState } from 'react';
import { Loader2, Save, XCircle } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { ReportModal } from '../ReportModal.jsx';
import { RejectedNote } from '../checking/CheckStatusBadge';
import { formatCurrency } from '../../services/api';
import { todayIST } from '../../utils/istDate';
import { errText, fieldClass } from '../labour/lrKit';
import { CutLines, lineAmount, TripLines } from './TripLines';
import { Field } from './usageBooks';

const LOCKED = '[&_input:disabled]:cursor-not-allowed [&_input:disabled]:bg-slate-100 [&_input:disabled]:text-slate-500 [&_select:disabled]:bg-slate-100';
const blank = book => ({ entry_date: todayIST(), site_id: '', party_id: '', ...book.blank, lines: [], cuts: [], remarks: '', reason: '' });
const fromEntry = (book, e) => ({ ...Object.fromEntries(Object.keys(blank(book)).map(k => [k, e[k] ?? ''])), reason: '',
  lines: (e.lines || []).map(l => ({ item_id: l.item_id, unit: l.unit, quantity: l.quantity, rate: l.rate })),
  cuts: (e.cuts || []).map(c => ({ label: c.label, amount: c.amount })) });

const CancelBox = ({ book, entryId, onDone }) => {
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const run = async () => {
    setBusy(true);
    try { const res = await book.api.cancel(entryId, reason); toast.success(res.message); onDone(); }
    catch (e) { toast.error(errText(e, 'Cancel nahi hui')); } finally { setBusy(false); }
  };
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3" data-testid={`${book.p}-cancel-box`}>
      <input className={`${fieldClass} flex-1`} placeholder="Cancel karne ki wajah" value={reason} onChange={e => setReason(e.target.value)} data-testid={`${book.p}-cancel-reason`} />
      <Button type="button" variant="destructive" disabled={busy || reason.trim().length < 3} onClick={run} data-access-permission={`operations.${book.key}.edit`} data-testid={`${book.p}-cancel-confirm`}>{busy ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Cancel pakka'}</Button>
    </div>);
};

const Head = ({ book, form, set, sites, parties }) => (
  <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
    <Field label="Date"><Input type="date" entry max={todayIST()} className={fieldClass} value={form.entry_date} onChange={e => set({ entry_date: e.target.value })} data-testid={`${book.p}-date`} /></Field>
    <Field label="Site"><select className={fieldClass} value={form.site_id} onChange={e => set({ site_id: e.target.value })} data-testid={`${book.p}-site`}>
      <option value="">Site chuniye</option>{sites.filter(s => s.status !== 'inactive' || s.id === form.site_id).map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></Field>
    <Field label={book.who}><select className={fieldClass} value={form.party_id} onChange={e => set({ party_id: e.target.value, lines: [] })} data-testid={`${book.p}-party`}>
      <option value="">{book.who} chuniye</option>{parties.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}</select></Field>
  </div>
);

export const UsageForm = ({ book, open, entry, parties, sites, rights, onClose, onSaved }) => {
  const [form, setForm] = useState(() => blank(book));
  const [saving, setSaving] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  useEffect(() => { setCancelling(false); if (open) setForm(entry ? fromEntry(book, entry) : blank(book)); }, [open, entry, book]);
  const set = patch => setForm(f => ({ ...f, ...patch }));
  const services = useMemo(() => parties.find(t => t.id === form.party_id)?.services || [], [parties, form.party_id]);
  const gross = form.lines.reduce((s, l) => s + lineAmount(l), 0);
  const cut = form.cuts.reduce((s, c) => s + (+c.amount || 0), 0);
  const locked = entry && (entry.status === 'cancelled' || entry.bill_id);
  const p = book.p;
  const save = async () => {
    setSaving(true);
    try {
      const body = book.toBody({ ...form, lines: form.lines.map(l => ({ ...l, quantity: +l.quantity || 0, rate: +l.rate || 0 })), cuts: form.cuts.map(c => ({ ...c, amount: +c.amount || 0 })) });
      const res = await book.api.save(body, entry?.id);
      toast.success(res.message);
      (res.entry?.warnings || []).forEach(w => toast.warning(w, { duration: 9000 }));
      onSaved();
    } catch (e) { toast.error(errText(e, `${book.one} save nahi hui`)); } finally { setSaving(false); }
  };
  return (
    <ReportModal open={open} onClose={onClose} size="xl" testId={`${p}-form-modal`} subtitle={book.name}
      title={entry ? `${entry.entry_no}${locked ? (entry.bill_id ? ' · bill ban chuka (badal nahi sakte)' : ' · cancel') : ''}` : book.newLabel}>
      {entry && entry.status !== 'cancelled' && <RejectedNote status={entry.checked_status} testId={`${p}-rejected-note`} fix="Edit (Save) karke" />}
      <fieldset disabled={Boolean(locked)} className={`space-y-4 ${LOCKED}`}>
        <Head book={book} form={form} set={set} sites={sites} parties={parties} />
        <book.Extra form={form} set={set} locked={locked} />
        {form.party_id && !services.length && <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800" data-testid={`${p}-no-services`}>Is {book.who.toLowerCase()} par koi service category nahi judi. Parties me service category jodiye (Masters → Services).</p>}
        <section className="space-y-2"><p className="text-sm font-bold text-slate-800">{book.lineLabel} <span className="font-normal text-slate-500">· service × matra × unit × rate</span></p>
          <TripLines lines={form.lines} services={services} onChange={v => set({ lines: v })} prefix={p} addLabel={book.addLine} locked={locked} /></section>
        <section className="space-y-2"><p className="text-sm font-bold text-slate-800">Katauti <span className="font-normal text-slate-500">· diesel ya maal humne diya, nuksaan (unka baaki kam hota hai)</span></p>
          <CutLines cuts={form.cuts} onChange={v => set({ cuts: v })} prefix={p} locked={locked} /></section>
        <Field label="Remarks"><input className={fieldClass} maxLength={500} value={form.remarks} onChange={e => set({ remarks: e.target.value })} data-testid={`${p}-remarks`} /></Field>
        {entry && !locked && <Field label="Badalne ki wajah"><input className={fieldClass} maxLength={300} value={form.reason} onChange={e => set({ reason: e.target.value })} data-testid={`${p}-reason`} /></Field>}
      </fieldset>
      {cancelling && entry && <CancelBox book={book} entryId={entry.id} onDone={onSaved} />}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
        <p className="text-sm text-slate-600" data-testid={`${p}-form-total`}>{book.lineLabel} {formatCurrency(gross)}{cut > 0 && <> − Katauti {formatCurrency(cut)}</>} = <span className="text-lg font-black tabular-nums text-slate-900">{formatCurrency(gross - cut)}</span></p>
        <div className="flex gap-2">
          {entry && !locked && rights.edit && !cancelling && <Button type="button" variant="outline" className="text-rose-700" onClick={() => setCancelling(true)} data-testid={`${p}-cancel-btn`}><XCircle className="mr-1 h-4 w-4" />Cancel {book.one}</Button>}
          <Button type="button" variant="outline" onClick={onClose} data-testid={`${p}-close`}>Band karo</Button>
          {!locked && (entry ? rights.edit : rights.create) && <Button type="button" onClick={save} data-access-permission={`operations.${book.key}.${entry ? 'edit' : 'create'}`} disabled={saving || (entry && form.reason.trim().length < 3)} className="bg-sky-700 text-white hover:bg-sky-800" data-testid={`${p}-save`}>{saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <><Save className="mr-1 h-4 w-4" />Save</>}</Button>}
        </div>
      </div>
    </ReportModal>
  );
};
