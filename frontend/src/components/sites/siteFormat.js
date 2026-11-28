export const fmtCount = n => Number(n ?? 0).toLocaleString('en-IN');

export const fmtBytes = n => {
  const bytes = Number(n) || 0;
  if (!bytes) return '0 MB';
  const mb = bytes / 1048576;
  if (mb >= 1024) return `${(mb / 1024).toFixed(2)} GB`;
  return mb >= 1 ? `${mb.toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
};

export const fmtDay = value => {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
};

export const fmtWhen = value => {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value
    : date.toLocaleString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
};

export const fmtNumber = value => (value == null || !Number.isFinite(Number(value)) ? '—'
  : Number(value).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));

export const apiError = (error, fallback) => {
  const detail = error?.response?.data?.detail;
  return (typeof detail === 'string' && detail) || detail?.message || fallback;
};

export const EVENT_WORDS = {
  inactivated: ['Made inactive', 'text-amber-800 bg-amber-50 border-amber-200'],
  reactivated: ['Reactivated', 'text-emerald-800 bg-emerald-50 border-emerald-200'],
  inactivate_stopped: ['Stopped — site kept active', 'text-rose-800 bg-rose-50 border-rose-200'],
  reactivate_stopped: ['Stopped — site kept inactive', 'text-rose-800 bg-rose-50 border-rose-200'],
  photos_countdown_started: ['Photos: 7-day count started', 'text-amber-900 bg-amber-50 border-amber-200'],
  photos_restored: ['Photos restored', 'text-teal-800 bg-teal-50 border-teal-200'],
  photos_countdown_cancelled: ['Photos: count cancelled', 'text-teal-800 bg-teal-50 border-teal-200'],
  photos_delete_began: ['Photos: deleting began', 'text-rose-800 bg-rose-50 border-rose-200'],
  photos_deleted: ['Photos deleted for ever', 'text-slate-700 bg-slate-100 border-slate-300'],
  photos_stopped: ['Photos: delete stopped', 'text-slate-700 bg-white border-slate-300'],
  photos_stopped_numbers_moved: ['Photos: stopped, an entry changed', 'text-rose-800 bg-rose-50 border-rose-200'],
  photos_switch_stopped: ['Photos: kept, switch turned off', 'text-slate-700 bg-white border-slate-300'],
  photos_retry: ['Photos: trying again', 'text-amber-900 bg-amber-50 border-amber-200'],
  photos_held_decided: ['Held photo decided', 'text-slate-700 bg-white border-slate-300'],
  photo_switch_on: ['Photo delete switch ON', 'text-rose-800 bg-rose-50 border-rose-200'],
  photo_switch_off: ['Photo delete switch OFF', 'text-slate-700 bg-slate-100 border-slate-300'],
};

// What a photo line of the history says in place of "numbers compared".
export const photoEventText = (event) => {
  const counts = event.photos?.counts;
  if (event.kind === 'photos_held_decided') return `${event.photos?.file || ''}: ${event.photos?.decision === 'delete' ? 'delete' : 'keep'}`;
  if (!counts) return '';
  const gone = counts.gone?.files || 0;
  const parts = [`${fmtCount(counts.pending?.files)} to go`, `${fmtCount(gone)} gone`];
  if (counts.held?.files) parts.push(`${fmtCount(counts.held.files)} held`);
  if (counts.failed?.files) parts.push(`${fmtCount(counts.failed.files)} failed`);
  return parts.join(' · ');
};
