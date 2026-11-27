import React, { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Loader2, RotateCcw, Undo2, XCircle } from 'lucide-react';
import api from '../../services/managedAxios';
import { errorMessage } from '../../services/fileDownload';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '../ui/dialog';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { fmtCount, fmtWhen } from './backupFormat';

const STEPS = ['Saving a safety copy of today’s data', 'Putting back bills, payments, stock, salary, loans & masters', 'Counting every record and re-checking'];

const Stepper = ({ step, done }) => (
  <ol className="space-y-3" data-testid="restore-progress-stepper">
    {STEPS.map((label, i) => {
      const state = done || i < step ? 'done' : i === step ? 'active' : 'wait';
      return (
        <li key={label} className="flex items-center gap-3 text-sm" data-testid={`restore-step-${i + 1}`} data-state={state}>
          {state === 'done' ? <CheckCircle2 className="h-5 w-5 text-emerald-600" /> : state === 'active' ? <Loader2 className="h-5 w-5 animate-spin text-teal-600" /> : <span className="h-5 w-5 rounded-full border-2 border-slate-200" />}
          <span className={state === 'wait' ? 'text-slate-400' : 'font-semibold text-slate-800'}>{i + 1}. {label}</span>
        </li>
      );
    })}
  </ol>
);

const Result = ({ result, onUndo, onClose }) => (
  <div className="space-y-4" data-testid="restore-result">
    <div className={`rounded-xl border px-4 py-3 ${result.check_passed ? 'border-emerald-200 bg-emerald-50 text-emerald-900' : 'border-amber-200 bg-amber-50 text-amber-900'}`}>
      <p className="flex items-center gap-2 font-extrabold" data-testid="restore-result-title"><CheckCircle2 className="h-5 w-5" />Restored · {fmtCount(result.records_restored)} entries put back</p>
      <p className="mt-1 text-xs">Backup of {fmtWhen(result.restored_from.created_at)} is now your live data (opened from {result.opened_from} copy). Logins, roles, designations and history were kept as they are, so they are not in this count. {result.check_passed ? `Every list was read back: same records and same money (₹${Number(result.money_now ?? 0).toLocaleString('en-IN')}) as in the backup ✓` : `Differs from the backup for: ${result.mismatch.join(', ')}`}</p>
      <p className="mt-1 text-xs">Safety copy of the data before this restore: {fmtWhen(result.safety_backup.created_at)}.</p>
    </div>
    <div className="flex flex-wrap justify-end gap-2">
      <Button variant="outline" onClick={() => onUndo(result.safety_backup)} data-testid="restore-undo-btn"><Undo2 className="mr-2 h-4 w-4" />Undo restore</Button>
      <Button variant="outline" onClick={() => window.location.reload()} data-testid="restore-reload-btn">Reload app</Button>
      <Button onClick={onClose} data-testid="restore-done-btn" className="bg-teal-700 text-white hover:bg-teal-800">Done</Button>
    </div>
  </div>
);

export const RestoreDialog = ({ target, onClose, onRestored, onUndo }) => {
  const [text, setText] = useState('');
  const [phase, setPhase] = useState('confirm');
  const [step, setStep] = useState(0);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const backup = target?.backup;
  useEffect(() => { setText(''); setPhase('confirm'); setStep(0); setResult(null); setError(''); }, [backup?.id]);
  useEffect(() => {
    if (phase !== 'running') return undefined;
    const timers = [setTimeout(() => setStep(1), 1400), setTimeout(() => setStep(2), 2800)];
    return () => timers.forEach(clearTimeout);
  }, [phase]);
  const restore = async () => {
    setPhase('running'); setStep(0); setError('');
    try {
      const r = await api.post(`/api/admin/backups/${backup.id}/restore`, { confirm_text: 'RESTORE' }, { timeout: 900000 });
      setResult(r.data); setPhase('done'); onRestored(r.data);
    } catch (e) { setError(await errorMessage(e, 'Restore could not be completed; your data was not changed')); setPhase('error'); }
  };
  const busy = phase === 'running';
  return (
    <Dialog open={!!backup} onOpenChange={open => !open && !busy && onClose()}>
      <DialogContent className="max-h-[92vh] overflow-y-auto sm:max-w-lg" data-testid="backup-restore-confirmation-modal">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">{target?.undo ? <Undo2 className="h-5 w-5 text-amber-600" /> : <RotateCcw className="h-5 w-5 text-rose-600" />}{target?.undo ? 'Undo the last restore' : 'Restore this backup'}</DialogTitle>
          <DialogDescription>{backup && `${backup.kind_label} backup of ${fmtWhen(backup.created_at)} · ${fmtCount(backup.total_records)} records`}</DialogDescription>
        </DialogHeader>
        {phase === 'confirm' && <div className="space-y-4">
          <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900" data-testid="restore-safety-notice">
            <p className="flex items-center gap-2 font-bold"><AlertTriangle className="h-4 w-4" />What will happen</p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs">
              <li>First, a fresh safety copy of today’s live data is saved — you can undo with one tap.</li>
              <li>All entries (bills, payments, receipts, stock, salary, loans, FD/BG, P2, masters, openings) become exactly as in this backup.</li>
              <li>Logins, roles & permissions, designations and history (audit log) are kept as they are now.</li>
            </ul>
          </div>
          <label className="block text-sm font-semibold text-slate-800" htmlFor="restore-confirm">Type <span className="font-mono text-rose-700">RESTORE</span> to continue</label>
          <Input id="restore-confirm" value={text} onChange={e => setText(e.target.value.toUpperCase())} autoComplete="off" placeholder="RESTORE" data-testid="restore-confirmation-input" />
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={onClose} data-testid="restore-cancel-btn">Cancel</Button>
            <Button onClick={restore} disabled={text !== 'RESTORE'} data-testid="restore-confirm-btn" className="bg-rose-600 text-white hover:bg-rose-700">{target?.undo ? 'Undo now' : 'Restore now'}</Button>
          </div>
        </div>}
        {(busy || phase === 'done') && <Stepper step={step} done={phase === 'done'} />}
        {phase === 'done' && result && <Result result={result} onUndo={onUndo} onClose={onClose} />}
        {phase === 'error' && <div className="space-y-3">
          <p className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-900" data-testid="restore-error"><XCircle className="mt-0.5 h-4 w-4 shrink-0" />{error}</p>
          <div className="flex justify-end"><Button variant="outline" onClick={onClose} data-testid="restore-error-close-btn">Close</Button></div>
        </div>}
      </DialogContent>
    </Dialog>
  );
};
