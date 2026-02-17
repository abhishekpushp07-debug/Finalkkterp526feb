import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { challanAPI, formatCurrency, formatDate } from '../services/api';
import { Plus, Filter, FileText, Eye, Edit, CheckCircle, ArrowRightCircle, ChevronLeft, ChevronRight, Download } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { SavedFilters } from '../components/SavedFilters';
import { toast } from 'sonner';

const ChallansPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [challans, setChallans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ site_ids: [], status: '', checked_status: '' });
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 0 });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadChallans(); }, [filters, pagination.page]);

  const loadChallans = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit, ...filters };
      if (filters.site_ids?.length) params.site_id = filters.site_ids.join(',');
      delete params.site_ids;
      Object.keys(params).forEach(key => { if (!params[key]) delete params[key]; });
      const response = await challanAPI.getChallans(params);
      setChallans(response.data.challans || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch { toast.error('Failed to load challans'); }
    finally { setLoading(false); }
  };

  const handleConvert = async (id) => {
    try { await challanAPI.convertToBill(id); toast.success('Converted to bill!'); loadChallans(); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed to convert'); }
  };

  const statusStyles = { draft: 'bg-slate-100 text-slate-700', submitted: 'bg-yellow-100 text-yellow-700', office_edited: 'bg-blue-100 text-blue-700', approved: 'bg-emerald-100 text-emerald-700', converted: 'bg-sky-100 text-sky-700', rejected: 'bg-red-100 text-red-700', pending: 'bg-amber-100 text-amber-700' };

  const handleCSV = () => {
    if (!challans.length) return;
    const rows = [['Challan No','Date','Status','Site','Party','Amount','Checked']];
    challans.forEach(c => rows.push([c.challan_no, c.challan_date, c.status, c.site_name, c.party_name, c.total_amount||c.grand_total, c.checked_status]));
    const csv = rows.map(r => r.map(v => `"${v || ''}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `challans_${new Date().toISOString().slice(0,10)}.csv`; a.click();
    toast.success('CSV exported');
  };

  const columns = [
    { key: 'challan_no', label: 'Challan No', priority: 1, render: r => <span className="font-medium text-slate-800 font-mono text-xs">{r.challan_no}</span> },
    { key: 'amount', label: 'Amount', priority: 1, align: 'right', render: r => <span className="font-semibold text-slate-900">{formatCurrency(r.total_amount || r.grand_total)}</span> },
    { key: 'challan_date', label: 'Date', priority: 2, render: r => <span className="text-slate-600 text-xs">{formatDate(r.challan_date)}</span> },
    { key: 'status', label: 'Status', priority: 1, render: r => <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusStyles[r.status] || 'bg-slate-100 text-slate-700'}`}>{r.status}</span> },
    { key: 'site_name', label: 'Site', priority: 3, render: r => <span className="text-slate-600 text-xs truncate max-w-[150px] block">{r.site_name || '-'}</span> },
    { key: 'party_name', label: 'Party', priority: 2, render: r => <span className="text-slate-700">{r.party_name || '-'}</span> },
    { key: 'checked_status', label: 'Check', priority: 3, render: r => <span className={r.checked_status === 'unchecked' ? 'text-amber-600 text-xs' : 'text-emerald-600 text-xs'}>{r.checked_status}</span> },
    { key: 'actions', label: '', priority: 1, render: r => (
      <div className="flex items-center gap-1">
        <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/challans/${r.id}`); }}><Eye className="w-4 h-4" /></Button>
        {hasPermission('challan_edit') && <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/challans/${r.id}/edit`); }}><Edit className="w-4 h-4" /></Button>}
        {hasPermission('challan_convert') && r.status === 'approved' && <Button size="sm" variant="ghost" className="text-sky-600" onClick={e => { e.stopPropagation(); handleConvert(r.id); }}><ArrowRightCircle className="w-4 h-4" /></Button>}
      </div>
    )},
  ];

  return (
    <div className="space-y-4 sm:space-y-6 animate-slide-in" data-testid="challans-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-slate-800">Challans</h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">Manage delivery challans & convert to bills</p>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={handleCSV} disabled={!challans.length} data-testid="export-csv-btn"><Download className="w-4 h-4 mr-1" />CSV</Button>
          {hasPermission('challan_create') && <Button onClick={() => navigate('/challans/new')} className="btn-glossy-secondary" data-testid="new-challan-btn"><Plus className="w-4 h-4 mr-1" />New Challan</Button>}
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 sm:gap-4 bg-white border border-slate-200 rounded-xl p-3 sm:p-4">
        <Select value={filters.site_id || "all"} onValueChange={v => setFilters(f => ({ ...f, site_id: v === "all" ? "" : v }))}>
          <SelectTrigger className="h-9"><SelectValue placeholder="All Sites" /></SelectTrigger>
          <SelectContent><SelectItem value="all">All Sites</SelectItem>{sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
        </Select>
        <Select value={filters.status || "all"} onValueChange={v => setFilters(f => ({ ...f, status: v === "all" ? "" : v }))}>
          <SelectTrigger className="h-9"><SelectValue placeholder="All Status" /></SelectTrigger>
          <SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="pending">Pending</SelectItem><SelectItem value="approved">Approved</SelectItem><SelectItem value="converted">Converted</SelectItem></SelectContent>
        </Select>
        <Select value={filters.checked_status || "all"} onValueChange={v => setFilters(f => ({ ...f, checked_status: v === "all" ? "" : v }))}>
          <SelectTrigger className="h-9"><SelectValue placeholder="Check Status" /></SelectTrigger>
          <SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="unchecked">Unchecked</SelectItem><SelectItem value="checked">Checked</SelectItem></SelectContent>
        </Select>
        <Button variant="outline" className="h-9" onClick={loadChallans}><Filter className="w-4 h-4 mr-1" />Apply</Button>
        <SavedFilters page="challans" currentFilters={filters} onApply={f => { setFilters(f); setPagination(p => ({...p, page: 1})); }} />
      </div>

      {loading ? <SkeletonTable rows={8} cols={6} /> : (
        <ResponsiveTable columns={columns} data={challans} testIdPrefix="challans" emptyMessage="No challans found"
          remarkKey="remarks"
          onRowClick={r => navigate(`/challans/${r.id}`)}
          footer={pagination.total > 0 && (
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-500">Showing {(pagination.page-1)*pagination.limit+1}-{Math.min(pagination.page*pagination.limit, pagination.total)} of {pagination.total}</span>
              <div className="flex items-center gap-2">
                <Button size="sm" variant="outline" disabled={pagination.page===1} onClick={() => setPagination(p => ({...p, page: p.page-1}))}><ChevronLeft className="w-4 h-4" /></Button>
                <span className="text-slate-600">Page {pagination.page}/{pagination.pages}</span>
                <Button size="sm" variant="outline" disabled={pagination.page===pagination.pages} onClick={() => setPagination(p => ({...p, page: p.page+1}))}><ChevronRight className="w-4 h-4" /></Button>
              </div>
            </div>
          )}
        />
      )}
    </div>
  );
};

export default ChallansPage;
