import React, { useState } from 'react';
import { FileSpreadsheet, FileText, Info } from 'lucide-react';
import { toast } from 'sonner';
import { ScopedControl } from '../access/ScopedControl';
import { downloadSourceReport, SourceRecordLink, SourceSection } from '../reports/SourcePositionReport';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { SALARY_REPORT_VIEWS } from './salaryReportConfig';

const label = key => key.replace(/_/g, ' ');
const paiseSum = (rows, key) => rows.some(r => r[key] == null) ? null : rows.reduce((t, r) => t + Math.round(Number(r[key]) * 100), 0) / 100;
const STATUS = { paid: 'bg-emerald-50 text-emerald-700', settled: 'bg-emerald-50 text-emerald-700', partial: 'bg-amber-50 text-amber-700',
  unpaid: 'bg-rose-50 text-rose-700', dues: 'bg-rose-50 text-rose-700', overpaid: 'bg-sky-50 text-sky-700' };

const StatusChip = ({ value, testId }) => <span data-testid={testId}
  className={`inline-block rounded-full px-2 py-0.5 text-[11px] font-semibold capitalize ${STATUS[String(value).toLowerCase()] || 'bg-slate-100 text-slate-600'}`}>{value || '—'}</span>;

const cellValue = (col, value) => {
  if (col.money) return formatLedgerMoney(value);
  if (col.count) return value == null ? '—' : Number(value).toLocaleString('en-IN');
  if (col.components) return value ? Object.entries(value).map(([k, v]) => `${k} ${formatLedgerMoney(v).replace('₹', '')}`).join(' · ') : '—';
  return value == null || value === '' ? '—' : String(value);
};

const Tiles = ({ tiles, summary }) => <div className="grid grid-cols-[repeat(2,minmax(0,1fr))] sm:grid-cols-3 lg:grid-cols-6 gap-3" data-testid="salary-report-tiles">
  {tiles.filter(([key]) => key in summary).map(([key, name, kind]) => <div key={key} className="bg-white border border-slate-200 rounded-xl p-3 min-w-0">
    <p className="text-[10px] uppercase tracking-wide text-slate-500 truncate">{name}</p>
    <p className="text-sm sm:text-base font-bold text-slate-900 [overflow-wrap:anywhere]" data-testid={`salary-tile-${key}`}>
      {kind === 'count' ? Number(summary[key] ?? 0).toLocaleString('en-IN') : formatLedgerMoney(summary[key])}</p>
  </div>)}
</div>;

const footer = (col, rows, summary) => col.total == null ? '' : col.total === 'sum' ? paiseSum(rows, col.key) : summary?.[col.total];

const footerText = (c, rows, summary) => {
  const value = footer(c, rows, summary);
  if (value === '') return '';
  return c.money ? formatLedgerMoney(value) : Number(value ?? 0).toLocaleString('en-IN');
};

// Phones read each row as a card; the full table stays for wider screens.
const MobileCards = ({ name, rows, columns, summary, link }) => {
  const [head, sub] = columns.filter(c => !c.money && !c.count && !c.status && !c.components);
  const numbers = columns.filter(c => c.money || c.count);
  const statusCol = columns.find(c => c.status);
  return <div className="md:hidden divide-y divide-slate-100" data-testid={`salary-mobile-${name}`}>
    {rows.map((row, i) => <article key={`${row.source_id || i}`} className="p-4 space-y-3 min-w-0" data-testid={`salary-mcard-${name}-${i}`}>
      <div className="flex items-start justify-between gap-3 min-w-0">
        <div className="min-w-0"><p className="font-semibold text-sm text-slate-900 [overflow-wrap:anywhere]">{cellValue(head, row[head.key])}</p>
          {sub && <p className="text-xs text-slate-500 [overflow-wrap:anywhere]">{cellValue(sub, row[sub.key])}</p>}</div>
        {statusCol && <StatusChip value={row[statusCol.key]} testId={`salary-mcard-${name}-${i}-status`} />}
      </div>
      {row.earnings && <p className="text-xs text-slate-500 [overflow-wrap:anywhere]">{cellValue({ components: true }, row.earnings)}</p>}
      <dl className="grid grid-cols-[repeat(2,minmax(0,1fr))] gap-x-4 gap-y-2">{numbers.map(c => <div key={c.key} className="min-w-0">
        <dt className="text-[10px] uppercase tracking-wide text-slate-400">{c.label}</dt>
        <dd className="text-sm font-medium tabular-nums text-slate-800" data-testid={`salary-mcard-${name}-${i}-${c.key}`}>{cellValue(c, row[c.key])}</dd></div>)}</dl>
      {link && <SourceRecordLink type={row.source_type} id={row.source_id} testId={`salary-mcard-${name}-${i}-source`} />}
    </article>)}
    <dl className="p-4 bg-slate-100 grid grid-cols-[repeat(2,minmax(0,1fr))] gap-x-4 gap-y-2" data-testid={`salary-mobile-total-${name}`}>{numbers.filter(c => footerText(c, rows, summary) !== '').map(c => <div key={c.key} className="min-w-0">
      <dt className="text-[10px] uppercase tracking-wide text-slate-500">Total {c.label}</dt>
      <dd className="text-sm font-bold tabular-nums">{footerText(c, rows, summary)}</dd></div>)}</dl>
  </div>;
};

const SalaryTable = ({ name, rows, columns, summary, link }) => <section className="bg-white border border-slate-200 rounded-xl min-w-0 overflow-hidden" data-testid={`salary-table-${name}`}>
  <h3 className="px-4 py-2 bg-slate-50 border-b text-xs font-semibold uppercase text-slate-700">{label(name)} <span className="text-slate-400" data-testid={`salary-table-${name}-count`}>({rows.length})</span></h3>
  {!rows.length ? <p className="p-4 text-sm text-slate-500" data-testid={`salary-table-${name}-empty`}>No entries in this scope.</p> : <>
  <MobileCards name={name} rows={rows} columns={columns} summary={summary} link={link} />
  <div className="hidden md:block overflow-x-auto max-w-full">
    <table className="w-full text-xs">
      <thead><tr className="bg-slate-800 text-white">{columns.map(c => <th key={c.key} className={`p-2 whitespace-nowrap font-semibold ${c.money || c.count ? 'text-right' : 'text-left'}`}>{c.label}</th>)}
        {link && <th className="p-2 text-left">Source</th>}</tr></thead>
      <tbody>{rows.map((row, i) => <tr key={`${row.source_id || i}`} className="border-b border-slate-100 hover:bg-slate-50 transition-colors" data-testid={`salary-row-${name}-${i}`}>
        {columns.map(c => <td key={c.key} className={`p-2 ${c.components ? 'min-w-[180px]' : 'whitespace-nowrap'} ${c.money || c.count ? 'text-right tabular-nums' : ''}`} data-testid={`salary-cell-${name}-${i}-${c.key}`}>
          {c.status ? <StatusChip value={row[c.key]} /> : cellValue(c, row[c.key])}</td>)}
        {link && <td className="p-2 whitespace-nowrap"><SourceRecordLink type={row.source_type} id={row.source_id} testId={`salary-row-${name}-${i}-source`} /></td>}
      </tr>)}</tbody>
      <tfoot><tr className="bg-slate-100 font-bold">{columns.map((c, i) => <td key={c.key} className={`p-2 whitespace-nowrap ${c.money || c.count ? 'text-right tabular-nums' : ''}`} data-testid={`salary-total-${name}-${c.key}`}>
        {i === 0 ? 'Total' : c.money || c.count ? footerText(c, rows, summary) : ''}</td>)}
        {link && <td />}</tr></tfoot>
    </table>
  </div></>}
</section>;

const Bridge = ({ summary }) => {
  const line = (key, name, sign = '') => <div className="flex justify-between gap-4 py-1.5 border-b border-slate-100 last:border-0">
    <span className="text-slate-600">{sign} {name}</span><span className="font-semibold tabular-nums" data-testid={`salary-bridge-${key}`}>{formatLedgerMoney(summary[key])}</span></div>;
  return <section className="bg-white border border-slate-200 rounded-xl p-4 text-sm grid md:grid-cols-2 gap-6" data-testid="salary-bridge">
    <div>{line('total_earnings', 'Earnings (= gross)')}{line('employee_deductions', 'Employee deductions', '−')}{line('entitlement_before_recovery', 'Entitlement', '=')}
      {line('advance_recovered', 'Advance recovered', '−')}{line('net_payable', 'Net payable to staff', '=')}</div>
    <div>{line('gross', 'Gross')}{line('employer_pf', 'Employer PF', '+')}{line('employer_esi', 'Employer ESI', '+')}{line('ctc', 'Cost to company', '=')}</div>
  </section>;
};

export const SalaryReportView = ({ code, data }) => {
  const [exporting, setExporting] = useState(false);
  const view = SALARY_REPORT_VIEWS[code];
  const sections = data.sections || {};
  const summary = sections.summary || {};
  const sources = (view.sources || []).filter(name => (sections[name] || []).length);
  const exportReport = async format => {
    setExporting(true);
    try { await downloadSourceReport(data, format, true); toast.success('Report exported'); }
    catch { toast.error('Report could not be exported'); }
    finally { setExporting(false); }
  };
  return <div className="space-y-5 min-w-0 max-w-full" data-testid="salary-report-view">
    <header className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
      <div className="min-w-0 space-y-1">
        <p className="text-sm font-medium text-slate-700" data-testid="salary-report-period">{data.period?.from} → {data.period?.to}</p>
        <p className="text-xs text-slate-500 flex gap-1.5 [overflow-wrap:anywhere]" data-testid="salary-report-basis"><Info size={14} className="shrink-0 mt-0.5" />{data.basis}</p>
      </div>
      <div className="flex gap-2 shrink-0">
        {['excel', 'pdf'].map(format => <ScopedControl key={format} policy={{ action: 'export', permission: 'reports.export.export' }} onClick={() => exportReport(format)} disabled={exporting}
          data-testid={`salary-export-${format}`} className="inline-flex items-center gap-2 border border-slate-300 rounded-lg px-3 py-1.5 text-xs font-medium hover:bg-slate-50 transition-colors disabled:opacity-50">
          {format === 'excel' ? <FileSpreadsheet size={15} /> : <FileText size={15} />}{format === 'excel' ? 'Excel' : 'PDF'}</ScopedControl>)}
      </div>
    </header>
    <Tiles tiles={view.tiles} summary={summary} />
    {view.bridge && <Bridge summary={summary} />}
    {view.tables.map(name => <SalaryTable key={name} name={name} rows={sections[name] || []} columns={view.columns} summary={name === view.tables[0] && !view.bridge ? summary : null} link={view.link} />)}
    {sources.length > 0 && <details className="bg-white border border-slate-200 rounded-xl p-4 min-w-0" data-testid="salary-sources">
      <summary className="cursor-pointer text-sm font-semibold text-teal-700" data-testid="salary-sources-toggle">Source entries behind these figures</summary>
      <div className="mt-4 space-y-6">{sources.map(name => <SourceSection key={name} name={name} rows={sections[name]} id={`salary-source-${name.replace(/_/g, '-')}`} />)}</div>
    </details>}
  </div>;
};
