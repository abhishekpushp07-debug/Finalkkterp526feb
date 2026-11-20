import React, { useState } from 'react';
import { Plus, Search, Trash2 } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { ScopedControl } from '../access/ScopedControl';
import { QuickAddUnitDialog } from './QuickAddMaster';

const LOCAL = { action: 'local' };

// The category form's unit list: ticking a unit here IS the unit-category mapping.
export const CategoryUnitPicker = ({ units, value, onChange, canAddUnit, onUnitAdded, testId = 'category-units' }) => {
  const [query, setQuery] = useState('');
  const [adding, setAdding] = useState(false);
  const q = query.trim().toLowerCase();
  const shown = units.filter(u => !q || u.name.toLowerCase().includes(q) || u.symbol.toLowerCase().includes(q));
  const toggle = id => onChange(value.includes(id) ? value.filter(v => v !== id) : [...value, id]);
  return (
    <div className="space-y-2" data-testid={testId}>
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-0 flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <ScopedControl as={Input} policy={LOCAL} value={query} onChange={e => setQuery(e.target.value)} placeholder="Unit dhoondho" className="pl-9" data-testid={`${testId}-search`} />
        </div>
        {canAddUnit && (
          <ScopedControl as={Button} policy={{ permission: 'masters.unit.create' }} type="button" variant="outline" size="sm" onClick={() => setAdding(true)} data-testid={`${testId}-add`}>
            <Plus className="mr-1 h-4 w-4" />Naya unit jodo
          </ScopedControl>
        )}
      </div>
      {units.length === 0 ? (
        <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800" data-testid={`${testId}-empty`}>Abhi koi unit nahi bana. Pehle unit banaiye: upar "Naya unit jodo" dabaiye.</p>
      ) : (
        <div className="max-h-52 divide-y divide-slate-100 overflow-y-auto rounded-xl border border-slate-200 bg-white" data-testid={`${testId}-list`}>
          {shown.map(u => (
            <label key={u.id} className="flex cursor-pointer items-center gap-3 px-3 py-2 transition-colors duration-150 hover:bg-slate-50">
              <ScopedControl as="input" policy={LOCAL} type="checkbox" className="h-4 w-4 shrink-0 accent-slate-900" checked={value.includes(u.id)} onChange={() => toggle(u.id)} data-testid={`${testId}-option-${u.id}`} />
              <span className="font-semibold text-slate-900">{u.symbol}</span>
              <span className="min-w-0 truncate text-sm text-slate-500">{u.name}</span>
              <span className="ml-auto text-xs capitalize text-slate-400">{u.unit_type}</span>
            </label>
          ))}
          {!shown.length && <p className="px-3 py-3 text-sm text-slate-500" data-testid={`${testId}-no-match`}>"{query}" naam ka unit nahi mila. "Naya unit jodo" se bana lijiye.</p>}
        </div>
      )}
      <p className="text-xs text-slate-500" data-testid={`${testId}-count`}>{value.length} unit par tick hai. Is category ke items inhi units mein likhe jayenge.</p>
      {adding && (
        <QuickAddUnitDialog askCategories={false} above initialName={query.trim()} testId="category-quick-unit" onClose={() => setAdding(false)}
          onCreated={unit => { onUnitAdded(unit); setQuery(''); }} />
      )}
    </div>
  );
};

// Owner only, and only while old Mappings (Rates) link rows are still stored for this company.
export const RetiredMappingsNotice = ({ total, onRemoved }) => {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  if (!total) return null;
  const shift = async () => {
    setBusy(true);
    try {
      const res = await axios.post('/api/masters/retired-mappings/shift');
      toast.success(`${res.data.new_links} naye unit tick lage${res.data.skipped_no_category ? `, ${res.data.skipped_no_category} jodi bina category ke item ki thi (chhodi gayi)` : ''}`);
      window.dispatchEvent(new Event('sitepe:masters-changed'));
    } catch (err) { toast.error(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Shift nahi ho paya'); }
    finally { setBusy(false); }
  };
  const remove = async () => {
    setBusy(true);
    try {
      const res = await axios.post('/api/masters/retired-mappings/remove', { confirm: text });
      toast.success(`${res.data.total} purane mapping link hata diye gaye`);
      onRemoved();
    } catch (err) { toast.error(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Hata nahi paye'); }
    finally { setBusy(false); }
  };
  return (
    <div className="rounded-2xl border border-slate-300 bg-white px-5 py-4" data-testid="retired-mappings-notice">
      <p className="text-sm font-semibold text-slate-900">Purani "Mappings (Rates)" screen band ho chuki hai</p>
      <p className="mt-1 text-sm text-slate-600">Is company mein us screen ke <b data-testid="retired-mappings-total">{total}</b> purane link bache hain. Ab inhe koi screen ya hisaab nahi padhta: unit sirf item category se aati hai. Aap chahein to inhe hamesha ke liye hata sakte hain.</p>
      {!open ? (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <ScopedControl as={Button} policy={{ permission: 'masters.item_unit_mapping.delete' }} type="button" size="sm" disabled={busy} onClick={shift}
            className="bg-slate-900 text-white hover:bg-slate-800" data-testid="retired-mappings-shift">Purani jodiyan category ke units mein shift karo</ScopedControl>
          <ScopedControl as={Button} policy={LOCAL} type="button" variant="outline" size="sm" onClick={() => setOpen(true)} data-testid="retired-mappings-open">
            <Trash2 className="mr-1 h-4 w-4" />Purane link hatao
          </ScopedControl>
        </div>
      ) : (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <ScopedControl as={Input} policy={LOCAL} value={text} onChange={e => setText(e.target.value)} placeholder="Pakka karne ke liye HATAO likhiye" className="w-64" data-testid="retired-mappings-confirm" />
          <ScopedControl as={Button} policy={{ permission: 'masters.item_unit_mapping.delete' }} type="button" size="sm" disabled={busy || text.trim().toUpperCase() !== 'HATAO'} onClick={remove}
            className="bg-red-600 text-white hover:bg-red-700" data-testid="retired-mappings-remove">Hamesha ke liye hatao</ScopedControl>
          <ScopedControl as={Button} policy={LOCAL} type="button" variant="ghost" size="sm" onClick={() => { setOpen(false); setText(''); }} data-testid="retired-mappings-cancel">Wapas</ScopedControl>
        </div>
      )}
    </div>
  );
};
