import React from 'react';
import { Camera, CircleStop, Images, RotateCcw, Trash2 } from 'lucide-react';
import { Button } from '../ui/button';
import { fmtCount, fmtDay } from './siteFormat';

const CHIP = 'inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-[11px] font-bold';

// What the chip says about one inactive site's photos.
const chipOf = (plan) => {
  const mode = plan?.mode;
  if (mode === 'counting') return [`Deleting in ${plan.days_left} day${plan.days_left === 1 ? '' : 's'}`, 'border-amber-200 bg-amber-50 text-amber-900'];
  if (mode === 'deleting') return [`Deleting now · ${fmtCount(plan.counts.gone.files)} gone, ${fmtCount(plan.counts.pending.files)} to go`, 'border-rose-200 bg-rose-50 text-rose-800'];
  if (mode === 'done') return [`Photos deleted · ${fmtDay(plan.done_at)}`, 'border-slate-300 bg-slate-100 text-slate-700'];
  if (mode === 'stopped' && plan.stopped_reason === 'numbers_moved') return ['Stopped: an entry changed', 'border-rose-200 bg-rose-50 text-rose-800'];
  if (mode === 'stopped') return ['Stopped · the rest is kept', 'border-slate-300 bg-white text-slate-700'];
  return ['Photos kept', 'border-teal-200 bg-teal-50 text-teal-800'];
};

export const SitePhotoBar = ({ site, switchOn, busy, onOpen, onRestore, onStop }) => {
  const plan = site.photo_plan;
  const mode = plan?.mode;
  const [word, tone] = chipOf(plan);
  const failed = plan?.counts.failed.files || 0;
  const waiting = plan?.counts.held.files || 0;
  return (
    <div className="flex flex-wrap items-center gap-2 pt-1" data-testid={`site-photo-bar-${site.id}`}>
      <span className={`${CHIP} ${tone}`} data-testid={`site-photo-chip-${site.id}`} data-mode={mode || 'none'}><Camera className="h-3 w-3" />{word}</span>
      {failed > 0 && <span className={`${CHIP} border-rose-200 bg-rose-50 text-rose-800`} data-testid={`site-photo-failed-${site.id}`}>{fmtCount(failed)} could not be deleted</span>}
      {waiting > 0 && <span className={`${CHIP} border-amber-200 bg-white text-amber-900`} data-testid={`site-photo-held-${site.id}`}>{fmtCount(waiting)} held: you decide</span>}
      {mode === 'counting' && <Button size="sm" variant="outline" disabled={busy} onClick={() => onRestore(site)} data-testid={`site-photo-restore-${site.id}`}
        className="h-7 border-amber-300 px-2.5 text-xs text-amber-900 hover:bg-amber-50"><RotateCcw className="mr-1 h-3 w-3" />Restore photos</Button>}
      {mode === 'deleting' && <Button size="sm" variant="outline" disabled={busy} onClick={() => onStop(site)} data-testid={`site-photo-stop-${site.id}`}
        className="h-7 border-rose-300 px-2.5 text-xs text-rose-800 hover:bg-rose-50"><CircleStop className="mr-1 h-3 w-3" />Stop</Button>}
      {switchOn && !['counting', 'deleting'].includes(mode) && <Button size="sm" variant="outline" onClick={() => onOpen(site)} data-testid={`site-photo-delete-${site.id}`}
        className="h-7 px-2.5 text-xs text-slate-800 hover:border-rose-300 hover:bg-rose-50 hover:text-rose-800"><Trash2 className="mr-1 h-3 w-3" />Delete photos</Button>}
      <Button size="sm" variant="ghost" onClick={() => onOpen(site)} data-testid={`site-photo-open-${site.id}`} className="h-7 px-2 text-xs text-slate-600">
        <Images className="mr-1 h-3 w-3" />{mode === 'done' ? 'Certificate' : 'Photo list'}</Button>
    </div>
  );
};
