import React, { useMemo } from 'react';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { useInactiveSites } from '../../context/SiteContext';
import { groupSum, segmentRows } from './siteSegments';

const Tile = ({ label, value, tone, testId }) => (
  <div className={`min-w-0 rounded-xl border px-3 py-2 ${tone}`}>
    <p className="text-[9px] font-extrabold uppercase tracking-wider opacity-80">{label}</p>
    <p className="break-words text-sm font-black tabular-nums" style={{ overflowWrap: 'anywhere' }} data-testid={testId}>{formatLedgerMoney(value)}</p>
  </div>
);

const HEAD = 'text-[10px] font-extrabold uppercase tracking-wider text-slate-600';
const Note = () => <span className="ml-2 font-semibold normal-case tracking-normal text-slate-500">closed for new photos · every rupee still counted</span>;

// Current Status: inactive sites stay in the same list, last, under their own heading. Active + Inactive = Company.
export const InactiveSegmentHeading = ({ totals }) => {
  const segments = totals?.status_segments;
  return (
    <div className="space-y-2 rounded-2xl border border-slate-300 bg-slate-100 p-3" data-testid="current-status-inactive-segment">
      <p className="text-xs font-black uppercase tracking-wider text-slate-600">Inactive sites<Note /></p>
      {segments && <div className="grid grid-cols-[repeat(3,minmax(0,1fr))] gap-2">
        <Tile label="Active sites status" value={segments.active.status_value} tone="border-teal-200 bg-white text-teal-800" testId="current-status-segment-active" />
        <Tile label="+ Inactive sites status" value={segments.inactive.status_value} tone="border-slate-300 bg-white text-slate-700" testId="current-status-segment-inactive" />
        <Tile label="= Company status" value={totals.status_value} tone="border-emerald-200 bg-emerald-50 text-emerald-800" testId="current-status-segment-company" />
      </div>}
    </div>
  );
};

export const InactiveChip = ({ status, label = 'Inactive', testId = 'site-inactive-chip' }) => (status === 'inactive'
  ? <span className="ml-1.5 inline-block rounded-md bg-slate-200 px-1.5 py-0.5 align-middle text-[9px] font-bold uppercase tracking-wide text-slate-600" data-testid={testId}>{label}</span>
  : null);

// Every other site-wise table: the heading that opens the inactive group (table row / block).
export const InactiveHeadingRow = ({ colSpan, testId = 'inactive-sites-heading' }) => (
  <tr className="bg-slate-200/70" data-testid={testId}><td colSpan={colSpan} className={`px-3 py-1.5 text-left ${HEAD}`}>Inactive sites<Note /></td></tr>
);
export const InactiveBand = ({ testId = 'inactive-sites-heading' }) => (
  <p className={`rounded-lg bg-slate-200/70 px-3 py-1.5 ${HEAD}`} data-testid={testId}>Inactive sites<Note /></p>
);

export const useSiteSegment = (name, rows) => {
  const inactive = useInactiveSites();
  return useMemo(() => segmentRows(name, rows, inactive), [name, rows, inactive]);
};

// Auto-column tables: one line that adds a group's own columns (Active sites + Inactive sites = the table).
export const SegmentSubtotalRow = ({ label, rows, keys, format, cellClassName = 'py-2 px-3 whitespace-nowrap', testId }) => {
  const sums = keys.map(k => groupSum(rows, k));
  if (!sums.slice(1).some(v => v != null)) return null;
  return <tr className="border-b border-slate-200 bg-slate-50 font-semibold text-slate-700" data-testid={testId}>
    {keys.map((k, i) => <td key={k} className={cellClassName}>{i === 0 ? `${label} · ${rows.length}` : sums[i] == null ? '' : format(k, sums[i])}</td>)}
  </tr>;
};
