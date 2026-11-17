import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, ClipboardCopy, FileSpreadsheet, MapPin } from 'lucide-react';
import { toast } from 'sonner';
import { useSite } from '../../context/SiteContext';
import { MultiSelectDropdown } from '../../components/MultiSelectDropdown';
import { ReportShell, ReportLoadingState } from '../../components/ReportShell.jsx';
import { PALETTE } from '../../components/Theme.jsx';
import { STATUS, inr, qty, stockStatus } from '../../components/reports/reportFormat';
import { ErrorState, FieldLabel, InsightStyles, Stat, StatGrid, StatusPill, Toolbar, exportRows, insightApi, today } from '../../components/insights/InsightKit';

const PAL = PALETTE[2];
const keyOf = r => `${r.item_id}|${r.unit}`;

// Latest receipt per item+unit across purchase history: who supplied it last and at what rate.
const lastPurchases = sources => sources.reduce((acc, r) => {
  const prev = acc[keyOf(r)];
  if (r.rate != null && (!prev || `${r.date}${r.source_created_at || ''}` > `${prev.date}${prev.source_created_at || ''}`)) acc[keyOf(r)] = r;
  return acc;
}, {});

const toOrders = (positions, buys) => positions.map(p => {
  const last = buys[keyOf(p)];
  return { ...p, status: stockStatus(p), last, est: p.deficit > 0 && last ? Math.round(p.deficit * last.rate * 100) / 100 : null };
}).sort((a, b) => STATUS[a.status].rank - STATUS[b.status].rank || b.deficit - a.deficit);

const orderText = o => o.deficit > 0 ? `order ${qty(o.deficit, o.unit)}` : o.reorder_level > 0 ? 'at reorder level' : 'reorder level not set';

const OrderRow = ({ o, testId }) => <li data-testid={testId} className="grid gap-x-4 gap-y-1.5 border-t border-slate-100 px-5 py-3.5 transition-colors hover:bg-orange-50/40 md:grid-cols-[minmax(0,1.8fr)_minmax(0,1fr)_minmax(0,1fr)_minmax(0,1.6fr)_minmax(0,1fr)] md:items-center">
  <div className="flex min-w-0 items-center gap-2.5"><span className="truncate text-sm font-bold text-slate-900" title={o.item}>{o.item}</span><StatusPill status={o.status} testId={`${testId}-status`} /></div>
  <div className="text-xs text-slate-500 md:text-sm"><span className="md:hidden">In stock </span><b className="tabular-nums text-slate-800">{qty(o.quantity, o.unit)}</b>
    {o.reorder_level > 0 && <span className="block text-[11px] text-slate-400">reorder at {qty(o.reorder_level, o.unit)}</span>}</div>
  <div className={`text-sm font-extrabold tabular-nums ${o.deficit > 0 ? 'text-orange-700' : 'text-slate-400'}`} data-testid={`${testId}-order`}>{orderText(o)}</div>
  <div className="min-w-0 text-xs text-slate-600" data-testid={`${testId}-last`}>{o.last ? <><span className="block truncate font-semibold text-slate-800">{o.last.party}</span>{inr(o.last.rate)} / {o.unit} · {o.last.date}</> : <span className="text-slate-400">No purchase yet</span>}</div>
  <div className="text-sm font-bold tabular-nums text-slate-900 md:text-right" data-testid={`${testId}-est`}>{o.est != null ? inr(o.est) : <span className="text-slate-300">—</span>}</div>
</li>;

const SiteCard = ({ site, orders, index }) => {
  const est = orders.reduce((s, o) => s + (o.est || 0), 0);
  return <section data-testid={`low-stock-site-${index}`} className="insight-rise overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm" style={{ animationDelay: `${index * 70}ms` }}>
    <header className="flex flex-wrap items-center justify-between gap-3 bg-gradient-to-r from-orange-50 to-white px-5 py-4">
      <div className="flex items-center gap-3"><span className="flex h-9 w-9 items-center justify-center rounded-xl bg-white text-orange-600 shadow-sm ring-1 ring-orange-100"><MapPin size={17} /></span>
        <div><h3 className="text-base font-bold text-slate-900" data-testid={`low-stock-site-${index}-name`}>{site}</h3><p className="text-xs text-slate-500">{orders.length} item{orders.length === 1 ? ' needs' : 's need'} attention</p></div></div>
      {est > 0 && <p className="text-right"><span className="block text-[10px] font-bold uppercase tracking-[0.14em] text-slate-400">Est. order cost</span><span className="text-base font-extrabold tabular-nums text-slate-900">{inr(est)}</span></p>}
    </header>
    <div className="hidden px-5 pb-2 pt-1 text-[10px] font-bold uppercase tracking-[0.14em] text-slate-400 md:grid md:grid-cols-[minmax(0,1.8fr)_minmax(0,1fr)_minmax(0,1fr)_minmax(0,1.6fr)_minmax(0,1fr)] md:gap-x-4">
      <span>Item</span><span>In stock</span><span>Order</span><span>Last bought from</span><span className="text-right">Est. cost</span></div>
    <ol>{orders.map((o, i) => <OrderRow key={`${keyOf(o)}|${o.wp_stage_id || ''}`} o={o} testId={`low-stock-site-${index}-item-${i}`} />)}</ol>
  </section>;
};

export default function LowStockPage() {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [siteIds, setSiteIds] = useState([]);
  const [orders, setOrders] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const load = useCallback(async () => {
    setLoading(true); setError(false);
    try {
      const params = { date_to: today(), ...(siteIds.length ? { sites: siteIds.join(',') } : {}) };
      const [low, rates] = await Promise.all([insightApi.get('/api/inventory-reports/low-stock', { params }),
        insightApi.get('/api/inventory-reports/rate-history', { params: { date_from: '2000-01-01', date_to: today() } })]);
      setOrders(toOrders(low.data.sections.breakdown, lastPurchases(rates.data.sections.sources)));
    } catch { setError(true); } finally { setLoading(false); }
  }, [siteIds]);
  useEffect(() => { load(); }, [load]);
  const bySite = useMemo(() => Object.entries((orders || []).reduce((acc, o) => { (acc[o.site] = acc[o.site] || []).push(o); return acc; }, {})).sort(([a], [b]) => a.localeCompare(b)), [orders]);
  const est = (orders || []).reduce((s, o) => s + (o.est || 0), 0);
  const copyList = async () => {
    const text = [`SitePe order list · ${today()}`, ...bySite.flatMap(([site, list]) => ['', site, ...list.map(o => `• ${o.item} — ${orderText(o)} (in stock ${qty(o.quantity, o.unit)})${o.last ? ` · last ${o.last.party} @ ${inr(o.last.rate)}` : ''}`)])].join('\n');
    try { await navigator.clipboard.writeText(text); toast.success('Order list copied — paste it in WhatsApp or email'); } catch { toast.error('Copy is blocked in this browser'); }
  };
  const exportList = async () => {
    try {
      await exportRows('Low Stock Order List', orders.map(o => ({ Site: o.site, Item: o.item, Status: STATUS[o.status].label, 'In stock': qty(o.quantity, o.unit), 'Reorder level': qty(o.reorder_level, o.unit),
        'Order quantity': o.deficit > 0 ? qty(o.deficit, o.unit) : orderText(o), 'Last supplier': o.last?.party || '', 'Last rate': o.last?.rate ?? '', 'Last bought': o.last?.date || '', 'Est. cost': o.est ?? '' })));
      toast.success('Order list exported');
    } catch { toast.error('Export failed'); }
  };
  const actions = orders?.length ? <>
    <button type="button" onClick={copyList} data-testid="low-stock-copy" className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3.5 py-2 text-xs font-bold text-slate-700 transition-colors hover:bg-slate-50"><ClipboardCopy size={14} />Copy list</button>
    <button type="button" onClick={exportList} data-testid="low-stock-export" className="inline-flex items-center gap-2 rounded-full bg-slate-900 px-3.5 py-2 text-xs font-bold text-white transition-colors hover:bg-slate-700"><FileSpreadsheet size={14} />Excel</button>
  </> : null;
  return <ReportShell inset title="Low Stock Alert" subtitle="What to order, at which site, from whom" icon={AlertTriangle} palette={PAL}
    breadcrumbs={['Insight', 'Low Stock Alert']} onBack={() => navigate('/dashboard')} actions={actions} testId="low-stock-page">
    <InsightStyles />
    <div className="space-y-5">
      <Toolbar><div className="min-w-[220px]"><FieldLabel>Sites</FieldLabel>
        <MultiSelectDropdown options={(sites || []).map(x => ({ value: x.id, label: x.name }))} selected={siteIds} onChange={setSiteIds} placeholder="All Sites" allLabel="All Sites" data-testid="low-stock-sites" /></div>
        <p className="pb-2 text-xs text-slate-500">Same rule as the Low Stock report: out of stock, at or below reorder level, or negative.</p></Toolbar>
      {loading ? <ReportLoadingState palette={PAL} /> : error ? <ErrorState onRetry={load} testId="low-stock-error" /> : <>
        <StatGrid>
          <Stat label="Items to order" value={orders.length} tone={orders.length ? '#c2410c' : '#047857'} testId="low-stock-stat-items" />
          <Stat label="Sites affected" value={bySite.length} testId="low-stock-stat-sites" delay={60} />
          <Stat label="Out of stock" value={orders.filter(o => o.status === 'out' || o.status === 'negative').length} tone="#be123c" testId="low-stock-stat-out" delay={120} />
          <Stat label="Est. order cost" value={est ? inr(est) : '—'} hint="Order qty × last purchase rate" testId="low-stock-stat-cost" delay={180} />
        </StatGrid>
        {orders.length ? bySite.map(([site, list], i) => <SiteCard key={site} site={site} orders={list} index={i} />)
          : <div className="insight-rise flex flex-col items-center gap-2 rounded-3xl border border-emerald-200 bg-emerald-50 p-10 text-center" data-testid="low-stock-healthy">
            <CheckCircle2 size={28} className="text-emerald-600" /><p className="text-base font-bold text-emerald-900">All stock is above reorder level</p>
            <p className="text-sm text-emerald-800">Nothing to order right now.</p></div>}
      </>}
    </div>
  </ReportShell>;
}
