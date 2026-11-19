import React, { useMemo, useState } from 'react';
import { ArrowDown, ArrowUp, ChevronsUpDown, Search } from 'lucide-react';
import { display, inr, label, qty, RAW_ID } from './reportFormat';
import { InactiveChip, InactiveHeadingRow } from './InactiveSegment';

const HIDDEN = new Set(['source_created_at', 'line_index', 'wp_stage_id', 'use_stage_id', 'equation', 'source_ids', 'missing_history', 'sources', 'original_source_type']);
const LIMIT = 200;
const flat = v => v == null || typeof v !== 'object' || (Array.isArray(v) && v.every(x => x == null || typeof x !== 'object'));

const LEAD = ['item', 'label', 'site', 'party', 'supplier', 'txn_no', 'date', 'type', 'txn_type'];

export const autoColumns = rows => {
  const keys = [];
  rows.slice(0, 200).forEach(r => Object.keys(r || {}).forEach(k => { if (!keys.includes(k)) keys.push(k); }));
  const rank = k => (LEAD.includes(k) ? LEAD.indexOf(k) : LEAD.length);
  return keys.filter(k => !k.startsWith('_') && !RAW_ID.test(k) && !HIDDEN.has(k) && rows.every(r => flat(r?.[k])))
    .sort((a, b) => rank(a) - rank(b)).map(key => ({ key, label: label(key) }));
};

const valueOf = (col, row) => (col.value ? col.value(row) : row[col.key]);
const compare = (a, b) => (typeof a === 'number' && typeof b === 'number' ? a - b : String(a).localeCompare(String(b), 'en-IN', { numeric: true, sensitivity: 'base' }));
const textOf = (col, row) => { const v = valueOf(col, row); return v == null ? '' : typeof v === 'number' ? display(col.key, v, row.unit) : String(v); };

// Money always totals; quantities total only when every row shares one unit (never mixed).
// Rates/percentages never total, and signed movement rows (in + out) are not added blindly.
const totalOf = (col, rows) => {
  if (col.total === false || !rows.length || !rows.every(r => typeof valueOf(col, r) === 'number')) return null;
  if (!col.total && (/rate|price|pct|percent/.test(col.key) || rows.some(r => typeof r.direction === 'number'))) return null;
  const sum = rows.reduce((s, r) => s + valueOf(col, r), 0);
  const kind = col.total || (rows.every(r => display(col.key, valueOf(col, r), r.unit).startsWith('₹')) ? 'money'
    : display(col.key, 1, '\u0001').endsWith('\u0001') ? 'qty' : null);
  if (kind === 'money') return inr(Math.round(sum * 100) / 100);
  const units = [...new Set(rows.map(r => r.unit))];
  return kind === 'qty' && units.length === 1 && units[0] && units[0] !== 'INR' ? qty(Math.round(sum * 10000) / 10000, units[0]) : null;
};

const SortIcon = ({ dir }) => (dir === 'asc' ? <ArrowUp size={12} /> : dir === 'desc' ? <ArrowDown size={12} /> : <ChevronsUpDown size={12} className="opacity-40" />);

const Cell = ({ col, row }) => {
  if (col.render) return col.render(row);
  const v = row[col.key];
  return v == null ? <span className="text-slate-300">—</span> : display(col.key, v, row.unit);
};

// `inactive` (row => bool) marks a site-wise table: rows of inactive sites stay last under their heading, however the table is sorted.
export const SortableTable = ({ rows, columns, id, initialSort = null, searchable = true, emptyText = 'Nothing to show', footerLabel = 'Total', dense = false, inactive = null }) => {
  const cols = useMemo(() => columns || autoColumns(rows), [columns, rows]);
  const [sort, setSort] = useState(initialSort);
  const [query, setQuery] = useState('');
  const [all, setAll] = useState(false);
  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = q ? rows.filter(r => cols.some(c => textOf(c, r).toLowerCase().includes(q))) : [...rows];
    const col = sort && cols.find(c => c.key === sort.key);
    if (col) list.sort((a, b) => {
      const x = valueOf(col, a), y = valueOf(col, b);
      if (x == null || y == null) return (x == null) - (y == null);
      return (sort.dir === 'asc' ? 1 : -1) * compare(x, y);
    });
    return inactive ? [...list.filter(r => !inactive(r)), ...list.filter(inactive)] : list;
  }, [rows, cols, sort, query, inactive]);
  const numeric = key => rows.some(r => typeof valueOf(cols.find(c => c.key === key), r) === 'number');
  const toggle = key => setSort(s => {
    const col = cols.find(c => c.key === key);
    const first = col.firstDir || (numeric(key) ? 'desc' : 'asc');
    if (s?.key !== key) return { key, dir: first };
    return s.dir === first ? { key, dir: first === 'asc' ? 'desc' : 'asc' } : null;
  });
  const totals = cols.map(c => totalOf(c, shown));
  const visible = all ? shown : shown.slice(0, LIMIT);
  const pad = dense ? 'px-3 py-2' : 'px-4 py-2.5';
  const split = inactive ? visible.findIndex(inactive) : -1;
  // Active sites + Inactive sites = Total, shown only when both groups are on screen in full.
  const groups = split > 0 && visible.length === shown.length ? { active: shown.slice(0, split), inactive: shown.slice(split) } : null;
  const subtotal = key => { const sums = groups ? cols.map(c => totalOf(c, groups[key])) : []; return sums.some(Boolean) && <tr className="border-t border-slate-200 bg-slate-50" data-testid={`${id}-${key}-total`}>
    {cols.map((c, i) => <td key={c.key} className={`${pad} text-sm font-semibold text-slate-700 whitespace-nowrap ${i && numeric(c.key) ? 'text-right' : 'text-left'}`}>
      {sums[i] || (i === 0 ? `${key === 'active' ? 'Active sites' : 'Inactive sites'} · ${groups[key].length}` : '')}</td>)}</tr>; };
  return <div className="space-y-3 min-w-0" data-testid={id}>
    {searchable && rows.length > 6 && <label className="relative block w-full max-w-xs">
      <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" aria-hidden="true" />
      <input value={query} onChange={e => setQuery(e.target.value)} placeholder={`Search ${rows.length} rows…`} aria-label="Search table" data-testid={`${id}-search`}
        className="w-full rounded-full border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm outline-none transition-shadow focus:border-teal-400 focus:shadow-[0_0_0_3px_rgba(13,148,136,0.12)]" />
    </label>}
    <div className="max-h-[70vh] overflow-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
      <table className="w-full border-collapse text-sm" data-testid={`${id}-grid`}>
        <thead className="sticky top-0 z-10 bg-slate-50/95 backdrop-blur">
          <tr>{cols.map(c => <th key={c.key} scope="col" aria-sort={sort?.key === c.key ? (sort.dir === 'asc' ? 'ascending' : 'descending') : 'none'}
            className={`${pad} border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500 whitespace-nowrap ${c.align === 'left' || !numeric(c.key) ? 'text-left' : 'text-right'}`}>
            {c.sortable === false ? c.label : <button type="button" onClick={() => toggle(c.key)} data-testid={`${id}-sort-${c.key.replace(/^_/, '')}`}
              className={`inline-flex items-center gap-1 uppercase tracking-wider transition-colors hover:text-slate-900 ${sort?.key === c.key ? 'text-teal-700' : ''}`}>
              {c.label}<SortIcon dir={sort?.key === c.key ? sort.dir : null} /></button>}
          </th>)}</tr>
        </thead>
        <tbody>{visible.map((r, i) => <React.Fragment key={r.__key || i}>
          {i === split && <>{subtotal('active')}<InactiveHeadingRow colSpan={cols.length} testId={`${id}-inactive-heading`} /></>}
          <tr data-testid={`${id}-row-${i}`} className={`border-t border-slate-100 transition-colors hover:bg-teal-50/40 ${split >= 0 && i >= split ? 'bg-slate-50/80' : ''}`}>
          {cols.map((c, ci) => <td key={c.key} className={`${pad} align-top tabular-nums ${c.align === 'left' || !numeric(c.key) ? 'text-left' : 'text-right whitespace-nowrap'} ${c.strong ? 'font-semibold text-slate-900' : 'text-slate-700'}`}>
            <Cell col={c} row={r} />{split >= 0 && i >= split && (c.key === 'site' || (ci === 0 && !cols.some(x => x.key === 'site'))) && <InactiveChip status="inactive" testId={`${id}-inactive-chip-${i}`} />}</td>)}
        </tr>
          {split >= 0 && i === visible.length - 1 && subtotal('inactive')}
        </React.Fragment>)}</tbody>
        {shown.length > 0 && totals.some(Boolean) && <tfoot className="sticky bottom-0 bg-slate-50/95 backdrop-blur">
          <tr data-testid={`${id}-totals`}>{cols.map((c, i) => <td key={c.key} className={`${pad} border-t border-slate-200 text-sm font-bold text-slate-900 whitespace-nowrap ${i && numeric(c.key) ? 'text-right' : 'text-left'}`}>
            {totals[i] || (i === 0 ? `${footerLabel} · ${shown.length}` : '')}</td>)}</tr>
        </tfoot>}
      </table>
      {!shown.length && <p className="px-4 py-8 text-center text-sm text-slate-500" data-testid={`${id}-empty`}>{query ? 'No rows match your search.' : emptyText}</p>}
    </div>
    {!all && shown.length > LIMIT && <button type="button" onClick={() => setAll(true)} data-testid={`${id}-show-all`}
      className="rounded-full border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 transition-colors hover:bg-slate-50">Show all {shown.length} rows</button>}
  </div>;
};
