import React from 'react';
import { formatReportMoney as money } from '../../services/reportMoney';
import { SourceRecordLink } from './SourcePositionReport';

const SALARY = [['opening_salary_net', 'Opening salary due'], ['period_entitlement', '+ Salary entitlement'], ['period_recovered', '− Recovered from salary'], ['period_paid', '− Salary paid'], ['salary_due', '= Salary due'], ['salary_overpayment', 'Overpaid (asset)']];
const ADVANCE = [['opening_advance', 'Opening advance'], ['period_advance_given', '+ Advance given'], ['period_advance_settled', '− Advance settled'], ['advance_pending', '= Advance outstanding']];
const COLUMNS = [...SALARY, ...ADVANCE, ['combined_net', 'Net (salary − advance)'], ['salary_earned', 'Earned cost (period)']];
const slug = key => key.replace(/_/g, '-');

const Bridge = ({ title, items, tiles, id }) => <section className="min-w-0 space-y-3" data-testid={`${id}-bridge`}>
  <h2 className="text-base md:text-lg font-semibold text-slate-800">{title}</h2>
  <dl className="grid grid-cols-2 lg:grid-cols-3 gap-x-6 gap-y-3 border-y border-teal-100 py-4">
    {items.map(([key, label]) => <div key={key} className="min-w-0">
      <dt className="text-xs text-slate-500">{label}</dt>
      <dd className="text-base font-bold text-teal-800 break-words" data-testid={`staff-total-${slug(key)}`}>{money(tiles[`total_${key}`] ?? tiles[key])}</dd>
    </div>)}
  </dl>
</section>;

const RowSources = ({ row, sources }) => {
  const mine = sources.filter(s => s.staff_party_id === row.staff_party_id && s.site_id === row.site_id);
  if (!mine.length) return null;
  return <details className="mt-1" data-testid={`staff-row-sources-${row.staff_party_id}-${row.site_id}`}>
    <summary className="cursor-pointer text-xs text-teal-700">{mine.length} source record(s)</summary>
    <ul className="mt-1 space-y-1">{mine.map(s => <li key={s.source_id} className="text-xs text-slate-600">{s.date} · <SourceRecordLink type={s.source_type} id={s.source_id} testId={`staff-source-link-${s.source_id}`} /></li>)}</ul>
  </details>;
};

const StaffRows = ({ table, sources }) => <div className="overflow-x-auto border rounded-lg min-w-0" data-testid="staff-rows">
  <table className="w-full text-sm">
    <thead><tr className="bg-slate-50 border-b">
      <th className="text-left p-2 text-xs font-semibold text-slate-500">Staff · Site</th>
      {COLUMNS.map(([key, label]) => <th key={key} className="text-right p-2 text-xs font-semibold text-slate-500 whitespace-nowrap">{label.replace(/^[+−=] /, '')}</th>)}
    </tr></thead>
    <tbody>{table.map(row => <tr key={`${row.staff_party_id}-${row.site_id}`} className="border-b hover:bg-slate-50 transition-colors" data-testid={`staff-row-${row.staff_party_id}-${row.site_id}`}>
      <td className="p-2 align-top min-w-[180px]"><p className="font-semibold text-slate-800">{row.staff || 'Unnamed staff'}</p><p className="text-xs text-slate-500">{row.site || 'No site'}</p><RowSources row={row} sources={sources} /></td>
      {COLUMNS.map(([key]) => <td key={key} className="p-2 text-right whitespace-nowrap align-top" data-testid={`staff-cell-${slug(key)}`}>{money(row[key])}</td>)}
    </tr>)}</tbody>
  </table>
  {!table.length && <p className="text-sm text-slate-500 p-4" data-testid="staff-rows-empty">No staff salary or advance in this scope.</p>}
</div>;

export const StaffSalaryAdvanceResult = ({ data }) => {
  const tiles = data.tiles || {};
  return <div className="space-y-8 min-w-0 max-w-full" data-testid="staff-salary-advance-report">
    <p className="text-sm text-slate-600 break-words" data-testid="staff-report-period">{data.period?.from || 'All recorded history'} → {data.period?.to} · {tiles.staff_count ?? 0} staff</p>
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-8 min-w-0">
      <Bridge title="Salary due bridge" items={SALARY} tiles={tiles} id="staff-salary" />
      <Bridge title="Advance bridge" items={ADVANCE} tiles={tiles} id="staff-advance" />
    </div>
    <dl className="grid grid-cols-2 gap-6 border-b border-slate-100 pb-4">
      <div><dt className="text-xs text-slate-500">Net staff position (salary due − advance)</dt><dd className="text-lg font-bold text-slate-900" data-testid="staff-total-combined-net">{money(tiles.combined_net)}</dd></div>
      <div><dt className="text-xs text-slate-500">Salary earned in period (sirf baaki, kharcha nahi)</dt><dd className="text-lg font-bold text-slate-900" data-testid="staff-total-salary-earned">{money(tiles.total_salary_earned)}</dd></div>
    </dl>
    <StaffRows table={data.table || []} sources={data.sources || []} />
    {!!data.missing_history?.length && <p role="status" className="text-xs text-amber-900" data-testid="staff-missing-history">{data.missing_history.length} legacy record(s) without dated history are not included.</p>}
    <p className="text-xs text-slate-500 break-words" data-testid="staff-report-basis">{data.basis}</p>
  </div>;
};
