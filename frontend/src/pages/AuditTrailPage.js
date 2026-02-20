import React, { useState, useEffect } from 'react';
import { auditAPI, userAPI, formatDate } from '../services/api';
import { 
  History, Filter, ChevronLeft, ChevronRight, Search, Eye, ChevronDown, ChevronUp
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FloatCard } from '../components/Theme.jsx';
import { toast } from 'sonner';

const ENTITY_TYPES = [
  { value: 'challan', label: 'Challans' }, { value: 'bill', label: 'Bills' },
  { value: 'payment', label: 'Payments' }, { value: 'expense', label: 'Expenses' },
  { value: 'project', label: 'Projects' }, { value: 'site', label: 'Sites' },
  { value: 'party', label: 'Parties' }, { value: 'interest_entry', label: 'Interest' },
  { value: 'staff_advance', label: 'Advances' }, { value: 'receipt', label: 'Receipts' },
];

const AuditTrailPage = () => {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [users, setUsers] = useState([]);
  const [expandedLog, setExpandedLog] = useState(null);
  const [filters, setFilters] = useState({ entity_type: '', user_id: '', from_date: '', to_date: '' });
  const [pagination, setPagination] = useState({ page: 1, limit: 30, total: 0, pages: 0 });

  useEffect(() => { loadUsers(); }, []);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadLogs(); }, [filters.entity_type, filters.user_id, pagination.page]);

  const loadUsers = async () => {
    try { const r = await userAPI.getUsers(); setUsers(r.data.users || []); } catch {}
  };

  const loadLogs = async () => {
    setLoading(true);
    try {
      const params = { page: pagination.page, limit: pagination.limit, ...filters };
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
    <div className="space-y-6 animate-slide-in">
      <div>
        <h1 className="text-2xl font-bold text-slate-800" data-testid="audit-title">Audit Trail</h1>
        <p className="text-slate-500 mt-1">Track all changes across the system</p>
      </div>

      <div className="glass-card p-4">
        <div className="flex flex-wrap items-end gap-4">
          <div className="w-48">
            <label className="text-xs text-slate-500 mb-1 block">Entity Type</label>
            <Select value={filters.entity_type || "all"} onValueChange={(v) => setFilters({ ...filters, entity_type: v === "all" ? "" : v })}>
              <SelectTrigger data-testid="filter-entity-type"><SelectValue placeholder="All Types" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Types</SelectItem>
                <SelectItem value="challan">Challans</SelectItem>
                <SelectItem value="bill">Bills</SelectItem>
                <SelectItem value="payment">Payments</SelectItem>
                <SelectItem value="expense">Expenses</SelectItem>
                <SelectItem value="project">Projects</SelectItem>
                <SelectItem value="site">Sites</SelectItem>
                <SelectItem value="party">Parties</SelectItem>
                <SelectItem value="interest_entry">Interest</SelectItem>
                <SelectItem value="staff_advance">Advances</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="w-56">
            <label className="text-xs text-slate-500 mb-1 block">Employee</label>
            <Select value={filters.user_id || "all"} onValueChange={(v) => setFilters({ ...filters, user_id: v === "all" ? "" : v })}>
              <SelectTrigger data-testid="filter-user"><SelectValue placeholder="All Users" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Users</SelectItem>
                {users.map(u => <SelectItem key={u.id} value={u.id}>{u.name} ({u.phone})</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
          <div className="w-40">
            <label className="text-xs text-slate-500 mb-1 block">From Date</label>
            <Input type="date" value={filters.from_date} onChange={(e) => setFilters({ ...filters, from_date: e.target.value })} />
          </div>
          <div className="w-40">
            <label className="text-xs text-slate-500 mb-1 block">To Date</label>
            <Input type="date" value={filters.to_date} onChange={(e) => setFilters({ ...filters, to_date: e.target.value })} />
          </div>
          <Button onClick={loadLogs} className="btn-glossy-primary" data-testid="apply-audit-filters">
            <Filter className="w-4 h-4 mr-2" />Apply
          </Button>
        </div>
      </div>

      <div className="glass-card overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center h-48"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>
        ) : logs.length === 0 ? (
          <div className="text-center py-16"><History className="w-16 h-16 mx-auto text-slate-300 mb-4" /><p className="text-slate-500">No audit logs found</p></div>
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
    </div>
  );
};

export default AuditTrailPage;
