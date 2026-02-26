import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { ArrowLeft, Loader2, Save, Calculator, Target, Search, RefreshCw, Plus, Trash2, X } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

// Reusable ItemPicker — searchable dropdown from ERP Item Master
const ItemPicker = ({ value, onSelect, placeholder = "Search item..." }) => {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedLabel, setSelectedLabel] = useState('');

  const search = useCallback(async (q) => {
    setLoading(true);
    try {
      const params = { limit: 30 };
      if (q) params.search = q;
      const r = await api.get('/api/masters/smart/items', { params });
      setItems(r.data?.items || []);
    } catch { setItems([]); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => {
    if (open) search(query);
  }, [open]);

  useEffect(() => {
    const t = setTimeout(() => { if (open) search(query); }, 300);
    return () => clearTimeout(t);
  }, [query]);

  useEffect(() => {
    if (value && !selectedLabel) {
      // Resolve label
      api.get(`/api/masters/smart/items?search=${value}&limit=5`).then(r => {
        const found = (r.data?.items || []).find(i => i.id === value);
        if (found) setSelectedLabel(`${found.name} (${found.unit || 'nos'})`);
      }).catch(() => {});
    }
  }, [value]);

  const handleSelect = (item) => {
    onSelect(item);
    setSelectedLabel(`${item.name} (${item.unit || 'nos'})`);
    setOpen(false);
    setQuery('');
  };

  return (
    <div className="relative">
      <button type="button" onClick={() => setOpen(!open)}
        className="flex h-9 w-full items-center justify-between rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm focus:outline-none focus:ring-1 focus:ring-ring text-left">
        <span className={`truncate ${value ? 'text-slate-800' : 'text-muted-foreground'}`}>
          {value ? selectedLabel || value : placeholder}
        </span>
        <Search className="h-3.5 w-3.5 text-muted-foreground shrink-0 ml-2" />
      </button>
      {open && (
        <div className="absolute z-[9999] mt-1 w-full min-w-[200px] rounded-md border bg-white shadow-lg"
          style={{zIndex: 9999}}>
          <div className="p-2 border-b">
            <div className="relative">
              <Search className="absolute left-2 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
              <input type="text" className="w-full h-7 pl-7 pr-2 text-xs border rounded-sm focus:outline-none focus:ring-1 focus:ring-ring"
                placeholder="Type to search..." value={query} onChange={e => setQuery(e.target.value)}
                autoFocus onKeyDown={e => e.key === 'Escape' && setOpen(false)} />
            </div>
          </div>
          <div className="max-h-[200px] overflow-y-auto p-1">
            {loading ? <div className="py-3 text-center"><Loader2 className="h-4 w-4 animate-spin mx-auto" /></div>
            : items.length === 0 ? <div className="py-3 text-center text-xs text-muted-foreground">No items found</div>
            : items.map(item => (
              <button key={item.id} type="button"
                className="w-full text-left px-2 py-1.5 rounded-sm text-sm hover:bg-accent flex items-center justify-between"
                onClick={() => handleSelect(item)}>
                <span className="truncate">{item.name}</span>
                <span className="text-xs text-muted-foreground ml-2 shrink-0">{item.unit || 'nos'}</span>
              </button>
            ))}
          </div>
          <div className="border-t p-1">
            <button type="button" className="w-full text-xs text-muted-foreground py-1 hover:text-destructive" onClick={() => setOpen(false)}>Close</button>
          </div>
        </div>
      )}
    </div>
  );
};


const WP_MaterialPlanningPage = () => {
  const { siteId } = useParams();
  const navigate = useNavigate();
  const [stages, setStages] = useState([]);
  const [stageId, setStageId] = useState('');
  const [materials, setMaterials] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [showAdd, setShowAdd] = useState(false);
  const [newItem, setNewItem] = useState({ item_id: '', item_name: '', uom: 'nos', expected_qty: 0, expected_rate: 0, target_qty: 0, target_rate: 0 });

  useEffect(() => {
    api.get(`/api/work-programme/stages?site_id=${siteId}`).then(r => setStages(r.data.stages || [])).catch(() => {});
  }, [siteId]);

  const loadMaterials = useCallback(async () => {
    if (!stageId) return;
    setLoading(true);
    try {
      const r = await api.get(`/api/work-programme/stages/${stageId}/materials`);
      setMaterials(r.data.materials || []);
    } catch { toast.error('Failed to load materials'); }
    finally { setLoading(false); }
  }, [stageId]);

  useEffect(() => { if (stageId) loadMaterials(); }, [stageId, loadMaterials]);

  const handleAddMaterial = async () => {
    if (!newItem.item_id) { toast.error('Select an item from dropdown'); return; }
    try {
      await api.post(`/api/work-programme/stages/${stageId}/materials`, {
        item_id: newItem.item_id, item_name: newItem.item_name, uom: newItem.uom,
        planned_qty: newItem.expected_qty, planned_amt: newItem.expected_qty * newItem.expected_rate,
        target_qty: newItem.target_qty, target_amt: newItem.target_qty * newItem.target_rate,
      });
      toast.success('Material added');
      setShowAdd(false);
      setNewItem({ item_id: '', item_name: '', uom: 'nos', expected_qty: 0, expected_rate: 0, target_qty: 0, target_rate: 0 });
      loadMaterials();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to add'); }
  };

  const handleDelete = async (materialId) => {
    await api.delete(`/api/work-programme/stages/${stageId}/materials/${materialId}`);
    toast.success('Removed');
    loadMaterials();
  };

  const refreshAchieved = async (item) => {
    try {
      // Get site achieved suggestion
      const [qtyRes, rateRes] = await Promise.all([
        api.get(`/api/work-programme/helpers/site-achieved-suggestion?site_id=${siteId}&item_id=${item.item_id}`).catch(() => ({ data: {} })),
        api.get(`/api/work-programme/helpers/latest-rate?item_id=${item.item_id}&site_id=${siteId}`).catch(() => ({ data: {} })),
      ]);
      const qty = qtyRes.data?.suggested_qty || 0;
      const rate = rateRes.data?.rate || 0;
      const source = rateRes.data?.rate_source || 'none';
      toast.success(`Auto-fill: ${qty} qty @ ${rate}/unit (${source})`);
      // Update via manual executed
      if (qty > 0 || rate > 0) {
        await api.post('/api/work-programme/materials/manual-executed', {
          stage_id: stageId, item_id: item.item_id, item_name: item.item_name,
          uom: item.uom, executed_qty: qty, executed_amt: qty * rate,
        });
        loadMaterials();
      }
    } catch (e) { toast.error('Failed to auto-fill'); }
  };

  const handleItemSelect = (item) => {
    setNewItem(prev => ({
      ...prev, item_id: item.id, item_name: item.name, uom: item.unit || 'nos',
    }));
    // Auto-fetch rate
    api.get(`/api/work-programme/helpers/latest-rate?item_id=${item.id}&site_id=${siteId}`).then(r => {
      if (r.data?.rate) {
        setNewItem(prev => ({
          ...prev, expected_rate: r.data.rate, target_rate: r.data.rate,
        }));
        toast.info(`Rate: ${r.data.rate} (${r.data.rate_source})`);
      }
    }).catch(() => {});
  };

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f5f3ff 0%,#ede9fe 50%,#f8fafc 100%)' }} data-testid="wp-materials">
      <div className="flex items-center gap-3 page-header">
        <Button variant="ghost" onClick={() => navigate('/work-programme')}><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-xl font-bold text-slate-900">Material Estimation</h1>
          <p className="text-sm text-slate-500">Expected / Target / Achieved — items from database only</p></div>
      </div>

      <div className="flex flex-wrap gap-3 items-end">
        <div><label className="text-xs text-slate-500">Stage</label>
          <Select value={stageId} onValueChange={setStageId}><SelectTrigger className="w-56"><SelectValue placeholder="Select stage" /></SelectTrigger>
            <SelectContent>{stages.map(s => <SelectItem key={s.id} value={s.id}>{s.stage_name}</SelectItem>)}</SelectContent></Select></div>
        {stageId && <Button variant="outline" onClick={() => setShowAdd(true)}><Plus className="w-4 h-4 mr-1" />Add Material</Button>}
      </div>

      {loading && <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div>}

      {!loading && stageId && (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-800 text-white text-xs">
                <tr>
                  <th className="p-2 text-left">Item (from DB)</th>
                  <th className="p-2">UOM</th>
                  <th className="p-2 text-right bg-blue-900">Exp Qty</th>
                  <th className="p-2 text-right bg-blue-900">Exp Amt</th>
                  <th className="p-2 text-right bg-amber-900">Tgt Qty</th>
                  <th className="p-2 text-right bg-amber-900">Tgt Amt</th>
                  <th className="p-2 text-right bg-emerald-900">Ach Qty</th>
                  <th className="p-2 text-right bg-emerald-900">Ach Amt</th>
                  <th className="p-2 text-right">Var Qty</th>
                  <th className="p-2 text-right">Var Amt</th>
                  <th className="p-2 text-center">Status</th>
                  <th className="p-2"></th>
                </tr>
              </thead>
              <tbody>
                {materials.map(m => {
                  const varQty = m.variance_qty || (m.executed_qty - m.target_qty);
                  const varAmt = m.variance_amt || (m.executed_amt - m.target_amt);
                  return (
                    <tr key={m.id} className="border-b border-slate-50 hover:bg-slate-50/50">
                      <td className="p-2 font-medium text-slate-800">
                        {m.item_name}
                        {!m.item_id && <span className="ml-1 text-[10px] text-red-500 bg-red-50 px-1 rounded">unmapped</span>}
                      </td>
                      <td className="p-2 text-center text-slate-500 text-xs">{m.uom}</td>
                      <td className="p-2 text-right text-blue-700">{m.planned_qty || '-'}</td>
                      <td className="p-2 text-right text-blue-600 text-xs">{m.planned_amt ? formatCurrency(m.planned_amt) : '-'}</td>
                      <td className="p-2 text-right text-amber-700 font-medium">{m.target_qty || '-'}</td>
                      <td className="p-2 text-right text-amber-600 text-xs">{m.target_amt ? formatCurrency(m.target_amt) : '-'}</td>
                      <td className="p-2 text-right text-emerald-700 font-bold">{m.executed_qty || '-'}</td>
                      <td className="p-2 text-right text-emerald-600 text-xs font-bold">{m.executed_amt ? formatCurrency(m.executed_amt) : '-'}</td>
                      <td className={`p-2 text-right font-bold text-xs ${varQty < 0 ? 'text-red-600' : varQty > 0 ? 'text-emerald-600' : 'text-slate-400'}`}>
                        {varQty ? varQty.toFixed(1) : '-'}
                      </td>
                      <td className={`p-2 text-right font-bold text-xs ${varAmt < 0 ? 'text-red-600' : varAmt > 0 ? 'text-emerald-600' : 'text-slate-400'}`}>
                        {varAmt ? formatCurrency(Math.abs(varAmt)) : '-'}
                        {varAmt !== 0 && <span className="text-[9px]">{varAmt > 0 ? ' over' : ' under'}</span>}
                      </td>
                      <td className="p-2 text-center">
                        <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${
                          m.qty_status === 'Excess' ? 'bg-amber-100 text-amber-700' :
                          m.qty_status === 'Short' ? 'bg-red-100 text-red-700' : 'bg-emerald-100 text-emerald-700'
                        }`}>{m.qty_status || 'OK'}</span>
                      </td>
                      <td className="p-2 flex gap-1">
                        <button onClick={() => refreshAchieved(m)} className="p-1 text-slate-400 hover:text-blue-600" title="Auto-fill achieved from site">
                          <RefreshCw className="w-3.5 h-3.5" />
                        </button>
                        <button onClick={() => handleDelete(m.id)} className="p-1 text-slate-400 hover:text-red-500">
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
                {materials.length === 0 && <tr><td colSpan={11} className="p-8 text-center text-slate-400">No materials. Click "Add Material" to start.</td></tr>}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Add Material Dialog */}
      <Dialog open={showAdd} onOpenChange={setShowAdd}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader><DialogTitle>Add Material (from Item Master)</DialogTitle></DialogHeader>
          <div className="space-y-4">
            <div>
              <label className="text-sm font-medium">Item (search database)</label>
              <ItemPicker value={newItem.item_id} onSelect={handleItemSelect} placeholder="Search item from database..." />
              {newItem.item_id && <p className="text-xs text-emerald-600 mt-1">Selected: {newItem.item_name} ({newItem.uom})</p>}
              {!newItem.item_id && <p className="text-xs text-slate-400 mt-1">Must select from dropdown — no free text</p>}
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div><label className="text-xs text-slate-500">UOM (auto)</label>
                <Input value={newItem.uom} readOnly className="bg-slate-50" /></div>
            </div>
            <div className="border-t pt-3">
              <p className="text-xs font-medium text-blue-700 mb-2">Expected</p>
              <div className="grid grid-cols-3 gap-2">
                <div><label className="text-[10px]">Qty</label><Input type="number" value={newItem.expected_qty || ''} onChange={e => setNewItem(p => ({...p, expected_qty: parseFloat(e.target.value)||0}))} /></div>
                <div><label className="text-[10px]">Rate</label><Input type="number" value={newItem.expected_rate || ''} onChange={e => setNewItem(p => ({...p, expected_rate: parseFloat(e.target.value)||0}))} /></div>
                <div><label className="text-[10px]">Amount</label><Input value={formatCurrency(newItem.expected_qty * newItem.expected_rate)} readOnly className="bg-slate-50" /></div>
              </div>
            </div>
            <div className="border-t pt-3">
              <p className="text-xs font-medium text-amber-700 mb-2">Target</p>
              <div className="grid grid-cols-3 gap-2">
                <div><label className="text-[10px]">Qty</label><Input type="number" value={newItem.target_qty || ''} onChange={e => setNewItem(p => ({...p, target_qty: parseFloat(e.target.value)||0}))} /></div>
                <div><label className="text-[10px]">Rate</label><Input type="number" value={newItem.target_rate || ''} onChange={e => setNewItem(p => ({...p, target_rate: parseFloat(e.target.value)||0}))} /></div>
                <div><label className="text-[10px]">Amount</label><Input value={formatCurrency(newItem.target_qty * newItem.target_rate)} readOnly className="bg-slate-50" /></div>
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowAdd(false)}>Cancel</Button>
            <Button onClick={handleAddMaterial} disabled={!newItem.item_id} className="bg-violet-600 hover:bg-violet-700">
              {!newItem.item_id ? 'Select item first' : 'Add Material'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};
export default WP_MaterialPlanningPage;
