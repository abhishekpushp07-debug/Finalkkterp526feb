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
import { toast } from 'sonner';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;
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
  const [formDate, setFormDate] = useState(new Date().toISOString().slice(0, 10));
  const [formRemarks, setFormRemarks] = useState('');
  const [siteItems, setSiteItems] = useState([]);
  const [countItems, setCountItems] = useState([]);
  const [loadingSiteItems, setLoadingSiteItems] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const loadSessions = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filterStatus !== 'all') params.status = filterStatus;
      if (filterSite !== 'all') params.site_id = filterSite;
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

  const handleApprove = async (sessionId, approve) => {
    try {
      const remarks = approve ? 'Approved' : 'Rejected';
      await api.post(`/api/stock-count/sessions/${sessionId}/approve`, { approve, remarks });
      toast.success(approve ? 'Stock count approved and adjustments applied' : 'Stock count rejected');
      if (selectedSession?.id === sessionId) {
        const res = await api.get(`/api/stock-count/sessions/${sessionId}`);
        setSelectedSession(res.data.session);
      }
      loadSessions();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to process');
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
          <span className={`ml-auto px-3 py-1 rounded-full text-xs font-medium ${statusColor(s.status)}`}>{s.status}</span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="bg-white border rounded-lg p-3"><p className="text-xs text-slate-500">Total Items</p><p className="text-lg font-bold">{s.total_items}</p></div>
          <div className="bg-white border rounded-lg p-3"><p className="text-xs text-slate-500">Items with Variance</p><p className="text-lg font-bold text-amber-600">{s.items_with_variance}</p></div>
          <div className="bg-white border rounded-lg p-3"><p className="text-xs text-slate-500">Variance Value</p><p className={`text-lg font-bold ${s.total_variance_value < 0 ? 'text-red-600' : s.total_variance_value > 0 ? 'text-green-600' : ''}`}>{formatCurrency(s.total_variance_value)}</p></div>
          <div className="bg-white border rounded-lg p-3"><p className="text-xs text-slate-500">Remarks</p><p className="text-sm text-slate-700">{s.remarks || '-'}</p></div>
        </div>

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

        {s.status === 'pending' && (
          <div className="flex gap-3 justify-end">
            <Button variant="outline" className="text-red-600 border-red-200 hover:bg-red-50" onClick={() => handleApprove(s.id, false)} data-testid="reject-btn">
              <X className="w-4 h-4 mr-1" /> Reject
            </Button>
            <Button className="bg-green-600 hover:bg-green-700" onClick={() => handleApprove(s.id, true)} data-testid="approve-btn">
              <Check className="w-4 h-4 mr-1" /> Approve & Adjust Stock
            </Button>
          </div>
        )}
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
    <div className="space-y-4" data-testid="stock-count-list">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Physical Stock Count</h1>
          <p className="text-sm text-slate-500">Count, compare and reconcile physical inventory</p>
        </div>
        <Button onClick={() => setView('create')} data-testid="new-count-btn">
          <Plus className="w-4 h-4 mr-1" /> New Count
        </Button>
      </div>

      <div className="flex gap-3">
        <Select value={filterStatus} onValueChange={setFilterStatus}>
          <SelectTrigger className="w-[140px]"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Status</SelectItem>
            <SelectItem value="pending">Pending</SelectItem>
            <SelectItem value="approved">Approved</SelectItem>
            <SelectItem value="rejected">Rejected</SelectItem>
          </SelectContent>
        </Select>
        <Select value={filterSite} onValueChange={setFilterSite}>
          <SelectTrigger className="w-[180px]"><SelectValue placeholder="All Sites" /></SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Sites</SelectItem>
            {(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
          </SelectContent>
        </Select>
      </div>

      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-slate-400" /></div>
      ) : sessions.length === 0 ? (
        <div className="text-center py-12 text-slate-400">
          <PackageCheck className="w-10 h-10 mx-auto mb-2 opacity-50" />
          <p>No stock count sessions found</p>
        </div>
      ) : (
        <div className="space-y-2">
          {sessions.map(s => (
            <button key={s.id} onClick={() => openDetail(s)} className="w-full text-left bg-white border rounded-lg p-4 hover:shadow-md transition-all flex items-center gap-4" data-testid={`session-${s.id}`}>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-slate-900">{s.count_no}</span>
                  <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${statusColor(s.status)}`}>{s.status}</span>
                </div>
                <p className="text-sm text-slate-500 mt-0.5">{s.site_name} &middot; {s.count_date}</p>
              </div>
              <div className="text-right flex-shrink-0">
                <p className="text-sm text-slate-700">{s.total_items} items</p>
                {s.items_with_variance > 0 && (
                  <p className="text-xs text-amber-600 flex items-center justify-end gap-1">
                    <AlertTriangle className="w-3 h-3" /> {s.items_with_variance} variance
                  </p>
                )}
              </div>
              <ChevronRight className="w-5 h-5 text-slate-400 flex-shrink-0" />
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

export default StockCountPage;
