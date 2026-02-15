import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { billAPI, formatCurrency, formatDate } from '../services/api';
import { 
  Plus, Filter, Receipt, Eye, Edit, AlertCircle, ChevronLeft, ChevronRight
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

const BillsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [bills, setBills] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    site_id: '',
    bill_type: '',
    checked_status: ''
  });
  const [pagination, setPagination] = useState({
    page: 1,
    limit: 20,
    total: 0,
    pages: 0
  });

  useEffect(() => {
    loadBills();
  }, [filters, pagination.page]);

  const loadBills = async () => {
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
      
      const response = await billAPI.getBills(params);
      setBills(response.data.bills || []);
      setPagination(prev => ({
        ...prev,
        total: response.data.total,
        pages: response.data.pages
      }));
    } catch (error) {
      console.error('Failed to load bills:', error);
      toast.error('Failed to load bills');
    } finally {
      setLoading(false);
    }
  };

  const getBillTypeBadge = (type) => {
    const styles = {
      supplier_bill: 'bg-sky-100 text-sky-700',
      subcontractor_bill: 'bg-pink-100 text-pink-700',
      labour_bill: 'bg-emerald-100 text-emerald-700',
      staff_claim: 'bg-yellow-100 text-yellow-700',
      office_expense: 'bg-slate-100 text-slate-700'
    };
    const labels = {
      supplier_bill: 'Supplier',
      subcontractor_bill: 'Subcontractor',
      labour_bill: 'Labour',
      staff_claim: 'Staff Claim',
      office_expense: 'Office'
    };
    return { style: styles[type] || 'bg-slate-100 text-slate-700', label: labels[type] || type };
  };

  return (
    <div className="space-y-6 animate-slide-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Bills</h1>
          <p className="text-slate-500 mt-1">Manage supplier, subcontractor, and labour bills</p>
        </div>
        {hasPermission('bill_create') && (
          <Button 
            onClick={() => navigate('/bills/new')}
            className="btn-glossy-secondary"
            data-testid="new-bill-btn"
          >
            <Plus className="w-5 h-5 mr-2" />
            New Bill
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
            <SelectTrigger data-testid="filter-site">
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
            value={filters.bill_type || "all"} 
            onValueChange={(value) => setFilters({ ...filters, bill_type: value === "all" ? "" : value })}
          >
            <SelectTrigger data-testid="filter-type">
              <SelectValue placeholder="All Types" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Types</SelectItem>
              <SelectItem value="supplier_bill">Supplier Bill</SelectItem>
              <SelectItem value="subcontractor_bill">Subcontractor Bill</SelectItem>
              <SelectItem value="labour_bill">Labour Bill</SelectItem>
              <SelectItem value="staff_claim">Staff Claim</SelectItem>
              <SelectItem value="office_expense">Office Expense</SelectItem>
            </SelectContent>
          </Select>

          <Select 
            value={filters.checked_status || "all"} 
            onValueChange={(value) => setFilters({ ...filters, checked_status: value === "all" ? "" : value })}
          >
            <SelectTrigger data-testid="filter-checked">
              <SelectValue placeholder="Check Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All</SelectItem>
              <SelectItem value="unchecked">Unchecked</SelectItem>
              <SelectItem value="checked">Checked</SelectItem>
            </SelectContent>
          </Select>

          <Button variant="outline" onClick={loadBills}>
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
        ) : bills.length === 0 ? (
          <div className="text-center py-16">
            <Receipt className="w-16 h-16 mx-auto text-slate-300 mb-4" />
            <p className="text-slate-500">No bills found</p>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full table-glossy">
                <thead>
                  <tr>
                    <th>Bill No</th>
                    <th>Date</th>
                    <th>Type</th>
                    <th>Site</th>
                    <th>Party</th>
                    <th>Amount</th>
                    <th>Check</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {bills.map(bill => {
                    const typeInfo = getBillTypeBadge(bill.bill_type);
                    return (
                      <tr 
                        key={bill.id}
                        className={bill.checked_status === 'unchecked' ? 'unchecked-entry' : ''}
                        data-testid={`bill-row-${bill.id}`}
                      >
                        <td className="font-medium text-slate-800">{bill.bill_no}</td>
                        <td>{formatDate(bill.bill_date)}</td>
                        <td>
                          <span className={`px-2 py-1 rounded-full text-xs font-medium ${typeInfo.style}`}>
                            {typeInfo.label}
                          </span>
                        </td>
                        <td>{bill.site_name || '-'}</td>
                        <td>{bill.party_name || '-'}</td>
                        <td className="font-medium currency">{formatCurrency(bill.total_amount)}</td>
                        <td>
                          <span className={bill.checked_status === 'unchecked' ? 'unchecked-badge' : 'checked-badge'}>
                            {bill.checked_status}
                          </span>
                        </td>
                        <td>
                          <div className="flex items-center gap-2">
                            <Button 
                              size="sm" 
                              variant="ghost"
                              onClick={() => navigate(`/bills/${bill.id}`)}
                              data-testid={`view-bill-${bill.id}`}
                            >
                              <Eye className="w-4 h-4" />
                            </Button>
                            {hasPermission('bill_edit') && (
                              <Button 
                                size="sm" 
                                variant="ghost"
                                onClick={() => navigate(`/bills/${bill.id}/edit`)}
                                data-testid={`edit-bill-${bill.id}`}
                              >
                                <Edit className="w-4 h-4" />
                              </Button>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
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

export default BillsPage;
