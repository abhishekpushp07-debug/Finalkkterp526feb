import React from 'react';
import { useNavigate } from 'react-router-dom';
import { CalendarClock } from 'lucide-react';
import { formatCurrency, formatDate } from '../../services/api';
import { ScopedControl } from '../access/ScopedControl';

const LOCAL = { action: 'local' };
const ROUTES = { fd: '/fd', bg: '/bg' };
export const HAAL_TONE = {
  ongoing: 'border-emerald-200 bg-emerald-100 text-emerald-800', to_be_broken: 'border-amber-300 bg-amber-100 text-amber-900',
  overdue: 'border-red-300 bg-red-100 text-red-800', closed: 'border-slate-200 bg-slate-100 text-slate-600',
};

// One line that says where a FD / BG stands today. The server works it out (India date); the screen only words it.
export const haalText = (h) => {
  if (!h) return '-';
  if (h.state === 'closed') return `Band: ${h.word}${h.date ? ` · ${formatDate(h.date)}` : ''}`;
  if (h.state === 'overdue') return `Tareekh nikal gayi · ${-h.days} din`;
  const left = h.days === null ? '' : h.days === 0 ? ' · aaj aakhri din' : ` · ${h.days} din baaki`;
  if (h.state === 'to_be_broken') return `To be broken${h.date ? ` · ${formatDate(h.date)}` : left}`;
  return `Ongoing${left}`;
};

export const matchesHaal = (r, pick) => !pick || (pick === 'soon' ? !!r.haal?.soon : r.haal?.state === pick);

// Running records first, the one whose date is nearest (or already passed) on top; closed ones after, latest first.
export const byDaysLeft = rows => [...rows].sort((a, b) => {
  const [x, y] = [a.haal || {}, b.haal || {}];
  if ((x.state === 'closed') !== (y.state === 'closed')) return x.state === 'closed' ? 1 : -1;
  if (x.state === 'closed') return String(y.date || '').localeCompare(String(x.date || ''));
  return (x.days ?? Infinity) - (y.days ?? Infinity);
});

export const HaalChip = ({ kind, record }) => {
  const h = record.haal;
  if (!h) return <span className="text-xs text-slate-400">-</span>;
  return (
    <div className="min-w-0" data-testid={`${kind}-haal-${record.id}`}>
      <span className={`inline-block whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${HAAL_TONE[h.state]}`} data-testid={`${kind}-haal-chip-${record.id}`}>{haalText(h)}</span>
      {h.state === 'overdue' && h.marked && <p className="mt-1 text-[11px] font-semibold text-amber-800">Todni tay hai</p>}
      {h.state === 'to_be_broken' && h.date && h.days !== null && <p className="mt-1 text-[11px] text-slate-500">{h.days === 0 ? 'Aaj aakhri din' : `${h.days} din baaki`}</p>}
      {kind === 'fd' && h.held !== null && h.held !== undefined && (
        <p className="mt-1 whitespace-nowrap text-[11px] text-slate-600" data-testid={`fd-haal-money-${record.id}`}>Roki {formatCurrency(h.held)} · Khuli {formatCurrency(h.free)}</p>
      )}
    </div>
  );
};

const PARTS = [['fd', 'soon', 'fd_soon', 'FD poori hongi'], ['bg', 'soon', 'bg_soon', 'BG ki miyaad khatm'], ['fd', 'overdue', 'fd_overdue', 'FD'], ['bg', 'overdue', 'bg_overdue', 'BG']];

// The strip under the four buttons: what ends within 30 days and what is already past its date. A tap filters the list.
export const HaalStrip = ({ page, watch, pick, onPick }) => {
  const navigate = useNavigate();
  if (!watch) return null;
  const part = ([kind, value, key, label]) => {
    const on = page === kind && pick === value;
    const red = value === 'overdue' && watch[key] > 0;
    return (
      <ScopedControl as="button" policy={LOCAL} type="button" key={key} aria-pressed={on} data-testid={`haal-${key}`}
        onClick={() => (page === kind ? onPick(on ? '' : value) : navigate(`${ROUTES[kind]}?haal=${value}`))}
        className={`rounded-full border px-3 py-1 text-xs font-bold transition-colors duration-150 ${on ? 'border-slate-900 bg-slate-900 text-white' : red ? 'border-red-300 bg-red-50 text-red-800 hover:border-red-500' : 'border-slate-300 bg-white text-slate-700 hover:border-slate-500'}`}>
        <span data-testid={`haal-${key}-count`}>{watch[key]}</span> {label}
      </ScopedControl>
    );
  };
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3" data-testid="fdbg-haal-strip">
      <CalendarClock className="h-4 w-4 shrink-0 text-slate-500" />
      <span className="text-xs font-bold text-slate-700">Agle {watch.days} din me:</span>
      {PARTS.slice(0, 2).map(part)}
      <span className="ml-2 text-xs font-bold text-slate-700">Tareekh nikal chuki:</span>
      {PARTS.slice(2).map(part)}
    </div>
  );
};
