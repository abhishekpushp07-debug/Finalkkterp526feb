import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { receiptAPI, formatCurrency, formatDate } from '../services/api';
import { 
  Plus, Filter, Landmark, ChevronLeft, ChevronRight
} from 'lucide-react';
import { Button } from '../components/ui/button';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';
import { toast } from 'sonner';

const ReceiptsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [receipts, setReceipts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ site_id: '', checked_status: '' });
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 0 });

  useEffect(() => { loadReceipts(); }, [filters, pagination.page]);

  const loadReceipts = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit, ...filters };
      Object.keys(params).forEach(k => { if (!params[k]) delete params[k]; });
      const response = await receiptAPI.getReceipts(params);
      setReceipts(response.data.receipts || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch (error) {
      toast.error('Failed to load receipts');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 animate-slide-in">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800" data-testid="receipts-title">Government Receipts</h1>
          <p className="text-slate-500 mt-1">Track RA bill payments and deductions</p>
        </div>
        {hasPermission('receipt_create') && (
          <Button onClick={() => navigate('/receipts/new')} className="btn-glossy-primary" data-testid="new-receipt-btn">
            <Plus className="w-5 h-5 mr-2" />New Receipt
          </Button>
        )}
      </div>

      <div className="glass-card p-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Select value={filters.site_id || "all"} onValueChange={(v) => setFilters({ ...filters, site_id: v === "all" ? "" : v })}>
            <SelectTrigger data-testid="filter-site"><SelectValue placeholder="All Sites" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Sites</SelectItem>
              {sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
            </SelectContent>
          </Select>
          <Select value={filters.checked_status || "all"} onValueChange={(v) => setFilters({ ...filters, checked_status: v === "all" ? "" : v })}>
            <SelectTrigger data-testid="filter-checked"><SelectValue placeholder="Check Status" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All</SelectItem>
              <SelectItem value="unchecked">Unchecked</SelectItem>
              <SelectItem value="checked">Checked</SelectItem>
            </SelectContent>
          </Select>
          <Button variant="outline" onClick={loadReceipts}><Filter className="w-4 h-4 mr-2" />Apply</Button>
        </div>
      </div>

      <div className="glass-card overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center h-64">
            <div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" />
          </div>
        ) : receipts.length === 0 ? (
          <div className="text-center py-16">
            <Landmark className="w-16 h-16 mx-auto text-slate-300 mb-4" />
            <p className="text-slate-500">No receipts found</p>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full table-glossy">
                <thead>
                  <tr>
                    <th>Receipt No</th>
                    <th>Date</th>
                    <th>Site</th>
                    <th>RA Bill</th>
                    <th>Gross</th>
                    <th>TDS</th>
                    <th>GST</th>
                    <th>Net</th>
                    <th>Check</th>
                  </tr>
                </thead>
                <tbody>
                  {receipts.map(r => (
                    <tr key={r.id} className={r.checked_status === 'unchecked' ? 'unchecked-entry' : ''} data-testid={`receipt-row-${r.id}`}>
                      <td className="font-medium text-slate-800">{r.receipt_no}</td>
                      <td>{formatDate(r.receipt_date)}</td>
                      <td>{r.site_name || '-'}</td>
                      <td>{r.ra_bill_no || '-'}</td>
                      <td className="font-medium">{formatCurrency(r.gross_amount)}</td>
                      <td className="text-red-600">{formatCurrency(r.tds_deduction)}</td>
                      <td className="text-red-600">{formatCurrency(r.gst_deduction)}</td>
                      <td className="font-bold text-emerald-600">{formatCurrency(r.net_amount)}</td>
                      <td>
                        <span className={r.checked_status === 'unchecked' ? 'unchecked-badge' : 'checked-badge'}>
                          {r.checked_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {pagination.pages > 1 && (
              <div className="flex items-center justify-between px-4 py-3 border-t border-slate-100">
                <p className="text-sm text-slate-500">Showing {(pagination.page - 1) * pagination.limit + 1} to {Math.min(pagination.page * pagination.limit, pagination.total)} of {pagination.total}</p>
                <div className="flex items-center gap-2">
                  <Button size="sm" variant="outline" disabled={pagination.page === 1} onClick={() => setPagination(p => ({ ...p, page: p.page - 1 }))}><ChevronLeft className="w-4 h-4" /></Button>
                  <span className="text-sm text-slate-600">Page {pagination.page} of {pagination.pages}</span>
                  <Button size="sm" variant="outline" disabled={pagination.page === pagination.pages} onClick={() => setPagination(p => ({ ...p, page: p.page + 1 }))}><ChevronRight className="w-4 h-4" /></Button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default ReceiptsPage;
