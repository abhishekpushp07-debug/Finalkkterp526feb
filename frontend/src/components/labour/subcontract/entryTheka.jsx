// Subcontract S4: the entry form's "Kaam" choice. A contractor with a theka on the site picks the work (theka rates fill in)
// or "Theke ke bahar" (priced as before). The server prices theka lines again on save; this only shows the same numbers.
import React, { useEffect, useState } from 'react';
import { formatDate } from '../../../services/api';
import { fieldClass } from '../lrKit';
import { scApi } from './scKit';

export const OUTSIDE = 'outside';

export const rateOn = (line, day) => {
  const rows = (line?.versions || []).filter(v => v.from_date <= day);
  return rows.length ? rows[rows.length - 1].rate : null;
};

// The theka line an entry line takes its rate from (active, or the one the entry already used).
export const thekaLine = (theka, kind, row, kept = []) => (theka?.lines || []).find(l => (l.status === 'active' || kept.includes(l.id))
  && l.kind === kind && l.item_id === row.item_id && (kind === 'attendance' || l.unit === row.unit));

export const useEntryThekas = (open, siteId, partyId, keptId) => {
  const [thekas, setThekas] = useState([]);
  useEffect(() => {
    if (!open || !siteId || !partyId) { setThekas([]); return undefined; }
    let live = true;
    scApi.site(siteId).then(d => live && setThekas((d.thekas || []).filter(t => t.party_id === partyId && (t.status === 'active' || t.id === keptId))))
      .catch(() => live && setThekas([]));
    return () => { live = false; };
  }, [open, siteId, partyId, keptId]);
  return thekas;
};

// The lines a fresh theka entry starts with: one per active rate line (ginti / matra left empty).
export const startLines = (theka, services) => {
  const known = new Set(services.map(s => s.item_id));
  const active = (theka.lines || []).filter(l => l.status === 'active' && known.has(l.item_id));
  return {
    attendance: active.filter(l => l.kind === 'attendance').map(l => ({ item_id: l.item_id, day_type: 'full', count: '', rate: 0 })),
    work: active.filter(l => l.kind === 'work').map(l => ({ item_id: l.item_id, unit: l.unit, quantity: '', rate: 0 })),
  };
};

export const ThekaPick = ({ thekas, value, onChange, theka, day }) => (
  <div className="space-y-2" data-testid="lr-theka-field">
    <label className="block text-xs font-bold text-slate-600">Work (is site par is subcontractor ke subcontracts)
      <select className={fieldClass} value={value} onChange={e => onChange(e.target.value)} data-testid="lr-theka-work">
        <option value="">Work chuniye</option>
        {thekas.map(t => <option key={t.id} value={t.work_id}>{t.work_name}{t.status !== 'active' ? ' (subcontract band)' : ''}</option>)}
        <option value={OUTSIDE}>Subcontract ke bahar (rate list ka rate)</option>
      </select>
    </label>
    {theka && <p className="rounded-lg bg-sky-50 px-3 py-2 text-sm text-sky-900" data-testid="lr-theka-note">
      Subcontract "{theka.work_name}": rate subcontract se aate hain ({formatDate(day)} ke). Haazri aur kaam dono ki rakam judti hai. Jis line ka subcontract me rate nahi, woh sirf record (₹0).
      {theka.start_date && day < theka.start_date && <span className="mt-1 block font-semibold text-amber-800" data-testid="lr-theka-early">Chetavni: entry subcontract ki shuruaat ({formatDate(theka.start_date)}) se pehle ki hai.</span>}
    </p>}
  </div>
);
