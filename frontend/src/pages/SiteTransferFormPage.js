import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { siteTransferAPI, itemAPI, formatCurrency } from '../services/api';
import {
  ArrowLeftRight, ArrowLeft, Plus, Trash2, Loader2, Save
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';

const SiteTransferFormPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [saving, setSaving] = useState(false);
  const [items, setItems] = useState([]);
  const [form, setForm] = useState({
    transfer_date: new Date().toISOString().slice(0, 10),
    source_site_id: '',
    destination_site_id: '',
    vehicle_no: '',
    remarks: '',
    line_items: [{ item_id: '', item_name: '', unit: 'nos', quantity: 0, rate: 0, amount: 0, wp_stage_id: '' }],
  });
  const [wpStages, setWpStages] = useState([]);

  // Fetch WP stages when RECEIVING site changes
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    const sid = form.destination_site_id;
    if (sid) {
      const tkn = localStorage.getItem('token');
      fetch(`${process.env.REACT_APP_BACKEND_URL}/api/work-programme/site-stages-dropdown/${sid}`, {headers: {'Authorization': `Bearer ${tkn}`}})
        .then(r => r.json()).then(d => setWpStages(d.stages || [])).catch(() => setWpStages([]));
    } else { setWpStages([]); }
  }, [form.destination_site_id]);

  useEffect(() => { itemAPI.getItems().then(r => setItems(r.data?.items || [])).catch(() => {}); }, []);

  const updateLineItem = (idx, field, val) => {
    const next = [...form.line_items];
    next[idx] = { ...next[idx], [field]: val };
    if (field === 'quantity' || field === 'rate') {
      next[idx].amount = (parseFloat(next[idx].quantity) || 0) * (parseFloat(next[idx].rate) || 0);
    }
    if (field === 'item_name') {
      const match = items.find(i => i.name === val);
      if (match) { next[idx].item_id = match.id; next[idx].unit = match.unit || 'nos'; }
    }
    setForm(f => ({ ...f, line_items: next }));
  };

  const addLine = () => setForm(f => ({ ...f, line_items: [...f.line_items, { item_id: '', item_name: '', unit: 'nos', quantity: 0, rate: 0, amount: 0 }] }));
  const removeLine = (idx) => { if (form.line_items.length > 1) setForm(f => ({ ...f, line_items: f.line_items.filter((_, i) => i !== idx) })); };

  const total = form.line_items.reduce((s, li) => s + (li.amount || 0), 0);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.source_site_id || !form.destination_site_id) { toast.error('Select both source and destination sites'); return; }
    if (form.source_site_id === form.destination_site_id) { toast.error('Source and destination cannot be the same'); return; }
    const validLines = form.line_items.filter(li => li.item_name && li.quantity > 0);
    if (!validLines.length) { toast.error('Add at least one item with quantity'); return; }
    setSaving(true);
    try {
      await siteTransferAPI.create({ ...form, line_items: validLines });
      toast.success('Transfer request created');
      navigate('/site-transfers');
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed to create transfer'); }
    finally { setSaving(false); }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6" data-testid="site-transfer-form-page">
      <div className="flex items-center gap-3">
        <button onClick={() => navigate('/site-transfers')} className="p-2 hover:bg-slate-100 rounded-lg" data-testid="back-btn">
          <ArrowLeft className="w-5 h-5 text-slate-600" />
        </button>
        <div className="p-2.5 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600">
          <ArrowLeftRight className="w-5 h-5 text-white" />
        </div>
        <div>
          <h1 className="text-xl font-bold text-slate-900">New Site Transfer</h1>
          <p className="text-sm text-slate-500">Transfer materials between company sites</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="bg-white border border-slate-200 rounded-xl p-6 space-y-4">
          <h2 className="font-semibold text-slate-800">Transfer Details</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="text-xs text-slate-500 block mb-1">Transfer Date *</label>
              <Input type="date" value={form.transfer_date} onChange={e => setForm(f => ({ ...f, transfer_date: e.target.value }))} data-testid="transfer-date" />
            </div>
            <div>
              <label className="text-xs text-slate-500 block mb-1">Source Site *</label>
              <Select value={form.source_site_id} onValueChange={v => setForm(f => ({ ...f, source_site_id: v }))}>
                <SelectTrigger data-testid="source-site"><SelectValue placeholder="Select source..." /></SelectTrigger>
                <SelectContent>
                  {(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="text-xs text-slate-500 block mb-1">Destination Site *</label>
              <Select value={form.destination_site_id} onValueChange={v => setForm(f => ({ ...f, destination_site_id: v }))}>
                <SelectTrigger data-testid="dest-site"><SelectValue placeholder="Select destination..." /></SelectTrigger>
                <SelectContent>
                  {(sites || []).filter(s => s.id !== form.source_site_id).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="text-xs text-slate-500 block mb-1">Vehicle No.</label>
              <Input value={form.vehicle_no} onChange={e => setForm(f => ({ ...f, vehicle_no: e.target.value }))} placeholder="e.g. MH 12 AB 1234" data-testid="vehicle-no" />
            </div>
            <div className="sm:col-span-2">
              <label className="text-xs text-slate-500 block mb-1">Remarks</label>
              <Input value={form.remarks} onChange={e => setForm(f => ({ ...f, remarks: e.target.value }))} placeholder="Optional remarks..." data-testid="remarks" />
            </div>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-slate-800">Line Items</h2>
            <Button type="button" size="sm" variant="outline" onClick={addLine} data-testid="add-line-btn"><Plus className="w-4 h-4 mr-1" />Add Item</Button>
          </div>
          <div className="space-y-3">
            {form.line_items.map((li, idx) => (
              <div key={idx} className="space-y-2 p-3 bg-slate-50 rounded-lg" data-testid={`line-item-${idx}`}>
                <div className="grid grid-cols-12 gap-2 items-end">
                <div className="col-span-3">
                  {idx === 0 && <label className="text-xs text-slate-500 block mb-1">Item Name *</label>}
                  <Input list="items-list" value={li.item_name} onChange={e => updateLineItem(idx, 'item_name', e.target.value)} placeholder="Item name..." data-testid={`item-name-${idx}`} />
                </div>
                <div className="col-span-1">
                  {idx === 0 && <label className="text-xs text-slate-500 block mb-1">Unit</label>}
                  <Input value={li.unit} onChange={e => updateLineItem(idx, 'unit', e.target.value)} data-testid={`unit-${idx}`} />
                </div>
                <div className="col-span-2">
                  {idx === 0 && <label className="text-xs text-slate-500 block mb-1">Qty *</label>}
                  <Input type="number" value={li.quantity || ''} onChange={e => updateLineItem(idx, 'quantity', parseFloat(e.target.value) || 0)} data-testid={`qty-${idx}`} />
                </div>
                <div className="col-span-2">
                  {idx === 0 && <label className="text-xs text-slate-500 block mb-1">Rate</label>}
                  <Input type="number" value={li.rate || ''} onChange={e => updateLineItem(idx, 'rate', parseFloat(e.target.value) || 0)} data-testid={`rate-${idx}`} />
                </div>
                <div className="col-span-1 text-right">
                  {idx === 0 && <label className="text-xs text-slate-500 block mb-1">Amount</label>}
                  <p className="text-sm font-semibold text-slate-700 py-2">{formatCurrency(li.amount)}</p>
                </div>
                {wpStages.length > 0 && (
                  <div className="col-span-2">
                    {idx === 0 && <label className="text-xs text-slate-500 block mb-1">Stage</label>}
                    <select value={li.wp_stage_id || ''} onChange={e => updateLineItem(idx, 'wp_stage_id', e.target.value)}
                      className="w-full h-9 rounded-md border border-input bg-transparent px-2 text-sm" data-testid={`stage-${idx}`}>
                      <option value="">Select stage</option>
                      {wpStages.map(s => <option key={s.id} value={s.id}>{s.stage_name}</option>)}
                    </select>
                  </div>
                )}
                <div className="col-span-1 flex justify-center">
                  {form.line_items.length > 1 && (
                    <Button type="button" size="sm" variant="ghost" onClick={() => removeLine(idx)} className="text-red-500 hover:text-red-700" data-testid={`remove-line-${idx}`}>
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  )}
                </div>
                </div>
              </div>
            ))}
          </div>
          <datalist id="items-list">
            {items.map(i => <option key={i.id} value={i.name} />)}
          </datalist>
          <div className="flex justify-end pt-3 border-t border-slate-200">
            <div className="text-right">
              <p className="text-xs text-slate-500">Total Amount</p>
              <p className="text-xl font-bold text-slate-900" data-testid="total-amount">{formatCurrency(total)}</p>
            </div>
          </div>
        </div>

        <div className="flex justify-end gap-3">
          <Button type="button" variant="outline" onClick={() => navigate('/site-transfers')} data-testid="cancel-btn">Cancel</Button>
          <Button type="submit" disabled={saving} className="bg-teal-600 hover:bg-teal-700" data-testid="submit-btn">
            {saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Save className="w-4 h-4 mr-2" />}
            Create Transfer
          </Button>
        </div>
      </form>
    </div>
  );
};

export default SiteTransferFormPage;
