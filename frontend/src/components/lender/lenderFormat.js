import { formatReportMoney } from '../../services/reportMoney';

export const money = formatReportMoney;

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

export const shortMonth = month => {
  const [y, m] = month.split('-').map(Number);
  return `${MONTHS[m - 1]} ${y}`;
};

export const dayBase = dayCount => (String(dayCount || '').includes('360') ? 360 : 365);

export const fmtDate = iso => iso ? new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) : '—';

export const signed = v => (Number(v) < 0 ? 'text-rose-700' : Number(v) > 0 ? 'text-slate-900' : 'text-slate-400');
