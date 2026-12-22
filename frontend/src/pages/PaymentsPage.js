import React, { useState, useEffect, useDeferredValue } from 'react';
import { StableBlock } from '../components/StableBlock';
import { formatReportMoney } from '../services/reportMoney';
import { useNavigate } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { paymentAPI, formatDate } from '../services/api';
import { usePaymentTypes } from '../hooks/useMasterTypes';
import { Plus, Filter, CreditCard, Edit, ChevronLeft, ChevronRight, Download, Calendar, X } from 'lucide-react';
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
import { todayIST } from '../utils/istDate';
import { KIND_LABEL, TdsChip, kindOf, rupees } from '../components/payments/TdsChip';
import { PaymentPurposeFilter, purposeText } from '../components/payments/PaymentPurposePick';
import { PaymentKindFilter } from '../components/payments/PaymentKindFilter';
import { DepositDateButton, DepositRefundButton, canRefund } from '../components/payments/DepositRefundDialog';
import { CheckHere } from '../components/checking/CheckHere';
import { ListSearchBox } from '../components/filters/ListSearchBox';
import { useListState } from '../hooks/useListState';
import { useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';

const WALLET_SPEND = { value: 'wallet_spend', label: 'Wallet Spend' };   // made by a wallet spend, not a type of the master
const typeOptions = types => [...types.filter(t => t.is_active !== false).map(t => ({ value: t.code, label: t.label })), WALLET_SPEND];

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

const PaymentsPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const { hasPermission } = useAuth();
  const [payments, setPayments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filtersExpanded, setFiltersExpanded] = useState(false);
  const [filters, setFilters] = useListState('payments', () => ({
    site_ids: [],
    payment_types: [],
    checked_status: '',
    party_id: '',
    from_date: '',
    to_date: '',
    kind: '',
    purpose: '', search: '',
    ...rejectedFromUrl(),
  }));
  const [pagination, setPagination] = useListState('payments-page', () => ({ page: 1, limit: 100, total: 0, pages: 0 }));
  const [initialLoad, setInitialLoad] = useState(true);

  // FIX CM-C002: Dynamic payment type labels from API - MUST be called before any early return
  const { getLabel: getPayLabel, paymentTypes } = usePaymentTypes();

  // eslint-disable-next-line react-hooks/exhaustive-deps
  // Payments already open newest first (server pages); Recent First off = the same pages from the oldest.
  const [newest, toggleNewest] = useRecentFirst('payments', true);
  useEffect(() => { loadPayments(); }, [filters, pagination.page, newest]);
  const turnOrder = () => { setPagination(p => ({ ...p, page: 1 })); toggleNewest(); };

  const loadPayments = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit };
      if (filters.site_ids?.length)       params.site_id      = filters.site_ids.join(',');
      if (filters.payment_types.length)   params.payment_type = filters.payment_types.join(',');   // several types at once
      if (filters.checked_status)         params.checked_status = filters.checked_status;
      if (filters.party_id)               params.party_id     = filters.party_id;
      if (filters.from_date)              params.from_date    = filters.from_date;
      if (filters.to_date)                params.to_date      = filters.to_date;
      if (filters.kind)                   params.payment_kind = filters.kind;
      if (filters.purpose)                params.payment_purpose = filters.purpose;
      if (filters.search)                 params.search       = filters.search;
      if (!newest)                        params.oldest_first = true;
      Object.keys(params).forEach(key => { if (!params[key]) delete params[key]; });
      const response = await paymentAPI.getPayments(params);
      setPayments(response.data.payments || []);
      setPagination(prev => ({ ...prev, total: response.data.total, pages: response.data.pages }));
    } catch { toast.error('Failed to load payments'); }
    finally { setLoading(false); setInitialLoad(false); }
  };

  // The list follows filter taps a moment later, so chips and boxes answer at once.
  const listLoading = useDeferredValue(loading);
  const listRows = useDeferredValue(payments);

  // ── INSTANT UI: Show skeleton immediately ──
  if (initialLoad) return <PageSkeleton type="list" title="Payments" />;

  const showRejected = (from, to) => {
    setFilters(f => ({ ...f, checked_status: 'rejected', from_date: from, to_date: to }));
    setPagination(p => ({ ...p, page: 1 }));
  };

  const resetFilters = () => {
    setFilters({ site_ids: [], payment_types: [], checked_status: '', party_id: '', from_date: '', to_date: '', kind: '', purpose: '', search: '' });
    setPagination(p => ({ ...p, page: 1 }));
  };

  const activeFilterCount = [
    filters.site_ids.length > 0,
    filters.payment_types.length > 0,
    !!filters.checked_status,
    !!filters.party_id,
    !!(filters.from_date || filters.to_date),
    !!filters.kind,
    !!filters.purpose, !!filters.search,
  ].filter(Boolean).length;

  // FIX CM-C002: Type label helper (hook already called above, before early return)
  const typeLabels = { supplier_payment: 'Supplier', subcontractor_payment: 'Subcon', labour_payment: 'Labour', staff_salary: 'Salary', staff_advance: 'Advance', interest_payment: 'Interest', loan_repayment: 'Loan' };

  const handleCSV = () => {
    if (!payments.length) return;
    const rows = [['Payment No','Date','Type','Kind','Site','Party','Mode','Amount','Individual TDS','Individual TDS challan','Status']];
    (newest ? payments : [...payments].reverse()).forEach(p => rows.push([p.payment_no, p.payment_date, p.payment_type, KIND_LABEL[kindOf(p)], p.site_name, p.party_name, p.is_cash?'Cash':'Bank', p.amount, p.tds_amount || '', p.tds_challan_no || '', p.checked_status]));
    const csv = rows.map(r => r.map(v => `"${v || ''}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `payments_${todayIST()}.csv`; a.click();
    toast.success('CSV exported');
  };

  const columns = [
    { key: 'payment_no', label: 'Payment No', priority: 1, render: r => <div className="flex flex-col gap-0.5"><span className="font-medium text-slate-800 font-mono text-xs">{r.payment_no}</span>{r.status === 'reversed' && <span className="text-[9px] font-bold text-red-600" data-testid={`payment-cancelled-chip-${r.id}`}>Cancelled</span>}</div> },
    { key: 'amount', label: 'Amount', priority: 1, align: 'right', render: r => <div className="flex flex-col items-end"><span className="font-semibold text-emerald-700">{formatReportMoney(r.amount)}</span>
      {kindOf(r) === 'payment_tds' && <span className="whitespace-nowrap text-[11px] font-semibold text-cyan-800" data-testid={`payment-tds-line-${r.id}`}>Individual TDS {rupees(r.tds_amount)}</span>}</div> },
    { key: 'payment_date', label: 'Date', priority: 2, render: r => <span className="text-slate-600 text-xs">{formatDate(r.payment_date)}</span> },
    { key: 'payment_type', label: 'Type', priority: 2, render: r => (
      <div className="flex flex-col gap-0.5">
        <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-slate-100 text-slate-700">{typeLabels[r.payment_type] || getPayLabel(r.payment_type)}</span>
        {kindOf(r) !== 'payment' && <TdsChip kind={kindOf(r)} testId={`payment-kind-chip-${r.id}`} />}
        {purposeText(r) && <span className="w-fit rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-800" data-testid={`payment-purpose-chip-${r.id}`}>{purposeText(r)}</span>}
        {r.source_module === 'loan' && <span className="text-[9px] font-bold text-blue-600">Loan Linked</span>}
        {r.source_module === 'salary' && <span className="text-[9px] font-bold text-amber-600">Salary Linked</span>}
      </div>
    ) },
    { key: 'site_name', label: 'Site', priority: 3, render: r => <span className="text-slate-600 text-xs truncate max-w-[150px] block">{r.site_name || '-'}</span> },
    { key: 'party_name', label: 'Party', priority: 2, render: r => <span className="text-slate-700">{r.party_name || '-'}</span> },
    { key: 'mode', label: 'Mode', priority: 3, render: r => <span className="text-xs text-slate-500">{r.is_cash ? 'Cash' : (r.bank_name || 'Bank')}</span> },
    { key: 'checked_status', label: 'Check', priority: 1, render: r => <CheckHere module="payments" entry={r} rows={payments} more={pagination.page < pagination.pages && (() => setPagination(p => ({...p, page: p.page+1})))} testId={`payment-check-${r.id}`} onDone={loadPayments} /> },
    { key: 'actions', label: '', priority: 1, render: r => (
      <div className="flex items-center gap-1">
        <AttachmentHeartBadge entityType="payment" entityId={r.id} count={(r.attachments || []).length} />
        <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/payments/${r.id}`); }}><CreditCard className="w-4 h-4" /></Button>
        {hasPermission('payment_edit') && r.source_module !== 'deposit_refund' && <Button size="sm" variant="ghost" onClick={e => { e.stopPropagation(); navigate(`/payments/${r.id}/edit`); }}><Edit className="w-4 h-4" /></Button>}
        {hasPermission('payment_create') && canRefund(r) && <DepositRefundButton payment={r} onDone={loadPayments} />}
        {!hasPermission('payment_create') && hasPermission('payment_edit') && canRefund(r) && <DepositDateButton payment={r} onDone={loadPayments} />}
      </div>
    )},
  ];

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="payments-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        {/* ── Header ── */}
        <FloatCard bg="linear-gradient(145deg,#f0fdf4,#dcfce7)" accent="#059669" shadow="5,150,105">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#059669,#16a34a)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(5,150,105,0.3)' }}>
                <CreditCard style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Payments</h1>
                <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>
                  {pagination.total > 0 ? `${pagination.total} payments` : 'Manage all payment vouchers'}
                  <RejectedBadge module="payments" onShow={showRejected} />
                  {activeFilterCount > 0 && <span style={{ color: '#059669', fontWeight: 700 }}> · {activeFilterCount} filter{activeFilterCount > 1 ? 's' : ''} active</span>}
                </p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button onClick={handleCSV} disabled={!payments.length} data-testid="export-csv-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 10, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.25)', opacity: payments.length ? 1 : 0.5 }}>
                <Download style={{ width: 13, height: 13 }} />CSV
              </button>
              {hasPermission('payment_create') && (
                <button onClick={() => navigate('/payments/new')} data-testid="new-payment-btn"
                  style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#059669,#16a34a)', border: 'none', boxShadow: '0 4px 12px rgba(5,150,105,0.3)' }}>
                  <Plus style={{ width: 13, height: 13 }} />New Payment
                </button>
              )}
            </div>
          </div>
        </FloatCard>

        {/* ── Filters ── */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139"
          style={{ overflow: 'visible' }}>
          <div style={{ padding: '14px 16px' }}>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 10, alignItems: 'end' }}>
              <ListSearchBox value={filters.search} onSearch={search => { setFilters(f => ({ ...f, search })); setPagination(p => ({ ...p, page: 1 })); }}
                placeholder="Payment No / UTR / party / remarks" label="Payment No, UTR, party ya remarks se dhoondho" testId="filter-search" />
              {/* Site multi-select */}
              <MultiSelectDropdown
                options={sites.map(s => ({ value: s.id, label: siteLabel(s) }))}
                selected={filters.site_ids}
                onChange={v => setFilters(f => ({ ...f, site_ids: v }))}
                placeholder="All Sites" allLabel="All Sites"
                data-testid="filter-site"
              />
              {/* Payment Type multi-select */}
              <MultiSelectDropdown
                options={typeOptions(paymentTypes)}
                selected={filters.payment_types}
                onChange={v => setFilters(f => ({ ...f, payment_types: v }))}
                placeholder="All Types" allLabel="All Types"
                data-testid="filter-payment-type"
              />

              {/* Party search (single typeahead) */}
              <div className="relative">
                <ServerSelect
                  endpoint="/api/masters/smart/parties"
                  params={{ limit: 80 }}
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
                    title="Clear party">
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

              {/* Advanced date toggle */}
              <button
                onClick={() => setFiltersExpanded(e => !e)}
                data-testid="toggle-advanced-filters"
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 8, cursor: 'pointer', background: filtersExpanded ? 'rgba(124,58,237,0.08)' : 'transparent', border: '1px solid rgba(124,58,237,0.2)' }}>
                <Calendar style={{ width: 12, height: 12 }} />Date {filtersExpanded ? '▲' : '▼'}
              </button>

              <button onClick={() => { loadPayments(); setPagination(p => ({ ...p, page: 1 })); }}
                data-testid="apply-filters-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#0d9488', borderRadius: 8, cursor: 'pointer', background: 'rgba(13,148,136,0.08)', border: '1px solid rgba(13,148,136,0.2)' }}>
                <Filter style={{ width: 13, height: 13 }} />Apply
              </button>
            </div>

            <div style={{ marginTop: 10 }}>
              <PaymentKindFilter value={filters.kind || ''} onChange={kind => { setFilters(f => ({ ...f, kind })); setPagination(p => ({ ...p, page: 1 })); }} />
              <div style={{ marginTop: 6 }}><PaymentPurposeFilter value={filters.purpose || ''} onChange={purpose => { setFilters(f => ({ ...f, purpose })); setPagination(p => ({ ...p, page: 1 })); }} /></div>
            </div>

            {/* Advanced date filters */}
            {filtersExpanded && (
              <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid #f1f5f9', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 10 }}>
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
                {activeFilterCount > 0 && (
                  <button onClick={resetFilters} data-testid="reset-filters-btn"
                    style={{ padding: '4px 12px', borderRadius: 20, fontSize: 10, fontWeight: 700, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', color: '#059669', border: 'none' }}>
                    Reset All
                  </button>
                )}
              </div>
            )}

          </div>
        </FloatCard>

        <SavedFilters page="payments" currentFilters={filters} onApply={f => { setFilters({ kind: '', ...f }); setPagination(p => ({...p, page: 1})); }} />

        <div className="flex justify-end"><RecentFirstButton on={newest} onToggle={turnOrder} testId="payments-recent-first" /></div>

        {/* ── Table ── */}
        <StableBlock deps={[listLoading, listRows, pagination.page, pagination.pages, pagination.total, pagination.limit]}>
        {listLoading ? <SkeletonTable rows={8} cols={6} /> : (
          <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#059669" shadow="5,150,105">
            <ResponsiveTable columns={columns} data={listRows} testIdPrefix="payments" emptyMessage="No payments found"
              remarkKey="remarks"
              onRowClick={r => navigate(`/payments/${r.id}`)}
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
        </StableBlock>
      </div>
    </div>
  );
};

export default PaymentsPage;
