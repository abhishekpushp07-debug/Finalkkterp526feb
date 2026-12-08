import React, { useEffect, useMemo, useState } from 'react';
import { AlertTriangle, Loader2, Save, XCircle } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { DialogHeader, DialogTitle } from '../ui/dialog';
import { ReportModal } from '../ReportModal.jsx';
import { RejectedNote } from '../checking/CheckStatusBadge';
import { formatCurrency } from '../../services/api';
import { todayIST } from '../../utils/istDate';
import { errText, fieldClass } from '../labour/lrKit';
import { CutLines, lineAmount, TripLines } from './TripLines';
import { tripApi } from './tripKit';

const TEXT = [['vehicle_no', 'Gaadi no', 20, 'RJ14 GA 1234'], ['from_place', 'Kahan se', 80, 'Khadaan / godown'], ['to_place', 'Kahan tak', 80, 'Site'],
  ['material', 'Kya maal', 80, 'Gitti, ret, eent']];
const blank = () => ({ entry_date: todayIST(), site_id: '', party_id: '', vehicle_no: '', from_place: '', to_place: '', material: '',
  supplier_challan_no: '', lines: [], cuts: [], remarks: '', reason: '' });
const fromEntry = e => ({ ...blank(), ...Object.fromEntries(Object.keys(blank()).map(k => [k, e[k] ?? ''])), reason: '',
  lines: (e.lines || []).map(l => ({ item_id: l.item_id, unit: l.unit, quantity: l.quantity, rate: l.rate })),
  cuts: (e.cuts || []).map(c => ({ label: c.label, amount: c.amount })) });

const Field = ({ label, children }) => <label className="block space-y-1 text-xs font-bold text-slate-600"><span>{label}</span>{children}</label>;

const CancelBox = ({ entryId, onDone }) => {
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const run = async () => {
    setBusy(true);
    try { const res = await tripApi.cancel(entryId, reason); toast.success(res.message); onDone(); }
    catch (e) { toast.error(errText(e, 'Cancel nahi hui')); } finally { setBusy(false); }
  };
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3" data-testid="trip-cancel-box">
      <input className={`${fieldClass} flex-1`} placeholder="Cancel karne ki wajah" value={reason} onChange={e => setReason(e.target.value)} data-testid="trip-cancel-reason" />
      <Button type="button" variant="destructive" disabled={busy || reason.trim().length < 3} onClick={run} data-testid="trip-cancel-confirm">{busy ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Cancel pakka'}</Button>
    </div>
  );
};

const Warnings = ({ list }) => list.length > 0 && (
  <div className="space-y-1 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900" data-testid="trip-double-fare">
    {list.map(w => <p key={w} className="flex gap-2"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />{w}</p>)}
  </div>
);

export const TripForm = ({ open, entry, transporters, sites, rights, onClose, onSaved }) => {
  const [form, setForm] = useState(blank);
  const [saving, setSaving] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [warnings, setWarnings] = useState([]);
  useEffect(() => { setCancelling(false); setWarnings([]); if (open) setForm(entry ? fromEntry(entry) : blank()); }, [open, entry]);
  const set = patch => setForm(f => ({ ...f, ...patch }));
  const services = useMemo(() => transporters.find(t => t.id === form.party_id)?.services || [], [transporters, form.party_id]);
  const gross = form.lines.reduce((s, l) => s + lineAmount(l), 0);
  const cut = form.cuts.reduce((s, c) => s + (+c.amount || 0), 0);
  const locked = entry && (entry.status === 'cancelled' || entry.bill_id);
  const check = () => { const no = form.supplier_challan_no.trim(); if (!no) { setWarnings([]); return; } tripApi.challanCheck(no).then(d => setWarnings(d.warnings || [])).catch(() => setWarnings([])); };
  const save = async () => {
    setSaving(true);
    try {
      const body = { ...form, lines: form.lines.map(l => ({ ...l, quantity: +l.quantity || 0, rate: +l.rate || 0 })), cuts: form.cuts.map(c => ({ ...c, amount: +c.amount || 0 })) };
      const res = await tripApi.save(body, entry?.id);
      toast.success(res.message);
      (res.entry?.warnings || []).forEach(w => toast.warning(w, { duration: 9000 }));
      onSaved();
    } catch (e) { toast.error(errText(e, 'Trip save nahi hui')); } finally { setSaving(false); }
  };
  return (
    <ReportModal open={open} onClose={onClose} title="Trip Register" size="xl" testId="trip-form-modal">
      <DialogHeader><DialogTitle>{entry ? `${entry.entry_no}${locked ? (entry.bill_id ? ' · bill ban chuka (badal nahi sakte)' : ' · cancel') : ''}` : 'Nayi trip'}</DialogTitle></DialogHeader>
      {entry && entry.status !== 'cancelled' && <RejectedNote status={entry.checked_status} testId="trip-rejected-note" fix="Edit (Save) karke" />}
      <fieldset disabled={Boolean(locked)} className="space-y-4">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <Field label="Date"><input type="date" max={todayIST()} className={fieldClass} value={form.entry_date} onChange={e => set({ entry_date: e.target.value })} data-testid="trip-date" /></Field>
          <Field label="Site"><select className={fieldClass} value={form.site_id} onChange={e => set({ site_id: e.target.value })} data-testid="trip-site">
            <option value="">Site chuniye</option>{sites.filter(s => s.status !== 'inactive' || s.id === form.site_id).map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></Field>
          <Field label="Transporter"><select className={fieldClass} value={form.party_id} onChange={e => set({ party_id: e.target.value, lines: [] })} data-testid="trip-party">
            <option value="">Transporter chuniye</option>{transporters.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}</select></Field>
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
          {TEXT.map(([k, label, max, hint]) => <Field key={k} label={label}><input className={fieldClass} maxLength={max} placeholder={hint} value={form[k]} onChange={e => set({ [k]: e.target.value })} data-testid={`trip-${k.replace('_', '-')}`} /></Field>)}
        </div>
        <Field label="Supplier challan no (agar supplier ka maal hai)"><input className={`${fieldClass} sm:max-w-xs`} maxLength={40} value={form.supplier_challan_no}
          onChange={e => set({ supplier_challan_no: e.target.value })} onBlur={check} data-testid="trip-challan-no" /></Field>
        <Warnings list={warnings} />
        {form.party_id && !services.length && <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800" data-testid="trip-no-services">Is transporter par koi service (bhaada) category nahi judi. Parties me service category jodiye (Masters → Services).</p>}
        <section className="space-y-2"><p className="text-sm font-bold text-slate-800">Bhaada <span className="font-normal text-slate-500">· service × matra × unit × rate</span></p>
          <TripLines lines={form.lines} services={services} onChange={v => set({ lines: v })} /></section>
        <section className="space-y-2"><p className="text-sm font-bold text-slate-800">Katauti <span className="font-normal text-slate-500">· diesel ya maal humne diya, nuksaan (unka baaki kam hota hai)</span></p>
          <CutLines cuts={form.cuts} onChange={v => set({ cuts: v })} /></section>
        <Field label="Remarks"><input className={fieldClass} maxLength={500} value={form.remarks} onChange={e => set({ remarks: e.target.value })} data-testid="trip-remarks" /></Field>
        {entry && !locked && <Field label="Badalne ki wajah"><input className={fieldClass} maxLength={300} value={form.reason} onChange={e => set({ reason: e.target.value })} data-testid="trip-reason" /></Field>}
      </fieldset>
      {cancelling && entry && <CancelBox entryId={entry.id} onDone={onSaved} />}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
        <p className="text-sm text-slate-600" data-testid="trip-form-total">Bhaada {formatCurrency(gross)}{cut > 0 && <> − Katauti {formatCurrency(cut)}</>} = <span className="text-lg font-black tabular-nums text-slate-900">{formatCurrency(gross - cut)}</span></p>
        <div className="flex gap-2">
          {entry && !locked && rights.edit && !cancelling && <Button type="button" variant="outline" className="text-rose-700" onClick={() => setCancelling(true)} data-testid="trip-cancel-btn"><XCircle className="mr-1 h-4 w-4" />Cancel trip</Button>}
          <Button type="button" variant="outline" onClick={onClose} data-testid="trip-close">Band karo</Button>
          {!locked && (entry ? rights.edit : rights.create) && <Button type="button" onClick={save} disabled={saving || (entry && form.reason.trim().length < 3)} className="bg-sky-700 text-white hover:bg-sky-800" data-testid="trip-save">{saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <><Save className="mr-1 h-4 w-4" />Save</>}</Button>}
        </div>
      </div>
    </ReportModal>
  );
};
