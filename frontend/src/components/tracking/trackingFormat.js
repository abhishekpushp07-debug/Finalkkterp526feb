const pad = n => String(n).padStart(2, '0');
export const isoDay = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

export const duration = (seconds) => {
  const minutes = Math.floor((seconds || 0) / 60);
  return minutes < 60 ? `${minutes}m` : `${Math.floor(minutes / 60)}h ${pad(minutes % 60)}m`;
};
export const clock = iso => (iso ? new Date(iso).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: true }) : '—');

export const BREAK_SECONDS = 5 * 60; // owner rule: 5 minute se zyada inactive = break

// [[start, end], ...] in epoch seconds -> lagataar kaam ke hisse aur unke beech ke inactive gap (isBreak = 5 minute se zyada)
export const timelineOf = (spans) => {
  const list = spans || [];
  const iso = seconds => new Date(seconds * 1000).toISOString();
  return {
    sessions: list.map(([from, to]) => ({ start: iso(from), end: iso(to), seconds: to - from })),
    breaks: list.slice(1).map(([from], i) => ({ start: iso(list[i][1]), end: iso(from), seconds: from - list[i][1], isBreak: from - list[i][1] > BREAK_SECONDS })),
  };
};
export const dayLabel = day => new Date(`${day}T00:00:00`).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });

const back = (t, days) => new Date(t.getFullYear(), t.getMonth(), t.getDate() - days);
// Financial year (April to March): its quarters begin in April, July, October, January; its halves in April and October.
const yearStart = t => new Date(t.getMonth() >= 3 ? t.getFullYear() : t.getFullYear() - 1, 3, 1);
const quarterStart = t => new Date(t.getFullYear(), t.getMonth() - ((t.getMonth() + 9) % 3), 1);
const halfStart = t => (t.getMonth() >= 3 && t.getMonth() <= 8 ? yearStart(t) : new Date(t.getMonth() >= 9 ? t.getFullYear() : t.getFullYear() - 1, 9, 1));
export const TRACK_PRESETS = [
  { key: 'today', label: 'Aaj', range: t => [t, t] },
  { key: 'yesterday', label: 'Kal', range: t => [back(t, 1), back(t, 1)] },
  { key: 'week', label: 'Is hafte', range: t => [back(t, (t.getDay() + 6) % 7), t] },
  { key: 'last7', label: 'Pichhle 7 din', range: t => [back(t, 6), t] },
  { key: 'month', label: 'Is mahine', range: t => [new Date(t.getFullYear(), t.getMonth(), 1), t] },
  { key: 'lastMonth', label: 'Pichhla mahina', range: t => [new Date(t.getFullYear(), t.getMonth() - 1, 1), new Date(t.getFullYear(), t.getMonth(), 0)] },
  { key: 'quarter', label: 'Is quarter (3 mahine)', group: 'month', range: t => [quarterStart(t), t] },
  { key: 'half', label: 'Is chhamahi (6 mahine)', group: 'month', range: t => [halfStart(t), t] },
  { key: 'year', label: 'Is saal (April se)', group: 'month', range: t => [yearStart(t), t] },
];
export const TRACK_GROUPS = [{ key: 'day', label: 'Din-wise' }, { key: 'week', label: 'Hafta-wise' }, { key: 'month', label: 'Mahina-wise' }];
export const presetDays = preset => preset.range(new Date()).map(isoDay);

const mondayOf = day => { const d = new Date(`${day}T00:00:00`); return isoDay(back(d, (d.getDay() + 6) % 7)); };
const WORKING = ['ok', 'short', 'absent'];   // Sunday and the running day are not judged, as on the employee card
// Days folded into weeks (Monday to Sunday) or months, newest first, each with the totals an employee card shows.
export const groupDays = (days, group) => {
  const folds = new Map();
  days.forEach((day) => {
    const key = group === 'month' ? day.date.slice(0, 7) : mondayOf(day.date);
    folds.set(key, [...(folds.get(key) || []), day]);
  });
  return [...folds.entries()].map(([key, list]) => {
    const judged = list.filter(d => WORKING.includes(d.status));
    const total = field => list.reduce((sum, d) => sum + (d[field] || 0), 0);
    const from = list[list.length - 1].date, to = list[0].date;
    return { key, days: list, from, to,
      label: group === 'month' ? new Date(`${key}-01T00:00:00`).toLocaleDateString('en-IN', { month: 'long', year: 'numeric' }) : `${dayLabel(from)} – ${dayLabel(to)}`,
      seconds: total('seconds'), working_days: judged.length, present_days: judged.filter(d => d.status !== 'absent').length,
      short_days: judged.filter(d => d.status === 'short').length, absent_days: judged.filter(d => d.status === 'absent').length,
      avg_seconds: judged.length ? Math.round(judged.reduce((sum, d) => sum + d.seconds, 0) / judged.length) : 0,
      ...Object.fromEntries(['checks', 'edits', 'photos', 'break_count', 'break_seconds', 'idle_count', 'idle_seconds'].map(field => [field, total(field)])) };
  });
};

// The last day whose work is over and counts for the alert: yesterday, or Saturday when yesterday was a Sunday.
export const lastWorkingDay = () => {
  const day = back(new Date(), 1);
  return isoDay(day.getDay() === 0 ? back(day, 1) : day);
};

export const STATUS = {
  ok: { label: '7 ghante poore', chip: 'bg-emerald-100 text-emerald-800', bar: 'bg-emerald-500' },
  short: { label: '7 ghante se kam', chip: 'bg-red-100 text-red-800', bar: 'bg-red-500' },
  absent: { label: 'Kaam nahi kiya', chip: 'bg-red-100 text-red-800', bar: 'bg-red-500' },
  sunday: { label: 'Sunday (chhutti)', chip: 'bg-slate-100 text-slate-600', bar: 'bg-slate-400' },
  live: { label: 'Aaj chal raha hai', chip: 'bg-sky-100 text-sky-800', bar: 'bg-sky-500' },
};

const NAMES = {
  dashboard: 'Dashboard', challans: 'Challans', bills: 'Bills', payments: 'Payments', expenses: 'Daily Kharch', receipts: 'Govt Receipts',
  checking: 'Checking', ledgers: 'Ledgers', loans: 'Loans', advances: 'Staff Advances', 'site-transfers': 'Site Transfers',
  roznamcha: 'Roznamcha', p2: 'P2', fd: 'Fixed Deposits', bg: 'Bank Guarantees', salary: 'Salary', 'other-income': 'Other Income',
  'other-expenses': 'Other Expenses', 'company-report': 'Company Report', budget: 'Budget', inventory: 'Inventory', settings: 'Settings',
  admin: 'Admin', reports: 'Reports', insights: 'Insights', 'work-programme': 'Work Programme', 'employee-tracking': 'Employee Tracking',
  outstanding: 'Outstanding', 'market-rates': 'Market Rates', 'audit-trail': 'Audit Trail',
};
// /bills/:id/edit -> "Bills · edit"; /settings/parties -> "Settings · parties"
export const screenName = (path) => {
  const [head, ...rest] = (path || '/').split('/').filter(Boolean);
  if (!head) return 'Home';
  const words = rest.map(part => (part === ':id' ? 'entry' : part.replace(/-/g, ' ')));
  return [NAMES[head] || head.replace(/-/g, ' '), ...words].join(' · ');
};
