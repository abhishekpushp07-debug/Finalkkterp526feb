import React, { useEffect, useState } from 'react';
import { Loader2, Save } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { ReportModal } from '../ReportModal.jsx';
import { RejectedNote } from '../checking/CheckStatusBadge';
import { formatCurrency } from '../../services/api';
import { todayIST } from '../../utils/istDate';
import { errText, fieldClass } from '../labour/lrKit';
import { feeApi } from '../trips/tripKit';
import { Field } from '../trips/usageBooks';

const KEYS = ['entry_date', 'site_id', 'party_id', 'work', 'amount', 'gst_percent', 'tds_percent', 'party_bill_no', 'remarks'];
const blank = () => ({ entry_date: todayIST(), site_id: '', party_id: '', work: '', amount: '', gst_percent: '18', tds_percent: '10', party_bill_no: '', remarks: '', reason: '' });
const fromEntry = e => ({ entry_date: e.bill_date, site_id: e.site_id, party_id: e.party_id, work: e.fee_work || '', amount: String(e.subtotal),
  gst_percent: String(e.gst_percent ?? 0), tds_percent: String(e.fee_tds_percent ?? 0), party_bill_no: e.supplier_invoice_no || '', remarks: e.remarks || '', reason: '' });
const money = n => Math.round((+n || 0) * 100) / 100;

const Pick = ({ label, value, list, onChange, testId }) => (
  <Field label={label}><select className={fieldClass} value={value} onChange={e => onChange(e.target.value)} data-testid={testId}>
    <option value="">Chuniye</option>{list.map(x => <option key={x.id} value={x.id}>{x.name}</option>)}</select></Field>
);

// One fee entry: it is the consultant's bill itself (Checking like every bill). TDS is cut at payment ('Payment + TDS').
export const FeeForm = ({ open, entry, parties, sites, rights, onClose, onSaved }) => {
  const [f, setF] = useState(blank);
  const [saving, setSaving] = useState(false);
  useEffect(() => { if (open) setF(entry ? fromEntry(entry) : blank()); }, [open, entry]);
  const set = v => setF(x => ({ ...x, ...v }));
  const gst = money(f.amount * f.gst_percent / 100);
  const tds = money(f.amount * f.tds_percent / 100);
  const ok = f.site_id && f.party_id && f.work.trim() && +f.amount > 0 && (!entry || f.reason.trim().length >= 3);
  const save = async () => {
    setSaving(true);
    try {
      const body = { ...Object.fromEntries(KEYS.map(k => [k, f[k]])), amount: +f.amount, gst_percent: +f.gst_percent || 0, tds_percent: +f.tds_percent || 0, reason: f.reason };
      const res = await feeApi.save(body, entry?.id);
      toast.success(res.message); onSaved();
    } catch (e) { toast.error(errText(e, 'Fee entry save nahi hui')); } finally { setSaving(false); }
  };
  const input = (k, props) => <input className={fieldClass} value={f[k]} onChange={e => set({ [k]: e.target.value })} data-testid={`fe-${k.replaceAll('_', '-')}`} {...props} />;
  const can = entry ? rights.edit && rights.bill : rights.create && rights.bill;
  return (
    <ReportModal open={open} onClose={onClose} size="lg" testId="fe-form-modal" subtitle="Fee Register" title={entry ? `${entry.bill_no} · fee entry` : 'Nayi fee entry'}>
      {entry && <RejectedNote status={entry.checked_status} testId="fe-rejected-note" fix="Edit (Save) karke" />}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <Field label="Tareekh"><Input type="date" entry className={fieldClass} value={f.entry_date} onChange={e => set({ entry_date: e.target.value })} data-testid="fe-entry-date" /></Field>
        <Pick label="Site" value={f.site_id} list={sites} onChange={v => set({ site_id: v })} testId="fe-site" />
        <Pick label="Consultant" value={f.party_id} list={parties} onChange={v => set({ party_id: v })} testId="fe-party" />
        <Field label="Consultant ka bill no (optional)">{input('party_bill_no', { maxLength: 40 })}</Field>
        <div className="sm:col-span-2"><Field label="Kaam / stage / visit">{input('work', { maxLength: 120, placeholder: 'Structure drawing stage 2, site visit 3 Dec' })}</Field></div>
        <Field label="Fees ki rakam (₹, GST se pehle)">{input('amount', { type: 'number', min: '0', step: 'any' })}</Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="GST %">{input('gst_percent', { type: 'number', min: '0', max: '28', step: 'any' })}</Field>
          <Field label="TDS %">{input('tds_percent', { type: 'number', min: '0', max: '30', step: 'any' })}</Field>
        </div>
        <div className="sm:col-span-2"><Field label="Remarks">{input('remarks', { maxLength: 500 })}</Field></div>
        {entry && <div className="sm:col-span-2"><Field label="Badalne ki wajah">{input('reason', { maxLength: 300 })}</Field></div>}
      </div>
      <div className="space-y-1 rounded-xl bg-slate-50 p-3 text-sm text-slate-700" data-testid="fe-form-total">
        <p>Fees {formatCurrency(money(f.amount))} + GST {formatCurrency(gst)} = <b className="text-lg tabular-nums text-slate-900">{formatCurrency(money(+f.amount + gst))}</b> (yahi bill hai)</p>
        {tds > 0 && <p className="text-slate-500" data-testid="fe-form-tds">TDS {formatCurrency(tds)} payment par katega ('Payment + TDS'); kharcha payment par.</p>}
      </div>
      <div className="flex justify-end gap-2 border-t border-slate-100 pt-3">
        <Button type="button" variant="outline" onClick={onClose} data-testid="fe-close">Band karo</Button>
        {can && <Button type="button" onClick={save} disabled={saving || !ok} data-access-permission="finance.bill.create" className="bg-sky-700 text-white hover:bg-sky-800" data-testid="fe-save">
          {saving ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <Save className="mr-1 h-4 w-4" />}{entry ? 'Save · Checking me' : 'Fee entry banao'}</Button>}
      </div>
    </ReportModal>);
};
