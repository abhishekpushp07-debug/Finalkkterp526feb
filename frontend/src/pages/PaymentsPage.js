import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { paymentAPI, formatCurrency, formatDate } from '../services/api';
import { Plus, Filter, CreditCard, Eye, Edit, ChevronLeft, ChevronRight, Download } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { SavedFilters } from '../components/SavedFilters';
import { toast } from 'sonner';

const PaymentsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [payments, setPayments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ site_ids: [], payment_type: '', checked_status: '' });
  const [pagination, setPagination] = useState({ page: 1, limit: 20, total: 0, pages: 0 });

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadPayments(); }, [filters, pagination.page]);

  const loadPayments = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit, ...filters };
      if (filters.site_ids?.length) params.site_id = filters.site_ids.join(',');
      delete params.site_ids;
      Object.keys(params).forEach(key => { if (!params[key]) delete params[key]; });
      const response = await paymentAPI.getPayments(params);
      setPayments(response.data.payments || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch { toast.error('Failed to load payments'); }
    finally { setLoading(false); }
  };

  const typeLabels = { supplier_payment: 'Supplier', subcontractor_payment: 'Subcon', labour_payment: 'Labour', staff_salary: 'Salary', staff_advance: 'Advance', interest_payment: 'Interest', loan_repayment: 'Loan' };

  const handleCSV = () => {
    if (!payments.length) return;
    const rows = [['Payment No','Date','Type','Site','Party','Mode','Amount','Status']];
    payments.forEach(p => rows.push([p.payment_no, p.payment_date, p.payment_type, p.site_name, p.party_name, p.is_cash?'Cash':'Bank', p.amount, p.checked_status]));
    const csv = rows.map(r => r.map(v => `"${v || ''}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `payments_${new Date().toISOString().slice(0,10)}.csv`; a.click();
    toast.success('CSV exported');
  };

  const columns = [
    { key: 'payment_no', label: 'Payment No', priority: 1, render: r => <span className="font-medium text-slate-800 font-mono text-xs">{r.payment_no}</span> },
    { key: 'amount', label: 'Amount', priority: 1, align: 'right', render: r => <span className="font-semibold text-emerald-700">{formatCurrency(r.amount)}</span> },
    { key: 'payment_date', label: 'Date', priority: 2, render: r => <span className="text-slate-600 text-xs">{formatDate(r.payment_date)}</span> },
    { key: 'payment_type', label: 'Type', priority: 2, render: r => <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-slate-100 text-slate-700">{typeLabels[r.payment_type] || r.payment_type}</span> },
    { key: 'site_name', label: 'Site', priority: 3, render: r => <span className="text-slate-600 text-xs truncate max-w-[150px] block">{r.site_name || '-'}</span> },
    { key: 'party_name', label: 'Party', priority: 2, render: r => <span className="text-slate-700">{r.party_name || '-'}</span> },
    { key: 'mode', label: 'Mode', priority: 3, render: r => <span className="text-xs text-slate-500">{r.is_cash ? 'Cash' : (r.bank_name || 'Bank')}</span> },
    { key: 'checked_status', label: 'Check', priority: 3, render: r => <span className={r.checked_status === 'unchecked' ? 'text-amber-600 text-xs' : 'text-emerald-600 text-xs'}>{r.checked_status}</span> },
    { key: 'actions', label: '', priority: 1, render: r => (
      <div className="flex items-center gap-1">
        <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/payments/${r.id}`); }}><Eye className="w-4 h-4" /></Button>
        {hasPermission('payment_edit') && <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/payments/${r.id}/edit`); }}><Edit className="w-4 h-4" /></Button>}
      </div>
    )},
  ];

  return (
    <div className="space-y-4 sm:space-y-6 animate-slide-in" data-testid="payments-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-slate-800">Payments</h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">Manage all payment vouchers</p>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={handleCSV} disabled={!payments.length} data-testid="export-csv-btn"><Download className="w-4 h-4 mr-1" />CSV</Button>
          {hasPermission('payment_create') && <Button onClick={() => navigate('/payments/new')} className="btn-glossy-primary" data-testid="new-payment-btn"><Plus className="w-4 h-4 mr-1" />New Payment</Button>}
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 sm:gap-4 bg-white border border-slate-200 rounded-xl p-3 sm:p-4">
        <Select value={filters.site_id || "all"} onValueChange={v => setFilters(f => ({ ...f, site_id: v === "all" ? "" : v }))}>
          <SelectTrigger className="h-9"><SelectValue placeholder="All Sites" /></SelectTrigger>
          <SelectContent><SelectItem value="all">All Sites</SelectItem>{sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
        </Select>
        <Select value={filters.payment_type || "all"} onValueChange={v => setFilters(f => ({ ...f, payment_type: v === "all" ? "" : v }))}>
          <SelectTrigger className="h-9"><SelectValue placeholder="All Types" /></SelectTrigger>
          <SelectContent><SelectItem value="all">All Types</SelectItem><SelectItem value="supplier_payment">Supplier</SelectItem><SelectItem value="labour_payment">Labour</SelectItem><SelectItem value="staff_salary">Salary</SelectItem></SelectContent>
        </Select>
        <Select value={filters.checked_status || "all"} onValueChange={v => setFilters(f => ({ ...f, checked_status: v === "all" ? "" : v }))}>
          <SelectTrigger className="h-9"><SelectValue placeholder="Check Status" /></SelectTrigger>
          <SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="unchecked">Unchecked</SelectItem><SelectItem value="checked">Checked</SelectItem></SelectContent>
        </Select>
        <Button variant="outline" className="h-9" onClick={loadPayments}><Filter className="w-4 h-4 mr-1" />Apply</Button>
        <SavedFilters page="payments" currentFilters={filters} onApply={f => { setFilters(f); setPagination(p => ({...p, page: 1})); }} />
      </div>

      {loading ? <SkeletonTable rows={8} cols={6} /> : (
        <ResponsiveTable columns={columns} data={payments} testIdPrefix="payments" emptyMessage="No payments found"
          remarkKey="remarks"
          onRowClick={r => navigate(`/payments/${r.id}`)}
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

export default PaymentsPage;
