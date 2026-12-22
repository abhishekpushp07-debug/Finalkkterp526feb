import React, { useState, useEffect, useDeferredValue } from 'react';
import { StableBlock } from '../components/StableBlock';
import { formatReportMoney } from '../services/reportMoney';
import { useNavigate } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { billAPI, formatDate } from '../services/api';
import { useBillTypes } from '../hooks/useMasterTypes';
import { Plus, Filter, Receipt, Edit, ChevronLeft, ChevronRight, Download, Calendar, X, Layers } from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ServerSelect } from '../components/ServerSelect';
import { ResponsiveTable, SkeletonTable } from '../components/ResponsiveTable';
import { AttachmentHeartBadge } from '../components/AttachmentHeartBadge';
import { SavedFilters } from '../components/SavedFilters';
import { toast } from 'sonner';
import { RejectedBadge, rejectedFromUrl } from '../components/RejectedBadge';
import { FloatCard } from '../components/Theme.jsx';
import PageSkeleton from '../components/PageSkeleton';
import { DirectBillSwitch } from '../components/bills/DirectBillSwitch';
import { SupplierInvoiceDialog } from '../components/bills/SupplierInvoiceDialog';
import { useDirectBill } from '../hooks/useDirectBill';
import { todayIST } from '../utils/istDate';
import { CheckHere } from '../components/checking/CheckHere';
import { useListState } from '../hooks/useListState';
import { useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';

const SITE_TRANSFER = { value: 'site_transfer_bill', label: 'Site Transfer' };   // between own sites, not a type of the master
const typeOptions = types => [...types.filter(t => t.is_active !== false && t.code !== SITE_TRANSFER.value).map(t => ({ value: t.code, label: t.label })), SITE_TRANSFER];
// The Party box follows the chosen bill types: only their parties (no type chosen = every party).
const partyParams = (types, picked) => { const kinds = [...new Set(picked.map(code => types.find(t => t.code === code)?.party_type).filter(Boolean))]; return kinds.length ? { limit: 80, party_type: kinds.join(',') } : { limit: 80 }; };

const today = () => todayIST();
const fyStart = () => {
  const n = new Date();
  const y = n.getMonth() >= 3 ? n.getFullYear() : n.getFullYear() - 1;
  return `${y}-04-01`;
};
const monthStart = () => { const n = new Date(); return `${n.getFullYear()}-${String(n.getMonth()+1).padStart(2,'0')}-01`; };

const DATE_PRESETS = [
  { label: 'This FY',    get: () => ({ from_date: fyStart(),    to_date: today() }) },
  { label: 'This Month', get: () => ({ from_date: monthStart(), to_date: today() }) },
  { label: 'All Time',   get: () => ({ from_date: '',           to_date: '' }) },
];

const BillsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const directBill = useDirectBill(hasPermission('bill_create'));
  const [bills, setBills] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filtersExpanded, setFiltersExpanded] = useState(false);
  const [filters, setFilters] = useListState('bills', () => ({
    site_ids: [],
    bill_types: [],
    checked_status: '',
    party_id: '',
    from_date: '',
    to_date: '',
    search: '',
    ...rejectedFromUrl(),
  }));
  const [searchText, setSearchText] = useState(filters.search || '');
  const [pagination, setPagination] = useListState('bills-page', () => ({ page: 1, limit: 100, total: 0, pages: 0 }));
  const [nextCursor, setNextCursor] = useState(null); // cursor for O(1) next-page
  const [initialLoad, setInitialLoad] = useState(true); // For page-level skeleton
  const [invoiceOpen, setInvoiceOpen] = useState(false);

  // FIX CM-C002: Dynamic bill type labels from API - MUST be called before any early return
  const { getLabel: getBillLabel, getStyle: getBillStyle, billTypes } = useBillTypes();

  // eslint-disable-next-line react-hooks/exhaustive-deps
  // Bills already open newest first (server pages); Recent First off = the same pages from the oldest.
  const [newest, toggleNewest] = useRecentFirst('bills', true);
  useEffect(() => { loadBills(); }, [filters, pagination.page, newest]);
  const turnOrder = () => { setNextCursor(null); setPagination(p => ({ ...p, page: 1 })); toggleNewest(); };

  const loadBills = async (useCursor = false) => {
    setLoading(true);
    try {
      const params = { limit: pagination.limit };
      // Cursor pagination: O(1) for deep pages (Next button)
      if (useCursor && nextCursor?.cursor_date && nextCursor?.cursor_id) {
        params.cursor_date = nextCursor.cursor_date;
        params.cursor_id   = nextCursor.cursor_id;
      } else {
        params.page = pagination.page;
      }
      if (filters.site_ids.length)  params.site_id  = filters.site_ids.join(',');
      if (filters.bill_types.length) params.bill_type = filters.bill_types.join(',');   // several types at once
      if (filters.checked_status)   params.checked_status = filters.checked_status;
      if (filters.party_id)         params.party_id = filters.party_id;
      if (filters.from_date)        params.from_date = filters.from_date;
      if (filters.to_date)          params.to_date   = filters.to_date;
      if ((filters.search || '').trim()) params.search = filters.search.trim();
      if (!newest) params.oldest_first = true;
      Object.keys(params).forEach(key => { if (!params[key]) delete params[key]; });
      const response = await billAPI.getBills(params);
      setBills(response.data.bills || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
      setNextCursor(response.data.next_cursor || null);
    } catch { toast.error('Failed to load bills'); }
    finally { setLoading(false); setInitialLoad(false); }
  };

  // The list follows filter taps a moment later, so chips and boxes answer at once.
  const listLoading = useDeferredValue(loading);
  const listRows = useDeferredValue(bills);

  // ── INSTANT UI: Show skeleton immediately (0.2s), data loads in background ──
  if (initialLoad) return <PageSkeleton type="list" title="Bills" />;

  const showRejected = (from, to) => {
    setFilters(f => ({ ...f, checked_status: 'rejected', from_date: from, to_date: to }));
    setPagination(p => ({ ...p, page: 1 }));
  };

  const resetFilters = () => {
    setFilters({ site_ids: [], bill_types: [], checked_status: '', party_id: '', from_date: '', to_date: '', search: '' });
    setSearchText('');
    setNextCursor(null);
    setPagination(p => ({ ...p, page: 1 }));
  };

  const activeFilterCount = [
    filters.site_ids.length > 0,
    filters.bill_types.length > 0,
    !!filters.checked_status,
    !!filters.party_id,
    !!(filters.from_date || filters.to_date),
    !!(filters.search || '').trim(),
  ].filter(Boolean).length;
  const applySearch = () => { if (searchText.trim() !== (filters.search || '')) { setNextCursor(null); setFilters(f => ({ ...f, search: searchText.trim() })); setPagination(p => ({ ...p, page: 1 })); } };

  // FIX CM-C002: Type label/style helpers (hook already called above, before early return)
  const typeLabels = { supplier_bill: 'Supplier', subcontractor_bill: 'Subcontractor', labour_bill: 'Labour', staff_claim: 'Staff Claim', office_expense: 'Office', site_transfer_bill: 'Site Transfer' };
  const typeStyles = { supplier_bill: 'bg-sky-100 text-sky-700', subcontractor_bill: 'bg-pink-100 text-pink-700', labour_bill: 'bg-emerald-100 text-emerald-700', staff_claim: 'bg-yellow-100 text-yellow-700', office_expense: 'bg-slate-100 text-slate-700', site_transfer_bill: 'bg-orange-100 text-orange-700' };

  const handleCSV = () => {
    if (!bills.length) return;
    const rows = [['Bill No','Company Challan No','System Challan No','Vehicle No','Date','Type','Site','Party','Amount','Status']];
    (newest ? bills : [...bills].reverse()).forEach(b => rows.push([b.bill_no, b.company_challan_nos, b.system_challan_nos, b.vehicle_nos, b.bill_date, b.bill_type, b.site_name, b.party_name, b.grand_total ?? b.total_amount ?? 0, b.checked_status]));
    const csv = rows.map(r => r.map(v => `"${v || ''}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `bills_${todayIST()}.csv`; a.click();
    toast.success('CSV exported');
  };

  const columns = [
    { key: 'bill_no', label: 'Bill No', priority: 1, render: r => <span className="font-medium text-slate-800 font-mono text-xs">{r.bill_no}{r.invoice_group_id && <span data-testid={`bill-invoice-chip-${r.id}`} title="Ek supplier invoice ke kai challan" className="ml-1.5 inline-block rounded-full bg-sky-100 px-1.5 py-0.5 font-sans text-[10px] font-bold text-sky-800">Inv {r.supplier_invoice_no} · {r.invoice_group_index}/{r.invoice_group_size}</span>}</span> },
    { key: 'total_amount', label: 'Amount', priority: 1, align: 'right', render: r => <span data-testid={`bill-amount-${r.id}`} className="font-semibold text-slate-900">{formatReportMoney(r.grand_total ?? r.total_amount ?? 0)}</span> },
    { key: 'bill_date', label: 'Date', priority: 2, render: r => <span className="text-slate-600 text-xs">{formatDate(r.bill_date)}</span> },
    { key: 'bill_type', label: 'Type', priority: 2, render: r => <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${typeStyles[r.bill_type] || 'bg-slate-100 text-slate-700'}`}>{typeLabels[r.bill_type] || r.bill_type}</span> },
    { key: 'site_name', label: 'Site', priority: 3, render: r => <span className="text-slate-600 text-xs truncate max-w-[150px] block">{r.site_name || '-'}</span> },
    { key: 'party_name', label: 'Party', priority: 2, render: r => <span className="text-slate-700">{r.party_name || '-'}</span> },
    { key: 'challans', label: 'Challan No · Vehicle', priority: 2, render: r => (r.challan_refs || []).length === 0 ? <span className="text-slate-300">—</span> : (
      <div data-testid={`bill-challans-${r.id}`} className="min-w-[6.5rem] max-w-[14rem] text-xs leading-snug">
        <p className="font-semibold text-slate-800 break-words" title="Company Challan No">{r.company_challan_nos || '—'}</p>
        {r.system_challan_nos && <p className="whitespace-nowrap font-mono text-slate-500" title="System Challan No">{r.system_challan_nos}</p>}
        {r.vehicle_nos && <p className="text-slate-500 break-words" title="Vehicle No">{r.vehicle_nos}</p>}
      </div>
    ) },
    { key: 'checked_status', label: 'Check', priority: 1, render: r => <CheckHere module="bills" entry={r} rows={bills} more={pagination.page < pagination.pages && (() => { setPagination(p => ({...p, page: p.page+1})); if (nextCursor?.cursor_date) loadBills(true); })} testId={`bill-check-${r.id}`} onDone={() => loadBills()} /> },
    { key: 'actions', label: '', priority: 1, render: r => (
      <div className="flex items-center gap-1">
        <AttachmentHeartBadge entityType="bill" entityId={r.id} count={(r.attachments || []).length} />
        <Button size="sm" variant="ghost" onClick={(e) => { e.stopPropagation(); navigate(`/bills/${r.id}`); }} data-testid={`view-bill-${r.id}`}><Receipt className="w-4 h-4" /></Button>
        {hasPermission('bill_edit') && <Button size="sm" variant="ghost" onClick={(e) => { e.stopPropagation(); navigate(`/bills/${r.id}/edit`); }} data-testid={`edit-bill-${r.id}`}><Edit className="w-4 h-4" /></Button>}
      </div>
    )},
  ];

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="bills-page">
      <SupplierInvoiceDialog open={invoiceOpen} onClose={() => setInvoiceOpen(false)} onDone={loadBills} />
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        {/* ── Header ── */}
        <FloatCard bg="linear-gradient(145deg,#fff1f2,#ffe4e6)" accent="#e11d48" shadow="225,29,72">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#e11d48,#be123c)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(225,29,72,0.3)' }}>
                <Receipt style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Bills</h1>
                <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>
                  {pagination.total > 0 ? `${pagination.total} bills` : 'Supplier, subcontractor, and labour bills'}
                  <RejectedBadge module="bills" onShow={showRejected} />
                  {activeFilterCount > 0 && <span style={{ color: '#e11d48', fontWeight: 700 }}> · {activeFilterCount} filter{activeFilterCount > 1 ? 's' : ''} active</span>}
                </p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button onClick={handleCSV} disabled={!bills.length} data-testid="export-csv-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 10, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.25)', opacity: bills.length ? 1 : 0.5 }}>
                <Download style={{ width: 13, height: 13 }} />CSV
              </button>
              {hasPermission('bill_create') && <DirectBillSwitch state={directBill} />}
              {hasPermission('challan_convert') && (
                <button onClick={() => setInvoiceOpen(true)} data-testid="supplier-invoice-btn"
                  style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#0369a1', borderRadius: 10, cursor: 'pointer', background: 'rgba(3,105,161,0.08)', border: '1px solid rgba(3,105,161,0.25)' }}>
                  <Layers style={{ width: 13, height: 13 }} />Kai challan, ek invoice
                </button>
              )}
              {hasPermission('bill_create') && directBill?.direct_bill && (
                <button onClick={() => navigate('/bills/new')} data-testid="new-bill-btn"
                  style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#e11d48,#be123c)', border: 'none', boxShadow: '0 4px 12px rgba(225,29,72,0.3)' }}>
                  <Plus style={{ width: 13, height: 13 }} />New Bill
                </button>
              )}
            </div>
          </div>
        </FloatCard>

        {/* ── Filters ── */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139"
          style={{ overflow: 'visible' }}>
          <div style={{ padding: '14px 16px' }}>
            {/* Row 1: Site + Bill Type + Party + Apply */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 10, alignItems: 'end' }}>
              <input type="search" value={searchText} placeholder="Bill / Challan / Vehicle No" aria-label="Bill No, Company Challan No ya Vehicle No se dhoondho" data-testid="filter-search"
                onChange={e => setSearchText(e.target.value)} onBlur={applySearch} onKeyDown={e => { if (e.key === 'Enter') applySearch(); }}
                style={{ height: 36, padding: '0 10px', fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 8, background: '#fff', color: '#334155', outline: 'none', minWidth: 0, width: '100%' }} />
              {/* Site multi-select */}
              <MultiSelectDropdown
                options={sites.map(s => ({ value: s.id, label: siteLabel(s) }))}
                selected={filters.site_ids}
                onChange={v => setFilters(f => ({ ...f, site_ids: v }))}
                placeholder="All Sites" allLabel="All Sites"
                data-testid="filter-site"
              />

              {/* Bill Type multi-select */}
              <MultiSelectDropdown
                options={typeOptions(billTypes)}
                selected={filters.bill_types}
                onChange={v => setFilters(f => ({ ...f, bill_types: v, party_id: '' }))}
                placeholder="All Types" allLabel="All Types"
                data-testid="filter-bill-type"
              />

              {/* Party search (single, typeahead) */}
              <div className="relative">
                <ServerSelect
                  endpoint="/api/masters/smart/parties"
                  params={partyParams(billTypes, filters.bill_types)}
                  responseKey="parties"
                  value={filters.party_id}
                  onValueChange={v => setFilters(f => ({ ...f, party_id: v }))}
                  placeholder="All Parties"
                  testId="filter-party"
                />
                {filters.party_id && (
                  <button onClick={() => setFilters(f => ({ ...f, party_id: '' }))}
                    className="absolute right-8 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                    data-testid="filter-party-clear"
                    title="Clear party filter">
                    <X style={{ width: 12, height: 12 }} />
                  </button>
                )}
              </div>

              {/* Checked Status */}
              <select
                value={filters.checked_status || 'all'}
                onChange={e => setFilters(f => ({ ...f, checked_status: e.target.value === 'all' ? '' : e.target.value }))}
                data-testid="filter-checked"
                style={{ height: 36, paddingLeft: 10, paddingRight: 10, fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 8, background: '#fff', color: '#334155', outline: 'none', cursor: 'pointer' }}
              >
                <option value="all">All Status</option>
                <option value="unchecked">Unchecked</option>
                <option value="checked">Checked</option>
                <option value="flagged">2nd Opinion</option>
                <option value="rejected">Rejected</option>
              </select>

              {/* Advanced toggle */}
              <button
                onClick={() => setFiltersExpanded(e => !e)}
                data-testid="toggle-advanced-filters"
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 8, cursor: 'pointer', background: filtersExpanded ? 'rgba(124,58,237,0.08)' : 'transparent', border: '1px solid rgba(124,58,237,0.2)' }}>
                <Calendar style={{ width: 12, height: 12 }} />Date {filtersExpanded ? '▲' : '▼'}
              </button>

              <button onClick={() => { loadBills(); setPagination(p => ({ ...p, page: 1 })); }}
                data-testid="apply-filters-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 8, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.2)' }}>
                <Filter style={{ width: 13, height: 13 }} />Apply
              </button>
            </div>

            {/* Row 2: Advanced date filters */}
            {filtersExpanded && (
              <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid #f1f5f9', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10 }}>
                {/* Date presets */}
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  {DATE_PRESETS.map(p => {
                    const preset = p.get();
                    const active = filters.from_date === preset.from_date && filters.to_date === preset.to_date;
                    return (
                      <button key={p.label} onClick={() => setFilters(f => ({ ...f, ...preset }))}
                        data-testid={`date-preset-${p.label.replace(' ', '-').toLowerCase()}`}
                        style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: active ? '#7c3aed' : '#f1f5f9', color: active ? '#fff' : '#64748b', border: 'none' }}>
                        {p.label}
                      </button>
                    );
                  })}
                </div>
                {/* Custom date inputs */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                  <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700 }}>From</label>
                  <input type="date" value={filters.from_date} onChange={e => setFilters(f => ({ ...f, from_date: e.target.value }))}
                    data-testid="filter-from-date"
                    style={{ height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
                  <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700 }}>To</label>
                  <input type="date" value={filters.to_date} onChange={e => setFilters(f => ({ ...f, to_date: e.target.value }))}
                    data-testid="filter-to-date"
                    style={{ height: 32, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
                </div>
                {/* Reset */}
                {activeFilterCount > 0 && (
                  <button onClick={resetFilters} data-testid="reset-filters-btn"
                    style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: 'rgba(225,29,72,0.08)', color: '#e11d48', border: 'none' }}>
                    Reset All
                  </button>
                )}
              </div>
            )}
          </div>
        </FloatCard>

        <SavedFilters page="bills" currentFilters={filters} onApply={f => { setFilters(f); setSearchText(f.search || ''); setPagination(p => ({...p, page: 1})); }} />

        <div className="flex justify-end"><RecentFirstButton on={newest} onToggle={turnOrder} testId="bills-recent-first" /></div>

        {/* ── Table ── */}
        <StableBlock deps={[listLoading, listRows, pagination.page, pagination.pages, pagination.total, pagination.limit, nextCursor, getBillLabel, getBillStyle]}>
        {listLoading ? <SkeletonTable rows={8} cols={6} /> : (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#e11d48" shadow="225,29,72">
            <ResponsiveTable columns={columns} data={listRows} testIdPrefix="bills" emptyMessage="No bills found"
              remarkKey="remarks"
              onRowClick={r => navigate(`/bills/${r.id}`)}
              footer={pagination.total > 0 && (
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '10px 14px', fontSize: 11, color: '#64748b' }}>
                  <span>Showing {(pagination.page-1)*pagination.limit+1}–{Math.min(pagination.page*pagination.limit, pagination.total)} of {pagination.total}</span>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <Button size="sm" variant="outline" disabled={pagination.page===1} onClick={() => { setNextCursor(null); setPagination(p => ({...p, page: p.page-1})); }}><ChevronLeft className="w-4 h-4" /></Button>
                    <span style={{ fontWeight: 700 }}>Page {pagination.page}/{pagination.pages}</span>
                    <Button size="sm" variant="outline" disabled={pagination.page===pagination.pages} onClick={() => { if (nextCursor?.cursor_date) { setPagination(p => ({...p, page: p.page+1})); loadBills(true); } else { setPagination(p => ({...p, page: p.page+1})); } }}><ChevronRight className="w-4 h-4" /></Button>
                  </div>
                </div>
              )}
            />
          </FloatCard>
        )}
        </StableBlock>
      </div>
    </div>
  );
};

export default BillsPage;
