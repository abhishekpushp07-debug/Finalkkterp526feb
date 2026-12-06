import React, { useState, useEffect, useCallback } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { GlobalHistoryButton } from '../components/access/GlobalHistory';
import { EquipmentAssignmentFields } from '../components/access/SourceFields';
import { 
  Plus, Edit, Search, X, Save, Loader2, Package, Scale, Truck, Users, 
  Folder, Receipt, Wrench, Building2, FileText, RefreshCw, Database, Shield, Layers
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { ReportModal } from '../components/ReportModal.jsx';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { formatRate } from '../services/reportMoney';
import { Switch } from '../components/ui/switch';
import { SearchableSelect } from '../components/SearchableSelect';
import { useItemCategories, CategoryChips, CategoryNames, KindBadge } from '../components/masters/ItemIdentity';
import { CategoryUnitPicker, RetiredMappingsNotice } from '../components/masters/CategoryUnits';
import { MastersOrderBar } from '../components/masters/MastersOrderBar';
import { ServicesTab } from '../components/masters/ServicesTab';
import { ScopedControl } from '../components/access/ScopedControl';
import { MasterRowActions } from '../components/masters/MasterRowActions';
import { BGPurposesTab } from '../components/masters/BGPurposesTab';
import { useInUse } from '../components/masters/useInUse';
import { SiteWorksTab } from '../components/masters/SiteWorksTab';
import { ClientCompaniesTab } from '../components/clientPortal/ClientCompaniesTab';

const API = `/api/masters`;

// API helpers
const mastersAPI = {
  // Units
  getUnits: (unitType) => axios.get(`${API}/units`, { params: { unit_type: unitType } }),
  createUnit: (data) => axios.post(`${API}/units`, data),
  updateUnit: (id, data) => axios.put(`${API}/units/${id}`, data),
  deleteUnit: (id) => axios.delete(`${API}/units/${id}`),
  // Item Categories
  toggleItemCategory: (id) => axios.patch(`${API}/item-categories/${id}/status`),
  createItemCategory: (data) => axios.post(`${API}/item-categories`, data),
  updateItemCategory: (id, data) => axios.put(`${API}/item-categories/${id}`, data),
  // Expense Categories
  getExpenseCategories: () => axios.get(`${API}/expense-categories`),
  createExpenseCategory: (data) => axios.post(`${API}/expense-categories`, data),
  updateExpenseCategory: (id, data) => axios.put(`${API}/expense-categories/${id}`, data),
  // Vehicles
  getVehicles: (type) => axios.get(`${API}/vehicles`, { params: { vehicle_type: type } }),
  createVehicle: (data) => axios.post(`${API}/vehicles`, data),
  updateVehicle: (id, data) => axios.put(`${API}/vehicles/${id}`, data),
  // Labour Categories
  getLabourCategories: () => axios.get(`${API}/labour-categories`),
  createLabourCategory: (data) => axios.post(`${API}/labour-categories`, data),
  updateLabourCategory: (id, data) => axios.put(`${API}/labour-categories/${id}`, data),
  // Equipment
  getEquipment: (type) => axios.get(`${API}/equipment`, { params: { equipment_type: type } }),
  createEquipment: (data) => axios.post(`${API}/equipment`, data),
  updateEquipment: (id, data) => axios.put(`${API}/equipment/${id}`, data),
  // HSN Codes
  getHSNCodes: (search) => axios.get(`${API}/hsn-codes`, { params: { search } }),
  createHSNCode: (data) => axios.post(`${API}/hsn-codes`, data),
  updateHSNCode: (id, data) => axios.put(`${API}/hsn-codes/${id}`, data),
  // Departments
  getDepartments: () => axios.get(`${API}/departments`),
  createDepartment: (data) => axios.post(`${API}/departments`, data),
  // Site-Party Mappings
  getSitePartyMappings: (siteId, partyId) => axios.get(`${API}/site-party-mappings`, { params: { site_id: siteId, party_id: partyId } }),
  createSitePartyMapping: (data) => axios.post(`${API}/site-party-mappings`, data),
  deleteSitePartyMapping: (id) => axios.delete(`${API}/site-party-mappings/${id}`),
  // Rate Contracts
  getRateContracts: (supplierId, itemId) => axios.get(`${API}/rate-contracts`, { params: { supplier_id: supplierId, item_id: itemId } }),
  createRateContract: (data) => axios.post(`${API}/rate-contracts`, data),
};

const UNIT_TYPES = ['weight', 'volume', 'count', 'length', 'area', 'time', 'pack', 'lumpsum', 'other'];
const VEHICLE_TYPES = ['truck', 'tipper', 'jcb', 'mixer', 'crane', 'dumper', 'car', 'bike', 'auto'];
const EQUIPMENT_TYPES = ['heavy', 'light', 'tools'];
const OWNER_TYPES = ['own', 'hired'];

// Units Tab Component: the first master. A unit is only name, symbol and type; item categories tick the units they use.
const UnitsTab = ({ hasPermission }) => {
  const [units, setUnits] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editItem, setEditItem] = useState(null);
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const { categories } = useItemCategories(true);
  const inUse = useInUse(`${API}/units/in-use`, hasPermission('masters.unit.delete'), units);
  const emptyForm = { name: '', symbol: '', unit_type: 'count', conversion_factor: 1, base_unit_id: '', item_category_ids: [] };
  const [form, setForm] = useState(emptyForm);

  const loadUnits = useCallback(async () => {
    setLoading(true);
    try {
      const res = await mastersAPI.getUnits(typeFilter || undefined);
      setUnits(res.data.units || []);
    } catch { toast.error('Failed to load units'); }
    finally { setLoading(false); }
  }, [typeFilter]);

  useEffect(() => { loadUnits(); }, [loadUnits]);

  const openCreate = () => {
    setEditItem(null);
    setForm(emptyForm);
    setDialogOpen(true);
  };

  const openEdit = (item) => {
    setEditItem(item);
    setForm({ name: item.name, symbol: item.symbol, unit_type: item.unit_type, conversion_factor: item.conversion_factor || 1,
      base_unit_id: item.base_unit_id || '', item_category_ids: item.item_category_ids || [] });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    if (!form.name || !form.symbol) { toast.error('Name and Symbol are required'); return; }
    if (form.base_unit_id && !(Number(form.conversion_factor) > 0)) { toast.error('Conversion zero se bada hona chahiye'); return; }
    setSaving(true);
    try {
      const { item_category_ids, ...fields } = form;
      const payload = { ...fields, base_unit_id: form.base_unit_id || null, conversion_factor: form.base_unit_id ? Number(form.conversion_factor) : 1, ...(editItem ? { item_category_ids } : {}) };
      if (editItem) {
        await mastersAPI.updateUnit(editItem.id, payload);
        toast.success('Unit updated');
      } else {
        await mastersAPI.createUnit(payload);
        toast.success('Unit created');
      }
      setDialogOpen(false);
      loadUnits();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setSaving(false); }
  };

  const filtered = units.filter(u => !search || u.name.toLowerCase().includes(search.toLowerCase()) || u.symbol.toLowerCase().includes(search.toLowerCase()));
  const baseChoices = units.filter(u => u.unit_type === form.unit_type && !u.base_unit_id && u.id !== editItem?.id);
  const baseSymbol = units.find(u => u.id === form.base_unit_id)?.symbol;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex w-full flex-wrap items-center gap-2 sm:w-auto">
          <div className="relative min-w-0 flex-1 sm:flex-none">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search..." className="pl-10 w-full sm:w-48" data-testid="search-units" />
          </div>
          <Select value={typeFilter || "all"} onValueChange={(v) => setTypeFilter(v === "all" ? "" : v)}>
            <SelectTrigger className="w-full sm:w-40"><SelectValue placeholder="All Types" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Types</SelectItem>
              {UNIT_TYPES.map(t => <SelectItem key={t} value={t} className="capitalize">{t}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        {hasPermission('masters.unit.create') && (
          <Button onClick={openCreate} size="sm" className="btn-glossy-primary" data-testid="new-unit-btn">
            <Plus className="w-4 h-4 mr-1" />Add Unit
          </Button>
        )}
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-48"><Loader2 className="w-8 h-8 animate-spin text-sky-500" /></div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-12" data-testid="units-empty"><Scale className="w-12 h-12 mx-auto text-slate-300 mb-2" /><p className="font-medium text-slate-600">{units.length ? 'Is naam ka unit nahi mila' : 'Yahan se shuru kijiye'}</p>{!units.length && <p className="text-sm text-slate-500">Sabse pehle units banaiye (jaise Kg, Bag, Nos). Phir Item Categories mein un par tick kijiye.</p>}</div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {filtered.map(unit => (
            <div key={unit.id} className="min-w-0 bg-white rounded-lg border p-3 hover:shadow-md transition-shadow" data-testid={`unit-card-${unit.id}`}>
              <div className="flex flex-wrap items-start justify-between gap-2 sm:flex-nowrap">
                <div className="min-w-0 flex-1 basis-40 space-y-1.5 sm:flex-initial sm:basis-auto">
                  <p className="[overflow-wrap:anywhere]" data-testid={`unit-title-${unit.id}`}><span className="font-bold text-lg text-sky-600">{unit.symbol}</span><span className="ml-2 text-sm text-slate-600">{unit.name}</span></p>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-500 capitalize">{unit.unit_type}</span>
                    {unit.base_unit_symbol && <span className="text-xs font-medium text-slate-700" data-testid={`unit-conversion-${unit.id}`}>1 {unit.symbol} = {unit.conversion_factor} {unit.base_unit_symbol}</span>}
                  </div>
                  <CategoryNames ids={unit.item_category_ids} categories={categories} testId={`unit-categories-${unit.id}`} />
                  {!unit.item_category_ids?.length && <p className="text-xs font-medium text-amber-700" data-testid={`unit-no-category-${unit.id}`}>Kisi category ne tick nahi kiya: abhi kahin chunne ko nahi aayega</p>}
                </div>
                <div className="flex shrink-0 items-center">
                  {hasPermission('masters.unit.edit') && (
                    <Button data-access-action="edit" data-testid={`edit-unit-${unit.id}`} aria-label="Edit unit" size="icon" variant="ghost" onClick={() => openEdit(unit)}><Edit className="w-4 h-4" /></Button>
                  )}
                  <MasterRowActions module="units" record={unit} name={`unit ${unit.symbol}`} permission="masters.unit.delete" canDelete={hasPermission('masters.unit.delete')}
                    deletePath={`${API}/units/${unit.id}`} inUse={inUse[unit.id]} compactHistory onDeleted={loadUnits} testId={`unit-${unit.id}`} />
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      <ReportModal open={dialogOpen} onClose={() => setDialogOpen(false)} title="Unit" palette={PALETTE[0]} size="md" testId="masters-dialog">
          <DialogHeader><DialogTitle>{editItem ? 'Edit Unit' : 'New Unit'}</DialogTitle></DialogHeader>
          {editItem && <GlobalHistoryButton module="units" recordId={editItem.id} testId="unit-edit-history" />}
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2"><Label>Name *</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Kilogram" data-testid="unit-name" /></div>
              <div className="space-y-2"><Label>Symbol *</Label><Input value={form.symbol} onChange={(e) => setForm({ ...form, symbol: e.target.value })} placeholder="Kg" data-testid="unit-symbol" /></div>
              <div className="col-span-2 space-y-2">
                <Label>Type</Label>
                <Select value={form.unit_type} onValueChange={(v) => setForm({ ...form, unit_type: v, base_unit_id: '' })}>
                  <SelectTrigger data-testid="unit-type"><SelectValue /></SelectTrigger>
                  <SelectContent>{UNIT_TYPES.map(t => <SelectItem key={t} value={t} className="capitalize">{t}</SelectItem>)}</SelectContent>
                </Select>
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-2">
              <Label>Pakka hisaab (optional)</Label>
              <p className="text-xs text-slate-500">Jaise 1 Tonne = 1000 Kg. Aisi units ka stock ek saath judta hai. Pieces ya bag jaisi unit ko khali chhodiye: uska stock alag line mein rahega.</p>
              <div className="flex flex-wrap items-center gap-2 text-sm">
                <span className="font-medium text-slate-700">1 {form.symbol || 'unit'} =</span>
                <Input type="number" step="0.0001" min="0" className="w-28" disabled={!form.base_unit_id} value={form.conversion_factor} onChange={(e) => setForm({ ...form, conversion_factor: e.target.value })} data-testid="unit-conversion-factor" />
                <SearchableSelect testId="unit-base" className="w-52" value={form.base_unit_id || 'none'} placeholder="Base unit"
                  onChange={(v) => setForm({ ...form, base_unit_id: v === 'none' ? '' : v })}
                  options={[{ value: 'none', label: 'Koi base nahi' }, ...baseChoices.map(u => ({ value: u.id, label: `${u.symbol} - ${u.name}` }))]} />
                {baseSymbol && <span className="text-xs text-slate-500">Stock {baseSymbol} mein rahega</span>}
              </div>
            </div>
            {editItem ? (
              <div className="space-y-2" data-testid="unit-used-by">
                <Label>Kaun-si categories ise istemal karti hain</Label>
                <p className="text-xs text-slate-500">Yahan se bhi badal sakte hain; category ke form mein unit par tick karna bhi yahi kaam karta hai.</p>
                <CategoryChips categories={categories} value={form.item_category_ids} onChange={(ids) => setForm({ ...form, item_category_ids: ids })} testId="unit-categories" />
              </div>
            ) : <p className="rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-600" data-testid="unit-create-hint">Category abhi nahi poochi jati. Unit banane ke baad Item Categories mein is par tick kijiye, tab yeh us category ke items ke saath dikhega.</p>}
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="btn-glossy-primary" data-testid="save-unit-btn">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editItem ? 'Update' : 'Create'}</>}
            </Button>
          </div>
      </ReportModal>
    </div>
  );
};

// Item Categories Tab Component: made after units. Material keeps stock, Service does not; its unit ticks are the mapping.
const ItemCategoriesTab = ({ hasPermission, goTab }) => {
  const { categories, loading, reload: loadCategories } = useItemCategories(true);
  const inUse = useInUse(`${API}/item-categories/in-use`, hasPermission('masters.item_category.delete'), categories);
  const [units, setUnits] = useState([]);
  useEffect(() => { mastersAPI.getUnits().then(res => setUnits(res.data.units || [])).catch(() => {}); }, []);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editItem, setEditItem] = useState(null);
  const [form, setForm] = useState({ name: '', code: '', description: '', kind: 'material', unit_ids: [] });

  const openCreate = () => {
    setEditItem(null);
    setForm({ name: '', code: '', description: '', kind: 'material', unit_ids: [] });
    setDialogOpen(true);
  };

  const openEdit = (item) => {
    setEditItem(item);
    setForm({ name: item.name, code: item.code || '', description: item.description || '', kind: item.kind || 'material', unit_ids: item.unit_ids || [] });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    if (!form.name) { toast.error('Name is required'); return; }
    if (!form.unit_ids.length) { toast.error('Kam se kam ek unit par tick kijiye'); return; }
    setSaving(true);
    try {
      if (editItem) {
        await mastersAPI.updateItemCategory(editItem.id, form);
        toast.success('Category updated');
      } else {
        await mastersAPI.createItemCategory(form);
        toast.success('Category created');
      }
      setDialogOpen(false);
      loadCategories();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setSaving(false); }
  };

  const toggleStatus = async (cat) => {
    try {
      const res = await mastersAPI.toggleItemCategory(cat.id);
      if (res.data.warning) toast.warning(res.data.warning); else toast.success(res.data.status === 'active' ? 'Category activated' : 'Category deactivated');
      loadCategories();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to change status'); }
  };

  const kindLocked = Boolean(editItem?.counts?.items);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm text-slate-500" data-testid="item-category-count">{categories.filter(c => c.status === 'active').length} active · {categories.length} total</p>
        {hasPermission('masters.item_category.create') && (
          <Button onClick={openCreate} size="sm" className="btn-glossy-primary" data-testid="new-item-category-btn">
            <Plus className="w-4 h-4 mr-1" />Add Category
          </Button>
        )}
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-48"><Loader2 className="w-8 h-8 animate-spin text-sky-500" /></div>
      ) : categories.length === 0 ? (
        <div className="text-center py-12" data-testid="item-categories-empty"><Folder className="w-12 h-12 mx-auto text-slate-300 mb-2" />{units.length ? <><p className="text-slate-600 font-medium">Ab item category banaiye</p><p className="text-sm text-slate-500">Jaise Iron, Cement, Labour Work. Category ke form mein uski units par tick kijiye; item aur party isi se judte hain.</p></>
          : <><p className="text-slate-600 font-medium">Pehle Units banaiye</p><p className="text-sm text-slate-500">Category ke form mein units par tick lagta hai, isliye pehle kam se kam ek unit chahiye.</p><ScopedControl as={Button} policy={{ action: 'local' }} size="sm" variant="outline" className="mt-3" onClick={() => goTab('units')} data-testid="categories-go-units">Units kholo</ScopedControl></>}</div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {categories.map(cat => (
            <div key={cat.id} className={`min-w-0 rounded-xl border p-4 transition-shadow hover:shadow-md ${cat.status === 'active' ? 'bg-white border-slate-200' : 'bg-slate-50 border-dashed border-slate-300'}`} data-testid={`category-card-${cat.id}`}>
              <div className="flex flex-wrap items-start justify-between gap-2 sm:flex-nowrap">
                <div className="min-w-0 flex-1 basis-40 space-y-1.5 sm:flex-initial sm:basis-auto">
                  <p className={`font-semibold truncate ${cat.status === 'active' ? 'text-slate-900' : 'text-slate-500'}`}>{cat.name}{cat.code && <span className="ml-2 text-xs font-normal text-slate-500">{cat.code}</span>}</p>
                  <KindBadge kind={cat.kind} />
                  <p className="text-xs text-slate-600" data-testid={`category-counts-${cat.id}`}>{cat.counts?.items || 0} items · {cat.counts?.units || 0} units · {cat.counts?.parties || 0} parties</p>
                  {cat.units?.length ? <p className="text-xs font-medium text-slate-700 break-words" data-testid={`category-units-${cat.id}`}>Units: {cat.units.map(u => u.symbol).join(', ')}</p>
                    : <span className="inline-block rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800" data-testid={`category-no-units-${cat.id}`}>unit nahi</span>}
                </div>
                <div className="flex shrink-0 items-center">
                  {hasPermission('masters.item_category.edit') && (
                    <Button data-testid={`edit-item-category-${cat.id}`} aria-label="Edit item category" size="icon" variant="ghost" onClick={() => openEdit(cat)}><Edit className="w-4 h-4" /></Button>
                  )}
                  <MasterRowActions module="item_categories" record={cat} name={`category ${cat.name}`} permission="masters.item_category.delete" canDelete={hasPermission('masters.item_category.delete')}
                    deletePath={`${API}/item-categories/${cat.id}`} inUse={inUse[cat.id]} compactHistory onDeleted={loadCategories} testId={`item-category-${cat.id}`} />
                </div>
              </div>
              <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-3">
                <span className={`text-xs font-semibold ${cat.status === 'active' ? 'text-emerald-700' : 'text-slate-500'}`} data-testid={`category-status-${cat.id}`}>{cat.status === 'active' ? 'Active' : 'Inactive'}</span>
                {hasPermission('masters.item_category.edit') && (
                  <Switch checked={cat.status === 'active'} onCheckedChange={() => toggleStatus(cat)} aria-label="Category active" data-testid={`toggle-item-category-${cat.id}`} />
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      <ReportModal open={dialogOpen} onClose={() => setDialogOpen(false)} title="Item Category" palette={PALETTE[0]} size="md" testId="masters-dialog">
          <DialogHeader><DialogTitle>{editItem ? 'Edit Category' : 'New Category'}</DialogTitle></DialogHeader>
          {editItem && <GlobalHistoryButton module="item_categories" recordId={editItem.id} testId="item-category-history" />}
          <div className="space-y-4">
            <div className="space-y-2"><Label>Name *</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Category name" data-testid="category-name" /></div>
            <div className="space-y-2">
              <Label>Type *</Label>
              <div className="grid grid-cols-2 gap-2">
                {[['material', 'Material', 'Stock banta hai'], ['service', 'Service', 'Stock nahi banta']].map(([value, label, hint]) => (
                  <button type="button" key={value} disabled={kindLocked} aria-pressed={form.kind === value} data-testid={`category-kind-${value}`}
                    onClick={() => setForm({ ...form, kind: value })}
                    className={`rounded-xl border px-3 py-2.5 text-left transition-colors duration-150 disabled:opacity-60 ${form.kind === value ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-slate-500'}`}>
                    <span className="block text-sm font-semibold">{label}</span>
                    <span className="block text-xs opacity-80">{hint}</span>
                  </button>
                ))}
              </div>
              {kindLocked && <p className="text-xs text-amber-700">Is category mein items hain, isliye type badal nahi sakte.</p>}
            </div>
            <div className="space-y-2">
              <Label>Is category ki units *</Label>
              <CategoryUnitPicker units={units} value={form.unit_ids} onChange={(ids) => setForm(f => ({ ...f, unit_ids: ids }))} canAddUnit={hasPermission('masters.unit.create')}
                onUnitAdded={(unit) => { setUnits(list => [...list, unit]); setForm(f => ({ ...f, unit_ids: [...f.unit_ids, unit.id] })); }} />
            </div>
            <div className="space-y-2"><Label>Code</Label><Input value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="CEM" data-testid="category-code" /></div>
            <div className="space-y-2"><Label>Description</Label><Input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Optional" /></div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="btn-glossy-primary" data-testid="save-category-btn">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editItem ? 'Update' : 'Create'}</>}
            </Button>
          </div>
      </ReportModal>
    </div>
  );
};

// Kharch Categories Tab: one list for Wallet Spend and Daily Kharch (owner rule); Payment only for Individual wallet spends.
const blankKharch = () => ({ name: '', code: '', gl_code: '', is_reimbursable: false, requires_approval: false, show_in_wallet: true, show_in_daily_kharch: true });
const KharchTick = ({ on, testId }) => <span data-testid={testId} className={`inline-flex rounded-full px-2 py-0.5 text-xs font-semibold ${on ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100 text-slate-400'}`}>{on ? 'Haan' : 'Nahi'}</span>;

const ExpenseCategoriesTab = ({ hasPermission }) => {
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editItem, setEditItem] = useState(null);
  const [form, setForm] = useState(blankKharch());
  const inUse = useInUse(`${API}/expense-categories/in-use`, hasPermission('masters.expense_category.delete'), categories);

  const loadCategories = useCallback(async () => {
    setLoading(true);
    try {
      const res = await mastersAPI.getExpenseCategories();
      const rows = res.data.categories || [];
      setCategories(rows.slice().sort((a, b) => Number(Boolean(b.individual_only)) - Number(Boolean(a.individual_only)) || Number(Boolean(b.kharch_default)) - Number(Boolean(a.kharch_default)) || a.name.localeCompare(b.name)));
    } catch { toast.error('Kharch categories load nahi hui'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { loadCategories(); }, [loadCategories]);

  const openCreate = () => { setEditItem(null); setForm(blankKharch()); setDialogOpen(true); };
  const openEdit = (item) => {
    setEditItem(item);
    setForm({ name: item.name, code: item.code || '', gl_code: item.gl_code || '', is_reimbursable: item.is_reimbursable || false, requires_approval: item.requires_approval || false,
      show_in_wallet: item.show_in_wallet !== false, show_in_daily_kharch: item.show_in_daily_kharch !== false });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    if (!form.name.trim()) { toast.error('Category ka naam likhiye'); return; }
    if (!form.show_in_wallet && !form.show_in_daily_kharch) { toast.error('Kam se kam ek jagah tick kijiye: Wallet Spend ya Daily Kharch'); return; }
    setSaving(true);
    try {
      if (editItem) { await mastersAPI.updateExpenseCategory(editItem.id, form); toast.success('Category badal gayi'); }
      else { await mastersAPI.createExpenseCategory(form); toast.success('Category jud gayi'); }
      setDialogOpen(false);
      loadCategories();
    } catch (e) { toast.error(e.response?.data?.detail || 'Save nahi hua'); }
    finally { setSaving(false); }
  };
  const fixed = Boolean(editItem?.individual_only);

  return (
    <div className="space-y-4" data-testid="kharch-categories-tab">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-semibold text-slate-700">{categories.length} Kharch Categories</p>
          <p className="text-xs text-slate-500">Ek hi list: Wallet Spend aur Daily Kharch dono yahin se. "Payment" sirf Individual (party ko diya) wallet kharch me aata hai.</p>
        </div>
        {hasPermission('masters.expense_category.create') && (
          <Button onClick={openCreate} size="sm" className="btn-glossy-primary" data-testid="new-expense-category-btn">
            <Plus className="w-4 h-4 mr-1" />Nayi Category
          </Button>
        )}
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-48"><Loader2 className="w-8 h-8 animate-spin text-sky-500" /></div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full table-glossy" data-testid="kharch-categories-table">
            <thead><tr><th>Naam</th><th>Wallet Spend me dikhe</th><th>Daily Kharch me dikhe</th><th>Code</th><th>Flags</th><th>Actions</th></tr></thead>
            <tbody>
              {categories.map(cat => (
                <tr key={cat.id} data-testid={`kharch-category-row-${cat.id}`}>
                  <td className="font-medium text-slate-800">
                    {cat.name}
                    {cat.kharch_default && <span className="ml-2 rounded bg-sky-100 px-1.5 py-0.5 text-[10px] font-bold text-sky-700">DEFAULT</span>}
                    {cat.individual_only && <span className="ml-1 rounded bg-indigo-100 px-1.5 py-0.5 text-[10px] font-bold text-indigo-700" data-testid={`kharch-individual-only-${cat.id}`}>SIRF INDIVIDUAL</span>}
                  </td>
                  <td><KharchTick on={cat.show_in_wallet !== false} testId={`kharch-wallet-flag-${cat.id}`} /></td>
                  <td><KharchTick on={cat.show_in_daily_kharch !== false} testId={`kharch-daily-flag-${cat.id}`} /></td>
                  <td className="text-sm text-slate-500">{cat.code || '-'}</td>
                  <td>
                    {cat.is_reimbursable && <span className="px-2 py-0.5 rounded bg-green-100 text-green-700 text-xs mr-1">Reimb.</span>}
                    {cat.requires_approval && <span className="px-2 py-0.5 rounded bg-orange-100 text-orange-700 text-xs">Approval</span>}
                  </td>
                  <td className="whitespace-nowrap">{hasPermission('masters.expense_category.edit') && <Button data-access-action="edit" data-testid={`edit-expense-category-${cat.id}`} aria-label="Edit kharch category" size="sm" variant="ghost" onClick={() => openEdit(cat)}><Edit className="w-4 h-4" /></Button>}
                    <MasterRowActions module="expense_categories" record={cat} name={`kharch category ${cat.name}`} permission="masters.expense_category.delete" canDelete={hasPermission('masters.expense_category.delete')}
                      deletePath={`${API}/expense-categories/${cat.id}`} lockedReason={cat.individual_only ? 'Payment category is never deleted: it is the default of Individual wallet spends' : ''} inUse={inUse[cat.id]} onDeleted={loadCategories} testId={`kharch-category-${cat.id}`} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <ReportModal open={dialogOpen} onClose={() => setDialogOpen(false)} title={editItem ? 'Kharch Category badliye' : 'Nayi Kharch Category'} palette={PALETTE[0]} size="md" testId="masters-dialog">
          {editItem && <GlobalHistoryButton module="expense_categories" recordId={editItem.id} testId="expense-category-history" />}
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2 space-y-2"><Label>Naam *</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Jaise: Diesel, Mess" data-testid="kharch-category-name" /></div>
              <div className="space-y-2"><Label>Code</Label><Input value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="FUEL" /></div>
              <div className="space-y-2"><Label>GL Code</Label><Input value={form.gl_code} onChange={(e) => setForm({ ...form, gl_code: e.target.value })} placeholder="5001" /></div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-2" data-testid="kharch-category-scope">
              <p className="text-xs font-semibold text-slate-600">Kahan dikhe?</p>
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={form.show_in_wallet} disabled={fixed} onChange={(e) => setForm({ ...form, show_in_wallet: e.target.checked })} className="rounded" data-testid="kharch-category-show-wallet" />
                <span className="text-sm">Wallet Spend me dikhe</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={form.show_in_daily_kharch} disabled={fixed} onChange={(e) => setForm({ ...form, show_in_daily_kharch: e.target.checked })} className="rounded" data-testid="kharch-category-show-daily" />
                <span className="text-sm">Daily Kharch me dikhe</span>
              </label>
              {fixed && <p className="text-[11px] text-indigo-700" data-testid="kharch-category-fixed-note">Payment sirf Individual (party ko diya) wallet kharch ke liye hai; isliye yeh tick badle nahi jaate.</p>}
            </div>
            <div className="flex gap-4">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={form.is_reimbursable} onChange={(e) => setForm({ ...form, is_reimbursable: e.target.checked })} className="rounded" />
                <span className="text-sm">Reimbursable</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={form.requires_approval} onChange={(e) => setForm({ ...form, requires_approval: e.target.checked })} className="rounded" />
                <span className="text-sm">Requires Approval</span>
              </label>
            </div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="btn-glossy-primary" data-testid="kharch-category-save">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editItem ? 'Update' : 'Create'}</>}
            </Button>
          </div>
      </ReportModal>
    </div>
  );
};

// Vehicles Tab
const VehiclesTab = ({ hasPermission }) => {
  const [vehicles, setVehicles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editItem, setEditItem] = useState(null);
  const [search, setSearch] = useState('');
  const [form, setForm] = useState({ vehicle_no: '', vehicle_type: 'truck', owner_type: 'own', capacity: '' });

  const loadVehicles = useCallback(async () => {
    setLoading(true);
    try {
      const res = await mastersAPI.getVehicles();
      setVehicles(res.data.vehicles || []);
    } catch { toast.error('Failed to load vehicles'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { loadVehicles(); }, [loadVehicles]);

  const openCreate = () => {
    setEditItem(null);
    setForm({ vehicle_no: '', vehicle_type: 'truck', owner_type: 'own', capacity: '' });
    setDialogOpen(true);
  };

  const openEdit = (item) => {
    setEditItem(item);
    setForm({ vehicle_no: item.vehicle_no, vehicle_type: item.vehicle_type, owner_type: item.owner_type, capacity: item.capacity || '' });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    if (!form.vehicle_no) { toast.error('Vehicle number is required'); return; }
    setSaving(true);
    try {
      if (editItem) {
        await mastersAPI.updateVehicle(editItem.id, form);
        toast.success('Vehicle updated');
      } else {
        await mastersAPI.createVehicle(form);
        toast.success('Vehicle created');
      }
      setDialogOpen(false);
      loadVehicles();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setSaving(false); }
  };

  const filtered = vehicles.filter(v => !search || v.vehicle_no.toLowerCase().includes(search.toLowerCase()));

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search vehicles..." className="pl-10 w-48" />
        </div>
        {hasPermission('masters.vehicle.create') && (
          <Button onClick={openCreate} size="sm" className="btn-glossy-primary" data-testid="new-vehicle-btn">
            <Plus className="w-4 h-4 mr-1" />Add Vehicle
          </Button>
        )}
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-48"><Loader2 className="w-8 h-8 animate-spin text-sky-500" /></div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-12"><Truck className="w-12 h-12 mx-auto text-slate-300 mb-2" /><p className="text-slate-500">No vehicles found</p></div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {filtered.map(v => (
            <div key={v.id} data-testid={`vehicle-card-${v.id}`} className="bg-white rounded-lg border p-3 hover:shadow-md transition-shadow" onClick={() => hasPermission('masters.vehicle.edit') && openEdit(v)}>
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-sky-100 to-blue-100 flex items-center justify-center">
                  <Truck className="w-5 h-5 text-sky-600" />
                </div>
                <div className="flex-1">
                  <p className="font-bold text-slate-800">{v.vehicle_no}</p>
                  <div className="flex gap-2 text-xs">
                    <span className="px-2 py-0.5 rounded bg-slate-100 capitalize">{v.vehicle_type}</span>
                    <span className={`px-2 py-0.5 rounded ${v.owner_type === 'own' ? 'bg-green-100 text-green-700' : 'bg-orange-100 text-orange-700'}`}>{v.owner_type}</span>
                  </div>
                </div>
                {hasPermission('masters.vehicle.edit') && <Button size="icon" variant="ghost" data-access-action="edit" aria-label="Edit vehicle" data-testid={`edit-vehicle-${v.id}`} onClick={e => { e.stopPropagation(); openEdit(v); }}><Edit className="w-4 h-4" /></Button>}
                <MasterRowActions module="vehicles" record={v} name={`vehicle ${v.vehicle_no}`} permission="masters.vehicle.delete" canDelete={hasPermission('masters.vehicle.delete')}
                  deletePath={`${API}/vehicles/${v.id}`} onDeleted={loadVehicles} testId={`vehicle-${v.id}`} />
              </div>
            </div>
          ))}
        </div>
      )}

      <ReportModal open={dialogOpen} onClose={() => setDialogOpen(false)} title="Vehicle" palette={PALETTE[0]} size="md" testId="masters-dialog">
          <DialogHeader><DialogTitle>{editItem ? 'Edit Vehicle' : 'New Vehicle'}</DialogTitle></DialogHeader>
          {editItem && <GlobalHistoryButton module="vehicles" recordId={editItem.id} testId="vehicle-edit-history" />}
          <div className="space-y-4">
            <div className="space-y-2"><Label>Vehicle Number *</Label><Input value={form.vehicle_no} onChange={(e) => setForm({ ...form, vehicle_no: e.target.value.toUpperCase() })} placeholder="GJ01AB1234" /></div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Vehicle Type</Label>
                <Select value={form.vehicle_type} onValueChange={(v) => setForm({ ...form, vehicle_type: v })}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>{VEHICLE_TYPES.map(t => <SelectItem key={t} value={t} className="capitalize">{t}</SelectItem>)}</SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Owner Type</Label>
                <Select value={form.owner_type} onValueChange={(v) => setForm({ ...form, owner_type: v })}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>{OWNER_TYPES.map(t => <SelectItem key={t} value={t} className="capitalize">{t}</SelectItem>)}</SelectContent>
                </Select>
              </div>
            </div>
            <div className="space-y-2"><Label>Capacity</Label><Input value={form.capacity} onChange={(e) => setForm({ ...form, capacity: e.target.value })} placeholder="10 MT" /></div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="btn-glossy-primary">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editItem ? 'Update' : 'Create'}</>}
            </Button>
          </div>
      </ReportModal>
    </div>
  );
};

// Labour Categories Tab
const LabourCategoriesTab = ({ hasPermission }) => {
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editItem, setEditItem] = useState(null);
  const [form, setForm] = useState({ name: '', code: '', daily_rate: 0, overtime_rate: 0 });

  const loadCategories = useCallback(async () => {
    setLoading(true);
    try {
      const res = await mastersAPI.getLabourCategories();
      setCategories(res.data.categories || []);
    } catch { toast.error('Failed to load categories'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { loadCategories(); }, [loadCategories]);

  const handleSave = async () => {
    if (!form.name) { toast.error('Name is required'); return; }
    setSaving(true);
    try {
      if (editItem) { await mastersAPI.updateLabourCategory(editItem.id, form); toast.success('Category updated'); }
      else { await mastersAPI.createLabourCategory(form); toast.success('Category created'); }
      setDialogOpen(false);
      loadCategories();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setSaving(false); }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-500">{categories.length} labour categories</p>
        {hasPermission('masters.labour_category.create') && (
          <Button onClick={() => { setEditItem(null); setForm({ name: '', code: '', daily_rate: 0, overtime_rate: 0 }); setDialogOpen(true); }} size="sm" className="btn-glossy-primary" data-testid="new-labour-category-btn">
            <Plus className="w-4 h-4 mr-1" />Add Category
          </Button>
        )}
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-48"><Loader2 className="w-8 h-8 animate-spin text-sky-500" /></div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full table-glossy">
            <thead><tr><th>Code</th><th>Name</th><th className="text-right">Daily Rate</th><th className="text-right">OT Rate</th><th>Actions</th></tr></thead>
            <tbody>
              {categories.map(cat => (
                <tr key={cat.id} data-testid={`labour-category-row-${cat.id}`}>
                  <td className="font-medium text-slate-500">{cat.code || '-'}</td>
                  <td className="font-medium text-slate-800">{cat.name}</td>
                  <td className="text-right">{formatRate(cat.daily_rate)}</td>
                  <td className="text-right">{formatRate(cat.overtime_rate)}/hr</td>
                  <td className="whitespace-nowrap">
                    {hasPermission('masters.labour_category.edit') && <Button size="sm" variant="ghost" data-access-action="edit" aria-label="Edit labour category" data-testid={`edit-labour-category-${cat.id}`}
                      onClick={() => { setEditItem(cat); setForm({ name: cat.name, code: cat.code || '', daily_rate: cat.daily_rate || 0, overtime_rate: cat.overtime_rate || 0 }); setDialogOpen(true); }}><Edit className="w-4 h-4" /></Button>}
                    <MasterRowActions module="labour_categories" record={cat} name={`labour category ${cat.name}`} permission="masters.labour_category.delete" canDelete={hasPermission('masters.labour_category.delete')}
                      deletePath={`${API}/labour-categories/${cat.id}`} onDeleted={loadCategories} testId={`labour-category-${cat.id}`} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <ReportModal open={dialogOpen} onClose={() => setDialogOpen(false)} title="Labour Category" palette={PALETTE[0]} size="md" testId="masters-dialog">
          <DialogHeader><DialogTitle>{editItem ? 'Edit Labour Category' : 'New Labour Category'}</DialogTitle></DialogHeader>
          {editItem && <GlobalHistoryButton module="labour_categories" recordId={editItem.id} testId="labour-category-edit-history" />}
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2 space-y-2"><Label>Name *</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Mistry / Mason" data-testid="labour-category-name" /></div>
              <div className="space-y-2"><Label>Code</Label><Input value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="MSTY" /></div>
              <div className="space-y-2"><Label>Daily Rate (₹)</Label><Input type="number" value={form.daily_rate} onChange={(e) => setForm({ ...form, daily_rate: parseFloat(e.target.value) || 0 })} /></div>
              <div className="col-span-2 space-y-2"><Label>Overtime Rate (₹/hr)</Label><Input type="number" value={form.overtime_rate} onChange={(e) => setForm({ ...form, overtime_rate: parseFloat(e.target.value) || 0 })} /></div>
            </div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="btn-glossy-primary" data-testid="save-labour-category-btn">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editItem ? 'Update' : 'Create'}</>}
            </Button>
          </div>
      </ReportModal>
    </div>
  );
};

// Equipment Tab
const EquipmentTab = ({ hasPermission }) => {
  const [equipment, setEquipment] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editItem, setEditItem] = useState(null);
  const [form, setForm] = useState({ name: '', code: '', equipment_type: 'heavy', owner_type: 'own', hourly_rate: 0, daily_rate: 0 });

  const loadEquipment = useCallback(async () => {
    setLoading(true);
    try {
      const res = await mastersAPI.getEquipment();
      setEquipment(res.data.equipment || []);
    } catch { toast.error('Failed to load equipment'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { loadEquipment(); }, [loadEquipment]);

  const handleSave = async () => {
    if (!form.name) { toast.error('Name is required'); return; }
    setSaving(true);
    try {
      if (editItem) { await mastersAPI.updateEquipment(editItem.id, form); toast.success('Equipment updated'); }
      else { await mastersAPI.createEquipment(form); toast.success('Equipment created'); }
      setDialogOpen(false);
      loadEquipment();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setSaving(false); }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-500">{equipment.length} equipment items</p>
        {hasPermission('masters.equipment.create') && (
          <Button onClick={() => { setEditItem(null); setForm({ name: '', code: '', equipment_type: 'heavy', owner_type: 'own', hourly_rate: 0, daily_rate: 0 }); setDialogOpen(true); }} size="sm" className="btn-glossy-primary" data-testid="new-equipment-btn">
            <Plus className="w-4 h-4 mr-1" />Add Equipment
          </Button>
        )}
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-48"><Loader2 className="w-8 h-8 animate-spin text-sky-500" /></div>
      ) : equipment.length === 0 ? (
        <div className="text-center py-12"><Wrench className="w-12 h-12 mx-auto text-slate-300 mb-2" /><p className="text-slate-500">No equipment found</p></div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {equipment.map(eq => (
            <div key={eq.id} className="bg-white rounded-lg border p-3" data-testid={`equipment-card-${eq.id}`}>
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-emerald-100 to-teal-100 flex items-center justify-center">
                  <Wrench className="w-5 h-5 text-emerald-600" />
                </div>
                <div className="flex-1">
                  <p className="font-medium text-slate-800">{eq.name}</p>
                  <div className="flex gap-2 text-xs">
                    <span className="px-2 py-0.5 rounded bg-slate-100 capitalize">{eq.equipment_type}</span>
                    <span className={`px-2 py-0.5 rounded ${eq.owner_type === 'own' ? 'bg-green-100 text-green-700' : 'bg-orange-100 text-orange-700'}`}>{eq.owner_type}</span>
                  </div>
                  <p className="text-xs text-slate-500 mt-1">{formatRate(eq.hourly_rate)}/hr • {formatRate(eq.daily_rate)}/day</p>
                  <p className="text-xs text-slate-500" data-testid={`equipment-current-site-${eq.id}`}>{eq.current_site_name || 'Unassigned'}</p>
                </div>
                <div className="flex shrink-0 items-center self-start">
                  {hasPermission('masters.equipment.edit') && <Button size="icon" variant="ghost" data-access-action="edit" aria-label="Edit equipment" data-testid={`edit-equipment-${eq.id}`}
                    onClick={() => { setEditItem(eq); setForm({ name: eq.name, code: eq.code || '', equipment_type: eq.equipment_type || 'heavy', owner_type: eq.owner_type || 'own', owner_party_id: eq.owner_party_id || null, hourly_rate: eq.hourly_rate || 0, daily_rate: eq.daily_rate || 0, current_site_id: eq.current_site_id || null }); setDialogOpen(true); }}><Edit className="w-4 h-4" /></Button>}
                  <MasterRowActions module="equipment" record={eq} name={`equipment ${eq.name}`} permission="masters.equipment.delete" canDelete={hasPermission('masters.equipment.delete')}
                    deletePath={`${API}/equipment/${eq.id}`} onDeleted={loadEquipment} testId={`equipment-${eq.id}`} />
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      <ReportModal open={dialogOpen} onClose={() => setDialogOpen(false)} title="Equipment" palette={PALETTE[0]} size="md" testId="masters-dialog">
          <DialogHeader><DialogTitle>{editItem ? 'Edit Equipment' : 'New Equipment'}</DialogTitle></DialogHeader>
          {editItem && <GlobalHistoryButton module="equipment" recordId={editItem.id} testId="equipment-edit-history" />}
          <EquipmentAssignmentFields form={form} onAssignmentChange={setForm} />
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2 space-y-2"><Label>Name *</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="JCB / Excavator" data-testid="equipment-name" /></div>
              <div className="space-y-2"><Label>Code</Label><Input value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="JCB1" /></div>
              <div className="space-y-2">
                <Label>Type</Label>
                <Select value={form.equipment_type} onValueChange={(v) => setForm({ ...form, equipment_type: v })}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>{EQUIPMENT_TYPES.map(t => <SelectItem key={t} value={t} className="capitalize">{t}</SelectItem>)}</SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Owner Type</Label>
                <Select value={form.owner_type} onValueChange={(v) => setForm({ ...form, owner_type: v })}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>{OWNER_TYPES.map(t => <SelectItem key={t} value={t} className="capitalize">{t}</SelectItem>)}</SelectContent>
                </Select>
              </div>
              <div className="space-y-2"><Label>Hourly Rate (₹)</Label><Input type="number" value={form.hourly_rate} onChange={(e) => setForm({ ...form, hourly_rate: parseFloat(e.target.value) || 0 })} /></div>
              <div className="space-y-2"><Label>Daily Rate (₹)</Label><Input type="number" value={form.daily_rate} onChange={(e) => setForm({ ...form, daily_rate: parseFloat(e.target.value) || 0 })} /></div>
            </div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="btn-glossy-primary" data-testid="save-equipment-btn">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editItem ? 'Update' : 'Create'}</>}
            </Button>
          </div>
      </ReportModal>
    </div>
  );
};

// HSN Codes Tab
const HSNCodesTab = ({ hasPermission }) => {
  const [codes, setCodes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [search, setSearch] = useState('');
  const [editItem, setEditItem] = useState(null);
  const [form, setForm] = useState({ code: '', description: '', gst_rate: 18 });
  const inUse = useInUse(`${API}/hsn-codes/in-use`, hasPermission('masters.hsn_code.delete'), codes);

  const loadCodes = useCallback(async () => {
    setLoading(true);
    try {
      const res = await mastersAPI.getHSNCodes(search || undefined);
      setCodes(res.data.hsn_codes || []);
    } catch { toast.error('Failed to load HSN codes'); }
    finally { setLoading(false); }
  }, [search]);

  useEffect(() => { const timeout = setTimeout(loadCodes, 300); return () => clearTimeout(timeout); }, [loadCodes]);

  const handleSave = async () => {
    if (!form.code || !form.description) { toast.error('Code and description are required'); return; }
    setSaving(true);
    try {
      if (editItem) { await mastersAPI.updateHSNCode(editItem.id, form); toast.success('HSN code updated'); }
      else { await mastersAPI.createHSNCode(form); toast.success('HSN code created'); }
      setDialogOpen(false);
      loadCodes();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setSaving(false); }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search HSN..." className="pl-10 w-48" />
        </div>
        {hasPermission('masters.hsn_code.create') && (
          <Button onClick={() => { setEditItem(null); setForm({ code: '', description: '', gst_rate: 18 }); setDialogOpen(true); }} size="sm" className="btn-glossy-primary" data-testid="new-hsn-btn">
            <Plus className="w-4 h-4 mr-1" />Add HSN Code
          </Button>
        )}
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-48"><Loader2 className="w-8 h-8 animate-spin text-sky-500" /></div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full table-glossy">
            <thead><tr><th>HSN Code</th><th>Description</th><th className="text-right">GST Rate</th><th>Actions</th></tr></thead>
            <tbody>
              {codes.map(hsn => (
                <tr key={hsn.id} data-testid={`hsn-row-${hsn.id}`}>
                  <td className="font-bold text-sky-600">{hsn.code}</td>
                  <td className="text-slate-700">{hsn.description}</td>
                  <td className="text-right"><span className="px-2 py-0.5 rounded bg-amber-100 text-amber-700">{hsn.gst_rate}%</span></td>
                  <td className="whitespace-nowrap">
                    {hasPermission('masters.hsn_code.edit') && <Button size="sm" variant="ghost" data-access-action="edit" aria-label="Edit HSN code" data-testid={`edit-hsn-${hsn.id}`}
                      onClick={() => { setEditItem(hsn); setForm({ code: hsn.code, description: hsn.description || '', gst_rate: hsn.gst_rate ?? 0 }); setDialogOpen(true); }}><Edit className="w-4 h-4" /></Button>}
                    <MasterRowActions module="hsn_codes" record={hsn} name={`HSN ${hsn.code}`} permission="masters.hsn_code.delete" canDelete={hasPermission('masters.hsn_code.delete')}
                      deletePath={`${API}/hsn-codes/${hsn.id}`} inUse={inUse[hsn.id]} onDeleted={loadCodes} testId={`hsn-${hsn.id}`} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <ReportModal open={dialogOpen} onClose={() => setDialogOpen(false)} title="HSN Code" palette={PALETTE[0]} size="md" testId="masters-dialog">
          <DialogHeader><DialogTitle>{editItem ? 'Edit HSN Code' : 'New HSN Code'}</DialogTitle></DialogHeader>
          {editItem && <GlobalHistoryButton module="hsn_codes" recordId={editItem.id} testId="hsn-edit-history" />}
          <div className="space-y-4">
            <div className="space-y-2"><Label>HSN Code *</Label><Input value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="2523" data-testid="hsn-code" /></div>
            <div className="space-y-2"><Label>Description *</Label><Input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Portland cement" /></div>
            <div className="space-y-2"><Label>GST Rate (%)</Label><Input type="number" value={form.gst_rate} onChange={(e) => setForm({ ...form, gst_rate: parseFloat(e.target.value) || 0 })} /></div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="btn-glossy-primary" data-testid="save-hsn-btn">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editItem ? 'Update' : 'Create'}</>}
            </Button>
          </div>
      </ReportModal>
    </div>
  );
};

// Main Masters Page Component
const MastersPage = () => {
  const { hasPermission, user } = useAuth();
  const [params, setParams] = useSearchParams();
  const activeTab = params.get('tab') || 'units';
  const setActiveTab = (tab) => setParams({ tab }, { replace: true });
  const [retired, setRetired] = useState(0);
  const isOwner = Boolean(user?.is_owner || user?.is_super_admin);
  useEffect(() => { if (isOwner) axios.get(`${API}/retired-mappings`).then(res => setRetired(res.data.total || 0)).catch(() => {}); }, [isOwner]);
  const tabs = [['units','unit','Units',Scale],['item-categories','item_category','Item Categories',Folder],['services','item_category','Services',Wrench],['expense-categories','expense_category','Kharch Categories',Receipt],['vehicles','vehicle','Vehicles',Truck],['labour','labour_category','Labour',Users],['equipment','equipment','Equipment',Wrench],['hsn','hsn_code','HSN Codes',FileText],['bg-purposes','bg_purpose','BG Purposes',Shield],['site-works','site_work','Site Works',Layers]];
  // Client Companies (owner plan 2026-12-03): Owner / Super Admin only, the server refuses anyone else.
  const allowedTabs = [...tabs.filter(([, feature]) => hasPermission(`masters.${feature}.view`)), ...(isOwner ? [['client-companies', 'client_company', 'Client Companies', Building2]] : [])];
  const visibleTab = allowedTabs.some(([value]) => value === activeTab) ? activeTab : allowedTabs[0]?.[0];

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="masters-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        <FloatCard bg="linear-gradient(145deg,#f8fafc,#e2e8f0)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#475569,#334155)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(71,85,105,0.3)' }}>
                <Database style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid="masters-title">Data Masters</h1>
                {hasPermission('masters.opening_balance.view') && <Link to="/settings/opening-balances" data-testid="masters-opening-balances-link" className="tap-32 text-sm font-semibold text-teal-700 underline">Opening Balances →</Link>}
                <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>Unit → Item Category → Item → Party: ek hi list, har jagah</p>
              </div>
            </div>
          </div>
        </FloatCard>

        <MastersOrderBar current={{ units: 'units', 'item-categories': 'item_categories' }[visibleTab]} />

        <RetiredMappingsNotice total={retired} onRemoved={() => setRetired(0)} />

        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '16px 20px' }}>
            <div className="flex justify-end mb-3"><GlobalHistoryButton module={{ units:'units', 'item-categories':'item_categories', services:'item_categories', 'expense-categories':'expense_categories', vehicles:'vehicles', labour:'labour_categories', equipment:'equipment', hsn:'hsn_codes', 'bg-purposes':'bg_purposes', 'site-works':'site_works', 'client-companies':'client_companies' }[visibleTab]} testId="master-tab-history" /></div>
            <Tabs value={visibleTab} onValueChange={setActiveTab}>
              <div className="mb-4 sm:hidden" data-testid="masters-tab-picker">
                <Select value={visibleTab} onValueChange={setActiveTab}>
                  <SelectTrigger className="h-11 w-full font-semibold" aria-label="Choose a master" data-testid="masters-tab-select"><SelectValue /></SelectTrigger>
                  <SelectContent>{allowedTabs.map(([value, , label, Icon]) => <SelectItem key={value} value={value} data-testid={`masters-tab-option-${value}`}><span className="flex items-center gap-2"><Icon size={16} />{label}</span></SelectItem>)}</SelectContent>
                </Select>
              </div>
              <TabsList className="mb-6 hidden sm:flex flex-wrap h-auto gap-1">
                {allowedTabs.map(([value, feature, label, Icon]) => <TabsTrigger key={value} value={value} data-testid={`tab-${value}`} className="flex items-center gap-1"><Icon size={16} /><span>{label}</span></TabsTrigger>)}
              </TabsList>

              <TabsContent data-access-resource="masters.unit" value="units"><UnitsTab hasPermission={hasPermission} /></TabsContent>
              <TabsContent data-access-resource="masters.item_category" value="item-categories"><ItemCategoriesTab hasPermission={hasPermission} goTab={setActiveTab} /></TabsContent>
              <TabsContent data-access-resource="masters.item_category" value="services"><ServicesTab hasPermission={hasPermission} /></TabsContent>
              <TabsContent data-access-resource="masters.expense_category" value="expense-categories"><ExpenseCategoriesTab hasPermission={hasPermission} /></TabsContent>
              <TabsContent data-access-resource="masters.vehicle" value="vehicles"><VehiclesTab hasPermission={hasPermission} /></TabsContent>
              <TabsContent data-access-resource="masters.labour_category" value="labour"><LabourCategoriesTab hasPermission={hasPermission} /></TabsContent>
              <TabsContent data-access-resource="masters.equipment" value="equipment"><EquipmentTab hasPermission={hasPermission} /></TabsContent>
              <TabsContent data-access-resource="masters.hsn_code" value="hsn"><HSNCodesTab hasPermission={hasPermission} /></TabsContent>
              <TabsContent data-access-resource="masters.bg_purpose" value="bg-purposes"><BGPurposesTab hasPermission={hasPermission} /></TabsContent>
              <TabsContent data-access-resource="masters.site_work" value="site-works"><SiteWorksTab hasPermission={hasPermission} /></TabsContent>
              {isOwner && <TabsContent value="client-companies"><ClientCompaniesTab /></TabsContent>}
            </Tabs>
          </div>
        </FloatCard>
      </div>
    </div>
  );
};

export default MastersPage;
