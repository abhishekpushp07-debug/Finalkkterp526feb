import React, { useState, useEffect } from 'react';
import { auditAPI, userAPI, formatDate } from '../services/api';
import { History, Filter, ChevronLeft, ChevronRight, ChevronDown, ChevronUp } from 'lucide-react';
import { Button } from '../components/ui/button';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FloatCard } from '../components/Theme.jsx';
import { toast } from 'sonner';
import { useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';

const ENTITY_TYPES_FALLBACK = [
  { value: 'challan', label: 'Challans' }, { value: 'bill', label: 'Bills' },
  { value: 'payment', label: 'Payments' }, { value: 'expense', label: 'Expenses' },
  { value: 'project', label: 'Projects' }, { value: 'site', label: 'Sites' },
  { value: 'party', label: 'Parties' }, { value: 'interest_entry', label: 'Interest' },
  { value: 'staff_advance', label: 'Advances' }, { value: 'receipt', label: 'Receipts' },
  { value: 'party_types', label: 'Party Types' }, { value: 'bank_account', label: 'Bank Accounts' },
];

const AuditTrailPage = () => {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [users, setUsers] = useState([]);
  const [expandedLog, setExpandedLog] = useState(null);
  const [filters, setFilters] = useState({ entity_type: '', user_id: '', from_date: '', to_date: '' });
  const [pagination, setPagination] = useState({ page: 1, limit: 30, total: 0, pages: 0 });
  const [entityTypes, setEntityTypes] = useState([]);

  useEffect(() => {
    loadUsers();
    // FIX D043: Fetch distinct entity_types from audit API dynamically
    auditAPI.list({ limit: 0 }).then(r => {
      const types = r.data?.entity_types;
      if (types && types.length) {
        setEntityTypes(types.map(t => ({ value: t, label: t.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()) })));
      }
    }).catch(() => {});
  }, []);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  // History already opens newest first (server pages); Recent First off = the same pages from the oldest.
  const [newest, toggleNewest] = useRecentFirst('audit_trail', true);
  useEffect(() => { loadLogs(); }, [filters.entity_type, filters.user_id, pagination.page, newest]);
  const turnOrder = () => { setPagination(p => ({ ...p, page: 1 })); toggleNewest(); };

  const loadUsers = async () => {
    try { const r = await userAPI.getUsers(); setUsers(r.data.users || []); } catch {}
  };

  const loadLogs = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit, ...filters, ...(newest ? {} : { oldest_first: true }) };
      Object.keys(params).forEach(k => { if (!params[k]) delete params[k]; });
      const res = await auditAPI.getLogs(params);
      setLogs(res.data.logs || []);
      setPagination(prev => ({ ...prev, total: res.data.total, pages: res.data.pages }));
    } catch { toast.error('Failed to load audit logs'); }
    finally { setLoading(false); }
  };

  const getActionColor = (action) => ({
    create: 'bg-emerald-100 text-emerald-700',
    update: 'bg-sky-100 text-sky-700',
    delete: 'bg-red-100 text-red-700',
    settle: 'bg-yellow-100 text-yellow-700',
  }[action] || 'bg-slate-100 text-slate-700');

  const getEntityColor = (type) => ({
    challan: 'bg-sky-50 text-sky-600',
    bill: 'bg-pink-50 text-pink-600',
    payment: 'bg-emerald-50 text-emerald-600',
    expense: 'bg-yellow-50 text-yellow-600',
    project: 'bg-purple-50 text-purple-600',
    site: 'bg-indigo-50 text-indigo-600',
    party: 'bg-orange-50 text-orange-600',
    interest_entry: 'bg-teal-50 text-teal-600',
    staff_advance: 'bg-rose-50 text-rose-600',
  }[type] || 'bg-slate-50 text-slate-600');

  const renderChanges = (log) => {
    if (!log.changes || Object.keys(log.changes).length === 0) return null;
    return (
      <div className="mt-3 p-3 bg-white rounded-lg border border-slate-200 space-y-2">
        <p className="text-xs font-semibold text-slate-500 uppercase">Changes</p>
        {Object.entries(log.changes).map(([key, val]) => (
          <div key={key} className="flex items-start gap-2 text-sm">
            <span className="font-medium text-slate-600 min-w-24">{key}:</span>
            <span className="text-red-500 line-through">{JSON.stringify(val.before)?.slice(0, 50)}</span>
            <span className="text-slate-400">→</span>
            <span className="text-emerald-600">{JSON.stringify(val.after)?.slice(0, 50)}</span>
          </div>
        ))}
      </div>
    );
  };

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="audit-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        <FloatCard bg="linear-gradient(145deg,#f5f3ff,#ede9fe)" accent="#7c3aed" shadow="124,58,237">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#7c3aed,#6d28d9)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}><History style={{ width: 18, height: 18, color: '#fff' }} /></div>
            <div>
              <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid="audit-title">Audit Trail</h1>
              <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>Track all changes across the system · {pagination.total} entries</p>
            </div>
          </div>
        </FloatCard>

        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '14px 16px', display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'end' }}>
            <div style={{ minWidth: 180 }}>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Entity Type</label>
              <MultiSelectDropdown options={entityTypes.length ? entityTypes : ENTITY_TYPES_FALLBACK} selected={filters.entity_type ? [filters.entity_type] : []} onChange={v => setFilters({ ...filters, entity_type: v.length === 1 ? v[0] : '' })} placeholder="All Types" allLabel="All Types" data-testid="filter-entity-type" />
            </div>
            <div style={{ minWidth: 200 }}>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>Employee</label>
              <MultiSelectDropdown options={users.map(u => ({ value: u.id, label: `${u.name} (${u.phone})` }))} selected={filters.user_id ? [filters.user_id] : []} onChange={v => setFilters({ ...filters, user_id: v.length === 1 ? v[0] : '' })} placeholder="All Users" allLabel="All Users" data-testid="filter-user" />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>From</label>
              <input type="date" value={filters.from_date} onChange={(e) => setFilters({ ...filters, from_date: e.target.value })} style={{ height: 36, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 4 }}>To</label>
              <input type="date" value={filters.to_date} onChange={(e) => setFilters({ ...filters, to_date: e.target.value })} style={{ height: 36, padding: '0 8px', fontSize: 11, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none' }} />
            </div>
            <button onClick={loadLogs} data-testid="apply-audit-filters"
              style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 16px', fontSize: 11, fontWeight: 700, color: '#7c3aed', borderRadius: 8, cursor: 'pointer', background: 'rgba(124,58,237,0.08)', border: '1px solid rgba(124,58,237,0.2)', marginTop: 20 }}>
              <Filter style={{ width: 13, height: 13 }} />Apply
            </button>
          </div>
        </FloatCard>

        <div className="flex justify-end"><RecentFirstButton on={newest} onToggle={turnOrder} testId="audit-trail-recent-first" /></div>
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#7c3aed" shadow="124,58,237">
          <div style={{ overflow: 'hidden' }}>
            {loading ? (
              <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><div style={{ width: 28, height: 28, borderRadius: '50%', border: '3px solid rgba(124,58,237,0.2)', borderTopColor: '#7c3aed', animation: 'spin 0.8s linear infinite' }} /></div>
            ) : logs.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '48px 0' }}><History style={{ width: 48, height: 48, color: '#cbd5e1', margin: '0 auto 12px' }} /><p style={{ color: '#94a3b8', fontSize: 13 }}>No audit logs found</p></div>
            ) : (
          <>
            <div className="divide-y divide-slate-100">
              {logs.map(log => (
                <div key={log.id} className="p-4 hover:bg-slate-50/50 transition-colors" data-testid={`audit-log-${log.id}`}>
                  <div className="flex items-start justify-between">
                    <div className="flex items-start gap-3">
                      <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 ${getEntityColor(log.entity_type)}`}>
                        <History className="w-5 h-5" />
                      </div>
                      <div>
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className={`px-2 py-0.5 rounded text-xs font-medium uppercase ${getActionColor(log.action)}`}>{log.action}</span>
                          <span className={`px-2 py-0.5 rounded text-xs font-medium capitalize ${getEntityColor(log.entity_type)}`}>{log.entity_type?.replace('_', ' ')}</span>
                        </div>
                        <p className="text-sm text-slate-700 mt-1">
                          <span className="font-medium">{log.user_name || 'System'}</span>
                          {log.user_phone && <span className="text-slate-400 ml-1">({log.user_phone})</span>}
                          <span className="text-slate-500"> · {log.entity_id?.slice(0, 8)}...</span>
                        </p>
                        <p className="text-xs text-slate-400 mt-0.5">{formatDate(log.created_at)} {log.created_at?.split('T')[1]?.slice(0, 5) || ''}</p>
                      </div>
                    </div>
                    {log.changes && Object.keys(log.changes).length > 0 && (
                      <Button variant="ghost" size="sm" onClick={() => setExpandedLog(expandedLog === log.id ? null : log.id)} data-testid={`expand-log-${log.id}`}>
                        {expandedLog === log.id ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                      </Button>
                    )}
                  </div>
                  {expandedLog === log.id && renderChanges(log)}
                </div>
              ))}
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
        </FloatCard>
      </div>
    </div>
  );
};

export default AuditTrailPage;
