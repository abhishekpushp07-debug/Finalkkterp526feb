import React, { useState, useEffect, useRef, useCallback, useId } from 'react';
import { Search, Loader2, Check, ChevronDown, X, Star } from 'lucide-react';
import { Input } from './ui/input';
import { Button } from './ui/button';
import axios from '../services/managedAxios';
import { cn } from '../lib/utils';

const API = `/api/masters`;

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
  initialLabel = '',   // Used when value is pre-set (edit mode) but item not in search results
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
  const inputRef = useRef(null);
  const dropdownRef = useRef(null);

  // Load selected item details
  useEffect(() => {
    if (value && !selectedItem) {
      // Try to find from already loaded items
      const found = items.find(i => i.id === value);
      if (found) setSelectedItem(found);
      // else: will use initialLabel as fallback display (see render below)
    }
  }, [value, items, selectedItem]);

  // Synthetic display item — uses initialLabel in edit mode when real item not loaded yet
  const displayItem = selectedItem || (value && initialLabel ? { id: value, name: initialLabel } : null);

  // Search items
  const searchItems = useCallback(async (query) => {
    if (!query || query.length < 1) {
      setItems([]);
      return;
    }
    setLoading(true);
    try {
      const params = { search: query, limit: 20 };
      if (categoryId) params.category_id = categoryId;
      if (supplierId) params.supplier_id = supplierId;
      if (siteId) params.site_id = siteId;
      
      const res = await axios.get(`${API}/smart/items`, { params });
      setItems(res.data.items || []);
    } catch (err) {
      console.error('Failed to search items:', err);
    } finally {
      setLoading(false);
    }
  }, [categoryId, supplierId, siteId]);

  // Debounced search (≥300ms per WEB6P)
  useEffect(() => {
    const timeout = setTimeout(() => {
      if (open && search) searchItems(search);
    }, 300);
    return () => clearTimeout(timeout);
  }, [search, open, searchItems]);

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
          <div className="flex-1 flex items-center justify-between">
            <div>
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
        <div className="absolute z-50 mt-1 w-full bg-white border rounded-lg shadow-lg max-h-80 overflow-hidden">
          <div className="p-2 border-b">
            <Input
              ref={inputRef}
              data-testid={`${tid}-search`}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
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
              <div className="text-center py-6 text-slate-400 text-sm">
                {search ? 'No items found' : 'Start typing to search'}
              </div>
            ) : (
              items.map(item => (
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
                    {item.category && <span className="text-xs px-2 py-0.5 rounded bg-amber-100 text-amber-700">{item.category}</span>}
                    {item.valid_units?.length > 0 && (
                      <span className="text-xs text-slate-500">
                        Units: {item.valid_units.map(u => u.symbol).join(', ')}
                      </span>
                    )}
                    {item.last_rate && <span className="text-xs text-green-600">₹{item.last_rate}</span>}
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
  className
}) => {
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState('');
  const [suppliers, setSuppliers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedSupplier, setSelectedSupplier] = useState(null);
  const dropdownRef = useRef(null);

  // Synthetic display supplier — uses initialLabel in edit mode
  const displaySupplier = selectedSupplier || (value && initialLabel ? { id: value, name: initialLabel } : null);

  // Search suppliers
  const searchSuppliers = useCallback(async (query) => {
    if (!query || query.length < 1) {
      setSuppliers([]);
      return;
    }
    setLoading(true);
    try {
      const params = { search: query, limit: 20 };
      if (itemId) params.item_id = itemId;
      if (siteId) params.site_id = siteId;
      
      const res = await axios.get(`${API}/smart/suppliers`, { params });
      setSuppliers(res.data.suppliers || []);
    } catch (err) {
      console.error('Failed to search suppliers:', err);
    } finally {
      setLoading(false);
    }
  }, [itemId, siteId]);

  useEffect(() => {
    const timeout = setTimeout(() => {
      if (open && search) searchSuppliers(search);
    }, 300);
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

  const handleClear = (e) => {
    e.stopPropagation();
    setSelectedSupplier(null);
    onChange(null);
    if (onSupplierSelect) onSupplierSelect(null);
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
        {displaySupplier ? (
          <div className="flex-1 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="font-medium text-slate-800">{displaySupplier.name}</span>
              {displaySupplier.is_preferred && <Star className="w-4 h-4 text-amber-500 fill-amber-500" />}
            </div>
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
              onChange={(e) => setSearch(e.target.value)}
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
            ) : suppliers.length === 0 ? (
              <div className="text-center py-6 text-slate-400 text-sm">
                {search ? 'No suppliers found' : 'Start typing to search'}
              </div>
            ) : (
              suppliers.map(supplier => (
                <div
                  key={supplier.id}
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
        </div>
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
  const dropdownRef = useRef(null);

  // Synthetic display party — uses initialLabel in edit mode
  const displayParty = selectedParty || (value && initialLabel ? { id: value, name: initialLabel } : null);

  const searchParties = useCallback(async (query) => {
    if (!query || query.length < 1) {
      setParties([]);
      return;
    }
    setLoading(true);
    try {
      const params = { search: query, limit: 20 };
      if (partyType) params.party_type = partyType;
      if (siteId) params.site_id = siteId;
      
      const res = await axios.get(`${API}/smart/parties`, { params });
      setParties(res.data.parties || []);
    } catch (err) {
      console.error('Failed to search parties:', err);
    } finally {
      setLoading(false);
    }
  }, [partyType, siteId]);

  useEffect(() => {
    const timeout = setTimeout(() => {
      if (open && search) searchParties(search);
    }, 300);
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

  const handleClear = (e) => {
    e.stopPropagation();
    setSelectedParty(null);
    onChange(null);
    if (onPartySelect) onPartySelect(null);
  };

  return (
    <div className={cn("relative", className)} ref={dropdownRef}>
      <div
        data-testid={tid} role="combobox" aria-expanded={open}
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
        <div className="absolute z-50 mt-1 w-full bg-white border rounded-lg shadow-lg max-h-80 overflow-hidden">
          <div className="p-2 border-b">
            <Input
              data-testid={`${tid}-search`} value={search}
              onChange={(e) => setSearch(e.target.value)}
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
            ) : parties.length === 0 ? (
              <div className="text-center py-6 text-slate-400 text-sm">
                {search ? 'No parties found' : 'Start typing to search'}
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

/**
 * SmartUnitSelector - Dropdown for units, filtered by item
 */
export const SmartUnitSelector = ({ 
  value, 
  onChange, 
  itemId,
  disabled = false,
  testId,
  className
}) => {
  const uniqueId = useId();
  const tid = testId || `smart-unit-${uniqueId.replaceAll(':', '')}`;
  const [units, setUnits] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const loadUnits = async () => {
      setLoading(true);
      try {
        if (itemId) {
          // Try loading item-specific units first
          const res = await axios.get(`${API}/smart/units-for-item/${itemId}`);
          const itemUnits = res.data.units || [];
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
        }
        // Fallback: Load all units (no item or no mappings found)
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
  }, [itemId]);

  if (loading) {
    return <div data-testid={`${tid}-loading`} className="h-10 flex items-center"><Loader2 className="w-4 h-4 animate-spin" /></div>;
  }

  return (
    <select
      data-testid={tid}
      value={value || ''}
      onChange={(e) => onChange(e.target.value)}
      disabled={disabled}
      className={cn(
        "w-full h-10 px-3 py-2 border rounded-md bg-white text-slate-800",
        "focus:outline-none focus:ring-2 focus:ring-sky-500",
        disabled && "opacity-50 cursor-not-allowed",
        className
      )}
    >
      <option value="">Select unit</option>
      {/* Fallback: show pre-set unit while list loads — prevents blank display in edit mode */}
      {value && !units.find(u => u.symbol === value) && (
        <option value={value}>{value}</option>
      )}
      {units.map(unit => (
        <option key={unit.id || unit.symbol} value={unit.symbol}>
          {unit.symbol} - {unit.name} {unit.is_primary && '★'}
        </option>
      ))}
    </select>
  );
};

export default {
  SmartItemSelector,
  SmartSupplierSelector,
  SmartPartySelector,
  SmartVehicleSelector,
  SmartUnitSelector
};
