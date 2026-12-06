import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { formatCurrency } from '../services/api';
import {
  ClipboardCheck, Plus, ArrowLeft, Check, X, Loader2,
  AlertTriangle, ChevronDown, ChevronRight, PackageCheck, Filter
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { ReportModal } from '../components/ReportModal.jsx';
import { RejectedBadges } from '../components/RejectedBadge';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { EntryDocuments } from '../components/documents/EntryDocuments';
import { todayIST } from '../utils/istDate';
import { StockMovedDialog } from '../components/stock/StockMovedDialog';
import { StockCountEditPanel } from '../components/stock/StockCountEditPanel';
import { ScopedControl } from '../components/access/ScopedControl';
import { CheckStatusBadge, CheckStatusText, RejectedNote } from '../components/checking/CheckStatusBadge';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(config => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

const StockCountPage = () => {
  const { user } = useAuth();
  const { sites } = useSite();
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [view, setView] = useState('list'); // list | create | detail
  const [selectedSession, setSelectedSession] = useState(null);
  const [filterStatus, setFilterStatus] = useState('all');
  const [filterSite, setFilterSite] = useState('');  // '' = all sites

  // Create form state
  const [formSiteId, setFormSiteId] = useState('');
  const [formDate, setFormDate] = useState(todayIST());
  const [formRemarks, setFormRemarks] = useState('');
  const [siteItems, setSiteItems] = useState([]);
  const [countItems, setCountItems] = useState([]);
  const [loadingSiteItems, setLoadingSiteItems] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [moved, setMoved] = useState(null);
  const [recounting, setRecounting] = useState(false);

  const loadSessions = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filterStatus !== 'all') params.status = filterStatus;
      if (filterSite) params.site_id = filterSite;
      const res = await api.get('/api/stock-count/sessions', { params });
      setSessions(res.data.sessions || []);
    } catch {
      toast.error('Failed to load stock counts');
    } finally {
      setLoading(false);
    }
  }, [filterStatus, filterSite]);

  useEffect(() => { loadSessions(); }, [loadSessions]);

  const loadSiteItems = async (siteId) => {
    if (!siteId) return;
    setLoadingSiteItems(true);
    try {
      const res = await api.get(`/api/stock-count/site-stock/${siteId}`);
      const items = res.data.items || [];
      setSiteItems(items);
      setCountItems(items.map(i => ({ ...i, physical_qty: i.system_qty, remarks: '' })));
    } catch {
      toast.error('Failed to load site stock');
    } finally {
      setLoadingSiteItems(false);
    }
  };

  const handleSiteChange = (siteId) => {
    setFormSiteId(siteId);
    loadSiteItems(siteId);
  };

  const updateCountItem = (idx, field, value) => {
    setCountItems(prev => prev.map((item, i) => i === idx ? { ...item, [field]: value } : item));
  };

  const handleCreateSubmit = async () => {
    if (!formSiteId) { toast.error('Select a site'); return; }
    if (countItems.length === 0) { toast.error('No items to count'); return; }
    setSubmitting(true);
    try {
      const items = countItems.map(i => ({
        item_id: i.item_id, item_name: i.item_name, unit: i.unit,
        physical_qty: parseFloat(i.physical_qty) || 0, remarks: i.remarks || ''
      }));
      const res = await api.post('/api/stock-count/sessions', {
        site_id: formSiteId, count_date: formDate, items, remarks: formRemarks
      });
      toast.success(`Stock count ${res.data.session.count_no} created`);
      setView('list');
      loadSessions();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create stock count');
    } finally {
      setSubmitting(false);
    }
  };

  const handleApprove = async (sessionId, approve, acceptMoved = false) => {
    try {
      const remarks = approve ? 'Approved' : 'Rejected';
      await api.post(`/api/stock-count/sessions/${sessionId}/approve`, { approve, remarks, accept_moved: acceptMoved });
      setMoved(null);
      toast.success(approve ? 'Stock count approved and adjustments applied' : 'Stock count rejected');
      if (selectedSession?.id === sessionId) {
        const res = await api.get(`/api/stock-count/sessions/${sessionId}`);
        setSelectedSession(res.data.session);
      }
      loadSessions();
    } catch (err) {
      const detail = err.response?.data?.detail;
      if (detail?.code === 'STOCK_MOVED_SINCE_COUNT') { setMoved({ sessionId, items: detail.items }); return; }
      toast.error(typeof detail === 'string' ? detail : 'Failed to process');
    }
  };

  const openDetail = async (session) => {
    try {
      const res = await api.get(`/api/stock-count/sessions/${session.id}`);
      setSelectedSession(res.data.session);
      setView('detail');
    } catch {
      toast.error('Failed to load details');
    }
  };

  const statusColor = (status) => {
    const map = { pending: 'bg-amber-100 text-amber-800', approved: 'bg-green-100 text-green-800', rejected: 'bg-red-100 text-red-800' };
    return map[status] || 'bg-slate-100 text-slate-600';
  };

  // ── Detail View ──
  if (view === 'detail' && selectedSession) {
    const s = selectedSession;
    const rejected = s.checked_status === 'rejected';
    const editable = s.status === 'pending' || s.status === 'rejected' || (s.status === 'approved' && rejected && (s.adjustments_withdrawn || !s.items_with_variance));
    const reload = async () => { setRecounting(false); const res = await api.get(`/api/stock-count/sessions/${s.id}`); setSelectedSession(res.data.session); loadSessions(); };
    return (
      <div className="space-y-4" data-testid="stock-count-detail">
        <div className="flex items-center gap-3">
          <button onClick={() => { setView('list'); setSelectedSession(null); }} className="p-1.5 hover:bg-slate-100 rounded-lg" data-testid="back-btn">
            <ArrowLeft className="w-5 h-5 text-slate-600" />
          </button>
          <PackageCheck className="w-6 h-6 text-teal-600" />
          <div>
            <h1 className="text-lg font-bold text-slate-900">{s.count_no}</h1>
            <p className="text-xs text-slate-500">{s.site_name} &middot; {s.count_date}</p>
          </div>
          <span className={`ml-auto px-3 py-1 rounded-full text-xs font-medium ${statusColor(s.status)}`} data-testid="stock-count-status">{s.status}</span>
          <CheckStatusBadge status={s.checked_status} testId="stock-count-check-status" />
          {editable && !recounting && <ScopedControl as={Button} policy={{ permission: 'operations.stock_count.create' }} size="sm" variant="outline" onClick={() => setRecounting(true)} data-testid="stock-count-edit-btn">Edit</ScopedControl>}
        </div>
        <RejectedNote status={s.checked_status} testId="stock-count-rejected-note" fix={s.adjustments_withdrawn ? 'Edit karke (stock ka farq hat chuka hai; dobara ginti)' : 'Edit karke (dobara ginti)'} />
        {recounting && <StockCountEditPanel session={s} onClose={() => setRecounting(false)} onDone={reload} />}

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="bg-white border rounded-lg p-3"><p className="text-xs text-slate-500">Total Items</p><p className="text-lg font-bold">{s.total_items}</p></div>
          <div className="bg-white border rounded-lg p-3"><p className="text-xs text-slate-500">Items with Variance</p><p className="text-lg font-bold text-amber-600">{s.items_with_variance}</p></div>
          <div className="bg-white border rounded-lg p-3"><p className="text-xs text-slate-500">Variance Value</p><p className={`text-lg font-bold ${s.total_variance_value < 0 ? 'text-red-600' : s.total_variance_value > 0 ? 'text-green-600' : ''}`}>{formatCurrency(s.total_variance_value)}</p></div>
          <div className="bg-white border rounded-lg p-3"><p className="text-xs text-slate-500">Remarks</p><p className="text-sm text-slate-700">{s.remarks || '-'}</p></div>
        </div>
        <EntryDocuments module="stock_counts" entityId={s.id} title="Count sheet photos" />

        <div className="bg-white border rounded-lg overflow-hidden">
          <table className="w-full text-sm" data-testid="count-items-table">
            <thead><tr className="border-b bg-slate-50">
              <th className="text-left py-2 px-3 text-xs font-semibold text-slate-500">Item</th>
              <th className="text-right py-2 px-3 text-xs font-semibold text-slate-500">System Qty</th>
              <th className="text-right py-2 px-3 text-xs font-semibold text-slate-500">Physical Qty</th>
              <th className="text-right py-2 px-3 text-xs font-semibold text-slate-500">Variance</th>
              <th className="text-right py-2 px-3 text-xs font-semibold text-slate-500">Value Impact</th>
              <th className="text-left py-2 px-3 text-xs font-semibold text-slate-500">Remarks</th>
            </tr></thead>
            <tbody>
              {s.items.map((item, i) => (
                <tr key={i} className={`border-b ${item.variance_qty !== 0 ? 'bg-amber-50/50' : ''}`}>
                  <td className="py-2 px-3"><span className="font-medium">{item.item_name}</span><span className="text-slate-400 ml-1 text-xs">({item.unit})</span></td>
                  <td className="text-right py-2 px-3">{item.system_qty}</td>
                  <td className="text-right py-2 px-3 font-medium">{item.physical_qty}</td>
                  <td className={`text-right py-2 px-3 font-bold ${item.variance_qty < 0 ? 'text-red-600' : item.variance_qty > 0 ? 'text-green-600' : 'text-slate-400'}`}>{item.variance_qty > 0 ? '+' : ''}{item.variance_qty}</td>
                  <td className={`text-right py-2 px-3 ${item.variance_value < 0 ? 'text-red-600' : item.variance_value > 0 ? 'text-green-600' : ''}`}>{formatCurrency(item.variance_value)}</td>
                  <td className="py-2 px-3 text-slate-500 text-xs">{item.remarks || '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {s.status === 'pending' && !rejected && (
          <div className="flex gap-3 justify-end">
            <Button variant="outline" className="text-red-600 border-red-200 hover:bg-red-50" onClick={() => handleApprove(s.id, false)} data-testid="reject-btn">
              <X className="w-4 h-4 mr-1" /> Reject
            </Button>
            <Button className="bg-green-600 hover:bg-green-700" onClick={() => handleApprove(s.id, true)} data-testid="approve-btn">
              <Check className="w-4 h-4 mr-1" /> Approve & Adjust Stock
            </Button>
          </div>
        )}
        <StockMovedDialog moved={moved} onCancel={() => setMoved(null)} onAccept={() => handleApprove(moved.sessionId, true, true)} />
      </div>
    );
  }

  // ── Create View ──
  if (view === 'create') {
    return (
      <div className="space-y-4" data-testid="stock-count-create">
        <div className="flex items-center gap-3">
          <button onClick={() => setView('list')} className="p-1.5 hover:bg-slate-100 rounded-lg"><ArrowLeft className="w-5 h-5 text-slate-600" /></button>
          <h1 className="text-lg font-bold text-slate-900">New Physical Stock Count</h1>
        </div>

        <div className="bg-white border rounded-lg p-4 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="text-sm font-medium text-slate-700 block mb-1">Site</label>
              <Select value={formSiteId} onValueChange={handleSiteChange}>
                <SelectTrigger data-testid="site-select"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>
                  {(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="text-sm font-medium text-slate-700 block mb-1">Count Date</label>
              <Input type="date" value={formDate} onChange={e => setFormDate(e.target.value)} data-testid="count-date" />
            </div>
            <div>
              <label className="text-sm font-medium text-slate-700 block mb-1">Remarks</label>
              <Input value={formRemarks} onChange={e => setFormRemarks(e.target.value)} placeholder="e.g. Monthly physical count" data-testid="count-remarks" />
            </div>
          </div>

          {loadingSiteItems ? (
            <div className="flex justify-center py-8"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div>
          ) : countItems.length === 0 ? (
            <div className="text-center py-8 text-slate-400">
              {formSiteId ? 'No stock items at this site' : 'Select a site to load stock items'}
            </div>
          ) : (
            <>
              <p className="text-sm text-slate-500">{countItems.length} items at site. Enter physical count for each:</p>
              <div className="overflow-x-auto">
                <table className="w-full text-sm" data-testid="count-form-table">
                  <thead><tr className="border-b bg-slate-50">
                    <th className="text-left py-2 px-3 text-xs font-semibold text-slate-500">Item</th>
                    <th className="text-right py-2 px-3 text-xs font-semibold text-slate-500">System Qty</th>
                    <th className="text-right py-2 px-3 text-xs font-semibold text-slate-500">Physical Qty</th>
                    <th className="text-right py-2 px-3 text-xs font-semibold text-slate-500">Variance</th>
                    <th className="text-left py-2 px-3 text-xs font-semibold text-slate-500">Remarks</th>
                  </tr></thead>
                  <tbody>
                    {countItems.map((item, i) => {
                      const variance = (parseFloat(item.physical_qty) || 0) - item.system_qty;
                      return (
                        <tr key={i} className={`border-b ${variance !== 0 ? 'bg-amber-50/50' : ''}`}>
                          <td className="py-2 px-3"><span className="font-medium">{item.item_name}</span><span className="text-slate-400 ml-1 text-xs">({item.unit})</span></td>
                          <td className="text-right py-2 px-3 text-slate-500">{item.system_qty}</td>
                          <td className="text-right py-2 px-3">
                            <Input type="number" className="w-24 text-right h-8 ml-auto" value={item.physical_qty} onChange={e => updateCountItem(i, 'physical_qty', e.target.value)} data-testid={`physical-qty-${i}`} />
                          </td>
                          <td className={`text-right py-2 px-3 font-bold ${variance < 0 ? 'text-red-600' : variance > 0 ? 'text-green-600' : 'text-slate-400'}`}>{variance > 0 ? '+' : ''}{variance}</td>
                          <td className="py-2 px-3">
                            <Input className="h-8 text-xs" placeholder="Optional" value={item.remarks} onChange={e => updateCountItem(i, 'remarks', e.target.value)} />
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </>
          )}

          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setView('list')}>Cancel</Button>
            <Button onClick={handleCreateSubmit} disabled={submitting || countItems.length === 0} data-testid="submit-count-btn">
              {submitting ? <Loader2 className="w-4 h-4 animate-spin mr-1" /> : <ClipboardCheck className="w-4 h-4 mr-1" />}
              Submit Stock Count
            </Button>
          </div>
        </div>
      </div>
    );
  }

  // ── List View ──
  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#e0f2fe 50%,#f8fafc 100%)' }} data-testid="stock-count-list">
      <div className="max-w-5xl mx-auto px-4 py-6 space-y-4">

        <FloatCard bg="linear-gradient(145deg,#f0fdf4,#dcfce7)" accent="#059669" shadow="5,150,105">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#059669,#16a34a)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <ClipboardCheck style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }}>Physical Stock Count<RejectedBadges modules={['stock_counts']} /></h1>
                <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>Count, compare and reconcile physical inventory</p>
              </div>
            </div>
            <button onClick={() => setView('create')} data-testid="new-count-btn"
              style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#059669,#16a34a)', border: 'none' }}>
              <Plus style={{ width: 13, height: 13 }} />New Count
            </button>
          </div>
        </FloatCard>

        {/* Filters: Site (multi-select) + Status (single - only 4 options) */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '12px 16px', display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'end' }}>
            <div style={{ minWidth: 200 }}>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>Site</label>
              <MultiSelectDropdown
                options={(sites || []).map(s => ({ value: s.id, label: s.name }))}
                selected={filterSite ? [filterSite] : []}
                onChange={v => { setFilterSite(v.length === 1 ? v[0] : ''); }}
                placeholder="All Sites" allLabel="All Sites"
                data-testid="filter-site"
              />
            </div>
            <div>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>Status</label>
              <Select value={filterStatus} onValueChange={v => { setFilterStatus(v); }}>
                <SelectTrigger className="h-9 w-36" data-testid="filter-status"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="pending">Pending</SelectItem>
                  <SelectItem value="approved">Approved</SelectItem>
                  <SelectItem value="rejected">Rejected</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <button onClick={loadSessions} data-testid="apply-stock-filters"
              style={{ display: 'flex', alignItems: 'center', gap: 5, height: 36, padding: '0 14px', fontSize: 11, fontWeight: 700, color: '#059669', borderRadius: 8, cursor: 'pointer', background: 'rgba(5,150,105,0.08)', border: '1px solid rgba(5,150,105,0.2)', marginTop: 20 }}>
              <Filter style={{ width: 13, height: 13 }} />Apply
            </button>
          </div>
        </FloatCard>

      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: '#059669', animation: 'spin 1s linear infinite' }} /></div>
      ) : sessions.length === 0 ? (
        <FloatCard bg="linear-gradient(145deg,#f0fdf4,#e0f2fe)" accent="#059669" shadow="5,150,105">
          <div style={{ textAlign: 'center', padding: '48px 20px' }}><PackageCheck style={{ width: 48, height: 48, color: '#94a3b8', margin: '0 auto 12px' }} /><p style={{ color: '#94a3b8' }}>No stock count sessions found</p></div>
        </FloatCard>
      ) : (
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#059669" shadow="5,150,105">
          <div style={{ display: 'flex', flexDirection: 'column' }}>
          {sessions.map(s => (
            <button key={s.id} onClick={() => openDetail(s)}
              style={{ width: '100%', textAlign: 'left', padding: '14px 16px', borderBottom: '1px solid rgba(5,150,105,0.06)', display: 'flex', alignItems: 'center', gap: 14, cursor: 'pointer', background: 'none', border: 'none' }}
              data-testid={`session-${s.id}`}
              onMouseEnter={e => e.currentTarget.style.background = 'rgba(5,150,105,0.04)'}
              onMouseLeave={e => e.currentTarget.style.background = 'none'}>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <span style={{ fontWeight: 700, color: '#0f172a', fontSize: 13 }}>{s.count_no}</span>
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusColor(s.status)}`}>{s.status}</span>
                  <CheckStatusText status={s.checked_status} testId={`session-check-${s.id}`} />
                </div>
                <p style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>{s.site_name} · {s.count_date}</p>
              </div>
              <div style={{ textAlign: 'right', flexShrink: 0 }}>
                <p style={{ fontSize: 12, color: '#334155' }}>{s.total_items} items</p>
                {s.items_with_variance > 0 && (
                  <p style={{ fontSize: 10, color: '#ca8a04', display: 'flex', alignItems: 'center', gap: 3, justifyContent: 'flex-end' }}>
                    <AlertTriangle style={{ width: 10, height: 10 }} /> {s.items_with_variance} variance
                  </p>
                )}
              </div>
              <ChevronRight style={{ width: 16, height: 16, color: '#94a3b8', flexShrink: 0 }} />
            </button>
          ))}
          </div>
        </FloatCard>
      )}
      </div>
    </div>
  );
};

export default StockCountPage;
