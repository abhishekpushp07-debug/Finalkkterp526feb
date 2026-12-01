import React, { useEffect, useMemo, useState } from 'react';
import axios from '../../services/managedAxios';
import { Label } from '../ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { ScopedControl } from '../access/ScopedControl';
import { MASTERS_CHANGED, identityAPI } from './ItemIdentity';

// Order-free entry: party first or item/category first. Whatever is chosen narrows the rest.
const ALL = '__all__';

const useAllCategories = (kind) => {
  const [rows, setRows] = useState([]);
  useEffect(() => {
    let live = true;
    identityAPI.categories().then(r => live && setRows(r.data.categories || [])).catch(() => live && setRows([]));
    return () => { live = false; };
  }, []);
  return useMemo(() => rows.filter(c => c.status !== 'inactive' && (!kind || (c.kind || 'material') === kind)), [rows, kind]);
};

// Category picker choices (the party's own once a party is chosen) and the categories the party list must carry.
export const useEntryCategories = ({ partyId, identity, kind, chosenId, chosenName, lines = [] }) => {
  const all = useAllCategories(kind);
  const options = partyId ? identity.categories.filter(c => !kind || (c.kind || 'material') === kind) : all;
  const filterCategories = useMemo(() => {
    const byId = new Map();
    const pick = c => (chosenId ? c.id === chosenId : Boolean(chosenName) && c.name === chosenName);
    const chosen = all.find(pick) || identity.categories.find(pick);
    if (chosen) byId.set(chosen.id, { id: chosen.id, name: chosen.name });
    lines.forEach(l => { if (l.category_id && !byId.has(l.category_id)) byId.set(l.category_id, { id: l.category_id, name: l.category_name || 'Category' }); });
    return [...byId.values()];
  }, [all, identity.categories, chosenId, chosenName, lines]);
  return { options, filterCategories };
};

export const EntryCategoryPicker = ({ value, onChange, options, testId, className = '' }) => (
  <div className={`space-y-2 ${className}`}>
    <Label>Item Category</Label>
    <ScopedControl as={Select} policy={{ action: 'local' }} value={value || ALL} onValueChange={v => onChange(v === ALL ? '' : v)}>
      <SelectTrigger data-testid={testId}><SelectValue /></SelectTrigger>
      <SelectContent>
        <SelectItem value={ALL} data-testid={`${testId}-all`}>Sab categories</SelectItem>
        {options.map(c => <SelectItem key={c.id} value={c.id} data-testid={`${testId}-option-${c.id}`}>{c.name}</SelectItem>)}
      </SelectContent>
    </ScopedControl>
    <p className="text-xs text-slate-500">Party ya category, jo pehle chuno: dusri list usi hisaab se chhoti ho jaayegi</p>
  </div>
);

// The rate each item last carried with this party (bill, challan or GRN). Shown under Rate, never typed in for the operator.
export const useLastRates = (partyId, lines = []) => {
  const key = [...new Set(lines.map(l => l.item_id).filter(Boolean))].sort().join(',');
  const [rates, setRates] = useState({});
  const [tick, setTick] = useState(0);
  useEffect(() => {
    const bump = () => setTick(t => t + 1);
    window.addEventListener(MASTERS_CHANGED, bump);
    return () => window.removeEventListener(MASTERS_CHANGED, bump);
  }, []);
  useEffect(() => {
    if (!partyId || !key) { setRates({}); return undefined; }
    let live = true;
    axios.get('/api/masters/smart/last-rates', { params: { party_id: partyId, item_ids: key } })
      .then(r => live && setRates(r.data.rates || {})).catch(() => live && setRates({}));
    return () => { live = false; };
  }, [partyId, key, tick]);
  return rates;
};

const money = n => Number(n).toLocaleString('en-IN', { maximumFractionDigits: 6 });
const day = d => { const t = d ? new Date(`${String(d).slice(0, 10)}T00:00:00`) : null; return t && !Number.isNaN(t.getTime()) ? t.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : ''; };

export const LastRateHint = ({ last, testId }) => (last ? (
  <p className="mt-1 text-[11px] font-medium leading-tight text-slate-600" data-testid={testId}>
    <span className="whitespace-nowrap">Pichhla rate ₹{money(last.rate)}{last.unit ? `/${last.unit}` : ''}</span>{' '}
    <span className="whitespace-nowrap text-slate-500">{[day(last.date), last.source].filter(Boolean).join(' · ')}</span>
  </p>
) : null);
