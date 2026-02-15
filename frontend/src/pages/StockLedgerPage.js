import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { inventoryAPI, itemAPI } from '../services/api';
import { 
  ArrowLeft, Package, Search, Loader2, ArrowDownToLine, ArrowUpFromLine, 
  ArrowLeftRight, RefreshCw, Calendar, Filter, FileSpreadsheet
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';

const StockLedgerPage = () => {
  const navigate = useNavigate();
  const { itemId } = useParams();
  const { sites } = useSite();
  const [items, setItems] = useState([]);
  const [selectedItem, setSelectedItem] = useState(itemId || '');
  const [selectedSite, setSelectedSite] = useState('');
  const [ledgerData, setLedgerData] = useState([]);
  const [itemDetails, setItemDetails] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadingItems, setLoadingItems] = useState(true);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  // Load items list
  useEffect(() => {
    const loadItems = async () => {
      try {
        const res = await itemAPI.getItems();
        setItems(res.data.items || []);
      } catch { toast.error('Failed to load items'); }
      finally { setLoadingItems(false); }
    };
    loadItems();
  }, []);

  // Load ledger when item selected
  const loadLedger = useCallback(async () => {
    if (!selectedItem) return;
    setLoading(true);
    try {
      const params = {};
      if (selectedSite) params.site_id = selectedSite;
      if (dateFrom) params.from_date = dateFrom;
      if (dateTo) params.to_date = dateTo;
      
      const res = await inventoryAPI.getStockLedger(selectedItem, params);
      setLedgerData(res.data.ledger || []);
      setItemDetails(res.data.item || null);
    } catch (e) { 
      toast.error('Failed to load stock ledger'); 
      setLedgerData([]);
    }
    finally { setLoading(false); }
  }, [selectedItem, selectedSite, dateFrom, dateTo]);

  useEffect(() => { 
    if (selectedItem) loadLedger(); 
  }, [selectedItem, loadLedger]);

  const getTransactionIcon = (type) => {
    switch (type) {
      case 'grn': case 'receive': return <ArrowDownToLine className="w-4 h-4 text-emerald-500" />;
      case 'consumption': case 'issue': return <ArrowUpFromLine className="w-4 h-4 text-red-500" />;
      case 'transfer_in': return <ArrowLeftRight className="w-4 h-4 text-sky-500" />;
      case 'transfer_out': return <ArrowLeftRight className="w-4 h-4 text-orange-500" />;
      case 'adjustment': return <RefreshCw className="w-4 h-4 text-purple-500" />;
      default: return <Package className="w-4 h-4 text-slate-400" />;
    }
  };

  const getTransactionLabel = (type) => {
    const labels = {
      grn: 'GRN / Received',
      receive: 'Received',
      consumption: 'Consumed',
      issue: 'Issued',
      transfer_in: 'Transfer In',
      transfer_out: 'Transfer Out',
      adjustment: 'Adjustment'
    };
    return labels[type] || type;
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
  };

  return (
    <div className="space-y-6 animate-slide-in">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/inventory')}>
          <ArrowLeft className="w-5 h-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800" data-testid="stock-ledger-title">Stock Ledger</h1>
          <p className="text-slate-500">View item-wise stock movement history</p>
        </div>
      </div>

      {/* Filters */}
      <div className="glass-card p-4">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          <div className="md:col-span-2 space-y-2">
            <Label>Select Item *</Label>
            {loadingItems ? (
              <div className="h-10 flex items-center"><Loader2 className="w-5 h-5 animate-spin" /></div>
            ) : (
              <Select value={selectedItem} onValueChange={setSelectedItem}>
                <SelectTrigger data-testid="ledger-item-select">
                  <SelectValue placeholder="Choose an item to view ledger" />
                </SelectTrigger>
                <SelectContent>
                  {items.map(i => <SelectItem key={i.id} value={i.id}>{i.name}</SelectItem>)}
                </SelectContent>
              </Select>
            )}
          </div>

          <div className="space-y-2">
            <Label>Site (optional)</Label>
            <Select value={selectedSite || "all"} onValueChange={(v) => setSelectedSite(v === "all" ? "" : v)}>
              <SelectTrigger>
                <SelectValue placeholder="All Sites" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Sites</SelectItem>
                {sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label>From Date</Label>
            <Input 
              type="date" 
              value={dateFrom} 
              onChange={(e) => setDateFrom(e.target.value)} 
            />
          </div>

          <div className="space-y-2">
            <Label>To Date</Label>
            <Input 
              type="date" 
              value={dateTo} 
              onChange={(e) => setDateTo(e.target.value)} 
            />
          </div>
        </div>
      </div>

      {/* Item Summary */}
      {itemDetails && (
        <div className="glass-card p-4 bg-gradient-to-r from-amber-50 to-yellow-50">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 rounded-xl bg-amber-100 flex items-center justify-center">
                <Package className="w-6 h-6 text-amber-600" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-slate-800">{itemDetails.name}</h2>
                <p className="text-sm text-slate-500">
                  {itemDetails.code && `${itemDetails.code} • `}
                  {itemDetails.category || 'Uncategorized'}
                </p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-sm text-slate-500">Current Stock</p>
              <p className="text-2xl font-bold text-amber-600">
                {(itemDetails.total_stock || 0).toLocaleString('en-IN')} {itemDetails.unit || 'units'}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Ledger Table */}
      {loading ? (
        <div className="flex items-center justify-center h-48">
          <Loader2 className="w-8 h-8 animate-spin text-sky-500" />
        </div>
      ) : !selectedItem ? (
        <div className="glass-card p-12 text-center">
          <Search className="w-16 h-16 mx-auto text-slate-300 mb-4" />
          <h3 className="text-lg font-semibold text-slate-600 mb-2">Select an Item</h3>
          <p className="text-slate-400">Choose an item from the dropdown to view its stock movement history</p>
        </div>
      ) : ledgerData.length === 0 ? (
        <div className="glass-card p-12 text-center">
          <FileSpreadsheet className="w-16 h-16 mx-auto text-slate-300 mb-4" />
          <h3 className="text-lg font-semibold text-slate-600 mb-2">No Transactions Found</h3>
          <p className="text-slate-400">No stock movements recorded for this item in the selected period</p>
        </div>
      ) : (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-slate-50 border-b">
                <tr>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Date</th>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Type</th>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Reference</th>
                  <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Site</th>
                  <th className="text-right px-4 py-3 text-sm font-semibold text-slate-600">In</th>
                  <th className="text-right px-4 py-3 text-sm font-semibold text-slate-600">Out</th>
                  <th className="text-right px-4 py-3 text-sm font-semibold text-slate-600">Rate</th>
                  <th className="text-right px-4 py-3 text-sm font-semibold text-slate-600">Balance</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {ledgerData.map((entry, idx) => (
                  <tr key={idx} className="hover:bg-slate-50">
                    <td className="px-4 py-3 text-sm">
                      <div className="flex items-center gap-2">
                        <Calendar className="w-4 h-4 text-slate-400" />
                        {formatDate(entry.transaction_date || entry.date)}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        {getTransactionIcon(entry.transaction_type || entry.type)}
                        <span className="text-sm font-medium">{getTransactionLabel(entry.transaction_type || entry.type)}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-600">
                      {entry.reference_no || entry.reference || '-'}
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-600">
                      {entry.site_name || '-'}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {entry.qty_in > 0 ? (
                        <span className="font-semibold text-emerald-600">+{entry.qty_in.toLocaleString('en-IN')}</span>
                      ) : '-'}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {entry.qty_out > 0 ? (
                        <span className="font-semibold text-red-600">-{entry.qty_out.toLocaleString('en-IN')}</span>
                      ) : '-'}
                    </td>
                    <td className="px-4 py-3 text-right text-sm text-slate-600">
                      {entry.rate > 0 ? `₹${entry.rate.toLocaleString('en-IN')}` : '-'}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <span className="font-bold text-slate-800">
                        {(entry.running_balance || entry.balance || 0).toLocaleString('en-IN')}
                      </span>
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

export default StockLedgerPage;
