import React, { useCallback, useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { AlertTriangle, FolderPlus } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { Button } from '../ui/button';

// One item-category database for every screen: masters, parties, challan, bill, GRN, expense.
export const identityAPI = {
  categories: (params) => axios.get('/api/masters/item-categories', { params }),
  units: (params) => axios.get('/api/masters/units', { params }),
  party: (id) => axios.get(`/api/parties/${id}`),
  partyItems: (partyId, kind) => axios.get('/api/masters/smart/items', { params: { supplier_id: partyId, kind, limit: 200, all_ids: true } }),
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
// kind (owner rule 2026-11-26): supplier → material only, every other party → service only; an attached one always stays visible.
export const partyKind = (partyType) => (partyType === 'supplier' ? 'material' : 'service');

export const CategoryChips = ({ categories, value = [], onChange, kind, testId = 'category-chips' }) => {
  const shown = categories.filter(c => value.includes(c.id) || (c.status !== 'inactive' && (!kind || (c.kind || 'material') === kind)));
  if (!shown.length) {
    if (kind) return <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800" data-testid={`${testId}-empty`}>Abhi koi {kind === 'service' ? 'service' : 'material'} category nahi bani. Pehle <Link to={`/settings/masters?tab=${kind === 'service' ? 'services' : 'item-categories'}`} className="font-semibold underline" data-testid={`${testId}-go-categories`}>Data Masters → {kind === 'service' ? 'Services' : 'Item Categories'}</Link> mein category banaiye.</p>;
    return <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800" data-testid={`${testId}-empty`}>Abhi koi item category nahi bani. Pehle <Link to="/settings/masters?tab=item-categories" className="font-semibold underline" data-testid={`${testId}-go-categories`}>Data Masters → Item Categories</Link> mein category banaiye.</p>;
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

// Fired after an item, party or unit is added from a picker ("Naya jodo"); open forms re-read what they depend on.
export const MASTERS_CHANGED = 'sitepe:masters-changed';

// What a party may be billed for: its categories and their items (kind = material | service | both).
export const usePartyIdentity = (partyId, kind) => {
  const [state, setState] = useState(EMPTY);
  const [version, setVersion] = useState(0);
  const key = partyId ? `${partyId}:${kind || ''}` : '';
  useEffect(() => {
    const bump = () => setVersion(v => v + 1);
    window.addEventListener(MASTERS_CHANGED, bump);
    return () => window.removeEventListener(MASTERS_CHANGED, bump);
  }, []);
  useEffect(() => {
    if (!partyId) { setState(EMPTY); return undefined; }
    let live = true;
    // Re-reading the same party keeps its lines on screen; only a new party waits for its answer.
    setState(s => ({ ...s, loading: s.key !== key }));
    identityAPI.partyItems(partyId, kind).then(res => {
      if (!live) return;
      const items = res.data.items || [];
      setState({ key, reason: res.data.reason || (items.length ? null : 'no_items_in_categories'),
        itemIds: res.data.allowed_item_ids ? new Set(res.data.allowed_item_ids) : (items.length < 200 ? new Set(items.map(i => i.id)) : null),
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

// A saved entry may carry items its party does not deal in: it cannot be saved again until those lines are fixed.
export const outsideLines = (lines, itemIds) => (itemIds ? lines.flatMap((line, i) => (line.item_id && !itemIds.has(line.item_id) ? [i] : [])) : []);
export const OUTSIDE_LINE_TEXT = 'Yeh item is party ki category mein nahi hai. Doosra item chuniye ya yeh line hataiye.';

export const OutsideLinesAlert = ({ count, canEdit, onAttach, testId = 'outside-lines-alert' }) => {
  if (!count) return null;
  return (
    <div role="alert" data-testid={testId} className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-red-300 bg-red-50 px-5 py-4">
      <div className="flex min-w-0 items-start gap-3">
        <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-red-100 text-red-700"><AlertTriangle className="h-5 w-5" /></span>
        <div className="min-w-0">
          <p className="text-base font-semibold text-red-950" data-testid={`${testId}-title`}>{count} line is party ki category se bahar {count === 1 ? 'hai' : 'hain'}: save band hai</p>
          <p className="mt-0.5 text-sm text-red-900">Laal line ka item badliye ya line hataiye, ya party mein sahi category jodiye. Tab tak yeh entry save nahi hogi.</p>
        </div>
      </div>
      {canEdit && <Button type="button" onClick={onAttach} data-testid={`${testId}-attach`} className="rounded-full bg-red-600 px-5 text-white hover:bg-red-700">Category jodo</Button>}
    </div>
  );
};

// "Category jodo" opens the party in Parties Master. What was typed on the entry form waits in this tab and comes back with the user.
const RETURN_KEY = 'sitepe.category-jodo';
const RETURN_TTL = 30 * 60 * 1000;
const readReturn = () => {
  try {
    const saved = JSON.parse(sessionStorage.getItem(RETURN_KEY) || 'null');
    return saved && Date.now() - saved.at < RETURN_TTL ? saved : null;
  } catch { return null; }
};
export const pendingEntryReturn = (partyId) => { const saved = readReturn(); return saved?.partyId === partyId ? saved : null; };
// The form starts from its waiting draft (read in the useState initialiser, so every field mounts with its value).
export const entryDraft = (formKey) => { const saved = readReturn(); return saved?.formKey === formKey ? saved.draft : null; };

export const useCategoryJodo = ({ formKey, label, partyId, draft, photos = 0 }) => {
  const navigate = useNavigate();
  const location = useLocation();
  useEffect(() => {
    const saved = readReturn();
    if (saved?.formKey !== formKey) return;
    sessionStorage.removeItem(RETURN_KEY);
    if (saved.photos) toast.warning(`${saved.photos} photo dobara lagaiye: Party Master jaane par woh hat gayi thi`);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return () => {
    sessionStorage.setItem(RETURN_KEY, JSON.stringify({ formKey, label, partyId, draft, photos, back: location.pathname + location.search, at: Date.now() }));
    navigate(`/settings/parties?edit=${partyId}`);
  };
};
