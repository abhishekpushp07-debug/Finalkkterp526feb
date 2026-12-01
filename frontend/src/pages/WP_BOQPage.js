import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { formatCurrency, formatRate } from '../services/api';
import { ArrowLeft, Plus, Loader2, Package, Lock, ChevronDown, ChevronRight, Trash2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { SmartItemSelector, SmartUnitSelector } from '../components/SmartSelectors';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const WP_BOQPage = () => {
  const { siteId } = useParams();
  const navigate = useNavigate();
  const [stages, setStages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState({});
  const [boqData, setBoqData] = useState({});
  const [showAdd, setShowAdd] = useState(null);
  const [form, setForm] = useState({ item_id: '', item_name: '', unit: '', quantity: 0, unit_cost: 0, category: 'structural' });

  useEffect(() => {
    (async () => {
      setLoading(true);
      try {
        const r = await api.get(`/api/work-programme/sites/${siteId}/stages`);
        setStages(r.data.stages || []);
        const bd = {};
        for (const s of r.data.stages || []) {
          const br = await api.get(`/api/work-programme/stages/${s.id}/materials`);
          bd[s.id] = br.data;
        }
        setBoqData(bd);
      } catch (Exception) { toast.error('Failed to load'); }
      setLoading(false);
    })();
  }, [siteId]);

  const addItem = async () => {
    try {
      await api.post(`/api/work-programme/stages/${showAdd}/materials`, {
        item_id: form.item_id, item_name: form.item_name, uom: form.unit,
        planned_qty: form.quantity, planned_amt: form.quantity * form.unit_cost,
        target_qty: form.quantity, target_amt: form.quantity * form.unit_cost,
      });
    } catch (e) { toast.error(e.response?.data?.detail || 'BOQ item nahi juda'); return; }
    toast.success('Added');
    const br = await api.get(`/api/work-programme/stages/${showAdd}/materials`);
    setBoqData(prev => ({ ...prev, [showAdd]: br.data }));
    setShowAdd(null); setForm({ item_id: '', item_name: '', unit: '', quantity: 0, unit_cost: 0, category: 'structural' });
  };

  const deleteItem = async (stageId, boqId) => {
    await api.delete(`/api/work-programme/stages/${stageId}/materials/${boqId}`);
    const br = await api.get(`/api/work-programme/stages/${stageId}/materials`);
    setBoqData(prev => ({ ...prev, [stageId]: br.data }));
    toast.success('Deleted');
  };

  // Money = sum of planned amounts (the API's `total` is a row count, never rupees).
  const stageValue = d => (d?.materials || d?.boq_items || []).reduce((sum, b) => sum + (Number(b.planned_amt) || 0), 0);
  const rateOf = b => (Number(b.planned_qty) ? Number(b.planned_amt || 0) / Number(b.planned_qty) : 0);
  const siteTotal = Object.values(boqData).reduce((sum, d) => sum + stageValue(d), 0);
  if (loading) return <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin" /></div>;

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f5f3ff 0%,#ede9fe 50%,#f8fafc 100%)' }} data-testid="wp-boq">
      <div className="flex items-center gap-3 page-header">
        <Button variant="ghost" onClick={() => navigate('/work-programme')}><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-xl font-bold text-slate-900">BOQ Management</h1><p className="text-sm text-slate-500" data-testid="boq-site-total">Total: {formatCurrency(siteTotal)}</p></div>
      </div>
      {stages.map(s => {
        const d = boqData[s.id] || { materials: [], boq_items: [], total_value: 0 };
        const items = d.materials || d.boq_items || [];
        const isExp = expanded[s.id];
        return (
          <div key={s.id} className="glass-card overflow-hidden">
            <button onClick={() => setExpanded(prev => ({...prev, [s.id]: !prev[s.id]}))} className="w-full flex items-center justify-between p-4 hover:bg-slate-50">
              <div className="flex items-center gap-3">
                {isExp ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                <span className="font-bold text-slate-800">{s.stage_name || s.name}</span>
                <span className="text-xs text-slate-500">{items.length} items</span>
              </div>
              <span className="font-bold text-violet-600" data-testid={`boq-stage-total-${s.id}`}>{formatCurrency(stageValue(d))}</span>
            </button>
            {isExp && (
              <div className="border-t">
                <table className="w-full text-sm">
                  <thead className="bg-slate-50"><tr><th className="p-2 text-left">Item</th><th className="p-2">Unit</th><th className="p-2 text-right">Qty</th><th className="p-2 text-right">Rate</th><th className="p-2 text-right">Total</th><th className="p-2"></th></tr></thead>
                  <tbody>
                    {items.map(b => (
                      <tr key={b.id} className="border-b border-slate-50">
                        <td className="p-2 font-medium">{b.item_name}</td><td className="p-2 text-center">{b.uom || b.unit}</td>
                        <td className="p-2 text-right">{b.planned_qty ?? b.quantity ?? 0}</td><td className="p-2 text-right">{formatRate(rateOf(b))}</td>
                        <td className="p-2 text-right font-bold">{formatCurrency(b.planned_amt || 0)}</td>
                        <td className="p-2"><button onClick={() => deleteItem(s.id, b.id)} className="text-slate-400 hover:text-red-500"><Trash2 className="w-3.5 h-3.5" /></button></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <div className="p-2 border-t"><Button size="sm" variant="outline" onClick={() => setShowAdd(s.id)}><Plus className="w-3 h-3 mr-1" />Add Item</Button></div>
              </div>
            )}
          </div>
        );
      })}
      <Dialog open={!!showAdd} onOpenChange={() => setShowAdd(null)}>
        <DialogContent><DialogHeader><DialogTitle>Add BOQ Item</DialogTitle></DialogHeader>
          <div className="space-y-3">
            <SmartItemSelector value={form.item_id} initialLabel={form.item_name} placeholder="Item khojiye ya naya jodiye..." testId="boq-item"
              onChange={id => setForm(f => ({ ...f, item_id: id || '' }))}
              onItemSelect={item => setForm(f => ({ ...f, item_name: item?.name || '', unit: item?.valid_units?.length === 1 ? item.valid_units[0].symbol : '' }))} />
            <div className="grid grid-cols-3 gap-2">
              <SmartUnitSelector value={form.unit} onChange={unit => setForm(f => ({ ...f, unit }))} itemId={form.item_id} strict testId="boq-unit" />
              <Input type="number" value={form.quantity||''} onChange={e => setForm({...form, quantity: parseFloat(e.target.value)||0})} placeholder="Qty" />
              <Input type="number" value={form.unit_cost||''} onChange={e => setForm({...form, unit_cost: parseFloat(e.target.value)||0})} placeholder="Rate" />
            </div>
          </div>
          <DialogFooter><Button variant="outline" onClick={() => setShowAdd(null)}>Cancel</Button><Button onClick={addItem} disabled={!form.item_id || !form.unit} data-testid="boq-add-submit">Add</Button></DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};
export default WP_BOQPage;
