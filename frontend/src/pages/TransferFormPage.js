import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite, siteLabel, useTransferTargets } from '../context/SiteContext';
import { inventoryAPI } from '../services/api';
import { ArrowLeft, ArrowLeftRight, Plus, Trash2, Loader2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import { SmartItemSelector, StockUnitSelect, useSiteStock } from '../components/SmartSelectors';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { todayIST } from '../utils/istDate';

const TransferFormPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const targets = useTransferTargets();
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState({
    transfer_date: todayIST(), 
    from_site_id: '', 
    to_site_id: '', 
    remarks: '',
    items: [{ item_id: '', item_name: '', unit: '', quantity: 0 }]
  });
  const positions = useSiteStock(form.from_site_id);

  // Handle item selection with smart auto-fill
  const handleItemSelect = (index, item) => {
    const lines = [...form.items];
    if (item) {
      lines[index].item_id = item.id;
      lines[index].item_name = item.name;
      lines[index].unit = '';
    } else {
      lines[index] = { item_id: '', item_name: '', unit: '', quantity: 0 };
    }
    setForm({ ...form, items: lines });
  };

  const handleLineChange = (i, field, value) => {
    const lines = [...form.items];
    lines[i][field] = value;
    setForm({ ...form, items: lines });
  };

  const addLine = () => setForm({ 
    ...form, 
    items: [...form.items, { item_id: '', item_name: '', unit: '', quantity: 0 }] 
  });

  const removeLine = (i) => { 
    if (form.items.length > 1) {
      setForm({ ...form, items: form.items.filter((_, idx) => idx !== i) }); 
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.from_site_id || !form.to_site_id) { toast.error('Select both sites'); return; }
    if (form.from_site_id === form.to_site_id) { toast.error('Source and destination must differ'); return; }
    if (!form.items.some(i => i.item_name && i.quantity > 0)) { toast.error('Add at least one item'); return; }
    setLoading(true);
    try { 
      const result = await inventoryAPI.createTransfer(form);
      toast.success('Transfer request created! Pending approval.'); 
      navigate(`/site-transfers/${result.data.transfer.id}`);
    }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setLoading(false); }
  };

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f0fdfa 0%,#ccfbf1 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/inventory')}>
          <ArrowLeft className="w-5 h-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Stock Transfer</h1>
          <p className="text-slate-500">Transfer materials between sites</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Transfer Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="space-y-2">
              <Label>Date *</Label>
              <Input 
                type="date" 
                value={form.transfer_date} 
                onChange={(e) => setForm({ ...form, transfer_date: e.target.value })} 
                className="input-glossy" 
                required 
              />
            </div>

            <div className="space-y-2">
              <Label>From Site *</Label>
              <Select value={form.from_site_id} onValueChange={(v) => setForm({ ...form, from_site_id: v })}>
                <SelectTrigger data-testid="transfer-from"><SelectValue placeholder="Source site" /></SelectTrigger>
                <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{siteLabel(s)}</SelectItem>)}</SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>To Site *</Label>
              <Select value={form.to_site_id} onValueChange={(v) => setForm({ ...form, to_site_id: v })}>
                <SelectTrigger data-testid="transfer-to"><SelectValue placeholder="Destination site" /></SelectTrigger>
                <SelectContent>
                  {targets.filter(s => s.id !== form.from_site_id).map(s => (
                    <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        </div>

        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-slate-800">Items to Transfer</h2>
            <Button type="button" variant="outline" size="sm" onClick={addLine}>
              <Plus className="w-4 h-4 mr-2" />Add Item
            </Button>
          </div>

          <div className="space-y-4">
            {form.items.map((line, i) => (
              <div key={i} className="p-4 bg-slate-50 rounded-xl">
                <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
                  {/* Item Selector */}
                  <div className="md:col-span-5 space-y-2">
                    <Label>Item *</Label>
                    <SmartItemSelector
                      value={line.item_id}
                      initialLabel={line.item_name}
                      allowCreate={false}
                      onChange={(id) => handleLineChange(i, 'item_id', id)}
                      onItemSelect={(item) => handleItemSelect(i, item)}
                      siteId={form.from_site_id}
                      kind="material"
                      placeholder="Item chuniye..."
                      testId={`transfer-item-${i}`}
                    />
                  </div>

                  {/* Unit Selector */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Unit</Label>
                    <StockUnitSelect
                      value={line.unit}
                      onChange={(val) => handleLineChange(i, 'unit', val)}
                      itemId={line.item_id}
                      positions={positions}
                      testId={`transfer-unit-${i}`}
                    />
                  </div>

                  {/* Quantity */}
                  <div className="md:col-span-3 space-y-2">
                    <Label>Quantity *</Label>
                    <Input 
                      type="number" 
                      step="0.01" 
                      value={line.quantity} 
                      onChange={(e) => handleLineChange(i, 'quantity', e.target.value)} 
                      data-testid={`transfer-qty-${i}`}
                    />
                  </div>

                  {/* Delete */}
                  <div className="md:col-span-2 flex items-end justify-end">
                    {form.items.length > 1 && (
                      <Button type="button" variant="ghost" size="sm" onClick={() => removeLine(i)} className="text-red-500">
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card p-6">
          <Label>Remarks</Label>
          <Textarea 
            value={form.remarks} 
            onChange={(e) => setForm({ ...form, remarks: e.target.value })} 
            rows={2} 
            className="mt-2" 
            placeholder="Reason for transfer..."
          />
        </div>

        <div className="flex justify-end gap-4">
          <Button type="button" variant="outline" onClick={() => navigate('/inventory')}>Cancel</Button>
          <Button type="submit" className="btn-glossy-primary" disabled={loading} data-testid="submit-transfer">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><ArrowLeftRight className="w-5 h-5 mr-2" />Create Transfer</>}
          </Button>
        </div>
      </form>
      </div>
    </div>
  );
};

export default TransferFormPage;
