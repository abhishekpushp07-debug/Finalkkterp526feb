import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Loader2, Save } from 'lucide-react';
import { toast } from 'sonner';
import { ReportModal } from '../../ReportModal';
import { Button } from '../../ui/button';
import { Input } from '../../ui/input';
import { errText, fieldClass } from '../lrKit';
import { BillEntriesPick } from './BillEntriesPick';
import { BillFixedPick, partKey } from './BillFixedPick';
import { BillKatautiFields, fromKatauti, katautiBody } from './BillKatautiFields';
import { BillRetentionFields, blankRetention, fromRetention, retentionBody } from './BillRetentionFields';
import { BillSummary } from './BillSummary';
import { billApi, today } from './scKit';

const Field = ({ label, children }) => <label className="block text-xs font-bold text-slate-600">{label}{children}</label>;
const blankHead = () => ({ bill_date: today(), due_date: '', contractor_bill_no: '', remarks: '', gst_percent: '', reason: '' });

const fromBill = b => ({
  head: { bill_date: b.bill_date, due_date: b.due_date || '', contractor_bill_no: b.supplier_invoice_no || '', remarks: b.remarks || '', gst_percent: b.gst_percent ? String(b.gst_percent) : '', reason: '' },
  picked: new Set(b.register_entry_ids || []),
  parts: Object.fromEntries((b.sc_parts || []).map(p => [partKey(p.theka_id, p.milestone_id), String(p.amount)])),
  katauti: (b.sc_katauti || []).map(fromKatauti), retention: fromRetention(b.sc_retention),
});

// Subcontract bill (S5 + S6): one contractor at one site; entries + Fixed milestone / kist + optional katauti, GST, retention.
// target: { siteId, partyId, partyName, siteName, dealId, dealName, billId? } — one bill = one deal (C2); billId = edit (reason needed, back to Checking).
export const ScBillDialog = ({ target, onClose, onSaved }) => {
  const [data, setData] = useState(null);
  const [head, setHead] = useState(blankHead());
  const [picked, setPicked] = useState(new Set());
  const [parts, setParts] = useState({});
  const [katauti, setKatauti] = useState([]);
  const [retention, setRetention] = useState(blankRetention());
  const [preview, setPreview] = useState({ totals: null, error: '', busy: false });
  const [busy, setBusy] = useState(false);
  const timer = useRef(null);
  const billId = target?.billId;
  useEffect(() => {
    if (!target) return;
    setData(null); setPreview({ totals: null, error: '', busy: false });
    const start = billId ? billApi.bill(billId).then(fromBill) : Promise.resolve({ head: blankHead(), picked: new Set(), parts: {}, katauti: [], retention: blankRetention() });
    Promise.all([billApi.billable(target.siteId, target.partyId, billId, target.dealId), start]).then(([d, s]) => {
      setData(d); setHead(s.head); setPicked(s.picked); setParts(s.parts); setKatauti(s.katauti); setRetention(s.retention);
    }).catch(e => { toast.error(errText(e, 'Bill ka data load nahi hua')); onClose(); });
  }, [target, billId, onClose]);
  const body = useMemo(() => ({
    site_id: target?.siteId, party_id: target?.partyId, deal_id: target?.dealId || null, bill_date: head.bill_date, due_date: head.due_date || null, contractor_bill_no: head.contractor_bill_no,
    remarks: head.remarks.trim() ? head.remarks : null, gst_percent: Number(head.gst_percent) || 0, entry_ids: [...picked],
    parts: Object.entries(parts).filter(([, v]) => Number(v) > 0).map(([k, v]) => { const [theka_id, m] = k.split(':'); return { theka_id, milestone_id: m === 'kist' ? null : m, amount: Number(v) }; }),
    katauti: katauti.map(katautiBody), retention: retentionBody(retention), reason: head.reason,
  }), [target, head, picked, parts, katauti, retention]);
  useEffect(() => {
    if (!data) return undefined;
    clearTimeout(timer.current);
    if (!body.entry_ids.length && !body.parts.length) { setPreview({ totals: null, error: '', busy: false }); return undefined; }
    setPreview(p => ({ ...p, busy: true }));
    timer.current = setTimeout(() => billApi.preview(body, billId).then(t => setPreview({ totals: t, error: '', busy: false }))
      .catch(e => setPreview({ totals: null, error: errText(e, 'Hisaab nahi bana'), busy: false })), 400);
    return () => clearTimeout(timer.current);
  }, [body, data, billId]);
  const thekas = useMemo(() => (data?.thekas || [])
    .filter(t => t.entries.length || t.id === target?.thekaId || Object.keys(parts).some(k => k.startsWith(`${t.id}:`))
      || (t.fixed && (t.fixed.kist.left > 0 || t.fixed.milestones.some(m => m.left > 0))))
    .sort((a, b) => (b.id === target?.thekaId) - (a.id === target?.thekaId)), [data, target, parts]);
  const toggle = id => setPicked(p => { const n = new Set(p); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const pickAll = (ids, on) => setPicked(p => { const n = new Set(p); ids.forEach(id => (on ? n.add(id) : n.delete(id))); return n; });
  const save = async () => {
    setBusy(true);
    try { const res = await billApi.save(body, billId); toast.success(res.message); onSaved(res.bill); }
    catch (e) { toast.error(errText(e, 'Bill save nahi hua')); } finally { setBusy(false); }
  };
  const ready = preview.totals && !preview.error && !preview.busy && (!billId || head.reason.trim().length >= 3);
  return (
    <ReportModal open={Boolean(target)} onClose={onClose} title={billId ? 'Subcontract bill badlo' : 'Subcontract bill'} subtitle={`${target?.partyName || ''} · ${target?.siteName || ''}${target?.dealName ? ` · Deal: ${target.dealName}` : ''}`} size="xl" testId="scb-modal">
      {!data ? <div className="p-10 text-center"><Loader2 className="mx-auto h-5 w-5 animate-spin" /></div> : (
        <div className="space-y-4 overflow-y-auto p-5">
          <div className="grid gap-3 sm:grid-cols-4">
            <Field label="Bill ki tareekh"><Input type="date" entry className={fieldClass} value={head.bill_date} max={today()} onChange={e => setHead({ ...head, bill_date: e.target.value })} data-testid="scb-bill-date" /></Field>
            <Field label="Due date (optional)"><input type="date" className={fieldClass} value={head.due_date} onChange={e => setHead({ ...head, due_date: e.target.value })} data-testid="scb-due-date" /></Field>
            <Field label="Subcontractor ka bill no (optional)"><input className={fieldClass} maxLength={60} value={head.contractor_bill_no} onChange={e => setHead({ ...head, contractor_bill_no: e.target.value })} data-testid="scb-contractor-no" /></Field>
            <Field label="GST % (optional)"><input className={fieldClass} inputMode="decimal" placeholder="0" value={head.gst_percent} onChange={e => setHead({ ...head, gst_percent: e.target.value })} data-testid="scb-gst" /></Field>
          </div>
          {!thekas.length && <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-600" data-testid="scb-nothing">Is deal me bill ke liye kuch baaki nahi.</p>}
          {thekas.map(t => (
            <section key={t.id} className="space-y-2 rounded-xl border border-slate-200 p-3" data-testid={`scb-theka-${t.id}`}>
              <p className="text-sm font-black text-slate-900">{t.work_name}{t.status !== 'active' && <span className="ml-2 text-xs font-semibold text-slate-500">(subcontract band)</span>}</p>
              <BillEntriesPick theka={t} picked={picked} onToggle={toggle} onAll={pickAll} />
              <BillFixedPick theka={t} parts={parts} onChange={setParts} />
            </section>
          ))}
          <div className="space-y-2"><p className="text-sm font-bold text-slate-800">Katauti <span className="font-normal text-slate-500">(optional)</span></p><BillKatautiFields rows={katauti} onChange={setKatauti} /></div>
          <div className="space-y-2"><p className="text-sm font-bold text-slate-800">Retention <span className="font-normal text-slate-500">(optional: %, rakam ya dono)</span></p><BillRetentionFields value={retention} onChange={setRetention} held={preview.totals?.retention} /></div>
          <Field label="Remarks (optional)"><input className={fieldClass} maxLength={500} value={head.remarks} onChange={e => setHead({ ...head, remarks: e.target.value })} data-testid="scb-remarks" /></Field>
          {billId && <Field label="Badlaav ki wajah (zaroori; bill dobara Checking me jayega)"><input className={fieldClass} maxLength={300} value={head.reason} onChange={e => setHead({ ...head, reason: e.target.value })} data-testid="scb-reason" /></Field>}
          <BillSummary totals={preview.totals} error={preview.error} busy={preview.busy} />
          <div className="flex justify-end gap-2 border-t border-slate-200 pt-4">
            <Button type="button" variant="outline" onClick={onClose} data-testid="scb-close">Wapas</Button>
            <Button type="button" onClick={save} disabled={busy || !ready} className="bg-emerald-700 text-white hover:bg-emerald-800" data-testid="scb-save">
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <><Save className="mr-1 h-4 w-4" />{billId ? 'Bill badlo' : 'Bill banao'}</>}</Button>
          </div>
        </div>
      )}
    </ReportModal>);
};
