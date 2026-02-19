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
import { FloatCard } from '../components/Theme.jsx';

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
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="bills-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">
        {/* Header */}
        <FloatCard bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" accent="#e11d48" shadow="225,29,72">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#e11d48,#be123c)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(225,29,72,0.3)' }}>
                <Receipt style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Bills</h1>
                <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>Supplier, subcontractor, and labour bills</p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button onClick={handleCSV} disabled={!bills.length} data-testid="export-csv-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 10, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.25)', opacity: bills.length ? 1 : 0.5 }}>
                <Download style={{ width: 13, height: 13 }} />CSV
              </button>
              {hasPermission('bill_create') && (
                <button onClick={() => navigate('/bills/new')} data-testid="new-bill-btn"
                  style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#e11d48,#be123c)', border: 'none', boxShadow: '0 4px 12px rgba(225,29,72,0.3)' }}>
                  <Plus style={{ width: 13, height: 13 }} />New Bill
                </button>
              )}
            </div>
          </div>
        </FloatCard>

        {/* Filters */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '14px 16px' }}>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 10, alignItems: 'end' }}>
              <MultiSelectDropdown
                options={sites.map(s => ({ value: s.id, label: s.name }))}
                selected={filters.site_ids}
                onChange={v => setFilters(f => ({ ...f, site_ids: v }))}
                placeholder="All Sites" allLabel="All Sites"
                data-testid="filter-site"
              />
              <Select value={filters.bill_type || "all"} onValueChange={v => setFilters(f => ({ ...f, bill_type: v === "all" ? "" : v }))}>
                <SelectTrigger className="h-9" data-testid="filter-type"><SelectValue placeholder="All Types" /></SelectTrigger>
                <SelectContent><SelectItem value="all">All Types</SelectItem><SelectItem value="supplier_bill">Supplier</SelectItem><SelectItem value="subcontractor_bill">Subcon</SelectItem><SelectItem value="labour_bill">Labour</SelectItem><SelectItem value="site_transfer_bill">Site Transfer</SelectItem></SelectContent>
              </Select>
              <Select value={filters.checked_status || "all"} onValueChange={v => setFilters(f => ({ ...f, checked_status: v === "all" ? "" : v }))}>
                <SelectTrigger className="h-9" data-testid="filter-checked"><SelectValue placeholder="Check Status" /></SelectTrigger>
                <SelectContent><SelectItem value="all">All</SelectItem><SelectItem value="unchecked">Unchecked</SelectItem><SelectItem value="checked">Checked</SelectItem></SelectContent>
              </Select>
              <button onClick={loadBills}
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 8, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.2)' }}>
                <Filter style={{ width: 13, height: 13 }} />Apply
              </button>
              <SavedFilters page="bills" currentFilters={filters} onApply={f => { setFilters(f); setPagination(p => ({...p, page: 1})); }} />
            </div>
          </div>
        </FloatCard>

        {/* Table */}
        {loading ? <SkeletonTable rows={8} cols={6} /> : (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#e11d48" shadow="225,29,72">
            <ResponsiveTable columns={columns} data={bills} testIdPrefix="bills" emptyMessage="No bills found"
              remarkKey="remarks"
              onRowClick={r => navigate(`/bills/${r.id}`)}
              footer={pagination.total > 0 && (
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '10px 14px', fontSize: 11, color: '#64748b' }}>
                  <span>Showing {(pagination.page-1)*pagination.limit+1}–{Math.min(pagination.page*pagination.limit, pagination.total)} of {pagination.total}</span>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <Button size="sm" variant="outline" disabled={pagination.page===1} onClick={() => setPagination(p => ({...p, page: p.page-1}))}><ChevronLeft className="w-4 h-4" /></Button>
                    <span style={{ fontWeight: 700 }}>Page {pagination.page}/{pagination.pages}</span>
                    <Button size="sm" variant="outline" disabled={pagination.page===pagination.pages} onClick={() => setPagination(p => ({...p, page: p.page+1}))}><ChevronRight className="w-4 h-4" /></Button>
                  </div>
                </div>
              )}
            />
          </FloatCard>
        )}
      </div>
    </div>
  );
};

export default BillsPage;
