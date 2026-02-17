import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { ArrowLeft, Loader2, Save, Calculator, Target } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import axios from 'axios';
const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const WP_MaterialPlanningPage = () => {
  const { siteId } = useParams();
  const navigate = useNavigate();
  const [stages, setStages] = useState([]);
  const [stageId, setStageId] = useState('');
  const [monthIdx, setMonthIdx] = useState(1);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.get(`/api/work-programme/sites/${siteId}/stages`).then(r => setStages(r.data.stages || [])).catch(() => {});
  }, [siteId]);

  const loadMaterials = async () => {
    if (!stageId) return;
    setLoading(true);
    try { const r = await api.get(`/api/work-programme/stages/${stageId}/materials/${monthIdx}`); setData(r.data); }
    catch (Exception) { toast.error('Failed'); }
    finally { setLoading(false); }
  };

  useEffect(() => { if (stageId) loadMaterials(); }, [stageId, monthIdx]);

  const autoCalc = async () => {
    try { const r = await api.post(`/api/work-programme/stages/${stageId}/materials/${monthIdx}/auto-calculate`); toast.success(r.data.message); loadMaterials(); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };

  // Merge expected + target + achieved into unified rows per BOQ item
  const mergedRows = () => {
    if (!data) return [];
    const map = {};
    for (const b of data.boq_items || []) { map[b.id] = { boq_id: b.id, item_name: b.item_name, unit: b.unit, boq_qty: b.quantity, boq_cost: b.total_cost, exp_qty: 0, exp_cost: 0, tgt_qty: 0, tgt_cost: 0, ach_qty: 0, ach_cost: 0, var_exp: 0, var_tgt: 0 }; }
    for (const e of data.expected || []) { if (map[e.boq_item_id]) { map[e.boq_item_id].exp_qty = e.expected_qty; map[e.boq_item_id].exp_cost = e.expected_cost; } }
    for (const t of data.targets || []) { if (map[t.boq_item_id]) { map[t.boq_item_id].tgt_qty = t.target_qty; map[t.boq_item_id].tgt_cost = t.target_cost; } }
    for (const a of data.achieved || []) { if (map[a.boq_item_id]) { map[a.boq_item_id].ach_qty = a.achieved_qty; map[a.boq_item_id].ach_cost = a.achieved_cost; map[a.boq_item_id].var_exp = a.variance_from_expected; map[a.boq_item_id].var_tgt = a.variance_from_target; } }
    return Object.values(map);
  };

  const rows = mergedRows();

  return (
    <div className="space-y-4 animate-slide-in max-w-6xl" data-testid="wp-materials">
      <div className="flex items-center gap-3 page-header">
        <Button variant="ghost" onClick={() => navigate('/work-programme')}><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-xl font-bold text-slate-900">Material Planning</h1><p className="text-sm text-slate-500">Expected / Target / Achieved per stage-month</p></div>
      </div>
      <div className="flex flex-wrap gap-3 items-end">
        <div><label className="text-xs text-slate-500">Stage</label>
          <Select value={stageId} onValueChange={setStageId}><SelectTrigger className="w-48"><SelectValue placeholder="Select stage" /></SelectTrigger>
            <SelectContent>{stages.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent></Select></div>
        <div><label className="text-xs text-slate-500">Month</label>
          <Input type="number" value={monthIdx} onChange={e => setMonthIdx(Math.max(1, parseInt(e.target.value)||1))} className="w-20" min={1} max={36} /></div>
        <Button variant="outline" onClick={autoCalc} disabled={!stageId}><Calculator className="w-4 h-4 mr-1" />Auto-Calculate</Button>
      </div>
      {loading && <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div>}
      {!loading && stageId && (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-800 text-white text-xs">
                <tr><th className="p-2 text-left">Item</th><th className="p-2">Unit</th><th className="p-2 text-right">BOQ Total</th>
                  <th className="p-2 text-right bg-blue-900">Expected</th><th className="p-2 text-right bg-amber-900">Target</th>
                  <th className="p-2 text-right bg-emerald-900">Achieved</th><th className="p-2 text-right">Var (Exp)</th><th className="p-2 text-right">Var (Tgt)</th></tr>
              </thead>
              <tbody>
                {rows.map(r => (
                  <tr key={r.boq_id} className="border-b border-slate-50">
                    <td className="p-2 font-medium">{r.item_name}</td><td className="p-2 text-center text-slate-500">{r.unit}</td>
                    <td className="p-2 text-right text-slate-500">{r.boq_qty}</td>
                    <td className="p-2 text-right font-medium text-blue-700">{r.exp_qty || '-'}</td>
                    <td className="p-2 text-right font-medium text-amber-700">{r.tgt_qty || '-'}</td>
                    <td className="p-2 text-right font-bold text-emerald-700">{r.ach_qty || '-'}</td>
                    <td className={`p-2 text-right ${r.var_exp < 0 ? 'text-red-600' : 'text-emerald-600'}`}>{r.var_exp ? r.var_exp.toFixed(1) : '-'}</td>
                    <td className={`p-2 text-right ${r.var_tgt < 0 ? 'text-red-600' : 'text-emerald-600'}`}>{r.var_tgt ? r.var_tgt.toFixed(1) : '-'}</td>
                  </tr>
                ))}
                {rows.length === 0 && <tr><td colSpan={8} className="p-8 text-center text-slate-400">No BOQ items. Add items in BOQ Management first.</td></tr>}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
export default WP_MaterialPlanningPage;
