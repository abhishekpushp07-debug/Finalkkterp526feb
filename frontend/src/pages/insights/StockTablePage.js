import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileSpreadsheet, Grid3x3, Rows3, Table2 } from 'lucide-react';
import { toast } from 'sonner';
import { MultiSelectDropdown } from '../../components/MultiSelectDropdown';
import { ReportShell, ReportLoadingState } from '../../components/ReportShell.jsx';
import { PALETTE } from '../../components/Theme.jsx';
import { SortableTable } from '../../components/reports/SortableTable';
import { STATUS, inr, qty, stockStatus } from '../../components/reports/reportFormat';
import { Chip, ErrorState, FieldLabel, InsightStyles, Stat, StatGrid, StatusPill, Toolbar, exportRows, insightApi, today, useScopedSites } from '../../components/insights/InsightKit';

const PAL = PALETTE[6];
const FILTERS = [['all', 'All'], ['attention', 'Needs attention'], ['low', 'Low'], ['out', 'Out of stock'], ['negative', 'Negative'], ['ok', 'In stock']];
const keep = (f, r) => f === 'all' || (f === 'attention' ? r.status !== 'ok' : r.status === f);

const COLUMNS = [
  { key: 'item', label: 'Item', align: 'left', strong: true, render: r => <span className="whitespace-nowrap">{r.item}</span> },
  { key: 'site', label: 'Site', align: 'left', render: r => <span className="whitespace-nowrap">{r.site}</span> },
  { key: 'quantity', label: 'Quantity', strong: true },
  { key: 'avg_rate', label: 'Avg rate', total: false, render: r => (r.avg_rate != null ? `${inr(r.avg_rate)} / ${r.unit}` : '—') },
  { key: 'value', label: 'Value', total: 'money' },
  { key: 'reorder_level', label: 'Reorder at', total: false, render: r => (r.reorder_level > 0 ? qty(r.reorder_level, r.unit) : <span className="text-slate-300">Not set</span>) },
  { key: 'status', label: 'Status', align: 'left', total: false, firstDir: 'asc', value: r => STATUS[r.status].rank, render: r => <StatusPill status={r.status} /> },
  { key: 'last_movement', label: 'Last movement', align: 'left' },
];

// One row per item+unit, one column per site: the whole company's stock at a glance (units never mixed).
const Matrix = ({ rows }) => {
  const sites = [...new Map(rows.map(r => [r.site_id, r.site])).entries()].sort((a, b) => a[1].localeCompare(b[1]));
  const items = Object.values(rows.reduce((acc, r) => { const k = `${r.item_id}|${r.unit}`; (acc[k] = acc[k] || { item: r.item, unit: r.unit, key: k, cells: {} }).cells[r.site_id] = [...(acc[k].cells[r.site_id] || []), r]; return acc; }, {}))
    .sort((a, b) => a.item.localeCompare(b.item));
  const sum = (list, f) => list.reduce((s, r) => s + (r[f] || 0), 0);
  return <div className="max-h-[70vh] overflow-auto rounded-2xl border border-slate-200 bg-white shadow-sm" data-testid="stock-matrix">
    <table className="w-full border-collapse text-sm">
      <thead className="sticky top-0 z-20 bg-slate-50/95 backdrop-blur"><tr>
        <th className="sticky left-0 z-30 bg-slate-50 px-4 py-3 text-left text-[11px] font-bold uppercase tracking-wider text-slate-500">Item</th>
        {sites.map(([id, name]) => <th key={id} className="whitespace-nowrap px-4 py-3 text-right text-[11px] font-bold uppercase tracking-wider text-slate-500">{name}</th>)}
        <th className="whitespace-nowrap px-4 py-3 text-right text-[11px] font-bold uppercase tracking-wider text-slate-900">Company total</th></tr></thead>
      <tbody>{items.map((it, i) => { const all = Object.values(it.cells).flat(); return <tr key={it.key} data-testid={`stock-matrix-row-${i}`} className="border-t border-slate-100 hover:bg-cyan-50/40">
        <td className="sticky left-0 z-10 bg-white px-4 py-2.5 font-semibold text-slate-900"><span className="block max-w-[220px] truncate" title={it.item}>{it.item}</span><span className="text-[11px] font-normal text-slate-400">{it.unit}</span></td>
        {sites.map(([id]) => { const c = it.cells[id]; if (!c) return <td key={id} className="px-4 py-2.5 text-right text-slate-300">—</td>;
          const st = c.map(r => r.status).sort((a, b) => STATUS[a].rank - STATUS[b].rank)[0];
          return <td key={id} className="whitespace-nowrap px-4 py-2.5 text-right tabular-nums" data-testid={`stock-matrix-cell-${i}-${id}`}>
            <span className="font-bold" style={{ color: STATUS[st].color }}>{qty(Math.round(sum(c, 'quantity') * 10000) / 10000, it.unit)}</span>
            <span className="block text-[11px] text-slate-400">{inr(sum(c, 'known_value'))}</span></td>; })}
        <td className="whitespace-nowrap bg-slate-50/60 px-4 py-2.5 text-right font-extrabold tabular-nums text-slate-900">{qty(Math.round(sum(all, 'quantity') * 10000) / 10000, it.unit)}
          <span className="block text-[11px] font-semibold text-slate-500">{inr(sum(all, 'known_value'))}</span></td>
      </tr>; })}</tbody>
    </table>
    {!items.length && <p className="px-4 py-8 text-center text-sm text-slate-500" data-testid="stock-matrix-empty">No stock positions match.</p>}
  </div>;
};

export default function StockTablePage() {
  const navigate = useNavigate();
  const sites = useScopedSites();
  const [siteIds, setSiteIds] = useState([]);
  const [asOf, setAsOf] = useState(today());
  const [filter, setFilter] = useState('all');
  const [view, setView] = useState('list');
  const [rows, setRows] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const load = useCallback(async () => {
    setLoading(true); setError(false);
    try {
      const params = { date_to: asOf || today(), ...(siteIds.length ? { sites: siteIds.join(',') } : {}) };
      const res = await insightApi.get('/api/inventory-reports/valuation', { params });
      setRows(res.data.sections.breakdown.map(p => ({ ...p, status: stockStatus(p), __key: `${p.site_id}|${p.item_id}|${p.unit}|${p.wp_stage_id || ''}` })));
    } catch { setError(true); } finally { setLoading(false); }
  }, [siteIds, asOf]);
  useEffect(() => { load(); }, [load]);
  const shown = useMemo(() => (rows || []).filter(r => keep(filter, r)), [rows, filter]);
  const counts = useMemo(() => Object.fromEntries(FILTERS.map(([k]) => [k, (rows || []).filter(r => keep(k, r)).length])), [rows]);
  const value = (rows || []).reduce((s, r) => s + (r.known_value || 0), 0);
  const exportList = async () => {
    try {
      await exportRows('Stock Table', shown.map(r => ({ Item: r.item, Site: r.site, Quantity: r.quantity, Unit: r.unit, 'Avg rate': r.avg_rate, Value: r.value,
        'Reorder level': r.reorder_level, Status: STATUS[r.status].label, 'Last movement': r.last_movement })));
      toast.success('Stock table exported');
    } catch { toast.error('Export failed'); }
  };
  const actions = rows?.length ? <button type="button" onClick={exportList} data-testid="stock-table-export" className="inline-flex items-center gap-2 rounded-full bg-slate-900 px-3.5 py-2 text-xs font-bold text-white transition-colors hover:bg-slate-700"><FileSpreadsheet size={14} />Excel</button> : null;
  return <ReportShell inset wide title="Stock Table" subtitle="Every item at every site, sortable in one view" icon={Table2} palette={PAL}
    breadcrumbs={['Insight', 'Stock Table']} onBack={() => navigate('/dashboard')} actions={actions} testId="stock-table-page">
    <InsightStyles />
    <div className="space-y-5">
      <Toolbar>
        <div className="min-w-[220px]"><FieldLabel>Sites</FieldLabel>
          <MultiSelectDropdown options={(sites || []).map(x => ({ value: x.id, label: x.name }))} selected={siteIds} onChange={setSiteIds} placeholder="All Sites" allLabel="All Sites" data-testid="stock-table-sites" /></div>
        <label><FieldLabel>Stock as of</FieldLabel>
          <input type="date" value={asOf} max={today()} onChange={e => setAsOf(e.target.value)} data-testid="stock-table-as-of" className="rounded-full border border-slate-200 bg-white px-3.5 py-2 text-sm" /></label>
        <div className="ml-auto"><FieldLabel>View</FieldLabel><div className="flex gap-2">
          <Chip active={view === 'list'} onClick={() => setView('list')} data-testid="stock-view-list"><Rows3 size={13} />List</Chip>
          <Chip active={view === 'matrix'} onClick={() => setView('matrix')} data-testid="stock-view-matrix"><Grid3x3 size={13} />Item × Site</Chip></div></div>
      </Toolbar>
      {loading ? <ReportLoadingState palette={PAL} /> : error ? <ErrorState onRetry={load} testId="stock-table-error" /> : <>
        <StatGrid>
          <Stat label="Stock positions" value={rows.length} testId="stock-stat-positions" />
          <Stat label="Distinct items" value={new Set(rows.map(r => r.item_id)).size} testId="stock-stat-items" delay={60} />
          <Stat label="Stock value" value={inr(value)} tone="#0e7490" testId="stock-stat-value" delay={120} />
          <Stat label="Needs attention" value={counts.attention} tone={counts.attention ? '#c2410c' : '#047857'} hint="Low, out or negative" testId="stock-stat-attention" delay={180} />
        </StatGrid>
        <div className="flex flex-wrap gap-2" data-testid="stock-status-filters">{FILTERS.map(([k, text]) => <Chip key={k} active={filter === k} count={counts[k]} onClick={() => setFilter(k)} data-testid={`stock-filter-${k}`}>{text}</Chip>)}</div>
        {view === 'list' ? <SortableTable key={filter} rows={shown} columns={COLUMNS} id="stock-table" initialSort={{ key: 'value', dir: 'desc' }} emptyText="No stock positions match." />
          : <Matrix rows={shown} />}
      </>}
    </div>
  </ReportShell>;
}
