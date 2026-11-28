import React, { useEffect, useState } from 'react';
import { AlertTriangle, CameraOff, Check, Loader2, PenLine, PiggyBank, Power, RotateCcw } from 'lucide-react';
import api from '../../services/managedAxios';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '../ui/dialog';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { ProofCard } from './ProofCard';
import { apiError, fmtBytes, fmtCount, fmtDay, fmtNumber } from './siteFormat';

const RULES = [
  [PiggyBank, 'Accounts stay exactly as they are', 'Every bill, payment and ledger of this site keeps counting in every report and total.'],
  [PenLine, 'Ledger becomes view only', 'No new entry and no change can be saved on this site. Everything already entered stays open to read, check and download. Reactivate the site to enter again.'],
  [CameraOff, 'No new photos', 'Photos cannot be added to entries of an inactive site. Reactivate the site to add photos again.'],
];

const Fact = ({ label, value, testId }) => (
  <div className="min-w-0 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
    <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
    <p className="truncate text-base font-black tabular-nums text-slate-900" data-testid={testId}>{value}</p>
  </div>
);

const PhotoFate = ({ check }) => {
  const { count, bytes } = check.facts.photos;
  if (!check.photo_switch_on) return <p className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-600" data-testid="site-check-photos-kept">Photos stay as they are: photo delete is switched off for this company.</p>;
  const day = new Date(Date.now() + check.photo_days * 86400000);
  return (
    <div className="space-y-1 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2.5 text-amber-900" data-testid="site-check-photos-fate">
      <p className="text-sm font-bold">{fmtCount(count)} photos · {fmtBytes(bytes)} will be deleted for ever on {fmtDay(day)}.</p>
      <p className="text-xs">Restore photos stops this any time in these {check.photo_days} days. A deleted photo cannot come back, not even from a backup.</p>
      {check.facts.unchecked > 0 && <p className="text-xs font-semibold" data-testid="site-check-photos-unchecked">{fmtCount(check.facts.unchecked)} entries are not yet checked: their photos go too. Check them first.</p>}
      <p className="text-xs">Tax: bill records must be kept 6–8 years, so keep the paper originals safe.</p>
    </div>
  );
};

const CheckStep = ({ check }) => (
  <div className="space-y-3" data-testid="site-check-step">
    <div className="grid grid-cols-[repeat(2,minmax(0,1fr))] gap-2 sm:grid-cols-[repeat(4,minmax(0,1fr))]">
      <Fact label="Entries" value={fmtCount(check.facts.total_entries)} testId="site-check-entries" />
      <Fact label="Last entry" value={fmtDay(check.facts.last_entry_date)} testId="site-check-last-entry" />
      <Fact label="Not yet checked" value={fmtCount(check.facts.unchecked)} testId="site-check-unchecked" />
      <Fact label="Photos" value={`${fmtCount(check.facts.photos.count)} · ${fmtBytes(check.facts.photos.bytes)}`} testId="site-check-photos" />
    </div>
    {check.blockers.map(blocker => (
      <p key={blocker.code} role="alert" data-testid={`site-check-blocker-${blocker.code}`}
        className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm font-semibold text-rose-800">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />{blocker.text}</p>))}
    <PhotoFate check={check} />
    <ul className="space-y-2">{RULES.map(([Icon, title, text]) => (
      <li key={title} className="flex items-start gap-3 rounded-xl border border-slate-200 bg-white px-3 py-2.5">
        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-teal-50"><Icon className="h-4 w-4 text-teal-700" /></span>
        <span className="min-w-0"><span className="block text-sm font-bold text-slate-900">{title}</span><span className="block text-xs text-slate-500">{text}</span></span>
      </li>))}</ul>
    {check.facts.entries.length > 0 && <div className="max-h-44 overflow-auto rounded-xl border border-slate-200">
      <table className="w-full text-xs" data-testid="site-check-entry-table">
        <thead className="sticky top-0 bg-slate-50 text-left text-[10px] font-extrabold uppercase tracking-wider text-slate-500">
          <tr><th className="px-3 py-2">This site holds</th><th className="px-3 py-2 text-right">Count</th><th className="px-3 py-2 text-right">Amount</th></tr></thead>
        <tbody>{check.facts.entries.map(row => (
          <tr key={row.key} className="border-t border-slate-100"><td className="px-3 py-1.5 font-semibold text-slate-800">{row.label}</td>
            <td className="px-3 py-1.5 text-right font-mono tabular-nums">{fmtCount(row.count)}</td>
            <td className="px-3 py-1.5 text-right font-mono tabular-nums">{row.amount == null ? '—' : fmtNumber(row.amount)}</td></tr>))}</tbody>
      </table>
    </div>}
  </div>
);

const RESUME_RULES = [
  [RotateCcw, 'Resumes exactly where it stopped', 'Every entry, stock balance and ledger of this site is as it was left. New entries simply continue from there.'],
  [Power, 'Behaves like any active site', 'Once active, there is no difference from a site that was never made inactive.'],
  [CameraOff, 'Deleted photos never come back', 'Photos removed after 7 days of inactivity stay removed for ever. New photos can be added to new entries.'],
];

const ReviewStep = ({ check }) => (
  <div className="space-y-3" data-testid="site-review-step">
    <div className="grid grid-cols-[repeat(2,minmax(0,1fr))] gap-2 sm:grid-cols-[repeat(4,minmax(0,1fr))]">
      <Fact label="Inactive since" value={`${fmtDay(check.since?.inactivated_at)} · ${fmtCount(check.since?.days_inactive)} d`} testId="site-review-since" />
      <Fact label="Entries" value={fmtCount(check.facts.total_entries)} testId="site-review-entries" />
      <Fact label="Added while inactive" value={fmtCount(check.since?.entries_after_inactive)} testId="site-review-after" />
      <Fact label="Photos held" value={`${fmtCount(check.facts.photos.count)} · ${fmtBytes(check.facts.photos.bytes)}`} testId="site-review-photos" />
    </div>
    {check.blockers.map(blocker => (
      <p key={blocker.code} role="alert" data-testid={`site-review-blocker-${blocker.code}`}
        className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm font-semibold text-rose-800">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />{blocker.text}</p>))}
    <ul className="space-y-2">{RESUME_RULES.map(([Icon, title, text]) => (
      <li key={title} className="flex items-start gap-3 rounded-xl border border-slate-200 bg-white px-3 py-2.5">
        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-teal-50"><Icon className="h-4 w-4 text-teal-700" /></span>
        <span className="min-w-0"><span className="block text-sm font-bold text-slate-900">{title}</span><span className="block text-xs text-slate-500">{text}</span></span>
      </li>))}</ul>
    <div className="rounded-xl border border-slate-200" data-testid="site-review-pending">
      <p className="flex items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-3 py-2 text-[11px] font-extrabold uppercase tracking-wider text-slate-600">
        <span>Still waiting in Checking</span><span className="tabular-nums" data-testid="site-review-pending-count">{fmtCount(check.facts.unchecked)}</span></p>
      {check.pending.length === 0
        ? <p className="px-3 py-4 text-center text-sm text-slate-500" data-testid="site-review-pending-empty">Nothing is waiting. Every entry of this site is checked.</p>
        : <div className="max-h-44 overflow-auto">
          <table className="w-full text-xs" data-testid="site-review-pending-table">
            <tbody>{check.pending.map(row => (
              <tr key={`${row.type}-${row.id}`} className="border-t border-slate-100 first:border-t-0">
                <td className="px-3 py-1.5 font-semibold text-slate-800">{row.type}</td>
                <td className="px-3 py-1.5 font-mono text-slate-600">{row.number || '—'}</td>
                <td className="whitespace-nowrap px-3 py-1.5 text-slate-600">{fmtDay(row.date)}</td>
                <td className="px-3 py-1.5 text-right font-mono tabular-nums">{row.amount == null ? '—' : fmtNumber(row.amount)}</td></tr>))}</tbody>
          </table>
        </div>}
      {check.facts.unchecked > check.pending.length && <p className="border-t border-slate-100 px-3 py-1.5 text-xs text-slate-500">Showing the latest {fmtCount(check.pending.length)}. The rest are in Checking.</p>}
    </div>
  </div>
);

const ConfirmStep = ({ site, toInactive, reason, setReason, typed, setTyped }) => (
  <div className="space-y-3" data-testid="site-confirm-step">
    {!toInactive && <p className="rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-900">
      {site.name} becomes a normal active site again and photos can be added again. Photos that were already deleted never come back.</p>}
    <label className="block text-sm font-semibold text-slate-800">Reason
      <Textarea value={reason} onChange={e => setReason(e.target.value)} rows={2} maxLength={300} data-testid="site-status-reason"
        placeholder={toInactive ? 'e.g. Work finished, final bill received' : 'e.g. New work order on this site'} className="mt-1" /></label>
    {toInactive && <label className="block text-sm font-semibold text-slate-800">Type the site name to confirm
      <Input value={typed} onChange={e => setTyped(e.target.value)} placeholder={site.name} autoComplete="off" data-testid="site-status-confirm-name" className="mt-1" />
      <span className="mt-1 block text-xs font-normal text-slate-500">Site name: <span className="font-bold text-slate-800" data-testid="site-status-expected-name">{site.name}</span></span></label>}
  </div>
);

export const StatusChangeDialog = ({ site, toInactive, onClose, onChanged }) => {
  const [step, setStep] = useState('loading');
  const [check, setCheck] = useState(null);
  const [reason, setReason] = useState('');
  const [typed, setTyped] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let live = true;
    api.get(`/api/site-inactive/${site.id}/precheck`)
      .then(r => { if (live) { setCheck(r.data); setStep('check'); } })
      .catch(e => { if (live) { setError(apiError(e, 'The check could not be loaded.')); setStep('error'); } });
    return () => { live = false; };
  }, [site.id]);

  const nameMatches = typed.trim().toLowerCase() === site.name.trim().toLowerCase();
  const canSubmit = reason.trim().length >= 3 && (!toInactive || nameMatches);
  const submit = async () => {
    setStep('working'); setError('');
    try {
      const r = await api.post(`/api/site-inactive/${site.id}/${toInactive ? 'deactivate' : 'reactivate'}`,
        { reason: reason.trim(), confirm_name: typed.trim() }, { timeout: 300000 });
      setResult(r.data.event); setStep('done'); onChanged();
    } catch (e) {
      const detail = e?.response?.data?.detail;
      if (detail?.code === 'PROOF_FAILED') { setResult({ proof: detail.proof }); setStep('stopped'); onChanged(); return; }
      setError(apiError(e, 'The site status could not be changed.')); setStep('confirm');
    }
  };
  const busy = step === 'working';
  const stoppedNote = toInactive ? 'The site is still active.' : 'The site is still inactive.';

  return (
    <Dialog open onOpenChange={open => { if (!open && !busy) onClose(); }}>
      <DialogContent className="max-h-[92vh] max-w-2xl overflow-y-auto rounded-3xl p-0" data-testid="site-status-dialog">
        <DialogHeader className={`rounded-t-3xl px-5 py-4 text-left ${toInactive ? 'bg-gradient-to-r from-slate-800 to-slate-700' : 'bg-gradient-to-r from-teal-600 to-cyan-600'}`}>
          <DialogTitle className="flex items-center gap-2 text-lg font-black tracking-tight text-white" data-testid="site-status-dialog-title">
            {toInactive ? <Power className="h-5 w-5" /> : <RotateCcw className="h-5 w-5" />}{toInactive ? 'Make site inactive' : 'Reactivate site'} · {site.name}</DialogTitle>
          <DialogDescription className="text-xs text-white/75">
            {step === 'check' && `Step 1 of 3 · ${toInactive ? 'Check' : 'Review'} — nothing changes yet`}{step === 'confirm' && 'Step 2 of 3 · Confirm'}
            {step === 'working' && 'Comparing every number before and after…'}{step === 'done' && 'Step 3 of 3 · Proof'}
            {step === 'stopped' && 'Stopped safely'}{step === 'loading' && 'Reading live numbers…'}{step === 'error' && 'Could not load'}</DialogDescription>
        </DialogHeader>
        <div className="space-y-4 px-5 pb-5">
          {error && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800" data-testid="site-status-error">{error}</p>}
          {(step === 'loading' || busy) && <div className="flex flex-col items-center gap-3 py-10 text-center" data-testid="site-status-working">
            <Loader2 className="h-8 w-8 animate-spin text-teal-600" />
            <p className="text-sm font-semibold text-slate-700">{busy ? 'Comparing every number before and after…' : 'Reading live numbers…'}</p>
            {busy && <p className="max-w-sm text-xs text-slate-500">If even one number moves, the site goes straight back and nothing is changed.</p>}
          </div>}
          {step === 'check' && check && (toInactive ? <CheckStep check={check} /> : <ReviewStep check={check} />)}
          {step === 'confirm' && <ConfirmStep site={site} toInactive={toInactive} reason={reason} setReason={setReason} typed={typed} setTyped={setTyped} />}
          {step === 'done' && result && <>
            <p className="flex items-center gap-2 text-sm font-bold text-emerald-800" data-testid="site-status-done"><Check className="h-4 w-4" />{site.name} is now {toInactive ? 'inactive' : 'active'}.</p>
            <ProofCard proof={result.proof} /></>}
          {step === 'stopped' && result && <ProofCard proof={result.proof} stoppedNote={stoppedNote} />}
          <div className="flex flex-wrap justify-end gap-2">
            {['done', 'stopped', 'error'].includes(step)
              ? <Button onClick={onClose} data-testid="site-status-close">Close</Button>
              : <Button variant="outline" onClick={onClose} disabled={busy} data-testid="site-status-cancel">Cancel</Button>}
            {step === 'check' && <Button onClick={() => setStep('confirm')} disabled={check.blockers.length > 0} data-testid="site-status-continue"
              className="bg-slate-900 text-white hover:bg-slate-800">Continue</Button>}
            {step === 'confirm' && <Button onClick={submit} disabled={!canSubmit} data-testid="site-status-submit"
              className={toInactive ? 'bg-rose-700 text-white hover:bg-rose-800' : 'bg-teal-700 text-white hover:bg-teal-800'}>
              {toInactive ? `Make ${site.name} inactive` : `Reactivate ${site.name}`}</Button>}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};
