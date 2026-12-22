import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite, useTransferTargets } from '../context/SiteContext';
import { siteTransferAPI, formatCurrency, formatRate } from '../services/api';
import {
  ArrowLeftRight, ArrowLeft, Plus, Trash2, Loader2, Save, Search, AlertTriangle, TrendingDown, TrendingUp, Info
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FormPhotos, useFormPhotos } from '../components/documents/FormPhotos';
import { todayIST } from '../utils/istDate';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const EMPTY_LINE = {
  item_id: '', item_name: '', unit: 'nos', quantity: 0,
  base_rate: 0, adjustment_type: 'none', adjustment_pct: 0, final_rate: 0, amount: 0,
  wp_stage_id: '', available_qty: 0, rate_source: '', base_rate_source: '',
  final_rate_source: 'auto_adjusted',
};

// Source Stock Item Picker — shows ONLY items from source site stock
const SourceStockPicker = ({ stockItems, value, onSelect, disabled, testId }) => {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');

  const filtered = stockItems.filter(s =>
    s.item_name.toLowerCase().includes(query.toLowerCase())
  );

  const selected = stockItems.find(s => s.stock_position_id === value || s.item_id === value || s.item_name === value);

  return (
    <div className="relative min-w-0">
      
      <button type="button" onClick={() => !disabled && setOpen(!open)} disabled={disabled}
        className={`flex h-9 w-full items-center justify-between rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm focus:outline-none focus:ring-1 focus:ring-ring text-left ${disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
        data-testid={testId}>
        <span className={`truncate ${selected ? 'text-slate-800 font-medium' : 'text-muted-foreground'}`}>
          {selected ? `${selected.item_name} (${selected.available_quantity} ${selected.unit})` : 'Select item from source stock...'}
        </span>
        <Search className="h-3.5 w-3.5 text-muted-foreground shrink-0 ml-2" />
      </button>
      {open && (
        <div className="absolute left-0 right-0 z-50 mt-1 min-w-0 rounded-md border bg-white shadow-lg" data-testid={`${testId}-menu`}>
          <div className="p-2 border-b">
            <div className="relative">
              <Search className="absolute left-2 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
              <input type="text" className="w-full h-7 pl-7 pr-2 text-xs border rounded-sm focus:outline-none focus:ring-1 focus:ring-ring"
                placeholder="Search source stock..." data-testid={`${testId}-search`} value={query} onChange={e => setQuery(e.target.value)}
                autoFocus onKeyDown={e => e.key === 'Escape' && setOpen(false)} />
            </div>
          </div>
          <div className="max-h-[220px] overflow-y-auto p-1">
            {filtered.length === 0
              ? <div className="py-3 text-center text-xs text-muted-foreground">No items in source site stock</div>
              : filtered.map(s => (
                <button key={s.stock_position_id || s.item_id || s.item_name} data-testid={`${testId}-option-${s.stock_position_id || s.item_id}`} type="button"
                  className="w-full text-left px-2 py-1.5 rounded-sm text-sm hover:bg-accent flex items-center justify-between gap-2"
                  onClick={() => { onSelect(s); setOpen(false); setQuery(''); }}>
                  <span className="truncate font-medium">{s.item_name}</span>
                  <span className="text-xs text-muted-foreground shrink-0 flex gap-2">
                    <span className="text-emerald-600 font-semibold">{s.available_quantity} {s.unit}</span>
                  </span>
                </button>
              ))}
          </div>
          <div className="border-t p-1 bg-slate-50">
            <p className="text-[10px] text-center text-slate-400">Showing items available at source site</p>
          </div>
        </div>
      )}
    </div>
  );
};

// WP Stage Material Enforcement Popup
const StageMaterialPopup = ({ open, onClose, onConfirm, itemName, stageName, saving }) => (
  <Dialog open={open} onOpenChange={onClose}>
    <DialogContent className="sm:max-w-md">
      <DialogHeader>
        <DialogTitle className="flex items-center gap-2">
          <AlertTriangle className="w-5 h-5 text-amber-500" />
          Material Not in Stage
        </DialogTitle>
      </DialogHeader>
      <div className="space-y-3 py-2">
        <p className="text-sm text-slate-600">
          <strong>{itemName}</strong> is not yet added to the Work Programme material list for stage <strong>"{stageName}"</strong>.
        </p>
        <p className="text-sm text-slate-500">
          Would you like to add it now? This ensures stage-wise tracking stays accurate.
        </p>
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-3">
          <p className="text-xs text-amber-700">
            The material will be added with zero planned/target quantities. You can update these later in the Work Programme Material Planning section.
          </p>
        </div>
      </div>
      <DialogFooter>
        <Button variant="outline" onClick={onClose} disabled={saving}>Cancel</Button>
        <Button onClick={onConfirm} disabled={saving} className="bg-amber-600 hover:bg-amber-700">
          {saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Plus className="w-4 h-4 mr-2" />}
          Add to Stage & Continue
        </Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
);

const SiteTransferFormPage = () => {
  const navigate = useNavigate();
  const photos = useFormPhotos();
  const { sites } = useSite();
  const targets = useTransferTargets();
  const [saving, setSaving] = useState(false);
  const [sourceStock, setSourceStock] = useState([]);
  const [loadingStock, setLoadingStock] = useState(false);
  const [wpStages, setWpStages] = useState([]);
  const [form, setForm] = useState({
    transfer_date: todayIST(),
    source_site_id: '',
    destination_site_id: '',
    vehicle_no: '',
    remarks: '',
    line_items: [{ ...EMPTY_LINE }],
  });

  // Stage material enforcement popup state
  const [matPopup, setMatPopup] = useState({ open: false, lineIdx: -1, itemName: '', stageName: '', stageId: '', itemId: '', unit: '', saving: false });

  // Fetch source site stock when source changes
  useEffect(() => {
    const sid = form.source_site_id;
    if (!sid) { setSourceStock([]); return; }
    setLoadingStock(true);
    api.get(`/api/site-transfers/available-stock/${sid}`)
      .then(r => setSourceStock(r.data?.items || []))
      .catch(() => { setSourceStock([]); toast.error('Failed to load source stock'); })
      .finally(() => setLoadingStock(false));
  }, [form.source_site_id]);

  // Fetch WP stages for destination site — auto-select Unstaged as default
  useEffect(() => {
    const sid = form.destination_site_id;
    if (!sid) { setWpStages([]); return; }
    api.get(`/api/work-programme/site-stages-dropdown/${sid}`)
      .then(r => {
        const stages = r.data?.stages || [];
        setWpStages(stages);
        const defaultStage = stages.find(s => s.is_default);
        if (defaultStage) {
          setForm(f => ({
            ...f,
            line_items: f.line_items.map(li => li.wp_stage_id ? li : { ...li, wp_stage_id: defaultStage.id })
          }));
        }
      })
      .catch(() => setWpStages([]));
  }, [form.destination_site_id]);

  // When source site changes, reset line items
  useEffect(() => {
    setForm(f => ({ ...f, line_items: [{ ...EMPTY_LINE }] }));
  }, [form.source_site_id]);

  // Select stock item for a line
  const handleStockItemSelect = useCallback(async (idx, stockItem) => {
    const next = [...form.line_items];
    next[idx] = {
      ...next[idx],
      item_id: stockItem.item_id,
      item_name: stockItem.item_name,
      unit: stockItem.unit,
      available_qty: stockItem.available_quantity,
      source_wp_stage_id: stockItem.source_wp_stage_id || null,
      source_stock_id: stockItem.stock_position_id,
      carrying_rate_estimate: stockItem.avg_rate,
      base_rate: 0,
      adjustment_type: 'none',
      adjustment_pct: 0,
      final_rate: 0,
      amount: 0,
      rate_source: '',
    };
    setForm(f => ({ ...f, line_items: next }));

    // Auto-fetch company-wide latest purchase rate
    try {
      const itemKey = stockItem.item_id || stockItem.item_name;
      const r = await api.get(`/api/site-transfers/latest-purchase-rate/${itemKey}`);
      if (r.data?.found && r.data.latest_rate > 0) {
        setForm(f => {
          const updated = [...f.line_items];
          if (updated[idx]?.item_id === stockItem.item_id) {
            updated[idx] = {
              ...updated[idx],
              base_rate: r.data.latest_rate,
              final_rate: r.data.latest_rate,
              amount: (updated[idx].quantity || 0) * r.data.latest_rate,
              rate_source: `${r.data.rate_source} - Bill ${r.data.bill_no || ''} (${r.data.site_name || ''})`,
              base_rate_source: 'company_latest_bill',
            };
          }
          return { ...f, line_items: updated };
        });
        toast.info(`Rate: ${formatRate(r.data.latest_rate)} from ${r.data.rate_source}`);
      } else {
        toast.warning('No purchase bill found for this item. Enter rate manually.');
      }
    } catch {
      toast.warning('Could not fetch rate. Enter manually.');
    }
  }, [form.line_items]);

  // Update line item field
  const updateLine = useCallback((idx, field, val) => {
    setForm(f => {
      const next = [...f.line_items];
      next[idx] = { ...next[idx], [field]: val };

      // Recalculate final_rate and amount on relevant changes
      if (['quantity', 'base_rate', 'adjustment_type', 'adjustment_pct', 'final_rate'].includes(field)) {
        const li = next[idx];
        let computedRate = li.base_rate;

        if (field === 'final_rate') {
          // Manual override
          next[idx].final_rate_source = 'manual_override';
          next[idx].amount = round2((li.quantity || 0) * val);
        } else {
          // Auto-compute from base + adjustment
          if (li.adjustment_type === 'depreciation' && li.adjustment_pct > 0) {
            computedRate = li.base_rate * (1 - li.adjustment_pct / 100);
          } else if (li.adjustment_type === 'appreciation' && li.adjustment_pct > 0) {
            computedRate = li.base_rate * (1 + li.adjustment_pct / 100);
          }
          next[idx].final_rate = round2(computedRate);
          next[idx].final_rate_source = 'auto_adjusted';
          next[idx].amount = round2((li.quantity || 0) * computedRate);
        }
      }

      return { ...f, line_items: next };
    });
  }, []);

  const addLine = () => setForm(f => ({ ...f, line_items: [...f.line_items, { ...EMPTY_LINE }] }));
  const removeLine = (idx) => { if (form.line_items.length > 1) setForm(f => ({ ...f, line_items: f.line_items.filter((_, i) => i !== idx) })); };

  const round2 = (n) => Math.round(n * 100) / 100;
  const total = form.line_items.reduce((s, li) => s + (li.amount || 0), 0);

  // Check WP stage material exists before submission
  const checkStageMaterial = async (lineIdx, li) => {
    if (!li.wp_stage_id || !li.item_id) return true; // no stage = skip check
    const destSiteId = form.destination_site_id;
    try {
      const r = await api.get(`/api/work-programme/check-stage-material/${destSiteId}/${li.wp_stage_id}/${li.item_id}`);
      if (r.data?.exists) return true;
      // Material not in stage - show popup
      const stage = wpStages.find(s => s.id === li.wp_stage_id);
      setMatPopup({
        open: true, lineIdx, itemName: li.item_name,
        stageName: stage?.stage_name || li.wp_stage_id,
        stageId: li.wp_stage_id, itemId: li.item_id, unit: li.unit, saving: false,
      });
      return false;
    } catch {
      return true; // fail open
    }
  };

  const handleAddMaterialToStage = async () => {
    setMatPopup(p => ({ ...p, saving: true }));
    try {
      const destSiteId = form.destination_site_id;
      await api.post(`/api/work-programme/stage-materials/quick-add?site_id=${destSiteId}&stage_id=${matPopup.stageId}&item_id=${matPopup.itemId}&item_name=${encodeURIComponent(matPopup.itemName)}&uom=${matPopup.unit}`);
      toast.success(`"${matPopup.itemName}" added to stage "${matPopup.stageName}"`);
      setMatPopup({ open: false, lineIdx: -1, itemName: '', stageName: '', stageId: '', itemId: '', unit: '', saving: false });
      // Re-trigger submit
      doSubmit();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to add material to stage');
      setMatPopup(p => ({ ...p, saving: false }));
    }
  };

  const doSubmit = async () => {
    if (!form.source_site_id || !form.destination_site_id) { toast.error('Select both source and destination sites'); return; }
    if (form.source_site_id === form.destination_site_id) { toast.error('Source and destination cannot be the same'); return; }
    const validLines = form.line_items.filter(li => li.item_name && li.quantity > 0);
    if (!validLines.length) { toast.error('Add at least one item with quantity'); return; }

    // Validate quantities against available stock
    for (const li of validLines) {
      if (li.available_qty > 0 && li.quantity > li.available_qty) {
        toast.error(`${li.item_name}: requested ${li.quantity} but only ${li.available_qty} available`);
        return;
      }
      if (li.final_rate <= 0) {
        toast.error(`${li.item_name}: rate must be > 0`);
        return;
      }
    }

    // Check WP stage materials for destination
    for (let i = 0; i < validLines.length; i++) {
      const ok = await checkStageMaterial(i, validLines[i]);
      if (!ok) return; // popup shown, wait for user
    }

    setSaving(true);
    try {
      const created = await siteTransferAPI.create({
        ...form,
        line_items: validLines.map(li => ({
          item_id: li.item_id,
          item_name: li.item_name,
          unit: li.unit,
          quantity: li.quantity,
          base_rate: li.base_rate,
          adjustment_type: li.adjustment_type,
          adjustment_pct: li.adjustment_pct,
          final_rate: li.final_rate,
          amount: li.amount,
          wp_stage_id: li.wp_stage_id,
          source_wp_stage_id: li.source_wp_stage_id || null,
          base_rate_source: li.base_rate_source || 'company_latest_bill',
          final_rate_source: li.final_rate_source || 'auto_adjusted',
          rate: li.final_rate, // legacy compat
        })),
      });
      toast.success('Transfer request created');
      await photos.saveTo('site_transfers_v2', created.data?.transfer?.id);
      navigate('/site-transfers');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create transfer');
    } finally {
      setSaving(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    doSubmit();
  };

  const sourceSiteName = (sites || []).find(s => s.id === form.source_site_id)?.name || '';

  return (
    <div className="max-w-5xl mx-auto space-y-6" data-testid="site-transfer-form-page">
      <div className="flex items-center gap-3">
        <button onClick={() => navigate('/site-transfers')} className="p-2 hover:bg-slate-100 rounded-lg" data-testid="back-btn">
          <ArrowLeft className="w-5 h-5 text-slate-600" />
        </button>
        <div className="p-2.5 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600">
          <ArrowLeftRight className="w-5 h-5 text-white" />
        </div>
        <div>
          <h1 className="text-xl font-bold text-slate-900">New Site Transfer</h1>
          <p className="text-sm text-slate-500">Transfer materials between sites — stock-aware with valuation</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">
        {/* Header */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4">
          <h2 className="font-semibold text-slate-800">Transfer Details</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="text-xs text-slate-500 block mb-1">Transfer Date *</label>
              <Input type="date" entry value={form.transfer_date} onChange={e => setForm(f => ({ ...f, transfer_date: e.target.value }))} data-testid="transfer-date" />
            </div>
            <div>
              <label className="text-xs text-slate-500 block mb-1">Source Site (Stock From) *</label>
              <Select value={form.source_site_id} onValueChange={v => setForm(f => ({ ...f, source_site_id: v }))}>
                <SelectTrigger data-testid="source-site"><SelectValue placeholder="Select source..." /></SelectTrigger>
                <SelectContent>
                  {(sites || []).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="text-xs text-slate-500 block mb-1">Destination Site (Receiving) *</label>
              <Select value={form.destination_site_id} onValueChange={v => setForm(f => ({ ...f, destination_site_id: v }))}>
                <SelectTrigger data-testid="dest-site"><SelectValue placeholder="Select destination..." /></SelectTrigger>
                <SelectContent>
                  {targets.filter(s => s.id !== form.source_site_id).map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div>
              <label className="text-xs text-slate-500 block mb-1">Vehicle No.</label>
              <Input value={form.vehicle_no} onChange={e => setForm(f => ({ ...f, vehicle_no: e.target.value }))} placeholder="MH 12 AB 1234" data-testid="vehicle-no" />
            </div>
            <div className="sm:col-span-2">
              <label className="text-xs text-slate-500 block mb-1">Remarks</label>
              <Input value={form.remarks} onChange={e => setForm(f => ({ ...f, remarks: e.target.value }))} placeholder="Optional..." data-testid="remarks" />
            </div>
          </div>
          {form.source_site_id && (
            <div className="flex items-center gap-2 p-2 bg-teal-50 rounded-lg border border-teal-200">
              <Info className="w-4 h-4 text-teal-600 shrink-0" />
              <p className="text-xs text-teal-700">
                {loadingStock ? 'Loading stock...' : `${sourceStock.length} items available at ${sourceSiteName}`}
              </p>
            </div>
          )}
        </div>

        {/* Line Items */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-slate-800">Line Items</h2>
            <Button type="button" size="sm" variant="outline" onClick={addLine} data-testid="add-line-btn">
              <Plus className="w-4 h-4 mr-1" />Add Item
            </Button>
          </div>

          {!form.source_site_id && (
            <div className="text-center py-8 text-slate-400 text-sm">Select a source site first to see available stock</div>
          )}

          {form.source_site_id && form.line_items.map((li, idx) => (
            <div key={idx} className="p-4 bg-slate-50 rounded-lg border border-slate-200 space-y-3" data-testid={`line-item-${idx}`}>
              {/* Row 1: Item, Unit, Qty, Available */}
              <div className="grid grid-cols-12 gap-2 items-end">
                <div className="col-span-12 sm:col-span-5">
                  <label className="text-xs text-slate-500 block mb-1">Item (from {sourceSiteName} stock) *</label>
                  <SourceStockPicker
                    stockItems={sourceStock}
                    value={li.source_stock_id || li.item_id || li.item_name}
                    testId={`transfer-source-picker-${idx}`}
                    onSelect={(s) => handleStockItemSelect(idx, s)}
                    disabled={loadingStock}
                  />
                </div>
                <div className="col-span-4 sm:col-span-2">
                  <label className="text-xs text-slate-500 block mb-1">Unit</label>
                  <Input value={li.unit} readOnly className="bg-slate-100 font-mono" data-testid={`unit-${idx}`} />
                </div>
                <div className="col-span-4 sm:col-span-2">
                  <label className="text-xs text-slate-500 block mb-1">Qty *</label>
                  <Input type="number" value={li.quantity || ''} onChange={e => updateLine(idx, 'quantity', parseFloat(e.target.value) || 0)}
                    max={li.available_qty || undefined} data-testid={`qty-${idx}`}
                    className={li.quantity > li.available_qty && li.available_qty > 0 ? 'border-red-500 bg-red-50' : ''} />
                </div>
                <div className="col-span-4 sm:col-span-2">
                  <label className="text-xs text-slate-500 block mb-1">Available</label>
                  <div className="h-9 flex items-center px-3 bg-emerald-50 border border-emerald-200 rounded-md text-sm font-semibold text-emerald-700" data-testid={`available-${idx}`}>
                    {li.available_qty || 0} {li.unit}
                  </div>
                </div>
                <div className="col-span-12 sm:col-span-1 flex justify-center items-end">
                  {form.line_items.length > 1 && (
                    <Button type="button" size="sm" variant="ghost" onClick={() => removeLine(idx)} className="text-red-500 hover:text-red-700 h-9" data-testid={`remove-line-${idx}`}>
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  )}
                </div>
              </div>

              {/* Row 2: Destination Stage (always visible when destination has stages) */}
              {form.destination_site_id && (
                <div className="border-t border-slate-200 pt-3">
                  <div className="grid grid-cols-12 gap-2 items-end">
                    <div className="col-span-12 sm:col-span-4">
                      <label className="text-xs font-medium text-violet-700 block mb-1">Destination Stage (at receiving site) *</label>
                      {wpStages.length > 0 ? (
                        <Select value={li.wp_stage_id || 'none'} onValueChange={v => updateLine(idx, 'wp_stage_id', v === 'none' ? '' : v)}>
                          <SelectTrigger data-testid={`stage-${idx}`} className="h-9 border-violet-300"><SelectValue placeholder="Select stage..." /></SelectTrigger>
                          <SelectContent>
                            <SelectItem value="none">-- Select Stage --</SelectItem>
                            {wpStages.map(s => <SelectItem key={s.id} value={s.id}>{s.stage_name}{s.is_default ? ' (Default)' : ''}</SelectItem>)}
                          </SelectContent>
                        </Select>
                      ) : (
                        <div className="h-9 flex items-center px-3 bg-slate-100 border border-slate-200 rounded-md text-xs text-slate-400">
                          No WP stages configured for destination site
                        </div>
                      )}
                    </div>
                    <div className="col-span-12 sm:col-span-8">
                      <div className="h-9 flex items-center px-3 text-xs text-violet-600 bg-violet-50 border border-violet-100 rounded-md">
                        {li.wp_stage_id
                          ? `Material will be tagged to stage "${wpStages.find(s => s.id === li.wp_stage_id)?.stage_name || li.wp_stage_id}" at destination`
                          : wpStages.length > 0 ? 'Select which stage this material is going to at the destination site' : 'Configure Work Programme stages for destination site to enable stage tracking'}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {li.item_name && (
                <div className="grid grid-cols-12 gap-2 items-end border-t border-slate-200 pt-3">
                  <div className="col-span-6 sm:col-span-2">
                    <label className="text-xs text-slate-500 block mb-1">Purchase reference rate</label>
                    <Input type="number" value={li.base_rate || ''} onChange={e => updateLine(idx, 'base_rate', parseFloat(e.target.value) || 0)}
                      data-testid={`base-rate-${idx}`} />
                    {li.rate_source && <p className="text-[10px] text-slate-400 mt-0.5 truncate" title={li.rate_source}>{li.rate_source}</p>}
                  </div>
                  <div className="col-span-6 sm:col-span-2">
                    <label className="text-xs text-slate-500 block mb-1">Adjustment</label>
                    <Select value={li.adjustment_type} onValueChange={v => updateLine(idx, 'adjustment_type', v)}>
                      <SelectTrigger data-testid={`adj-type-${idx}`} className="h-9"><SelectValue /></SelectTrigger>
                      <SelectContent>
                        <SelectItem value="none">None</SelectItem>
                        <SelectItem value="depreciation">Depreciation</SelectItem>
                        <SelectItem value="appreciation">Appreciation</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  {li.adjustment_type !== 'none' && (
                    <div className="col-span-4 sm:col-span-2">
                      <label className="text-xs text-slate-500 block mb-1 flex items-center gap-1">
                        {li.adjustment_type === 'depreciation' ? <TrendingDown className="w-3 h-3 text-red-500" /> : <TrendingUp className="w-3 h-3 text-green-500" />}
                        Adj %
                      </label>
                      <Input type="number" value={li.adjustment_pct || ''} onChange={e => updateLine(idx, 'adjustment_pct', parseFloat(e.target.value) || 0)}
                        placeholder="e.g. 5" data-testid={`adj-pct-${idx}`} />
                    </div>
                  )}
                  <div className={`col-span-4 sm:col-span-2`}>
                    <label className="text-xs text-slate-500 block mb-1">Internal reference rate</label>
                    <Input type="number" value={li.final_rate || ''} onChange={e => updateLine(idx, 'final_rate', parseFloat(e.target.value) || 0)}
                      className="font-semibold border-teal-300" data-testid={`final-rate-${idx}`} />
                    {li.carrying_rate_estimate > 0 && <p className="mt-0.5 text-[10px] text-amber-700" data-testid={`book-rate-${idx}`}>Dispatch par stock ka average rate lagega: {formatRate(li.carrying_rate_estimate)}</p>}
                  </div>
                  <div className="col-span-4 sm:col-span-2">
                    <label className="text-xs text-slate-500 block mb-1">Amount</label>
                    <div className="h-9 flex items-center px-3 bg-slate-100 rounded-md text-sm font-bold text-slate-800" data-testid={`amount-${idx}`}>
                      {formatCurrency(li.amount)}
                    </div>
                  </div>
                </div>
              )}

              {/* Qty warning */}
              {li.quantity > li.available_qty && li.available_qty > 0 && (
                <div className="flex items-center gap-1.5 text-red-600 text-xs bg-red-50 px-3 py-1.5 rounded">
                  <AlertTriangle className="w-3.5 h-3.5" />
                  Quantity exceeds available stock ({li.available_qty} {li.unit})
                </div>
              )}
            </div>
          ))}

          {/* Total */}
          <div className="flex justify-end pt-3 border-t border-slate-200">
            <div className="text-right">
              <p className="text-xs text-slate-500">Reference value · actual stock carrying value is fixed at dispatch</p>
              <p className="text-2xl font-bold text-slate-900" data-testid="total-amount">{formatCurrency(total)}</p>
            </div>
          </div>
        </div>

        <FormPhotos photos={photos} siteId={form.source_site_id} />

        <div className="flex justify-end gap-3">
          <Button type="button" variant="outline" onClick={() => navigate('/site-transfers')} data-testid="cancel-btn">Cancel</Button>
          <Button type="submit" disabled={saving || loadingStock} className="bg-teal-600 hover:bg-teal-700" data-testid="submit-btn">
            {saving ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Save className="w-4 h-4 mr-2" />}
            Create Transfer
          </Button>
        </div>
      </form>

      {/* Stage Material Enforcement Popup */}
      <StageMaterialPopup
        open={matPopup.open}
        onClose={() => setMatPopup(p => ({ ...p, open: false }))}
        onConfirm={handleAddMaterialToStage}
        itemName={matPopup.itemName}
        stageName={matPopup.stageName}
        saving={matPopup.saving}
      />
      </div>
  );
};

export default SiteTransferFormPage;
