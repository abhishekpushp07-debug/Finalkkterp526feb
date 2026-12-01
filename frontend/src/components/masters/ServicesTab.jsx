import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Edit, Plus, Loader2, Save, Wrench } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { DialogHeader, DialogTitle } from '../ui/dialog';
import { ReportModal } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';
import { useItemCategories } from './ItemIdentity';
import { CategoryUnitPicker } from './CategoryUnits';
import { ServiceRateList } from './ServiceRateList';
import { MasterRowActions } from './MasterRowActions';
import { useInUse } from './useInUse';

// Services = the service kind of the one item list: Service Category → Service, with the category's units.
const errorText = (e, fallback) => e?.response?.data?.detail || fallback;

const NewServiceCategory = ({ open, editing, onClose, onSaved, canAddUnit }) => {
  const [form, setForm] = useState({ name: '', unit_ids: [] });
  const [units, setUnits] = useState([]);
  const [saving, setSaving] = useState(false);
  useEffect(() => { if (open) { setForm(editing ? { name: editing.name, unit_ids: editing.unit_ids || [] } : { name: '', unit_ids: [] }); axios.get('/api/masters/units').then(r => setUnits(r.data.units || [])).catch(() => {}); } }, [open, editing]);
  const save = async () => {
    if (!form.name.trim()) { toast.error('Service category ka naam likhiye'); return; }
    if (!form.unit_ids.length) { toast.error('Kam se kam ek unit par tick kijiye (jaise Din, Sq ft)'); return; }
    setSaving(true);
    try {
      if (editing) {
        await axios.put(`/api/masters/item-categories/${editing.id}`, { name: form.name.trim(), kind: 'service', unit_ids: form.unit_ids, code: editing.code || '', description: editing.description || '' });
        toast.success('Service category badal gayi');
      } else {
        await axios.post('/api/masters/item-categories', { name: form.name.trim(), kind: 'service', unit_ids: form.unit_ids });
        toast.success('Service category ban gayi');
      }
      onSaved();
      onClose();
    } catch (e) { toast.error(errorText(e, 'Service category nahi bani')); }
    finally { setSaving(false); }
  };
  return (
    <ReportModal open={open} onClose={onClose} title="Service Category" palette={PALETTE[0]} size="md" testId="service-category-dialog">
      <DialogHeader><DialogTitle>{editing ? `Edit: ${editing.name}` : 'Nayi service category'}</DialogTitle></DialogHeader>
      <div className="space-y-4">
        <div className="space-y-2"><Label>Naam *</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Jaise: Labour, Plaster, Casting" data-testid="service-category-name" /></div>
        <div className="space-y-2"><Label>Units *</Label>
          <CategoryUnitPicker units={units} value={form.unit_ids} onChange={(ids) => setForm(f => ({ ...f, unit_ids: ids }))} canAddUnit={canAddUnit}
            onUnitAdded={(unit) => { setUnits(list => [...list, unit]); setForm(f => ({ ...f, unit_ids: [...f.unit_ids, unit.id] })); }} testId="service-category-units" />
        </div>
      </div>
      <div className="flex justify-end gap-3 pt-2">
        <Button variant="outline" onClick={onClose} data-testid="service-category-cancel">Cancel</Button>
        <Button onClick={save} disabled={saving} className="btn-glossy-primary" data-testid="service-category-save">{saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />Save</>}</Button>
      </div>
    </ReportModal>
  );
};

const NewService = ({ category, onClose, onSaved }) => {
  const [name, setName] = useState('');
  const [saving, setSaving] = useState(false);
  useEffect(() => { setName(''); }, [category]);
  const save = async () => {
    if (!name.trim()) { toast.error('Service ka naam likhiye'); return; }
    setSaving(true);
    try {
      await axios.post('/api/items', { name: name.trim(), category_id: category.id });
      toast.success(`"${name.trim()}" ${category.name} mein jud gaya`);
      onSaved();
      onClose();
    } catch (e) { toast.error(errorText(e, 'Service nahi judi')); }
    finally { setSaving(false); }
  };
  return (
    <ReportModal open={Boolean(category)} onClose={onClose} title="Service" palette={PALETTE[0]} size="sm" testId="service-dialog">
      <DialogHeader><DialogTitle>{category ? `${category.name} → nayi service` : 'Nayi service'}</DialogTitle></DialogHeader>
      <div className="space-y-2"><Label>Service ka naam *</Label><Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Jaise: Mistri, 12mm, Chhat" data-testid="service-name" /></div>
      <p className="text-xs text-slate-500">Units: {(category?.units || []).map(u => u.symbol).join(', ') || '—'}</p>
      <div className="flex justify-end gap-3 pt-2">
        <Button variant="outline" onClick={onClose} data-testid="service-cancel">Cancel</Button>
        <Button onClick={save} disabled={saving} className="btn-glossy-primary" data-testid="service-save">{saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />Save</>}</Button>
      </div>
    </ReportModal>
  );
};

const ServiceCard = ({ category, services, canAdd, onAdd, canEdit, onEdit, canDelete, inUse, onDeleted }) => (
  <div className={`min-w-0 rounded-xl border p-4 ${category.status === 'active' ? 'bg-white border-slate-200' : 'bg-slate-50 border-dashed border-slate-300'}`} data-testid={`service-category-card-${category.id}`}>
    <div className="flex flex-wrap items-start justify-between gap-2 sm:flex-nowrap">
      <div className="min-w-0 flex-1 basis-40 sm:flex-initial sm:basis-auto">
        <p className="font-semibold text-slate-900 truncate">{category.name}{category.status !== 'active' && <span className="ml-2 text-[10px] uppercase text-slate-500">inactive</span>}</p>
        <p className="text-xs text-slate-600" data-testid={`service-category-units-${category.id}`}>Units: {(category.units || []).map(u => u.symbol).join(', ') || '—'} · {category.counts?.parties || 0} parties</p>
      </div>
      <div className="flex shrink-0 items-center gap-1">
        {canAdd && category.status === 'active' && <Button size="sm" variant="outline" onClick={() => onAdd(category)} data-testid={`add-service-${category.id}`}><Plus className="w-3.5 h-3.5 mr-1" />Service</Button>}
        {canEdit && <Button size="icon" variant="ghost" data-access-action="edit" aria-label="Edit service category" onClick={() => onEdit(category)} data-testid={`edit-service-category-${category.id}`}><Edit className="w-4 h-4" /></Button>}
        <MasterRowActions module="item_categories" record={category} name={`service category ${category.name}`} permission="masters.item_category.delete" canDelete={canDelete}
          deletePath={`/api/masters/item-categories/${category.id}`} inUse={inUse} compactHistory onDeleted={onDeleted} testId={`service-category-${category.id}`} />
      </div>
    </div>
    <div className="mt-3 flex flex-wrap gap-1.5" data-testid={`service-list-${category.id}`}>
      {services === null ? <Loader2 className="h-4 w-4 animate-spin text-slate-400" />
        : services.length ? services.map(s => <span key={s.id} className="rounded-full bg-sky-50 px-2.5 py-1 text-xs font-medium text-sky-900 ring-1 ring-sky-200" data-testid={`service-chip-${s.id}`}>{s.name}</span>)
        : <span className="text-xs text-slate-500">Abhi koi service nahi</span>}
    </div>
  </div>
);

export const ServicesTab = ({ hasPermission }) => {
  const { categories, loading, reload } = useItemCategories(true);
  const serviceCats = categories.filter(c => c.kind === 'service');
  const inUse = useInUse('/api/masters/item-categories/in-use', hasPermission('masters.item_category.delete'), categories);
  const [services, setServices] = useState({});
  const [adding, setAdding] = useState(null);
  const [newCategory, setNewCategory] = useState(false);
  const [editingCategory, setEditingCategory] = useState(null);
  const key = serviceCats.map(c => c.id).join(',');
  const loadServices = useCallback(async () => {
    const ids = key ? key.split(',') : [];
    const rows = await Promise.all(ids.map(id => axios.get('/api/items', { params: { category_id: id, limit: 200 } }).then(r => r.data.data || []).catch(() => [])));
    setServices(Object.fromEntries(ids.map((id, i) => [id, rows[i].filter(s => s.status !== 'inactive')])));
  }, [key]);
  useEffect(() => { loadServices(); }, [loadServices]);
  const refresh = () => { reload(); loadServices(); };

  return (
    <div className="space-y-4" data-testid="services-tab">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-semibold text-slate-800 flex items-center gap-2"><Wrench className="w-4 h-4 text-sky-600" />Service Category → Service</p>
          <p className="text-xs text-slate-500" data-testid="services-count">{serviceCats.length} service categories · Items wali hi ek list. Supplier ke alawa har party par sirf service category judti hai. <Link to="/settings/items" className="font-semibold text-teal-700 underline" data-testid="services-edit-link">Items</Link> mein naam badal sakte hain.</p>
        </div>
        {hasPermission('masters.item_category.create') && <Button size="sm" className="btn-glossy-primary" onClick={() => { setEditingCategory(null); setNewCategory(true); }} data-testid="new-service-category-btn"><Plus className="w-4 h-4 mr-1" />Service Category</Button>}
      </div>
      {loading ? <div className="flex h-40 items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-sky-500" /></div>
        : serviceCats.length === 0 ? <p className="rounded-lg bg-sky-50 px-4 py-6 text-center text-sm text-sky-900" data-testid="services-empty">Abhi koi service category nahi. Jaise Labour (Din) ya Plaster (Sq ft) banaiye.</p>
        : <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">{serviceCats.map(c => <ServiceCard key={c.id} category={c} services={services[c.id] ?? null} canAdd={hasPermission('master_item')} onAdd={setAdding}
          canEdit={hasPermission('masters.item_category.edit')} onEdit={cat => { setEditingCategory(cat); setNewCategory(true); }} canDelete={hasPermission('masters.item_category.delete')} inUse={inUse[c.id]} onDeleted={refresh} />)}</div>}
      <NewServiceCategory open={newCategory} editing={editingCategory} onClose={() => { setNewCategory(false); setEditingCategory(null); }} onSaved={refresh} canAddUnit={hasPermission('masters.unit.create')} />
      <NewService category={adding} onClose={() => setAdding(null)} onSaved={refresh} />
      <ServiceRateList canEdit={hasPermission('master_item') || hasPermission('masters.rate_contract.edit')} />
    </div>
  );
};
