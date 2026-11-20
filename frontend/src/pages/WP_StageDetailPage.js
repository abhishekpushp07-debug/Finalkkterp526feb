import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { ArrowLeft, Plus, CheckCircle, Lock, Edit, Trash2, Loader2, FileText, Package, Calendar, Clock, Target } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { SmartItemSelector, SmartUnitSelector } from '../components/SmartSelectors';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const MaterialsTable = ({ stageId, monthIndex }) => {
  const [data, setData] = useState(null);
  useEffect(() => {
    api.get(`/api/work-programme/stages/${stageId}/materials/${monthIndex}`).then(r => setData(r.data)).catch(() => {});
  }, [stageId, monthIndex]);
  if (!data) return <div className="p-4 text-center text-slate-400 text-sm">Loading...</div>;
  const boqMap = {};
  for (const b of (data.boq_items || [])) boqMap[b.id] = b;
  const expMap = {};
  for (const e of (data.expected || [])) expMap[e.boq_item_id] = e;
  const tgtMap = {};
  for (const t of (data.targets || [])) tgtMap[t.boq_item_id] = t;
  const achMap = {};
  for (const a of (data.achieved || [])) achMap[a.boq_item_id] = a;
  const rows = Object.values(boqMap);
  if (rows.length === 0) return <div className="p-4 text-center text-slate-400 text-sm">No BOQ items</div>;
  return (
    <table className="w-full text-xs">
      <thead className="bg-slate-800 text-white"><tr><th className="p-2 text-left">Item</th><th className="p-2">Unit</th><th className="p-2 text-right">BOQ Total</th><th className="p-2 text-right text-blue-300">Expected</th><th className="p-2 text-right text-amber-300">Target</th><th className="p-2 text-right text-emerald-300">Achieved</th><th className="p-2 text-right">Variance</th></tr></thead>
      <tbody>
        {rows.map(b => {
          const exp = expMap[b.id]; const tgt = tgtMap[b.id]; const ach = achMap[b.id];
          const varPct = ach?.variance_pct || 0;
          return (
            <tr key={b.id} className="border-b border-slate-50">
              <td className="p-2 font-medium">{b.item_name}</td>
              <td className="p-2 text-center text-slate-500">{b.unit}</td>
              <td className="p-2 text-right text-slate-500">{b.quantity}</td>
              <td className="p-2 text-right text-blue-600 font-medium">{exp?.expected_qty || '-'}</td>
              <td className="p-2 text-right text-amber-600 font-medium">{tgt?.target_qty || '-'}</td>
              <td className="p-2 text-right text-emerald-600 font-bold">{ach?.achieved_qty || '-'}</td>
              <td className={`p-2 text-right font-bold ${varPct < -5 ? 'text-red-600' : varPct > 5 ? 'text-emerald-600' : 'text-slate-500'}`}>{varPct ? `${varPct}%` : '-'}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
};

const HistoryTab = ({ stageId }) => {
  const [history, setHistory] = useState(null);
  useEffect(() => {
    api.get(`/api/work-programme/stages/${stageId}/history`).then(r => setHistory(r.data)).catch(() => {});
  }, [stageId]);
  if (!history) return <div className="p-4 text-center"><Loader2 className="w-5 h-5 animate-spin mx-auto" /></div>;
  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f5f3ff 0%,#ede9fe 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6">
      <h3 className="font-bold text-slate-700">History & Approvals</h3>
      {history.approvals?.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs font-medium text-slate-500 uppercase">Approval History</p>
          {history.approvals.map(a => (
            <div key={a.id} className="flex items-center justify-between p-2 bg-white border rounded text-sm">
              <span className="capitalize">{a.entity_type?.replace(/_/g, ' ')}</span>
              <span className={`px-2 py-0.5 rounded text-xs ${a.status === 'approved' ? 'bg-emerald-100 text-emerald-700' : a.status === 'rejected' ? 'bg-red-100 text-red-700' : 'bg-amber-100 text-amber-700'}`}>{a.status}</span>
              <span className="text-xs text-slate-400">{a.requested_at?.slice(0, 10)}</span>
            </div>
          ))}
        </div>
      )}
      {history.history?.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs font-medium text-slate-500 uppercase">Audit Trail</p>
          {history.history.map((h, i) => (
            <div key={i} className="p-2 bg-white border rounded text-xs text-slate-600">
              <span className="font-medium">{h.action}</span> by {h.user_name || 'system'} — {h.created_at?.slice(0, 16).replace('T', ' ')}
            </div>
          ))}
        </div>
      )}
      {(!history.approvals?.length && !history.history?.length) && <p className="text-sm text-slate-400 text-center py-4">No history yet</p>}
      </div>
    </div>
  );
};

const WP_StageDetailPage = () => {
  const { stageId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState('info');
  const [showPrereq, setShowPrereq] = useState(false);
  const [prereqForm, setPrereqForm] = useState({ description: '', type: 'custom' });
  const [showBoq, setShowBoq] = useState(false);
  const [boqForm, setBoqForm] = useState({ item_id: '', item_name: '', unit: '', quantity: 0, unit_cost: 0, category: 'structural' });

  const load = async () => {
    setLoading(true);
    try {
      const [stageRes, matsRes, plansRes] = await Promise.all([
        api.get(`/api/work-programme/stages/${stageId}`),
        api.get(`/api/work-programme/stages/${stageId}/materials`).catch(() => ({ data: { materials: [] } })),
        api.get(`/api/work-programme/stages/${stageId}/plan-monthly`).catch(() => ({ data: { cells: [] } })),
      ]);
      setData({
        stage: stageRes.data.stage || stageRes.data,
        prerequisites: [],
        boq_items: matsRes.data.materials || [],
        month_plans: (plansRes.data.cells || []).map(c => ({
          ...c, id: c.id || `${stageId}_${c.month_no}`,
          planned_percent: c.planned_pct, actual_percent: 0, status: "upcoming", month_label: `M${c.month_no}`
        })),
      });
    } catch (e) { toast.error('Failed to load stage'); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, [stageId]);

  const togglePrereq = async (id, current) => {
    await api.put(`/api/work-programme/prerequisites/${id}`, { is_complete: !current });
    toast.success(!current ? 'Marked complete' : 'Marked incomplete');
    load();
  };

  const addPrereq = async () => {
    await api.post(`/api/work-programme/stages/${stageId}/prerequisites`, prereqForm);
    toast.success('Prerequisite added'); setShowPrereq(false); setPrereqForm({ description: '', type: 'custom' }); load();
  };

  const addBoq = async () => {
    try {
      await api.post(`/api/work-programme/stages/${stageId}/materials`, {
        item_id: boqForm.item_id, item_name: boqForm.item_name, uom: boqForm.unit,
        planned_qty: boqForm.quantity, planned_amt: boqForm.quantity * boqForm.unit_cost,
        target_qty: boqForm.quantity, target_amt: boqForm.quantity * boqForm.unit_cost,
      });
    } catch (e) { toast.error(e.response?.data?.detail || 'BOQ item nahi juda'); return; }
    toast.success('BOQ item added'); setShowBoq(false); setBoqForm({ item_id: '', item_name: '', unit: '', quantity: 0, unit_cost: 0, category: 'structural' }); load();
  };

  const deleteBoq = async (id) => { await api.delete(`/api/work-programme/boq/${id}`); toast.success('Deleted'); load(); };
  const deletePrereq = async (id) => { await api.delete(`/api/work-programme/prerequisites/${id}`); toast.success('Deleted'); load(); };

  const updateStatus = async (status) => {
    try { await api.put(`/api/work-programme/stages/${stageId}`, { status }); toast.success(`Stage ${status.replace('_', ' ')}`); load(); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };

  const lockBoq = async () => { await api.post(`/api/work-programme/stages/${stageId}/boq/lock`); toast.success('BOQ locked'); load(); };
  const unlockBoq = async () => { await api.post(`/api/work-programme/stages/${stageId}/boq/unlock`); toast.success('BOQ unlocked'); load(); };

  if (loading) return <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-slate-400" /></div>;
  if (!data) return null;
  const { stage, prerequisites, boq_items, month_plans } = data;
  const prereqsDone = true; // New model doesn't use prerequisites
  const boqLocked = false;

  return (
    <div className="space-y-4 animate-slide-in max-w-5xl" data-testid="wp-stage-detail">
      <div className="flex items-center gap-3 page-header">
        <Button variant="ghost" onClick={() => navigate(-1)}><ArrowLeft className="w-5 h-5" /></Button>
        <div className="flex-1">
          <h1 className="text-xl font-bold text-slate-900">{stage.name}</h1>
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <span className="capitalize">{(stage.status || 'active').replace('_', ' ')}</span>
            <span>{stage.overall_percent_complete}% complete</span>
            <span>BOQ: {formatCurrency(stage.total_boq_value)}</span>
          </div>
        </div>
        <div className="flex gap-2">
          {stage.status === 'not_started' && prereqsDone && <Button size="sm" onClick={() => updateStatus('in_progress')} className="bg-blue-600 hover:bg-blue-700">Start Stage</Button>}
          {stage.status === 'in_progress' && <Button size="sm" onClick={() => updateStatus('completed')} className="bg-emerald-600 hover:bg-emerald-700">Complete</Button>}
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-slate-200 overflow-x-auto">
        {[{k:'info',l:'Info',i:FileText},{k:'prereqs',l:`Prerequisites (${prerequisites.length})`,i:Lock},{k:'boq',l:`BOQ (${boq_items.length})`,i:Package},{k:'schedule',l:'Schedule',i:Calendar},{k:'materials',l:'Materials',i:Target},{k:'history',l:'History',i:Clock}].map(t => (
          <button key={t.k} onClick={() => setTab(t.k)} className={`flex items-center gap-1.5 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${tab === t.k ? 'border-violet-500 text-violet-600' : 'border-transparent text-slate-500 hover:text-slate-700'}`}>
            <t.i className="w-4 h-4" />{t.l}
          </button>
        ))}
      </div>

      {/* Tab: Info */}
      {tab === 'info' && (
        <div className="glass-card p-6 space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div><p className="text-xs text-slate-500">Sequence</p><p className="font-bold">{stage.sequence}</p></div>
            <div><p className="text-xs text-slate-500">Status</p><p className="font-bold capitalize">{(stage.status || 'active').replace('_',' ')}</p></div>
            <div><p className="text-xs text-slate-500">Planned Months</p><p className="font-bold">{stage.planned_start_month} - {stage.planned_end_month}</p></div>
            <div><p className="text-xs text-slate-500">Progress</p><p className="font-bold">{stage.overall_percent_complete}%</p></div>
          </div>
          {stage.description && <div><p className="text-xs text-slate-500">Description</p><p className="text-sm text-slate-700">{stage.description}</p></div>}
        </div>
      )}

      {/* Tab: Prerequisites */}
      {tab === 'prereqs' && (
        <div className="glass-card p-4 space-y-3">
          <div className="flex justify-between items-center">
            <h3 className="font-bold text-slate-700">Prerequisites</h3>
            <Button size="sm" variant="outline" onClick={() => setShowPrereq(true)}><Plus className="w-4 h-4 mr-1" />Add</Button>
          </div>
          {prerequisites.length === 0 && <p className="text-sm text-slate-400 text-center py-4">No prerequisites. Stage can start immediately.</p>}
          {prerequisites.map(p => (
            <div key={p.id} className="flex items-center justify-between p-3 bg-white border rounded-lg">
              <div className="flex items-center gap-3 cursor-pointer" onClick={() => togglePrereq(p.id, p.is_complete)}>
                {p.is_complete ? <CheckCircle className="w-5 h-5 text-emerald-500" /> : <div className="w-5 h-5 rounded-full border-2 border-slate-300" />}
                <div>
                  <p className={`text-sm font-medium ${p.is_complete ? 'text-slate-400 line-through' : 'text-slate-800'}`}>{p.description}</p>
                  <p className="text-xs text-slate-400 capitalize">{p.type.replace('_', ' ')}</p>
                </div>
              </div>
              <button onClick={() => deletePrereq(p.id)} className="text-slate-400 hover:text-red-500"><Trash2 className="w-4 h-4" /></button>
            </div>
          ))}
        </div>
      )}

      {/* Tab: BOQ */}
      {tab === 'boq' && (
        <div className="glass-card overflow-hidden">
          <div className="flex justify-between items-center p-4 border-b">
            <h3 className="font-bold text-slate-700">Bill of Quantities{boqLocked && <span className="ml-2 text-xs text-amber-600 bg-amber-50 px-2 py-0.5 rounded">Baseline Locked</span>}</h3>
            <div className="flex gap-2">
              {!boqLocked && boq_items.length > 0 && <Button size="sm" variant="outline" onClick={lockBoq} className="text-amber-600"><Lock className="w-3 h-3 mr-1" />Lock Baseline</Button>}
              {boqLocked && <Button size="sm" variant="outline" onClick={unlockBoq} className="text-slate-500"><Lock className="w-3 h-3 mr-1" />Unlock</Button>}
              {!boqLocked && <Button size="sm" variant="outline" onClick={() => setShowBoq(true)}><Plus className="w-4 h-4 mr-1" />Add Item</Button>}
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50"><tr><th className="p-3 text-left">Item</th><th className="p-3 text-left">Unit</th><th className="p-3 text-right">Qty</th><th className="p-3 text-right">Rate</th><th className="p-3 text-right">Total</th><th className="p-3 text-left">Category</th><th className="p-3"></th></tr></thead>
              <tbody>
                {boq_items.map(b => (
                  <tr key={b.id} className="border-b border-slate-50">
                    <td className="p-3 font-medium">{b.item_name}{b.is_locked && <Lock className="w-3 h-3 inline ml-1 text-amber-500" />}</td>
                    <td className="p-3 text-slate-500">{b.unit}</td>
                    <td className="p-3 text-right">{b.quantity}</td>
                    <td className="p-3 text-right">{formatCurrency(b.unit_cost)}</td>
                    <td className="p-3 text-right font-bold">{formatCurrency(b.total_cost)}</td>
                    <td className="p-3"><span className="px-2 py-0.5 bg-slate-100 rounded text-xs">{b.category}</span></td>
                    <td className="p-3">{!b.is_locked && <button onClick={() => deleteBoq(b.id)} className="text-slate-400 hover:text-red-500"><Trash2 className="w-4 h-4" /></button>}</td>
                  </tr>
                ))}
                <tr className="bg-slate-100 font-bold"><td colSpan={4} className="p-3">Total BOQ</td><td className="p-3 text-right text-violet-700">{formatCurrency(stage.total_boq_value)}</td><td colSpan={2}></td></tr>
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Schedule */}
      {tab === 'schedule' && (
        <div className="glass-card overflow-hidden">
          <div className="p-4 border-b"><h3 className="font-bold text-slate-700">Monthly Plan</h3></div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50"><tr><th className="p-3">Month</th><th className="p-3">Label</th><th className="p-3 text-right">Planned %</th><th className="p-3 text-right">Actual %</th><th className="p-3">Status</th></tr></thead>
              <tbody>
                {month_plans.map(p => (
                  <tr key={p.id} className="border-b border-slate-50">
                    <td className="p-3">M{p.month_index}</td>
                    <td className="p-3">{p.month_label}</td>
                    <td className="p-3 text-right font-medium">{p.planned_percent}%</td>
                    <td className="p-3 text-right font-bold">{p.actual_percent}%</td>
                    <td className="p-3"><span className={`px-2 py-0.5 rounded text-xs ${p.status === 'completed' ? 'bg-emerald-100 text-emerald-700' : p.status === 'delayed' ? 'bg-red-100 text-red-700' : p.status === 'active' ? 'bg-blue-100 text-blue-700' : 'bg-slate-100 text-slate-500'}`}>{p.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab: Materials (4-column per active month) */}
      {tab === 'materials' && (
        <div className="space-y-3">
          {month_plans.filter(p => p.planned_percent > 0).map(p => (
            <div key={p.id} className="glass-card overflow-hidden">
              <div className="p-3 bg-slate-50 border-b font-medium text-sm">Month {p.month_index} ({p.month_label}) — {p.planned_percent}% planned</div>
              <MaterialsTable stageId={stageId} monthIndex={p.month_index} token={null} />
            </div>
          ))}
          {month_plans.filter(p => p.planned_percent > 0).length === 0 && <p className="text-center text-slate-400 py-8">No months with planned work. Set monthly % in the grid first.</p>}
        </div>
      )}

      {/* Tab: History */}
      {tab === 'history' && <HistoryTab stageId={stageId} />}

      {/* Dialogs */}
      <Dialog open={showPrereq} onOpenChange={setShowPrereq}>
        <DialogContent><DialogHeader><DialogTitle>Add Prerequisite</DialogTitle></DialogHeader>
          <div className="space-y-3">
            <Input value={prereqForm.description} onChange={e => setPrereqForm({...prereqForm, description: e.target.value})} placeholder="Description" />
            <Select value={prereqForm.type} onValueChange={v => setPrereqForm({...prereqForm, type: v})}>
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent><SelectItem value="document">Document</SelectItem><SelectItem value="approval">Approval</SelectItem><SelectItem value="stage_completion">Stage Completion</SelectItem><SelectItem value="custom">Custom</SelectItem></SelectContent>
            </Select>
          </div>
          <DialogFooter><Button variant="outline" onClick={() => setShowPrereq(false)}>Cancel</Button><Button onClick={addPrereq} disabled={!prereqForm.description}>Add</Button></DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={showBoq} onOpenChange={setShowBoq}>
        <DialogContent><DialogHeader><DialogTitle>Add BOQ Item</DialogTitle></DialogHeader>
          <div className="space-y-3">
            <SmartItemSelector value={boqForm.item_id} initialLabel={boqForm.item_name} placeholder="Item khojiye ya naya jodiye..." testId="stage-boq-item"
              onChange={id => setBoqForm(f => ({ ...f, item_id: id || '' }))}
              onItemSelect={item => setBoqForm(f => ({ ...f, item_name: item?.name || '', unit: item?.valid_units?.length === 1 ? item.valid_units[0].symbol : '' }))} />
            <div className="grid grid-cols-3 gap-2">
              <SmartUnitSelector value={boqForm.unit} onChange={unit => setBoqForm(f => ({ ...f, unit }))} itemId={boqForm.item_id} strict testId="stage-boq-unit" />
              <Input type="number" value={boqForm.quantity} onChange={e => setBoqForm({...boqForm, quantity: parseFloat(e.target.value)||0})} placeholder="Qty" />
              <Input type="number" value={boqForm.unit_cost} onChange={e => setBoqForm({...boqForm, unit_cost: parseFloat(e.target.value)||0})} placeholder="Rate" />
            </div>
          </div>
          <DialogFooter><Button variant="outline" onClick={() => setShowBoq(false)}>Cancel</Button><Button onClick={addBoq} disabled={!boqForm.item_id || !boqForm.unit} className="bg-violet-600 hover:bg-violet-700" data-testid="stage-boq-submit">Add Item</Button></DialogFooter>
        </DialogContent>
      </Dialog>
      </div>
  );
};

export default WP_StageDetailPage;
