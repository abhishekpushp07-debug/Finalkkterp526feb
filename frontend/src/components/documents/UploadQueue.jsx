import React from 'react';
import { CheckCircle2, Copy, FileText, Loader2, RotateCw, X, XCircle } from 'lucide-react';

const LABEL = { waiting: 'Waiting…', preparing: 'Preparing photo…', uploading: 'Uploading…', finishing: 'Checking & saving…', done: 'Saved', duplicate: 'Already attached', failed: 'Failed' };

const Row = ({ item, onRetry, onDismiss }) => {
  const failed = item.stage === 'failed';
  const done = item.stage === 'done' || item.stage === 'duplicate';
  return (
    <li className="flex items-center gap-3 py-2" data-testid={`upload-item-${item.key}`} data-stage={item.stage}>
      <span className="h-10 w-10 shrink-0 overflow-hidden rounded-lg border border-slate-200 bg-slate-50">
        {item.preview ? <img src={item.preview} alt="" className="h-full w-full object-cover" /> : <FileText className="m-2.5 h-5 w-5 text-rose-500" />}
      </span>
      <span className="min-w-0 flex-1">
        <span className="flex items-center justify-between gap-2">
          <span className="truncate text-xs font-semibold text-slate-800">{item.name}</span>
          <span className={`shrink-0 text-[11px] font-bold ${failed ? 'text-rose-600' : done ? 'text-emerald-600' : 'text-teal-700'}`}>{LABEL[item.stage]}{!failed && !done && item.pct ? ` ${item.pct}%` : ''}</span>
        </span>
        {failed ? <span className="block truncate text-[11px] text-rose-600">{item.error}</span> : (
          <span className="mt-1 block h-1.5 overflow-hidden rounded-full bg-slate-100">
            <span className={`block h-full rounded-full transition-[width] duration-300 ${done ? 'bg-emerald-500' : 'bg-gradient-to-r from-teal-500 to-cyan-500'}`} style={{ width: `${Math.max(item.pct || 0, 3)}%` }} />
          </span>
        )}
      </span>
      {failed && <button type="button" onClick={() => onRetry(item)} data-testid={`upload-retry-${item.key}`} className="rounded-lg p-1.5 text-teal-700 hover:bg-teal-50" aria-label="Retry"><RotateCw className="h-4 w-4" /></button>}
      {(failed || done) && <button type="button" onClick={() => onDismiss(item.key)} data-testid={`upload-dismiss-${item.key}`} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100" aria-label="Dismiss"><X className="h-4 w-4" /></button>}
      {!failed && !done && <Loader2 className="h-4 w-4 shrink-0 animate-spin text-teal-600" />}
      {item.stage === 'done' && <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />}
      {item.stage === 'duplicate' && <Copy className="h-4 w-4 shrink-0 text-emerald-600" />}
      {failed && <XCircle className="hidden h-4 w-4 shrink-0 text-rose-500 sm:block" />}
    </li>
  );
};

export const UploadQueue = ({ queue, onRetry, onDismiss }) => (queue.length ? (
  <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white px-3" data-testid="upload-queue">
    {queue.map(item => <Row key={item.key} item={item} onRetry={onRetry} onDismiss={onDismiss} />)}
  </ul>
) : null);
