// Subcontract S4 / C2: the entry form's "Deal · Stage" choice. A contractor with deals on the site picks a stage (its rates fill in)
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
    scApi.site(siteId).then(d => {
      if (!live) return;
      const deals = Object.fromEntries((d.deals || []).map(x => [x.id, x]));     // C2: a closed deal keeps only its own old entries
      setThekas((d.thekas || []).filter(t => t.party_id === partyId && ((t.status === 'active' && deals[t.deal_id]?.status !== 'closed') || t.id === keptId))
        .map(t => ({ ...t, deal_name: deals[t.deal_id]?.name })));
    })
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
    <label className="block text-xs font-bold text-slate-600">Deal · Stage (is site par is subcontractor ke deals)
      <select className={fieldClass} value={value} onChange={e => onChange(e.target.value)} data-testid="lr-theka-work">
        <option value="">Deal ka stage chuniye</option>
        {thekas.map(t => <option key={t.id} value={t.id}>{t.deal_name ? `${t.deal_name} · ` : ''}{t.work_name}{t.status !== 'active' ? ' (stage band)' : ''}</option>)}
        <option value={OUTSIDE}>Subcontract ke bahar (rate list ka rate)</option>
      </select>
    </label>
    {theka && <p className="rounded-lg bg-sky-50 px-3 py-2 text-sm text-sky-900" data-testid="lr-theka-note">
      {theka.deal_name ? `Deal "${theka.deal_name}" · ` : ''}Stage "{theka.work_name}": rate deal ke stage se aate hain ({formatDate(day)} ke). Haazri aur kaam dono ki rakam judti hai. Jis line ka subcontract me rate nahi, woh sirf record (₹0).
      {theka.start_date && day < theka.start_date && <span className="mt-1 block font-semibold text-amber-800" data-testid="lr-theka-early">Chetavni: entry subcontract ki shuruaat ({formatDate(theka.start_date)}) se pehle ki hai.</span>}
    </p>}
  </div>
);
