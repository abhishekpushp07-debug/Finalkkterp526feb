import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { challanAPI, formatCurrency, formatDate } from '../services/api';
import { 
  Plus, Search, Filter, FileText, Eye, Edit, CheckCircle, 
  ArrowRightCircle, AlertCircle, ChevronLeft, ChevronRight
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { toast } from 'sonner';

const ChallansPage = () => {
  const navigate = useNavigate();
  const { selectedSite, sites } = useSite();
  const { hasPermission } = useAuth();
  const [challans, setChallans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    site_id: '',
    status: '',
    checked_status: '',
    search: ''
  });
  const [pagination, setPagination] = useState({
    page: 1,
    limit: 20,
    total: 0,
    pages: 0
  });

  useEffect(() => {
    loadChallans();
  }, [filters.site_id, filters.status, filters.checked_status, pagination.page]);

  const loadChallans = async () => {
    setLoading(true);
    try {
      const params = {
        page: pagination.page,
        limit: pagination.limit,
        ...filters
      };
      // Clean empty params
      Object.keys(params).forEach(key => {
        if (!params[key]) delete params[key];
      });
      
      const response = await challanAPI.getChallans(params);
      setChallans(response.data.challans || []);
      setPagination(prev => ({
        ...prev,
        total: response.data.total,
        pages: response.data.pages
      }));
    } catch (error) {
      console.error('Failed to load challans:', error);
      toast.error('Failed to load challans');
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const styles = {
      draft: 'bg-slate-100 text-slate-700',
      submitted: 'bg-yellow-100 text-yellow-700',
      office_edited: 'bg-blue-100 text-blue-700',
      approved: 'bg-emerald-100 text-emerald-700',
      converted: 'bg-sky-100 text-sky-700',
      rejected: 'bg-red-100 text-red-700'
    };
    return styles[status] || 'bg-slate-100 text-slate-700';
  };

  const handleConvertToBill = async (challanId) => {
    try {
      await challanAPI.convertToBill(challanId);
      toast.success('Challan converted to bill successfully!');
      loadChallans();
    } catch (error) {
      const message = error.response?.data?.detail || 'Failed to convert challan';
      toast.error(message);
    }
  };

  return (
    <div className="space-y-6 animate-slide-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Challans</h1>
          <p className="text-slate-500 mt-1">Manage material receiving challans</p>
        </div>
        {hasPermission('challan_create') && selectedSite && (
          <Button 
            onClick={() => navigate('/challans/new')}
            className="btn-glossy-accent"
            data-testid="new-challan-btn"
          >
            <Plus className="w-5 h-5 mr-2" />
            New Challan
          </Button>
        )}
      </div>

      {/* Site Warning */}
      {!selectedSite && hasPermission('challan_create') && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-4 flex items-center gap-3">
          <AlertCircle className="w-5 h-5 text-yellow-600" />
          <p className="text-sm text-yellow-800">
            Select a site from the sidebar to create a new challan
          </p>
        </div>
      )}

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
            value={filters.status || "all"} 
            onValueChange={(value) => setFilters({ ...filters, status: value === "all" ? "" : value })}
          >
            <SelectTrigger data-testid="filter-status">
              <SelectValue placeholder="All Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Status</SelectItem>
              <SelectItem value="submitted">Submitted</SelectItem>
              <SelectItem value="office_edited">Office Edited</SelectItem>
              <SelectItem value="approved">Approved</SelectItem>
              <SelectItem value="converted">Converted</SelectItem>
              <SelectItem value="rejected">Rejected</SelectItem>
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
              <SelectItem value="rejected">Rejected</SelectItem>
            </SelectContent>
          </Select>

          <Button 
            variant="outline" 
            onClick={loadChallans}
            data-testid="apply-filters-btn"
          >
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
        ) : challans.length === 0 ? (
          <div className="text-center py-16">
            <FileText className="w-16 h-16 mx-auto text-slate-300 mb-4" />
            <p className="text-slate-500">No challans found</p>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full table-glossy">
                <thead>
                  <tr>
                    <th>Challan No</th>
                    <th>Date</th>
                    <th>Site</th>
                    <th>Party</th>
                    <th>Amount</th>
                    <th>Status</th>
                    <th>Check</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {challans.map(challan => (
                    <tr 
                      key={challan.id}
                      className={challan.checked_status === 'unchecked' ? 'unchecked-entry' : ''}
                      data-testid={`challan-row-${challan.id}`}
                    >
                      <td className="font-medium text-slate-800">{challan.challan_no}</td>
                      <td>{formatDate(challan.challan_date)}</td>
                      <td>{challan.site_name || '-'}</td>
                      <td>{challan.party_name || '-'}</td>
                      <td className="font-medium currency">{formatCurrency(challan.total_amount)}</td>
                      <td>
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusBadge(challan.status)}`}>
                          {challan.status}
                        </span>
                      </td>
                      <td>
                        <span className={challan.checked_status === 'unchecked' ? 'unchecked-badge' : 'checked-badge'}>
                          {challan.checked_status}
                        </span>
                      </td>
                      <td>
                        <div className="flex items-center gap-2">
                          <Button 
                            size="sm" 
                            variant="ghost"
                            onClick={() => navigate(`/challans/${challan.id}`)}
                            data-testid={`view-challan-${challan.id}`}
                          >
                            <Eye className="w-4 h-4" />
                          </Button>
                          {hasPermission('challan_edit') && challan.status !== 'converted' && (
                            <Button 
                              size="sm" 
                              variant="ghost"
                              onClick={() => navigate(`/challans/${challan.id}/edit`)}
                              data-testid={`edit-challan-${challan.id}`}
                            >
                              <Edit className="w-4 h-4" />
                            </Button>
                          )}
                          {hasPermission('challan_convert') && challan.status === 'approved' && (
                            <Button 
                              size="sm" 
                              variant="ghost"
                              className="text-sky-600 hover:text-sky-700"
                              onClick={() => handleConvertToBill(challan.id)}
                              data-testid={`convert-challan-${challan.id}`}
                            >
                              <ArrowRightCircle className="w-4 h-4" />
                            </Button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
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

export default ChallansPage;
