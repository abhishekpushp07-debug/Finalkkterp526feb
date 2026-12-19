import React, { useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { ScopedControl } from '../access/ScopedControl';
import { SourceRecordLink } from './SourcePositionReport';

const money = value => value == null ? 'Not available' : new Intl.NumberFormat('en-IN', {
  style: 'currency', currency: 'INR', minimumFractionDigits: 2, maximumFractionDigits: 2,
}).format(value);
const title = key => key.replace(/_/g, ' ');
const balances = ['payable_now', 'held_retention', 'supplier_liability', 'tax_due', 'unapplied_advance', 'net_position'];

const Fields = ({ row, id }) => <dl className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-x-8 gap-y-3 min-w-0">
  {Object.entries(row).map(([key, value]) => <div key={key} className="min-w-0 border-b border-slate-100 pb-2">
    <dt className="text-xs capitalize text-slate-500">{title(key)}</dt>
    <dd className="text-sm font-medium text-slate-800 break-words [overflow-wrap:anywhere]" data-testid={`${id}-${key.replace(/_/g, '-')}`}>
      {typeof value === 'number' ? (key.endsWith('_count') ? value.toLocaleString('en-IN') : money(value)) : value == null ? 'Not available' : typeof value === 'boolean' ? (value ? 'Yes' : 'No') : String(value)}
    </dd>
  </div>)}
</dl>;

const SourceRows = ({ rows = [], name, id }) => {
  const [page, setPage] = useState(0);
  const pages = Math.max(1, Math.ceil(rows.length / 20));
  const current = Math.min(page, pages - 1);
  return <section className="space-y-3 min-w-0" data-testid={`${id}-section`}>
    <h2 className="text-base md:text-lg font-semibold text-slate-800">{name} <span className="text-sm text-slate-500" data-testid={`${id}-count`}>({rows.length})</span></h2>
    {rows.slice(current * 20, current * 20 + 20).map((row, index) => {
      const key = `${id}-${current * 20 + index}`;
      return <details key={key} className="border border-slate-200 rounded-lg p-4 min-w-0" data-testid={`${key}-details`}>
        <summary className="cursor-pointer text-sm font-semibold text-slate-800 break-words [overflow-wrap:anywhere]" data-testid={`${key}-open`}>
          {row.bill_no || row.payment_no || row.supplier || row.source_id} · {row.site || row.date}
          {row.supplier_liability != null && <span className="ml-2 text-teal-700" data-testid={`${key}-liability`}>{money(row.supplier_liability)}</span>}
        </summary>
        <div className="mt-5 space-y-3">
          <SourceRecordLink type={id === 'supplier-payments' ? 'payment' : 'bill'} id={row.invoice_id || row.source_id} testId={`${key}-source-link`} />
          <Fields row={row} id={key} />
        </div>
      </details>;
    })}
    {!rows.length && <p className="text-sm text-slate-500" data-testid={`${id}-empty`}>No records in this scope.</p>}
    {pages > 1 && <nav aria-label={`${name} pages`} className="flex items-center justify-end gap-3">
      <ScopedControl policy={{ action: 'local' }} onClick={() => setPage(current - 1)} disabled={!current} aria-label={`Previous ${name}`} title="Previous page" data-testid={`${id}-previous`} className="p-2 border rounded disabled:opacity-30 hover:bg-slate-50 transition-colors"><ChevronLeft size={18} /></ScopedControl>
      <span className="text-xs" data-testid={`${id}-page`}>{current + 1} / {pages}</span>
      <ScopedControl policy={{ action: 'local' }} onClick={() => setPage(current + 1)} disabled={current === pages - 1} aria-label={`Next ${name}`} title="Next page" data-testid={`${id}-next`} className="p-2 border rounded disabled:opacity-30 hover:bg-slate-50 transition-colors"><ChevronRight size={18} /></ScopedControl>
    </nav>}
  </section>;
};

export const SupplierReportResult = ({ data }) => {
  const sections = data.sections;
  const totals = data.tiles || sections?.summary || {};
  const coverage = data.coverage || sections?.coverage || {};
  const rows = data.table || sections?.by_supplier_site || [];
  return <div className="space-y-8 min-w-0 max-w-full" data-testid="supplier-source-report">
    <p className="text-sm text-slate-600 break-words" data-testid="supplier-report-period">{data.period?.from} → {data.period?.to} · Source settlement basis</p>
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-x-8 gap-y-5 border-y border-teal-100 py-5">
      {balances.map(key => <div key={key} className="min-w-0">
        <p className="text-xs capitalize text-slate-500">{title(key)}</p>
        <p className="text-lg font-bold text-teal-800 break-words [overflow-wrap:anywhere]" data-testid={`supplier-total-${key.replace(/_/g, '-')}`}>{money(totals[key])}</p>
      </div>)}
    </div>
    <section className="space-y-4"><h2 className="text-base md:text-lg font-semibold">Opening & period movements</h2>
      <Fields row={Object.fromEntries(Object.entries(totals).filter(([key]) => !balances.includes(key)))} id="supplier-bridge" />
    </section>
    <SourceRows rows={rows} name="Supplier & site balances" id="supplier-balances" />
    <SourceRows rows={data.invoice_positions || sections?.invoice_positions} name="Invoice sources" id="supplier-invoices" />
    <SourceRows rows={data.payment_sources || sections?.payment_sources} name="Cash sources" id="supplier-payments" />
    <SourceRows rows={data.settlement_events || sections?.settlement_events} name="Retention & tax events" id="supplier-events" />
    <details className="border-t border-slate-200 pt-4" data-testid="supplier-coverage-details">
      <summary className="text-sm font-semibold cursor-pointer" data-testid="supplier-coverage-open">Basis & source coverage</summary>
      <dl className="mt-4 space-y-3">{Object.entries(coverage).map(([key, value]) => <div key={key}>
        <dt className="text-xs capitalize text-slate-500">{title(key)}</dt><dd className="text-sm break-words" data-testid={`supplier-coverage-${key.replace(/_/g, '-')}`}>{String(value)}</dd>
      </div>)}</dl>
    </details>
  </div>;
};