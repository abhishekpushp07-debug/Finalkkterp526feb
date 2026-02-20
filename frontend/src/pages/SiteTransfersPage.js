import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { siteTransferAPI, formatCurrency, formatDate } from '../services/api';
import {
  Plus, ArrowLeftRight, Eye, Loader2, Calendar,
  ChevronLeft, ChevronRight, Truck, CheckCircle2, Package, Clock, BarChart3, Filter
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FloatCard } from '../components/Theme.jsx';
import { toast } from 'sonner';

const statusConfig = {
  requested: { label: 'Requested', bg: 'bg-amber-100 text-amber-700', icon: Clock },
  approved: { label: 'Approved', bg: 'bg-blue-100 text-blue-700', icon: CheckCircle2 },
  dispatched: { label: 'Dispatched', bg: 'bg-orange-100 text-orange-700', icon: Truck },
  received: { label: 'Received', bg: 'bg-emerald-100 text-emerald-700', icon: Package },
  closed: { label: 'Closed', bg: 'bg-slate-100 text-slate-600', icon: CheckCircle2 },
};

const STATUS_OPTS = Object.entries(statusConfig).map(([k, v]) => ({ value: k, label: v.label }));

const today = () => new Date().toISOString().slice(0, 10);
const fyStart = () => { const n = new Date(); const y = n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear() - 1; return `${y}-04-01`; };
const monthStart = () => { const n = new Date(); return `${n.getFullYear()}-${String(n.getMonth()+1).padStart(2,'0')}-01`; };
const DATE_PRESETS = [
  { label: 'This FY',    get: () => ({ date_from: fyStart(), date_to: today() }) },
  { label: 'This Month', get: () => ({ date_from: monthStart(), date_to: today() }) },
  { label: 'All Time',   get: () => ({ date_from: '', date_to: '' }) },
];

const SiteTransfersPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [transfers, setTransfers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ status: '', source_site_id: '', destination_site_id: '' });
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 0 });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadTransfers(); }, [filters.status, filters.source_site_id, filters.destination_site_id, pagination.page]);

  const loadTransfers = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit };
      if (filters.status) params.status = filters.status;
      if (filters.source_site_id) params.source_site_id = filters.source_site_id;
      if (filters.destination_site_id) params.destination_site_id = filters.destination_site_id;
      const res = await siteTransferAPI.list(params);
      setTransfers(res.data.transfers || []);
      setPagination(p => ({ ...p, total: res.data.total, pages: res.data.pages }));
    } catch { toast.error('Failed to load transfers'); }
    finally { setLoading(false); }
  };

  const StatusBadge = ({ status }) => {
    const cfg = statusConfig[status] || statusConfig.requested;
    const Icon = cfg.icon;
    return (
      <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium ${cfg.bg}`}>
        <Icon className="w-3 h-3" />{cfg.label}
      </span>
    );
  };

  return (
    <div className="space-y-6" data-testid="site-transfers-page">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600">
            <ArrowLeftRight className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Site Transfers</h1>
            <p className="text-sm text-slate-500">Manage material transfers between sites</p>
          </div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => navigate('/site-transfers/kpi')} data-testid="kpi-dashboard-btn">
            <BarChart3 className="w-4 h-4 mr-2" />KPI Dashboard
          </Button>
          <Button onClick={() => navigate('/site-transfers/new')} className="bg-teal-600 hover:bg-teal-700" data-testid="new-transfer-btn">
            <Plus className="w-4 h-4 mr-2" />New Transfer
          </Button>
        </div>
      </div>

      <div className="flex flex-wrap gap-3 items-end bg-white border border-slate-200 rounded-xl p-4" data-testid="transfer-filters">
        <div>
          <label className="text-xs text-slate-500 block mb-1">Status</label>
          <Select value={filters.status} onValueChange={v => setFilters(f => ({ ...f, status: v === 'all' ? '' : v }))}>
            <SelectTrigger className="w-[150px] h-9" data-testid="filter-status"><SelectValue placeholder="All Status" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Status</SelectItem>
              {Object.entries(statusConfig).map(([k, v]) => <SelectItem key={k} value={k}>{v.label}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <div>
          <label className="text-xs text-slate-500 block mb-1">From Site</label>
          <Select value={filters.source_site_id} onValueChange={v => setFilters(f => ({ ...f, source_site_id: v === 'all' ? '' : v }))}>
            <SelectTrigger className="w-[180px] h-9" data-testid="filter-source"><SelectValue placeholder="All Sites" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Sites</SelectItem>
              {(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <div>
          <label className="text-xs text-slate-500 block mb-1">To Site</label>
          <Select value={filters.destination_site_id} onValueChange={v => setFilters(f => ({ ...f, destination_site_id: v === 'all' ? '' : v }))}>
            <SelectTrigger className="w-[180px] h-9" data-testid="filter-dest"><SelectValue placeholder="All Sites" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Sites</SelectItem>
              {(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-teal-500" /></div>
      ) : transfers.length === 0 ? (
        <div className="text-center py-16 bg-white border border-slate-200 rounded-xl">
          <ArrowLeftRight className="w-12 h-12 text-slate-300 mx-auto mb-3" />
          <p className="text-slate-500 font-medium">No transfers found</p>
          <p className="text-sm text-slate-400 mt-1">Create your first site-to-site transfer</p>
        </div>
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="transfers-table">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50">
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Transfer #</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Date</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">From</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">To</th>
                  <th className="text-left py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Items</th>
                  <th className="text-right py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Amount</th>
                  <th className="text-center py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Status</th>
                  <th className="text-center py-3 px-4 text-xs font-semibold text-slate-500 uppercase">Action</th>
                </tr>
              </thead>
              <tbody>
                {transfers.map(t => (
                  <tr key={t.id} className="border-b border-slate-100 hover:bg-slate-50 cursor-pointer" onClick={() => navigate(`/site-transfers/${t.id}`)} data-testid={`transfer-row-${t.id}`}>
                    <td className="py-3 px-4 font-mono text-teal-700 font-medium">{t.transfer_no}</td>
                    <td className="py-3 px-4 text-slate-600">{formatDate(t.transfer_date)}</td>
                    <td className="py-3 px-4 text-slate-700 font-medium">{t.source_site_name}</td>
                    <td className="py-3 px-4 text-slate-700 font-medium">{t.destination_site_name}</td>
                    <td className="py-3 px-4 text-slate-600">{(t.line_items || []).length} items</td>
                    <td className="py-3 px-4 text-right font-semibold text-slate-900">{formatCurrency(t.total_amount)}</td>
                    <td className="py-3 px-4 text-center"><StatusBadge status={t.status} /></td>
                    <td className="py-3 px-4 text-center">
                      <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/site-transfers/${t.id}`); }} data-testid={`view-transfer-${t.id}`}>
                        <Eye className="w-4 h-4" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {pagination.pages > 1 && (
            <div className="flex items-center justify-between px-4 py-3 border-t border-slate-200">
              <span className="text-sm text-slate-500">Page {pagination.page} of {pagination.pages} ({pagination.total} total)</span>
              <div className="flex gap-2">
                <Button size="sm" variant="outline" disabled={pagination.page <= 1} onClick={() => setPagination(p => ({ ...p, page: p.page - 1 }))}><ChevronLeft className="w-4 h-4" /></Button>
                <Button size="sm" variant="outline" disabled={pagination.page >= pagination.pages} onClick={() => setPagination(p => ({ ...p, page: p.page + 1 }))}><ChevronRight className="w-4 h-4" /></Button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default SiteTransfersPage;
