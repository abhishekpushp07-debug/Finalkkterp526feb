import { BACKEND_URL } from '../../services/backendUrl';
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronLeft, ChevronRight, ExternalLink, FileSpreadsheet, FileText, LayoutList, Table2 } from 'lucide-react';
import { ScopedControl } from '../access/ScopedControl';
import axios from '../../services/managedAxios';
import { toast } from 'sonner';
import { display, label, RAW_ID } from './reportFormat';
import { SortableTable, autoColumns } from './SortableTable';
import { useInactiveSites } from '../../context/SiteContext';
import { InactiveBand, InactiveChip } from './InactiveSegment';
import { segmentPayload, segmentRows } from './siteSegments';

export const downloadSourceReport = async (data, format, readable = false) => {
  const response = await axios.post(`${BACKEND_URL}/api/export/report`,
    { data: segmentPayload(data), report_name: data.report_name, format, readable },
    { responseType: 'blob', headers: { Authorization: `Bearer ${localStorage.getItem('token')}` } });
  const url = URL.createObjectURL(response.data);
  const link = document.createElement('a');
  link.href = url;
  link.download = `${(data.report_name || 'Report').replace(/[^a-zA-Z0-9_-]/g, '_')}.${format === 'excel' ? 'xlsx' : format}`;
  link.click(); URL.revokeObjectURL(url);
};


// Stock rows carry their distinguishing facts (supplier, site, qty, value, rate, doc no) in the collapsed line.
const money = (row, keys) => { const k = keys.find(key => typeof row[key] === 'number'); return k ? display('value', row[k]) : null; };
const legacyTitle = row => row.family && (row.party || row.loan_no) ? `${label(row.family)} · ${row.party || row.loan_no}` : row.label || row.wallet_name || row.transfer_no || row.route || row.item || row.bill_no || row.receipt_no || row.fd_no || row.bg_no || row.loan_no || row.supplier || row.staff || row.staff_name || row.ref || row.site || row.month || (row.kind && label(row.kind)) || row.party || label(row.family || row.type || row.source_type || 'Source');
const titleParts = row => {
  const primary = legacyTitle(row);
  if (primary === row.item) return [row.item, row.supplier || row.party || (row.best_supplier && `Best ${row.best_supplier}${typeof row.best_rate === 'number' ? ' @ ' + display('rate', row.best_rate) : ''}`), row.site, typeof row.quantity === 'number' ? display('quantity', row.quantity, row.unit) : null,
    money(row, ['value', 'verified_line_value', 'received_value', 'stock_value']), typeof row.weighted_rate === 'number' ? `@ ${display('rate', row.weighted_rate)}` : null, row.txn_no];
  if (primary === row.site && row.txn_no) return [row.txn_no, row.type && label(row.type), row.site, money(row, ['total', 'value'])];
  if (primary === row.site) return [row.site, money(row, ['stock_value'])];
  if (primary === row.party) return [row.party, money(row, ['received_stock_value', 'value'])];
  return [primary];
};
const rowTitle = row => [...titleParts(row), row.date || row.start_date || String(row.source_id || '').slice(0, 8)].filter(Boolean).join(' · ');

const SOURCE_PATHS = { opening: '/settings/opening-balances?source_id=', wallet: '/roznamcha/ledger/', transfer: '/site-transfers/', salary_slip: '/salary/slips?source=', staff_advance: '/advances?source=', expense: '/expenses/', challan: '/challans/', bill: '/bills/', payment: '/payments/', receipt: '/receipts/', p2_deal: '/p2/', loan: '/loans?source=', fd: '/fd?source=', bg: '/bg?source=' };
// focus = { entry, date } points a wallet ledger at one Roznamcha entry.
export const sourcePath = (type, id, focus) => (id && SOURCE_PATHS[type] ? SOURCE_PATHS[type] + encodeURIComponent(id)
  + (type === 'wallet' && focus?.entry ? `?${new URLSearchParams({ entry: focus.entry, ...(focus.date ? { date: focus.date } : {}) })}` : '') : null);

export const SourceRecordLink = ({ type, id, focus, testId }) => {
  const target = sourcePath(type, id, focus);
  if (!target) return null;
  return <ScopedControl as={Link} policy={{ action: 'navigate' }} navigationTarget={target} to={target} target="_blank" rel="noopener noreferrer"
    data-testid={testId} className="inline-flex items-center gap-1 text-xs text-teal-700 hover:text-teal-900 transition-colors" title={`Open original ${type} in a new tab`}>
    <ExternalLink size={13} aria-hidden="true" />Original {['fd', 'bg', 'p2_deal'].includes(type) ? type.replace('_deal', '').toUpperCase() : label(type)}
  </ScopedControl>;
};

const Fields = ({ row, id }) => <dl className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-x-8 gap-y-3 min-w-0">
  {Object.entries(row).filter(([key, value]) => !key.startsWith('_') && !RAW_ID.test(key) && !(key === 'missing_history' && Array.isArray(value) && !value.length)).map(([key, value]) => <div key={key} className="min-w-0 border-b border-slate-100 pb-2">
    <dt className="text-xs capitalize text-slate-500">{label(key)}</dt>
    <dd className="text-sm font-medium text-slate-800 [overflow-wrap:anywhere]" data-testid={`${id}-${key.replace(/_/g, '-')}`}>{key === 'source_ids' && Array.isArray(value) ? <details data-testid={`${id}-references`}><summary className="cursor-pointer text-teal-700" data-testid={`${id}-references-toggle`}>{value.length} source references</summary><ul className="mt-2 max-h-48 overflow-y-auto space-y-1 font-mono text-xs">{value.map((reference, i) => <li key={reference + i} data-testid={`${id}-reference-${i}`}>{reference}</li>)}</ul></details> : key === 'sources' && Array.isArray(value) ? <div className="flex flex-wrap gap-3">{value.map((source, i) => <SourceRecordLink key={`${source.source_id}-${i}`} type={source.source_type} id={source.source_id} testId={`${id}-underlying-source-${i}`} />)}</div> : display(key, value, row.unit)}</dd>
  </div>)}
</dl>;

export const SourceSection = ({ name, rows, id, split = null }) => {
  const [page, setPage] = useState(0);
  const pages = Math.max(1, Math.ceil(rows.length / 20));
  const current = Math.min(page, pages - 1);
  return <section className="space-y-3 min-w-0" data-testid={`${id}-section`}>
    <h2 className="text-base md:text-lg font-semibold capitalize">{label(name)} <span className="text-sm text-slate-500" data-testid={`${id}-count`}>({rows.length})</span></h2>
    {rows.slice(current * 20, current * 20 + 20).map((row, index) => {
      const at = current * 20 + index, key = `${id}-${at}`, off = split != null && at >= split;
      if (typeof row !== 'object' || !row) return <p key={key} data-testid={key}>{String(row)}</p>;
      return <React.Fragment key={key}>
      {at === split && <InactiveBand testId={`${id}-inactive-heading`} />}
      <details className={`border border-slate-200 rounded-lg p-4 min-w-0 ${off ? 'bg-slate-50' : ''}`} data-site-status={split == null ? undefined : off ? 'inactive' : 'active'} data-testid={`${key}-details`}>
        <summary className="text-sm font-semibold cursor-pointer [overflow-wrap:anywhere] capitalize" data-testid={`${key}-open`}>
          {rowTitle(row)}{off && <InactiveChip status="inactive" testId={`${key}-inactive-chip`} />}
        </summary>
        <div className="flex flex-wrap gap-4 my-4">
          <SourceRecordLink type={row.original_source_type || row.source_type} id={row.original_source_id || row.source_id} testId={`${key}-source-link`} />
          <SourceRecordLink type="payment" id={row.related_payment_id} testId={`${key}-related-payment-link`} />
        </div>
        <Fields row={row} id={key} />
      </details></React.Fragment>;
    })}
    {!rows.length && <p className="text-sm text-slate-500" data-testid={`${id}-empty`}>No sources in this scope.</p>}
    {pages > 1 && <nav className="flex items-center justify-end gap-3" aria-label={`${label(name)} pages`}>
      <ScopedControl policy={{ action: 'local' }} onClick={() => setPage(current - 1)} disabled={!current} aria-label="Previous source page" title="Previous page" data-testid={`${id}-previous`} className="p-2 border rounded disabled:opacity-30"><ChevronLeft size={18} /></ScopedControl>
      <span className="text-xs" data-testid={`${id}-page`}>{current + 1} / {pages}</span>
      <ScopedControl policy={{ action: 'local' }} onClick={() => setPage(current + 1)} disabled={current === pages - 1} aria-label="Next source page" title="Next page" data-testid={`${id}-next`} className="p-2 border rounded disabled:opacity-30"><ChevronRight size={18} /></ScopedControl>
    </nav>}
  </section>;
};

// Table view of one section: every row in one sortable grid, with the original-source link kept.
const SourceTable = ({ name, rows, id, split = null }) => {
  const objects = rows.filter(r => r && typeof r === 'object');
  const closed = split == null ? null : new Set(rows.slice(split));
  const linked = objects.some(r => r.source_id && r.source_type);
  const columns = [...autoColumns(objects), ...(linked ? [{ key: '_source', label: 'Source', sortable: false,
    render: r => <SourceRecordLink type={r.original_source_type || r.source_type} id={r.original_source_id || r.source_id} testId={`${id}-table-link-${r.source_id}-${r.line_index ?? ''}`} /> }] : [])];
  return <section className="space-y-3 min-w-0" data-testid={`${id}-section`}>
    <h2 className="text-base md:text-lg font-semibold capitalize">{label(name)} <span className="text-sm text-slate-500" data-testid={`${id}-count`}>({rows.length})</span></h2>
    <SortableTable rows={objects} columns={columns} id={`${id}-table`} emptyText="No sources in this scope." inactive={closed ? row => closed.has(row) : null} />
  </section>;
};

const VIEW_KEY = 'sitepe.reportView';
const ViewToggle = ({ view, onPick }) => <div className="inline-flex rounded-full border border-slate-200 bg-white p-1 shadow-sm" role="group" aria-label="Report view" data-testid="source-view-toggle">
  {[['cards', 'Cards', LayoutList], ['table', 'Table', Table2]].map(([key, text, Icon]) => <button key={key} type="button" aria-pressed={view === key}
    onClick={() => onPick(key)} data-testid={`source-view-${key}`}
    className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${view === key ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'}`}>
    <Icon size={14} aria-hidden="true" />{text}</button>)}
</div>;

export const SourcePositionReport = ({ data, showExport = false, tableToggle = false }) => {
  const [exporting, setExporting] = useState(false);
  const [view, setView] = useState(() => tableToggle && localStorage.getItem(VIEW_KEY) === 'table' ? 'table' : 'cards');
  const pickView = next => { setView(next); localStorage.setItem(VIEW_KEY, next); };
  const inactive = useInactiveSites();
  const exportReport = async format => {
    setExporting(true);
    try { await downloadSourceReport(data, format); toast.success('Report exported'); }
    catch { toast.error('Report could not be exported'); }
    finally { setExporting(false); }
  };
  return <div className="space-y-8 min-w-0 max-w-full" data-testid="source-position-report">
  {showExport && <div className="flex flex-wrap gap-3 justify-end">
    <ScopedControl policy={{ action: 'export', permission: 'reports.export.export' }} onClick={() => exportReport('excel')} disabled={exporting}
      data-testid="source-report-export-excel" className="inline-flex items-center gap-2 border rounded px-3 py-2 text-sm"><FileSpreadsheet size={16} />Excel</ScopedControl>
    <ScopedControl policy={{ action: 'export', permission: 'reports.export.export' }} onClick={() => exportReport('pdf')} disabled={exporting}
      data-testid="source-report-export-pdf" className="inline-flex items-center gap-2 border rounded px-3 py-2 text-sm"><FileText size={16} />PDF</ScopedControl>
  </div>}
  <header className="space-y-2 border-b border-slate-200 pb-4">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <p className="text-sm text-slate-600" data-testid="source-position-period">{data.period?.from} → {data.period?.to}</p>
      {tableToggle && <ViewToggle view={view} onPick={pickView} />}
    </div>
    <p className="text-xs text-slate-500 [overflow-wrap:anywhere]" data-testid="source-position-basis">{data.basis}</p>
  </header>
  {Object.entries(data.sections || {}).map(([name, values]) => {
    if (name === 'missing_history' && Array.isArray(values) && !values.length) return null;
    const id = `source-${name.replace(/_/g, '-')}`;
    const seg = segmentRows(name, values, inactive), rows = seg ? seg.rows : values;
    if (Array.isArray(values) && view === 'table') return <SourceTable key={name} name={name} rows={rows} id={id} split={seg?.split} />;
    return Array.isArray(values) ? <SourceSection key={name} name={name} rows={rows} id={id} split={seg?.split} /> :
      <section key={name} className="space-y-4 min-w-0"><h2 className="text-base md:text-lg font-semibold capitalize">{label(name)}</h2>
        <Fields row={typeof values === 'object' && values ? values : { value: values }} id={id} />
      </section>;
  })}
</div>;
};