import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { inventoryAPI } from '../services/api';
import { 
  ArrowLeft, Package, BarChart3, Loader2, Download, Filter,
  TrendingUp, TrendingDown, ArrowLeftRight, FileSpreadsheet, IndianRupee
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { toast } from 'sonner';
import { ReportShell, ReportHomeGrid, ReportDetailHeader, ReportLoadingState, ReportExportBtn } from '../components/ReportShell.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

// Stock Valuation Report Tab
const ValuationReportTab = ({ sites }) => {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedSite, setSelectedSite] = useState('');
  const [totals, setTotals] = useState({ totalQty: 0, totalValue: 0 });

  const loadReport = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (selectedSite) params.site_id = selectedSite;
      const res = await inventoryAPI.getValuationReport(params);
      const items = res.data.items || [];
      setData(items);
      
      // Calculate totals
      const totalQty = items.reduce((s, i) => s + (i.quantity || 0), 0);
      const totalValue = items.reduce((s, i) => s + (i.value || i.quantity * (i.avg_rate || 0)), 0);
      setTotals({ totalQty, totalValue });
    } catch { toast.error('Failed to load valuation report'); }
    finally { setLoading(false); }
  }, [selectedSite]);

  useEffect(() => { loadReport(); }, [loadReport]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4" style={{ overflow: 'visible' }}>
        <MultiSelectDropdown options={sites.map(s => ({ value: s.id, label: siteLabel(s) }))} selected={selectedSite ? [selectedSite] : []} onChange={v => setSelectedSite(v.length === 1 ? v[0] : '')} placeholder="All Sites" allLabel="All Sites" />
        <Button variant="outline" size="sm">
          <Download className="w-4 h-4 mr-2" />Export Excel
        </Button>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div style={{ padding: 14, background: "linear-gradient(145deg,#f0f9ff,#dbeafe)", borderRadius: 12, border: "1px solid rgba(37,99,235,0.1)" }}>
          <p className="text-sm text-slate-500">Total Items</p>
          <p className="text-2xl font-bold text-sky-600">{data.length}</p>
        </div>
        <div style={{ padding: 14, background: "linear-gradient(145deg,#f0fdf4,#ccfbf1)", borderRadius: 12, border: "1px solid rgba(5,150,105,0.1)" }}>
          <p className="text-sm text-slate-500">Total Quantity</p>
          <p className="text-2xl font-bold text-emerald-600">{totals.totalQty.toLocaleString('en-IN')}</p>
        </div>
        <div style={{ padding: 14, background: "linear-gradient(145deg,#fff7ed,#fef9c3)", borderRadius: 12, border: "1px solid rgba(202,138,4,0.1)" }}>
          <p className="text-sm text-slate-500">Total Value</p>
          <p className="text-2xl font-bold text-amber-600">₹{totals.totalValue.toLocaleString('en-IN')}</p>
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-48">
          <Loader2 className="w-8 h-8 animate-spin text-sky-500" />
        </div>
      ) : data.length === 0 ? (
        <div style={{ padding: "48px 20px", textAlign: "center", background: "linear-gradient(145deg,#f0fdf4,#e0f2fe)", borderRadius: 12, border: "1px solid rgba(5,150,105,0.08)" }}>
          <Package className="w-16 h-16 mx-auto text-slate-300 mb-4" />
          <h3 className="text-lg font-semibold text-slate-600">No Stock Data</h3>
          <p className="text-slate-400">No inventory items found for the selected criteria</p>
        </div>
      ) : (
        <div style={{ background: "linear-gradient(145deg,#ffffff,#f8fafc)", borderRadius: 12, border: "1px solid rgba(5,150,105,0.1)", boxShadow: "0 2px 8px rgba(5,150,105,0.08)", overflow: "hidden" }}>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-slate-50 border-b">
                <tr>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Item</th>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Category</th>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Site</th>
                  <th className="text-right px-4 py-3 text-sm font-semibold text-slate-600">Qty</th>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Unit</th>
                  <th className="text-right px-4 py-3 text-sm font-semibold text-slate-600">Avg Rate</th>
                  <th className="text-right px-4 py-3 text-sm font-semibold text-slate-600">Value</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.map((item, idx) => (
                  <tr key={idx} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <Package className="w-4 h-4 text-amber-500" />
                        <span className="font-medium text-slate-800">{item.item_name || item.name}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-600">{item.category || '-'}</td>
                    <td className="px-4 py-3 text-sm text-slate-600">{item.site_name || 'All'}</td>
                    <td className="px-4 py-3 text-right font-semibold text-slate-800">
                      {(item.quantity || 0).toLocaleString('en-IN')}
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-500">{item.unit || '-'}</td>
                    <td className="px-4 py-3 text-right text-slate-600">
                      ₹{(item.avg_rate || 0).toLocaleString('en-IN')}
                    </td>
                    <td className="px-4 py-3 text-right font-bold text-emerald-600">
                      ₹{(item.value || (item.quantity || 0) * (item.avg_rate || 0)).toLocaleString('en-IN')}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot className="bg-slate-100 border-t-2">
                <tr>
                  <td colSpan="3" className="px-4 py-3 font-bold text-slate-700">Total</td>
                  <td className="px-4 py-3 text-right font-bold text-slate-800">
                    {totals.totalQty.toLocaleString('en-IN')}
                  </td>
                  <td></td>
                  <td></td>
                  <td className="px-4 py-3 text-right font-bold text-emerald-600">
                    ₹{totals.totalValue.toLocaleString('en-IN')}
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

// Stock Movement Report Tab
const MovementReportTab = ({ sites }) => {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedSite, setSelectedSite] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  const loadReport = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (selectedSite) params.site_id = selectedSite;
      if (dateFrom) params.from_date = dateFrom;
      if (dateTo) params.to_date = dateTo;
      const res = await inventoryAPI.getMovementReport(params);
      setData(res.data.items || res.data.movements || []);
    } catch { toast.error('Failed to load movement report'); }
    finally { setLoading(false); }
  }, [selectedSite, dateFrom, dateTo]);

  useEffect(() => { loadReport(); }, [loadReport]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-4" style={{ overflow: 'visible' }}>
        <MultiSelectDropdown options={sites.map(s => ({ value: s.id, label: siteLabel(s) }))} selected={selectedSite ? [selectedSite] : []} onChange={v => setSelectedSite(v.length === 1 ? v[0] : '')} placeholder="All Sites" allLabel="All Sites" />
        <div className="flex items-center gap-2">
          <Input 
            type="date" 
            value={dateFrom} 
            onChange={(e) => setDateFrom(e.target.value)} 
            className="w-40"
          />
          <span className="text-slate-400">to</span>
          <Input 
            type="date" 
            value={dateTo} 
            onChange={(e) => setDateTo(e.target.value)} 
            className="w-40"
          />
        </div>
        <Button variant="outline" size="sm">
          <Download className="w-4 h-4 mr-2" />Export
        </Button>
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-48">
          <Loader2 className="w-8 h-8 animate-spin text-sky-500" />
        </div>
      ) : data.length === 0 ? (
        <div style={{ padding: "48px 20px", textAlign: "center", background: "linear-gradient(145deg,#f0fdf4,#e0f2fe)", borderRadius: 12, border: "1px solid rgba(5,150,105,0.08)" }}>
          <ArrowLeftRight className="w-16 h-16 mx-auto text-slate-300 mb-4" />
          <h3 className="text-lg font-semibold text-slate-600">No Movement Data</h3>
          <p className="text-slate-400">No stock movements found for the selected period</p>
        </div>
      ) : (
        <div style={{ background: "linear-gradient(145deg,#ffffff,#f8fafc)", borderRadius: 12, border: "1px solid rgba(5,150,105,0.1)", boxShadow: "0 2px 8px rgba(5,150,105,0.08)", overflow: "hidden" }}>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-slate-50 border-b">
                <tr>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Item</th>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Site</th>
                  <th className="text-right px-4 py-3 text-sm font-semibold text-slate-600">Opening</th>
                  <th className="text-right px-4 py-3 text-sm font-semibold text-slate-600">
                    <div className="flex items-center justify-end gap-1">
                      <TrendingUp className="w-4 h-4 text-emerald-500" />In
                    </div>
                  </th>
                  <th className="text-right px-4 py-3 text-sm font-semibold text-slate-600">
                    <div className="flex items-center justify-end gap-1">
                      <TrendingDown className="w-4 h-4 text-red-500" />Out
                    </div>
                  </th>
                  <th className="text-right px-4 py-3 text-sm font-semibold text-slate-600">Closing</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.map((item, idx) => (
                  <tr key={idx} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <span className="font-medium text-slate-800">{item.item_name || item.name}</span>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-600">{item.site_name || 'All'}</td>
                    <td className="px-4 py-3 text-right text-slate-600">
                      {(item.opening_qty || item.opening || 0).toLocaleString('en-IN')}
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-emerald-600">
                      +{(item.qty_in || item.inward || 0).toLocaleString('en-IN')}
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-red-600">
                      -{(item.qty_out || item.outward || 0).toLocaleString('en-IN')}
                    </td>
                    <td className="px-4 py-3 text-right font-bold text-slate-800">
                      {(item.closing_qty || item.closing || 0).toLocaleString('en-IN')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

// Main Inventory Reports Page
const InventoryReportsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [activeTab, setActiveTab] = useState('valuation');

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#dcfce7 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6 space-y-4">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/inventory')}>
          <ArrowLeft className="w-5 h-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800" data-testid="inventory-reports-title">Inventory Reports</h1>
          <p className="text-slate-500">Stock valuation and movement reports</p>
        </div>
      </div>

      <div style={{ padding: 24, background: "linear-gradient(145deg,#ffffff,#f8fafc)", borderRadius: 16, border: "1px solid rgba(5,150,105,0.1)", boxShadow: "0 2px 8px rgba(5,150,105,0.08)" }}>
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="mb-6">
            <TabsTrigger value="valuation" className="flex items-center gap-2">
              <IndianRupee className="w-4 h-4" />
              <span>Stock Valuation</span>
            </TabsTrigger>
            <TabsTrigger value="movement" className="flex items-center gap-2">
              <ArrowLeftRight className="w-4 h-4" />
              <span>Stock Movement</span>
            </TabsTrigger>
          </TabsList>

          <TabsContent value="valuation">
            <ValuationReportTab sites={sites} />
          </TabsContent>
          <TabsContent value="movement">
            <MovementReportTab sites={sites} />
          </TabsContent>
        </Tabs>
      </div>
      </div>
    </div>
  );
};

export default InventoryReportsPage;
