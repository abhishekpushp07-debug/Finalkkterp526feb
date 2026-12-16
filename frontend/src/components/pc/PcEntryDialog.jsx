import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, Flag, Loader2, Pencil, RotateCcw, XCircle } from 'lucide-react';
import { toast } from 'sonner';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '../ui/dialog';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { formatCurrency, formatDate } from '../../services/api';
import { FIRST_NOTE, MAKER_NOTE, firstOpinionText } from '../../services/makerChecker';
import { EntryDocuments } from '../documents/EntryDocuments';
import { cashText, errText, KindChip, PC, pcApi, StatusChip } from './pcKit';
import { todayIST } from '../../utils/istDate';

const today = () => todayIST();
const Field = ({ label, children, wide }) => (
  <div className={`rounded-lg bg-slate-50 px-3 py-2 ${wide ? 'sm:col-span-2' : ''}`}>
    <p className="text-[10px] font-bold uppercase tracking-wide text-slate-400">{label}</p>
    <p className="break-words text-sm font-semibold text-slate-900">{children || '—'}</p>
  </div>
);
const ActionBtn = ({ tone, icon: Icon, children, ...props }) => (
  <button type="button" {...props} className={`inline-flex h-10 items-center justify-center gap-1.5 rounded-lg border px-3 text-sm font-bold transition-colors disabled:opacity-50 ${tone}`}>
    <Icon className="h-4 w-4" />{children}
  </button>
);

// One window for a PC entry: poori detail, phir Check (pass / reject / flag), Badlo ya Reverse — jo haq ho wahi button.
export const PcEntryDialog = ({ entry, isMine, onClose, onChanged }) => {
  const navigate = useNavigate();
  const [mode, setMode] = useState(null); // null | reject | flag | reverse
  const [text, setText] = useState('');
  const [date, setDate] = useState(today());
  const [busy, setBusy] = useState(false);
  useEffect(() => { setMode(null); setText(''); setDate(today()); }, [entry?.id]);
  if (!entry) return null;
  const waiting = entry.checked_status === 'flagged';

  const run = async (call, fallback) => {
    setBusy(true);
    try { const res = await call(); toast.success(res.message); onChanged(); }
    catch (e) { toast.error(errText(e, fallback)); }
    finally { setBusy(false); }
  };
  const check = status => {
    if (status !== 'checked' && text.trim().length < 3) { toast.error('Wajah likhiye (kam se kam 3 akshar)'); return; }
    run(() => pcApi.check(entry.id, { status, comment: text.trim() }), 'Check nahi hua');
  };
  const reverse = () => {
    if (text.trim().length < 3) { toast.error('Reverse karne ki wajah likhiye'); return; }
    run(() => pcApi.reverse(entry.id, { reason: text.trim(), date }), 'Reverse nahi hua');
  };
  const open = next => { setMode(mode === next ? null : next); setText(''); };

  return (
    <Dialog open onOpenChange={v => { if (!v) onClose(); }}>
      <DialogContent data-testid="pc-entry-dialog" className="max-h-[92vh] max-w-xl overflow-y-auto">
        <DialogTitle className="flex flex-wrap items-center gap-2 pr-16"><span data-testid="pc-entry-dialog-no">{entry.pc_no}</span><StatusChip status={entry.checked_status} testId="pc-entry-dialog-status" /><KindChip entry={entry} /></DialogTitle>
        <DialogDescription>{entry.counted === false ? 'Reject hui entry kisi total me nahi ginti.' : 'Yeh entry site ke PC tab me gini ja rahi hai.'}</DialogDescription>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2" data-testid="pc-entry-dialog-fields">
          <Field label="Site">{entry.site_name}</Field>
          <Field label="Person (Govt Officer)">{entry.officer_name}</Field>
          <Field label="Date">{formatDate(entry.pc_date)}</Field>
          <Field label="Amount"><span className={entry.amount < 0 ? 'text-rose-700' : ''}>{formatCurrency(entry.amount)}</span> · {cashText(entry.is_cash)}</Field>
          <Field label="Given by">{entry.given_by}</Field>
          <Field label="Paid from"><span data-testid="pc-entry-dialog-paid-from">{entry.factory_cash ? 'Factory Cash Wallet' : 'Sirf record (koi wallet nahi kata)'}</span></Field>
          <Field label="Kisne bhari">{entry.updated_by_name || entry.created_by_name}</Field>
          <Field label="Remarks" wide>{entry.remarks}</Field>
          {entry.checker_comment && <Field label="Checker ka note" wide>{entry.checker_comment}</Field>}
          {waiting ? <Field label={`2nd Opinion · 1st: ${firstOpinionText(entry)}`} wide><span data-testid="pc-entry-first-opinion">{entry.flag_reason}</span></Field>
            : entry.flag_reason && <Field label="Flag ki wajah" wide>{entry.flag_reason}</Field>}
          {entry.edit_reason && <Field label={`Badli gayi (${entry.edits?.length || 1} baar) · aakhri wajah`} wide>{entry.edit_reason}</Field>}
          {entry.reversal_reason && <Field label="Reverse ki wajah" wide>{entry.reversal_reason}</Field>}
        </div>

        <div data-testid="pc-entry-photos"><EntryDocuments module="pc_entries" entityId={entry.id} compact title="Parchi / Photos" /></div>

        {mode && (
          <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3" data-testid={`pc-entry-${mode}-box`}>
            {mode === 'reverse' && <label className="block text-xs font-semibold text-slate-600">Reverse ki tareekh
              <Input type="date" entry min={entry.pc_date} max={today()} value={date} onChange={e => setDate(e.target.value)} className="mt-1 bg-white" data-testid="pc-reverse-date" /></label>}
            <Textarea rows={2} value={text} onChange={e => setText(e.target.value)} className="bg-white" data-testid="pc-entry-reason"
              placeholder={mode === 'reverse' ? 'Reverse ki wajah, jaise: galat site chuni thi' : mode === 'reject' ? (waiting ? 'Final reject ki wajah' : 'Reject ki wajah (2nd Opinion me jayega)') : 'Flag ki wajah'} />
            {mode === 'reverse' && <p className="text-xs text-slate-500">Ek minus entry banegi; purani entry itihaas me jyon-ki-tyon rahegi.</p>}
          </div>
        )}

        {entry.first_mine && <p className="rounded-lg bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-800" data-testid="pc-entry-first-note">{FIRST_NOTE}</p>}
        {isMine && entry.checked_status !== 'checked' && <p className="rounded-lg bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-800" data-testid="pc-entry-maker-note">{MAKER_NOTE}</p>}
        <div className="flex flex-wrap justify-end gap-2" data-testid="pc-entry-dialog-actions">
          {busy && <Loader2 className="h-5 w-5 animate-spin self-center text-slate-400" />}
          {entry.can_edit && !mode && <ActionBtn icon={Pencil} tone="border-indigo-200 bg-indigo-50 text-indigo-700 hover:bg-indigo-100" data-access-permission={PC.edit} disabled={busy}
            onClick={() => navigate(`/pc/${entry.id}/edit`)} data-testid="pc-entry-edit">Badlo</ActionBtn>}
          {entry.can_reverse && (!mode || mode === 'reverse') && <ActionBtn icon={RotateCcw} tone="border-rose-200 bg-white text-rose-700 hover:bg-rose-50" data-access-permission={PC.edit} disabled={busy}
            onClick={() => (mode === 'reverse' ? reverse() : open('reverse'))} data-testid="pc-entry-reverse">{mode === 'reverse' ? 'Pakka reverse karo' : 'Reverse'}</ActionBtn>}
          {entry.can_check && !waiting && (!mode || mode === 'flag') && <ActionBtn icon={Flag} tone="border-amber-300 bg-amber-50 text-amber-800 hover:bg-amber-100" data-access-permission={PC.approve} disabled={busy}
            onClick={() => (mode === 'flag' ? check('flagged') : open('flag'))} data-testid="pc-entry-flag">{mode === 'flag' ? 'Pakka flag karo' : 'Flag'}</ActionBtn>}
          {entry.can_check && (!mode || mode === 'reject') && <ActionBtn icon={XCircle} tone="border-rose-300 bg-rose-50 text-rose-700 hover:bg-rose-100" data-access-permission={PC.approve} disabled={busy}
            onClick={() => (mode === 'reject' ? check('rejected') : open('reject'))} data-testid="pc-entry-reject">{mode === 'reject' ? (waiting ? 'Pakka final reject karo' : 'Pakka reject karo') : (waiting ? 'Final reject' : 'Reject')}</ActionBtn>}
          {entry.can_check && !mode && <ActionBtn icon={CheckCircle2} tone="border-emerald-600 bg-emerald-600 text-white hover:bg-emerald-700" data-access-permission={PC.approve} disabled={busy}
            onClick={() => check('checked')} data-testid="pc-entry-pass">Pass</ActionBtn>}
          {mode && <button type="button" onClick={() => setMode(null)} className="h-10 rounded-lg px-3 text-sm font-semibold text-slate-600 hover:bg-slate-100" data-testid="pc-entry-mode-cancel">Wapas</button>}
        </div>
      </DialogContent>
    </Dialog>
  );
};
