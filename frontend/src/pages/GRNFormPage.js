import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { inventoryAPI, itemAPI, partyAPI } from '../services/api';
import { ArrowLeft, ArrowDownToLine, Plus, Trash2, Save, Loader2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';

const GRNFormPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [loading, setLoading] = useState(false);
  const [items, setItems] = useState([]);
  const [parties, setParties] = useState([]);
  const [form, setForm] = useState({
    grn_date: new Date().toISOString().split('T')[0], site_id: '', party_id: '', vehicle_no: '', remarks: '',
    items: [{ item_id: '', item_name: '', unit: 'nos', quantity: 0, rate: 0, amount: 0 }]
  });

  useEffect(() => {
    Promise.all([itemAPI.getItems(), partyAPI.getParties('supplier')]).then(([iRes, pRes]) => {
      setItems(iRes.data.items || []); setParties(pRes.data.parties || []);
    });
  }, []);

  const handleLineChange = (i, field, value) => {
    const lines = [...form.items];
    lines[i][field] = value;
    if (field === 'item_id' && value) {
      const item = items.find(x => x.id === value);
      if (item) { lines[i].item_name = item.name; lines[i].unit = item.unit; }
    }
    if (['quantity', 'rate'].includes(field)) {
      lines[i].amount = (parseFloat(lines[i].quantity) || 0) * (parseFloat(lines[i].rate) || 0);
    }
    setForm({ ...form, items: lines });
  };

  const addLine = () => setForm({ ...form, items: [...form.items, { item_id: '', item_name: '', unit: 'nos', quantity: 0, rate: 0, amount: 0 }] });
  const removeLine = (i) => { if (form.items.length > 1) setForm({ ...form, items: form.items.filter((_, idx) => idx !== i) }); };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.site_id) { toast.error('Select a site'); return; }
    if (!form.items.some(i => i.item_name && i.quantity > 0)) { toast.error('Add at least one item'); return; }
    setLoading(true);
    try {
      await inventoryAPI.createGRN(form);
      toast.success('GRN created! Stock updated.');
      navigate('/inventory');
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setLoading(false); }
  };

  const total = form.items.reduce((s, l) => s + (parseFloat(l.amount) || 0), 0);

  return (
    <div className="space-y-6 animate-slide-in max-w-4xl">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/inventory')}><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-2xl font-bold text-slate-800">Goods Received Note (GRN)</h1><p className="text-slate-500">Record incoming materials at site</p></div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Receipt Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2"><Label>Date *</Label><Input type="date" value={form.grn_date} onChange={(e) => setForm({ ...form, grn_date: e.target.value })} className="input-glossy" required data-testid="grn-date" /></div>
            <div className="space-y-2"><Label>Site *</Label>
              <Select value={form.site_id} onValueChange={(v) => setForm({ ...form, site_id: v })}><SelectTrigger data-testid="grn-site"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent>
              </Select></div>
            <div className="space-y-2"><Label>Supplier</Label>
              <Select value={form.party_id || "none"} onValueChange={(v) => setForm({ ...form, party_id: v === "none" ? "" : v })}><SelectTrigger data-testid="grn-party"><SelectValue placeholder="Select supplier" /></SelectTrigger>
                <SelectContent><SelectItem value="none">-- None --</SelectItem>{parties.map(p => <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>)}</SelectContent>
              </Select></div>
            <div className="space-y-2"><Label>Vehicle No</Label><Input value={form.vehicle_no} onChange={(e) => setForm({ ...form, vehicle_no: e.target.value })} placeholder="DL01AB1234" className="input-glossy" /></div>
          </div>
        </div>

        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4"><h2 className="text-lg font-semibold text-slate-800">Items Received</h2><Button type="button" variant="outline" size="sm" onClick={addLine}><Plus className="w-4 h-4 mr-2" />Add Item</Button></div>
          <div className="space-y-4">
            {form.items.map((line, i) => (
              <div key={i} className="p-4 bg-slate-50 rounded-xl">
                <div className="grid grid-cols-1 md:grid-cols-6 gap-4">
                  <div className="md:col-span-2 space-y-2"><Label>Item</Label>
                    <Select value={line.item_id || "custom"} onValueChange={(v) => handleLineChange(i, 'item_id', v === "custom" ? "" : v)}>
                      <SelectTrigger><SelectValue placeholder="Select or type" /></SelectTrigger>
                      <SelectContent><SelectItem value="custom">-- Custom --</SelectItem>{items.map(it => <SelectItem key={it.id} value={it.id}>{it.name}</SelectItem>)}</SelectContent>
                    </Select>
                    {!line.item_id && <Input value={line.item_name} onChange={(e) => handleLineChange(i, 'item_name', e.target.value)} placeholder="Item name" className="mt-1" />}
                  </div>
                  <div className="space-y-2"><Label>Unit</Label><Input value={line.unit} onChange={(e) => handleLineChange(i, 'unit', e.target.value)} /></div>
                  <div className="space-y-2"><Label>Qty *</Label><Input type="number" step="0.01" value={line.quantity} onChange={(e) => handleLineChange(i, 'quantity', e.target.value)} data-testid={`grn-qty-${i}`} /></div>
                  <div className="space-y-2"><Label>Rate</Label><Input type="number" step="0.01" value={line.rate} onChange={(e) => handleLineChange(i, 'rate', e.target.value)} /></div>
                  <div className="flex items-end justify-between">
                    <span className="text-lg font-bold text-slate-800">₹{(line.amount || 0).toLocaleString('en-IN')}</span>
                    {form.items.length > 1 && <Button type="button" variant="ghost" size="sm" onClick={() => removeLine(i)} className="text-red-500"><Trash2 className="w-4 h-4" /></Button>}
                  </div>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-4 pt-4 border-t flex justify-end"><div className="text-right"><span className="text-slate-500">Total</span><p className="text-2xl font-bold text-emerald-600">₹{total.toLocaleString('en-IN')}</p></div></div>
        </div>

        <div className="glass-card p-6"><Label>Remarks</Label><Textarea value={form.remarks} onChange={(e) => setForm({ ...form, remarks: e.target.value })} placeholder="Notes..." rows={2} className="mt-2" /></div>

        <div className="flex justify-end gap-4">
          <Button type="button" variant="outline" onClick={() => navigate('/inventory')}>Cancel</Button>
          <Button type="submit" className="btn-glossy-primary" disabled={loading} data-testid="submit-grn">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><ArrowDownToLine className="w-5 h-5 mr-2" />Receive Stock</>}
          </Button>
        </div>
      </form>
    </div>
  );
};

export default GRNFormPage;
