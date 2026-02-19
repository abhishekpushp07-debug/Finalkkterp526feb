import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import {
  ArrowLeft, Package, Search, Loader2, ArrowDownToLine, ArrowUpFromLine,
  ArrowLeftRight, RefreshCw, Calendar, Filter, ChevronDown, ChevronUp, X
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

// CompanyItemPicker — items from company master (NOT site-filtered)
// Site filter only affects the ledger query, NOT this dropdown
const CompanyItemPicker = ({ value, onChange }) => {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedLabel, setSelectedLabel] = useState('');
  const ref = useRef(null);

  useEffect(() => {
    const handler = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  const loadItems = useCallback(async (q = '') => {
    setLoading(true);
    try {
      const params = {};
      if (q) params.search = q;
      // Always fetch from company-level item master — NO site filter
      const r = await api.get('/api/inventory/items-company', { params });
      setItems(r.data?.items || []);
    } catch { setItems([]); }
    finally { setLoading(false); }
  }, []);

  // Load all items when dropdown opens
  useEffect(() => { if (open) loadItems(query); }, [open]);

  // Debounced search
  useEffect(() => {
    const t = setTimeout(() => { if (open) loadItems(query); }, 300);
    return () => clearTimeout(t);
  }, [query]);

  // Resolve label for pre-selected item
  useEffect(() => {
    if (value && !selectedLabel) {
      api.get('/api/inventory/items-company').then(r => {
        const found = (r.data?.items || []).find(i => i.item_id === value);
        if (found) setSelectedLabel(`${found.item_name} (${found.unit})`);
      }).catch(() => {});
    }
    if (!value) setSelectedLabel('');
  }, [value]);

  const handleSelect = (item) => {
    onChange(item.item_id);
    setSelectedLabel(`${item.item_name} (${item.unit})`);
    setOpen(false);
    setQuery('');
  };

  const handleClear = (e) => {
    e.stopPropagation();
    onChange('');
    setSelectedLabel('');
  };

  return (
    <div ref={ref} className="relative">
      <button type="button" onClick={() => setOpen(!open)}
        className="flex h-10 w-full items-center justify-between rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm focus:outline-none focus:ring-1 focus:ring-ring text-left"
        data-testid="ledger-item-select">
        <span className={`truncate ${value ? 'text-slate-800 font-medium' : 'text-muted-foreground'}`}>
          {value ? (selectedLabel || 'Selected') : 'Search item from company database...'}
        </span>
        <div className="flex items-center gap-1 shrink-0 ml-2">
          {value && <button type="button" onClick={handleClear} className="hover:text-red-500 transition"><X className="h-3.5 w-3.5 text-muted-foreground" /></button>}
          <Search className="h-4 w-4 text-muted-foreground" />
        </div>
      </button>
      {open && (
        <div className="absolute z-[9999] mt-1 w-full min-w-[300px] rounded-md border bg-white shadow-lg">
          <div className="p-2 border-b">
            <div className="relative">
              <Search className="absolute left-2 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
              <input type="text"
                className="w-full h-8 pl-7 pr-2 text-sm border rounded-sm focus:outline-none focus:ring-1 focus:ring-ring"
                placeholder="Search all company items..."
                value={query} onChange={e => setQuery(e.target.value)} autoFocus
                onKeyDown={e => e.key === 'Escape' && setOpen(false)} />
            </div>
          </div>
          <div className="max-h-[260px] overflow-y-auto p-1">
            {loading
              ? <div className="py-4 text-center"><Loader2 className="h-4 w-4 animate-spin mx-auto" /></div>
              : items.length === 0
                ? <div className="py-4 text-center text-xs text-muted-foreground">{query ? `No items matching "${query}"` : 'No items in company database'}</div>
                : items.map(item => (
                  <button key={item.item_id} type="button"
                    className={`w-full text-left px-3 py-2 rounded-sm text-sm hover:bg-accent flex items-center justify-between gap-2 ${value === item.item_id ? 'bg-teal-50 text-teal-800' : ''}`}
                    onClick={() => handleSelect(item)}>
                    <span className="font-medium truncate">{item.item_name}</span>
                    <span className="text-xs text-slate-400 shrink-0">{item.unit}</span>
                  </button>
                ))
            }
          </div>
          <div className="border-t p-1.5 bg-slate-50">
            <p className="text-[10px] text-center text-slate-400">
              Company item master · {items.length} item{items.length !== 1 ? 's' : ''} · Site filter only affects ledger results
            </p>
          </div>
        </div>
      )}
    </div>
  );
};

const TXN_TYPES = [
  { value: 'bill_receive', label: 'Bill Receive' },
  { value: 'grn_receive', label: 'GRN Receive' },
  { value: 'consumption', label: 'Consumption' },
  { value: 'transfer_in', label: 'Transfer In' },
  { value: 'transfer_out', label: 'Transfer Out' },
  { value: 'adjustment_plus', label: 'Adjustment (+)' },
  { value: 'adjustment_minus', label: 'Adjustment (-)' },
];

const StockLedgerPage = () => {
  const navigate = useNavigate();
  const { itemId } = useParams();
  const { sites } = useSite();
  const [selectedItem, setSelectedItem] = useState(itemId || '');
  const [siteIds, setSiteIds] = useState([]);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [txnType, setTxnType] = useState('');
  const [ledgerData, setLedgerData] = useState([]);
  const [itemDetails, setItemDetails] = useState(null);
  const [closingQty, setClosingQty] = useState(0);
  const [loading, setLoading] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);

  // When site filter changes — do NOT reset item (item is company-level, not site-scoped)
  const handleSiteChange = (newSiteIds) => {
    setSiteIds(newSiteIds);
    // Keep selectedItem unchanged — site filter only filters ledger results
  };

  const loadLedger = useCallback(async () => {
    if (!selectedItem) return;
    setLoading(true);
    try {
      const params = {};
      if (siteIds.length) params.site_id = siteIds.join(',');
      if (dateFrom) params.from_date = dateFrom;
      if (dateTo) params.to_date = dateTo;
      if (txnType) params.txn_type = txnType;
      const res = await api.get(`/api/inventory/stock-ledger/${selectedItem}`, { params });
      setLedgerData(res.data.ledger || []);
      setItemDetails(res.data.item || null);
      setClosingQty(res.data.closing_qty || 0);
    } catch {
      toast.error('Failed to load stock ledger');
      setLedgerData([]);
    }
    finally { setLoading(false); }
  }, [selectedItem, siteIds, dateFrom, dateTo, txnType]);

  useEffect(() => { if (selectedItem) loadLedger(); }, [selectedItem, loadLedger]);

  const getIcon = (type) => {
    if (['grn_receive', 'bill_receive', 'opening_stock', 'return_in'].includes(type)) return <ArrowDownToLine className="w-4 h-4 text-emerald-500" />;
    if (['consumption', 'issue', 'return_out'].includes(type)) return <ArrowUpFromLine className="w-4 h-4 text-red-500" />;
    if (type === 'transfer_in') return <ArrowLeftRight className="w-4 h-4 text-sky-500" />;
    if (type === 'transfer_out') return <ArrowLeftRight className="w-4 h-4 text-orange-500" />;
    if (type?.includes('adjustment')) return <RefreshCw className="w-4 h-4 text-purple-500" />;
    return <Package className="w-4 h-4 text-slate-400" />;
  };

  const typeLabel = (t) => {
    const m = { bill_receive: 'Bill Receive', grn_receive: 'GRN Receive', consumption: 'Consumed', issue: 'Issued', transfer_in: 'Transfer In', transfer_out: 'Transfer Out', adjustment_plus: 'Adj (+)', adjustment_minus: 'Adj (-)', opening_stock: 'Opening' };
    return m[t] || t;
  };

  const totalIn = ledgerData.reduce((s, e) => s + (e.qty_in || 0), 0);
  const totalOut = ledgerData.reduce((s, e) => s + (e.qty_out || 0), 0);
  const totalValue = ledgerData.reduce((s, e) => s + (e.amount || 0), 0);
  const activeFilters = (siteIds.length ? 1 : 0) + (dateFrom ? 1 : 0) + (dateTo ? 1 : 0) + (txnType ? 1 : 0);

  return (
    <div className="space-y-5" data-testid="stock-ledger-page">
      <div className="flex items-center gap-3">
        <Button variant="ghost" onClick={() => navigate('/inventory')}><ArrowLeft className="w-5 h-5" /></Button>
        <div className="p-2 rounded-lg bg-amber-600"><Package className="w-5 h-5 text-white" /></div>
        <div>
          <h1 className="text-xl font-bold text-slate-900" data-testid="stock-ledger-title">Stock Ledger</h1>
          <p className="text-sm text-slate-500">Item-wise stock movement with running balance</p>
        </div>
      </div>

      {/* Item Selector */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="text-xs font-medium text-slate-600 block mb-1">1. Select Sites (filter first)</label>
            <MultiSelectDropdown
              options={(sites || []).map(s => ({ value: s.id, label: s.name }))}
              selected={siteIds} onChange={handleSiteChange}
              placeholder="All Sites" allLabel="All Sites"
              data-testid="ledger-site-filter"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-slate-600 block mb-1">2. Select Item (from {siteIds.length ? 'selected sites' : 'all'} stock)</label>
            <StockItemPicker value={selectedItem} onChange={setSelectedItem} siteFilter={siteIds.join(',')} />
          </div>
        </div>

        {/* Advanced Filters Toggle */}
        <button type="button" onClick={() => setShowAdvanced(!showAdvanced)}
          className="flex items-center gap-2 text-sm text-slate-500 hover:text-slate-700">
          <Filter className="w-3.5 h-3.5" />
          <span>Advanced Filters</span>
          {activeFilters > 0 && <span className="px-1.5 py-0.5 rounded-full bg-teal-100 text-teal-700 text-[10px] font-bold">{activeFilters}</span>}
          {showAdvanced ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
        </button>

        {showAdvanced && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 border-t border-slate-100">
            <div>
              <label className="text-[10px] text-slate-500 block mb-1">Date From</label>
              <Input type="date" className="h-8 text-xs" value={dateFrom} onChange={e => setDateFrom(e.target.value)} data-testid="ledger-date-from" />
            </div>
            <div>
              <label className="text-[10px] text-slate-500 block mb-1">Date To</label>
              <Input type="date" className="h-8 text-xs" value={dateTo} onChange={e => setDateTo(e.target.value)} data-testid="ledger-date-to" />
            </div>
            <div>
              <label className="text-[10px] text-slate-500 block mb-1">Transaction Type</label>
              <Select value={txnType || 'all'} onValueChange={v => setTxnType(v === 'all' ? '' : v)}>
                <SelectTrigger className="h-8 text-xs" data-testid="ledger-txn-type"><SelectValue placeholder="All Types" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Types</SelectItem>
                  {TXN_TYPES.map(t => <SelectItem key={t.value} value={t.value}>{t.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div className="flex items-end">
              <Button size="sm" variant="ghost" className="h-8 text-xs" onClick={() => { setDateFrom(''); setDateTo(''); setTxnType(''); setSiteIds([]); }}>
                <X className="w-3 h-3 mr-1" />Clear All
              </Button>
            </div>
          </div>
        )}
      </div>

      {/* Item Summary Card */}
      {itemDetails && (
        <div className="bg-gradient-to-r from-amber-50 to-yellow-50 border border-amber-200 rounded-xl p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-amber-100 flex items-center justify-center">
                <Package className="w-5 h-5 text-amber-600" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-800">{itemDetails.name}</h2>
                <p className="text-xs text-slate-500">Unit: {itemDetails.unit}</p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-xs text-slate-500">Current Stock</p>
              <p className="text-xl font-bold text-amber-600">{itemDetails.total_stock?.toLocaleString('en-IN')} {itemDetails.unit}</p>
            </div>
          </div>
          {ledgerData.length > 0 && (
            <div className="grid grid-cols-4 gap-3 mt-3 pt-3 border-t border-amber-200">
              <div><p className="text-[10px] text-slate-500">Transactions</p><p className="text-sm font-bold">{ledgerData.length}</p></div>
              <div><p className="text-[10px] text-slate-500">Total In</p><p className="text-sm font-bold text-emerald-600">+{totalIn.toLocaleString('en-IN')}</p></div>
              <div><p className="text-[10px] text-slate-500">Total Out</p><p className="text-sm font-bold text-red-600">-{totalOut.toLocaleString('en-IN')}</p></div>
              <div><p className="text-[10px] text-slate-500">Total Value</p><p className="text-sm font-bold">{formatCurrency(totalValue)}</p></div>
            </div>
          )}
        </div>
      )}

      {/* Ledger Table */}
      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div>
      ) : !selectedItem ? (
        <div className="bg-white border border-slate-200 rounded-xl p-12 text-center">
          <Search className="w-12 h-12 mx-auto text-slate-300 mb-3" />
          <h3 className="text-base font-semibold text-slate-600">Select an Item</h3>
          <p className="text-sm text-slate-400 mt-1">Search and select an item from stock to view its movement history</p>
        </div>
      ) : ledgerData.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl p-12 text-center">
          <Package className="w-12 h-12 mx-auto text-slate-300 mb-3" />
          <h3 className="text-base font-semibold text-slate-600">No Transactions Found</h3>
          <p className="text-sm text-slate-400 mt-1">No stock movements for this item with the current filters</p>
        </div>
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="ledger-table">
              <thead className="bg-slate-800 text-white text-xs">
                <tr>
                  <th className="text-left px-3 py-2.5">Date</th>
                  <th className="text-left px-3 py-2.5">Type</th>
                  <th className="text-left px-3 py-2.5">Ref No</th>
                  <th className="text-left px-3 py-2.5">Site</th>
                  <th className="text-left px-3 py-2.5">Description</th>
                  <th className="text-right px-3 py-2.5">In</th>
                  <th className="text-right px-3 py-2.5">Out</th>
                  <th className="text-right px-3 py-2.5">Rate</th>
                  <th className="text-right px-3 py-2.5 font-bold">Balance</th>
                </tr>
              </thead>
              <tbody>
                {ledgerData.map((e, idx) => (
                  <tr key={idx} className="border-b border-slate-100 hover:bg-slate-50/70">
                    <td className="px-3 py-2 text-xs font-mono">{e.date}</td>
                    <td className="px-3 py-2">
                      <div className="flex items-center gap-1.5">
                        {getIcon(e.txn_type)}
                        <span className="text-xs font-medium">{typeLabel(e.txn_type)}</span>
                      </div>
                    </td>
                    <td className="px-3 py-2 text-xs text-teal-700 font-mono">{e.txn_no || '-'}</td>
                    <td className="px-3 py-2 text-xs">{e.site_name || '-'}</td>
                    <td className="px-3 py-2 text-xs text-slate-500 max-w-[200px] truncate">{e.description || '-'}</td>
                    <td className="px-3 py-2 text-right">
                      {e.qty_in > 0 ? <span className="font-semibold text-emerald-600">+{e.qty_in.toLocaleString('en-IN')}</span> : <span className="text-slate-300">-</span>}
                    </td>
                    <td className="px-3 py-2 text-right">
                      {e.qty_out > 0 ? <span className="font-semibold text-red-600">-{e.qty_out.toLocaleString('en-IN')}</span> : <span className="text-slate-300">-</span>}
                    </td>
                    <td className="px-3 py-2 text-right text-xs">{e.rate > 0 ? formatCurrency(e.rate) : '-'}</td>
                    <td className="px-3 py-2 text-right font-bold text-slate-800">{e.running_balance?.toLocaleString('en-IN')}</td>
                  </tr>
                ))}
              </tbody>
              <tfoot className="bg-slate-50 border-t-2 border-slate-300">
                <tr>
                  <td colSpan={5} className="px-3 py-2 text-xs font-semibold text-slate-600">TOTALS</td>
                  <td className="px-3 py-2 text-right font-bold text-emerald-600">+{totalIn.toLocaleString('en-IN')}</td>
                  <td className="px-3 py-2 text-right font-bold text-red-600">-{totalOut.toLocaleString('en-IN')}</td>
                  <td className="px-3 py-2 text-right text-xs font-semibold">{formatCurrency(totalValue)}</td>
                  <td className="px-3 py-2 text-right font-bold text-lg text-slate-900">{closingQty.toLocaleString('en-IN')}</td>
                </tr>
              </tfoot>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default StockLedgerPage;
