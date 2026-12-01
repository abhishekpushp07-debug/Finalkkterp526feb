// Financial source precision is not rounded away by display formatting.
export const formatReportMoney = value => value === null || value === undefined || !Number.isFinite(Number(value))
  ? 'Unavailable'
  : new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(Number(value));
// A rate or a quantity shows every decimal that was typed (8.5, 8.49, 12.125); nothing is rounded to fit.
const RATE = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 0, maximumFractionDigits: 6 });
const QTY = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 6 });
const shown = (value, format) => (value === null || value === undefined || value === '' || !Number.isFinite(Number(value)) ? '—' : format.format(Number(value)));
export const formatRate = value => shown(value, RATE);
export const formatQty = value => shown(value, QTY);
