import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { receiptAPI, formatCurrency, formatDate } from '../services/api';
import { Plus, Filter, Landmark, ChevronLeft, ChevronRight, Download } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { toast } from 'sonner';

const ReceiptsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [receipts, setReceipts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ site_id: '', checked_status: '' });
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 0 });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadReceipts(); }, [filters, pagination.page]);

  const loadReceipts = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit, ...filters };
      Object.keys(params).forEach(k => { if (!params[k]) delete params[k]; });
      const response = await receiptAPI.getReceipts(params);
      setReceipts(response.data.receipts || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch { toast.error('Failed to load receipts'); }
    finally { setLoading(false); }
  };

  const handleCSV = () => {
    if (!receipts.length) return;
    const rows = [['Receipt No','Date','Site','RA Bill','Gross','TDS','GST','Net','Status']];
    receipts.forEach(r => rows.push([r.receipt_no, r.receipt_date, r.site_name, r.ra_bill_no, r.gross_amount, r.tds_deduction, r.gst_deduction, r.net_amount, r.checked_status]));
    const csv = rows.map(r => r.map(v => `"${v||''}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `govt_receipts_${new Date().toISOString().slice(0,10)}.csv`; a.click();
    toast.success('CSV exported');
  };

  const columns = [
    { key: 'receipt_no', label: 'Receipt No', priority: 1, render: r => <span className="font-medium text-slate-800 font-mono text-xs">{r.receipt_no}</span> },
    { key: 'net_amount', label: 'Net Amount', priority: 1, align: 'right', render: r => <span className="font-bold text-emerald-700">{formatCurrency(r.net_amount)}</span> },
    { key: 'receipt_date', label: 'Date', priority: 2, render: r => <span className="text-slate-600 text-xs">{formatDate(r.receipt_date)}</span> },
    { key: 'site_name', label: 'Site', priority: 2, render: r => <span className="text-slate-700">{r.site_name || '-'}</span> },
    { key: 'ra_bill_no', label: 'RA Bill', priority: 3, render: r => <span className="text-slate-600 text-xs">{r.ra_bill_no || '-'}</span> },
    { key: 'gross_amount', label: 'Gross', priority: 2, align: 'right', render: r => <span className="text-slate-700">{formatCurrency(r.gross_amount)}</span> },
    { key: 'tds', label: 'TDS', priority: 3, align: 'right', render: r => <span className="text-red-600 text-xs">{formatCurrency(r.tds_deduction)}</span> },
    { key: 'gst', label: 'GST Ded.', priority: 3, align: 'right', render: r => <span className="text-red-600 text-xs">{formatCurrency(r.gst_deduction)}</span> },
    { key: 'checked_status', label: 'Check', priority: 3, render: r => <span className={r.checked_status === 'unchecked' ? 'text-amber-600 text-xs' : 'text-emerald-600 text-xs'}>{r.checked_status}</span> },
  ];

  return (
    <div className="space-y-4 sm:space-y-6 animate-slide-in" data-testid="receipts-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-slate-800" data-testid="receipts-title">Government Receipts</h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">Track RA bill payments and deductions</p>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={handleCSV} disabled={!receipts.length} data-testid="export-csv-btn"><Download className="w-4 h-4 mr-1" />CSV</Button>
          {hasPermission('receipt_create') && <Button onClick={() => navigate('/receipts/new')} className="btn-glossy-primary" data-testid="new-receipt-btn"><Plus className="w-4 h-4 mr-1" />New Receipt</Button>}
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 sm:gap-4 bg-white border border-slate-200 rounded-xl p-3 sm:p-4">
        <Select value={filters.site_id || "all"} onValueChange={v => setFilters(f => ({ ...f, site_id: v === "all" ? "" : v }))}><SelectTrigger className="h-9" data-testid="filter-site"><SelectValue placeholder="All Sites" /></SelectTrigger><SelectContent><SelectItem value="all">All Sites</SelectItem>{sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent></Select>
        <Select value={filters.checked_status || "all"} onValueChange={v => setFilters(f => ({ ...f, checked_status: v === "all" ? "" : v }))}><SelectTrigger className="h-9" data-testid="filter-checked"><SelectValue placeholder="Status" /></SelectTrigger><SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="unchecked">Unchecked</SelectItem><SelectItem value="checked">Checked</SelectItem></SelectContent></Select>
        <Button variant="outline" className="h-9" onClick={loadReceipts}><Filter className="w-4 h-4 mr-1" />Apply</Button>
      </div>

      {loading ? <SkeletonTable rows={8} cols={5} /> : (
        <ResponsiveTable columns={columns} data={receipts} testIdPrefix="receipts" emptyMessage="No receipts found"
          footer={pagination.total > 0 && (
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-500">{(pagination.page-1)*pagination.limit+1}-{Math.min(pagination.page*pagination.limit, pagination.total)} of {pagination.total}</span>
              <div className="flex items-center gap-2">
                <Button size="sm" variant="outline" disabled={pagination.page===1} onClick={() => setPagination(p => ({...p, page: p.page-1}))}><ChevronLeft className="w-4 h-4" /></Button>
                <span className="text-slate-600 text-xs">Page {pagination.page}/{pagination.pages}</span>
                <Button size="sm" variant="outline" disabled={pagination.page===pagination.pages} onClick={() => setPagination(p => ({...p, page: p.page+1}))}><ChevronRight className="w-4 h-4" /></Button>
              </div>
            </div>
          )}
        />
      )}
    </div>
  );
};

export default ReceiptsPage;
