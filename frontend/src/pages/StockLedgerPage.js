import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatRate } from '../services/api';
import {
  ArrowLeft, Package, Search, Loader2, ArrowDownToLine, ArrowUpFromLine,
  ArrowLeftRight, RefreshCw, Filter, ChevronDown, ChevronUp, X, Check, ChevronsUpDown
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { recentOrder, useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => {
  const t = localStorage.getItem('token');
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});

// ─────────────────────────────────────────────────────────────────────────────
// ItemMultiPicker
// selectedIds = []         → "All Items"  (first option, default)
// selectedIds = ['id']     → single item
// selectedIds = ['a','b']  → multi-item
// Items always come from COMPANY master — never filtered by site
// ─────────────────────────────────────────────────────────────────────────────
const ItemMultiPicker = ({ selectedIds, onChange, siteIds = [] }) => {
  const [open,    setOpen]    = useState(false);
  const [query,   setQuery]   = useState('');
  const [items,   setItems]   = useState([]);
  const [loading, setLoading] = useState(false);
  const wrapRef = useRef(null);

  // close on outside click
  useEffect(() => {
    const cb = (e) => { if (wrapRef.current && !wrapRef.current.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', cb);
    return () => document.removeEventListener('mousedown', cb);
  }, []);

  // load items — from company master, filtered by selected sites if any
  const fetchItems = useCallback(async (q = '') => {
    setLoading(true);
    try {
      const params = {};
      if (q) params.search = q;
      if (siteIds.length) params.site_ids = siteIds.join(',');
      const res = await api.get('/api/inventory/items-company', { params });
      setItems(res.data?.items || []);
    } catch {
      setItems([]);
    } finally {
      setLoading(false);
    }
  }, [siteIds]);

  // fetch on open, and refresh when site selection changes
  useEffect(() => { if (open) fetchItems(''); }, [open, fetchItems]);
  useEffect(() => { fetchItems(''); }, [siteIds, fetchItems]);

  // debounced search
  useEffect(() => {
    if (!open) return;
    const t = setTimeout(() => fetchItems(query), 300);
    return () => clearTimeout(t);
  }, [query, open, fetchItems]);

  const toggle = (id) => {
    onChange(selectedIds.includes(id)
      ? selectedIds.filter(x => x !== id)
      : [...selectedIds, id]);
  };

  const isAll = selectedIds.length === 0;
  const selectedNames = items.filter(i => selectedIds.includes(i.item_id)).map(i => i.item_name);

  return (
    <div ref={wrapRef} style={{ position: 'relative' }}>
      {/* ── Trigger ── */}
      <button
        type="button"
        data-testid="ledger-item-select"
        onClick={() => setOpen(o => !o)}
        className="flex h-10 w-full items-center justify-between rounded-md border border-input bg-white px-3 py-2 text-sm shadow-sm hover:border-teal-400 text-left transition"
      >
        <div className="flex items-center gap-1 flex-1 min-w-0 overflow-hidden">
          {isAll ? (
            <span className="text-muted-foreground text-sm">All Items</span>
          ) : (
            <>
              {selectedNames.slice(0, 2).map(n => (
                <span key={n} className="shrink-0 bg-teal-100 text-teal-800 text-xs font-semibold px-2 py-0.5 rounded-full">
                  {n}
                </span>
              ))}
              {selectedIds.length > 2 && (
                <span className="text-xs text-slate-500 shrink-0">+{selectedIds.length - 2}</span>
              )}
            </>
          )}
        </div>
        <div className="flex items-center gap-1 shrink-0 ml-1">
          {!isAll && (
            <button
              type="button"
              onClick={e => { e.stopPropagation(); onChange([]); }}
              className="tap-32 justify-center p-0.5 hover:text-red-500"
            >
              <X className="h-3.5 w-3.5 text-muted-foreground" />
            </button>
          )}
          <ChevronsUpDown className="h-4 w-4 text-muted-foreground" />
        </div>
      </button>

      {/* ── Dropdown ── */}
      {open && (
        <div
          className="absolute w-full min-w-[300px] rounded-md border bg-white shadow-lg"
          style={{ zIndex: 9999, top: '100%', marginTop: 4 }}
        >
          {/* search */}
          <div className="p-2 border-b">
            <div className="relative">
              <Search className="absolute left-2 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
              <input
                autoFocus
                type="text"
                className="w-full h-8 pl-7 pr-2 text-sm border rounded-sm focus:outline-none focus:ring-1 focus:ring-teal-500"
                placeholder="Search items…"
                value={query}
                onChange={e => setQuery(e.target.value)}
                onKeyDown={e => e.key === 'Escape' && setOpen(false)}
              />
            </div>
          </div>

          {/* ★ Select All Items — first option ★ */}
          <div className="px-1.5 py-1 border-b">
            <button
              type="button"
              onClick={() => { onChange([]); setOpen(false); }}
              className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-md text-sm font-semibold transition
                ${isAll ? 'bg-teal-600 text-white' : 'hover:bg-slate-50 text-slate-700'}`}
            >
              <div className={`w-4 h-4 rounded border-2 flex items-center justify-center shrink-0
                ${isAll ? 'border-white bg-white' : 'border-slate-300'}`}>
                {isAll && <Check className="w-2.5 h-2.5 text-teal-600" />}
              </div>
              Select All Items
              <span className={`ml-auto text-xs ${isAll ? 'text-teal-100' : 'text-slate-400'}`}>
                {items.length} total
              </span>
            </button>
          </div>

          {/* individual items */}
          <div className="max-h-56 overflow-y-auto p-1">
            {loading ? (
              <div className="py-5 flex justify-center">
                <Loader2 className="h-5 w-5 animate-spin text-teal-500" />
              </div>
            ) : items.length === 0 ? (
              <p className="py-4 text-center text-xs text-muted-foreground">
                {query ? `No items matching "${query}"` : 'No items found'}
              </p>
            ) : (
              items.map(item => {
                const checked = selectedIds.includes(item.item_id);
                return (
                  <button
                    key={item.item_id}
                    type="button"
                    onClick={() => toggle(item.item_id)}
                    className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-md text-sm transition
                      ${checked ? 'bg-teal-50 text-teal-800' : 'hover:bg-slate-50 text-slate-700'}`}
                  >
                    <div className={`w-4 h-4 rounded border-2 flex items-center justify-center shrink-0
                      ${checked ? 'border-teal-500 bg-teal-500' : 'border-slate-300'}`}>
                      {checked && <Check className="w-2.5 h-2.5 text-white" />}
                    </div>
                    <span className="flex-1 text-left font-medium truncate">{item.item_name}</span>
                    <span className="text-xs text-slate-400 shrink-0">{item.unit}</span>
                  </button>
                );
              })
            )}
          </div>

          {/* footer */}
          <div className="border-t px-3 py-1.5 bg-slate-50 flex items-center justify-between">
            <p className="text-[10px] text-slate-400">Company item master · site filter = ledger only</p>
            {selectedIds.length > 0 && (
              <span className="text-[10px] font-bold text-teal-700 bg-teal-100 px-2 py-0.5 rounded-full">
                {selectedIds.length} selected
              </span>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

// ─────────────────────────────────────────────────────────────────────────────
const TXN_TYPES = [
  { value: 'return_in',        label: 'Material Return' },
  { value: 'bill_receive',     label: 'Bill Receive'    },
  { value: 'grn_receive',      label: 'GRN Receive'     },
  { value: 'consumption',      label: 'Consumption'     },
  { value: 'transfer_in',      label: 'Transfer In'     },
  { value: 'transfer_out',     label: 'Transfer Out'    },
  { value: 'adjustment_plus',  label: 'Adjustment (+)'  },
  { value: 'adjustment_minus', label: 'Adjustment (-)' },
];

// ─────────────────────────────────────────────────────────────────────────────
const StockLedgerPage = () => {
  const navigate = useNavigate();
  const { itemId } = useParams();
  const { sites }  = useSite();

  // selectedItemIds: [] = All, ['id'] = single, ['a','b'] = multi
  const [selectedItemIds, setSelectedItemIds] = useState(itemId ? [itemId] : []);
  const [siteIds,      setSiteIds]      = useState([]);
  const [dateFrom,     setDateFrom]     = useState('');
  const [dateTo,       setDateTo]       = useState('');
  const [txnType,      setTxnType]      = useState('');
  const [ledgerData,   setLedgerData]   = useState([]);
  const [itemsSummary, setItemsSummary] = useState([]);
  const [loading,      setLoading]      = useState(false);
  const [hasLoaded,    setHasLoaded]    = useState(false);
  const [showAdv,      setShowAdv]      = useState(false);
  const [nextCursor, setNextCursor] = useState(null);
  const [loadError, setLoadError] = useState('');
  // Recent First: one item = the server pages from the latest movement; many items = the loaded rows turned. Balances stay per row.
  const [newest, toggleNewest] = useRecentFirst('stock_ledger');

  const loadLedger = useCallback(async (cursor) => {
    setLoading(true);
    setLoadError('');
    try {
      const params = {};
      if (selectedItemIds.length) params.item_ids = selectedItemIds.join(',');
      if (siteIds.length)         params.site_id   = siteIds.join(',');
      if (dateFrom)               params.from_date = dateFrom;
      if (dateTo)                 params.to_date   = dateTo;
      if (txnType)                params.txn_type  = txnType;

      const single = selectedItemIds.length === 1;
      if (single && newest)       params.newest_first = true;
      const page = single && cursor?.cursor_date ? cursor : null;
      const res = await api.get(single ? `/api/inventory/stock-ledger/${selectedItemIds[0]}` : '/api/inventory/stock-ledger-multi', { params: { ...params, ...(page || {}) } });
      const rows = (res.data.ledger || []).map(row => single ? { ...row, item_id: res.data.item.id, item_name: res.data.item.name, unit: res.data.item.unit } : row);
      setLedgerData(previous => page ? [...previous, ...rows] : rows);
      setItemsSummary(single ? [{ ...res.data.item, item_id: res.data.item.id, item_name: res.data.item.name, opening_quantity: res.data.opening_qty, closing_quantity: res.data.closing_qty }] : res.data.items_summary || []);
      setNextCursor(res.data.has_more ? res.data.next_cursor : null);
      setHasLoaded(true);
    } catch (err) {
      const message = typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Failed to load stock ledger';
      toast.error(message); setLoadError(message);
      setLedgerData([]);
      setItemsSummary([]); setNextCursor(null); setHasLoaded(false);
    } finally {
      setLoading(false);
    }
  }, [selectedItemIds, siteIds, dateFrom, dateTo, txnType, newest]);

  useEffect(() => { loadLedger(); }, [selectedItemIds, siteIds, dateFrom, dateTo, txnType, newest]);

  const getIcon = (t) => {
    if (['grn_receive','bill_receive','opening_stock','return_in'].includes(t)) return <ArrowDownToLine className="w-4 h-4 text-emerald-500" />;
    if (['consumption','issue','return_out'].includes(t))                       return <ArrowUpFromLine  className="w-4 h-4 text-red-500" />;
    if (t === 'transfer_in')      return <ArrowLeftRight className="w-4 h-4 text-sky-500" />;
    if (t === 'transfer_out')     return <ArrowLeftRight className="w-4 h-4 text-orange-500" />;
    if (t?.includes('adjustment')) return <RefreshCw     className="w-4 h-4 text-purple-500" />;
    return <Package className="w-4 h-4 text-slate-400" />;
  };

  const typeLabel = t => ({
    bill_receive:'Bill Receive', grn_receive:'GRN', consumption:'Consumed',
    issue:'Issued', transfer_in:'Transfer In', transfer_out:'Transfer Out',
    adjustment_plus:'Adj(+)', adjustment_minus:'Adj(-)', opening_stock:'Opening',
  })[t] || t;

  const totalIn    = ledgerData.reduce((s, e) => s + (e.qty_in  || 0), 0);
  const totalOut   = ledgerData.reduce((s, e) => s + (e.qty_out || 0), 0);
  const totalVal   = ledgerData.reduce((s, e) => s + (e.amount  || 0), 0);
  const showItemCol = selectedItemIds.length !== 1;
  const shownRows = showItemCol ? recentOrder(ledgerData, newest, 'date') : ledgerData;
  const activeFilters = (siteIds.length?1:0)+(dateFrom?1:0)+(dateTo?1:0)+(txnType?1:0);

  return (
    <div className="-m-3 lg:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="stock-ledger-page">
      {loadError && <p role="alert" data-testid="stock-ledger-error" className="p-4 text-sm text-red-700">{loadError}</p>}

      {/* header */}
      <div className="flex items-center gap-3">
        <Button variant="ghost" onClick={() => navigate('/inventory')}><ArrowLeft className="w-5 h-5" /></Button>
        <div className="p-2 rounded-lg bg-amber-600"><Package className="w-5 h-5 text-white" /></div>
        <div>
          <h1 className="text-xl font-bold text-slate-900" data-testid="stock-ledger-title">Stock Ledger</h1>
          <p className="text-sm text-slate-500">Item-wise stock movement with running balance</p>
        </div>
      </div>

      {/* filters */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="text-xs font-medium text-slate-600 block mb-1">
              Sites <span className="text-slate-400 font-normal">(filters ledger results only)</span>
            </label>
            <MultiSelectDropdown
              options={(sites || []).map(s => ({ value: s.id, label: s.name }))}
              selected={siteIds}
              onChange={setSiteIds}
              placeholder="All Sites"
              allLabel="All Sites"
              data-testid="ledger-site-filter"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-slate-600 block mb-1">
              Items <span className="text-slate-400 font-normal">(All / Single / Multi — company database)</span>
            </label>
            <ItemMultiPicker selectedIds={selectedItemIds} onChange={setSelectedItemIds} siteIds={siteIds} />
          </div>
        </div>

        <button
          type="button"
          onClick={() => setShowAdv(v => !v)}
          className="flex items-center gap-2 text-sm text-slate-500 hover:text-slate-700 transition"
        >
          <Filter className="w-3.5 h-3.5" />
          Advanced Filters
          {activeFilters > 0 && (
            <span className="px-1.5 py-0.5 rounded-full bg-teal-100 text-teal-700 text-[10px] font-bold">{activeFilters}</span>
          )}
          {showAdv ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
        </button>

        {showAdv && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 border-t border-slate-100">
            <div>
              <label className="text-[10px] text-slate-500 block mb-1">Date From</label>
              <Input type="date" className="h-8 text-xs" value={dateFrom} onChange={e => setDateFrom(e.target.value)} />
            </div>
            <div>
              <label className="text-[10px] text-slate-500 block mb-1">Date To</label>
              <Input type="date" className="h-8 text-xs" value={dateTo} onChange={e => setDateTo(e.target.value)} />
            </div>
            <div>
              <label className="text-[10px] text-slate-500 block mb-1">Transaction Type</label>
              <Select value={txnType || 'all'} onValueChange={v => setTxnType(v === 'all' ? '' : v)}>
                <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="All Types" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Types</SelectItem>
                  {TXN_TYPES.map(t => <SelectItem key={t.value} value={t.value}>{t.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div className="flex items-end">
              <Button size="sm" variant="ghost" className="h-8 text-xs"
                onClick={() => { setDateFrom(''); setDateTo(''); setTxnType(''); setSiteIds([]); setSelectedItemIds([]); }}>
                <X className="w-3 h-3 mr-1" />Clear All
              </Button>
            </div>
          </div>
        )}
      </div>

      {/* items stock summary chips */}
      {itemsSummary.length > 0 && (
        <div className={`grid gap-3 ${itemsSummary.length === 1 ? 'grid-cols-1' : 'grid-cols-2 sm:grid-cols-3'}`}>
          {itemsSummary.map(item => (
            <div key={item.item_id}
              className="bg-amber-50 border border-amber-200 rounded-xl p-3 flex items-center justify-between">
              <div className="min-w-0">
                <p className="text-xs font-bold text-slate-800 truncate">{item.item_name}</p>
                <p className="text-[10px] text-slate-400">{item.unit}</p>
              </div>
              <div className="text-right shrink-0 ml-3">
                <p className="text-sm font-black text-amber-600">{(item.total_stock || 0).toLocaleString('en-IN')}</p>
                <p className="text-[9px] text-slate-400">in stock</p>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* ledger */}
      {loading ? (
        <div className="flex flex-col items-center justify-center py-16 gap-3">
          <Loader2 className="w-8 h-8 animate-spin text-teal-500" />
          <p className="text-sm text-slate-400">Loading stock ledger…</p>
        </div>

      ) : hasLoaded && ledgerData.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl p-12 text-center">
          <Package className="w-12 h-12 mx-auto text-slate-300 mb-3" />
          <h3 className="text-base font-semibold text-slate-600">No Transactions Found</h3>
          <p className="text-sm text-slate-400 mt-1">No stock movements for the selected filters</p>
        </div>

      ) : ledgerData.length > 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          {/* summary bar */}
          <div className="px-4 py-2 bg-slate-50 border-b flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs text-slate-500">
              {selectedItemIds.length === 0 ? 'All items' : `${selectedItemIds.length} item${selectedItemIds.length > 1 ? 's' : ''}`}
              {siteIds.length > 0 ? ` · ${siteIds.length} site${siteIds.length > 1 ? 's' : ''}` : ''}
              {' · '}<strong>{ledgerData.length}</strong> transactions
            </p>
            <div className="flex items-center gap-4 text-xs font-semibold">
              <RecentFirstButton on={newest} onToggle={toggleNewest} testId="stock-ledger-recent-first" />
              <span className="text-emerald-600">In: +{totalIn.toLocaleString('en-IN')}</span>
              <span className="text-red-600">Out: −{totalOut.toLocaleString('en-IN')}</span>
              <span className="text-slate-700">{formatCurrency(totalVal)}</span>
            </div>
          </div>

          <div className="divide-y divide-slate-200 md:hidden" data-testid="stock-ledger-mobile">
            {shownRows.map((entry, index) => <article key={index} className="min-w-0 space-y-2 p-4" data-testid={`stock-mobile-row-${index}`}>
              <div className="flex flex-wrap justify-between gap-2 text-xs text-slate-500"><span>{entry.date}</span><span>{typeLabel(entry.txn_type)}</span></div>
              <p className="break-words text-sm font-semibold">{entry.item_name}</p>
              <p className="break-words text-xs text-slate-500">{entry.site_name}</p>
              <dl className="grid grid-cols-3 gap-3 text-xs"><div><dt>In</dt><dd data-testid={`stock-mobile-in-${index}`}>{entry.qty_in}</dd></div><div><dt>Out</dt><dd data-testid={`stock-mobile-out-${index}`}>{entry.qty_out}</dd></div><div><dt>Balance</dt><dd className="font-bold" data-testid={`stock-mobile-balance-${index}`}>{entry.running_balance}</dd></div></dl>
              {(entry.transfer_id || entry.source_consumption_id || entry.txn_type === 'consumption' || entry.source_bill_id || entry.source_challan_id) && <Link data-testid={`stock-mobile-source-${index}`} className="tap-32 inline-flex items-center text-xs font-medium text-teal-700 underline" to={entry.transfer_id ? `/site-transfers/${entry.transfer_id}` : entry.source_consumption_id || entry.txn_type === 'consumption' ? `/inventory/consumptions/${entry.source_consumption_id || entry.id}/return` : entry.source_bill_id ? `/bills/${entry.source_bill_id}` : `/challans/${entry.source_challan_id}`}>{entry.txn_no || 'Source document'}</Link>}
            </article>)}
          </div>
          <div className="hidden overflow-x-auto md:block">
            <table className="w-full text-sm" data-testid="ledger-table">
              <thead className="bg-slate-800 text-white text-xs">
                <tr>
                  <th className="text-left px-3 py-2.5">Date</th>
                  {showItemCol && <th className="text-left px-3 py-2.5">Item</th>}
                  <th className="text-left px-3 py-2.5">Type</th>
                  <th className="text-left px-3 py-2.5">Ref No</th>
                  <th className="text-left px-3 py-2.5">Site</th>
                  <th className="text-right px-3 py-2.5">In</th>
                  <th className="text-right px-3 py-2.5">Out</th>
                  <th className="text-right px-3 py-2.5">Rate</th>
                  <th className="text-right px-3 py-2.5 font-bold">Balance</th>
                </tr>
              </thead>
              <tbody>
                {shownRows.map((e, idx) => (
                  <tr key={idx} className={`border-b border-slate-100 hover:bg-slate-50/70 ${idx % 2 === 1 ? 'bg-slate-50/30' : ''}`}>
                    <td className="px-3 py-2 text-xs font-mono">{e.date}</td>
                    {showItemCol && (
                      <td className="px-3 py-2">
                        <span className="text-xs font-semibold text-teal-700 bg-teal-50 px-1.5 py-0.5 rounded">
                          {e.item_name}
                        </span>
                      </td>
                    )}
                    <td className="px-3 py-2">
                      <div className="flex items-center gap-1.5">
                        {getIcon(e.txn_type)}
                        <span className="text-xs font-medium">{typeLabel(e.txn_type)}</span>
                      </div>
                    </td>
                    <td className="px-3 py-2 text-xs text-teal-700 font-mono">{(e.transfer_id || e.source_consumption_id || e.txn_type === 'consumption' || e.source_bill_id || e.source_challan_id) ? <Link data-testid={`stock-source-${idx}`} className="underline" to={e.transfer_id ? `/site-transfers/${e.transfer_id}` : e.source_consumption_id || e.txn_type === 'consumption' ? `/inventory/consumptions/${e.source_consumption_id || e.id}/return` : e.source_bill_id ? `/bills/${e.source_bill_id}` : `/challans/${e.source_challan_id}`}>{e.txn_no || 'Source'}</Link> : e.txn_no || '—'}</td>
                    <td className="px-3 py-2 text-xs">{e.site_name || '—'}</td>
                    <td className="px-3 py-2 text-right">
                      {e.qty_in > 0
                        ? <span className="font-semibold text-emerald-600">+{e.qty_in.toLocaleString('en-IN')}</span>
                        : <span className="text-slate-200">—</span>}
                    </td>
                    <td className="px-3 py-2 text-right">
                      {e.qty_out > 0
                        ? <span className="font-semibold text-red-600">−{e.qty_out.toLocaleString('en-IN')}</span>
                        : <span className="text-slate-200">—</span>}
                    </td>
                    <td className="px-3 py-2 text-right text-xs">{e.rate > 0 ? formatRate(e.rate) : '—'}</td>
                    <td className="px-3 py-2 text-right font-bold text-slate-800">
                      {(e.running_balance || 0).toLocaleString('en-IN')}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot className="bg-slate-50 border-t-2 border-slate-300">
                <tr>
                  <td colSpan={showItemCol ? 5 : 4} className="px-3 py-2 text-xs font-bold text-slate-700">DISPLAYED MOVEMENTS (NOT CLOSING VALUE)</td>
                  <td className="px-3 py-2 text-right font-bold text-emerald-600">+{totalIn.toLocaleString('en-IN')}</td>
                  <td className="px-3 py-2 text-right font-bold text-red-600">−{totalOut.toLocaleString('en-IN')}</td>
                  <td className="px-3 py-2 text-right text-xs font-bold">{formatCurrency(totalVal)}</td>
                  <td className="px-3 py-2 text-right font-bold text-slate-700">—</td>
                </tr>
              </tfoot>
            </table>
          </div>
          {nextCursor && <div className="flex flex-wrap items-center gap-4 p-4"><Button data-testid="stock-ledger-load-more" disabled={loading} onClick={() => loadLedger(nextCursor)}>Load more movements</Button><p className="text-xs text-slate-500" data-testid="stock-ledger-page-notice">Showing loaded rows. Export includes loaded rows only.</p></div>}
        </div>
      ) : null}
    </div>
  );
};

export default StockLedgerPage;
