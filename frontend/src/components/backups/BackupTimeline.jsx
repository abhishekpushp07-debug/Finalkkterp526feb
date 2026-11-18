import React, { useState } from 'react';
import { ChevronRight, Cloud, HardDrive, ShieldCheck } from 'lucide-react';
import { KIND_STYLE, SAFETY_KINDS, fmtBytes, fmtCount, fmtDay, fmtTime } from './backupFormat';

const FILTERS = [
  ['all', 'All', () => true],
  ['daily', 'Daily', b => b.kind === 'daily'],
  ['manual', 'Manual', b => b.kind === 'manual'],
  ['safety', 'Safety copies', b => SAFETY_KINDS.includes(b.kind)],
];

const CheckChip = ({ backup }) => {
  if (backup.status === 'failed') return <span className="rounded-md border border-rose-200 bg-rose-50 px-1.5 py-0.5 text-[11px] font-bold text-rose-700">Failed</span>;
  if (backup.last_check?.passed) return <span className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 text-[11px] font-bold text-emerald-700"><ShieldCheck className="h-3 w-3" />Verified</span>;
  if (backup.last_check) return <span className="rounded-md border border-rose-200 bg-rose-50 px-1.5 py-0.5 text-[11px] font-bold text-rose-700">Check failed</span>;
  return <span className="rounded-md border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[11px] font-semibold text-slate-500">Not checked</span>;
};

const BackupRow = ({ backup, active, onSelect }) => (
  <li>
    <button type="button" onClick={() => onSelect(backup.id)} data-testid={`backup-row-${backup.id}`}
      className={`group grid w-full grid-cols-[auto_1fr_auto] items-center gap-3 px-4 py-3 text-left transition-colors duration-150 hover:bg-teal-50/60 sm:grid-cols-[7rem_1fr_auto_auto] ${active ? 'bg-teal-50' : ''}`}>
      <span className="min-w-0">
        <span className="block font-mono text-sm font-bold tabular-nums text-slate-900">{fmtTime(backup.created_at)}</span>
        <span className="block text-[11px] text-slate-500">{fmtDay(backup.created_at)}</span>
      </span>
      <span className="min-w-0">
        <span className="flex flex-wrap items-center gap-1.5">
          <span className={`rounded-md border px-1.5 py-0.5 text-[11px] font-bold ${KIND_STYLE[backup.kind] || KIND_STYLE.manual}`}>{backup.kind_label}</span>
          {backup.status === 'partial' && <span className="rounded-md border border-amber-200 bg-amber-50 px-1.5 py-0.5 text-[11px] font-bold text-amber-700">One copy only</span>}
          {backup.last_restored_at && <span className="rounded-md border border-sky-200 bg-sky-50 px-1.5 py-0.5 text-[11px] font-bold text-sky-700">Restored once</span>}
        </span>
        <span className="mt-1 block truncate text-xs text-slate-500">{fmtCount(backup.total_records)} records · {fmtBytes(backup.size_bytes)} · by {backup.created_by}</span>
      </span>
      <span className="hidden items-center gap-2 sm:flex">
        <HardDrive className={`h-3.5 w-3.5 ${backup.local_ok ? 'text-emerald-600' : 'text-slate-300'}`} aria-label="Server copy" />
        <Cloud className={`h-3.5 w-3.5 ${backup.remote_verified ? 'text-emerald-600' : 'text-slate-300'}`} aria-label="Off-server copy" />
        <CheckChip backup={backup} />
      </span>
      <ChevronRight className="h-4 w-4 text-slate-400 transition-transform duration-150 group-hover:translate-x-0.5" />
    </button>
  </li>
);

export const BackupTimeline = ({ segments, selectedId, onSelect }) => {
  const [filter, setFilter] = useState('all');
  const test = FILTERS.find(f => f[0] === filter)[2];
  const shown = segments.map(s => ({ ...s, backups: s.backups.filter(test) })).filter(s => s.backups.length);
  return (
    <section className="overflow-hidden rounded-2xl border border-slate-200/90 bg-white" data-testid="backup-timeline">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/90 px-4 py-4">
        <div>
          <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700">Timeline</p>
          <h2 className="text-base font-extrabold tracking-tight text-slate-900">Every backup, day by day</h2>
        </div>
        <div className="flex flex-wrap gap-1.5" role="tablist">
          {FILTERS.map(([id, label]) => (
            <button key={id} type="button" role="tab" aria-selected={filter === id} onClick={() => setFilter(id)} data-testid={`backup-filter-${id}`}
              className={`rounded-full px-3 py-1 text-xs font-bold transition-colors duration-150 ${filter === id ? 'bg-teal-700 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}>{label}</button>
          ))}
        </div>
      </header>
      {!shown.length && <p className="px-4 py-10 text-center text-sm text-slate-500" data-testid="backup-timeline-empty">No backups here yet.</p>}
      {shown.map(segment => (
        <div key={segment.label} data-testid={`backup-segment-${segment.label.toLowerCase().replace(/\s+/g, '-')}`}>
          <p className="sticky top-0 z-[1] border-b border-slate-100 bg-slate-50/95 px-4 py-2 text-[11px] font-bold uppercase tracking-wider text-slate-500 backdrop-blur">
            {segment.label} · {segment.backups.length}
          </p>
          <ul className="divide-y divide-slate-100">
            {segment.backups.map(b => <BackupRow key={b.id} backup={b} active={b.id === selectedId} onSelect={onSelect} />)}
          </ul>
        </div>
      ))}
    </section>
  );
};
