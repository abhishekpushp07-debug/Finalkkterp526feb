import React, { useState, useEffect, useRef, useCallback } from 'react';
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
  const [loadingMore, setLoadingMore] = useState(false);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editItem, setEditItem] = useState(null);
  const [form, setForm] = useState({ name: '', code: '', unit: 'nos', hsn_code: '', category: '', description: '' });
  const [nextCursor, setNextCursor] = useState(null);
  const [totalCount, setTotalCount] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const PAGE_SIZE = 50;
  const scrollRef = useRef(null);
  const abortRef = useRef(null);

  const [categoryFilters, setCategoryFilters] = useState([]);

  // Debounce search
  useEffect(() => {
    const timer = setTimeout(() => { setDebouncedSearch(search); }, 300);
    return () => clearTimeout(timer);
  }, [search]);

  // Reset + reload on filter/search change
  useEffect(() => {
    setItems([]);
    setNextCursor(null);
    setHasMore(false);
    loadItems(null, true);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [categoryFilter, debouncedSearch]);

  const loadItems = useCallback(async (cursor = null, isReset = false) => {
    if (abortRef.current) abortRef.current.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    if (isReset) setLoading(true);
    else setLoadingMore(true);

    try {
      const res = await itemAPI.getItems(categoryFilter || undefined, debouncedSearch || undefined, {
        limit: PAGE_SIZE,
        cursor: cursor || undefined,
      });
      const d = res.data;
      const rows = d.data || [];
      const pageInfo = d.page || {};

      if (isReset) {
        setItems(rows);
      } else {
        setItems(prev => [...prev, ...rows]);
      }
      setNextCursor(pageInfo.next_cursor || null);
      setTotalCount(pageInfo.total_count || 0);
      setHasMore(pageInfo.has_more || false);
    } catch (e) {
      if (e?.name !== 'CanceledError') toast.error('Failed to load items');
    }
    finally { setLoading(false); setLoadingMore(false); }
  }, [categoryFilter, debouncedSearch]);

  // Infinite scroll
  const handleScroll = useCallback(() => {
    if (!scrollRef.current || !hasMore || loadingMore) return;
    const el = scrollRef.current;
    if (el.scrollTop + el.clientHeight >= el.scrollHeight - 100) {
      loadItems(nextCursor, false);
    }
  }, [hasMore, loadingMore, nextCursor, loadItems]);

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

  const filtered = items; // Server-side search and filtering

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#e2e8f0 100%)' }} data-testid="items-page">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">

        {/* Header */}
        <FloatCard bg="linear-gradient(145deg,#f0fdf4,#d1fae5)" accent="#059669" shadow="5,150,105">
          <div style={{ padding: '16px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 42, height: 42, borderRadius: 12, background: 'linear-gradient(135deg,#059669,#16a34a)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(5,150,105,0.3)' }}>
                <Package style={{ width: 18, height: 18, color: '#fff' }} />
              </div>
              <div>
                <h1 style={{ fontSize: 18, fontWeight: 900, color: '#0f172a', margin: 0 }} data-testid="items-title">Items Master</h1>
                <p style={{ fontSize: 10, color: '#94a3b8', margin: '2px 0 0' }}>{totalCount} items · materials and services catalogue</p>
              </div>
            </div>
            {hasPermission('master_item') && (
              <button onClick={openCreate} data-testid="new-item-btn"
                style={{ display: 'flex', alignItems: 'center', gap: 5, padding: '7px 13px', fontSize: 11, fontWeight: 700, color: '#fff', borderRadius: 10, cursor: 'pointer', background: 'linear-gradient(135deg,#059669,#16a34a)', border: 'none' }}>
                <Plus style={{ width: 13, height: 13 }} />New Item
              </button>
            )}
          </div>
        </FloatCard>

        {/* Filters: Search + Category multi-select */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#64748b" shadow="100,116,139">
          <div style={{ padding: '12px 16px', display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'end' }}>
            <div style={{ flex: '1 1 200px', minWidth: 180, position: 'relative' }}>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>Search</label>
              <Search style={{ position: 'absolute', left: 8, bottom: 10, width: 14, height: 14, color: '#94a3b8' }} />
              <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search items..."
                data-testid="search-items"
                style={{ width: '100%', height: 36, paddingLeft: 28, fontSize: 12, border: '1px solid #e2e8f0', borderRadius: 8, outline: 'none', boxSizing: 'border-box' }} />
            </div>
            <div style={{ minWidth: 200 }}>
              <label style={{ fontSize: 10, color: '#94a3b8', fontWeight: 700, display: 'block', marginBottom: 3 }}>Category</label>
              <MultiSelectDropdown
                options={CATEGORIES.map(c => ({ value: c, label: c }))}
                selected={categoryFilters}
                onChange={handleCategoryChange}
                placeholder="All Categories" allLabel="All Categories"
                data-testid="filter-category"
              />
            </div>
          </div>
        </FloatCard>

        {/* Table */}
        <FloatCard bg="linear-gradient(145deg,#ffffff,#f8fafc)" accent="#059669" shadow="5,150,105">
          {loading ? (
            <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}><Loader2 style={{ width: 28, height: 28, color: '#059669', animation: 'spin 1s linear infinite' }} /></div>
          ) : filtered.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '48px 20px' }}><Package style={{ width: 48, height: 48, color: '#94a3b8', margin: '0 auto 12px' }} /><p style={{ color: '#94a3b8' }}>No items found</p></div>
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', fontSize: 12, borderCollapse: 'collapse' }}>
                <thead>
                  <tr style={{ background: 'rgba(5,150,105,0.06)' }}>
                    {['Code','Name','Unit','Category','HSN Code','Actions'].map((h, i) => (
                      <th key={h} style={{ padding: '8px 12px', fontSize: 9, fontWeight: 800, color: '#059669', textTransform: 'uppercase', letterSpacing: '0.1em', textAlign: 'left', borderBottom: '2px solid rgba(5,150,105,0.1)' }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filtered.map(item => (
                    <tr key={item.id} style={{ borderBottom: '1px solid rgba(5,150,105,0.06)' }} data-testid={`item-row-${item.id}`}>
                      <td style={{ padding: '8px 12px', color: '#64748b', fontFamily: 'monospace' }}>{item.code || '-'}</td>
                      <td style={{ padding: '8px 12px', fontWeight: 600, color: '#0f172a' }}>{item.name}</td>
                      <td style={{ padding: '8px 12px' }}><span style={{ padding: '2px 8px', borderRadius: 20, fontSize: 9, fontWeight: 700, background: 'rgba(5,150,105,0.08)', color: '#059669' }}>{item.unit}</span></td>
                      <td style={{ padding: '8px 12px', color: '#64748b' }}>{item.category || '-'}</td>
                      <td style={{ padding: '8px 12px', color: '#94a3b8', fontFamily: 'monospace' }}>{item.hsn_code || '-'}</td>
                      <td style={{ padding: '8px 12px' }}>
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
          {/* Pagination Controls */}
          {totalPages > 1 && (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8, padding: '16px 0' }} data-testid="items-pagination">
              <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page <= 1} data-testid="items-prev-page"
                style={{ padding: '6px 14px', fontSize: 12, fontWeight: 600, borderRadius: 8, border: '1px solid #e2e8f0', background: page <= 1 ? '#f1f5f9' : '#fff', color: page <= 1 ? '#94a3b8' : '#334155', cursor: page <= 1 ? 'default' : 'pointer' }}>
                Prev
              </button>
              <span style={{ fontSize: 12, color: '#64748b' }} data-testid="items-page-info">Page {page} of {totalPages} ({totalCount} total)</span>
              <button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={!hasMore} data-testid="items-next-page"
                style={{ padding: '6px 14px', fontSize: 12, fontWeight: 600, borderRadius: 8, border: '1px solid #e2e8f0', background: !hasMore ? '#f1f5f9' : '#fff', color: !hasMore ? '#94a3b8' : '#334155', cursor: !hasMore ? 'default' : 'pointer' }}>
                Next
              </button>
            </div>
          )}
        </FloatCard>

        {/* Create/Edit Item Modal — ReportModal wrapper only */}
        <ReportModal open={dialogOpen} onClose={() => setDialogOpen(false)} title={editItem ? 'Edit Item' : 'New Item'} palette={PALETTE[3]} size="md" testId="item-form-modal">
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
