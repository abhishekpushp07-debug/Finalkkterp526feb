import React, { useState } from 'react';
import { Ban, Edit2, Loader2, RotateCcw } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter } from '../ui/dialog';
import { FIT_DIALOG, FIT_FOOTER } from './SalaryPayParts';

const STEPS = {
  cancel: { path: 'cancel', title: 'Slip cancel kariye', ok: 'Cancel slip', tone: 'bg-red-600 hover:bg-red-700',
    text: 'Slip delete nahi hoti: history me rahegi, kisi total me nahi ginegi, aur raat ka kaam ise dobara nahi banayega. Zarurat ho to baad me "Make again".' },
  again: { path: 'make-again', title: 'Slip dobara banaiye', ok: 'Make again', tone: 'bg-emerald-600 hover:bg-emerald-700',
    text: 'Staff Master ki abhi ki salary se is mahine ki nayi slip banegi (unchecked, Checking me jayegi). Purani slip ke Bonus, Penalty, Overtime aur naam wali lines saath aayengi. Cancel hui slip history me rahegi.' },
};

export const editableSlip = s => !s.cancelled && !(s.payment_status === 'paid' && s.paid_amount > 0) && !s.is_locked && !s.bank_file_wait;
const cancellable = s => !s.cancelled && !s.is_locked && !(s.paid_amount > 0) && !s.bank_file_wait;
export const slipStateWord = s => (s.cancelled ? 'Cancelled' : 'Rejected');

const ReasonDialog = ({ api, slip, step, onClose, onDone }) => {
  const [reason, setReason] = useState('');
  const [saving, setSaving] = useState(false);
  const info = STEPS[step];
  const go = async () => {
    if (reason.trim().length < 3) { toast.error('Wajah likhiye'); return; }
    setSaving(true);
    try {
      const r = await api.post(`/api/salary-v2/slips/${slip.id}/${info.path}`, { reason: reason.trim() });
      toast.success(r.data.message);
      onDone();
    } catch (e) { toast.error(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Nahi ho saka'); }
    finally { setSaving(false); }
  };
  return (
    <Dialog open onOpenChange={open => !open && onClose()}>
      <DialogContent data-testid={`slip-${step}-dialog`} className={`sm:max-w-md ${FIT_DIALOG}`} style={{ width: 'min(28rem, calc(100vw - 1rem))' }}>
        <DialogHeader><DialogTitle>{info.title} — {slip.staff_name} · {slip.month}</DialogTitle>
          <DialogDescription className="text-xs">{info.text}</DialogDescription></DialogHeader>
        <div><label className="text-xs text-slate-500">Wajah *</label>
          <Input value={reason} maxLength={500} onChange={e => setReason(e.target.value)} placeholder="Kyon?" data-testid={`slip-${step}-reason`} /></div>
        <DialogFooter className={FIT_FOOTER}>
          <Button variant="outline" onClick={onClose} data-testid={`slip-${step}-close`}>Wapas</Button>
          <Button onClick={go} disabled={saving} className={info.tone} data-access-permission="finance.salary.edit" data-testid={`slip-${step}-confirm`}>
            {saving && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}{info.ok}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// Plan 12 Dec B1: haazri changed after the slip was made. The slip never changes by itself; one tap makes it again from today's haazri.
const HaazriChanged = ({ api, slip, onDone, prefix }) => {
  const [saving, setSaving] = useState(false);
  const now = slip.haazri_changed;
  const again = async () => {
    setSaving(true);
    try { const r = await api.post(`/api/salary-v2/slips/${slip.id}/haazri-again`, {}); toast.success(r.data.message); onDone(); }
    catch (e) { toast.error(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Nahi ho saka'); }
    finally { setSaving(false); }
  };
  return (
    <span className="flex w-full flex-wrap items-center gap-1 rounded-md bg-amber-50 px-2 py-1 text-[11px] text-amber-900" data-testid={`${prefix}haazri-changed-${slip.id}`}>
      Haazri badli: slip {slip.haazri.days} din, ab {now.days} din
      {!(slip.paid_amount > 0) && !slip.is_locked && !slip.bank_file_wait && (
        <Button size="sm" variant="ghost" className="h-6 px-2 text-[11px] font-semibold text-emerald-700" onClick={again} disabled={saving} data-access-permission="finance.salary.edit" data-testid={`${prefix}haazri-again-${slip.id}`}>
          {saving ? <Loader2 className="mr-1 h-3 w-3 animate-spin" /> : <RotateCcw className="mr-1 h-3 w-3" />}Make again
        </Button>
      )}
    </span>
  );
};

// Edit slip / Cancel slip / Make again on one slip row (phone and laptop lists).
export const SlipActions = ({ api, slip, onEdit, onDone, prefix = '' }) => {
  const [step, setStep] = useState(null);
  const btn = 'h-7 px-2 text-xs';
  return (
    <span className="inline-flex flex-wrap gap-1">
      {editableSlip(slip) && <Button size="sm" variant="ghost" className={`${btn} text-amber-700`} onClick={() => onEdit(slip)} data-access-permission="finance.salary.edit" data-testid={`${prefix}edit-slip-${slip.id}`}><Edit2 className="mr-1 h-3 w-3" />Edit slip</Button>}
      {cancellable(slip) && <Button size="sm" variant="ghost" className={`${btn} text-red-600`} onClick={() => setStep('cancel')} data-access-permission="finance.salary.edit" data-testid={`${prefix}cancel-slip-${slip.id}`}><Ban className="mr-1 h-3 w-3" />Cancel slip</Button>}
      {slip.cancelled && <Button size="sm" variant="ghost" className={`${btn} text-emerald-700`} onClick={() => setStep('again')} data-access-permission="finance.salary.edit" data-testid={`${prefix}make-again-${slip.id}`}><RotateCcw className="mr-1 h-3 w-3" />Make again</Button>}
      {slip.bank_file_wait && <span className="inline-flex items-center rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800" data-testid={`${prefix}slip-bank-wait-${slip.id}`}>Bank file {slip.bank_file_wait} me — wait</span>}
      {slip.haazri_changed && <HaazriChanged api={api} slip={slip} onDone={onDone} prefix={prefix} />}
      {step && <ReasonDialog api={api} slip={slip} step={step} onClose={() => setStep(null)} onDone={() => { setStep(null); onDone(); }} />}
    </span>
  );
};
