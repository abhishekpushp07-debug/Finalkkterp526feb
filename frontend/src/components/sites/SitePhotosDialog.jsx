import React, { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Download, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { downloadFile, errorMessage } from '../../services/fileDownload';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '../ui/dialog';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { apiError, fmtBytes, fmtCount, fmtDay, fmtWhen } from './siteFormat';

const WORDS = {
  pending: ['Will be deleted', 'text-amber-800'], deleted: ['Deleted for ever', 'text-slate-500'], blanked: ['Blanked', 'text-slate-500'],
  missing: ['Was already gone', 'text-slate-500'], held: ['Held', 'text-amber-800'], kept: ['Kept', 'text-teal-700'],
  kept_shared: ['Kept: also on another site', 'text-teal-700'], failed: ['Could not be deleted', 'text-rose-700'],
};
const sum = (totals, keys) => keys.reduce((out, key) => ({ files: out.files + (totals[key]?.files || 0), bytes: out.bytes + (totals[key]?.bytes || 0) }), { files: 0, bytes: 0 });

const Tile = ({ label, value, tone = 'text-slate-900', testId }) => (
  <div className="min-w-0 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
    <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
    <p className={`truncate text-sm font-black tabular-nums ${tone}`} data-testid={testId}>{fmtCount(value.files)} · {fmtBytes(value.bytes)}</p>
  </div>
);

const stateText = (plan, switchOn, site) => {
  if (site.status !== 'inactive') return 'This site is active. Its photos stay.';
  if (plan?.mode === 'counting') return `These photos will be deleted for ever on ${fmtDay(plan.due_at)} (${plan.days_left} day${plan.days_left === 1 ? '' : 's'} left). Restore photos stops this.`;
  if (plan?.mode === 'deleting') return 'The photos are being deleted in the night run. Stop keeps the ones that are still there.';
  if (plan?.mode === 'done') return `The photos were deleted for ever on ${fmtDay(plan.done_at)}.`;
  if (plan?.mode === 'stopped' && plan.stopped_reason === 'numbers_moved') return 'Cleaning stopped by itself: an entry of this site changed while photos were being deleted. Nothing more was deleted.';
  if (!switchOn) return 'Photo delete is switched off for this company. Nothing is deleted.';
  return 'The photos are kept. Delete photos starts a fresh 7-day count.';
};

const Held = ({ rows, busy, onDecide }) => (
  <div className="rounded-xl border border-amber-200" data-testid="site-photos-held">
    <p className="border-b border-amber-200 bg-amber-50 px-3 py-2 text-[11px] font-extrabold uppercase tracking-wider text-amber-900">Held photos: you decide</p>
    <ul className="divide-y divide-slate-100">{rows.map(row => (
      <li key={row.key} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2" data-testid={`site-photos-held-row-${row.key}`}>
        <span className="min-w-0 flex-1 text-xs"><span className="block font-bold text-slate-900 [overflow-wrap:anywhere]">{row.name}</span>
          <span className="block text-slate-500">{row.entry_type} {row.entry_no} · {row.hold_reason}</span></span>
        {row.soft && row.id ? <span className="flex gap-1.5">
          <Button size="sm" variant="outline" disabled={busy} onClick={() => onDecide(row, false)} data-testid={`site-photos-held-keep-${row.key}`} className="h-7 px-2.5 text-xs">Keep</Button>
          <Button size="sm" variant="outline" disabled={busy} onClick={() => onDecide(row, true)} data-testid={`site-photos-held-delete-${row.key}`} className="h-7 border-rose-300 px-2.5 text-xs text-rose-800 hover:bg-rose-50">Delete</Button>
        </span> : <span className="text-[11px] font-semibold text-slate-500">{row.soft ? 'Decide after the 7-day count starts' : 'Stays: cannot be deleted from here'}</span>}
      </li>))}</ul>
  </div>
);

const Files = ({ rows }) => (
  <div className="max-h-56 overflow-auto rounded-xl border border-slate-200">
    <table className="w-full text-xs" data-testid="site-photos-table">
      <thead className="sticky top-0 bg-slate-50 text-left text-[10px] font-extrabold uppercase tracking-wider text-slate-500">
        <tr><th className="px-3 py-2">File</th><th className="px-3 py-2">Entry</th><th className="px-3 py-2 text-right">Size</th><th className="px-3 py-2">Result</th></tr></thead>
      <tbody>{rows.slice(0, 300).map(row => { const [word, tone] = WORDS[row.status] || [row.status, 'text-slate-700']; return (
        <tr key={row.key} className="border-t border-slate-100" data-testid={`site-photos-row-${row.key}`} data-status={row.status}>
          <td className="px-3 py-1.5 font-semibold text-slate-800 [overflow-wrap:anywhere]">{row.name}{row.removed_earlier ? ' (taken off earlier)' : ''}</td>
          <td className="px-3 py-1.5 text-slate-600 [overflow-wrap:anywhere]">{row.entry_type} {row.entry_no}</td>
          <td className="whitespace-nowrap px-3 py-1.5 text-right font-mono tabular-nums">{fmtBytes(row.size)}</td>
          <td className={`px-3 py-1.5 font-bold ${tone}`}>{word}{row.last_error ? `: ${row.last_error}` : ''}</td></tr>); })}</tbody>
    </table>
    {rows.length > 300 && <p className="border-t border-slate-100 px-3 py-1.5 text-xs text-slate-500">Showing 300 of {fmtCount(rows.length)}. The certificate has every line.</p>}
  </div>
);

export const SitePhotosDialog = ({ site, onClose, onChanged }) => {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [typed, setTyped] = useState('');
  const [busy, setBusy] = useState('');
  const load = useCallback(() => api.get(`/api/site-photos/${site.id}/photos`).then(r => { setData(r.data); setError(''); })
    .catch(e => setError(apiError(e, 'The photo list could not be loaded.'))), [site.id]);
  useEffect(() => { load(); }, [load]);

  const act = async (name, path, body, done) => {
    setBusy(name);
    try { await api.post(`/api/site-photos/${site.id}/${path}`, body); toast.success(done); setTyped(''); await load(); onChanged(); }
    catch (e) { toast.error(apiError(e, 'This could not be done.')); } finally { setBusy(''); }
  };
  const certificate = async fmt => {
    setBusy(fmt);
    try { await downloadFile(`/api/site-photos/${site.id}/certificate`, { fmt }, `photo delete certificate.${fmt}`); }
    catch (e) { toast.error(await errorMessage(e, 'The certificate could not be downloaded.')); } finally { setBusy(''); }
  };
  const decide = (row, remove) => act(`held-${row.key}`, `held/${row.id}`, { delete: remove }, remove ? 'This photo will be deleted in the night run' : 'This photo is kept');

  const plan = data?.plan;
  const totals = data?.totals || {};
  const gone = sum(totals, ['deleted', 'blanked', 'missing']);
  const failed = totals.failed?.files || 0;
  const heldRows = (data?.rows || []).filter(row => row.status === 'held');
  const running = ['counting', 'deleting'].includes(plan?.mode);
  const canStart = data && data.switch_on && data.site.status === 'inactive' && !running;
  const waiting = sum(totals, ['pending']).files;
  const nameMatches = typed.trim().toLowerCase() === site.name.trim().toLowerCase();
  const run = plan?.last_run;

  return (
    <Dialog open onOpenChange={open => { if (!open && !busy) onClose(); }}>
      <DialogContent className="max-h-[92vh] max-w-2xl grid-cols-[minmax(0,1fr)] overflow-y-auto rounded-3xl" data-testid="site-photos-dialog">
        <DialogHeader className="text-left">
          <DialogTitle className="text-lg font-black tracking-tight text-slate-900" data-testid="site-photos-dialog-title">Photos · {site.name}</DialogTitle>
          <DialogDescription className="text-xs text-slate-500">Photos and documents on the entries of this site. Entries themselves are never changed.</DialogDescription>
        </DialogHeader>
        {error && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800" data-testid="site-photos-error">{error}</p>}
        {!data && !error && <Loader2 className="mx-auto my-8 h-7 w-7 animate-spin text-teal-600" />}
        {data && <div className="min-w-0 space-y-4">
          <p className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-semibold text-slate-800" data-testid="site-photos-state">{stateText(plan, data.switch_on, data.site)}</p>
          <div className="grid grid-cols-[repeat(2,minmax(0,1fr))] gap-2 sm:grid-cols-[repeat(4,minmax(0,1fr))]">
            <Tile label={running ? 'Will be deleted' : 'Would be deleted'} value={sum(totals, ['pending'])} tone="text-amber-800" testId="site-photos-pending" />
            <Tile label="Deleted for ever" value={gone} testId="site-photos-gone" />
            <Tile label="Held" value={sum(totals, ['held'])} testId="site-photos-held-count" />
            <Tile label="Kept" value={sum(totals, ['kept', 'kept_shared'])} tone="text-teal-700" testId="site-photos-kept" />
          </div>
          {failed > 0 && <p role="alert" className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm font-semibold text-rose-800" data-testid="site-photos-failed">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />{fmtCount(failed)} photo{failed === 1 ? '' : 's'} could not be deleted after 3 nights. They are still in storage.</p>}
          {run && <p className={`flex items-start gap-2 rounded-xl border px-3 py-2 text-sm font-semibold ${run.equal ? 'border-emerald-200 bg-emerald-50 text-emerald-900' : 'border-rose-200 bg-rose-50 text-rose-800'}`} data-testid="site-photos-before-after">
            {run.equal ? <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" /> : <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />}
            {run.equal ? `Before = After: ${fmtCount(run.entries)} entries of ${fmtCount(run.kinds)} kinds, every one unchanged · ${fmtWhen(run.at)}`
              : `An entry changed while photos were being deleted (${(plan.moved || []).join(', ')}). Cleaning stopped.`}</p>}
          {heldRows.length > 0 && <Held rows={heldRows} busy={Boolean(busy)} onDecide={decide} />}
          {data.rows.length > 0 ? <Files rows={data.rows} /> : <p className="rounded-xl border border-dashed border-slate-300 px-3 py-6 text-center text-sm text-slate-500" data-testid="site-photos-empty">No photos on the entries of this site.</p>}
          {canStart && waiting === 0 && data.rows.length > 0 && <p className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-600" data-testid="site-photos-nothing">Nothing is waiting to be deleted on this site.</p>}
          {canStart && waiting > 0 && <div className="space-y-2 rounded-xl border border-rose-200 bg-rose-50/60 p-3" data-testid="site-photos-start">
            <p className="text-sm font-bold text-rose-900">Delete photos: a fresh 7-day count starts now. After that the photos are deleted for ever from every place.</p>
            <p className="text-xs text-rose-900/80">You can press Restore photos any time in the 7 days. Tax: bill records must be kept 6–8 years, so keep the paper originals safe.</p>
            <label className="block text-xs font-semibold text-slate-800">Type the site name to confirm
              <Input value={typed} onChange={e => setTyped(e.target.value)} placeholder={site.name} autoComplete="off" data-testid="site-photos-confirm-name" className="mt-1 bg-white" /></label>
            <Button disabled={!nameMatches || Boolean(busy)} onClick={() => act('delete', 'delete', { confirm_name: typed.trim() }, 'The 7-day count has started')}
              data-testid="site-photos-start-btn" className="bg-rose-700 text-white hover:bg-rose-800">{busy === 'delete' && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Start the 7-day count</Button>
          </div>}
          <div className="flex flex-wrap justify-end gap-2">
            {plan?.mode === 'counting' && <Button variant="outline" disabled={Boolean(busy)} onClick={() => act('restore', 'restore', undefined, 'Photos are kept. Nothing will be deleted.')} data-testid="site-photos-restore-btn">Restore photos</Button>}
            {plan?.mode === 'deleting' && <Button variant="outline" disabled={Boolean(busy)} onClick={() => act('stop', 'stop', undefined, 'Stopped. The photos still there are kept.')} data-testid="site-photos-stop-btn">Stop</Button>}
            {plan?.mode === 'done' && failed > 0 && data.switch_on && <Button variant="outline" disabled={Boolean(busy)} onClick={() => act('retry', 'retry', undefined, 'They will be tried again in the night run')} data-testid="site-photos-retry-btn">Try again</Button>}
            {gone.files > 0 && <>
              <Button variant="outline" disabled={Boolean(busy)} onClick={() => certificate('xlsx')} data-testid="site-photos-certificate-xlsx"><Download className="mr-2 h-4 w-4" />Certificate (Excel)</Button>
              <Button variant="outline" disabled={Boolean(busy)} onClick={() => certificate('pdf')} data-testid="site-photos-certificate-pdf"><Download className="mr-2 h-4 w-4" />Certificate (PDF)</Button></>}
            <Button onClick={onClose} disabled={Boolean(busy)} data-testid="site-photos-close">Close</Button>
          </div>
        </div>}
      </DialogContent>
    </Dialog>
  );
};
