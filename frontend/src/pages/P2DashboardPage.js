import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { formatCurrency, formatDate, partyAPI } from '../services/api';
import {
  Plus, Loader2, FileText, Eye, Filter, Search,
  ChevronLeft, ChevronRight, DollarSign, TrendingDown, TrendingUp, Clock, Download
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const statusColors = {
  OPEN: 'bg-amber-100 text-amber-700',
  CLOSED: 'bg-emerald-100 text-emerald-700',
  CANCELLED: 'bg-red-100 text-red-600',
};

const P2DashboardPage = () => {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ date_from: '', date_to: '', party_id: '' });
  const [parties, setParties] = useState([]);
  const [search, setSearch] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      if (filters.party_id) params.party_id = filters.party_id;
      const res = await api.get('/api/p2/dashboard', { params });
      setData(res.data);
    } catch { toast.error('Failed to load P2 dashboard'); }
    finally { setLoading(false); }
  };

  useEffect(() => { load(); partyAPI.getParties().then(r => setParties(r.data?.parties || [])).catch(() => {}); }, []);

  const filteredDeals = (data?.deals || []).filter(d =>
    !search || d.party?.toLowerCase().includes(search.toLowerCase()) || d.deal_no?.toLowerCase().includes(search.toLowerCase())
  );

  const tiles = data?.tiles || {};

  return (
    <div className="space-y-6" data-testid="p2-dashboard-page">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-rose-600 to-pink-700">
            <FileText className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">P2 — Commission Deals</h1>
            <p className="text-sm text-slate-500">GST bill commission tracking &amp; receivables</p>
          </div>
        </div>
        <Button onClick={() => navigate('/p2/new')} className="bg-rose-600 hover:bg-rose-700" data-testid="new-deal-btn">
          <Plus className="w-4 h-4 mr-2" />New Deal
        </Button>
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
      <div className="flex flex-wrap gap-3 items-end bg-white border border-slate-200 rounded-xl p-4" data-testid="p2-filters">
        <div>
          <label className="text-xs text-slate-500 block mb-1">Party</label>
          <Select value={filters.party_id || 'all'} onValueChange={v => setFilters(f => ({ ...f, party_id: v === 'all' ? '' : v }))}>
            <SelectTrigger className="w-[180px] h-9" data-testid="filter-party"><SelectValue placeholder="All Parties" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Parties</SelectItem>
              {parties.map(p => <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <div><label className="text-xs text-slate-500 block mb-1">From</label><Input type="date" className="h-9 w-[140px]" value={filters.date_from} onChange={e => setFilters(f => ({ ...f, date_from: e.target.value }))} /></div>
        <div><label className="text-xs text-slate-500 block mb-1">To</label><Input type="date" className="h-9 w-[140px]" value={filters.date_to} onChange={e => setFilters(f => ({ ...f, date_to: e.target.value }))} /></div>
        <Button size="sm" className="h-9" onClick={load} data-testid="apply-filters-btn"><Filter className="w-4 h-4 mr-1" />Apply</Button>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
        <Input className="pl-10" placeholder="Search deal no or party..." value={search} onChange={e => setSearch(e.target.value)} data-testid="search-deals" />
      </div>

      {/* Table */}
      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-rose-500" /></div>
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="p2-deals-table">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50">
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Deal #</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Date</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Party</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Bill Amt</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Commission</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Net Recv</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Received</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Pending</th>
                  <th className="text-center py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Status</th>
                  <th className="text-center py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Action</th>
                </tr>
              </thead>
              <tbody>
                {filteredDeals.length === 0 ? (
                  <tr><td colSpan={10} className="py-8 text-center text-slate-400">No P2 deals found</td></tr>
                ) : filteredDeals.map((d, i) => (
                  <tr key={d.id} className="border-b border-slate-100 hover:bg-slate-50 cursor-pointer" onClick={() => navigate(`/p2/${d.id}`)} data-testid={`deal-row-${i}`}>
                    <td className="py-3 px-4 font-mono text-rose-700 font-medium">{d.deal_no}</td>
                    <td className="py-3 px-4 text-slate-600">{formatDate(d.deal_date)}</td>
                    <td className="py-3 px-4 font-medium text-slate-800">{d.party}</td>
                    <td className="py-3 px-4 text-right text-slate-700">{formatCurrency(d.bill_amount)}</td>
                    <td className="py-3 px-4 text-right text-rose-600">{formatCurrency(d.commission)}</td>
                    <td className="py-3 px-4 text-right text-blue-700">{formatCurrency(d.net_receivable)}</td>
                    <td className="py-3 px-4 text-right text-emerald-700">{formatCurrency(d.received)}</td>
                    <td className="py-3 px-4 text-right font-bold text-amber-700">{formatCurrency(d.pending)}</td>
                    <td className="py-3 px-4 text-center">
                      <span className={`inline-flex px-2 py-0.5 rounded-full text-xs font-medium ${statusColors[d.status] || 'bg-slate-100 text-slate-600'}`}>{d.status}</span>
                    </td>
                    <td className="py-3 px-4 text-center">
                      <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/p2/${d.id}`); }}><Eye className="w-4 h-4" /></Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {filteredDeals.length > 0 && (
            <div className="px-4 py-3 border-t border-slate-200 bg-slate-50 flex justify-between text-sm">
              <span className="text-slate-600">{filteredDeals.length} deals</span>
              <span className="font-bold text-amber-700">Total Pending: {formatCurrency(filteredDeals.reduce((s, d) => s + (d.pending || 0), 0))}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default P2DashboardPage;
