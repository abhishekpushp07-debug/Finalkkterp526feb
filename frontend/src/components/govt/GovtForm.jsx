import React, { useEffect, useState } from 'react';
import { AlertTriangle, Loader2, Save } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { ReportModal } from '../ReportModal.jsx';
import { RejectedNote } from '../checking/CheckStatusBadge';
import { formatCurrency } from '../../services/api';
import { todayIST } from '../../utils/istDate';
import { errText, fieldClass } from '../labour/lrKit';
import { govtApi } from '../trips/tripKit';
import { Field } from '../trips/usageBooks';

const KEYS = ['entry_date', 'site_id', 'party_id', 'kind', 'detail', 'demand_no', 'amount', 'due_date', 'remarks'];
const blank = () => ({ entry_date: todayIST(), site_id: '', party_id: '', kind: '', detail: '', demand_no: '', amount: '', due_date: '', remarks: '', reason: '' });
const fromEntry = e => ({ entry_date: e.bill_date, site_id: e.site_id, party_id: e.party_id, kind: e.govt_kind, detail: e.govt_detail || '', demand_no: e.govt_demand_no || '',
  amount: String(e.subtotal), due_date: e.due_date || '', remarks: e.remarks || '', reason: '' });

const Pick = ({ label, value, list, onChange, testId }) => (
  <Field label={label}><select className={fieldClass} value={value} onChange={e => onChange(e.target.value)} data-testid={testId}>
    <option value="">Chuniye</option>{list.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></Field>
);

const Reminders = ({ list }) => list.length > 0 && (
  <div className="space-y-1 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900" data-testid="gd-receipt-warning">
    {list.map(w => <p key={w} className="flex gap-2"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />{w}</p>)}
  </div>
);

// One govt demand: it is the bill itself (Checking like every bill). Royalty / labour cess already cut from a receipt is reminded.
export const GovtForm = ({ open, entry, parties, sites, kinds, rights, onClose, onSaved }) => {
  const [f, setF] = useState(blank);
  const [saving, setSaving] = useState(false);
  const [warnings, setWarnings] = useState([]);
  const set = v => setF(x => ({ ...x, ...v }));
  const check = (next = f) => {
    if (!next.site_id || !['royalty', 'labour_cess'].includes(next.kind)) { setWarnings([]); return; }
    govtApi.receiptCheck({ site_id: next.site_id, kind: next.kind, entry_date: next.entry_date, ...(+next.amount > 0 ? { amount: +next.amount } : {}) })
      .then(d => setWarnings(d.warnings || [])).catch(() => setWarnings([]));
  };
  const pick = v => { const next = { ...f, ...v }; setF(next); check(next); };
  useEffect(() => { if (open) { const start = entry ? fromEntry(entry) : blank(); setF(start); setWarnings([]); if (entry) check(start); } }, [open, entry]); // eslint-disable-line react-hooks/exhaustive-deps
  const ok = f.site_id && f.party_id && f.kind && +f.amount > 0 && (f.kind !== 'other' || f.detail.trim()) && (!entry || f.reason.trim().length >= 3);
  const save = async () => {
    setSaving(true);
    try {
      const res = await govtApi.save({ ...Object.fromEntries(KEYS.map(k => [k, f[k]])), amount: +f.amount, due_date: f.due_date || null, reason: f.reason }, entry?.id);
      toast.success(res.message);
      (res.entry?.warnings || []).forEach(w => toast.warning(w, { duration: 9000 }));
      onSaved();
    } catch (e) { toast.error(errText(e, 'Govt demand save nahi hui')); } finally { setSaving(false); }
  };
  const input = (k, props) => <input className={fieldClass} value={f[k]} onChange={e => set({ [k]: e.target.value })} data-testid={`gd-${k.replaceAll('_', '-')}`} {...props} />;
  const can = entry ? rights.edit && rights.bill : rights.create && rights.bill;
  return (
    <ReportModal open={open} onClose={onClose} size="lg" testId="gd-form-modal" subtitle="Govt Demand" title={entry ? `${entry.bill_no} · govt demand` : 'Nayi govt demand'}>
      {entry && <RejectedNote status={entry.checked_status} testId="gd-rejected-note" fix="Edit (Save) karke" />}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <Field label="Tareekh"><Input type="date" entry className={fieldClass} value={f.entry_date} onChange={e => set({ entry_date: e.target.value })} onBlur={() => check()} data-testid="gd-entry-date" /></Field>
        <Pick label="Site" value={f.site_id} list={sites.map(s => [s.id, s.name])} onChange={v => pick({ site_id: v })} testId="gd-site" />
        <Pick label="Govt vibhag" value={f.party_id} list={parties.map(p => [p.id, p.name])} onChange={v => set({ party_id: v })} testId="gd-party" />
        <Pick label="Kis cheez ka" value={f.kind} list={Object.entries(kinds)} onChange={v => pick({ kind: v })} testId="gd-kind" />
        <Field label={f.kind === 'other' ? 'Kis cheez ka (zaroori)' : 'Detail (optional)'}>{input('detail', { maxLength: 120, placeholder: 'Mining permit, NOC, building plan...' })}</Field>
        <Field label="Demand / challan no">{input('demand_no', { maxLength: 40 })}</Field>
        <Field label="Rakam (₹)">{input('amount', { type: 'number', min: '0', step: 'any', onBlur: () => check() })}</Field>
        <Field label="Aakhri tareekh (bharne ki)">{input('due_date', { type: 'date', min: f.entry_date })}</Field>
        <div className="sm:col-span-2"><Field label="Remarks">{input('remarks', { maxLength: 500 })}</Field></div>
        {entry && <div className="sm:col-span-2"><Field label="Badalne ki wajah">{input('reason', { maxLength: 300 })}</Field></div>}
      </div>
      <Reminders list={warnings} />
      <p className="rounded-xl bg-slate-50 p-3 text-sm text-slate-700" data-testid="gd-form-total">Demand <b className="text-lg tabular-nums text-slate-900">{formatCurrency(+f.amount || 0)}</b> (yahi bill hai). Kharcha payment par (EMD / security bhi).</p>
      <div className="flex justify-end gap-2 border-t border-slate-100 pt-3">
        <Button type="button" variant="outline" onClick={onClose} data-testid="gd-close">Band karo</Button>
        {can && <Button type="button" onClick={save} disabled={saving || !ok} data-access-permission="finance.bill.create" className="bg-sky-700 text-white hover:bg-sky-800" data-testid="gd-save">
          {saving ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <Save className="mr-1 h-4 w-4" />}{entry ? 'Save · Checking me' : 'Demand banao'}</Button>}
      </div>
    </ReportModal>);
};
