import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { inventoryAPI, formatCurrency } from '../services/api';
import { ArrowLeft, Package, Loader2, Download, TrendingUp, TrendingDown, ArrowLeftRight, IndianRupee } from 'lucide-react';
import { Button } from '../components/ui/button';
import PeriodDropdown from '../components/PeriodDropdown';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { exportSummaryDetail, todayText } from '../components/reports/rangeExportKit';
import { toast } from 'sonner';

const CARD = { background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 12, border: '1px solid rgba(5,150,105,0.1)', boxShadow: '0 2px 8px rgba(5,150,105,0.08)', overflow: 'hidden' };
const TH = 'px-4 py-3 text-sm font-semibold text-slate-600';
const INBOUND = new Set(['grn_receive', 'bill_receive', 'transfer_in', 'adjustment_plus', 'opening_stock', 'return_in']);
const TYPE_LABEL = { grn_receive: 'GRN receive', bill_receive: 'Bill receive', transfer_in: 'Transfer in', adjustment_plus: 'Adjustment +', opening_stock: 'Opening stock',
  return_in: 'Return in', consumption: 'Consumption', issue: 'Issue', transfer_out: 'Transfer out', adjustment_minus: 'Adjustment −', return_out: 'Return out' };

const ExportButtons = ({ onExport, testId }) => (
  <div className="flex gap-2">
    {['excel', 'pdf'].map(fmt => (
      <Button key={fmt} variant="outline" size="sm" data-testid={`${testId}-export-${fmt}`} onClick={() => onExport(fmt)}>
        <Download className="w-4 h-4 mr-2" />{fmt === 'excel' ? 'Excel' : 'PDF'}
      </Button>
    ))}
  </div>
);

const Tile = ({ label, value, tone }) => (
  <div style={{ padding: 14, background: 'linear-gradient(145deg,#f8fafc,#eef2ff)', borderRadius: 12, border: '1px solid rgba(37,99,235,0.1)' }}>
    <p className="text-sm text-slate-500">{label}</p>
    <p className={`text-2xl font-bold ${tone}`}>{value}</p>
  </div>
);

const Empty = ({ icon: Icon, title, text }) => (
  <div style={{ padding: '48px 20px', textAlign: 'center', background: 'linear-gradient(145deg,#f0fdf4,#e0f2fe)', borderRadius: 12 }}>
    <Icon className="w-16 h-16 mx-auto text-slate-300 mb-4" />
    <h3 className="text-lg font-semibold text-slate-600">{title}</h3>
    <p className="text-slate-400">{text}</p>
  </div>
);

// Report numbers: 2 decimals on screen and in Excel/PDF.
const r2 = v => Math.round((Number(v) || 0) * 100) / 100;
const TWO = new Intl.NumberFormat('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const qty2 = v => TWO.format(r2(v));
const rate2 = v => `₹${TWO.format(r2(v))}`;

// Any number of sites; the server adds them up (2 sites = each site's own total, added).
const SitePick = ({ sites, selected, onChange }) => (
  <MultiSelectDropdown options={sites.map(s => ({ value: s.id, label: siteLabel(s) }))} selected={selected} onChange={onChange} placeholder="All Sites" allLabel="All Sites" data-testid="inventory-site-filter" />
);

// Stock Valuation: the stock on hand today, item by item (API: data[] with total_qty / total_value and its site lines).
const ValuationReportTab = ({ sites }) => {
  const [report, setReport] = useState({ data: [], total_value: 0, total_qty: 0 });
  const [loading, setLoading] = useState(false);
  const [selectedSite, setSelectedSite] = useState([]);

  const loadReport = useCallback(async () => {
    setLoading(true);
    try {
      const res = await inventoryAPI.getValuationReport(selectedSite.length ? selectedSite.join(',') : undefined);
      setReport({ data: res.data.data || [], total_value: res.data.total_value || 0, total_qty: res.data.total_qty || 0 });
    } catch { toast.error('Failed to load valuation report'); }
    finally { setLoading(false); }
  }, [selectedSite]);

  useEffect(() => { loadReport(); }, [loadReport]);

  const rate = item => (item.total_qty ? r2(item.total_value / item.total_qty) : 0);
  const totalQty = report.total_qty;
  const onExport = fmt => exportSummaryDetail(fmt, {
    filename: 'stock_valuation', title: 'Stock Valuation', period: `As on ${todayText()}`,
    summary: { totals: [['Items', report.data.length], ['Total Value', r2(report.total_value)]], head: ['Item', 'Unit', 'Qty', 'Avg Rate', 'Value'],
      rows: report.data.map(i => [i.item_name, i.unit, r2(i.total_qty), rate(i), r2(i.total_value)]) },
    detail: { head: ['Item', 'Site', 'Qty', 'Avg Rate', 'Value'], rows: report.data.flatMap(i => (i.sites || []).map(s => [i.item_name, s.site_name || '', r2(s.quantity), r2(s.avg_rate), r2(s.value)])) },
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4" style={{ overflow: 'visible' }}>
        <SitePick sites={sites} selected={selectedSite} onChange={setSelectedSite} />
        <ExportButtons onExport={onExport} testId="inventory-valuation" />
      </div>
      <p className="text-xs text-slate-500" data-testid="inventory-valuation-as-on">Aaj ki position · as on {todayText()}</p>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Tile label="Total Items" value={report.data.length} tone="text-sky-600" />
        <Tile label="Total Quantity" value={qty2(totalQty)} tone="text-emerald-600" />
        <Tile label="Total Value" value={formatCurrency(report.total_value)} tone="text-amber-600" />
      </div>
      {loading ? <div className="flex items-center justify-center h-48"><Loader2 className="w-8 h-8 animate-spin text-sky-500" /></div>
        : report.data.length === 0 ? <Empty icon={Package} title="No Stock Data" text="No inventory items found for the selected criteria" />
        : (
          <div style={CARD} className="overflow-x-auto">
            <table className="w-full" data-testid="inventory-valuation-table">
              <thead className="bg-slate-50 border-b">
                <tr><th className={`text-left ${TH}`}>Item</th><th className={`text-left ${TH}`}>Sites</th><th className={`text-right ${TH}`}>Qty</th>
                  <th className={`text-left ${TH}`}>Unit</th><th className={`text-right ${TH}`}>Avg Rate</th><th className={`text-right ${TH}`}>Value</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {report.data.map(item => (
                  <tr key={item.item_id} className="hover:bg-slate-50">
                    <td className="px-4 py-3"><div className="flex items-center gap-2"><Package className="w-4 h-4 text-amber-500" /><span className="font-medium text-slate-800">{item.item_name}</span></div></td>
                    <td className="px-4 py-3 text-sm text-slate-600">{[...new Set((item.sites || []).map(s => s.site_name).filter(Boolean))].join(', ') || '-'}</td>
                    <td className="px-4 py-3 text-right font-semibold text-slate-800">{qty2(item.total_qty)}</td>
                    <td className="px-4 py-3 text-sm text-slate-500">{item.unit || '-'}</td>
                    <td className="px-4 py-3 text-right text-slate-600">{rate2(rate(item))}</td>
                    <td className="px-4 py-3 text-right font-bold text-emerald-600">{formatCurrency(item.total_value || 0)}</td>
                  </tr>
                ))}
              </tbody>
              <tfoot className="bg-slate-100 border-t-2">
                <tr><td colSpan="2" className="px-4 py-3 font-bold text-slate-700">Total</td><td className="px-4 py-3 text-right font-bold text-slate-800" data-testid="inventory-valuation-total-qty">{qty2(totalQty)}</td>
                  <td /><td /><td className="px-4 py-3 text-right font-bold text-emerald-600" data-testid="inventory-valuation-total">{formatCurrency(report.total_value)}</td></tr>
              </tfoot>
            </table>
          </div>
        )}
    </div>
  );
};

// Stock Movement: quantity in and out for the period, by kind of movement (API: summary.by_type, total_inbound, total_outbound).
const MovementReportTab = ({ sites }) => {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(false);
  const [selectedSite, setSelectedSite] = useState([]);
  const [period, setPeriod] = useState({ from: '', to: '', label: '', key: 'all' });
  const { from: dateFrom, to: dateTo } = period;

  const loadReport = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (selectedSite.length) params.site_id = selectedSite.join(',');
      if (dateFrom) params.from_date = dateFrom;
      if (dateTo) params.to_date = dateTo;
      const res = await inventoryAPI.getMovementReport(params);
      setSummary(res.data.summary || null);
    } catch { toast.error('Failed to load movement report'); }
    finally { setLoading(false); }
  }, [selectedSite, dateFrom, dateTo]);

  useEffect(() => { loadReport(); }, [loadReport]);

  const rows = Object.entries(summary?.by_type || {}).sort((a, b) => b[1].total_qty - a[1].total_qty);
  const periodText = dateFrom || dateTo ? `${dateFrom || 'Shuru'} se ${dateTo || 'aaj'} tak` : 'All time';
  const onExport = fmt => exportSummaryDetail(fmt, {
    filename: 'stock_movement', title: 'Stock Movement', period: periodText,
    summary: { totals: [['Total In', r2(summary?.total_inbound)], ['Total Out', r2(summary?.total_outbound)]], head: ['Movement', 'Entries', 'Qty'],
      rows: rows.map(([type, r]) => [TYPE_LABEL[type] || type, r.count, r2(r.total_qty)]) },
    detail: { head: ['Movement', 'Entries', 'Qty'], rows: rows.map(([type, r]) => [TYPE_LABEL[type] || type, r.count, r2(r.total_qty)]) },
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-4" style={{ overflow: 'visible' }}>
        <SitePick sites={sites} selected={selectedSite} onChange={setSelectedSite} />
        <div className="w-56" data-testid="inventory-movement-period">
          <PeriodDropdown value={period} onChange={setPeriod} accent="#059669" shadow="5,150,105" placeholder="All time" />
        </div>
        <ExportButtons onExport={onExport} testId="inventory-movement" />
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Tile label="Total In" value={qty2(summary?.total_inbound)} tone="text-emerald-600" />
        <Tile label="Total Out" value={qty2(summary?.total_outbound)} tone="text-red-600" />
      </div>
      {loading ? <div className="flex items-center justify-center h-48"><Loader2 className="w-8 h-8 animate-spin text-sky-500" /></div>
        : rows.length === 0 ? <Empty icon={ArrowLeftRight} title="No Movement Data" text="No stock movements found for the selected period" />
        : (
          <div style={CARD} className="overflow-x-auto">
            <table className="w-full" data-testid="inventory-movement-table">
              <thead className="bg-slate-50 border-b">
                <tr><th className={`text-left ${TH}`}>Movement</th><th className={`text-right ${TH}`}>Entries</th><th className={`text-right ${TH}`}>Qty</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map(([type, r]) => {
                  const Arrow = INBOUND.has(type) ? TrendingUp : TrendingDown;
                  return (
                    <tr key={type} className="hover:bg-slate-50">
                      <td className="px-4 py-3"><div className="flex items-center gap-2"><Arrow className="w-4 h-4 text-slate-400" /><span className="font-medium text-slate-800">{TYPE_LABEL[type] || type}</span></div></td>
                      <td className="px-4 py-3 text-right text-slate-600">{r.count}</td>
                      <td className="px-4 py-3 text-right font-semibold text-slate-800">{qty2(r.total_qty)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
    </div>
  );
};

const InventoryReportsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [activeTab, setActiveTab] = useState('valuation');

  return (
    <div data-testid="inventory-reports-page" className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#dcfce7 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6 space-y-4">
        <div className="flex items-center gap-4">
          <Button variant="ghost" onClick={() => navigate('/inventory')} data-testid="inventory-reports-back"><ArrowLeft className="w-5 h-5" /></Button>
          <div>
            <h1 className="text-2xl font-bold text-slate-800" data-testid="inventory-reports-title">Inventory Reports</h1>
            <p className="text-slate-500">Stock valuation and movement reports</p>
          </div>
        </div>
        <div style={{ padding: 24, ...CARD, overflow: 'visible', borderRadius: 16 }}>
          <Tabs value={activeTab} onValueChange={setActiveTab}>
            <TabsList className="mb-6">
              <TabsTrigger value="valuation" className="flex items-center gap-2" data-testid="inventory-tab-valuation"><IndianRupee className="w-4 h-4" /><span>Stock Valuation</span></TabsTrigger>
              <TabsTrigger value="movement" className="flex items-center gap-2" data-testid="inventory-tab-movement"><ArrowLeftRight className="w-4 h-4" /><span>Stock Movement</span></TabsTrigger>
            </TabsList>
            <TabsContent value="valuation"><ValuationReportTab sites={sites} /></TabsContent>
            <TabsContent value="movement"><MovementReportTab sites={sites} /></TabsContent>
          </Tabs>
        </div>
      </div>
    </div>
  );
};

export default InventoryReportsPage;
