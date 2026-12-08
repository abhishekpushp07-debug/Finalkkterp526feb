import React, { useState, useEffect } from 'react';
import { savedFiltersAPI } from '../services/api';
import { Bookmark, X, ChevronDown } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { toast } from 'sonner';
import { useAuth } from '../context/AuthContext';
import { canPermission } from '../services/pagePolicies';

/**
 * SavedFilters — Reusable component for saving/loading filter presets
 * Props:
 *   page: string - unique page identifier (e.g. 'bills', 'payments')
 *   currentFilters: object - current filter state
 *   onApply: (filters) => void - callback to apply a saved filter
 */
export const SavedFilters = ({ page, currentFilters, onApply }) => {
  const [savedList, setSavedList] = useState([]);
  const [showSave, setShowSave] = useState(false);
  const [showList, setShowList] = useState(false);
  const [name, setName] = useState('');
  const { user } = useAuth();
  const canView = canPermission(user, 'operations.saved_filters.view');   // no right: no call (was a harmless 403)

  const load = async () => {
    if (!canView) return;
    try {
      const res = await savedFiltersAPI.list(page);
      setSavedList(res.data?.filters || []);
    } catch {}
  };

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { load(); }, [page, canView]);

  const handleSave = async () => {
    if (!name.trim()) { toast.error('Enter a filter name'); return; }
    try {
      await savedFiltersAPI.create({ name: name.trim(), page, filters: currentFilters });
      toast.success('Filter saved');
      setName('');
      setShowSave(false);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save');
    }
  };

  const handleDelete = async (id) => {
    try {
      await savedFiltersAPI.remove(id);
      toast.success('Filter removed');
      load();
    } catch {}
  };

  const hasActiveFilters = Object.values(currentFilters).some(v => v && v !== '');

  return (
    <div className="relative inline-flex items-center gap-1" data-testid="saved-filters">
      {/* Save current */}
      {hasActiveFilters && (
        <Button size="sm" variant="ghost" className="h-8 text-xs text-slate-500" onClick={() => setShowSave(!showSave)} data-access-permission="operations.saved_filters.create" data-testid="save-filter-btn">
          <Bookmark className="w-3.5 h-3.5 mr-1" /> Save
        </Button>
      )}

      {/* Load saved */}
      {savedList.length > 0 && (
        <Button size="sm" variant="ghost" className="h-8 text-xs text-slate-500" onClick={() => setShowList(!showList)} data-testid="load-filter-btn">
          <ChevronDown className="w-3.5 h-3.5 mr-1" /> Saved ({savedList.length})
        </Button>
      )}

      {/* Save dialog */}
      {showSave && (
        <div className="absolute top-full left-0 mt-1 z-20 bg-white border border-slate-200 rounded-lg shadow-lg p-3 w-64" data-testid="save-filter-dialog">
          <p className="text-xs text-slate-500 mb-2">Save current filters as:</p>
          <div className="flex gap-2">
            <Input className="h-8 text-sm" placeholder="Filter name..." value={name} onChange={e => setName(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleSave()} data-access-permission="operations.saved_filters.create" data-testid="filter-name-input" autoFocus />
            <Button size="sm" className="h-8" onClick={handleSave} data-access-permission="operations.saved_filters.create" data-testid="confirm-save-filter">Save</Button>
          </div>
        </div>
      )}

      {/* Saved list dropdown */}
      {showList && (
        <div className="absolute top-full right-0 mt-1 z-20 bg-white border border-slate-200 rounded-lg shadow-lg w-56 max-h-48 overflow-y-auto" data-testid="saved-filter-list">
          {savedList.map(sf => (
            <div key={sf.id} className="flex items-center justify-between px-3 py-2 hover:bg-slate-50 border-b border-slate-100 last:border-0">
              <button className="text-sm text-slate-700 hover:text-slate-900 flex-1 text-left truncate"
                onClick={() => { onApply(sf.filters); setShowList(false); toast.success(`Applied: ${sf.name}`); }}
                data-testid={`apply-filter-${sf.id}`}>
                {sf.name}
              </button>
              <button className="p-1 text-slate-400 hover:text-red-500 shrink-0" onClick={() => handleDelete(sf.id)} data-access-permission="operations.saved_filters.delete" data-testid={`delete-filter-${sf.id}`} aria-label={`Delete filter ${sf.name}`}>
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Backdrop to close dropdowns */}
      {(showSave || showList) && <div className="fixed inset-0 z-10" onClick={() => { setShowSave(false); setShowList(false); }} />}
    </div>
  );
};

export default SavedFilters;
