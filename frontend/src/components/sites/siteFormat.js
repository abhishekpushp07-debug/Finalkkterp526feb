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
};
