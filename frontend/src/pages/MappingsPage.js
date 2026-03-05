import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { 
  Plus, Edit, Trash2, Search, Loader2, Save, X, Star, Package, Users, 
  ArrowLeft, Link2, IndianRupee
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '../components/ui/dialog';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { toast } from 'sonner';
import { useNavigate } from 'react-router-dom';
import axios from '../services/managedAxios';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { FloatCard, PALETTE, PAGE_BG, HEADER_CARD } from '../components/Theme.jsx';
import { ReportModal } from '../components/ReportModal.jsx';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const MASTERS_API = `${API}/masters`;

// Item-Supplier Mappings Tab
const ItemSupplierMappingsTab = ({ hasPermission }) => {
  const [mappings, setMappings] = useState([]);
  const [items, setItems] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editItem, setEditItem] = useState(null);
  const [filterItem, setFilterItem] = useState('');
  const [filterSupplier, setFilterSupplier] = useState('');
  const [form, setForm] = useState({
    item_id: '', supplier_party_id: '', last_rate: 0, min_order_qty: 0, lead_time_days: 0, is_preferred: false
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [mappingsRes, itemsRes, suppliersRes] = await Promise.all([
        axios.get(`${MASTERS_API}/item-supplier-mappings`, { 
          params: { item_id: filterItem || undefined, supplier_id: filterSupplier || undefined } 
        }),
        axios.get(`${API}/items`, { params: { limit: 200 } }),
        axios.get(`${API}/parties`, { params: { party_type: 'supplier', limit: 200 } })
      ]);
      setMappings(mappingsRes.data.mappings || []);
      setItems(itemsRes.data.data || itemsRes.data.items || []);
      setSuppliers(suppliersRes.data.data || suppliersRes.data.parties || []);
    } catch { toast.error('Failed to load data'); }
    finally { setLoading(false); }
  }, [filterItem, filterSupplier]);

  useEffect(() => { loadData(); }, [loadData]);

  const openCreate = () => {
    setEditItem(null);
    setForm({ item_id: '', supplier_party_id: '', last_rate: 0, min_order_qty: 0, lead_time_days: 0, is_preferred: false });
    setDialogOpen(true);
  };

  const openEdit = (mapping) => {
    setEditItem(mapping);
    setForm({
      item_id: mapping.item_id,
      supplier_party_id: mapping.supplier_party_id,
      last_rate: mapping.last_rate || 0,
      min_order_qty: mapping.min_order_qty || 0,
      lead_time_days: mapping.lead_time_days || 0,
      is_preferred: mapping.is_preferred || false
    });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    if (!form.item_id || !form.supplier_party_id) {
      toast.error('Select both item and supplier');
      return;
    }
    setSaving(true);
    try {
      if (editItem) {
        await axios.put(`${MASTERS_API}/item-supplier-mappings/${editItem.id}`, form);
        toast.success('Mapping updated');
      } else {
        await axios.post(`${MASTERS_API}/item-supplier-mappings`, form);
        toast.success('Mapping created');
      }
      setDialogOpen(false);
      loadData();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save');
    } finally { setSaving(false); }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Remove this mapping?')) return;
    try {
      await axios.delete(`${MASTERS_API}/item-supplier-mappings/${id}`);
      toast.success('Mapping removed');
      loadData();
    } catch { toast.error('Failed to delete'); }
  };

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="mappings-page"><div className="max-w-6xl mx-auto px-4 py-6 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <MultiSelectDropdown options={items.map(i => ({ value: i.id, label: i.name }))} selected={filterItem ? [filterItem] : []} onChange={v => setFilterItem(v.length === 1 ? v[0] : '')} placeholder="All Items" allLabel="All Items" data-testid="filter-item" />
          <MultiSelectDropdown options={suppliers.map(s => ({ value: s.id, label: s.name }))} selected={filterSupplier ? [filterSupplier] : []} onChange={v => setFilterSupplier(v.length === 1 ? v[0] : '')} placeholder="All Suppliers" allLabel="All Suppliers" data-testid="filter-supplier" />
        </div>
        {hasPermission('master_item') && (
          <Button onClick={openCreate} size="sm" className="bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-600 hover:to-amber-700 text-white shadow-lg shadow-amber-200" data-testid="new-mapping-btn">
            <Plus className="w-4 h-4 mr-1" />Add Mapping
          </Button>
        )}
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-48">
          <Loader2 className="w-8 h-8 animate-spin text-sky-500" />
        </div>
      ) : mappings.length === 0 ? (
        <div style={{ textAlign: "center", padding: "48px 20px", background: "rgba(13,148,136,0.04)", borderRadius: 12, border: "1px solid rgba(13,148,136,0.1)" }}>
          <Link2 className="w-12 h-12 mx-auto text-slate-300 mb-2" />
          <p className="text-slate-500">No item-supplier mappings found</p>
          <p className="text-sm text-slate-400 mt-1">Create mappings to enable smart rate auto-fill</p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table style={{ width: "100%", fontSize: 12, borderCollapse: "collapse" }}>
            <thead>
              <tr>
                <th>Item</th>
                <th>Supplier</th>
                <th className="text-right">Last Rate</th>
                <th className="text-right">Min Qty</th>
                <th className="text-center">Lead Time</th>
                <th className="text-center">Preferred</th>
                <th className="text-center">Actions</th>
              </tr>
            </thead>
            <tbody>
              {mappings.map(m => (
                <tr key={m.id} data-testid={`mapping-row-${m.id}`}>
                  <td>
                    <div className="flex items-center gap-2">
                      <Package className="w-4 h-4 text-amber-500" />
                      <span className="font-medium text-slate-800">{m.item_name}</span>
                    </div>
                  </td>
                  <td>
                    <div className="flex items-center gap-2">
                      <Users className="w-4 h-4 text-sky-500" />
                      <span>{m.supplier_name}</span>
                    </div>
                  </td>
                  <td className="text-right font-semibold text-emerald-600">
                    {m.last_rate > 0 ? `₹${m.last_rate.toLocaleString('en-IN')}` : '-'}
                  </td>
                  <td className="text-right text-slate-600">
                    {m.min_order_qty > 0 ? m.min_order_qty : '-'}
                  </td>
                  <td className="text-center text-slate-600">
                    {m.lead_time_days > 0 ? `${m.lead_time_days} days` : '-'}
                  </td>
                  <td className="text-center">
                    {m.is_preferred && <Star className="w-5 h-5 text-amber-500 fill-amber-500 mx-auto" />}
                  </td>
                  <td className="text-center">
                    <div className="flex items-center justify-center gap-1">
                      {hasPermission('master_item') && (
                        <>
                          <Button size="icon" variant="ghost" onClick={() => openEdit(m)}>
                            <Edit className="w-4 h-4" />
                          </Button>
                          <Button size="icon" variant="ghost" onClick={() => handleDelete(m.id)} className="text-red-500">
                            <Trash2 className="w-4 h-4" />
                          </Button>
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader className="pb-4 border-b border-amber-100">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-amber-500 to-amber-600 flex items-center justify-center shadow-lg shadow-amber-200">
                <Link2 className="w-4 h-4 text-white" />
              </div>
              <DialogTitle className="text-lg font-black tracking-tight">{editItem ? 'Edit Item-Supplier Mapping' : 'New Item-Supplier Mapping'}</DialogTitle>
            </div>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Item *</Label>
              <Select value={form.item_id} onValueChange={(v) => setForm({ ...form, item_id: v })} disabled={!!editItem}>
                <SelectTrigger><SelectValue placeholder="Select item" /></SelectTrigger>
                <SelectContent>
                  {items.map(i => <SelectItem key={i.id} value={i.id}>{i.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Supplier *</Label>
              <Select value={form.supplier_party_id} onValueChange={(v) => setForm({ ...form, supplier_party_id: v })} disabled={!!editItem}>
                <SelectTrigger><SelectValue placeholder="Select supplier" /></SelectTrigger>
                <SelectContent>
                  {suppliers.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Last Rate (₹)</Label>
                <Input
                  type="number"
                  step="0.01"
                  value={form.last_rate}
                  onChange={(e) => setForm({ ...form, last_rate: parseFloat(e.target.value) || 0 })}
                  data-testid="mapping-rate"
                />
              </div>
              <div className="space-y-2">
                <Label>Min Order Qty</Label>
                <Input
                  type="number"
                  value={form.min_order_qty}
                  onChange={(e) => setForm({ ...form, min_order_qty: parseFloat(e.target.value) || 0 })}
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Lead Time (days)</Label>
                <Input
                  type="number"
                  value={form.lead_time_days}
                  onChange={(e) => setForm({ ...form, lead_time_days: parseInt(e.target.value) || 0 })}
                />
              </div>
              <div className="flex items-end">
                <label className="flex items-center gap-2 cursor-pointer h-10">
                  <input
                    type="checkbox"
                    checked={form.is_preferred}
                    onChange={(e) => setForm({ ...form, is_preferred: e.target.checked })}
                    className="rounded"
                  />
                  <Star className={`w-4 h-4 ${form.is_preferred ? 'text-amber-500 fill-amber-500' : 'text-slate-400'}`} />
                  <span className="text-sm">Preferred Supplier</span>
                </label>
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-600 hover:to-amber-700 text-white shadow-lg shadow-amber-200" data-testid="save-mapping-btn">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editItem ? 'Update' : 'Create'}</>}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      </div>
    </div>
  );
};

// Item-Unit Mappings Tab
const ItemUnitMappingsTab = ({ hasPermission }) => {
  const [mappings, setMappings] = useState([]);
  const [items, setItems] = useState([]);
  const [units, setUnits] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [filterItem, setFilterItem] = useState('');
  const [form, setForm] = useState({ item_id: '', unit_id: '', is_primary: false, conversion_factor: 1.0 });

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [mappingsRes, itemsRes, unitsRes] = await Promise.all([
        axios.get(`${MASTERS_API}/item-unit-mappings`, { params: { item_id: filterItem || undefined } }),
        axios.get(`${API}/items`, { params: { limit: 200 } }),
        axios.get(`${MASTERS_API}/units`)
      ]);
      setMappings(mappingsRes.data.mappings || []);
      setItems(itemsRes.data.data || itemsRes.data.items || []);
      setUnits(unitsRes.data.units || []);
    } catch { toast.error('Failed to load data'); }
    finally { setLoading(false); }
  }, [filterItem]);

  useEffect(() => { loadData(); }, [loadData]);

  const openCreate = () => {
    setForm({ item_id: '', unit_id: '', is_primary: false, conversion_factor: 1.0 });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    if (!form.item_id || !form.unit_id) {
      toast.error('Select both item and unit');
      return;
    }
    setSaving(true);
    try {
      await axios.post(`${MASTERS_API}/item-unit-mappings`, form);
      toast.success('Mapping created');
      setDialogOpen(false);
      loadData();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save');
    } finally { setSaving(false); }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Remove this mapping?')) return;
    try {
      await axios.delete(`${MASTERS_API}/item-unit-mappings/${id}`);
      toast.success('Mapping removed');
      loadData();
    } catch { toast.error('Failed to delete'); }
  };

  // Group mappings by item
  const groupedByItem = mappings.reduce((acc, m) => {
    if (!acc[m.item_id]) acc[m.item_id] = { item_name: m.item_name, units: [] };
    acc[m.item_id].units.push(m);
    return acc;
  }, {});

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <Select value={filterItem || "all"} onValueChange={(v) => setFilterItem(v === "all" ? "" : v)}>
          <SelectTrigger className="w-64"><SelectValue placeholder="Filter by Item" /></SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Items</SelectItem>
            {items.map(i => <SelectItem key={i.id} value={i.id}>{i.name}</SelectItem>)}
          </SelectContent>
        </Select>
        {hasPermission('master_item') && (
          <Button onClick={openCreate} size="sm" className="bg-gradient-to-r from-sky-500 to-sky-600 hover:from-sky-600 hover:to-sky-700 text-white shadow-lg shadow-sky-200">
            <Plus className="w-4 h-4 mr-1" />Add Unit Mapping
          </Button>
        )}
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-48">
          <Loader2 className="w-8 h-8 animate-spin text-sky-500" />
        </div>
      ) : Object.keys(groupedByItem).length === 0 ? (
        <div style={{ textAlign: "center", padding: "48px 20px", background: "rgba(13,148,136,0.04)", borderRadius: 12, border: "1px solid rgba(13,148,136,0.1)" }}>
          <Link2 className="w-12 h-12 mx-auto text-slate-300 mb-2" />
          <p className="text-slate-500">No item-unit mappings found</p>
          <p className="text-sm text-slate-400 mt-1">Create mappings to enable unit auto-selection</p>
        </div>
      ) : (
        <div className="space-y-4">
          {Object.entries(groupedByItem).map(([itemId, data]) => (
            <div key={itemId} className="glass-card p-4">
              <div className="flex items-center gap-2 mb-3">
                <Package className="w-5 h-5 text-amber-500" />
                <h3 className="font-semibold text-slate-800">{data.item_name}</h3>
              </div>
              <div className="flex flex-wrap gap-2">
                {data.units.map(m => (
                  <div 
                    key={m.id} 
                    className={`flex items-center gap-2 px-3 py-2 rounded-lg border ${m.is_primary ? 'bg-sky-50 border-sky-300' : 'bg-slate-50 border-slate-200'}`}
                  >
                    <span className="font-medium">{m.unit_symbol}</span>
                    <span className="text-sm text-slate-500">({m.unit_name})</span>
                    {m.is_primary && <Star className="w-4 h-4 text-sky-500 fill-sky-500" />}
                    {m.conversion_factor !== 1 && (
                      <span className="text-xs text-slate-400">×{m.conversion_factor}</span>
                    )}
                    {hasPermission('master_item') && (
                      <Button size="icon" variant="ghost" className="h-6 w-6" onClick={() => handleDelete(m.id)}>
                        <X className="w-3 h-3" />
                      </Button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader className="pb-4 border-b border-sky-100">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-sky-500 to-sky-600 flex items-center justify-center shadow-lg shadow-sky-200">
                <Link2 className="w-4 h-4 text-white" />
              </div>
              <DialogTitle className="text-lg font-black tracking-tight">Add Unit to Item</DialogTitle>
            </div>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Item *</Label>
              <Select value={form.item_id} onValueChange={(v) => setForm({ ...form, item_id: v })}>
                <SelectTrigger><SelectValue placeholder="Select item" /></SelectTrigger>
                <SelectContent>
                  {items.map(i => <SelectItem key={i.id} value={i.id}>{i.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Unit *</Label>
              <Select value={form.unit_id} onValueChange={(v) => setForm({ ...form, unit_id: v })}>
                <SelectTrigger><SelectValue placeholder="Select unit" /></SelectTrigger>
                <SelectContent>
                  {units.map(u => <SelectItem key={u.id} value={u.id}>{u.symbol} - {u.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Conversion Factor</Label>
                <Input
                  type="number"
                  step="0.001"
                  value={form.conversion_factor}
                  onChange={(e) => setForm({ ...form, conversion_factor: parseFloat(e.target.value) || 1 })}
                />
              </div>
              <div className="flex items-end">
                <label className="flex items-center gap-2 cursor-pointer h-10">
                  <input
                    type="checkbox"
                    checked={form.is_primary}
                    onChange={(e) => setForm({ ...form, is_primary: e.target.checked })}
                    className="rounded"
                  />
                  <Star className={`w-4 h-4 ${form.is_primary ? 'text-sky-500 fill-sky-500' : 'text-slate-400'}`} />
                  <span className="text-sm">Primary Unit</span>
                </label>
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="bg-gradient-to-r from-sky-500 to-sky-600 hover:from-sky-600 hover:to-sky-700 text-white shadow-lg shadow-sky-200">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />Create</>}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

// Main Mappings Page
const MappingsPage = () => {
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const [activeTab, setActiveTab] = useState('item-supplier');

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: PAGE_BG }}>
    <div className="max-w-5xl mx-auto px-4 py-6 space-y-6">
      <FloatCard bg={HEADER_CARD.bg} accent={HEADER_CARD.accent} shadow={HEADER_CARD.shadow} style={{ padding: '20px 24px' }}>
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="sm" onClick={() => navigate('/settings/masters')}>
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div>
            <h1 className="text-2xl font-black text-slate-800 tracking-tight" data-testid="mappings-title">Data Mappings</h1>
            <p className="text-sm text-slate-500 mt-1">Configure item-supplier and item-unit relationships</p>
          </div>
        </div>
      </FloatCard>

      <FloatCard style={{ padding: '24px' }}>
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="mb-6">
            <TabsTrigger value="item-supplier" className="flex items-center gap-2">
              <IndianRupee className="w-4 h-4" />
              <span>Item-Supplier (Rates)</span>
            </TabsTrigger>
            <TabsTrigger value="item-unit" className="flex items-center gap-2">
              <Link2 className="w-4 h-4" />
              <span>Item-Unit</span>
            </TabsTrigger>
          </TabsList>

          <TabsContent value="item-supplier">
            <ItemSupplierMappingsTab hasPermission={hasPermission} />
          </TabsContent>
          <TabsContent value="item-unit">
            <ItemUnitMappingsTab hasPermission={hasPermission} />
          </TabsContent>
        </Tabs>
      </FloatCard>
    </div>
    </div>
  );
};

export default MappingsPage;
