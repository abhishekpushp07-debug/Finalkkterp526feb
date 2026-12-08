import React, { useState, useEffect } from 'react';
import { UnresolvedP2Source } from '../components/access/SourceFields';
import { useNavigate } from 'react-router-dom';
import { formatDate } from '../services/api';
import { formatReportMoney as formatCurrency } from '../services/reportMoney';
import { Plus, FileText, Eye, Filter, Search } from 'lucide-react';
import { ExportButtons, exportSummaryDetail } from '../components/reports/rangeExportKit';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { ServerSelect } from '../components/ServerSelect';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { RejectedBadges } from '../components/RejectedBadge';
import { RejectedRows, rejectedPickFromUrl } from '../components/RejectedRows';
import { recentOrder, useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const statusColors = {
  OPEN: 'bg-amber-100 text-amber-700',
  CLOSED: 'bg-emerald-100 text-emerald-700',
  CANCELLED: 'bg-red-100 text-red-600',
};

const P2_REJECTED = ['p2_deals', 'p2_receipts'];

const P2DashboardPage = () => {
  const navigate = useNavigate();
  const [rejectedPick, setRejectedPick] = useState(() => rejectedPickFromUrl(P2_REJECTED));
  const [data, setData] = useState(null);
  const [supplierData, setSupplierData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ date_from: '', date_to: '', party_id: '' });
  const [search, setSearch] = useState('');
  const [viewMode, setViewMode] = useState('deals'); // 'deals' | 'suppliers'

  const load = async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      if (filters.party_id) params.party_id = filters.party_id;
      const [dashRes, supRes] = await Promise.all([
        api.get('/api/p2/dashboard', { params }),
        api.get('/api/p2/supplier-summary', { params: { date_from: filters.date_from || undefined, date_to: filters.date_to || undefined } }),
      ]);
      setData(dashRes.data);
      setSupplierData(supRes.data);
    } catch { toast.error('Failed to load P2 dashboard'); }
    finally { setLoading(false); }
  };

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { load(); }, []);

  const filteredDeals = (data?.deals || []).filter(d =>
    !search || d.party?.toLowerCase().includes(search.toLowerCase()) || d.deal_no?.toLowerCase().includes(search.toLowerCase())
  );

  const [newest, toggleNewest] = useRecentFirst('p2_deals');   // screen order only; the file keeps the list order
  const shownDeals = recentOrder(filteredDeals, newest, 'deal_date');
  const tiles = data?.tiles || {};
  const shownSuppliers = (supplierData?.suppliers || []).filter(s => !search || s.supplier_name?.toLowerCase().includes(search.toLowerCase()));

  // The file carries exactly what this page shows: the six tiles, Supplier Summary and the Deals list (same filters and search).
  const exportFile = format => exportSummaryDetail(format, {
    filename: `p2_commission_deals_${filters.date_from || 'start'}_to_${filters.date_to || 'today'}`, title: 'P2 - Commission Deals',
    period: `${filters.date_from ? formatDate(filters.date_from) : 'Shuru se'} to ${filters.date_to ? formatDate(filters.date_to) : 'aaj tak'}${search ? ` · Search: ${search}` : ''}`,
    summary: {
      totals: [['Deals', tiles.total_deals || 0], ['Bill Amount', tiles.total_bill_amount || 0], ['Commission', tiles.total_commission || 0],
        ['Net Receivable', tiles.net_receivable || 0], ['Received', tiles.received || 0], ['Pending', tiles.pending || 0]],
      head: ['Supplier', 'Pending', 'Deals', 'Bill Amount', 'Commission', 'Received', 'Last Deal'],
      rows: shownSuppliers.map(s => [s.supplier_name, s.total_pending || 0, `${s.total_deals} (${s.open_deals} open${s.cancelled_deals ? `, ${s.cancelled_deals} cancelled` : ''})`,
        s.total_bill_amount || 0, s.total_commission || 0, s.total_received || 0, formatDate(s.last_deal_date)]),
    },
    detail: {
      head: ['Deal #', 'Pending', 'Date', 'Party', 'Bill Amt', 'Commission', 'Received', 'Status'],
      rows: [...filteredDeals.map(d => [d.deal_no, d.pending || 0, formatDate(d.deal_date), d.party, d.bill_amount || 0, d.commission || 0, d.received || 0, d.status]),
        [`${filteredDeals.length} deals`, filteredDeals.reduce((s, d) => s + (d.pending || 0), 0), '', 'Total Pending', '', '', '', '']],
      bold: new Set([filteredDeals.length]),
    },
  }).catch(() => toast.error('Export nahi bana. Dobara koshish kijiye.'));

  return (
    <div className="min-h-screen w-full min-w-0 max-w-full p-4 sm:p-6 space-y-5" style={{ background: 'linear-gradient(160deg,#fff1f2 0%,#fce7f3 50%,#f8fafc 100%)' }} data-testid="p2-dashboard-page">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-rose-600 to-pink-700">
            <FileText className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">P2 — Commission Deals<RejectedBadges modules={P2_REJECTED} onShow={setRejectedPick} active={rejectedPick} /></h1>
            <p className="text-sm text-slate-500">Commercial amounts, withheld commission &amp; collections</p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <ExportButtons testId="p2-export" onExport={exportFile} disabled={loading || !data} />
          <Button onClick={() => navigate('/p2/new')} className="bg-rose-600 hover:bg-rose-700" data-testid="new-deal-btn">
            <Plus className="w-4 h-4 mr-2" />New Deal
          </Button>
        </div>
      </div>

      {/* Tiles */}
      {!loading && data && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3" data-testid="p2-tiles">
          <div className="bg-white border border-slate-200 rounded-lg p-4">
            <p className="text-xs text-slate-500 uppercase font-medium">Deals</p>
            <p className="text-2xl font-bold text-slate-900 mt-1">{tiles.total_deals || 0}</p>
          </div>
          <div className="bg-white border border-slate-200 rounded-lg p-4">
            <p className="text-xs text-slate-500 uppercase font-medium">Bill Amount</p>
            <p className="text-lg font-bold text-slate-900 mt-1">{formatCurrency(tiles.total_bill_amount)}</p>
          </div>
          <div className="bg-white border border-rose-200 rounded-lg p-4">
            <p className="text-xs text-rose-500 uppercase font-medium">Commission</p>
            <p className="text-lg font-bold text-rose-700 mt-1">{formatCurrency(tiles.total_commission)}</p>
          </div>
          <div className="bg-white border border-blue-200 rounded-lg p-4">
            <p className="text-xs text-blue-500 uppercase font-medium">Net Receivable</p>
            <p className="text-lg font-bold text-blue-700 mt-1">{formatCurrency(tiles.net_receivable)}</p>
          </div>
          <div className="bg-white border border-emerald-200 rounded-lg p-4">
            <p className="text-xs text-emerald-500 uppercase font-medium">Received</p>
            <p className="text-lg font-bold text-emerald-700 mt-1">{formatCurrency(tiles.received)}</p>
          </div>
          <div className="bg-white border border-amber-200 rounded-lg p-4">
            <p className="text-xs text-amber-500 uppercase font-medium">Pending</p>
            <p className="text-xl font-bold text-amber-700 mt-1">{formatCurrency(tiles.pending)}</p>
          </div>
        </div>
      )}

      {/* Filters */}
      <UnresolvedP2Source />
      <div className="flex flex-wrap gap-3 items-end bg-white border border-slate-200 rounded-xl p-4" data-testid="p2-filters">
        <div>
          <label className="text-xs text-slate-500 block mb-1">Party</label>
          <ServerSelect
            endpoint="/api/masters/smart/parties"
            params={{ party_type: 'supplier' }}
            responseKey="parties"
            value={filters.party_id}
            onValueChange={v => setFilters(f => ({ ...f, party_id: v }))}
            placeholder="All Parties"
            testId="filter-party"
            className="w-[180px]"
          />
        </div>
        <div><label className="text-xs text-slate-500 block mb-1">From</label><Input type="date" className="h-9 w-[140px]" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} /></div>
        <div><label className="text-xs text-slate-500 block mb-1">To</label><Input type="date" className="h-9 w-[140px]" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} /></div>
        <Button size="sm" className="h-9" onClick={load} data-testid="apply-filters-btn"><Filter className="w-4 h-4 mr-1" />Apply</Button>
      </div>

      {/* View Toggle */}
      <div className="flex items-center gap-2" data-testid="p2-view-toggle">
        <button className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${viewMode === 'deals' ? 'bg-rose-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}
          onClick={() => setViewMode('deals')}>Deals</button>
        <button className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${viewMode === 'suppliers' ? 'bg-rose-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}
          onClick={() => setViewMode('suppliers')}>Supplier Summary</button>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
        <Input className="pl-10" placeholder={viewMode === 'deals' ? "Search deal no or party..." : "Search supplier..."} value={search} onChange={e => setSearch(e.target.value)} data-testid="search-deals" />
      </div>

      {/* Supplier Summary View */}
      {rejectedPick && <RejectedRows module={rejectedPick} onClose={() => setRejectedPick('')} onOpen={r => navigate(`/p2/${r.parent_id}`)} />}
      {!rejectedPick && viewMode === 'suppliers' && !loading && supplierData && (
        <ResponsiveTable
          columns={[
            { key: 'supplier_name', label: 'Supplier', priority: 1, render: s => <span className="font-medium text-slate-800">{s.supplier_name}</span> },
            { key: 'total_pending', label: 'Pending', priority: 1, align: 'right', render: s => <span className="font-bold text-amber-700">{formatCurrency(s.total_pending)}</span> },
            { key: 'total_deals', label: 'Deals', priority: 2, render: s => <span className="text-slate-600">{s.total_deals} ({s.open_deals} open{s.cancelled_deals ? `, ${s.cancelled_deals} cancelled` : ''})</span> },
            { key: 'total_bill_amount', label: 'Bill Amount', priority: 2, align: 'right', render: s => <span className="text-slate-700">{formatCurrency(s.total_bill_amount)}</span> },
            { key: 'total_commission', label: 'Commission', priority: 2, align: 'right', render: s => <span className="text-rose-600">{formatCurrency(s.total_commission)}</span> },
            { key: 'total_received', label: 'Received', priority: 3, align: 'right', render: s => <span className="text-emerald-700">{formatCurrency(s.total_received)}</span> },
            { key: 'last_deal_date', label: 'Last Deal', priority: 3, render: s => <span className="text-slate-500 text-xs">{formatDate(s.last_deal_date)}</span> },
          ]}
          data={shownSuppliers}
          testIdPrefix="p2-suppliers"
          emptyMessage="No supplier data"
          onRowClick={s => { setFilters(f => ({ ...f, party_id: s.supplier_id })); setViewMode('deals'); load(); }}
          footer={(supplierData.summary && (
            <div className="flex justify-between text-sm">
              <span className="text-slate-600">{supplierData.summary.suppliers} suppliers</span>
              <span className="font-bold text-amber-700">Total Pending: {formatCurrency(supplierData.summary.total_pending)}</span>
            </div>
          ))}
        />
      )}

      {/* Deals View (existing) */}
      {!rejectedPick && viewMode === 'deals' && <div className="flex justify-end"><RecentFirstButton on={newest} onToggle={toggleNewest} testId="p2-deals-recent-first" /></div>}
      {!rejectedPick && viewMode === 'deals' && (loading ? (
        <SkeletonTable rows={6} cols={5} />
      ) : (
        <ResponsiveTable
          columns={[
            { key: 'deal_no', label: 'Deal #', priority: 1, render: d => <span className="font-mono text-rose-700 font-medium">{d.deal_no}</span> },
            { key: 'pending', label: 'Pending', priority: 1, align: 'right', render: d => <span className="font-bold text-amber-700">{formatCurrency(d.pending)}</span> },
            { key: 'deal_date', label: 'Date', priority: 2, render: d => <span className="text-slate-600 text-xs">{formatDate(d.deal_date)}</span> },
            { key: 'party', label: 'Party', priority: 1, render: d => <span className="font-medium text-slate-800">{d.party}</span> },
            { key: 'bill_amount', label: 'Bill Amt', priority: 2, align: 'right', render: d => <span className="text-slate-700">{formatCurrency(d.bill_amount)}</span> },
            { key: 'commission', label: 'Commission', priority: 2, align: 'right', render: d => <span className="text-rose-600">{formatCurrency(d.commission)}</span> },
            { key: 'received', label: 'Received', priority: 3, align: 'right', render: d => <span className="text-emerald-700">{formatCurrency(d.received)}</span> },
            { key: 'status', label: 'Status', priority: 1, render: d => <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusColors[d.status] || 'bg-slate-100 text-slate-600'}`}>{d.status}</span> },
            { key: 'action', label: '', priority: 1, render: d => <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/p2/${d.id}`); }}><Eye className="w-4 h-4" /></Button> },
          ]}
          data={shownDeals}
          testIdPrefix="p2-deals"
          emptyMessage="No P2 deals found"
          onRowClick={d => navigate(`/p2/${d.id}`)}
          footer={filteredDeals.length > 0 && (
            <div className="flex justify-between text-sm">
              <span className="text-slate-600">{filteredDeals.length} deals</span>
              <span className="font-bold text-amber-700">Total Pending: {formatCurrency(filteredDeals.reduce((s, d) => s + (d.pending || 0), 0))}</span>
            </div>
          )}
        />
      ))}
    </div>
  );
};

export default P2DashboardPage;
