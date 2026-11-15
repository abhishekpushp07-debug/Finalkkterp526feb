import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronLeft, ChevronRight, ExternalLink } from 'lucide-react';
import { Button } from '../ui/button';
import { formatReportMoney as formatCurrency } from '../../services/reportMoney';
import { formatDate } from '../../services/api';

const label = value => value.replace(/_/g, ' ').replace(/\b(ytd|upi|gst|tds|fy)\b/gi, m => m.toUpperCase()).replace(/\bpct\b/gi, '%');
const MODES = { upi: 'UPI', bank: 'Bank', cash: 'Cash', neft: 'NEFT', rtgs: 'RTGS', imps: 'IMPS', cheque: 'Cheque' };
const NOWRAP = /(^|_)(date|ref|deal_ref|deal_no|receipt_no)$/;
const format = (key, value) => {
  if (value === undefined || value === '') return '—';
  if (value === null) return /mode|last4|reference|account/.test(key) ? '—' : 'Unavailable';
  if (/(^|_)mode$/.test(key) && typeof value === 'string') return MODES[value.toLowerCase()] || value;
  if ((/(^|_)date$/.test(key) || key === 'date') && /^\d{4}-\d{2}-\d{2}$/.test(value)) return formatDate(value);
  if (typeof value !== 'number') return String(value);
  if (/count|deals|days/.test(key)) return value.toLocaleString('en-IN');
  if (/pct|rate/.test(key)) return `${value}%`;
  return formatCurrency(value);
};

export const P2ReportResult = ({ result }) => {
  const [page, setPage] = useState(1);
  const rows = result.data || [];
  const size = 25;
  const pages = Math.max(1, Math.ceil(rows.length / size));
  const current = Math.min(page, pages);
  const keys = [...new Set(rows.flatMap(Object.keys))].filter(k => !k.startsWith('_') && !/(^|_)id$/.test(k));
  const shown = rows.slice((current - 1) * size, current * size);
  const sourceLink = row => row._deal_id || (row.deal_no ? row.id : null);
  const unresolved = (result.incomplete_position_count || 0) + (result.unresolved_posting_count || 0) + (result.unresolved_custody_count || 0);
  return <div className="min-w-0 max-w-full mt-4" data-testid="p2-report-result">
    <div className="border-y border-rose-200 bg-rose-50/50 p-3 mb-4">
      <p className="text-sm text-slate-800" data-testid="p2-report-basis">{result.basis}</p>
      <p className="text-xs text-slate-600 mt-1" data-testid="p2-report-period">{result.period?.from || 'All prior origins'} → {result.period?.to}</p>
      <p className="text-xs text-slate-600 mt-1" data-testid="p2-report-evidence">{result.evidence_status}</p>
      {!!unresolved && <p role="status" className="text-sm text-amber-900 mt-2" data-testid="p2-report-coverage-warning">Incomplete source coverage: {unresolved} unresolved record(s). Displayed totals are known subtotals.</p>}
    </div>
    <dl className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-5">
      {Object.entries(result.tiles || {}).map(([key, value]) => <div className="min-w-0 border-b border-slate-200 pb-3" key={key}>
        <dt className="text-xs text-slate-500 capitalize">{label(key)}</dt>
        <dd className="text-base font-semibold text-slate-900 break-words" data-testid={`p2-report-tile-${key.replace(/_/g, '-')}`}>{format(key, value)}</dd>
      </div>)}
    </dl>
    {result.period_bridge && <dl className="grid grid-cols-2 lg:grid-cols-5 gap-3 border-y py-3 mb-4" data-testid="p2-period-bridge">
      {Object.entries(result.period_bridge).map(([key, value]) => <div className="min-w-0" key={key}><dt className="text-xs text-slate-500 capitalize">{label(key)}</dt><dd className="text-sm font-semibold break-words" data-testid={`p2-bridge-${key.replace(/_/g, '-')}`}>{format(key, value)}</dd></div>)}
    </dl>}
    <p className="text-xs text-slate-500 mb-2" data-testid="p2-report-row-count">{rows.length} records · totals and exports cover the full filtered result</p>
    {!rows.length ? <p className="py-5 text-sm text-slate-500" data-testid="p2-report-empty">No matching activity or positions.</p> : <>
      <div className="hidden md:block max-w-full overflow-x-auto" data-testid="p2-report-table-container"><table className="w-full text-xs"><thead><tr>{keys.map(key => <th key={key} className="text-left p-2 border-b capitalize">{label(key)}</th>)}<th className="p-2">Source</th></tr></thead><tbody>
        {shown.map((row, index) => <tr className="border-b" key={row.id || index}>{keys.map(key => <td className={`p-2 ${NOWRAP.test(key) ? 'whitespace-nowrap' : 'max-w-56 break-words'}`} key={key} data-testid={`p2-report-cell-${(current - 1) * size + index}-${key.replace(/_/g, '-')}`}>{format(key, row[key])}</td>)}<td className="p-2">{sourceLink(row) && <Link data-testid={`p2-report-source-${(current - 1) * size + index}`} to={`/p2/${sourceLink(row)}`} aria-label="Open source deal" className="text-rose-700"><ExternalLink size={16} /></Link>}</td></tr>)}
      </tbody></table></div>
      <div className="md:hidden space-y-3">{shown.map((row, index) => <article key={row.id || index} className="border border-slate-200 rounded-lg p-3 bg-white"><dl className="grid grid-cols-2 gap-3">{keys.map(key => <div key={key} className="min-w-0"><dt className="text-xs text-slate-500 capitalize">{label(key)}</dt><dd className="text-sm break-words" data-testid={`p2-mobile-cell-${(current - 1) * size + index}-${key.replace(/_/g, '-')}`}>{format(key, row[key])}</dd></div>)}</dl>{sourceLink(row) && <Link to={`/p2/${sourceLink(row)}`} data-testid={`p2-mobile-source-${(current - 1) * size + index}`} className="inline-flex items-center gap-2 text-sm text-rose-700 mt-3">Source deal <ExternalLink size={14} /></Link>}</article>)}</div>
    </>}
    {pages > 1 && <nav className="flex justify-between items-center gap-3 mt-4" aria-label="Report pages"><Button variant="outline" disabled={current === 1} onClick={() => setPage(current - 1)} data-testid="p2-report-previous"><ChevronLeft size={16} /> Previous</Button><span className="text-xs" data-testid="p2-report-page">{current} / {pages}</span><Button variant="outline" disabled={current === pages} onClick={() => setPage(current + 1)} data-testid="p2-report-next">Next <ChevronRight size={16} /></Button></nav>}
  </div>;
};