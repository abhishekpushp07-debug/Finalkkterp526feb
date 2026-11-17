import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { BadgeIndianRupee, Receipt, Search, TrendingDown } from 'lucide-react';
import { useSite } from '../../context/SiteContext';
import { ReportShell, ReportLoadingState } from '../../components/ReportShell.jsx';
import { PALETTE } from '../../components/Theme.jsx';
import { SortableTable } from '../../components/reports/SortableTable';
import { inr, qty } from '../../components/reports/reportFormat';
import { Chip, ErrorState, FieldLabel, InsightStyles, Stat, StatGrid, Toolbar, daysAgo, fyStart, insightApi, today } from '../../components/insights/InsightKit';

const PAL = PALETTE[1];
const RANGES = [['all', 'All time', () => '2000-01-01'], ['fy', 'This FY', fyStart], ['d90', 'Last 90 days', () => daysAgo(90)]];
const groupKey = r => `${r.item_id}|${r.unit}|${r.rate_basis}`;

const SupplierRow = ({ s, top, unit, testId }) => {
  const best = s.rank === 1;
  return <li data-testid={testId} className="rounded-2xl border border-slate-100 bg-slate-50/60 px-3.5 py-3">
    <div className="flex items-center gap-3">
      <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[11px] font-extrabold ${best ? 'bg-emerald-600 text-white' : 'bg-white text-slate-500 ring-1 ring-slate-200'}`}>{s.rank}</span>
      <span className="min-w-0 flex-1 truncate text-sm font-semibold text-slate-800" title={s.supplier}>{s.supplier}</span>
      <span className="text-sm font-extrabold tabular-nums text-slate-900" data-testid={`${testId}-rate`}>{s.weighted_rate != null ? inr(s.weighted_rate) : '—'}</span>
    </div>
    <div className="ml-9 mt-2 h-1.5 overflow-hidden rounded-full bg-slate-200/70" aria-hidden="true">
      <div className={`h-full rounded-full ${best ? 'bg-emerald-500' : 'bg-violet-400'}`} style={{ width: `${s.weighted_rate && top ? Math.max(6, (s.weighted_rate / top) * 100) : 6}%`, transition: 'width .8s cubic-bezier(.2,.7,.2,1)' }} />
    </div>
    <div className="ml-9 mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-slate-500">
      <span>{best ? 'Best rate' : <b className="text-rose-600" data-testid={`${testId}-above`}>+{s.above_best_pct ?? '—'}% vs best</b>}</span>
      {s.quantity != null && <span>Bought {qty(s.quantity, unit)}</span>}
      {s.latest_rate != null && <span>Last {inr(s.latest_rate)} · {s.latest_date}</span>}
      {!best && s.paid_above_best > 0 && <span className="font-semibold text-rose-600" data-testid={`${testId}-extra`}>Paid {inr(s.paid_above_best)} extra</span>}
    </div>
  </li>;
};

const MaterialCard = ({ cmp, suppliers, index }) => <article data-testid={`material-card-${index}`} className="insight-rise min-w-0 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm transition-shadow hover:shadow-md" style={{ animationDelay: `${Math.min(index, 8) * 60}ms` }}>
  <header className="flex items-start justify-between gap-3">
    <div className="min-w-0">
      <h3 className="text-base font-bold text-slate-900 [overflow-wrap:anywhere]" data-testid={`material-card-${index}-name`}>{cmp.item}</h3>
      <p className="text-xs text-slate-500">per {cmp.unit} · {cmp.suppliers_compared} supplier{cmp.suppliers_compared === 1 ? '' : 's'}</p>
    </div>
    {cmp.spread_pct != null && <span className="shrink-0 rounded-full bg-rose-50 px-2.5 py-1 text-[11px] font-bold text-rose-700" data-testid={`material-card-${index}-spread`}>{cmp.spread_pct}% spread</span>}
  </header>
  <div className="mt-4 flex items-center gap-3 rounded-2xl bg-emerald-50 px-4 py-3" data-testid={`material-card-${index}-best`}>
    <TrendingDown size={18} className="shrink-0 text-emerald-600" aria-hidden="true" />
    <div className="min-w-0">
      <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-emerald-700">Best rate</p>
      <p className="text-lg font-extrabold tabular-nums text-emerald-900">{cmp.best_rate != null ? `${inr(cmp.best_rate)} / ${cmp.unit}` : 'Not available'}</p>
      <p className="truncate text-xs text-emerald-800">{cmp.best_supplier || '—'}</p>
    </div>
  </div>
  <ol className="mt-4 space-y-2.5">{suppliers.map(s => <SupplierRow key={s.supplier_id} s={s} top={cmp.highest_rate} unit={cmp.unit} testId={`material-card-${index}-supplier-${s.rank}`} />)}</ol>
</article>;

const FEE_COLUMNS = [
  { key: 'item', label: 'Fee / charge', align: 'left', strong: true }, { key: 'supplier', label: 'Paid to', align: 'left' },
  { key: 'quantity', label: 'Qty', total: false }, { key: 'verified_line_value', label: 'Billed' },
  { key: 'weighted_rate', label: 'Rate', total: false }, { key: 'latest_date', label: 'Last billed', align: 'left' },
];

const FeesGroup = ({ rows }) => <details className="insight-rise rounded-3xl border border-slate-200 bg-white p-5 shadow-sm" data-testid="fees-group">
  <summary className="flex cursor-pointer list-none items-center justify-between gap-3" data-testid="fees-group-toggle">
    <span className="flex items-center gap-3"><span className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-50 text-amber-700"><Receipt size={17} /></span>
      <span><span className="block text-sm font-bold text-slate-900">Fees, charges & services</span>
        <span className="block text-xs text-slate-500">Not materials — kept out of rate ranking</span></span></span>
    <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-bold text-slate-600" data-testid="fees-group-count">{rows.length}</span>
  </summary>
  <div className="mt-4"><SortableTable rows={rows.map(r => ({ ...r, __key: `${r.supplier_id}|${groupKey(r)}` }))} columns={FEE_COLUMNS} id="fees-table" dense /></div>
</details>;

export default function MaterialRatesPage() {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [range, setRange] = useState('all');
  const [site, setSite] = useState('');
  const [query, setQuery] = useState('');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const load = useCallback(async () => {
    setLoading(true); setError(false);
    try {
      const params = { from_date: RANGES.find(r => r[0] === range)[2](), to_date: today(), ...(site ? { site_id: site } : {}) };
      setData((await insightApi.get('/api/reports/parties/rate-comparison', { params })).data);
    } catch { setError(true); } finally { setLoading(false); }
  }, [range, site]);
  useEffect(() => { load(); }, [load]);
  const cards = useMemo(() => {
    if (!data) return [];
    const bySupplier = {};
    data.sections.supplier_rates.forEach(r => { (bySupplier[groupKey(r)] = bySupplier[groupKey(r)] || []).push(r); });
    const q = query.trim().toLowerCase();
    return data.sections.comparisons.map(c => ({ cmp: c, suppliers: bySupplier[groupKey(c)] || [] }))
      .filter(({ cmp, suppliers }) => !q || cmp.item.toLowerCase().includes(q) || suppliers.some(s => s.supplier.toLowerCase().includes(q)))
      .sort((a, b) => (b.cmp.spread_pct ?? -1) - (a.cmp.spread_pct ?? -1) || a.cmp.item.localeCompare(b.cmp.item));
  }, [data, query]);
  const s = data?.sections.summary;
  return <ReportShell inset title="Material Rates" subtitle="Real materials only · best supplier rate per item" icon={BadgeIndianRupee} palette={PAL}
    breadcrumbs={['Insight', 'Material Rates']} onBack={() => navigate('/dashboard')} testId="material-rates-page">
    <InsightStyles />
    <div className="space-y-5">
      <Toolbar>
        <div><FieldLabel>Period</FieldLabel><div className="flex flex-wrap gap-2">{RANGES.map(([key, text]) => <Chip key={key} active={range === key} onClick={() => setRange(key)} data-testid={`material-range-${key}`}>{text}</Chip>)}</div></div>
        <label className="min-w-[180px]"><FieldLabel>Site</FieldLabel>
          <select value={site} onChange={e => setSite(e.target.value)} data-testid="material-site-select" className="w-full rounded-full border border-slate-200 bg-white px-3.5 py-2 text-sm">
            <option value="">All sites</option>{(sites || []).map(x => <option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
        <label className="relative min-w-[200px] flex-1"><FieldLabel>Find</FieldLabel>
          <Search size={14} className="absolute bottom-2.5 left-3 text-slate-400" aria-hidden="true" />
          <input value={query} onChange={e => setQuery(e.target.value)} placeholder="Material or supplier…" data-testid="material-search"
            className="w-full rounded-full border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm outline-none focus:border-violet-400" /></label>
      </Toolbar>
      {loading ? <ReportLoadingState palette={PAL} /> : error ? <ErrorState onRetry={load} testId="material-rates-error" /> : <>
        <StatGrid>
          <Stat label="Materials compared" value={s.items_compared} testId="material-stat-compared" />
          <Stat label="With 2+ suppliers" value={s.items_with_multiple_suppliers} hint="Where choosing matters" testId="material-stat-multi" delay={60} />
          <Stat label="Paid above best rate" value={s.paid_above_best_rate != null ? inr(s.paid_above_best_rate) : 'Not available'} tone={s.paid_above_best_rate > 0 ? '#be123c' : '#047857'}
            hint="vs best supplier, same qty" testId="material-stat-extra" delay={120} />
          <Stat label="Fees & charges" value={s.fee_and_charge_lines} hint="Listed separately below" testId="material-stat-fees" delay={180} />
        </StatGrid>
        {cards.length ? <div className="grid gap-4 lg:grid-cols-2" data-testid="material-cards">{cards.map((c, i) => <MaterialCard key={groupKey(c.cmp)} {...c} index={i} />)}</div>
          : <p className="rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500" data-testid="material-empty">{query ? 'No material or supplier matches your search.' : 'No billed material lines in this period.'}</p>}
        {data.sections.fees_and_charges.length > 0 && <FeesGroup rows={data.sections.fees_and_charges} />}
        <p className="text-xs text-slate-500" data-testid="material-basis">{data.basis}</p>
      </>}
    </div>
  </ReportShell>;
}
