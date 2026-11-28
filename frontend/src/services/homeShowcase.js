// Home showcase figures: one small call after Home has painted; the server reads each number with its own page's code and right.
import api from './managedAxios';

export const showcaseApi = { figures: () => api.get('/api/home/showcase').then(r => r.data) };

export const shortInr = (value) => {
  const n = Number(value || 0), a = Math.abs(n), sign = n < 0 ? '-' : '';
  if (a >= 1e7) return `${sign}₹${(a / 1e7).toFixed(2)} Cr`;
  if (a >= 1e5) return `${sign}₹${(a / 1e5).toFixed(2)} L`;
  return `${sign}₹${a.toLocaleString('en-IN', { maximumFractionDigits: 0 })}`;
};

const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;

// Card id -> how its figure reads. `need` is the right of the page the figure comes from.
export const FIGURES = {
  universal: { need: 'reports.simple_reports.view', pick: f => f.receipts && { value: shortInr(f.receipts.value), caption: `Govt receipts this FY (gross) · net ${shortInr(f.receipts.net)}` } },
  insights: { need: 'reports.simple_reports.view', pick: f => f.expense && { value: shortInr(f.expense.value), caption: 'Total expense this FY · all heads' } },
  dues: { need: 'reports.dues_advance_book.view', pick: f => f.dues && { value: shortInr(f.dues.value), caption: `To pay · ${count(f.dues.count, 'individual', 'individuals')}` } },
  cash: { need: 'reports.cash_day_book.view', pick: f => f.cash && { value: shortInr(f.cash.value), caption: `Cash spent today · ${count(f.cash.entries, 'entry', 'entries')}` } },
};
