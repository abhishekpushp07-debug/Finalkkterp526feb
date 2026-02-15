import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { inventoryAPI, itemAPI } from '../services/api';
import { ArrowLeft, ClipboardCheck, Plus, Trash2, Loader2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';

const AdjustmentFormPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [loading, setLoading] = useState(false);
  const [masterItems, setMasterItems] = useState([]);
  const [form, setForm] = useState({
    adjustment_date: new Date().toISOString().split('T')[0], site_id: '', adjustment_type: 'increase', remarks: '',
    items: [{ item_id: '', item_name: '', unit: 'nos', quantity: 0, reason: '' }]
  });

  useEffect(() => { itemAPI.getItems().then(r => setMasterItems(r.data.items || [])); }, []);

  const handleLineChange = (i, field, value) => {
    const lines = [...form.items];
    lines[i][field] = value;
    if (field === 'item_id' && value) { const it = masterItems.find(x => x.id === value); if (it) { lines[i].item_name = it.name; lines[i].unit = it.unit; } }
    setForm({ ...form, items: lines });
  };

  const addLine = () => setForm({ ...form, items: [...form.items, { item_id: '', item_name: '', unit: 'nos', quantity: 0, reason: '' }] });
  const removeLine = (i) => { if (form.items.length > 1) setForm({ ...form, items: form.items.filter((_, idx) => idx !== i) }); };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.site_id) { toast.error('Select a site'); return; }
    setLoading(true);
    try { await inventoryAPI.createAdjustment(form); toast.success('Adjustment recorded!'); navigate('/inventory'); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setLoading(false); }
  };

  return (
    <div className="space-y-6 animate-slide-in max-w-4xl">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/inventory')}><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-2xl font-bold text-slate-800">Stock Adjustment</h1><p className="text-slate-500">Physical count reconciliation</p></div>
      </div>
      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="glass-card p-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="space-y-2"><Label>Date *</Label><Input type="date" value={form.adjustment_date} onChange={(e) => setForm({ ...form, adjustment_date: e.target.value })} className="input-glossy" required /></div>
            <div className="space-y-2"><Label>Site *</Label>
              <Select value={form.site_id} onValueChange={(v) => setForm({ ...form, site_id: v })}><SelectTrigger data-testid="adj-site"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
              </Select></div>
            <div className="space-y-2"><Label>Type *</Label>
              <Select value={form.adjustment_type} onValueChange={(v) => setForm({ ...form, adjustment_type: v })}>
                <SelectTrigger data-testid="adj-type"><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="increase">Increase (Found Extra)</SelectItem><SelectItem value="decrease">Decrease (Shortage)</SelectItem></SelectContent>
              </Select></div>
          </div>
        </div>
        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4"><h2 className="text-lg font-semibold text-slate-800">Items</h2><Button type="button" variant="outline" size="sm" onClick={addLine}><Plus className="w-4 h-4 mr-2" />Add</Button></div>
          <div className="space-y-3">
            {form.items.map((line, i) => (
              <div key={i} className="p-4 bg-slate-50 rounded-xl grid grid-cols-1 md:grid-cols-5 gap-4 items-end">
                <div className="md:col-span-2 space-y-2"><Label>Item</Label>
                  <Select value={line.item_id || "custom"} onValueChange={(v) => handleLineChange(i, 'item_id', v === "custom" ? "" : v)}>
                    <SelectTrigger><SelectValue placeholder="Select" /></SelectTrigger>
                    <SelectContent><SelectItem value="custom">-- Custom --</SelectItem>{masterItems.map(it => <SelectItem key={it.id} value={it.id}>{it.name}</SelectItem>)}</SelectContent>
                  </Select>
                  {!line.item_id && <Input value={line.item_name} onChange={(e) => handleLineChange(i, 'item_name', e.target.value)} placeholder="Name" className="mt-1" />}
                </div>
                <div className="space-y-2"><Label>Qty *</Label><Input type="number" step="0.01" value={line.quantity} onChange={(e) => handleLineChange(i, 'quantity', e.target.value)} /></div>
                <div className="space-y-2"><Label>Reason</Label><Input value={line.reason} onChange={(e) => handleLineChange(i, 'reason', e.target.value)} placeholder="Reason" /></div>
                <div>{form.items.length > 1 && <Button type="button" variant="ghost" size="sm" onClick={() => removeLine(i)} className="text-red-500"><Trash2 className="w-4 h-4" /></Button>}</div>
              </div>
            ))}
          </div>
        </div>
        <div className="glass-card p-6"><Label>Remarks</Label><Textarea value={form.remarks} onChange={(e) => setForm({ ...form, remarks: e.target.value })} rows={2} className="mt-2" /></div>
        <div className="flex justify-end gap-4">
          <Button type="button" variant="outline" onClick={() => navigate('/inventory')}>Cancel</Button>
          <Button type="submit" className="btn-glossy-accent" disabled={loading} data-testid="submit-adjustment">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><ClipboardCheck className="w-5 h-5 mr-2" />Record Adjustment</>}
          </Button>
        </div>
      </form>
    </div>
  );
};

export default AdjustmentFormPage;
