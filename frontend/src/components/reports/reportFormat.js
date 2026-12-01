import { formatRate } from '../../services/reportMoney';
// Shared value formatting for source-position reports, tables and insight screens.
export const label = key => key.replace(/_/g, ' ');
// Internal identifiers stay in exports and source links, not in the reading view.
export const RAW_ID = /^(id|.+_id)$/;
const MONEYISH = /(^|_)(value|amount|cost|rate|price|balance|spread|total)$|position$/;
const COUNTISH = /count|days|index|periods|order|transfers$|positions|items|transactions|txns|lines$|suppliers|pairs|^rank$|^(low|zero|negative)_stock$|^normal$|needs_reorder|below_minimum|expir|^inbound$|^outbound$/;
const QTY_BRIDGE = ['opening', 'opening_introduced', 'increases', 'decreases', 'closing', 'calculated_closing', 'difference'];

export const inr = value => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(value);
export const qty = (value, unit) => `${value.toLocaleString('en-IN', { maximumFractionDigits: 6 })}${unit && unit !== 'INR' ? ' ' + unit : ''}`;

export const display = (key, value, unit = null) => {
  if (value == null) return 'Not available';
  if (typeof value === 'boolean') return value ? 'Yes' : 'No';
  if (Array.isArray(value) && value.every(v => v == null || typeof v !== 'object')) return value.join(', ') || '—';
  if (typeof value !== 'number') return typeof value === 'object' ? JSON.stringify(value) : /(^|_)(status|kind|family|type|group)$/.test(key) ? String(value).replace(/_/g, ' ').replace(/^\w/, c => c.toUpperCase()) : String(value);
  if (/quantity|qty|^reorder_level$|^min_stock$|^deficit$/.test(key) || (unit && unit !== 'INR' && QTY_BRIDGE.includes(key))) return qty(value, unit);
  if ((COUNTISH.test(key) && !MONEYISH.test(key)) || ['total_staff', 'total_slips', 'total_wallets', 'months', 'limit'].includes(key)) return value.toLocaleString('en-IN');
  if (/pct|percent|interest_rate/.test(key)) return `${value.toLocaleString('en-IN')}%`;
  if (/(^|_)(rate|price)$/.test(key)) return formatRate(value);
  return inr(value);
};

// Same rule as the N03 Low Stock report: zero, at/below a set reorder level, or negative.
export const stockStatus = p => p.quantity < 0 ? 'negative' : p.quantity === 0 ? 'out' : p.reorder_level > 0 && p.quantity <= p.reorder_level ? 'low' : 'ok';
export const STATUS = {
  negative: { label: 'Negative', color: '#be123c', bg: '#fff1f2', rank: 0 },
  out: { label: 'Out of stock', color: '#c2410c', bg: '#fff7ed', rank: 1 },
  low: { label: 'Low', color: '#a16207', bg: '#fefce8', rank: 2 },
  ok: { label: 'In stock', color: '#047857', bg: '#ecfdf5', rank: 3 },
};
