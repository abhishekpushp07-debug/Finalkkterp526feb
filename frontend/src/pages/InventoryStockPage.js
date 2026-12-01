import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { inventoryAPI, formatCurrency, formatRate } from '../services/api';
import { Package, Search, Filter, Eye } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { toast } from 'sonner';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const InventoryStockPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [stocks, setStocks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ site_id: '', search: '' });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadStock(); }, [filters.site_id]);

  const loadStock = async () => {
    setLoading(true);
    try {
      const res = await inventoryAPI.getStock({ site_id: filters.site_id || undefined });
      setStocks(res.data.stocks || []);
    } catch { toast.error('Failed to load stock'); }
    finally { setLoading(false); }
  };

  const filtered = stocks.filter(s => !filters.search || s.item_name?.toLowerCase().includes(filters.search.toLowerCase()));

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#dcfce7 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div><h1 className="text-2xl font-bold text-slate-800" data-testid="stock-title">Current Stock</h1><p className="text-slate-500 mt-1">Real-time stock levels across all sites</p></div>
      </div>

      <div style={{ background: 'linear-gradient(145deg,#ffffff,#f8fafc)', borderRadius: 16, borderTop: '1.5px solid rgba(255,255,255,0.9)', borderBottom: '3px solid rgba(13,148,136,0.1)', boxShadow: '0 2px 4px rgba(13,148,136,0.06)', padding: '14px 16px' }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 10, alignItems: 'end' }}>
          <div className="relative"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" /><Input value={filters.search} onChange={(e) => setFilters(f => ({ ...f, search: e.target.value }))} placeholder="Search items..." className="pl-10" data-testid="search-stock" /></div>
          <MultiSelectDropdown options={sites.map(s => ({ value: s.id, label: siteLabel(s) }))} selected={filters.site_id ? [filters.site_id] : []} onChange={v => setFilters(f => ({ ...f, site_id: v.length === 1 ? v[0] : '' }))} placeholder="All Sites" allLabel="All Sites" data-testid="filter-site" />
          <Button variant="outline" onClick={loadStock}><Filter className="w-4 h-4 mr-2" />Refresh</Button>
        </div>
      </div>

      <div className="glass-card overflow-hidden">
        {loading ? (
          <div className="flex justify-center py-16"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-16"><Package className="w-16 h-16 mx-auto text-slate-300 mb-4" /><p className="text-slate-500">No stock data</p></div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full table-glossy">
              <thead><tr><th>Item</th><th>Site</th><th>Unit</th><th className="text-right">Quantity</th><th className="text-right">Avg Rate</th><th className="text-right">Value</th><th>Actions</th></tr></thead>
              <tbody>
                {filtered.map(s => (
                  <tr key={`${s.site_id}-${s.item_id}`} className={s.quantity <= (s.reorder_level || 0) && s.reorder_level > 0 ? 'bg-red-50 border-l-4 border-red-400' : ''} data-testid={`stock-row-${s.item_id}`}>
                    <td className="font-medium text-slate-800">{s.item_name}</td>
                    <td>{s.site_name || '-'}</td>
                    <td><span className="px-2 py-0.5 rounded bg-slate-100 text-xs">{s.unit}</span></td>
                    <td className="text-right font-bold text-lg">{s.quantity?.toLocaleString('en-IN')}</td>
                    <td className="text-right">{formatRate(s.avg_rate || 0)}</td>
                    <td className="text-right font-medium text-emerald-600">{formatCurrency(s.value || 0)}</td>
                    <td><Button size="sm" variant="ghost" onClick={() => navigate(`/inventory/ledger/${s.item_id}?site_id=${s.site_id}`)} data-testid={`view-ledger-${s.item_id}`}><Eye className="w-4 h-4" /></Button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      </div>
    </div>
  );
};

export default InventoryStockPage;
