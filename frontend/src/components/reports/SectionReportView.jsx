import React, { useContext, useEffect, useState } from 'react';
import { TdsChip } from '../payments/TdsChip';
import { FileSpreadsheet, FileText, Info } from 'lucide-react';
import { toast } from 'sonner';
import { ScopedControl } from '../access/ScopedControl';
import { ActionAccessContext } from '../access/ActionAccessContext';
import { canVisitPage } from '../../services/pagePolicies';
import { downloadSourceReport, sourcePath, SourceRecordLink, SourceSection } from './SourcePositionReport';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { useInactiveSites } from '../../context/SiteContext';
import { InactiveBand, InactiveChip, InactiveHeadingRow } from './InactiveSegment';
import { isInactiveRow, segmentRows } from './siteSegments';
import { recentOrder, useRecentFirst } from '../../hooks/useRecentFirst';
import { RecentFirstButton } from '../RecentFirstButton';

// Table/tile report view driven by a config: { tiles, tables, columns | tableColumns, link, sources, hero, sticky }.
// Stored Checking words shown in the owner's words: 'flagged' / 'senior review' = waiting for the 2nd opinion.
const SHOWN = { flagged: '2nd opinion', 'senior review': '2nd opinion' };
const label = key => SHOWN[key.toLowerCase()] || key.replace(/_/g, ' ');
const paiseSum = (rows, key) => rows.some(r => r[key] == null) ? null : rows.reduce((t, r) => t + Math.round(Number(r[key]) * 100), 0) / 100;
const GOOD = 'bg-emerald-50 text-emerald-700 border-emerald-200/70', WAIT = 'bg-amber-50 text-amber-700 border-amber-200/70',
  BAD = 'bg-rose-50 text-rose-700 border-rose-200/70', INFO = 'bg-sky-50 text-sky-700 border-sky-200/70', MUTED = 'bg-slate-100 text-slate-600 border-slate-200';
const STATUS = { paid: GOOD, settled: GOOD, checked: GOOD, billed: GOOD, payment: GOOD, partial: WAIT, unchecked: WAIT, refund: WAIT,
  unpaid: BAD, dues: BAD, rejected: BAD, reversal: 'bg-rose-100 text-rose-800 border-rose-300', overpaid: INFO, part_billed: INFO,
  open: WAIT, settlement: INFO, receipt: GOOD, reversed: 'bg-rose-100 text-rose-800 border-rose-300', not_yet_effective: MUTED,
  unbilled: MUTED, internal: MUTED, internal_transfer: MUTED, cancelled: 'bg-slate-200 text-slate-600 border-slate-300 line-through',
  differs: 'bg-amber-100 text-amber-800 border-amber-300', same: GOOD, surplus: GOOD, deficit: BAD, 'break-even': MUTED,
  // Batch14 work programme / material / risk words
  behind: BAD, ahead: GOOD, 'on track': GOOD, complete: GOOD, 'not started': MUTED, 'no plan': MUTED, critical: 'bg-rose-100 text-rose-800 border-rose-300',
  high: BAD, medium: WAIT, low: GOOD, short: BAD, enough: GOOD, excess: WAIT, 'on target': GOOD, unplanned: INFO, 'over budget': BAD, 'under budget': GOOD,
  'no value': MUTED, over: BAD, under: GOOD, 'no use recorded': MUTED, 'unplanned use': INFO, 'not in plan': WAIT, needed: GOOD, 'short in 30 days': BAD,
  'short in 60 days': BAD, 'short in 90 days': WAIT, 'part month': INFO, 'full month': MUTED, 'from stock': INFO, manual: WAIT, none: MUTED,
  'all sites': GOOD, 'part of project': INFO, 'no work order': MUTED,
  // Batch15 checking / approval / exception / audit / party-control words
  flagged: WAIT, deleted: BAD, 'late entry': WAIT, 'possible duplicate': BAD, 'biggest 5%': INFO, watch: WAIT, 'no exposure': MUTED,
  'in use': GOOD, 'no entry yet': WAIT, active: GOOD, inactive: WAIT, 'inactive · money open': BAD, 'never used': MUTED, 'never used · money open': BAD,
  valid: GOOD, invalid: BAD, missing: WAIT, 'not needed': MUTED, match: GOOD, mismatch: BAD, 'gst risk': BAD, attention: WAIT, ok: GOOD, info: INFO,
  'not recorded': WAIT, 'logged in only': INFO, 'no activity': MUTED, approved: GOOD, pending: WAIT, created: GOOD, edited: INFO,
  'cancelled / reversed': 'bg-rose-100 text-rose-800 border-rose-300', 'data exported': INFO, 'backup restored': WAIT, checking: WAIT, 'senior review': WAIT,
  correction: BAD, billing: INFO, 'transfer approval': INFO, 'transfer dispatch': INFO, 'transfer receipt': INFO, 'transfer close': INFO, 'stock count': INFO,
  'stock transfer': INFO, opening: INFO, 'new user': WAIT, 'act now': BAD, 'look today': WAIT, 'for info': MUTED, 'good to have': MUTED };
const MINUS_ROW = new Set(['reversal', 'refund']);

const StatusChip = ({ value, testId }) => <span data-testid={testId}
  className={`inline-block rounded-full border px-2 py-0.5 text-[11px] font-semibold capitalize whitespace-nowrap ${STATUS[String(value).toLowerCase()] || MUTED}`}>{value ? label(String(value)) : '—'}</span>;

const valueOf = (col, row) => (col.get ? col.get(row) : row[col.key]);
const isNum = c => c.money || c.count || c.pct || c.qty;
const qtyText = v => Number(v).toLocaleString('en-IN', { maximumFractionDigits: 3 });
const pctText = v => (v == null ? '—' : `${Number(v).toFixed(2)}%`);
const cellValue = (col, value) => {
  if (col.money) return formatLedgerMoney(value);
  if (col.count) return value == null ? '—' : Number(value).toLocaleString('en-IN');
  if (col.pct) return pctText(value);
  if (col.qty) return value == null ? '—' : qtyText(value);
  if (col.components) return value ? Object.entries(value).map(([k, v]) => `${k} ${formatLedgerMoney(v).replace('₹', '')}`).join(' · ') : '—';
  return value == null || value === '' ? '—' : String(value);
};
const minus = (col, value) => (col.money || col.signed || col.pct || col.qty) && Number(value) < 0;
// Fark highlight: diff 'up' = more is good (progress gap), 'down' = more is bad (use over target), 'any' = every gap needs a look.
const DIFF = { up: ['bg-emerald-50 text-emerald-700', 'bg-rose-50 text-rose-700'], down: ['bg-rose-50 text-rose-700', 'bg-amber-50 text-amber-800'],
  any: ['bg-amber-100 text-amber-800', 'bg-amber-100 text-amber-800'] };
const valueTone = (col, value) => (col.diff && value != null && Number(value) ? `${DIFF[col.diff][Number(value) > 0 ? 0 : 1]} font-bold`
  : col.over != null && Number(value) > col.over ? 'bg-rose-50 text-rose-700 font-bold' : minus(col, value) ? 'text-rose-700 font-bold' : '');
// Alert rows (severity high / medium) are tinted red / amber unless their check came out ok.
const SEVERE = { high: ['bg-rose-50/40 hover:bg-rose-50/70 [&>td:first-child]:shadow-[inset_4px_0_0_#f43f5e]', 'bg-rose-50/40 border-l-4 !border-l-rose-500'],
  medium: ['bg-amber-50/50 hover:bg-amber-50 [&>td:first-child]:shadow-[inset_4px_0_0_#f59e0b]', 'bg-amber-50/50 border-l-4 !border-l-amber-500'] };
const severe = row => (row.result !== 'ok' && SEVERE[row.severity]) || null;
const tone = row => (MINUS_ROW.has(row.entry) ? 'bg-rose-50/40 hover:bg-rose-50/70 [&>td:first-child]:shadow-[inset_4px_0_0_#f43f5e]'
  : row.entry === 'differs' ? 'bg-amber-50/60 hover:bg-amber-50 [&>td:first-child]:shadow-[inset_4px_0_0_#f59e0b]' : severe(row)?.[0] || 'hover:bg-slate-50');
const cardTone = row => (MINUS_ROW.has(row.entry) ? 'bg-rose-50/40 border-l-4 !border-l-rose-500' : row.entry === 'differs' ? 'bg-amber-50/60 border-l-4 !border-l-amber-500' : severe(row)?.[1] || '');

// A tile marked 'bad' / 'warn' turns red / amber while its count is above zero.
const ALERT_TILE = { bad: ['bg-rose-50 border-rose-300 hover:border-rose-400', 'text-rose-700', 'bg-rose-500'],
  warn: ['bg-amber-50 border-amber-300 hover:border-amber-400', 'text-amber-800', 'bg-amber-500'] };
const Tiles = ({ tiles, summary, prefix, hero }) => <div className="grid gap-3 grid-cols-[repeat(auto-fill,minmax(150px,1fr))]" data-testid={`${prefix}-report-tiles`}>
  {tiles.filter(([key]) => key in summary).map(([key, name, kind, alert], i) => {
    const lead = hero && i === 0, value = summary[key], hot = !lead && Number(value) > 0 ? ALERT_TILE[alert] : null;
    const shown = kind === 'count' ? Number(value ?? 0).toLocaleString('en-IN') : kind === 'text' ? (value || value === 0 ? value : '—') : kind === 'pct' ? pctText(value) : formatLedgerMoney(value);
    return <div key={key} data-alert={hot ? alert : undefined} data-testid={`${prefix}-tilebox-${key}`} className={lead ? 'col-span-2 rounded-2xl border border-slate-700/80 bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-4 text-white shadow-md min-w-0'
      : `${hot ? hot[0] : 'bg-white border-slate-200 hover:border-slate-300'} border rounded-xl p-3 min-w-0 transition-shadow hover:shadow-sm`}>
      <p className={`flex items-center gap-1.5 text-[10px] uppercase tracking-wide leading-tight [overflow-wrap:anywhere] ${lead ? 'font-bold text-slate-300' : hot ? `font-semibold ${hot[1]}` : 'text-slate-500'}`}>
        {hot && <span className={`inline-block w-1.5 h-1.5 rounded-full shrink-0 ${hot[2]} ${alert === 'bad' ? 'animate-pulse' : ''}`} aria-hidden="true" />}{name}</p>
      <p className={`[overflow-wrap:anywhere] tabular-nums ${lead ? 'mt-1 text-xl sm:text-2xl font-black tracking-tight' : `text-sm sm:text-base font-bold ${hot ? hot[1] : kind !== 'count' && parseFloat(value) < 0 ? 'text-rose-700' : 'text-slate-900'}`}`}
        data-testid={`${prefix}-tile-${key}`}>{shown}</p>
    </div>;
  })}
</div>;

const milliSum = (rows, key) => rows.some(r => r[key] == null) ? null : rows.reduce((t, r) => t + Math.round(Number(r[key]) * 1000), 0) / 1000;
const mixedUnits = rows => new Set(rows.map(r => r.unit).filter(Boolean)).size > 1;
// Quantities of different units (bag + nos + kg) are never added together.
const footer = (col, rows, summary) => col.total == null || (col.qty && mixedUnits(rows)) ? '' : col.total === 'sum' ? (col.qty ? milliSum : paiseSum)(rows, col.key) : summary?.[col.total];

const footerText = (c, rows, summary) => {
  const value = footer(c, rows, summary);
  if (value === '') return '';
  return c.money ? formatLedgerMoney(value) : value == null ? '—' : qtyText(value);
};

// Site-wise tables: Active sites + Inactive sites = Total. Each group adds only the columns the table itself totals.
const groupText = (c, rows) => {
  if (c.total == null || !isNum(c) || (c.qty && mixedUnits(rows))) return '';
  const value = (c.qty ? milliSum : paiseSum)(rows, c.key);
  return c.money ? formatLedgerMoney(value) : value == null ? '—' : qtyText(value);
};
const groupsOf = (seg, rows, columns) => (seg && seg.split > 0 ? [[seg.activeLabel, rows.slice(0, seg.split), 'active'], ['Inactive sites', rows.slice(seg.split), 'inactive']] : [])
  .filter(([, group]) => columns.some(c => groupText(c, group) !== ''));
const SITE_COLUMN = new Set(['site', 'site_name']);
// The chip sits beside the site name (first column when the table has no site column of its own).
const chipAt = (columns, seg) => { const own = columns.some(c => SITE_COLUMN.has(c.key)); return (c, ci) => (own ? SITE_COLUMN.has(c.key) : Boolean(seg) && ci === 0); };

const linkOf = row => ({ type: row.original_source_type || row.source_type, id: row.original_source_id || row.source_id,
  focus: row.source_entry_id ? { entry: row.source_entry_id, date: row.source_date || row.date } : null });

// Tap a linked row (or reversal) to open its original bill / payment / challan in a new tab; inner links/buttons keep their own action.
const useOpener = enabled => {
  const access = useContext(ActionAccessContext);
  return row => {
    const { type, id, focus } = linkOf(row), target = enabled && sourcePath(type, id, focus), user = access?.user;
    if (!target || (access && !user?.is_owner && !user?.is_super_admin && !canVisitPage(user, target.split('?')[0]))) return {};
    const open = event => { if (!event.target.closest('a,button')) window.open(target, '_blank', 'noopener,noreferrer'); };
    return { onClick: open, onKeyDown: event => event.key === 'Enter' && open(event), tabIndex: 0, role: 'link', title: `Open original ${type}`,
      className: 'cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-500 focus-visible:ring-inset' };
  };
};

// One layout is mounted at a time: cards on phones, the full table from md (768px) up.
const WIDE = '(min-width: 768px)';
const useWide = () => {
  const [wide, setWide] = useState(() => window.matchMedia(WIDE).matches);
  useEffect(() => {
    const media = window.matchMedia(WIDE), update = () => setWide(media.matches);
    media.addEventListener('change', update);
    return () => media.removeEventListener('change', update);
  }, []);
  return wide;
};

// Phones read each row as a card; long lists (view.mobilePage) show a page at a time, totals always cover every row.
const MobileCards = ({ name, rows: all, columns, summary, link, prefix, action, data, page, seg, inactive, onRefresh }) => {
  const opener = useOpener(link);
  const groups = groupsOf(seg, all, columns);
  const [limit, setLimit] = useState(page || all.length);
  const rows = all.slice(0, limit);
  const [head, sub, ...rest] = columns.filter(c => !isNum(c) && !c.status && !c.components);
  const numbers = columns.filter(isNum);
  const chips = columns.filter(c => c.status);
  return <div className="divide-y divide-slate-100" data-testid={`${prefix}-mobile-${name}`}>
    {rows.map((row, i) => { const tap = opener(row), off = seg ? i >= seg.split : isInactiveRow(row, inactive); return <React.Fragment key={`${row.source_id || i}-${i}`}>
      {seg && i === seg.split && <div className="p-3"><InactiveBand testId={`${prefix}-inactive-heading-${name}`} /></div>}
      <article {...tap} className={`p-4 space-y-3 min-w-0 ${cardTone(row)} ${seg && off ? 'bg-slate-50' : ''} ${tap.className || ''}`} data-testid={`${prefix}-mcard-${name}-${i}`}>
      <div className="flex items-start justify-between gap-3 min-w-0">
        <div className="min-w-0">{head && <p className="font-semibold text-sm text-slate-900 [overflow-wrap:anywhere]">{cellValue(head, valueOf(head, row))}{off && <InactiveChip status="inactive" label={seg ? 'Inactive' : 'Inactive site'} testId={`${prefix}-inactive-chip-${name}-${i}`} />}</p>}
          {sub && <p className="text-xs text-slate-500 [overflow-wrap:anywhere]">{cellValue(sub, valueOf(sub, row))}</p>}</div>
        {chips.length > 0 && <div className="flex flex-col items-end gap-1 shrink-0">{chips.map((c, ci) => <StatusChip key={c.key} value={valueOf(c, row)}
          testId={ci === 0 ? `${prefix}-mcard-${name}-${i}-status` : `${prefix}-mcard-${name}-${i}-${c.key}`} />)}
          {row.payment_kind && columns.some(c => c.tdsChip) && <TdsChip kind={row.payment_kind} testId={`${prefix}-mcard-tds-chip-${name}-${i}`} />}</div>}
      </div>
      {rest.some(c => valueOf(c, row)) && <p className="text-xs text-slate-500 [overflow-wrap:anywhere]">{rest.filter(c => valueOf(c, row)).map(c => cellValue(c, valueOf(c, row))).join(' · ')}</p>}
      {row.earnings && <p className="text-xs text-slate-500 [overflow-wrap:anywhere]">{cellValue({ components: true }, row.earnings)}</p>}
      {row.employee_deduction_components && Object.keys(row.employee_deduction_components).length > 0 && <p className="text-xs text-slate-500 [overflow-wrap:anywhere]">Deductions: {cellValue({ components: true }, row.employee_deduction_components)}</p>}
      <dl className="grid grid-cols-[repeat(2,minmax(0,1fr))] gap-x-4 gap-y-2">{numbers.map(c => <div key={c.key} className="min-w-0">
        <dt className="text-[10px] uppercase tracking-wide text-slate-400">{c.label}</dt>
        <dd className={`text-sm font-medium tabular-nums ${valueTone(c, row[c.key]) ? `${valueTone(c, row[c.key])} rounded px-1 -mx-1 w-fit` : 'text-slate-800'}`} data-testid={`${prefix}-mcard-${name}-${i}-${c.key}`}>{cellValue(c, row[c.key])}</dd></div>)}</dl>
      {link && <SourceRecordLink {...linkOf(row)} testId={`${prefix}-mcard-${name}-${i}-source`} />}
      {action && action(row, data, `${prefix}-mcard-${name}-${i}-action`, onRefresh)}
    </article></React.Fragment>; })}
    {limit < all.length && <button type="button" onClick={() => setLimit(n => n + page)} data-testid={`${prefix}-mobile-more-${name}`}
      className="w-full p-3 text-sm font-semibold text-teal-700 hover:bg-teal-50 transition-colors">Show {Math.min(page, all.length - limit)} more · {limit} of {all.length}</button>}
    {groups.map(([text, group, key]) => <div key={key} className="p-4 bg-slate-50 space-y-2" data-testid={`${prefix}-mobile-${key}-total-${name}`}>
      <p className="text-[10px] font-extrabold uppercase tracking-wider text-slate-600">{text} · {group.length}</p>
      <dl className="grid grid-cols-[repeat(2,minmax(0,1fr))] gap-x-4 gap-y-2">{numbers.filter(c => groupText(c, group) !== '').map(c => <div key={c.key} className="min-w-0">
        <dt className="text-[10px] uppercase tracking-wide text-slate-500">{c.label}</dt>
        <dd className="text-sm font-semibold tabular-nums text-slate-800">{groupText(c, group)}</dd></div>)}</dl></div>)}
    {numbers.some(c => footerText(c, all, summary) !== '') && <dl className="p-4 bg-slate-100 grid grid-cols-[repeat(2,minmax(0,1fr))] gap-x-4 gap-y-2" data-testid={`${prefix}-mobile-total-${name}`}>{numbers.filter(c => footerText(c, all, summary) !== '').map(c => <div key={c.key} className="min-w-0">
      <dt className="text-[10px] uppercase tracking-wide text-slate-500">{/^total\b/i.test(c.label) ? c.label : `Total ${c.label}`}</dt>
      <dd className="text-sm font-bold tabular-nums">{footerText(c, all, summary)}</dd></div>)}</dl>}
  </div>;
};

const ReportTable = ({ name, title, rows, columns, summary, link, prefix, sticky, action, actionLabel, data, page, seg, inactive, onRefresh }) => {
  const wide = useWide();
  const opener = useOpener(link);
  const groups = groupsOf(seg, rows, columns), chip = chipAt(columns, seg), extra = (link ? 1 : 0) + (action ? 1 : 0);
  const subtotal = key => groups.filter(g => g[2] === key).map(([text, group]) => <tr key={key} className="border-b border-slate-200 bg-slate-50 font-semibold text-slate-700" data-testid={`${prefix}-${key}-total-${name}`}>
    {columns.map((c, i) => <td key={c.key} className={`p-2 whitespace-nowrap ${isNum(c) ? 'text-right tabular-nums' : ''}`} data-testid={`${prefix}-${key}-total-${name}-${c.key}`}>{i === 0 ? `${text} · ${group.length}` : groupText(c, group)}</td>)}
    {extra > 0 && <td colSpan={extra} />}</tr>);
  const th = `p-2 whitespace-nowrap font-semibold ${sticky ? 'sticky top-0 z-10 bg-slate-800' : ''}`;
  return <section className="bg-white border border-slate-200 rounded-xl min-w-0 overflow-hidden" data-testid={`${prefix}-table-${name}`}>
  <h3 className="px-4 py-2 bg-slate-50 border-b text-xs font-semibold uppercase text-slate-700">{title || label(name)} <span className="text-slate-400" data-testid={`${prefix}-table-${name}-count`}>({rows.length})</span></h3>
  {!rows.length ? <p className="p-4 text-sm text-slate-500" data-testid={`${prefix}-table-${name}-empty`}>No entries in this scope.</p> : <>
  {!wide ? <MobileCards name={name} rows={rows} columns={columns} summary={summary} link={link} prefix={prefix} action={action} data={data} page={page} seg={seg} inactive={inactive} onRefresh={onRefresh} /> :
  <div className={`max-w-full ${sticky ? 'max-h-[70vh] overflow-auto' : 'overflow-x-auto'}`}>
    <table className="w-full text-xs">
      <thead><tr className="bg-slate-800 text-white">{columns.map(c => <th key={c.key} className={`${th} ${isNum(c) ? 'text-right' : 'text-left'}`}>{c.label}</th>)}
        {link && <th className={`${th} text-left`}>Source</th>}{action && <th className={`${th} text-left sticky right-0 z-20 bg-slate-800`}>{actionLabel || 'Share'}</th>}</tr></thead>
      <tbody>{rows.map((row, i) => { const tap = opener(row), off = seg ? i >= seg.split : isInactiveRow(row, inactive); return <React.Fragment key={`${row.source_id || i}-${i}`}>
        {seg && i === seg.split && <>{subtotal('active')}<InactiveHeadingRow colSpan={columns.length + extra} testId={`${prefix}-inactive-heading-${name}`} /></>}
        <tr {...tap} className={`border-b border-slate-100 transition-colors ${tone(row)} ${seg && off ? 'bg-slate-50/80' : ''} ${tap.className || ''}`} data-site-status={seg ? (off ? 'inactive' : 'active') : undefined} data-testid={`${prefix}-row-${name}-${i}`}>
        {columns.map((c, ci) => <td key={c.key} className={`p-2 ${c.components || c.wrap ? 'min-w-[180px]' : 'whitespace-nowrap'} ${isNum(c) ? 'text-right tabular-nums' : ''} ${valueTone(c, row[c.key])}`} data-testid={`${prefix}-cell-${name}-${i}-${c.key}`}>
          {c.status ? <StatusChip value={valueOf(c, row)} /> : cellValue(c, valueOf(c, row))}{c.tdsChip && row.payment_kind && <TdsChip kind={row.payment_kind} className="ml-1.5" testId={`${prefix}-tds-chip-${name}-${i}`} />}{off && chip(c, ci) && <InactiveChip status="inactive" testId={`${prefix}-inactive-chip-${name}-${i}`} />}</td>)}
        {link && <td className="p-2 whitespace-nowrap"><SourceRecordLink {...linkOf(row)} testId={`${prefix}-row-${name}-${i}-source`} /></td>}
        {action && <td className="p-2 whitespace-nowrap sticky right-0 bg-white shadow-[-6px_0_8px_-6px_rgba(15,23,42,0.18)]">{action(row, data, `${prefix}-row-${name}-${i}-action`, onRefresh)}</td>}
      </tr>
        {seg && i === rows.length - 1 && subtotal('inactive')}
      </React.Fragment>; })}</tbody>
      {columns.some(c => footerText(c, rows, summary) !== '') && <tfoot><tr className={`bg-slate-100 font-bold ${sticky ? 'sticky bottom-0' : ''}`}>{columns.map((c, i) => <td key={c.key} className={`p-2 whitespace-nowrap ${isNum(c) ? 'text-right tabular-nums' : ''}`} data-testid={`${prefix}-total-${name}-${c.key}`}>
        {i === 0 ? 'Total' : isNum(c) ? footerText(c, rows, summary) : ''}</td>)}
        {link && <td />}{action && <td />}</tr></tfoot>}
    </table>
  </div>}</>}
</section>;
};

// recent = the screen's name: a Recent First button; dated rows newest first on screen (active / inactive parts each), files keep their order.
const turned = (rows, columns, on) => (on && columns.some(c => c.key === 'date') ? recentOrder(rows, true, 'date') : rows);
const turnedSeg = (seg, columns, on) => seg && { ...seg, rows: [...turned(seg.rows.slice(0, seg.split), columns, on), ...turned(seg.rows.slice(seg.split), columns, on)] };

export const SectionReportView = ({ view, data, prefix, bridge = null, showExport = true, onRefresh, recent }) => {
  const [exporting, setExporting] = useState(false);
  const [newest, toggleNewest] = useRecentFirst(recent || 'section_report');
  const on = Boolean(recent) && newest;
  const sections = data.sections || {};
  const summary = sections.summary || {};
  const sources = (view.sources || []).filter(name => (sections[name] || []).length);
  const inactive = useInactiveSites();
  const exportReport = async format => {
    setExporting(true);
    try { await downloadSourceReport(data, format, true); toast.success('Report exported'); }
    catch { toast.error('Report could not be exported'); }
    finally { setExporting(false); }
  };
  return <div className="space-y-5 min-w-0 max-w-full" data-testid={`${prefix}-report-view`}>
    <header className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
      <div className="min-w-0 space-y-1">
        <p className="text-sm font-medium text-slate-700" data-testid={`${prefix}-report-period`}>{data.period?.from} → {data.period?.to}</p>
        <p className="text-xs text-slate-500 flex gap-1.5 [overflow-wrap:anywhere]" data-testid={`${prefix}-report-basis`}><Info size={14} className="shrink-0 mt-0.5" />{data.basis}</p>
      </div>
      {(showExport || recent) && <div className="flex gap-2 shrink-0 items-center">
        {recent && <RecentFirstButton on={newest} onToggle={toggleNewest} testId={`${prefix}-recent-first`} />}
        {showExport && ['excel', 'pdf'].map(format => <ScopedControl key={format} policy={{ action: 'export', permission: 'reports.export.export' }} onClick={() => exportReport(format)} disabled={exporting}
          data-testid={`${prefix}-export-${format}`} className="inline-flex items-center gap-2 border border-slate-300 rounded-lg px-3 py-1.5 text-xs font-medium hover:bg-slate-50 transition-colors disabled:opacity-50">
          {format === 'excel' ? <FileSpreadsheet size={15} /> : <FileText size={15} />}{format === 'excel' ? 'Excel' : 'PDF'}</ScopedControl>)}
      </div>}
    </header>
    <Tiles tiles={view.tiles} summary={summary} prefix={prefix} hero={view.hero} />
    {bridge}
    {view.tables.map(name => { const columns = view.tableColumns?.[name] || view.columns; const seg = turnedSeg(segmentRows(name, sections[name], inactive), columns, on);
      return <ReportTable key={name} name={name} title={view.titles?.[name]} rows={seg ? seg.rows : turned(sections[name] || [], columns, on)} columns={columns}
      summary={name === view.tables[0] && !bridge ? summary : null} link={view.tableLinks ? view.tableLinks.includes(name) : view.link} prefix={prefix} sticky={view.sticky}
      action={view.actions?.[name]} actionLabel={view.actionLabels?.[name]} data={data} page={view.mobilePage} seg={seg} inactive={inactive} onRefresh={onRefresh} />; })}
    {sources.length > 0 && <details className="bg-white border border-slate-200 rounded-xl p-4 min-w-0" data-testid={`${prefix}-sources`}>
      <summary className="cursor-pointer text-sm font-semibold text-teal-700" data-testid={`${prefix}-sources-toggle`}>Source entries behind these figures</summary>
      <div className="mt-4 space-y-6">{sources.map(name => <SourceSection key={name} name={name} rows={sections[name]} id={`${prefix}-source-${name.replace(/_/g, '-')}`} />)}</div>
    </details>}
  </div>;
};
