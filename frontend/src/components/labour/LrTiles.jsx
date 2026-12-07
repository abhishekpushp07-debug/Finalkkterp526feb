import React, { useEffect, useState } from 'react';
import { formatCurrency } from '../../services/api';
import axios from '../../services/managedAxios';

const TONES = { amber: 'border-amber-300 bg-amber-50 text-amber-800', red: 'border-red-200 bg-red-50 text-red-700', green: 'border-emerald-200 bg-emerald-50 text-emerald-700', slate: 'border-slate-200 bg-white text-slate-900' };

const Tile = ({ label, value, sub, tone, active, onClick, testId }) => (
  <button type="button" onClick={onClick} aria-pressed={active} data-testid={testId}
    className={`rounded-2xl border px-5 py-4 text-left transition-[box-shadow,transform] duration-150 hover:-translate-y-0.5 hover:shadow-md ${TONES[tone]} ${active ? 'ring-2 ring-slate-900 ring-offset-2' : ''}`}>
    <p className="text-xs font-bold uppercase tracking-wider text-slate-500">{label}</p>
    <p className="mt-1 text-2xl font-black tabular-nums" data-testid={`${testId}-value`}>{value}</p>
    <p className="mt-1 text-xs text-slate-500">{sub}</p>
  </button>
);

export const useDealNames = (siteId, partyId) => {
  const [deals, setDeals] = useState([]);
  useEffect(() => {
    let live = true;
    if (!siteId || !partyId) { setDeals([]); return undefined; }
    axios.get('/api/labour-register/subcontracts/deals', { params: { site_id: siteId, party_id: partyId } }).then(r => live && setDeals(r.data.deals || [])).catch(() => live && setDeals([]));
    return () => { live = false; };
  }, [siteId, partyId]);
  return deals;
};

// C6: each total opens its own list below (same filters); "Entries" = everything again.
export const LrTiles = ({ totals, from, to, billed, onPick }) => {
  const pick = value => { onPick(value); setTimeout(() => document.getElementById('lr-list')?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 50); };
  const off = [totals.cancelled && `${totals.cancelled} cancel`, totals.rejected && `${totals.rejected} Rejected`].filter(Boolean).join(' · ');
  return (
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4" data-testid="lr-tiles">
      <Tile label="Kul kaam ki rakam" value={formatCurrency(totals.amount || 0)} tone="amber" sub={`${from} se ${to} · list dekhiye`} active={billed === ''} onClick={() => pick('')} testId="lr-total" />
      <Tile label="Bill baaki" value={formatCurrency(totals.unbilled || 0)} tone="red" sub="Inka bill banana hai" active={billed === 'false'} onClick={() => pick('false')} testId="lr-total-unbilled" />
      <Tile label="Bill bana" value={formatCurrency(totals.billed || 0)} tone="green" sub="Bill me band entries" active={billed === 'true'} onClick={() => pick('true')} testId="lr-total-billed" />
      <Tile label="Entries" value={totals.entries ?? '—'} tone="slate" sub={off ? `${off} (jod me nahi)` : 'Kharcha nahi: kharcha payment par'} active={false} onClick={() => pick('')} testId="lr-total-entries" />
    </div>
  );
};
