import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { paymentAPI, formatCurrency, formatDate } from '../services/api';
import { 
  Plus, Filter, CreditCard, Eye, Edit, ChevronLeft, ChevronRight
} from 'lucide-react';
import { Button } from '../components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { toast } from 'sonner';

const PaymentsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [payments, setPayments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    site_id: '',
    payment_type: '',
    checked_status: ''
  });
  const [pagination, setPagination] = useState({
    page: 1,
    limit: 20,
    total: 0,
    pages: 0
  });

  useEffect(() => {
    loadPayments();
  }, [filters, pagination.page]);

  const loadPayments = async () => {
    setLoading(true);
    try {
      const params = {
        page: pagination.page,
        limit: pagination.limit,
        ...filters
      };
      Object.keys(params).forEach(key => {
        if (!params[key]) delete params[key];
      });
      
      const response = await paymentAPI.getPayments(params);
      setPayments(response.data.payments || []);
      setPagination(prev => ({
        ...prev,
        total: response.data.total,
        pages: response.data.pages
      }));
    } catch (error) {
      console.error('Failed to load payments:', error);
      toast.error('Failed to load payments');
    } finally {
      setLoading(false);
    }
  };

  const getPaymentTypeBadge = (type) => {
    const labels = {
      supplier_payment: 'Supplier',
      subcontractor_payment: 'Subcontractor',
      labour_payment: 'Labour',
      staff_salary: 'Salary',
      staff_advance: 'Advance',
      staff_reimbursement: 'Reimbursement',
      interest_payment: 'Interest',
      loan_repayment: 'Loan'
    };
    return labels[type] || type;
  };

  return (
    <div className="space-y-6 animate-slide-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Payments</h1>
          <p className="text-slate-500 mt-1">Manage all payment vouchers</p>
        </div>
        {hasPermission('payment_create') && (
          <Button 
            onClick={() => navigate('/payments/new')}
            className="btn-glossy-primary"
            data-testid="new-payment-btn"
          >
            <Plus className="w-5 h-5 mr-2" />
            New Payment
          </Button>
        )}
      </div>

      {/* Filters */}
      <div className="glass-card p-4">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <Select 
            value={filters.site_id || "all"} 
            onValueChange={(value) => setFilters({ ...filters, site_id: value === "all" ? "" : value })}
          >
            <SelectTrigger>
              <SelectValue placeholder="All Sites" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Sites</SelectItem>
              {sites.map(site => (
                <SelectItem key={site.id} value={site.id}>{site.name}</SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Select 
            value={filters.payment_type || "all"} 
            onValueChange={(value) => setFilters({ ...filters, payment_type: value === "all" ? "" : value })}
          >
            <SelectTrigger>
              <SelectValue placeholder="All Types" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Types</SelectItem>
              <SelectItem value="supplier_payment">Supplier</SelectItem>
              <SelectItem value="subcontractor_payment">Subcontractor</SelectItem>
              <SelectItem value="labour_payment">Labour</SelectItem>
              <SelectItem value="staff_salary">Staff Salary</SelectItem>
              <SelectItem value="staff_advance">Staff Advance</SelectItem>
            </SelectContent>
          </Select>

          <Select 
            value={filters.checked_status || "all"} 
            onValueChange={(value) => setFilters({ ...filters, checked_status: value === "all" ? "" : value })}
          >
            <SelectTrigger>
              <SelectValue placeholder="Check Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All</SelectItem>
              <SelectItem value="unchecked">Unchecked</SelectItem>
              <SelectItem value="checked">Checked</SelectItem>
            </SelectContent>
          </Select>

          <Button variant="outline" onClick={loadPayments}>
            <Filter className="w-4 h-4 mr-2" />
            Apply
          </Button>
        </div>
      </div>

      {/* Table */}
      <div className="glass-card overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center h-64">
            <div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" />
          </div>
        ) : payments.length === 0 ? (
          <div className="text-center py-16">
            <CreditCard className="w-16 h-16 mx-auto text-slate-300 mb-4" />
            <p className="text-slate-500">No payments found</p>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full table-glossy">
                <thead>
                  <tr>
                    <th>Payment No</th>
                    <th>Date</th>
                    <th>Type</th>
                    <th>Site</th>
                    <th>Party</th>
                    <th>Mode</th>
                    <th>Amount</th>
                    <th>Check</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {payments.map(payment => (
                    <tr 
                      key={payment.id}
                      className={payment.checked_status === 'unchecked' ? 'unchecked-entry' : ''}
                      data-testid={`payment-row-${payment.id}`}
                    >
                      <td className="font-medium text-slate-800">{payment.payment_no}</td>
                      <td>{formatDate(payment.payment_date)}</td>
                      <td>
                        <span className="px-2 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-700">
                          {getPaymentTypeBadge(payment.payment_type)}
                        </span>
                      </td>
                      <td>{payment.site_name || '-'}</td>
                      <td>{payment.party_name || '-'}</td>
                      <td>{payment.is_cash ? 'Cash' : (payment.bank_name || 'Bank')}</td>
                      <td className="font-medium currency text-emerald-600">{formatCurrency(payment.amount)}</td>
                      <td>
                        <span className={payment.checked_status === 'unchecked' ? 'unchecked-badge' : 'checked-badge'}>
                          {payment.checked_status}
                        </span>
                      </td>
                      <td>
                        <div className="flex items-center gap-2">
                          <Button 
                            size="sm" 
                            variant="ghost"
                            onClick={() => navigate(`/payments/${payment.id}`)}
                          >
                            <Eye className="w-4 h-4" />
                          </Button>
                          {hasPermission('payment_edit') && (
                            <Button size="sm" variant="ghost" onClick={() => navigate(`/payments/${payment.id}/edit`)}>
                              <Edit className="w-4 h-4" />
                            </Button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {pagination.pages > 1 && (
              <div className="flex items-center justify-between px-4 py-3 border-t border-slate-100">
                <p className="text-sm text-slate-500">
                  Showing {(pagination.page - 1) * pagination.limit + 1} to {Math.min(pagination.page * pagination.limit, pagination.total)} of {pagination.total}
                </p>
                <div className="flex items-center gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={pagination.page === 1}
                    onClick={() => setPagination(p => ({ ...p, page: p.page - 1 }))}
                  >
                    <ChevronLeft className="w-4 h-4" />
                  </Button>
                  <span className="text-sm text-slate-600">
                    Page {pagination.page} of {pagination.pages}
                  </span>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={pagination.page === pagination.pages}
                    onClick={() => setPagination(p => ({ ...p, page: p.page + 1 }))}
                  >
                    <ChevronRight className="w-4 h-4" />
                  </Button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default PaymentsPage;
