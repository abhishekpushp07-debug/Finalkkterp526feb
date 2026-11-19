import React, { useCallback, useEffect, useState } from 'react';
import { FolderPlus, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { Button } from '../ui/button';
import { ReportModal } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';

// One item-category database for every screen: masters, parties, challan, bill, GRN, expense.
export const identityAPI = {
  categories: (params) => axios.get('/api/masters/item-categories', { params }),
  units: (params) => axios.get('/api/masters/units', { params }),
  party: (id) => axios.get(`/api/parties/${id}`),
  setPartyCategories: (id, ids) => axios.patch(`/api/parties/${id}/item-categories`, { item_category_ids: ids }),
  partyItems: (partyId, kind) => axios.get('/api/masters/smart/items', { params: { supplier_id: partyId, kind, limit: 200 } }),
};

export const useItemCategories = (includeInactive = false) => {
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const reload = useCallback(async () => {
    setLoading(true);
    try {
      const res = await identityAPI.categories({ include_inactive: includeInactive, with_counts: includeInactive });
      setCategories(res.data.categories || []);
    } catch { toast.error('Failed to load item categories'); }
    finally { setLoading(false); }
  }, [includeInactive]);
  useEffect(() => { reload(); }, [reload]);
  return { categories, loading, reload };
};

export const KindBadge = ({ kind, short = false }) => (
  <span data-testid={`kind-badge-${kind === 'service' ? 'service' : 'material'}`}
    className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2 py-0.5 text-[11px] font-semibold ${kind === 'service' ? 'bg-sky-100 text-sky-800' : 'bg-emerald-100 text-emerald-800'}`}>
    <span className={`h-1.5 w-1.5 rounded-full ${kind === 'service' ? 'bg-sky-500' : 'bg-emerald-500'}`} />
    {kind === 'service' ? (short ? 'Service' : 'Service · no stock') : (short ? 'Material' : 'Material · stock')}
  </span>
);

// Multi-select of item categories. An inactive category stays visible only while it is still attached.
export const CategoryChips = ({ categories, value = [], onChange, testId = 'category-chips' }) => {
  const shown = categories.filter(c => c.status !== 'inactive' || value.includes(c.id));
  if (!shown.length) {
    return <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800" data-testid={`${testId}-empty`}>Abhi koi item category nahi bani. Pehle Data Masters → Item Categories mein category banaiye.</p>;
  }
  return (
    <div className="flex flex-wrap gap-2" data-testid={testId}>
      {shown.map(c => {
        const on = value.includes(c.id);
        return (
          <button type="button" key={c.id} aria-pressed={on} data-testid={`${testId}-option-${c.id}`}
            onClick={() => onChange(on ? value.filter(v => v !== c.id) : [...value, c.id])}
            className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-sm font-medium transition-colors duration-150 ${on ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-slate-500'}`}>
            <span className={`h-2 w-2 rounded-full ${c.kind === 'service' ? 'bg-sky-400' : 'bg-emerald-400'}`} />
            {c.name}
            {c.status === 'inactive' && <span className="text-[10px] uppercase opacity-70">inactive</span>}
          </button>
        );
      })}
    </div>
  );
};

export const CategoryNames = ({ ids = [], categories, testId }) => {
  const byId = Object.fromEntries(categories.map(c => [c.id, c]));
  const rows = ids.map(id => byId[id]).filter(Boolean);
  if (!rows.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5" data-testid={testId}>
      {rows.map(c => (
        <span key={c.id} className="inline-flex items-center gap-1.5 rounded-full bg-white px-2 py-0.5 text-xs font-medium text-slate-700 ring-1 ring-slate-200">
          <span className={`h-1.5 w-1.5 rounded-full ${c.kind === 'service' ? 'bg-sky-500' : 'bg-emerald-500'}`} />{c.name}
        </span>
      ))}
    </div>
  );
};

const EMPTY = { key: '', reason: null, itemIds: null, categories: [], loading: false };

// What a party may be billed for: its categories and their items (kind = material | service | both).
export const usePartyIdentity = (partyId, kind) => {
  const [state, setState] = useState(EMPTY);
  const [version, setVersion] = useState(0);
  const key = partyId ? `${partyId}:${kind || ''}` : '';
  useEffect(() => {
    if (!partyId) { setState(EMPTY); return undefined; }
    let live = true;
    setState(s => ({ ...s, loading: true }));
    identityAPI.partyItems(partyId, kind).then(res => {
      if (!live) return;
      const items = res.data.items || [];
      setState({ key, reason: res.data.reason || (items.length ? null : 'no_items_in_categories'),
        itemIds: items.length < 200 ? new Set(items.map(i => i.id)) : null,
        categories: res.data.party_categories || [], loading: false });
    }).catch(() => live && setState({ ...EMPTY, key }));
    return () => { live = false; };
  }, [partyId, kind, version]); // eslint-disable-line react-hooks/exhaustive-deps
  // Until this party's answer arrives nothing of the previous party is shown.
  const current = state.key === key ? state : { ...EMPTY, loading: Boolean(key) };
  return { ...current, version, refresh: () => setVersion(v => v + 1) };
};

const REASONS = {
  party_has_no_categories: 'Is party par koi item category nahi lagi. Jab tak category nahi judti, is party ki entry mein kuch nahi dikhega.',
  party_has_no_material_categories: 'Is party par koi material category nahi lagi. Maal ki entry ke liye pehle material category jodiye.',
  party_has_no_service_categories: 'Is party par koi service category nahi lagi.',
  no_items_in_categories: 'Is party ki categories mein abhi koi item nahi bana. Items Master mein item banaiye, phir yahan dikhega.',
  choose_party: 'Pehle party chuniye, tabhi uske items dikhenge.',
};
export const reasonText = (reason) => REASONS[reason] || 'Is party ke liye koi item nahi mila.';

// A party without a category gets nothing on an entry form: the form shows this card instead of its fields.
export const blocksEntry = (reason) => Boolean(reason) && reason !== 'choose_party';

export const PartyIdentityNotice = ({ reason, canEdit, onAttach, onOpenItems, testId = 'party-identity-notice' }) => {
  if (!blocksEntry(reason)) return null;
  const noItems = reason === 'no_items_in_categories';
  return (
    <div role="alert" data-testid={testId} className="rounded-2xl border border-dashed border-amber-400 bg-amber-50 px-5 py-8 text-center">
      <span className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-amber-100 text-amber-700"><FolderPlus className="h-5 w-5" /></span>
      <p className="text-base font-semibold text-amber-950" data-testid={`${testId}-title`}>{noItems ? 'Pehle item banaiye' : 'Pehle category jodo'}</p>
      <p className="mx-auto mt-1 max-w-md text-sm text-amber-900">{reasonText(reason)}</p>
      {!noItems && canEdit && (
        <Button type="button" onClick={onAttach} data-testid={`${testId}-attach`} className="mt-4 rounded-full bg-amber-600 px-5 text-white hover:bg-amber-700">Category jodo</Button>
      )}
      {!noItems && !canEdit && <p className="mt-3 text-xs font-medium text-amber-800" data-testid={`${testId}-ask-admin`}>Party mein category jodne ki permission aapke paas nahi hai. Owner ya admin se kahiye.</p>}
      {noItems && onOpenItems && (
        <Button type="button" variant="outline" onClick={onOpenItems} data-testid={`${testId}-open-items`} className="mt-4 rounded-full border-amber-500 px-5 text-amber-900 hover:bg-amber-100">Items Master kholo</Button>
      )}
    </div>
  );
};

export const PartyCategoryDialog = ({ open, partyId, partyName, onClose, onSaved }) => {
  const [categories, setCategories] = useState([]);
  const [selected, setSelected] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open || !partyId) return;
    setLoading(true);
    Promise.all([identityAPI.categories({ include_inactive: true }), identityAPI.party(partyId)])
      .then(([cats, party]) => { setCategories(cats.data.categories || []); setSelected(party.data.party?.item_category_ids || []); })
      .catch(() => toast.error('Failed to load item categories'))
      .finally(() => setLoading(false));
  }, [open, partyId]);

  const saveCategories = async () => {
    setSaving(true);
    try {
      await identityAPI.setPartyCategories(partyId, selected);
      toast.success('Item categories saved');
      onSaved?.(selected);
      onClose();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setSaving(false); }
  };

  return (
    <ReportModal open={open} onClose={onClose} title="Item categories" subtitle={partyName} palette={PALETTE[0]} size="md" testId="party-category-dialog">
      <div className="space-y-4">
        <p className="text-sm text-slate-600">Yeh party jin categories ka maal ya kaam deti hai woh chuniye. Challan, bill aur expense mein sirf inhi categories ke items dikhenge.</p>
        {loading ? <div className="flex justify-center py-6"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div>
          : <CategoryChips categories={categories} value={selected} onChange={setSelected} testId="party-category-dialog-chips" />}
        <div className="flex justify-end gap-3 pt-2">
          <Button type="button" variant="outline" onClick={onClose} data-testid="party-category-dialog-cancel">Cancel</Button>
          <Button type="button" onClick={saveCategories} disabled={saving || loading} data-testid="party-category-dialog-save" className="bg-slate-900 text-white hover:bg-slate-800">
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Save'}
          </Button>
        </div>
      </div>
    </ReportModal>
  );
};
