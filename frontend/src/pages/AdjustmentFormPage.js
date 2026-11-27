import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { inventoryAPI } from '../services/api';
import { ArrowLeft, ClipboardCheck, Plus, Trash2, Loader2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { SmartItemSelector, SmartUnitSelector, StockUnitSelect, useSiteStock } from '../components/SmartSelectors';
import { toast } from 'sonner';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { todayIST } from '../utils/istDate';

const AdjustmentFormPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState({
    adjustment_date: todayIST(), site_id: '', adjustment_type: 'increase', remarks: '',
    items: [{ item_id: '', item_name: '', unit: '', quantity: 0, reason: '' }]
  });
  const positions = useSiteStock(form.site_id);
  const shortage = form.adjustment_type === 'decrease';

  const handleLineChange = (i, field, value) => setForm(prev => ({ ...prev, items: prev.items.map((line, idx) => idx === i ? { ...line, [field]: value } : line) }));
  const handleItemSelect = (i, item) => setForm(prev => ({ ...prev, items: prev.items.map((line, idx) => idx === i
    ? { ...line, item_id: item?.id || '', item_name: item?.name || '', unit: '' } : line) }));

  const addLine = () => setForm({ ...form, items: [...form.items, { item_id: '', item_name: '', unit: '', quantity: 0, reason: '' }] });
  const removeLine = (i) => { if (form.items.length > 1) setForm({ ...form, items: form.items.filter((_, idx) => idx !== i) }); };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.site_id) { toast.error('Select a site'); return; }
    const badLine = form.items.findIndex(line => !line.item_id || !line.unit || !(parseFloat(line.quantity) > 0));
    if (badLine >= 0) { toast.error(`Line ${badLine + 1}: item, unit aur quantity teeno bhariye`); return; }
    setLoading(true);
    try { await inventoryAPI.createAdjustment(form); toast.success('Adjustment recorded!'); navigate('/inventory'); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setLoading(false); }
  };

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6">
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
                <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{siteLabel(s)}</SelectItem>)}</SelectContent>
              </Select></div>
            <div className="space-y-2"><Label>Type *</Label>
              <Select value={form.adjustment_type} onValueChange={(v) => setForm({ ...form, adjustment_type: v, items: form.items.map(line => ({ ...line, unit: '' })) })}>
                <SelectTrigger data-testid="adj-type"><SelectValue /></SelectTrigger>
                <SelectContent><SelectItem value="increase">Increase (Found Extra)</SelectItem><SelectItem value="decrease">Decrease (Shortage)</SelectItem></SelectContent>
              </Select></div>
          </div>
        </div>
        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4"><h2 className="text-lg font-semibold text-slate-800">Items</h2><Button type="button" variant="outline" size="sm" onClick={addLine}><Plus className="w-4 h-4 mr-2" />Add</Button></div>
          <div className="space-y-3">
            {form.items.map((line, i) => (
              <div key={i} className="p-4 bg-slate-50 rounded-xl grid grid-cols-1 md:grid-cols-6 gap-4 items-end">
                <div className="md:col-span-2 space-y-2"><Label>Item *</Label>
                  <SmartItemSelector value={line.item_id} initialLabel={line.item_name} onChange={(id) => handleLineChange(i, 'item_id', id || '')}
                    onItemSelect={(item) => handleItemSelect(i, item)} siteId={form.site_id} kind="material" placeholder="Item chuniye..." testId={`adj-item-${i}`} />
                </div>
                <div className="space-y-2"><Label>Unit *</Label>
                  {shortage
                    ? <StockUnitSelect value={line.unit} onChange={(v) => handleLineChange(i, 'unit', v)} itemId={line.item_id} positions={positions} testId={`adj-unit-${i}`} />
                    : <SmartUnitSelector value={line.unit} onChange={(v) => handleLineChange(i, 'unit', v)} itemId={line.item_id} strict testId={`adj-unit-${i}`} />}
                </div>
                <div className="space-y-2"><Label>Qty *</Label><Input type="number" step="0.01" value={line.quantity} onChange={(e) => handleLineChange(i, 'quantity', e.target.value)} data-testid={`adj-qty-${i}`} /></div>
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
    </div>
  );
};

export default AdjustmentFormPage;
