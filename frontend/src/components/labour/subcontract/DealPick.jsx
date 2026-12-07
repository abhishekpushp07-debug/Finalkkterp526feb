import React, { useEffect, useState } from 'react';
import axios from '../../../services/managedAxios';

const label = d => `${d.name}${d.kind === 'auto' ? ' · apne aap bana' : ''}`;
// Chalu deals first; Band ones (old dues) in their own group.
export const DealOptions = ({ deals }) => {
  const open = deals.filter(d => d.status === 'active');
  const shut = deals.filter(d => d.status !== 'active');
  return <>
    {open.length > 0 && <optgroup label="Chalu deal">{open.map(d => <option key={d.id} value={d.id}>{label(d)}</option>)}</optgroup>}
    {shut.length > 0 && <optgroup label="Band deal (purana hisaab)">{shut.map(d => <option key={d.id} value={d.id}>{label(d)}</option>)}</optgroup>}
  </>;
};

// C5: which deal of this contractor at this site the money counts in (ledger only, never a bill). Hidden when he has no deal there.
export const DealPick = ({ siteId, partyId, value, onChange, testId = 'deal-pick', className = '' }) => {
  const [deals, setDeals] = useState([]);
  useEffect(() => {
    let live = true;
    if (!siteId || !partyId) { setDeals([]); return undefined; }
    axios.get('/api/labour-register/subcontracts/deals', { params: { site_id: siteId, party_id: partyId } })
      .then(r => live && setDeals(r.data.deals || [])).catch(() => live && setDeals([]));
    return () => { live = false; };
  }, [siteId, partyId]);
  useEffect(() => { if (value && deals.length && !deals.some(d => d.id === value)) onChange(''); }, [deals, value, onChange]);
  if (!deals.length) return null;
  return (
    <label className={`block text-sm ${className}`} data-testid={testId}>
      <span className="mb-1 block text-xs font-semibold text-slate-600">Deal (kis deal ke hisaab me)</span>
      <select className="h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm outline-none transition-colors focus:border-amber-500" value={value || ''}
        onChange={e => onChange(e.target.value)} data-testid={`${testId}-select`}>
        <option value="">Common (koi deal nahi)</option>
        <DealOptions deals={deals} />
      </select>
      <span className="mt-1 block text-[11px] text-slate-500">Paisa us deal ke ledger me jama hoga; kisi bill se nahi judta. Bill se zyada ho to advance.</span>
    </label>
  );
};
