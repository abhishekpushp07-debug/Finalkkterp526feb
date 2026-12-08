import React, { useEffect, useState } from 'react';
import { Loader2, Package, Plus, Ruler, Users } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { partyTypeAPI } from '../../services/api';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '../ui/dialog';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { ScopedControl } from '../access/ScopedControl';
import { CategoryChips, MASTERS_CHANGED, identityAPI, useItemCategories, partyKind } from './ItemIdentity';
import { cleanPan, panError } from '../parties/panRule';

// "Naya jodo" from any picker: the record goes into the one master list and comes back already chosen.
const announce = (kind, record) => window.dispatchEvent(new CustomEvent(MASTERS_CHANGED, { detail: { kind, record } }));
const errorText = (err, fallback) => (typeof err.response?.data?.detail === 'string' ? err.response.data.detail : fallback);
const LOCAL = { action: 'local' };

export const AddNewOption = ({ label, query, permission, onClick, testId }) => (
  <ScopedControl as="button" type="button" policy={{ permission }} data-testid={testId}
    onMouseDown={e => e.preventDefault()} onClick={onClick}
    className="group flex w-full items-center gap-2.5 border-t border-sky-100 bg-sky-50/70 px-3 py-2.5 text-left text-sm font-semibold text-sky-800 transition-colors duration-150 hover:bg-sky-100">
    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-sky-600 text-white transition-transform duration-150 group-hover:scale-110"><Plus className="h-3.5 w-3.5" /></span>
    <span className="min-w-0 truncate">{label}{query ? <span className="font-medium text-slate-700"> · “{query}”</span> : null}</span>
  </ScopedControl>
);

// `above`: opened from inside a ReportModal (z 10001); stays under select lists (z 10050).
const Shell = ({ title, hint, icon: Icon, testId, saving, permission, above, onClose, onSave, children }) => (
  <Dialog open onOpenChange={v => !v && onClose()}>
    <DialogContent className="sm:max-w-md" data-testid={testId} onCloseAutoFocus={e => e.preventDefault()}
      {...(above ? { overlayStyle: { zIndex: 10020 }, style: { zIndex: 10021 } } : {})}>
      <DialogHeader className="text-left">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-sky-100 text-sky-700"><Icon className="h-5 w-5" /></span>
          <div className="min-w-0"><DialogTitle>{title}</DialogTitle><DialogDescription className="mt-0.5">{hint}</DialogDescription></div>
        </div>
      </DialogHeader>
      <ScopedControl as="form" policy={{ permission }} className="space-y-4" data-testid={`${testId}-form`}
        onSubmit={e => { e.preventDefault(); e.stopPropagation(); onSave(); }}>
        {children}
        <div className="flex justify-end gap-2 pt-1">
          <ScopedControl as={Button} policy={LOCAL} type="button" variant="outline" onClick={onClose} data-testid={`${testId}-cancel`}>Cancel</ScopedControl>
          <ScopedControl as={Button} policy={{ permission }} type="submit" disabled={saving} data-testid={`${testId}-save`} className="min-w-28 bg-sky-700 text-white hover:bg-sky-800">
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Jodo aur chuno'}
          </ScopedControl>
        </div>
      </ScopedControl>
    </DialogContent>
  </Dialog>
);

const Field = ({ label, children }) => <div className="space-y-1.5"><Label>{label}</Label>{children}</div>;
const TextField = ({ label, testId, value, onChange, ...rest }) => (
  <Field label={label}><ScopedControl as={Input} policy={LOCAL} {...rest} data-testid={testId} value={value} onChange={e => onChange(e.target.value)} /></Field>
);

// One category for a new item; when only one fits it is already chosen.
const CategoryPick = ({ choices, value, onChange, testId }) => {
  if (!choices.length) return <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800" data-testid={`${testId}-none`}>Koi item category nahi mili. Pehle Data Masters mein category banaiye.</p>;
  return (
    <div className="flex flex-wrap gap-2" data-testid={testId}>
      {choices.map(c => (
        <ScopedControl as="button" policy={LOCAL} type="button" key={c.id} aria-pressed={value === c.id} data-testid={`${testId}-option-${c.id}`} onClick={() => onChange(c.id)}
          className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-sm font-medium transition-colors duration-150 ${value === c.id ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-slate-500'}`}>
          <span className={`h-2 w-2 rounded-full ${c.kind === 'service' ? 'bg-sky-400' : 'bg-emerald-400'}`} />{c.name}
        </ScopedControl>
      ))}
    </div>
  );
};

export const QuickAddItemDialog = ({ initialName = '', kind, categories, onlyCategoryId, onClose, onCreated, testId = 'quick-add-item' }) => {
  const [form, setForm] = useState({ name: initialName, category_id: '', code: '', hsn_code: '' });
  const [loaded, setLoaded] = useState(null);
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    if (categories) return;
    identityAPI.categories().then(r => setLoaded(r.data.categories || [])).catch(() => setLoaded([]));
  }, [categories]);
  const choices = (categories || loaded || []).filter(c => (!kind || (c.kind || 'material') === kind) && (!onlyCategoryId || c.id === onlyCategoryId));
  const only = choices.length === 1 ? choices[0].id : '';
  useEffect(() => { if (only) setForm(f => (f.category_id ? f : { ...f, category_id: only })); }, [only]);
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  const save = async () => {
    if (!form.name.trim()) { toast.error('Item ka naam likhiye'); return; }
    if (!form.category_id) { toast.error('Item ki category chuniye'); return; }
    setSaving(true);
    try {
      const res = await axios.post('/api/items', { name: form.name.trim(), category_id: form.category_id, code: form.code.trim() || null, hsn_code: form.hsn_code.trim() || null });
      announce('item', res.data.item);
      await onCreated(res.data.item);
      toast.success(`"${res.data.item.name}" Items Master mein jud gaya`);
      onClose();
    } catch (err) { toast.error(errorText(err, 'Item nahi jud paya')); }
    finally { setSaving(false); }
  };
  return (
    <Shell title="Naya item jodo" hint="Items Master mein judega aur har form mein dikhega" icon={Package} testId={testId} saving={saving} permission="masters.item.create" onClose={onClose} onSave={save}>
      <TextField label="Item ka naam *" testId={`${testId}-name`} value={form.name} onChange={v => set('name', v)} placeholder="Jaise: Cement OPC 53" autoFocus maxLength={200} />
      <Field label="Category *">{loaded === null && !categories ? <Loader2 className="h-4 w-4 animate-spin text-slate-400" /> : <CategoryPick choices={choices} value={form.category_id} onChange={v => set('category_id', v)} testId={`${testId}-category`} />}</Field>
      <div className="grid grid-cols-2 gap-3">
        <TextField label="Code" testId={`${testId}-code`} value={form.code} onChange={v => set('code', v)} placeholder="Optional" maxLength={50} />
        <TextField label="HSN" testId={`${testId}-hsn`} value={form.hsn_code} onChange={v => set('hsn_code', v)} placeholder="Optional" maxLength={20} />
      </div>
    </Shell>
  );
};

const typeLabel = code => (code || '').replace(/_/g, ' ');

export const QuickAddPartyDialog = ({ initialName = '', partyType, lockType = false, needCategories = false, initialCategoryIds = [], onClose, onCreated, testId = 'quick-add-party' }) => {
  const [form, setForm] = useState({ name: initialName, party_type: partyType || 'supplier', phone: '', pan: '', item_category_ids: initialCategoryIds });
  const [types, setTypes] = useState([]);
  const [saving, setSaving] = useState(false);
  const { categories, loading: catsLoading } = useItemCategories();
  useEffect(() => { if (!lockType) partyTypeAPI.list().then(r => setTypes((r.data?.party_types || []).filter(t => t.code !== 'tax_office'))).catch(() => setTypes([])); }, [lockType]);
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  const save = async () => {
    if (!form.name.trim()) { toast.error('Party ka naam likhiye'); return; }
    if (needCategories && !form.item_category_ids.length) { toast.error('Kam se kam ek item category chuniye: tabhi is party ke items dikhenge'); return; }
    if (panError(form.pan)) { toast.error(panError(form.pan)); return; }
    setSaving(true);
    try {
      const res = await axios.post('/api/parties', { name: form.name.trim(), party_type: form.party_type, phone: form.phone.trim() || null, pan: form.pan || null,
        item_category_ids: form.item_category_ids, opening_balance: 0, opening_balance_type: 'cr' });
      announce('party', res.data.party);
      await onCreated(res.data.party);
      toast.success(`"${res.data.party.name}" Parties Master mein jud gaya`);
      onClose();
    } catch (err) { toast.error(errorText(err, 'Party nahi jud payi')); }
    finally { setSaving(false); }
  };
  return (
    <Shell title={`Naya ${typeLabel(form.party_type) || 'party'} jodo`} hint="Parties Master mein judega aur har form mein dikhega" icon={Users} testId={testId} saving={saving} permission="masters.party.create" onClose={onClose} onSave={save}>
      <TextField label="Naam *" testId={`${testId}-name`} value={form.name} onChange={v => set('name', v)} placeholder="Jaise: Sharma Traders" autoFocus maxLength={200} />
      <div className="grid grid-cols-2 gap-3">
        <Field label="Party type">
          {lockType ? <p className="flex h-9 items-center rounded-md border bg-slate-50 px-3 text-sm font-medium capitalize text-slate-700" data-testid={`${testId}-type-locked`}>{typeLabel(form.party_type)}</p> : (
            <ScopedControl as={Select} policy={LOCAL} value={form.party_type} onValueChange={v => set('party_type', v)}>
              <SelectTrigger data-testid={`${testId}-type`}><SelectValue /></SelectTrigger>
              <SelectContent>{(types.length ? types : [{ code: form.party_type, label: typeLabel(form.party_type) }]).map(t => <SelectItem key={t.code} value={t.code} className="capitalize">{t.label || typeLabel(t.code)}</SelectItem>)}</SelectContent>
            </ScopedControl>
          )}
        </Field>
        <TextField label="Phone" testId={`${testId}-phone`} value={form.phone} onChange={v => set('phone', v.replace(/[^\d+]/g, ''))} placeholder="Optional" inputMode="tel" maxLength={15} />
      </div>
      <TextField label="PAN" testId={`${testId}-pan`} value={form.pan} onChange={v => set('pan', cleanPan(v))} placeholder="Optional · ABCDE1234F" autoCapitalize="characters" maxLength={12} />
      <Field label={`${partyKind(form.party_type) === 'service' ? 'Service' : 'Item'} categories${needCategories ? ' *' : ''}`}>
        {catsLoading ? <Loader2 className="h-4 w-4 animate-spin text-slate-400" data-testid={`${testId}-categories-loading`} />
          : <ScopedControl as={CategoryChips} policy={LOCAL} categories={categories} kind={partyKind(form.party_type)} value={form.item_category_ids} onChange={v => set('item_category_ids', v)} testId={`${testId}-categories`} />}
        <p className="text-xs text-slate-500">Is party ki entry mein sirf in categories ke items aayenge.</p>
      </Field>
    </Shell>
  );
};

const UNIT_TYPES = [['count', 'Ginti (nos, pcs)'], ['weight', 'Wajan (kg, ton)'], ['volume', 'Volume (ltr, cum)'], ['length', 'Lambai (m, ft)'], ['area', 'Area (sqft, sqm)'], ['time', 'Samay (hr, day)'], ['pack', 'Pack (bag, box)'], ['lumpsum', 'Lumpsum (job)'], ['other', 'Other']];

// askCategories=false: opened from the category form, which ticks the new unit itself.
export const QuickAddUnitDialog = ({ initialName = '', categoryId, askCategories = true, above = false, onClose, onCreated, testId = 'quick-add-unit' }) => {
  const [form, setForm] = useState({ name: initialName, symbol: initialName.replace(/\s+/g, '').slice(0, 12), unit_type: 'count', item_category_ids: categoryId ? [categoryId] : [] });
  const [saving, setSaving] = useState(false);
  const { categories, loading: catsLoading } = useItemCategories();
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  const save = async () => {
    if (!form.name.trim() || !form.symbol.trim()) { toast.error('Unit ka naam aur symbol dono likhiye'); return; }
    if (askCategories && !form.item_category_ids.length) { toast.error('Yeh unit kis category ka hai: kam se kam ek chuniye'); return; }
    setSaving(true);
    try {
      const res = await axios.post('/api/masters/units', { name: form.name.trim(), symbol: form.symbol.trim(), unit_type: form.unit_type, conversion_factor: 1, item_category_ids: form.item_category_ids });
      announce('unit', res.data.unit);
      await onCreated(res.data.unit);
      toast.success(`Unit "${res.data.unit.symbol}" jud gaya`);
      onClose();
    } catch (err) { toast.error(errorText(err, 'Unit nahi jud paya')); }
    finally { setSaving(false); }
  };
  return (
    <Shell title="Naya unit jodo" hint={askCategories ? 'Units master mein judega; chuni hui categories ke items ke saath dikhega' : 'Units master mein judega aur is category par tick ho jayega'} icon={Ruler} testId={testId} saving={saving} permission="masters.unit.create" above={above} onClose={onClose} onSave={save}>
      <div className="grid grid-cols-2 gap-3">
        <TextField label="Naam *" testId={`${testId}-name`} value={form.name} onChange={v => set('name', v)} placeholder="Jaise: Bag" autoFocus maxLength={60} />
        <TextField label="Symbol *" testId={`${testId}-symbol`} value={form.symbol} onChange={v => set('symbol', v)} placeholder="Jaise: BAG" maxLength={12} />
      </div>
      <Field label="Unit type">
        <ScopedControl as={Select} policy={LOCAL} value={form.unit_type} onValueChange={v => set('unit_type', v)}>
          <SelectTrigger data-testid={`${testId}-type`}><SelectValue /></SelectTrigger>
          <SelectContent>{UNIT_TYPES.map(([code, label]) => <SelectItem key={code} value={code}>{label}</SelectItem>)}</SelectContent>
        </ScopedControl>
      </Field>
      {askCategories && <Field label="Item categories *">
        {catsLoading ? <Loader2 className="h-4 w-4 animate-spin text-slate-400" data-testid={`${testId}-categories-loading`} />
          : <ScopedControl as={CategoryChips} policy={LOCAL} categories={categories} value={form.item_category_ids} onChange={v => set('item_category_ids', v)} testId={`${testId}-categories`} />}
      </Field>}
    </Shell>
  );
};
