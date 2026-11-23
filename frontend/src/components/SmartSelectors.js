import React, { useState, useEffect, useRef, useCallback, useId } from 'react';
import { Search, Loader2, Check, ChevronDown, X, Star, Filter } from 'lucide-react';
import { Input } from './ui/input';
import { Button } from './ui/button';
import axios from '../services/managedAxios';
import { cn } from '../lib/utils';
import { reasonText } from './masters/ItemIdentity';
import { AddNewOption, QuickAddItemDialog, QuickAddPartyDialog, QuickAddUnitDialog } from './masters/QuickAddMaster';

const API = `/api/masters`;
// A list that could not load says why, instead of pretending the master is empty.
// Item first, party after: the party list carries only parties of the categories already chosen.
const CategoryFilterNote = ({ categories, testId }) => (categories.length ? (
  <p className="flex items-start gap-1.5 border-b border-sky-100 bg-sky-50/60 px-3 py-1.5 text-xs font-medium text-sky-900" data-testid={testId}>
    <Filter className="mt-0.5 h-3 w-3 shrink-0" />
    <span>Sirf {categories.map(c => c.name).join(', ')} wale</span>
  </p>
) : null);
const filteredEmpty = (categories, what) => `${categories.map(c => c.name).join(', ')} category ka koi ${what} nahi mila`;
const loadError = (err, what) => (err.response?.status === 403
  ? `${what} list dekhne ki permission aapke paas nahi hai. Owner ya admin se kahiye.`
  : `${what} list load nahi hui. Dobara kholiye.`);

/**
 * SmartItemSelector - Smart searchable dropdown for items
 * Features:
 * - Typeahead search with relevance ranking
 * - Filters by category, supplier
 * - Shows valid units and last rate
 */
export const SmartItemSelector = ({ 
  value, 
  onChange, 
  onItemSelect,
  categoryId,
  supplierId,
  siteId,
  kind,                // 'material' | 'service': only items of categories of that kind
  requireParty = false, // entry forms: nothing is offered until a party is chosen
  refreshKey = 0,      // bump to reload after the party's categories change
  onNeedCategories,    // optional: one-tap "attach categories to this party"
  initialLabel = '',   // Used when value is pre-set (edit mode) but item not in search results
  allowCreate = true,  // "Naya item jodo" from the list (stock-out forms switch it off)
  placeholder = "Search items...",
  disabled = false,
  testId,
  className
}) => {
  const uniqueId = useId();
  const tid = testId || `smart-item-${uniqueId.replaceAll(':', '')}`;
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState('');
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedItem, setSelectedItem] = useState(null);
  const [reason, setReason] = useState(null);
  const [partyCats, setPartyCats] = useState(null);
  const [adding, setAdding] = useState(null);
  const [error, setError] = useState(null);
  const inputRef = useRef(null);
  const dropdownRef = useRef(null);

  // What is shown always follows value: a cleared or replaced value never leaves the old name behind.
  const displayItem = (selectedItem?.id === value ? selectedItem : null) || items.find(i => i.id === value)
    || (value && initialLabel ? { id: value, name: initialLabel } : null);

  // Search items
  const searchItems = useCallback(async (query) => {
    if (requireParty && !supplierId) {
      setItems([]);
      setReason('choose_party');
      return;
    }
    setLoading(true);
    try {
      const params = { limit: 50 };
      if (query) params.search = query;
      if (categoryId) params.category_id = categoryId;
      if (supplierId) params.supplier_id = supplierId;
      if (siteId) params.site_id = siteId;
      if (kind) params.kind = kind;

      const res = await axios.get(`${API}/smart/items`, { params });
      const rows = res.data.items || [];
      setItems(rows);
      setError(null);
      setPartyCats(res.data.party_categories || null);
      setReason(res.data.reason || (supplierId && !query && !rows.length ? 'no_items_in_categories' : null));
    } catch (err) {
      setItems([]);
      setError(loadError(err, 'Item'));
    } finally {
      setLoading(false);
    }
  }, [categoryId, supplierId, siteId, kind, requireParty]);

  // The list opens at once; typing narrows it (debounced ≥300ms per WEB6P)
  useEffect(() => {
    if (!open) return undefined;
    const timeout = setTimeout(() => searchItems(search), search ? 300 : 0);
    return () => clearTimeout(timeout);
  }, [search, open, searchItems, refreshKey]);

  const groups = items.reduce((acc, item) => {
    const name = item.category_name || 'Bina category';
    const group = acc.find(g => g.name === name) || acc[acc.push({ name, kind: item.category_kind, items: [] }) - 1];
    group.items.push(item);
    return acc;
  }, []);

  // Close dropdown on click outside
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelect = (item) => {
    setSelectedItem(item);
    onChange(item.id);
    if (onItemSelect) onItemSelect(item);
    setOpen(false);
    setSearch('');
  };

  const handleClear = (e) => {
    e.stopPropagation();
    setSelectedItem(null);
    onChange(null);
    if (onItemSelect) onItemSelect(null);
  };

  const canAdd = allowCreate && !disabled && !error && !(requireParty && !supplierId) && (!reason || reason === 'no_items_in_categories');
  const openAdd = () => { setAdding(search.trim()); setOpen(false); };
  // The new item comes back with its category units and last rate, exactly like a picked one.
  const handleCreated = async (created) => {
    const params = { search: created.name, limit: 20 };
    if (supplierId) params.supplier_id = supplierId;
    if (siteId) params.site_id = siteId;
    if (kind) params.kind = kind;
    const res = await axios.get(`${API}/smart/items`, { params }).catch(() => null);
    handleSelect((res?.data.items || []).find(i => i.id === created.id) || created);
  };

  return (
    <div className={cn("relative", className)} ref={dropdownRef}>
      <div 
        data-testid={tid} role="combobox" aria-expanded={open} aria-disabled={disabled} tabIndex={disabled ? -1 : 0}
        onKeyDown={e => { if (!disabled && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); setOpen(true); } }}
        className={cn(
          "flex items-center border rounded-md px-3 py-2 cursor-pointer",
          open ? "ring-2 ring-sky-500 border-sky-500" : "border-slate-200 hover:border-slate-300",
          disabled && "opacity-50 cursor-not-allowed"
        )}
        onClick={() => !disabled && setOpen(true)}
      >
        {displayItem ? (
          <div className="flex-1 min-w-0 flex items-center justify-between gap-1">
            <div className="min-w-0 truncate text-left">
              <span className="font-medium text-slate-800">{displayItem.name}</span>
              {displayItem.code && <span className="ml-2 text-xs text-slate-500">({displayItem.code})</span>}
            </div>
            {!disabled && (
              <Button type="button" data-testid={`${tid}-clear`} aria-label="Clear item" size="icon" variant="ghost" className="h-6 w-6" onClick={handleClear}>
                <X className="w-4 h-4" />
              </Button>
            )}
          </div>
        ) : (
          <div className="flex-1 flex items-center text-slate-400">
            <Search className="w-4 h-4 mr-2" />
            <span>{placeholder}</span>
          </div>
        )}
        <ChevronDown className={cn("w-4 h-4 ml-2 text-slate-400 transition-transform", open && "rotate-180")} />
      </div>

      {open && (
        <div className="absolute z-50 mt-1 w-full min-w-[240px] bg-white border rounded-lg shadow-lg overflow-hidden">
          <div className="p-2 border-b">
            <Input
              ref={inputRef}
              data-testid={`${tid}-search`}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={e => { if (e.key === 'Escape') { e.preventDefault(); setOpen(false); } }}
              placeholder="Type to search..."
              autoFocus
              className="h-9"
            />
          </div>
          <div className="max-h-60 overflow-y-auto">
            {loading ? (
              <div className="flex items-center justify-center py-6">
                <Loader2 className="w-5 h-5 animate-spin text-sky-500" />
              </div>
            ) : items.length === 0 ? (
              <div className="px-4 py-6 text-center text-sm text-slate-500" data-testid={`${tid}-empty`}>
                {error ? <p className="font-medium text-red-700" data-testid={`${tid}-error`}>{error}</p> : reason ? <p className="font-medium text-amber-800">{reasonText(reason)}</p> : <p>{search ? `"${search.trim()}" naam ka koi item nahi mila` : 'Abhi koi item nahi'}</p>}
                {onNeedCategories && reason && !['choose_party', 'no_items_in_categories'].includes(reason) && (
                  <Button type="button" size="sm" className="mt-3 bg-amber-600 text-white hover:bg-amber-700" data-testid={`${tid}-attach-categories`} onClick={onNeedCategories}>Category jodo</Button>
                )}
              </div>
            ) : (
              groups.map(group => (
                <div key={group.name} role="group" aria-label={group.name}>
                  <div className="sticky top-0 z-10 flex items-center justify-between bg-slate-100 px-3 py-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-600" data-testid={`${tid}-group-${group.name}`}>
                    <span>{group.name}</span>
                    <span className={group.kind === 'service' ? 'text-sky-700' : 'text-emerald-700'}>{group.kind === 'service' ? 'Service' : 'Material'}</span>
                  </div>
                  {group.items.map(item => (
                    <div
                      key={item.id}
                      data-testid={`${tid}-option-${item.id}`} role="option" aria-selected={value === item.id}
                      className={cn(
                        "px-3 py-2 cursor-pointer hover:bg-slate-50 border-b border-slate-50 last:border-0",
                        value === item.id && "bg-sky-50"
                      )}
                      onClick={() => handleSelect(item)}
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <span className="font-medium text-slate-800">{item.name}</span>
                          {item.code && <span className="ml-2 text-xs text-slate-500">({item.code})</span>}
                        </div>
                        {value === item.id && <Check className="w-4 h-4 text-sky-500" />}
                      </div>
                      <div className="flex items-center gap-2 mt-1">
                        {item.valid_units?.length > 0
                          ? <span className="text-xs text-slate-500">Units: {item.valid_units.map(u => u.symbol).join(', ')}</span>
                          : <span className="text-xs text-amber-700">Is category mein koi unit nahi</span>}
                        {item.last_rate && <span className="text-xs text-green-600">Last ₹{item.last_rate}{item.last_rate_unit ? ` / ${item.last_rate_unit}` : ''}</span>}
                      </div>
                    </div>
                  ))}
                </div>
              ))
            )}
          </div>
          {canAdd && !loading && <AddNewOption label="Naya item jodo" query={search.trim()} permission="masters.item.create" onClick={openAdd} testId={`${tid}-add-new`} />}
        </div>
      )}
      {adding !== null && (
        <QuickAddItemDialog initialName={adding} kind={kind} categories={supplierId ? partyCats || [] : null} onlyCategoryId={categoryId}
          onClose={() => setAdding(null)} onCreated={handleCreated} testId={`${tid}-quick-add`} />
      )}
    </div>
  );
};

/**
 * SmartSupplierSelector - Smart searchable dropdown for suppliers
 * Features:
 * - Filters by item (suppliers who provide this item)
 * - Filters by site (associated suppliers)
 * - Shows last rate and preferred status
 */
export const SmartSupplierSelector = ({ 
  value, 
  onChange, 
  onSupplierSelect,
  itemId,
  siteId,
  initialLabel = '',   // supplier name for edit mode display
  placeholder = "Search suppliers...",
  disabled = false,
  flagNoCategories = false, // entry forms: mark suppliers that have no item category yet
  allowCreate = true,        // "Naya supplier jodo" from the list
  filterCategories = [],     // [{id, name}]: only suppliers carrying all of these categories
  testId,
  className
}) => {
  const uniqueId = useId();
  const tid = testId || `smart-supplier-${uniqueId.replaceAll(':', '')}`;
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState('');
  const [suppliers, setSuppliers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedSupplier, setSelectedSupplier] = useState(null);
  const [adding, setAdding] = useState(null);
  const [error, setError] = useState(null);
  const dropdownRef = useRef(null);

  // What is shown always follows value (a supplier without categories included): never a stale or empty name.
  const displaySupplier = (selectedSupplier?.id === value ? selectedSupplier : null) || suppliers.find(s => s.id === value)
    || (value && initialLabel ? { id: value, name: initialLabel } : null);

  const filterIds = filterCategories.map(c => c.id).join(',');
  // Search suppliers
  const searchSuppliers = useCallback(async (query) => {
    setLoading(true);
    try {
      const params = { limit: 50 };
      if (query) params.search = query;
      if (itemId) params.item_id = itemId;
      if (siteId) params.site_id = siteId;
      if (filterIds) params.category_ids = filterIds;
      
      const res = await axios.get(`${API}/smart/suppliers`, { params });
      setSuppliers(res.data.suppliers || []);
      setError(null);
    } catch (err) {
      setSuppliers([]);
      setError(loadError(err, 'Supplier'));
    } finally {
      setLoading(false);
    }
  }, [itemId, siteId, filterIds]);

  // The universal supplier list opens at once; typing narrows it.
  useEffect(() => {
    if (!open) return undefined;
    const timeout = setTimeout(() => searchSuppliers(search), search ? 300 : 0);
    return () => clearTimeout(timeout);
  }, [search, open, searchSuppliers]);

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelect = (supplier) => {
    setSelectedSupplier(supplier);
    onChange(supplier.id);
    if (onSupplierSelect) onSupplierSelect(supplier);
    setOpen(false);
    setSearch('');
  };
  const openAdd = () => { setAdding(search.trim()); setOpen(false); };

  const handleClear = (e) => {
    e.stopPropagation();
    setSelectedSupplier(null);
    onChange(null);
    if (onSupplierSelect) onSupplierSelect(null);
  };

  return (
    <div className={cn("relative", className)} ref={dropdownRef}>
      <div 
        data-testid={tid} role="combobox" aria-expanded={open} aria-disabled={disabled} tabIndex={disabled ? -1 : 0}
        onKeyDown={e => { if (!disabled && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); setOpen(true); } }}
        className={cn(
          "flex items-center border rounded-md px-3 py-2 cursor-pointer",
          open ? "ring-2 ring-sky-500 border-sky-500" : "border-slate-200 hover:border-slate-300",
          disabled && "opacity-50 cursor-not-allowed"
        )}
        onClick={() => !disabled && setOpen(true)}
      >
        {displaySupplier ? (
          <div className="flex-1 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="font-medium text-slate-800">{displaySupplier.name}</span>
              {displaySupplier.is_preferred && <Star className="w-4 h-4 text-amber-500 fill-amber-500" />}
            </div>
            {!disabled && (
              <Button type="button" data-testid={`${tid}-clear`} size="icon" variant="ghost" className="h-6 w-6" onClick={handleClear}>
                <X className="w-4 h-4" />
              </Button>
            )}
          </div>
        ) : (
          <div className="flex-1 flex items-center text-slate-400">
            <Search className="w-4 h-4 mr-2" />
            <span>{placeholder}</span>
          </div>
        )}
        <ChevronDown className={cn("w-4 h-4 ml-2 text-slate-400 transition-transform", open && "rotate-180")} />
      </div>

      {open && (
        <div className="absolute z-50 mt-1 w-full min-w-[240px] bg-white border rounded-lg shadow-lg overflow-hidden">
          <div className="p-2 border-b">
            <Input
              data-testid={`${tid}-search`} value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={e => { if (e.key === 'Escape') { e.preventDefault(); setOpen(false); } }}
              placeholder="Type to search..."
              autoFocus
              className="h-9"
            />
          </div>
          <CategoryFilterNote categories={filterCategories} testId={`${tid}-category-filter`} />
          <div className="max-h-60 overflow-y-auto">
            {loading ? (
              <div className="flex items-center justify-center py-6">
                <Loader2 className="w-5 h-5 animate-spin text-sky-500" />
              </div>
            ) : suppliers.length === 0 ? (
              <div className="text-center py-6 px-3 text-slate-500 text-sm" data-testid={`${tid}-empty`}>
                {error ? <span className="font-medium text-red-700" data-testid={`${tid}-error`}>{error}</span> : search ? `"${search.trim()}" naam ka koi supplier nahi mila` : filterIds ? filteredEmpty(filterCategories, 'supplier') : 'Parties Master mein abhi koi supplier nahi'}
              </div>
            ) : (
              suppliers.map(supplier => (
                <div
                  key={supplier.id}
                  data-testid={`${tid}-option-${supplier.id}`} role="option" aria-selected={value === supplier.id}
                  className={cn(
                    "px-3 py-2 cursor-pointer hover:bg-slate-50 border-b border-slate-50 last:border-0",
                    value === supplier.id && "bg-sky-50"
                  )}
                  onClick={() => handleSelect(supplier)}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-slate-800">{supplier.name}</span>
                      {supplier.is_preferred && <Star className="w-4 h-4 text-amber-500 fill-amber-500" />}
                      {supplier.is_site_associated && <span className="text-xs px-1.5 py-0.5 rounded bg-green-100 text-green-700">Site</span>}
                      {flagNoCategories && !supplier.item_category_ids?.length && <span className="text-xs px-1.5 py-0.5 rounded bg-amber-100 text-amber-800">Category nahi lagi</span>}
                    </div>
                    {value === supplier.id && <Check className="w-4 h-4 text-sky-500" />}
                  </div>
                  {supplier.last_rate && (
                    <div className="text-xs text-slate-500 mt-1">Last rate: ₹{supplier.last_rate}</div>
                  )}
                </div>
              ))
            )}
          </div>
          {allowCreate && !loading && !error && <AddNewOption label="Naya supplier jodo" query={search.trim()} permission="masters.party.create" onClick={openAdd} testId={`${tid}-add-new`} />}
        </div>
      )}
      {adding !== null && (
        <QuickAddPartyDialog initialName={adding} partyType="supplier" lockType needCategories={flagNoCategories} initialCategoryIds={filterCategories.map(c => c.id)}
          onClose={() => setAdding(null)} onCreated={handleSelect} testId={`${tid}-quick-add`} />
      )}
    </div>
  );
};

/**
 * SmartPartySelector - Smart searchable dropdown for any party type
 */
export const SmartPartySelector = ({ 
  value, 
  onChange, 
  onPartySelect,
  partyType,
  siteId,
  initialLabel = '',   // party name for edit mode display
  placeholder = "Search parties...",
  disabled = false,
  flagNoCategories = false, // entry forms: mark parties that have no item category yet
  allowCreate = true,        // "Naya party jodo" from the list
  filterCategories = [],     // [{id, name}]: only parties carrying all of these categories
  testId,
  className
}) => {
  const uniqueId = useId();
  const tid = testId || `smart-party-${uniqueId.replaceAll(':', '')}`;
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState('');
  const [parties, setParties] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedParty, setSelectedParty] = useState(null);
  const [adding, setAdding] = useState(null);
  const [error, setError] = useState(null);
  const dropdownRef = useRef(null);

  // What is shown always follows value: a cleared or replaced value never leaves the old name behind.
  const displayParty = (selectedParty?.id === value ? selectedParty : null) || parties.find(p => p.id === value)
    || (value && initialLabel ? { id: value, name: initialLabel } : null);

  const filterIds = filterCategories.map(c => c.id).join(',');
  const searchParties = useCallback(async (query) => {
    setLoading(true);
    try {
      const params = { limit: 50 };
      if (query) params.search = query;
      if (partyType) params.party_type = partyType;
      if (siteId) params.site_id = siteId;
      if (filterIds) params.category_ids = filterIds;
      
      const res = await axios.get(`${API}/smart/parties`, { params });
      setParties(res.data.parties || []);
      setError(null);
    } catch (err) {
      setParties([]);
      setError(loadError(err, 'Party'));
    } finally {
      setLoading(false);
    }
  }, [partyType, siteId, filterIds]);

  // The universal party list opens at once; typing narrows it.
  useEffect(() => {
    if (!open) return undefined;
    const timeout = setTimeout(() => searchParties(search), search ? 300 : 0);
    return () => clearTimeout(timeout);
  }, [search, open, searchParties]);

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelect = (party) => {
    setSelectedParty(party);
    onChange(party.id);
    if (onPartySelect) onPartySelect(party);
    setOpen(false);
    setSearch('');
  };
  const openAdd = () => { setAdding(search.trim()); setOpen(false); };

  const handleClear = (e) => {
    e.stopPropagation();
    setSelectedParty(null);
    onChange(null);
    if (onPartySelect) onPartySelect(null);
  };

  return (
    <div className={cn("relative", className)} ref={dropdownRef}>
      <div
        data-testid={tid} role="combobox" aria-expanded={open} aria-disabled={disabled} tabIndex={disabled ? -1 : 0}
        onKeyDown={e => { if (!disabled && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); setOpen(true); } }}
        className={cn(
          "flex items-center border rounded-md px-3 py-2 cursor-pointer",
          open ? "ring-2 ring-sky-500 border-sky-500" : "border-slate-200 hover:border-slate-300",
          disabled && "opacity-50 cursor-not-allowed"
        )}
        onClick={() => !disabled && setOpen(true)}
      >
        {displayParty ? (
          <div className="flex-1 flex items-center justify-between">
            <span className="font-medium text-slate-800">{displayParty.name}</span>
            {!disabled && (
              <Button type="button" data-testid={`${tid}-clear`} size="icon" variant="ghost" className="h-6 w-6" onClick={handleClear}>
                <X className="w-4 h-4" />
              </Button>
            )}
          </div>
        ) : (
          <div className="flex-1 flex items-center text-slate-400">
            <Search className="w-4 h-4 mr-2" />
            <span>{placeholder}</span>
          </div>
        )}
        <ChevronDown className={cn("w-4 h-4 ml-2 text-slate-400 transition-transform", open && "rotate-180")} />
      </div>

      {open && (
        <div className="absolute z-50 mt-1 w-full min-w-[240px] bg-white border rounded-lg shadow-lg overflow-hidden">
          <div className="p-2 border-b">
            <Input
              data-testid={`${tid}-search`} value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={e => { if (e.key === 'Escape') { e.preventDefault(); setOpen(false); } }}
              placeholder="Type to search..."
              autoFocus
              className="h-9"
            />
          </div>
          <CategoryFilterNote categories={filterCategories} testId={`${tid}-category-filter`} />
          <div className="max-h-60 overflow-y-auto">
            {loading ? (
              <div className="flex items-center justify-center py-6">
                <Loader2 className="w-5 h-5 animate-spin text-sky-500" />
              </div>
            ) : parties.length === 0 ? (
              <div className="text-center py-6 px-3 text-slate-500 text-sm" data-testid={`${tid}-empty`}>
                {error ? <span className="font-medium text-red-700" data-testid={`${tid}-error`}>{error}</span> : search ? `"${search.trim()}" naam ki koi party nahi mili` : filterIds ? filteredEmpty(filterCategories, partyType ? partyType.replace(/_/g, ' ') : 'party') : 'Parties Master mein abhi koi party nahi'}
              </div>
            ) : (
              parties.map(party => (
                <div
                  key={party.id}
                  data-testid={`${tid}-option-${party.id}`} role="option" aria-selected={value === party.id}
                  className={cn(
                    "px-3 py-2 cursor-pointer hover:bg-slate-50 border-b border-slate-50 last:border-0",
                    value === party.id && "bg-sky-50"
                  )}
                  onClick={() => handleSelect(party)}
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="font-medium text-slate-800">{party.name}</span>
                      {party.code && <span className="ml-2 text-xs text-slate-500">({party.code})</span>}
                    </div>
                    {value === party.id && <Check className="w-4 h-4 text-sky-500" />}
                  </div>
                  <div className="flex items-center gap-2 mt-1">
                    <span className="text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-600 capitalize">{party.party_type?.replace('_', ' ')}</span>
                    {party.is_site_associated && <span className="text-xs px-1.5 py-0.5 rounded bg-green-100 text-green-700">Site</span>}
                    {flagNoCategories && !party.item_category_ids?.length && <span className="text-xs px-1.5 py-0.5 rounded bg-amber-100 text-amber-800">Category nahi lagi</span>}
                  </div>
                </div>
              ))
            )}
          </div>
          {allowCreate && !loading && !error && <AddNewOption label={`Naya ${partyType ? partyType.replace(/_/g, ' ') : 'party'} jodo`} query={search.trim()} permission="masters.party.create" onClick={openAdd} testId={`${tid}-add-new`} />}
        </div>
      )}
      {adding !== null && (
        <QuickAddPartyDialog initialName={adding} partyType={partyType} lockType={Boolean(partyType)} needCategories={flagNoCategories} initialCategoryIds={filterCategories.map(c => c.id)}
          onClose={() => setAdding(null)} onCreated={handleSelect} testId={`${tid}-quick-add`} />
      )}
    </div>
  );
};

/**
 * SmartVehicleSelector - Smart searchable dropdown for vehicles
 */
export const SmartVehicleSelector = ({ 
  value, 
  onChange, 
  vehicleType,
  placeholder = "Search vehicles...",
  disabled = false,
  className
}) => {
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState('');
  const [vehicles, setVehicles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedVehicle, setSelectedVehicle] = useState(null);
  const dropdownRef = useRef(null);

  const searchVehicles = useCallback(async (query) => {
    if (!query || query.length < 1) {
      setVehicles([]);
      return;
    }
    setLoading(true);
    try {
      const params = { search: query, limit: 20 };
      if (vehicleType) params.vehicle_type = vehicleType;
      
      const res = await axios.get(`${API}/smart/vehicles`, { params });
      setVehicles(res.data.vehicles || []);
    } catch (err) {
      console.error('Failed to search vehicles:', err);
    } finally {
      setLoading(false);
    }
  }, [vehicleType]);

  useEffect(() => {
    const timeout = setTimeout(() => {
      if (open && search) searchVehicles(search);
    }, 300);
    return () => clearTimeout(timeout);
  }, [search, open, searchVehicles]);

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleSelect = (vehicle) => {
    setSelectedVehicle(vehicle);
    onChange(vehicle.vehicle_no);
    setOpen(false);
    setSearch('');
  };

  const handleClear = (e) => {
    e.stopPropagation();
    setSelectedVehicle(null);
    onChange('');
  };

  return (
    <div className={cn("relative", className)} ref={dropdownRef}>
      <div 
        className={cn(
          "flex items-center border rounded-md px-3 py-2 cursor-pointer",
          open ? "ring-2 ring-sky-500 border-sky-500" : "border-slate-200 hover:border-slate-300",
          disabled && "opacity-50 cursor-not-allowed"
        )}
        onClick={() => !disabled && setOpen(true)}
      >
        {selectedVehicle || value ? (
          <div className="flex-1 flex items-center justify-between">
            <span className="font-bold text-slate-800">{selectedVehicle?.vehicle_no || value}</span>
            {!disabled && (
              <Button size="icon" variant="ghost" className="h-6 w-6" onClick={handleClear}>
                <X className="w-4 h-4" />
              </Button>
            )}
          </div>
        ) : (
          <div className="flex-1 flex items-center text-slate-400">
            <Search className="w-4 h-4 mr-2" />
            <span>{placeholder}</span>
          </div>
        )}
        <ChevronDown className={cn("w-4 h-4 ml-2 text-slate-400 transition-transform", open && "rotate-180")} />
      </div>

      {open && (
        <div className="absolute z-50 mt-1 w-full bg-white border rounded-lg shadow-lg max-h-80 overflow-hidden">
          <div className="p-2 border-b">
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value.toUpperCase())}
              placeholder="Type vehicle number..."
              autoFocus
              className="h-9 uppercase"
            />
          </div>
          <div className="max-h-60 overflow-y-auto">
            {loading ? (
              <div className="flex items-center justify-center py-6">
                <Loader2 className="w-5 h-5 animate-spin text-sky-500" />
              </div>
            ) : vehicles.length === 0 ? (
              <div className="text-center py-6 text-slate-400 text-sm">
                {search ? (
                  <div>
                    <p>No matching vehicles</p>
                    <p className="mt-1">Use "{search}" as new entry</p>
                  </div>
                ) : 'Start typing to search'}
              </div>
            ) : (
              vehicles.map(vehicle => (
                <div
                  key={vehicle.id}
                  className={cn(
                    "px-3 py-2 cursor-pointer hover:bg-slate-50 border-b border-slate-50 last:border-0",
                    value === vehicle.vehicle_no && "bg-sky-50"
                  )}
                  onClick={() => handleSelect(vehicle)}
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="font-bold text-slate-800">{vehicle.vehicle_no}</span>
                      <span className="ml-2 text-xs text-slate-500 capitalize">{vehicle.vehicle_type}</span>
                    </div>
                    {value === vehicle.vehicle_no && <Check className="w-4 h-4 text-sky-500" />}
                  </div>
                  <div className="text-xs text-slate-500 mt-1">
                    <span className={vehicle.owner_type === 'own' ? 'text-green-600' : 'text-orange-600'}>
                      {vehicle.owner_type === 'own' ? 'Company Vehicle' : 'Hired'}
                    </span>
                    {vehicle.capacity && ` • ${vehicle.capacity}`}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};

// One searchable list for every unit picker: it opens at once, typing narrows it.
const UnitDropdown = ({ value, onChange, options, placeholder, emptyText, disabled, testId, className, onAdd }) => {
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState('');
  const ref = useRef(null);
  useEffect(() => {
    const away = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', away);
    return () => document.removeEventListener('mousedown', away);
  }, []);
  const query = search.trim().toLowerCase();
  const shown = options.filter(o => !query || o.value.toLowerCase().includes(query) || o.label.toLowerCase().includes(query));
  const pick = (unit) => { onChange(unit); setOpen(false); setSearch(''); };
  const add = () => { onAdd(search.trim()); setOpen(false); setSearch(''); };
  return (
    <div className={cn("relative", className)} ref={ref}>
      <button
        type="button" data-testid={testId} data-value={value || ''} role="combobox" aria-expanded={open} aria-label="Unit" disabled={disabled}
        onClick={() => setOpen(o => !o)}
        className={cn(
          "flex h-10 w-full items-center justify-between gap-2 rounded-md border bg-white px-3 text-left text-sm",
          open ? "ring-2 ring-sky-500 border-sky-500" : "border-slate-200 hover:border-slate-300",
          disabled && "opacity-60 cursor-not-allowed"
        )}
      >
        <span className={cn("truncate", value ? "font-medium text-slate-800" : "text-slate-400")}>{value || placeholder}</span>
        <Search className="h-4 w-4 shrink-0 text-slate-400" />
      </button>
      {open && (
        <div className="absolute z-50 mt-1 w-full min-w-[200px] overflow-hidden rounded-lg border bg-white shadow-lg">
          <div className="border-b p-2">
            <Input
              data-testid={`${testId}-search`} value={search} autoFocus className="h-9" placeholder="Unit khojiye..."
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Escape') setOpen(false);
                if (e.key === 'Enter') { e.preventDefault(); if (shown.length) pick(shown[0].value); }
              }}
            />
          </div>
          <div className="max-h-56 overflow-y-auto" role="listbox">
            {shown.length === 0 ? (
              <p className="px-3 py-4 text-center text-sm text-slate-500" data-testid={`${testId}-empty`}>{options.length ? 'Koi unit nahi mila' : emptyText}</p>
            ) : shown.map(o => (
              <div
                key={o.value} role="option" aria-selected={o.value === value} data-testid={`${testId}-option-${o.value}`}
                onClick={() => pick(o.value)}
                className={cn("flex cursor-pointer items-center justify-between gap-2 px-3 py-2 text-sm hover:bg-slate-50", o.value === value && "bg-sky-50")}
              >
                <span className="min-w-0">
                  <span className="font-medium text-slate-800">{o.value}</span>
                  {o.label !== o.value && <span className="ml-2 text-xs text-slate-500">{o.label}</span>}
                </span>
                {o.value === value && <Check className="h-4 w-4 shrink-0 text-sky-500" />}
              </div>
            ))}
          </div>
          {onAdd && <AddNewOption label="Naya unit jodo" query={search.trim()} permission="masters.unit.create" onClick={add} testId={`${testId}-add-new`} />}
        </div>
      )}
    </div>
  );
};
const withSaved = (options, value) => (value && !options.some(o => o.value === value) ? [{ value, label: value }, ...options] : options);

/**
 * SmartUnitSelector - Dropdown for units, filtered by item
 */
export const SmartUnitSelector = ({ 
  value, 
  onChange, 
  itemId,
  strict = false,   // entry forms: only the units of the item's category, never the whole list
  allowCreate = true,  // "Naya unit jodo": it joins the item's category and comes back chosen
  disabled = false,
  testId,
  className
}) => {
  const uniqueId = useId();
  const tid = testId || `smart-unit-${uniqueId.replaceAll(':', '')}`;
  const [units, setUnits] = useState([]);
  const [loading, setLoading] = useState(false);
  const [bound, setBound] = useState(false);
  const [categoryId, setCategoryId] = useState(null);
  const [reload, setReload] = useState(0);
  const [adding, setAdding] = useState(null);

  useEffect(() => {
    const loadUnits = async () => {
      setLoading(true);
      try {
        setBound(false);
        setCategoryId(null);
        if (itemId) {
          // Units of the item's category
          const res = await axios.get(`${API}/smart/units-for-item/${itemId}`);
          const itemUnits = res.data.units || [];
          setCategoryId(res.data.category_id || null);
          if (strict && res.data.source === 'category') {
            setUnits(itemUnits);
            setBound(true);
            if (!value && itemUnits.length === 1) onChange(itemUnits[0].symbol);
            return;
          }
          if (itemUnits.length > 0) {
            setUnits(itemUnits);
            // Auto-select primary unit if none selected
            if (!value) {
              const primary = itemUnits.find(u => u.is_primary);
              if (primary) onChange(primary.symbol);
              else onChange(itemUnits[0].symbol);
            }
            return;
          }
        } else if (strict) {
          setUnits([]);
          return;
        }
        // Fallback: Load all units (no item, or an old item without a category)
        const res = await axios.get(`${API}/units`);
        setUnits(res.data.units || []);
      } catch (err) {
        console.error('Failed to load units:', err);
        try {
          const res = await axios.get(`${API}/units`);
          setUnits(res.data.units || []);
        } catch (e) {}
      } finally {
        setLoading(false);
      }
    };
    
    loadUnits();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [itemId, reload]);

  const handleCreated = async (unit) => { onChange(unit.symbol); setReload(n => n + 1); };

  if (loading) {
    return <div data-testid={`${tid}-loading`} className="h-10 flex items-center"><Loader2 className="w-4 h-4 animate-spin" /></div>;
  }

  const noItem = strict && !itemId;
  const none = noItem ? 'Pehle item chuniye' : bound && !units.length ? 'Is category mein koi unit nahi' : '';
  const options = units.map(unit => ({
    value: unit.symbol,
    label: `${unit.name}${unit.base_unit_symbol ? ` · 1 = ${unit.conversion_factor} ${unit.base_unit_symbol}` : ''}${unit.is_primary ? ' ★' : ''}`,
  }));
  return (
    <>
      <UnitDropdown value={value} onChange={onChange} options={withSaved(options, value)} placeholder={none || 'Select unit'}
        emptyText={none || 'Koi unit nahi'} disabled={disabled || noItem} testId={tid} className={className}
        onAdd={allowCreate && !disabled && !noItem ? setAdding : undefined} />
      {adding !== null && (
        <QuickAddUnitDialog initialName={adding} categoryId={categoryId} onClose={() => setAdding(null)} onCreated={handleCreated} testId={`${tid}-quick-add`} />
      )}
    </>
  );
};

export default {
  SmartItemSelector,
  SmartSupplierSelector,
  SmartPartySelector,
  SmartVehicleSelector,
  SmartUnitSelector
};

// Stock positions of one site (item, unit, quantity): what an outward move can draw from.
export const useSiteStock = (siteId) => {
  const [positions, setPositions] = useState([]);
  useEffect(() => {
    if (!siteId) { setPositions([]); return undefined; }
    let live = true;
    axios.get('/api/inventory/stock', { params: { site_id: siteId } })
      .then(res => live && setPositions(res.data.stocks ?? [])).catch(() => live && setPositions([]));
    return () => { live = false; };
  }, [siteId]);
  return positions;
};

/**
 * StockUnitSelect - outward moves (issue, transfer, shortage): only the units this item is stocked in at the site.
 */
export const StockUnitSelect = ({ value, onChange, itemId, positions = [], disabled = false, testId, className }) => {
  const units = [...new Set(positions.filter(p => p.item_id === itemId && p.quantity > 0 && p.unit).map(p => p.unit))];
  const only = units.length === 1 ? units[0] : '';
  useEffect(() => {
    if (itemId && only && value !== only) onChange(only);
  }, [itemId, only]); // eslint-disable-line react-hooks/exhaustive-deps
  const none = !itemId ? 'Pehle item chuniye' : units.length ? '' : 'Is site par stock nahi';
  return (
    <UnitDropdown value={value} onChange={onChange} options={withSaved(units.map(unit => ({ value: unit, label: unit })), value)}
      placeholder={none || 'Select unit'} emptyText={none || 'Koi unit nahi'} disabled={disabled || !itemId} testId={testId} className={className} />
  );
};
