const IST = 'Asia/Kolkata';

export const fmtWhen = iso => iso ? `${new Date(iso).toLocaleString('en-IN', {
  timeZone: IST, day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: true,
})} IST` : '—';

export const fmtTime = iso => new Date(iso).toLocaleTimeString('en-IN', { timeZone: IST, hour: '2-digit', minute: '2-digit', hour12: true });

export const fmtDay = iso => new Date(iso).toLocaleDateString('en-IN', { timeZone: IST, weekday: 'short', day: '2-digit', month: 'short', year: 'numeric' });

export const fmtCount = n => Number(n || 0).toLocaleString('en-IN');

export const fmtBytes = n => {
  const v = Number(n || 0);
  if (v < 1024) return `${v} B`;
  if (v < 1024 * 1024) return `${(v / 1024).toFixed(1)} KB`;
  if (v < 1024 * 1024 * 1024) return `${(v / 1024 / 1024).toFixed(2)} MB`;
  return `${(v / 1024 / 1024 / 1024).toFixed(2)} GB`;
};

export const ago = iso => {
  if (!iso) return '';
  const mins = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (mins < 1) return 'just now';
  if (mins < 60) return `${mins} min ago`;
  const hours = Math.round(mins / 60);
  if (hours < 24) return `${hours} hr ago`;
  const days = Math.round(hours / 24);
  return `${days} day${days === 1 ? '' : 's'} ago`;
};

export const KIND_STYLE = {
  daily: 'bg-teal-50 text-teal-800 border-teal-200',
  manual: 'bg-indigo-50 text-indigo-800 border-indigo-200',
  pre_restore: 'bg-amber-50 text-amber-800 border-amber-200',
  pre_undo: 'bg-amber-50 text-amber-800 border-amber-200',
  pre_reset: 'bg-rose-50 text-rose-800 border-rose-200',
  uploaded: 'bg-sky-50 text-sky-800 border-sky-200',
};

export const SAFETY_KINDS = ['pre_restore', 'pre_undo', 'pre_reset'];
