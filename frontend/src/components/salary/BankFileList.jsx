// Salary Phase 2 (B2): every bank file kept: who, when, slips, total, status; download again; "Bank ne pay kiya", Fail, Cancel file.
import React, { useState } from 'react';
import { CheckCircle2, ChevronDown, Download, Loader2, XCircle } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '../ui/dialog';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { PART_LABEL, StatusChip, downloadPart, words } from './BankFileParts';
import { todayIST } from '../../utils/istDate';

const STEPS = {
  paid: { title: 'Bank ne pay kiya', ok: 'Payment darj kariye', tone: 'bg-emerald-600 hover:bg-emerald-700', path: 'paid',
    text: 'Har chuni row ki normal salary payment banegi (wahi accounting, Checking, history aur CA / Tally export).' },
  failed: { title: 'Bank ne pay nahi kiya (Fail)', ok: 'Fail mark kariye', tone: 'bg-rose-600 hover:bg-rose-700', path: 'failed',
    text: 'Yeh slips unpaid rahengi aur nayi file me ja sakti hain.' },
  cancel: { title: 'File cancel kariye', ok: 'Cancel file', tone: 'bg-slate-700 hover:bg-slate-800', path: 'cancel',
    text: 'Wait wali sab slips khul jayengi. File list me rahegi.' },
};

const SettleDialog = ({ api, file, step, onClose, onDone }) => {
  const waiting = file.rows.filter(r => r.status === 'waiting');
  const [picked, setPicked] = useState(new Set(step === 'failed' ? [] : waiting.map(r => r.slip_id)));
  const [form, setForm] = useState({ date: todayIST(), ref: '', reason: '' });
  const [saving, setSaving] = useState(false);
  const info = STEPS[step];
  const body = step === 'paid' ? { payment_date: form.date, bank_ref: form.ref.trim(), ...(picked.size === waiting.length ? {} : { slip_ids: [...picked] }) }
    : step === 'failed' ? { slip_ids: [...picked], reason: form.reason.trim() } : { reason: form.reason.trim() };
  const go = async () => {
    setSaving(true);
    try { const r = await api.post(`/api/salary-v2/bank-files/${file.id}/${info.path}`, body); toast.success(r.data.message); onDone(); }
    catch (e) { toast.error(words(e, 'Nahi ho saka')); } finally { setSaving(false); }
  };
  const toggle = id => setPicked(p => { const n = new Set(p); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const short = step === 'paid' ? form.ref.trim().length < 3 || !picked.size : step === 'failed' ? form.reason.trim().length < 3 || !picked.size : form.reason.trim().length < 3;
  return (
    <Dialog open onOpenChange={open => !open && onClose()}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-lg" style={{ width: 'min(32rem, calc(100vw - 1rem))' }} data-testid={`bank-${step}-dialog`}>
        <DialogHeader><DialogTitle>{info.title} — {file.file_no}</DialogTitle><DialogDescription className="text-xs">{info.text}</DialogDescription></DialogHeader>
        {step === 'paid' && (
          <div className="grid grid-cols-2 gap-2">
            <div><label className="text-xs text-slate-500">Bank ne kab pay kiya</label><Input type="date" entry value={form.date} onChange={e => setForm(f => ({ ...f, date: e.target.value }))} data-testid="bank-paid-date" /></div>
            <div><label className="text-xs text-slate-500">Bank reference *</label><Input value={form.ref} maxLength={60} onChange={e => setForm(f => ({ ...f, ref: e.target.value }))} placeholder="UTR / batch no." data-testid="bank-paid-ref" /></div>
          </div>
        )}
        {step !== 'paid' && <div><label className="text-xs text-slate-500">Wajah *</label><Input value={form.reason} maxLength={200} onChange={e => setForm(f => ({ ...f, reason: e.target.value }))} placeholder="Kyon?" data-testid={`bank-${step}-reason`} /></div>}
        {step !== 'cancel' && (
          <ul className="max-h-64 divide-y divide-slate-100 overflow-y-auto rounded-lg border border-slate-200 text-sm">
            {waiting.map(r => (
              <li key={r.slip_id}><label className="flex items-center gap-2 px-3 py-2">
                <input type="checkbox" className="h-4 w-4 accent-emerald-600" checked={picked.has(r.slip_id)} onChange={() => toggle(r.slip_id)} data-testid={`bank-${step}-pick-${r.slip_id}`} />
                <span className="min-w-0 flex-1 truncate">{r.staff_name} <span className="text-[11px] text-slate-500">{r.account}</span></span><span className="font-semibold">{formatLedgerMoney(r.amount)}</span>
              </label></li>
            ))}
          </ul>
        )}
        <DialogFooter className="gap-2">
          <Button variant="outline" onClick={onClose} data-testid={`bank-${step}-close`}>Wapas</Button>
          <Button onClick={go} disabled={saving || short} className={info.tone} data-access-permission="finance.salary.create" data-testid={`bank-${step}-confirm`}>
            {saving && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}{info.ok}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

const FileRows = ({ file }) => (
  <ul className="divide-y divide-slate-100 border-t border-slate-100 text-xs" data-testid={`bank-file-rows-${file.id}`}>
    {file.rows.map(r => (
      <li key={r.slip_id} className="flex flex-wrap items-center gap-2 px-4 py-2">
        <span className="min-w-0 flex-1 truncate font-medium text-slate-800">{r.staff_name} <span className="text-slate-500">{r.account} · {r.ifsc}</span></span>
        <span className="font-semibold">{formatLedgerMoney(r.amount)}</span><StatusChip status={r.status} testId={`bank-row-status-${file.id}-${r.slip_id}`} />
        {r.fail_reason && <span className="w-full text-rose-700">{r.fail_reason}</span>}
        {r.bank_ref && <span className="w-full text-emerald-700">{r.paid_date} · ref {r.bank_ref}</span>}
      </li>
    ))}
  </ul>
);

const FileCard = ({ api, file, onStep }) => {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState('');
  const get = async part => { setBusy(part); try { await downloadPart(api, file, part); } catch { toast.error('File download nahi hui'); } finally { setBusy(''); } };
  return (
    <article className="rounded-xl border border-slate-200 bg-white" data-testid={`bank-file-${file.id}`}>
      <div className="flex flex-wrap items-center gap-3 px-4 py-3">
        <button type="button" onClick={() => setOpen(v => !v)} aria-expanded={open} className="flex min-w-0 flex-1 items-center gap-2 text-left" data-testid={`bank-file-toggle-${file.id}`}>
          <ChevronDown className={`h-4 w-4 shrink-0 text-slate-400 transition-transform duration-200 ${open ? 'rotate-180' : ''}`} />
          <span className="min-w-0">
            <span className="block break-words text-sm font-bold text-slate-900">{file.file_no} · {file.bank === 'axis' ? 'Axis' : 'SBI'} · {file.month}</span>
            <span className="block truncate text-[11px] text-slate-500">{file.count} slips · {file.created_by_name} · {new Date(file.created_at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })} · {file.company_bank.bank_name} {file.company_bank.account_no}</span>
          </span>
        </button>
        <span className="text-sm font-bold text-slate-900" data-testid={`bank-file-total-${file.id}`}>{formatLedgerMoney(file.total)}</span>
        <StatusChip status={file.status} testId={`bank-file-status-${file.id}`} />
      </div>
      <div className="flex flex-wrap gap-1.5 px-4 pb-3">
        {file.status === 'open' && file.waiting > 0 && file.parts.map(part => (
          <Button key={part} size="sm" variant="outline" className="h-7 text-[11px]" onClick={() => get(part)} disabled={!!busy} data-access-permission="finance.salary.create" data-testid={`bank-file-download-${part}-${file.id}`}>
            {busy === part ? <Loader2 className="mr-1 h-3 w-3 animate-spin" /> : <Download className="mr-1 h-3 w-3" />}{PART_LABEL[part]}
          </Button>
        ))}
        {file.status === 'open' && <>
          <Button size="sm" className="h-7 bg-emerald-600 text-[11px] hover:bg-emerald-700" onClick={() => onStep(file, 'paid')} data-access-permission="finance.salary.create" data-testid={`bank-file-paid-${file.id}`}><CheckCircle2 className="mr-1 h-3 w-3" />Bank ne pay kiya</Button>
          <Button size="sm" variant="ghost" className="h-7 text-[11px] text-rose-700" onClick={() => onStep(file, 'failed')} data-access-permission="finance.salary.create" data-testid={`bank-file-failed-${file.id}`}><XCircle className="mr-1 h-3 w-3" />Fail rows</Button>
          <Button size="sm" variant="ghost" className="h-7 text-[11px] text-slate-600" onClick={() => onStep(file, 'cancel')} data-access-permission="finance.salary.create" data-testid={`bank-file-cancel-${file.id}`}>Cancel file</Button>
        </>}
        <span className="ml-auto self-center text-[11px] text-slate-500">{file.paid} paid · {file.waiting} wait · {file.failed} failed</span>
      </div>
      {open && <FileRows file={file} />}
    </article>
  );
};

export const BankFileList = ({ api, files, onChanged }) => {
  const [step, setStep] = useState(null);
  return (
    <section className="space-y-3" data-testid="bank-file-list">
      <h2 className="text-base font-bold text-slate-900">Bani hui files</h2>
      {!files.length && <p className="rounded-xl border border-dashed border-slate-300 bg-white px-4 py-6 text-center text-sm text-slate-500" data-testid="bank-file-list-empty">Abhi koi bank file nahi.</p>}
      {files.map(f => <FileCard key={f.id} api={api} file={f} onStep={(file, s) => setStep({ file, s })} />)}
      {step && <SettleDialog api={api} file={step.file} step={step.s} onClose={() => setStep(null)} onDone={() => { setStep(null); onChanged(); }} />}
    </section>
  );
};
