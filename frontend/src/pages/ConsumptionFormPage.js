import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useSite, siteLabel } from '../context/SiteContext';
import { inventoryAPI } from '../services/api';
import api from '../services/managedAxios';
import { ArrowLeft, ArrowUpFromLine, Plus, Trash2, Loader2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import { SmartItemSelector, StockUnitSelect } from '../components/SmartSelectors';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { VehicleFuelFields } from '../components/VehicleFuelFields';
import { ServerSelect } from '../components/ServerSelect';
import { FormPhotos, useFormPhotos } from '../components/documents/FormPhotos';
import { todayIST } from '../utils/istDate';

const ConsumptionFormPage = () => {
  const navigate = useNavigate();
  const photos = useFormPhotos();
  const [searchParams] = useSearchParams();
  const { sites } = useSite();
  const [loading, setLoading] = useState(false);
  const [positions, setPositions] = useState([]);
  const [stages, setStages] = useState([]);
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    consumption_date: todayIST(), 
    site_id: '', 
    issued_to: '', 
    work_description: '', 
    remarks: '',
    usage_type: searchParams.get('usage') === 'vehicle_fuel' ? 'vehicle_fuel' : 'material',
    vehicle_id: '', reference: '', meter_reading: null, meter_unit: 'km',
    items: [{ item_id: '', item_name: '', unit: '', quantity: 0, purpose: '' }]
  });

  useEffect(() => {
    setPositions([]); setStages([]);
    if (!form.site_id) return;
    let active = true;
    Promise.all([api.get('/api/inventory/stock', { params: { site_id: form.site_id } }), api.get(`/api/work-programme/site-stages-dropdown/${form.site_id}`)])
      .then(([stock, stage]) => { if (active) { setPositions(stock.data.stock || []); setStages(stage.data.stages || []); } })
      .catch(() => { if (active) toast.error('Stock positions could not be loaded'); });
    return () => { active = false; };
  }, [form.site_id]);

  useEffect(() => {
    if (form.usage_type !== 'vehicle_fuel') return;
    setForm(prev => ({ ...prev, items: prev.items.map(line => {
      const available = positions.filter(p => p.item_id === line.item_id && p.quantity > 0);
      if (!available.length || line.stock_position_id) return line;
      const selected = available.find(p => (p.wp_stage_id || null) === (line.source_wp_stage_id || null)) || (available.length === 1 ? available[0] : null);
      return { ...line, unit: selected?.unit || '', source_wp_stage_id: selected?.wp_stage_id || line.source_wp_stage_id || null };
    }) }));
  }, [positions, form.usage_type]);

  // Handle item selection with smart auto-fill
  const handleItemSelect = (index, item) => {
    setForm(prev => {
    const lines = prev.items.map(line => ({ ...line }));
    lines[index].unit = '';
    if (item) {
      lines[index].item_id = item.id;
      lines[index].item_name = item.name;
      const available = positions.filter(position => position.item_id === item.id && position.quantity > 0);
      if (available.length === 1) {
        lines[index].source_wp_stage_id = available[0].wp_stage_id || null;
        lines[index].wp_stage_id = available[0].wp_stage_id || null;
        lines[index].unit = available[0].unit;
      }
    } else {
      lines[index] = { item_id: '', item_name: '', unit: '', quantity: 0, purpose: '' };
    }
    return { ...prev, items: lines };
    });
  };

  const handleLineChange = (i, field, value) => {
    setForm(prev => {
      const lines = prev.items.map(line => ({ ...line }));
      lines[i][field] = value;
      if (field === 'source_wp_stage_id') lines[i].unit = positions.find(p => p.item_id === lines[i].item_id && (p.wp_stage_id || null) === (value || null))?.unit || '';
      return { ...prev, items: lines };
    });
  };

  const addLine = () => setForm({ 
    ...form, 
    items: [...form.items, { item_id: '', item_name: '', unit: '', quantity: 0, purpose: '' }] 
  });

  const removeLine = (i) => { 
    if (form.items.length > 1) {
      setForm({ ...form, items: form.items.filter((_, idx) => idx !== i) }); 
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!form.site_id) { toast.error('Select a site'); return; }
    if (!form.items.some(i => i.item_name && i.quantity > 0)) { toast.error('Add at least one item'); return; }
    if (form.usage_type === 'vehicle_fuel' && form.items.some(i => Number(i.quantity) > 0 && !i.unit)) { setError('Select a stocked fuel item and its stock location; the actual stock unit is required.'); return; }
    setLoading(true);
    try { 
      const result = await inventoryAPI.createConsumption({ ...form, items: form.items.filter(item => Number(item.quantity) > 0) });
      toast.success('Consumption recorded! Stock deducted.'); 
      await photos.saveTo('stock_transactions', result.data.consumption.id);
      navigate(`/inventory/consumptions/${result.data.consumption.id}/return`);
    }
    catch (e) { setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Consumption could not be saved'); }
    finally { setLoading(false); }
  };

  return (
    <div className="min-w-0 min-h-screen" data-testid="consumption-form-page" style={{ background: 'linear-gradient(160deg,#f0fdf4 0%,#dcfce7 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/inventory')}>
          <ArrowLeft className="w-5 h-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Material Consumption / Issue</h1>
          <p className="text-slate-500">Record materials consumed at site</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {error && <p className="text-sm text-red-700" role="alert" data-testid="consumption-save-error">{error}</p>}
        <VehicleFuelFields form={form} setForm={setForm} />
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Issue Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label>Date *</Label>
              <Input 
                type="date" 
                value={form.consumption_date} 
                onChange={(e) => setForm({ ...form, consumption_date: e.target.value })} 
                className="input-glossy" 
                required 
                data-testid="consume-date" 
              />
            </div>

            <div className="space-y-2">
              <Label>Site *</Label>
              <Select value={form.site_id} onValueChange={(v) => setForm(prev => ({ ...prev, site_id: v, items: [{ item_id: '', item_name: '', unit: '', quantity: 0, purpose: '' }] }))}>
                <SelectTrigger data-testid="consume-site"><SelectValue placeholder="Select site" /></SelectTrigger>
                <SelectContent>{sites.map(s => <SelectItem key={s.id} value={s.id}>{siteLabel(s)}</SelectItem>)}</SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Issued To</Label>
              <Input 
                value={form.issued_to} 
                onChange={(e) => setForm({ ...form, issued_to: e.target.value })} 
                placeholder="Worker/Team name" 
              />
            </div>

            <div className="space-y-2">
              <Label>Work Description</Label>
              <Input 
                value={form.work_description} 
                onChange={(e) => setForm({ ...form, work_description: e.target.value })} 
                placeholder="What work is this for" 
              />
            </div>
          </div>
        </div>

        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-slate-800">Items Consumed</h2>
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
                    {form.usage_type === 'vehicle_fuel' ? <ServerSelect endpoint="/api/inventory/fuel-stock-options" params={{ site_id: form.site_id }} responseKey="positions" labelKey="label" value={line.stock_position_id || ''} disabled={!form.site_id} testId={`consume-fuel-stock-${i}`} placeholder="Search stocked fuel…" onValueChange={value => { if (!value) handleItemSelect(i, null); }} onSelect={position => setForm(prev => ({ ...prev, items: prev.items.map((row, index) => index === i ? { ...row, stock_position_id: position.id, item_id: position.item_id, item_name: position.item_name, unit: position.unit, source_wp_stage_id: position.wp_stage_id || null, stock_location_label: position.location_label } : row) }))} /> : <SmartItemSelector testId={`consume-item-${i}`}
                      value={line.item_id}
                      initialLabel={line.item_name}
                      allowCreate={false}
                      onChange={(id) => handleLineChange(i, 'item_id', id)}
                      onItemSelect={(item) => handleItemSelect(i, item)}
                      siteId={form.site_id}
                      kind="material"
                      placeholder="Item chuniye..."
                    />}
                  </div>

                  {/* Unit Selector */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Unit</Label>
                    {form.usage_type === 'vehicle_fuel' ? <Input data-testid={`consume-unit-${i}`} value={line.unit || ''} readOnly aria-label="Fuel stock unit" placeholder="Select stocked fuel item" /> : <StockUnitSelect testId={`consume-unit-${i}`}
                      value={line.unit}
                      onChange={(val) => handleLineChange(i, 'unit', val)}
                      itemId={line.item_id}
                      positions={positions}
                    />}
                  </div>

                  {/* Quantity */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Qty *</Label>
                    <Input 
                      type="number" 
                      step="0.01" 
                      value={line.quantity} 
                      onChange={(e) => handleLineChange(i, 'quantity', e.target.value)} 
                      data-testid={`consume-qty-${i}`} 
                    />
                  </div>

                  {/* Purpose */}
                  <div className="md:col-span-2 space-y-2">
                    <Label>Purpose</Label>
                    <Input 
                      value={line.purpose || ''} 
                      onChange={(e) => handleLineChange(i, 'purpose', e.target.value)} 
                      placeholder="Optional"
                    />
                  </div>

                  {/* Delete */}
                  <div className="md:col-span-6 space-y-2">
                    <Label>Stock location / stage</Label>
                    {form.usage_type === 'vehicle_fuel' ? <Input readOnly value={line.stock_location_label || ''} data-testid={`consume-source-stage-${i}`} aria-label="Fuel stock location" /> : <select className="w-full rounded-md border border-slate-200 bg-white p-2 text-sm" data-testid={`consume-source-stage-${i}`} value={line.source_wp_stage_id || ''} onChange={e => handleLineChange(i, 'source_wp_stage_id', e.target.value || null)}>
                      <option value="">Unassigned stock</option>
                      {positions.filter(p => p.item_id === line.item_id && p.wp_stage_id && p.quantity > 0).map(p => <option key={p.id} value={p.wp_stage_id}>{stages.find(s => s.id === p.wp_stage_id)?.stage_name || 'Stock stage'} · {p.quantity} {p.unit}</option>)}
                    </select>}
                  </div>
                  <div className="md:col-span-6 space-y-2">
                    <Label>Work-package cost attribution</Label>
                    <select className="w-full rounded-md border border-slate-200 bg-white p-2 text-sm" data-testid={`consume-cost-stage-${i}`} value={line.wp_stage_id || ''} onChange={e => handleLineChange(i, 'wp_stage_id', e.target.value || null)}>
                      <option value="">Same as stock location</option>
                      {stages.map(stage => <option key={stage.id} value={stage.id}>{stage.stage_name}</option>)}
                    </select>
                  </div>
                  <div className="md:col-span-1 flex items-end justify-end">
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
            placeholder="Additional notes..."
          />
        </div>

        <FormPhotos photos={photos} siteId={form.site_id} />

        <div className="flex justify-end gap-4">
          <Button type="button" variant="outline" onClick={() => navigate('/inventory')}>Cancel</Button>
          <Button type="submit" className="bg-red-500 hover:bg-red-600 text-white" disabled={loading} data-testid="submit-consumption">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><ArrowUpFromLine className="w-5 h-5 mr-2" />Record Consumption</>}
          </Button>
        </div>
      </form>
      </div>
    </div>
  );
};

export default ConsumptionFormPage;
