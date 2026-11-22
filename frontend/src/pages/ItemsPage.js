import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { itemAPI } from '../services/api';
import { Plus, Edit, Package, Search, Save, Loader2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MultiSelectDropdown } from '../components/MultiSelectDropdown';
import { ReportModal } from '../components/ReportModal.jsx';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
import { toast } from 'sonner';
import { identityAPI, useItemCategories, KindBadge } from '../components/masters/ItemIdentity';
import { MastersOrderBar } from '../components/masters/MastersOrderBar';

const NONE = 'none';
const EMPTY = { name: '', code: '', hsn_code: '', category_id: '', description: '' };

const ItemsPage = () => {
  const { hasPermission } = useAuth();
  const { categories } = useItemCategories(true);
  const [units, setUnits] = useState([]);
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [categoryFilters, setCategoryFilters] = useState([]);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editItem, setEditItem] = useState(null);
  const [form, setForm] = useState(EMPTY);
  const [nextCursor, setNextCursor] = useState(null);
  const [totalCount, setTotalCount] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [picked, setPicked] = useState([]);
  const [bulkCategory, setBulkCategory] = useState('');
  const PAGE_SIZE = 50;
  const requestRef = useRef(0);
  const categoryFilter = categoryFilters.join(',');
  const uncategorised = categoryFilter === NONE;

  useEffect(() => {
    identityAPI.units().then(res => setUnits(res.data.units || [])).catch(() => {});
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => { setDebouncedSearch(search); }, 300);
    return () => clearTimeout(timer);
  }, [search]);

  const loadItems = useCallback(async (cursor = null, isReset = false) => {
    const request = ++requestRef.current;
    if (isReset) setLoading(true);
    else setLoadingMore(true);
    try {
      const res = await itemAPI.getItems(categoryFilter || undefined, debouncedSearch || undefined, { limit: PAGE_SIZE, cursor: cursor || undefined });
      if (request !== requestRef.current) return;
      const rows = res.data.data || [];
      const pageInfo = res.data.page || {};
      setItems(prev => (isReset ? rows : [...prev, ...rows]));
      setNextCursor(pageInfo.next_cursor || null);
      setTotalCount(pageInfo.total_count || 0);
      setHasMore(pageInfo.has_more || false);
    } catch { toast.error('Failed to load items'); }
    finally { setLoading(false); setLoadingMore(false); }
  }, [categoryFilter, debouncedSearch]);

  useEffect(() => {
    setPicked([]);
    loadItems(null, true);
  }, [loadItems]);

  const categoryById = useMemo(() => Object.fromEntries(categories.map(c => [c.id, c])), [categories]);
  const unitsByCategory = useMemo(() => {
    const grouped = {};
    units.forEach(u => (u.item_category_ids || []).forEach(id => { (grouped[id] = grouped[id] || []).push(u.symbol); }));
    return grouped;
  }, [units]);
  const activeCategories = categories.filter(c => c.status === 'active');
  const formCategories = categories.filter(c => c.status === 'active' || c.id === form.category_id);

  const handleCategoryChange = (vals) => {
    const addedNone = vals.includes(NONE) && !categoryFilters.includes(NONE);
    setCategoryFilters(addedNone ? [NONE] : vals.filter(v => v !== NONE));
  };

  const openCreate = () => {
    setEditItem(null);
    setForm({ ...EMPTY, category_id: categoryFilters.length === 1 && !uncategorised ? categoryFilters[0] : '' });
    setDialogOpen(true);
  };

  const openEdit = (item) => {
    setEditItem(item);
    setForm({ name: item.name, code: item.code || '', hsn_code: item.hsn_code || '', category_id: item.category_id || '', description: item.description || '' });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    if (!form.category_id) { toast.error('Pehle item category chuniye'); return; }
    if (!form.name.trim()) { toast.error('Item name is required'); return; }
    setSaving(true);
    try {
      if (editItem) {
        await itemAPI.updateItem(editItem.id, { ...form, unit: editItem.unit || null });
        toast.success('Item updated');
      } else {
        await itemAPI.createItem(form);
        toast.success('Item created');
      }
      setDialogOpen(false);
      loadItems(null, true);
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setSaving(false); }
  };

  const assignCategory = async () => {
    if (!bulkCategory || !picked.length) { toast.error('Items aur category dono chuniye'); return; }
    setSaving(true);
    let done = 0;
    for (const item of items.filter(i => picked.includes(i.id))) {
      try {
        await itemAPI.updateItem(item.id, { name: item.name, code: item.code || null, hsn_code: item.hsn_code || null,
          description: item.description || null, unit: item.unit || null, category_id: bulkCategory });
        done += 1;
      } catch (e) { toast.error(`${item.name}: ${e.response?.data?.detail || 'failed'}`); }
    }
    setSaving(false);
    if (done) toast.success(`${done} items ko category mil gayi`);
    setPicked([]);
    loadItems(null, true);
  };

  const filterOptions = [...categories.map(c => ({ value: c.id, label: c.status === 'active' ? c.name : `${c.name} (inactive)` })), { value: NONE, label: 'Bina category' }];
  const headers = [...(uncategorised ? [''] : []), 'Code', 'Name', 'Category', 'Units', 'HSN Code', 'Actions'];

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="items-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        <FloatCard bg="linear-gradient(145deg,#f0fdf4,#d1fae5)" accent="#059669" shadow="5,150,105">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#059669,#16a34a)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(5,150,105,0.3)' }}>
                <Package style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid="items-title">Items Master</h1>
                <p style={{ fontSize: 12, color: '#64748b', margin: '2px 0 0' }} data-testid="items-total">{totalCount} items · har item ek item category ke andar banta hai; unit category se aati hai</p>
              </div>
            </div>
            {hasPermission('master_item') && (
              <button onClick={openCreate} data-testid="new-item-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '8px 14px', fontSize: 12, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#059669,#16a34a)', border: 'none' }}>
                <Plus style={{ width: 13, height: 13 }} />New Item
              </button>
            )}
          </div>
        </FloatCard>

        <MastersOrderBar current="items" />

        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '12px 16px', display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'end' }}>
            <div style={{ flex: '1 1 200px', minWidth: 180, position: 'relative' }}>
              <label style={{ fontSize: 11, color: '#64748b', fontWeight: 700, display: 'block', marginBottom: 3 }}>Search</label>
              <Search style={{ position: 'absolute', left: 8, bottom: 10, width: 14, height: 14, color: '#94a3b8' }} />
              <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search items..."
                data-testid="search-items"
                style={{ width: '100%', height: 36, paddingLeft: 28, fontSize: 13, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none', boxSizing: 'border-box' }} />
            </div>
            <div style={{ minWidth: 220 }}>
              <label style={{ fontSize: 11, color: '#64748b', fontWeight: 700, display: 'block', marginBottom: 3 }}>Item category</label>
              <MultiSelectDropdown
                options={filterOptions}
                selected={categoryFilters}
                onChange={handleCategoryChange}
                placeholder="All Categories" allLabel="All Categories"
                data-testid="filter-category"
              />
            </div>
          </div>
        </FloatCard>

        {uncategorised && items.length > 0 && hasPermission('master_item') && (
          <div className="flex flex-wrap items-center gap-3 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3" data-testid="bulk-assign-bar">
            <p className="text-sm font-medium text-amber-900">{picked.length} chune gaye. Purane items ko category dijiye:</p>
            <Select value={bulkCategory} onValueChange={setBulkCategory}>
              <SelectTrigger className="w-56 bg-white" data-testid="bulk-assign-category"><SelectValue placeholder="Category chuniye" /></SelectTrigger>
              <SelectContent>{activeCategories.map(c => <SelectItem key={c.id} value={c.id}>{c.name}</SelectItem>)}</SelectContent>
            </Select>
            <Button size="sm" onClick={assignCategory} disabled={saving} data-testid="bulk-assign-btn" className="bg-amber-600 text-white hover:bg-amber-700">Category lagao</Button>
          </div>
        )}

        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#059669" shadow="5,150,105">
          {loading ? (
            <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: '#059669', animation: 'spin 1s linear infinite' }} /></div>
          ) : items.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '48px 20px' }} data-testid="items-empty">
              <Package style={{ width: 48, height: 48, color: '#94a3b8', margin: '0 auto 12px' }} />
              <p style={{ color: '#475569', fontWeight: 600 }}>No items found</p>
              {!activeCategories.length && <p className="mt-1 text-sm text-slate-500">Item se pehle item category chahiye. {units.length ? <Link to="/settings/masters?tab=item-categories" data-testid="items-go-masters" className="font-semibold text-emerald-700 underline">Data Masters → Item Categories</Link> : <Link to="/settings/masters?tab=units" data-testid="items-go-masters" className="font-semibold text-emerald-700 underline">Data Masters → Units</Link>} {units.length ? 'mein category banaiye.' : 'mein pehle unit banaiye, phir category.'}</p>}
            </div>
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', fontSize: 13, borderCollapse: 'collapse' }}>
                <thead>
                  <tr style={{ background: 'rgba(5,150,105,0.06)' }}>
                    {headers.map((h, i) => (
                      <th key={h || i} style={{ padding: '9px 12px', fontSize: 11, fontWeight: 800, color: '#047857', textTransform: 'uppercase', letterSpacing: '0.08em', textAlign: 'left', borderBottom: '2px solid rgba(5,150,105,0.1)', whiteSpace: 'nowrap' }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {items.map(item => {
                    const category = categoryById[item.category_id];
                    const itemUnits = unitsByCategory[item.category_id] || [];
                    return (
                      <tr key={item.id} style={{ borderBottom: '1px solid rgba(5,150,105,0.06)' }} data-testid={`item-row-${item.id}`}>
                        {uncategorised && (
                          <td style={{ padding: '8px 12px' }}>
                            <input type="checkbox" aria-label={`Select ${item.name}`} data-testid={`pick-item-${item.id}`} checked={picked.includes(item.id)}
                              onChange={(e) => setPicked(e.target.checked ? [...picked, item.id] : picked.filter(id => id !== item.id))} />
                          </td>
                        )}
                        <td style={{ padding: '8px 12px', color: '#64748b', fontFamily: 'monospace' }}>{item.code || '-'}</td>
                        <td style={{ padding: '8px 12px', fontWeight: 600, color: '#0f172a' }}>{item.name}</td>
                        <td style={{ padding: '8px 12px' }} data-testid={`item-category-${item.id}`}>
                          {category ? <span className="inline-flex flex-wrap items-center gap-2"><span className="font-medium text-slate-800">{category.name}</span><KindBadge kind={category.kind} short /></span>
                            : <span className="text-xs font-semibold text-amber-700">Bina category{item.category ? ` (${item.category})` : ''}</span>}
                        </td>
                        <td style={{ padding: '8px 12px', color: '#475569' }} data-testid={`item-units-${item.id}`}>{itemUnits.length ? itemUnits.join(', ') : <span className="text-xs text-amber-700">{category ? 'Category par unit tick nahi' : item.unit || '-'}</span>}</td>
                        <td style={{ padding: '8px 12px', color: '#94a3b8', fontFamily: 'monospace' }}>{item.hsn_code || '-'}</td>
                        <td style={{ padding: '8px 12px' }}>
                          {hasPermission('master_item') && (
                            <Button size="sm" variant="ghost" onClick={() => openEdit(item)} data-testid={`edit-item-${item.id}`} aria-label="Edit item"><Edit className="w-4 h-4" /></Button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
          {hasMore && !loading && (
            <div style={{ display: 'flex', justifyContent: 'center', padding: '14px 0' }}>
              <Button variant="outline" size="sm" disabled={loadingMore} onClick={() => loadItems(nextCursor, false)} data-testid="items-load-more">
                {loadingMore ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Load more'}
              </Button>
            </div>
          )}
          {!hasMore && items.length > 0 && (
            <p style={{ textAlign: 'center', fontSize: 12, color: '#94a3b8', padding: '12px 0' }} data-testid="items-end">{totalCount} item(s) loaded</p>
          )}
        </FloatCard>

        <ReportModal open={dialogOpen} onClose={() => setDialogOpen(false)} title={editItem ? 'Edit Item' : 'New Item'} palette={PALETTE[3]} size="md" testId="item-form-modal">
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Item category *</Label>
              <Select value={form.category_id} onValueChange={(v) => setForm({ ...form, category_id: v })}>
                <SelectTrigger data-testid="item-category"><SelectValue placeholder="Pehle category chuniye" /></SelectTrigger>
                <SelectContent>
                  {formCategories.map(c => <SelectItem key={c.id} value={c.id} data-testid={`item-category-option-${c.id}`}>{c.name} · {c.kind === 'service' ? 'Service' : 'Material'}</SelectItem>)}
                </SelectContent>
              </Select>
              {form.category_id && (
                <p className="text-xs text-slate-600" data-testid="item-category-units">
                  {categoryById[form.category_id]?.kind === 'service' ? 'Service: iska stock nahi banega. ' : 'Material: iska stock banega. '}
                  Is item ko yeh units milengi: {(unitsByCategory[form.category_id] || []).join(', ') || <Link to="/settings/masters?tab=item-categories" data-testid="item-category-no-units" className="font-semibold text-amber-700 underline">abhi koi unit nahi: Item Categories mein is category par unit tick kijiye</Link>}
                </p>
              )}
              {!formCategories.length && <p className="text-xs font-medium text-amber-700" data-testid="item-form-no-categories">Abhi koi item category nahi bani. Pehle <Link to="/settings/masters?tab=item-categories" className="underline">Data Masters → Item Categories</Link> mein category banaiye.</p>}
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2 space-y-2"><Label>Name *</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Item name" data-testid="item-name" /></div>
              <div className="space-y-2"><Label>Code</Label><Input value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="ITM001" data-testid="item-code" /></div>
              <div className="space-y-2"><Label>HSN Code</Label><Input value={form.hsn_code} onChange={(e) => setForm({ ...form, hsn_code: e.target.value })} placeholder="HSN code" data-testid="item-hsn" /></div>
              <div className="col-span-2 space-y-2"><Label>Description</Label><Input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Optional description" data-testid="item-description" /></div>
            </div>
            <div className="flex justify-end gap-3 pt-2">
              <Button variant="outline" onClick={() => setDialogOpen(false)}>Cancel</Button>
              <Button onClick={handleSave} disabled={saving} className="bg-emerald-600 hover:bg-emerald-700 text-white" data-testid="save-item-btn">
                {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Save className="w-4 h-4 mr-2" />{editItem ? 'Update' : 'Create'}</>}
              </Button>
            </div>
          </div>
        </ReportModal>
      </div>
    </div>
  );
};

export default ItemsPage;
