import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { itemAPI } from '../services/api';
import { Plus, Edit, Package, Search, X, Save, Loader2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ReportModal } from '../components/ReportModal.jsx';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { toast } from 'sonner';

const UNITS = ['nos', 'kg', 'cum', 'sqm', 'sqft', 'mtr', 'bag', 'ltr', 'ton', 'pair', 'set', 'lot'];
const CATEGORIES = ['Cement', 'Steel', 'Aggregates', 'Masonry', 'Concrete', 'Formwork', 'Plumbing', 'Electrical', 'Paint', 'Hardware', 'Safety', 'Other'];

const ItemsPage = () => {
  const { hasPermission } = useAuth();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editItem, setEditItem] = useState(null);
  const [form, setForm] = useState({ name: '', code: '', unit: 'nos', hsn_code: '', category: '', description: '' });

  const [categoryFilters, setCategoryFilters] = useState([]);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadItems(); }, [categoryFilter]);

  const loadItems = async () => {
    setLoading(true);
    try {
      const res = await itemAPI.getItems(categoryFilter || undefined, undefined);
      setItems(res.data.items || []);
    } catch { toast.error('Failed to load items'); }
    finally { setLoading(false); }
  };

  // When multi-select changes, use first selected value for API (backend supports single)
  const handleCategoryChange = (vals) => {
    setCategoryFilters(vals);
    setCategoryFilter(vals.length === 1 ? vals[0] : '');
  };

  const openCreate = () => {
    setEditItem(null);
    setForm({ name: '', code: '', unit: 'nos', hsn_code: '', category: '', description: '' });
    setDialogOpen(true);
  };

  const openEdit = (item) => {
    setEditItem(item);
    setForm({ name: item.name, code: item.code || '', unit: item.unit, hsn_code: item.hsn_code || '', category: item.category || '', description: item.description || '' });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    if (!form.name) { toast.error('Item name is required'); return; }
    if (!form.unit) { toast.error('Unit is required'); return; }
    setSaving(true);
    try {
      if (editItem) {
        await itemAPI.updateItem(editItem.id, form);
        toast.success('Item updated');
      } else {
        await itemAPI.createItem(form);
        toast.success('Item created');
      }
      setDialogOpen(false);
      loadItems();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setSaving(false); }
  };

  const filtered = items.filter(i => !search || i.name.toLowerCase().includes(search.toLowerCase()) || (i.code || '').toLowerCase().includes(search.toLowerCase()));

  return (
    <div className="space-y-6 animate-slide-in">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800" data-testid="items-title">Items Master</h1>
          <p className="text-slate-500 mt-1">Manage materials and services</p>
        </div>
        {hasPermission('master_item') && (
          <Button onClick={openCreate} className="btn-glossy-primary" data-testid="new-item-btn">
            <Plus className="w-5 h-5 mr-2" />New Item
          </Button>
        )}
      </div>

      <div className="glass-card p-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search items..." className="pl-10" data-testid="search-items" />
          </div>
          <Select value={categoryFilter || "all"} onValueChange={(v) => setCategoryFilter(v === "all" ? "" : v)}>
            <SelectTrigger data-testid="filter-category"><SelectValue placeholder="All Categories" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Categories</SelectItem>
              {CATEGORIES.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className="glass-card overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center h-48"><div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" /></div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-16"><Package className="w-16 h-16 mx-auto text-slate-300 mb-4" /><p className="text-slate-500">No items found</p></div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full table-glossy">
              <thead><tr><th>Code</th><th>Name</th><th>Unit</th><th>Category</th><th>HSN Code</th><th>Actions</th></tr></thead>
              <tbody>
                {filtered.map(item => (
                  <tr key={item.id} data-testid={`item-row-${item.id}`}>
                    <td className="font-medium text-slate-500">{item.code || '-'}</td>
                    <td className="font-medium text-slate-800">{item.name}</td>
                    <td><span className="px-2 py-0.5 rounded bg-slate-100 text-xs">{item.unit}</span></td>
                    <td>{item.category || '-'}</td>
                    <td className="text-sm text-slate-500">{item.hsn_code || '-'}</td>
                    <td>
                      {hasPermission('master_item') && (
                        <Button size="sm" variant="ghost" onClick={() => openEdit(item)} data-testid={`edit-item-${item.id}`}><Edit className="w-4 h-4" /></Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader><DialogTitle>{editItem ? 'Edit Item' : 'New Item'}</DialogTitle></DialogHeader>
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2 space-y-2"><Label>Name *</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Item name" data-testid="item-name" /></div>
              <div className="space-y-2"><Label>Code</Label><Input value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="ITM001" data-testid="item-code" /></div>
              <div className="space-y-2">
                <Label>Unit *</Label>
                <Select value={form.unit} onValueChange={(v) => setForm({ ...form, unit: v })}>
                  <SelectTrigger data-testid="item-unit"><SelectValue /></SelectTrigger>
                  <SelectContent>{UNITS.map(u => <SelectItem key={u} value={u}>{u}</SelectItem>)}</SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Category</Label>
                <Select value={form.category || "none"} onValueChange={(v) => setForm({ ...form, category: v === "none" ? "" : v })}>
                  <SelectTrigger data-testid="item-category"><SelectValue placeholder="Select" /></SelectTrigger>
                  <SelectContent><SelectItem value="none">-- None --</SelectItem>{CATEGORIES.map(c => <SelectItem key={c} value={c}>{c}</SelectItem>)}</SelectContent>
                </Select>
              </div>
              <div className="space-y-2"><Label>HSN Code</Label><Input value={form.hsn_code} onChange={(e) => setForm({ ...form, hsn_code: e.target.value })} placeholder="HSN code" data-testid="item-hsn" /></div>
              <div className="col-span-2 space-y-2"><Label>Description</Label><Input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Optional description" /></div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleSave} disabled={saving} className="btn-glossy-primary" data-testid="save-item-btn">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editItem ? 'Update' : 'Create'}</>}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default ItemsPage;
