import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { billAPI, formatCurrency, formatDate } from '../services/api';
import { Plus, Filter, Receipt, Eye, Edit, ChevronLeft, ChevronRight, Download } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { SavedFilters } from '../components/SavedFilters';
import { toast } from 'sonner';

const BillsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [bills, setBills] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ site_ids: [], bill_type: '', checked_status: '' });
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 0 });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadBills(); }, [filters, pagination.page]);

  const loadBills = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit, ...filters };
      if (filters.site_ids.length) params.site_id = filters.site_ids.join(',');
      delete params.site_ids;
      Object.keys(params).forEach(key => { if (!params[key]) delete params[key]; });
      const response = await billAPI.getBills(params);
      setBills(response.data.bills || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch { toast.error('Failed to load bills'); }
    finally { setLoading(false); }
  };

  const typeLabels = { supplier_bill: 'Supplier', subcontractor_bill: 'Subcontractor', labour_bill: 'Labour', staff_claim: 'Staff Claim', office_expense: 'Office', site_transfer_bill: 'Site Transfer' };
  const typeStyles = { supplier_bill: 'bg-sky-100 text-sky-700', subcontractor_bill: 'bg-pink-100 text-pink-700', labour_bill: 'bg-emerald-100 text-emerald-700', staff_claim: 'bg-yellow-100 text-yellow-700', office_expense: 'bg-slate-100 text-slate-700', site_transfer_bill: 'bg-orange-100 text-orange-700' };

  const handleCSV = () => {
    if (!bills.length) return;
    const rows = [['Bill No','Date','Type','Site','Party','Amount','Status']];
    bills.forEach(b => rows.push([b.bill_no, b.bill_date, b.bill_type, b.site_name, b.party_name, b.total_amount, b.checked_status]));
    const csv = rows.map(r => r.map(v => `"${v || ''}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `bills_${new Date().toISOString().slice(0,10)}.csv`; a.click();
    toast.success('CSV exported');
  };

  const columns = [
    { key: 'bill_no', label: 'Bill No', priority: 1, render: r => <span className="font-medium text-slate-800 font-mono text-xs">{r.bill_no}</span> },
    { key: 'total_amount', label: 'Amount', priority: 1, align: 'right', render: r => <span className="font-semibold text-slate-900">{formatCurrency(r.total_amount)}</span> },
    { key: 'bill_date', label: 'Date', priority: 2, render: r => <span className="text-slate-600 text-xs">{formatDate(r.bill_date)}</span> },
    { key: 'bill_type', label: 'Type', priority: 2, render: r => <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${typeStyles[r.bill_type] || 'bg-slate-100 text-slate-700'}`}>{typeLabels[r.bill_type] || r.bill_type}</span> },
    { key: 'site_name', label: 'Site', priority: 3, render: r => <span className="text-slate-600 text-xs truncate max-w-[150px] block">{r.site_name || '-'}</span> },
    { key: 'party_name', label: 'Party', priority: 2, render: r => <span className="text-slate-700">{r.party_name || '-'}</span> },
    { key: 'checked_status', label: 'Check', priority: 3, render: r => <span className={r.checked_status === 'unchecked' ? 'text-amber-600 text-xs' : 'text-emerald-600 text-xs'}>{r.checked_status}</span> },
    { key: 'actions', label: '', priority: 1, render: r => (
      <div className="flex items-center gap-1">
        <Button size="sm" variant="ghost" onClick={(e) => { e.stopPropagation(); navigate(`/bills/${r.id}`); }} data-testid={`view-bill-${r.id}`}><Eye className="w-4 h-4" /></Button>
        {hasPermission('bill_edit') && <Button size="sm" variant="ghost" onClick={(e) => { e.stopPropagation(); navigate(`/bills/${r.id}/edit`); }} data-testid={`edit-bill-${r.id}`}><Edit className="w-4 h-4" /></Button>}
      </div>
    )},
  ];

  return (
    <div className="space-y-4 sm:space-y-6 animate-slide-in" data-testid="bills-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-slate-800">Bills</h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">Manage supplier, subcontractor, and labour bills</p>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={handleCSV} disabled={!bills.length} data-testid="export-csv-btn"><Download className="w-4 h-4 mr-1" />CSV</Button>
          {hasPermission('bill_create') && <Button onClick={() => navigate('/bills/new')} className="btn-glossy-secondary" data-testid="new-bill-btn"><Plus className="w-4 h-4 mr-1" />New Bill</Button>}
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 sm:gap-4 bg-white border border-slate-200 rounded-xl p-3 sm:p-4">
        <Select value={filters.site_id || "all"} onValueChange={v => setFilters(f => ({ ...f, site_id: v === "all" ? "" : v }))}>
          <SelectTrigger className="h-9" data-testid="filter-site"><SelectValue placeholder="All Sites" /></SelectTrigger>
          <SelectContent><SelectItem value="all">All Sites</SelectItem>{sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
        </Select>
        <Select value={filters.bill_type || "all"} onValueChange={v => setFilters(f => ({ ...f, bill_type: v === "all" ? "" : v }))}>
          <SelectTrigger className="h-9" data-testid="filter-type"><SelectValue placeholder="All Types" /></SelectTrigger>
          <SelectContent><SelectItem value="all">All Types</SelectItem><SelectItem value="supplier_bill">Supplier</SelectItem><SelectItem value="subcontractor_bill">Subcon</SelectItem><SelectItem value="labour_bill">Labour</SelectItem><SelectItem value="site_transfer_bill">Site Transfer</SelectItem></SelectContent>
        </Select>
        <Select value={filters.checked_status || "all"} onValueChange={v => setFilters(f => ({ ...f, checked_status: v === "all" ? "" : v }))}>
          <SelectTrigger className="h-9" data-testid="filter-checked"><SelectValue placeholder="Check Status" /></SelectTrigger>
          <SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="unchecked">Unchecked</SelectItem><SelectItem value="checked">Checked</SelectItem></SelectContent>
        </Select>
        <Button variant="outline" className="h-9" onClick={loadBills}><Filter className="w-4 h-4 mr-1" />Apply</Button>
        <SavedFilters page="bills" currentFilters={filters} onApply={f => { setFilters(f); setPagination(p => ({...p, page: 1})); }} />
      </div>

      {loading ? <SkeletonTable rows={8} cols={6} /> : (
        <>
          <ResponsiveTable columns={columns} data={bills} testIdPrefix="bills" emptyMessage="No bills found"
            remarkKey="remarks"
            onRowClick={r => navigate(`/bills/${r.id}`)}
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
        </>
      )}
    </div>
  );
};

export default BillsPage;
