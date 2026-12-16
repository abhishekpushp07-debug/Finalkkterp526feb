import React, { useEffect, useMemo, useState } from 'react';
import { Loader2, Plus, Save, Trash2, XCircle } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { DialogHeader, DialogTitle } from '../ui/dialog';
import { ReportModal } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';
import { formatCurrency } from '../../services/api';
import { DAY_LABEL, errText, fieldClass, lrApi, METHOD_LABEL } from './lrKit';
import { todayIST } from '../../utils/istDate';
import { OUTSIDE, rateOn, startLines, thekaLine, ThekaPick, useEntryThekas } from './subcontract/entryTheka';
import { RejectedNote } from '../checking/CheckStatusBadge';

const today = todayIST;
const amountOf = (line, kind) => (kind === 'attendance' ? (+line.count || 0) * (+line.rate || 0) * (line.day_type === 'half' ? 0.5 : 1) : (+line.quantity || 0) * (+line.rate || 0));
const blank = preset => ({ entry_date: preset?.entry_date || today(), site_id: preset?.site_id || '', party_id: preset?.party_id || '', attendance: [], work: [],
  charge_on: '', deal_part_id: '', work_id: '', workers: '', remarks: '', reason: '' });
const fromEntry = e => ({ entry_date: e.entry_date, site_id: e.site_id, party_id: e.party_id, charge_on: e.charge_on, remarks: e.remarks || '', reason: '',
  deal_part_id: e.deal_part_id || 'none', work_id: e.subcontract_id || OUTSIDE,     // work_id field holds the chosen stage (theka) id
  workers: (e.workers || []).join(', '),
  attendance: (e.attendance || []).map(l => ({ item_id: l.item_id, day_type: l.day_type, count: l.count, rate: l.rate })),
  work: (e.work || []).map(l => ({ item_id: l.item_id, unit: l.unit, quantity: l.quantity, rate: l.rate })) });

// The part's own rate for a service when it has one; else the contractor's rate list (as before).
const priced = (service, part) => ({ ...service, ...(part?.rates?.find(r => r.item_id === service.item_id) || {}) });

// rateOf (theka entry): the theka's rate for a line on the entry's date; the rate box is then read-only.
const Lines = ({ kind, lines, services, onChange, testId, rateOf }) => {
  const byId = Object.fromEntries(services.map(s => [s.item_id, s]));
  const rate = line => (rateOf ? rateOf(line) : line.rate);
  const set = (i, patch) => onChange(lines.map((l, j) => (j === i ? { ...l, ...patch } : l)));
  const pick = (i, itemId) => set(i, { item_id: itemId, rate: byId[itemId]?.rate || 0, ...(kind === 'work' ? { unit: byId[itemId]?.unit || byId[itemId]?.rate_unit || byId[itemId]?.units?.[0] || '' } : {}) });
  return (
    <div className="space-y-2" data-testid={testId}>
      {lines.map((line, i) => (
        <div key={i} className="grid grid-cols-12 items-center gap-2 rounded-xl bg-slate-50 p-2" data-testid={`${testId}-row-${i}`}>
          <select className={`${fieldClass} col-span-12 sm:col-span-3`} value={line.item_id} onChange={e => pick(i, e.target.value)} data-testid={`${testId}-service-${i}`}>
            {services.map(s => <option key={s.item_id} value={s.item_id} title={s.category}>{s.name}</option>)}
          </select>
          {kind === 'attendance'
            ? <select className={`${fieldClass} col-span-4 sm:col-span-2`} value={line.day_type} onChange={e => set(i, { day_type: e.target.value })} data-testid={`${testId}-day-${i}`}>
                {Object.entries(DAY_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            : <select className={`${fieldClass} col-span-4 sm:col-span-2`} value={line.unit} onChange={e => set(i, { unit: e.target.value })} data-testid={`${testId}-unit-${i}`}>
                {(byId[line.item_id]?.units || [line.unit]).map(u => <option key={u} value={u}>{u}</option>)}
              </select>}
          <input type="number" min="0" step="any" className={`${fieldClass} col-span-4 sm:col-span-2`} placeholder={kind === 'attendance' ? 'Ginti' : 'Matra'}
            value={kind === 'attendance' ? line.count : line.quantity} onChange={e => set(i, kind === 'attendance' ? { count: e.target.value } : { quantity: e.target.value })} data-testid={`${testId}-qty-${i}`} />
          <input type="number" min="0" step="any" className={`${fieldClass} col-span-4 sm:col-span-2 ${rateOf ? 'cursor-not-allowed !border-dashed !bg-slate-100 !text-slate-500' : ''}`} placeholder="Rate" readOnly={Boolean(rateOf)} title={rateOf ? 'Subcontract ka rate (yahan badalta nahi)' : undefined}
            value={rate(line)} onChange={e => set(i, { rate: e.target.value })} data-testid={`${testId}-rate-${i}`} />
          <div className="col-span-10 whitespace-nowrap text-right text-sm font-bold tabular-nums text-slate-800 sm:col-span-2" data-testid={`${testId}-amount-${i}`}>{formatCurrency(amountOf({ ...line, rate: rate(line) }, kind))}</div>
          <button type="button" aria-label="Line hatao" className="col-span-2 flex justify-center text-slate-400 transition-colors hover:text-rose-600 sm:col-span-1" onClick={() => onChange(lines.filter((_, j) => j !== i))} data-testid={`${testId}-remove-${i}`}><Trash2 className="h-4 w-4" /></button>
        </div>
      ))}
      <Button type="button" variant="outline" size="sm" disabled={!services.length} onClick={() => onChange([...lines, kind === 'attendance'
        ? { item_id: services[0].item_id, day_type: 'full', count: '', rate: services[0].rate || 0 }
        : { item_id: services[0].item_id, unit: services[0].unit || services[0].rate_unit || services[0].units?.[0] || '', quantity: '', rate: services[0].rate || 0 }])} data-testid={`${testId}-add`}>
        <Plus className="mr-1 h-3.5 w-3.5" />{kind === 'attendance' ? 'Haazri line' : 'Kaam line'}
      </Button>
    </div>);
};

const CancelBox = ({ entryId, onDone }) => {
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const run = async () => {
    setBusy(true);
    try { const res = await lrApi.cancel(entryId, reason); toast.success(res.message); onDone(); }
    catch (e) { toast.error(errText(e, 'Cancel nahi hui')); }
    finally { setBusy(false); }
  };
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3" data-testid="lr-cancel-box">
      <input className={`${fieldClass} flex-1`} placeholder="Cancel karne ki wajah" value={reason} onChange={e => setReason(e.target.value)} data-testid="lr-cancel-reason" />
      <Button type="button" variant="destructive" disabled={busy || reason.trim().length < 3} onClick={run} data-testid="lr-cancel-confirm">{busy ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Cancel pakka'}</Button>
    </div>
  );
};

export const LabourEntryForm = ({ open, entry, preset, contractors, sites, rights, onClose, onSaved }) => {
  const [form, setForm] = useState(blank(preset));
  const [saving, setSaving] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [deal, setDeal] = useState(null);
  useEffect(() => { setCancelling(false); if (open) setForm(entry ? fromEntry(entry) : blank(preset)); }, [open, entry, preset]);
  useEffect(() => {
    if (!open || !form.site_id || !form.party_id) { setDeal(null); return undefined; }
    let live = true;
    lrApi.deals({ site_id: form.site_id, party_id: form.party_id }).then(d => live && setDeal(d.deals?.[0] ? { ...d.deals[0], frozen: d.frozen } : null)).catch(() => live && setDeal(null));
    return () => { live = false; };
  }, [open, form.site_id, form.party_id]);
  const set = patch => setForm(f => ({ ...f, ...patch }));
  // Deals frozen: only an entry already in a part keeps it (it may also leave to "Bina deal"); a new entry never goes under a part.
  const parts = useMemo(() => (deal?.parts || []).filter(p => p.id === entry?.deal_part_id || (!deal.frozen && p.status === 'open')), [deal, entry]);
  const part = parts.find(p => p.id === form.deal_part_id);
  const services = useMemo(() => contractors.find(c => c.id === form.party_id)?.services || [], [contractors, form.party_id]);
  const partServices = useMemo(() => services.map(s => priced(s, part)), [services, part]);
  const servicesFor = kind => (part?.method === kind ? partServices : services);     // only the side the part charges on takes the part's rates
  const thekas = useEntryThekas(open, form.site_id, form.party_id, entry?.subcontract_id);
  const theka = thekas.find(t => t.id === form.work_id) || null;
  const kept = entry?.subcontract_id && entry.subcontract_id === theka?.id ? [...(entry.attendance || []), ...(entry.work || [])].map(l => l.sc_line_id).filter(Boolean) : [];
  const rateOf = kind => (theka ? line => rateOn(thekaLine(theka, kind, line, kept), form.entry_date) ?? 0 : undefined);
  const free = ['attendance', 'work'].includes(form.charge_on) ? form.charge_on : (form.attendance.length ? 'attendance' : 'work');
  const charge = theka ? 'both' : part ? part.method : free;     // a theka or a deal's part decides how the amount is made; else as before
  const sideTotal = kind => (kind === 'attendance' ? form.attendance : form.work).reduce((s, l) => s + amountOf(theka ? { ...l, rate: rateOf(kind)(l) } : l, kind), 0);
  const total = charge === 'fixed' ? 0 : charge === 'both' ? sideTotal('attendance') + sideTotal('work') : sideTotal(charge);
  const pickWork = workId => {
    const chosen = thekas.find(t => t.id === workId);
    const fresh = chosen && !form.attendance.length && !form.work.length ? startLines(chosen, services) : {};
    set({ work_id: workId, ...fresh, ...(chosen ? { deal_part_id: '' } : {}) });
  };
  const locked = entry && (entry.status === 'cancelled' || entry.bill_id);
  const save = async () => {
    if (thekas.length && !form.work_id) { toast.error('Deal ka stage chuniye (ya "Subcontract ke bahar")'); return; }
    if (!theka && parts.length && !form.deal_part_id) { toast.error('Hissa chuniye (ya "Bina deal")'); return; }
    setSaving(true);
    try {
      const body = { ...form, charge_on: charge === 'fixed' ? null : charge, deal_part_id: !theka && part ? part.id : null,
        work_id: null, subcontract_id: theka ? theka.id : null, outside_theka: !theka && (thekas.length > 0 || form.work_id === OUTSIDE), workers: form.workers.split(',').map(w => w.trim()).filter(Boolean),
        attendance: form.attendance.map(l => ({ ...l, count: +l.count || 0, rate: +l.rate || 0 })), work: form.work.map(l => ({ ...l, quantity: +l.quantity || 0, rate: +l.rate || 0 })) };
      const res = await lrApi.save(body, entry?.id);
      toast.success(res.message);
      (res.entry?.warnings || []).forEach(w => toast.warning(w, { duration: 9000 }));
      onSaved();
    } catch (e) { toast.error(errText(e, 'Entry save nahi hui')); }
    finally { setSaving(false); }
  };
  return (
    <ReportModal open={open} onClose={onClose} title="Labour Register" palette={PALETTE[0]} size="xl" testId="lr-form-modal">
      <DialogHeader><DialogTitle>{entry ? `${entry.entry_no}${locked ? (entry.bill_id ? ' · bill ban chuka (badal nahi sakte)' : ' · cancel') : ''}` : 'Nayi entry'}</DialogTitle></DialogHeader>
      {entry && entry.status !== 'cancelled' && <RejectedNote status={entry.checked_status} testId="lr-rejected-note" fix="Edit (Save) karke" />}
      <fieldset disabled={Boolean(locked)} className="space-y-4">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <label className="text-xs font-bold text-slate-600">Date<Input type="date" entry max={today()} className={fieldClass} value={form.entry_date} onChange={e => set({ entry_date: e.target.value })} data-testid="lr-date" /></label>
          <label className="text-xs font-bold text-slate-600">Site<select className={fieldClass} value={form.site_id} onChange={e => set({ site_id: e.target.value, deal_part_id: '', work_id: '' })} data-testid="lr-site">
            <option value="">Site chuniye</option>{sites.filter(s => s.status !== 'inactive' || s.id === form.site_id).map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
          <label className="text-xs font-bold text-slate-600">Contractor<select className={fieldClass} value={form.party_id} onChange={e => set({ party_id: e.target.value, attendance: [], work: [], deal_part_id: '', work_id: '' })} data-testid="lr-party">
            <option value="">Contractor chuniye</option>{contractors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
        </div>
        {thekas.length > 0 && <ThekaPick thekas={thekas} value={form.work_id} onChange={pickWork} theka={theka} day={form.entry_date} />}
        {!theka && parts.length > 0 && (
          <label className="block text-xs font-bold text-slate-600" data-testid="lr-part-field">Hissa (is site aur contractor ka deal)
            <select className={fieldClass} value={form.deal_part_id} onChange={e => set({ deal_part_id: e.target.value })} data-testid="lr-part">
              <option value="">Hissa chuniye</option>
              {parts.map(p => <option key={p.id} value={p.id}>{p.name} · {METHOD_LABEL[p.method]}{p.status === 'closed' ? ' (band)' : ''}</option>)}
              <option value="none">Bina deal</option>
            </select>
          </label>
        )}
        {form.party_id && !services.length && <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800" data-testid="lr-no-services">Is contractor par koi service category nahi judi. Parties me service category jodiye (Masters → Services).</p>}
        <section className="space-y-2"><p className="text-sm font-bold text-slate-800">Haazri <span className="font-normal text-slate-500">· service × ginti × rate</span></p>
          <Lines kind="attendance" lines={form.attendance} services={servicesFor('attendance')} onChange={v => set({ attendance: v })} testId="lr-att" rateOf={rateOf('attendance')} /></section>
        <section className="space-y-2"><p className="text-sm font-bold text-slate-800">Kaam hua <span className="font-normal text-slate-500">· service × matra × unit × rate</span></p>
          <Lines kind="work" lines={form.work} services={servicesFor('work')} onChange={v => set({ work: v })} testId="lr-work" rateOf={rateOf('work')} /></section>
        {!theka && part && <p className={`rounded-lg px-3 py-2 text-sm ${part.method === 'fixed' ? 'bg-indigo-50 text-indigo-900' : 'bg-amber-50 text-amber-900'}`} data-testid="lr-part-note">
          {part.method === 'fixed' ? `Fixed deal: hissa "${part.name}" ki entry ki rakam ₹0 hai. Haazri aur kaam dono sirf record; bill "Fixed deal ki kist" se banta hai.`
            : `Hissa "${part.name}": rakam ${part.method === 'attendance' ? 'haazri par' : 'kaam par'} lagegi (deal ka tareeka; yahan badla nahi ja sakta).`}</p>}
        <div className={`flex flex-wrap items-center gap-2 ${part || theka ? 'hidden' : ''}`} data-testid="lr-charge">
          <span className="text-xs font-bold text-slate-600">Rakam kis par:</span>
          {[['attendance', 'Haazri par'], ['work', 'Kaam par']].map(([k, label]) => (
            <button type="button" key={k} aria-pressed={charge === k} onClick={() => set({ charge_on: k })} data-testid={`lr-charge-${k}`}
              className={`rounded-full border px-3 py-1 text-xs font-bold transition-colors ${charge === k ? 'border-amber-600 bg-amber-600 text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-amber-500'}`}>{label}</button>
          ))}
          <span className="text-xs text-slate-500">Doosra sirf record rahega, taaki bill dugna na bane.</span>
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label className="text-xs font-bold text-slate-600">Mazdooron ke naam (optional, comma se)<input className={fieldClass} value={form.workers} onChange={e => set({ workers: e.target.value })} placeholder="Raju, Sonu" data-testid="lr-workers" /></label>
          <label className="text-xs font-bold text-slate-600">Remarks<input className={fieldClass} value={form.remarks} onChange={e => set({ remarks: e.target.value })} data-testid="lr-remarks" /></label>
        </div>
        {entry && <label className="block text-xs font-bold text-slate-600">Badalne ki wajah (optional)<input className={fieldClass} value={form.reason} onChange={e => set({ reason: e.target.value })} data-testid="lr-reason" /></label>}
      </fieldset>
      {cancelling && entry && <CancelBox entryId={entry.id} onDone={onSaved} />}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
        <p className="text-lg font-black tabular-nums text-slate-900" data-testid="lr-form-total">Rakam {formatCurrency(total)}</p>
        <div className="flex gap-2">
          {entry && !locked && rights.edit && !cancelling && <Button type="button" variant="outline" className="text-rose-700" onClick={() => setCancelling(true)} data-testid="lr-cancel-btn"><XCircle className="mr-1 h-4 w-4" />Cancel entry</Button>}
          <Button type="button" variant="outline" onClick={onClose} data-testid="lr-close">Band karo</Button>
          {!locked && (entry ? rights.edit : rights.create) && <Button type="button" onClick={save} disabled={saving} className="bg-amber-600 text-white hover:bg-amber-700" data-testid="lr-save">{saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <><Save className="mr-1 h-4 w-4" />Save</>}</Button>}
        </div>
      </div>
    </ReportModal>
  );
};
